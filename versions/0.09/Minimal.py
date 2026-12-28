"""Minimal 0.9, dimensions in mm. CadQuery 2.7.0. Run in its own directory.
Front = -Y. Loudspeaker axis +X. Z=0 is the plane of the table.
"""
import cadquery as cq
from pathlib import Path
import math, json, struct, collections
out=Path('STL')
for group in ('Body','Samples','Option_M16'): (out/group).mkdir(parents=True,exist_ok=True)
usb_d=16.4
mute_d=12.4
usb_slot=(10.4,4.8)
pilot=2.05
port=45.0
spk_z=29.9
parts={}
poses={}
build=cq.Assembly(name='Minimal09')
colors={'ink':(.16,.16,.19),'soft':(.27,.28,.32),'dark':(.085,.084,.093),'led':(.71,.34,1),'io':(.20,.20,.225)}
def disc(r,z,h,x=0,y=0):
 return cq.Workplane("XY",origin=(x,y,z)).circle(r).extrude(h)
def ring(ro,ri,z,h):
 return disc(ro,z,h).cut(disc(ri,z-1,h+2))
def box(x,y,z,w,d,h):
 return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False))
def xcyl(x,y,z,r,h):
 return cq.Workplane('YZ',origin=(x,y,z)).circle(r).extrude(h)
def ycyl(y,z,r,depth):
 return cq.Workplane('XZ',origin=(0,y,z)).circle(r).extrude(depth)
def zb_overlap(a,b):
 A=a.val().BoundingBox();B=b.val().BoundingBox()
 return all(min(getattr(A,v+'max'),getattr(B,v+'max'))-max(getattr(A,v+'min'),getattr(B,v+'min'))>1e-5 for v in 'xyz')
def check(p,label,skip=()):
 for n,k in parts.items():
  if n in skip or not zb_overlap(k,p):continue
  vol=k.intersect(p).val().Volume()
  assert vol<.001,(label,n,vol)
def save(n,p,c='ink',turn=0,group='Body'):
 # turn about Y (degrees) for printing
 s=p.val()
 assert s.isValid() and len(s.Solids())==1,(n,len(s.Solids()))
 if group=='Body':
  check(p,n)
  build.add(p,name=n,color=cq.Color(*colors[c]))
  parts[n]=p
 if turn: p=p.rotate((0,0,0),(0,1,0),turn)
 bb=p.val().BoundingBox()
 pos=[(bb.xmax+bb.xmin)/2,(bb.ymax+bb.ymin)/2,bb.zmin]
 p=p.translate(tuple(-v for v in pos))
 poses[n]=[turn,pos]
 cq.exporters.export(p,str(out/group/(n+'.stl')),tolerance=.022,angularTolerance=.085)
 print(n, round(s.Volume()/1000,2),'cm3',flush=True)
def sample(n,p):
 save('Test_'+n,p,group='Samples')
# Seat on the bare 59.1 radius, no fabric below the two lands.
seat_radius=59.1
# Offset the capture rib to reduce lift. Allow 0.2 for sliding.

def guides(z,h):
 r=box(0,51.8,z,34,7.2,h).intersect(disc(57.05,z-1,h+2))
 r=r.cut(box(0,51,z-1,24.1,14,h+2)).cut(box(0,52.1,z-1,29.8,3,h+2))
 return r
def spine(z,h):
 p=box(0,58.3,z,23,2.8,h)
 for i in (-1,1):
  p=p.union(box(i*11.05,55.05,z,1.3,5.1,h))
  p=p.union(box(i*12.45,52.30,z,4.1,2.2,h))
 lips=ring(61.2,seat_radius,z,h).intersect(box(0,56.7,z-1,29,6,h+2))
 # contact on both shoulders, outer profile unchanged
 lips=lips.union(ring(60.8,seat_radius,z,h).intersect(box(0,58,z-1,29,5.4,h+2)))
 # continuous curved crown over the central flat web
 # fill the open space above the guide. Keep a sliding clearance at the inner webs.
 for sign in (-1,1):
  p=p.union(box(11.25*sign,57.6,z,.9,4.0,h))
 return p.union(lips).union(disc(60.8,z,h).intersect(box(0,59.9,z-1,23,1.8,h+2)))
def panel(round_port=False):
 p=spine(1.05,63.15).cut(disc(57.28,0,2.7)).cut(box(0,52,60.2,34,9.6,6))
 # flat mounting faces
 p=p.cut(ycyl(64,52,8.05,4.3)).cut(ycyl(63,52, mute_d/2,10))
 if round_port:
  p=p.cut(box(0,62.2,.9,21.6,5,22.2)).cut(ycyl(63,12,usb_d/2,10))
 else:
  # Narrow cutout for USB-C inlet. Internal shoulder for a small breakout.
  p=p.cut(cq.Workplane('XZ',origin=(0,64,10.6)).slot2D(*usb_slot).extrude(12))
  p=p.cut(cq.Workplane('XZ',origin=(0,64,10.6)).slot2D(15.6,8.2).extrude(5.3))
  p=p.cut(box(0,56,7.4,12.4,3.8,6.4))
  for side in (-1,1):
   p=p.union(box(8.65*side,52.4,6.3,1.7,10.6,2))
 return p
# floor and vertical pillars
pillars=[(-30.6,-41.25),(-34,38.5),(34,-38.5),(34,38.5)]
base=disc(59.3,0,.8).edges('<Z').fillet(.48).union(disc(57,0,2.4))
base=base.union(guides(2.4,58.2))
for x,y in pillars:
 base=base.union(disc(4.4,2,58.6,x,y)).cut(disc(pilot/2,48.6,14,x,y))
# countersunk mount for removable cabinet, underside remains flat
fix=[(x,y) for x in (21,35) for y in (-28.65,28.65)]
for x,y in fix:
 base=base.cut(disc(1.45,-1,5,x,y))
 base=base.cut(cq.Workplane('XY').add(cq.Solid.makeCone(2.85,1.45,1.4,cq.Vector(x,y,0))))
# 44-pin ESP32-S3: 10 mm underneath, two narrow shelves between the headers
# 18.6 mm side of MAX98357 runs along X. No mounting hole pattern assumed.
for x,w,ys,top in [(-18,18,[-20,14],12.4),(-19.55,19.5,[34,44],8.4)]:
 for y in ys:
  base=base.union(box(x,y,2,w,6,top-2).cut(box(x,y,top-3.85,w+2,3.4,1.85)))
# Estimated from the user's photo, using the specified 42x24 outline.
# X goes right when facing the clock, Y increases into the speaker.
pitch_x,pitch_z=38.,20.
cx,cz=-1.4,31.4
holes=[(cx+i*pitch_x/2,cz+j*pitch_z/2) for i in (-1,1) for j in (-1,1)]
def axis_y(x,z,r,start,length):
 return cq.Workplane("XZ",origin=(x,start,z)).circle(r).extrude(length)
for x in (cx-pitch_x/2,cx+pitch_x/2):
 support=box(x,-40.1,2,5.8,2.4,cz+pitch_z/2+1.1)
 support=support.union(box(x,-42.65,2,5.8,6.1,14))
 for z in [cz-pitch_z/2,cz+pitch_z/2]:
  # four small contact pads, open center for solder joints
  support=support.union(axis_y(x,z,2.85,-41.1,2.3))
  support=support.cut(axis_y(x,z,1.42,-38,7))
 base=base.union(support)
save('01_Floor',base,'dark')
# 50mm speaker, rear-loading sealed enclosure. Driver faces +X.
def cab(x0,x1,y,z,w,h):return box((x0+x1)/2,y,z,x1-x0,w,h)
cabinet=cab(4.4,45.5,0,2.4,65.6,55).cut(cab(3,43,0,4.3,61.6,51.2))
cabinet=cabinet.cut(xcyl(42,0,spk_z,port/2,6))
back=cab(2,4.4,0,2.4,65.6,55)
for i in [-1,1]:
 y=i*28.65
 for z in [8.1,51.7]:
  cabinet=cabinet.union(xcyl(4.4,y,z,4,38.9))
  cabinet=cabinet.cut(xcyl(4,y,z,pilot/2,11))
  back=back.cut(xcyl(1,y,z,1.46,5))
 cabinet=cabinet.union(cab(4.4,43,y,4.15,5.8,4.3))
 cabinet=cabinet.cut(xcyl(4,y,8.1,pilot/2,11))
 # pressure tabs engage hard rim only
 cabinet=cabinet.union(xcyl(40,y,spk_z,3.4,3.4)).cut(xcyl(39.8,y,spk_z,pilot/2,4.7))
 clip=cab(37.4,40,i*26.97,spk_z-4.5,7.1,9).cut(xcyl(37,y,spk_z,1.45,4))
 save('10_Clamp' if i<0 else '11_Clamp',clip,'soft',90)
for x,y in fix:cabinet=cabinet.cut(disc(pilot/2,1.4,9.4,x,y))
back=back.cut(xcyl(1,17,34,2,5))
save('02_SideBox',cabinet,'soft',90)
save('03_Hatch',back,'ink',-90)
# fabric carrier, 12 through-slots plus center slot. No opening below the driver.
wrap=ring(59.1,57.6,1.05,63.35).cut(box(0,58,0,24,16,70))
wrap=wrap.cut(box(0,-54,20,57,20,24).edges('|Y').fillet(2.5))
vents=[]
for k in range(-6,7):
 cutter=box(56,0,6.9,14,3.55,46).edges('|X').fillet(1.5)
 vents.append(cutter.rotate((0,0,0),(0,0,1),k*4.85).val())
wrap=wrap.cut(cq.Compound.makeCompound(vents))
save('04_Wrap',wrap,'dark')
rear=panel()
save('05_Spine',rear,'ink')
rear16=panel(True)
check(rear16,'M16',('05_Spine',))
save('05B_Round_M16',rear16,'ink',group='Option_M16')
# Lid: no external screw heads, narrow radial pill slots
lid=disc(57.05,60.6,2.8).cut(box(0,59,59,32,5.2,7))
for x,y in pillars:
 lid=lid.cut(disc(1.45,60,5,x,y)).cut(disc(2.95,61.65,3,x,y))
face=disc(56.45,63.4,1.2).edges('>Z').fillet(.34)
for x in (-30,30):
 lid=lid.cut(box(x,0,59.8,11.8,15.8,3.2))
 face=face.union(box(x,0,64.5,8.5,1.18,.52).edges('|Z').fillet(.5))
face=face.union(box(30,0,64.5,1.18,8.5,.52).edges('|Z').fillet(.5))
for y in [-24.5,24.5]:
 x=0
 # centered port and recessed pocket, route leads left, away from speaker
 lid=lid.cut(disc(1.12,59,6,x,y))
 face=face.cut(disc(.9,63,3,x,y)).cut(disc(.9,64,2,25,y))
 seat=ring(9,7.4,58,3).translate((0,y,0)).intersect(box(0,y,56,12,20,7))
 lid=lid.union(seat).cut(disc(7.4,57.9,4.9,0,y))
 lid=lid.cut(box(-7.3,y,59,7.4,8,3.8))
lid=lid.cut(disc(9.55,60,6))
face=face.cut(disc(9.55,63,3))
save('06_Lid',lid,'dark',180)
lens=disc(9.3,60.6,4).union(disc(10.9,59.6,1))
save('08_Diffuser',lens,'led')
dot=cq.Workplane('XY',origin=(0,0,64.6)).polygon(3,14.4).extrude(.38).edges('|Z').fillet(2.7).rotate((0,0,0),(0,0,1),90)
save('09_Inlay',dot,'ink')
slots=[]
for k in range(96):
 c=cq.Workplane('XY',origin=(52.4,0,63)).slot2D(4.3,1.78,26).extrude(3)
 slots.append(c.rotate((0,0,0),(0,0,1),360*k/96).val())
face=face.cut(cq.Compound.makeCompound(slots))
save('07_Surface',face,'ink')
# optional folded TPU tab; outer face points -Y before rotation
tab=box(0,-60.72,50.9,8.6,1.14,15.2).edges('|Y and <Z').fillet(4)
tab=tab.union(box(0,-58.15,64.9,8.6,6.28,1.2).edges('|Z and >Y').fillet(1.05))
mark=cq.Workplane('XZ',origin=(0,-60.92,57.4)).polygon(3,6.6).extrude(.7).edges('|Y').fillet(1.1).rotate((0,0,57.4),(0,1,57.4),-90)
tab=tab.cut(mark)
check(tab.rotate((0,0,0),(0,0,1),44),'tab')
(out/'Option_Tab').mkdir(exist_ok=True)
save('12_Tab',tab.rotate((0,0,0),(1,0,0),90),'ink',group='Option_Tab')
# Test coupons in print orientation
sample('Rail',guides(0,6).union(box(0,47,0,33,3,6)))
sample('Slide',spine(0,6))
# repeat the support geometry as short independent test pieces
# 1:1 inverted cut from the new lid
save('Test_Mic',lid.intersect(box(0,24.5,56,26,23,9)),turn=180,group='Samples')
# 1:1 rear cross-section, bare curved skin, sliding panel and rails
seg=wrap.intersect(box(0,54,30,46,15,6))
sample('Skin',seg.union(box(0,43.8,30,46,2,6)).union(box(-22,49.5,30,2,11.8,6)).union(box(22,49.5,30,2,11.8,6)))
# Gauge with generous cutout behind the board, same M2 spacing as the floor.
gauge=box(0,0,0,pitch_x+6,pitch_z+6,1.6).cut(box(0,0,-1,pitch_x-6,pitch_z-6,4))
for x,z in holes:
 gauge=gauge.cut(disc(1.42,-1,4,x-cx,z-cz))
sample('Clock',gauge)
sample('Speaker',ring(27.5,port/2,0,2.5))
sample('Touch', box(0,0,0,22,22,4).cut(box(0,0,1.6,11.8,15.8,4)))
sample('Threads', box(0,0,0,16,12,12).cut(disc(pilot/2,1,13)))
sample('Ports',box(0,0,0,48,25,2.8).cut(disc(usb_d/2,-1,6,-11)).cut(disc(mute_d/2,-1,6,11)))
sample('USB',rear.intersect(box(0,56,4.2,38,25,13)).translate((0,-54,0)))
# Ensure that BOTH edges of the web actually touch the sleeve.
for body in (rear,rear16):
 for k in (-1,1):
  edge=body.intersect(box(k*13.4,58,3,2.4,5,54))
  assert edge.val().distance(wrap.val())<1.e-6
  assert edge.intersect(wrap).val().Volume()<.0001
print("Left and right rear panel seats, both panels: 0 nominal clearance and zero overlap")
build.save('Minimal-09.step')
json.dump(poses,open('poses.json','w'))
# manifold, edge orientation and volume checks
for f in sorted(out.glob('*/*.stl')):
 data=f.read_bytes()
 ec=collections.Counter()
 N=struct.unpack_from('<I',data,80)[0]
 assert 84+50*N==len(data)
 for i in range(84,len(data),50):
  a,b,c=[struct.unpack_from('<fff',data,i+j) for j in (12,24,36)]
  for u,v in [(a,b),(b,c),(c,a)]:
   assert u!=v,(f,u,v)
   ec[u,v]+=1
 assert all(n==1 and ec[v,u]==1 for (u,v),n in ec.items()),(f,[(u,v,n,ec[v,u]) for (u,v),n in ec.items() if n!=1 or ec[v,u]!=1][:3])
 print('Closed oriented',f,flush=True)
# These are clearance envelopes, not manufacturer CAD.
pcb=box(cx,-44.2,cz-12,42,1.6,24)
for x,z in holes:
 pcb=pcb.cut(axis_y(x,z,1.21,-42,5))
def bolts():
 for i,(x,z) in enumerate(holes):
  head=axis_y(x,z,1.9,-45,1.6)
  shaft=axis_y(x,z,1,-37,8)
  nut=cq.Workplane('XZ',origin=(x,-37.3,z)).polygon(6,4.05).extrude(1.6)
  yield ('M2_'+str(i+1),shaft.union(head).union(nut))
envs={
 'ESP32':box(-18,-3.4,12.4,30,65,26),
 'AMP':box(-19.55,39,8.4,18.6,17.7,16),
 'ClockPCB':pcb,
 'Digits':box(0,-50.2,24.3,31.8,10.4,15.4),
 'J1':box(17.65,-46.25,cz-5.08,2.54,2.5,10.16),
 'Solder':box(cx,-42.4,cz-6,39,2,12),
 **dict(bolts()),
 **{'Pin'+str(i):box(22,-46.25,cz+(1.5-i)*2.54-.32,6.16,.64,.64) for i in range(4)},
 'Mute':box(0,45.9,44,16,22,16),
 'TTP_L':box(-30,0,58,11,15,5),
 'TTP_R':box(30,0,58,11,15,5),
 'Mic1':disc(7,57.8,5,0,-24.5),
 'Mic2':disc(7,57.8,5,0,24.5),
 'Pixel':box(-4,0,53.8,10,10,3.8),
 'Cone':xcyl(7,0,spk_z,23,33),
 'Rim':xcyl(40,0,spk_z,25,3),
 'AuxSpace':box(-46,0,2.4,15,28,18),
 'CapSpace':disc(5.5,2.4,22,-43,-22),
 'USB_PCB':box(0,50.1,8.3,18,13.6,1.2),
 'USB_shell':box(0,54.25,9.5,9.2,9.5,2.5)
}
# allowance for 2 rows of pins along the underside and a short lead on the display's right
for x in (-30.7,-5.3):
 check(box(x,-3.4,3.4,3,56,9),'header')

check(box(25.25,-45.9,cz-5.5,10.5,4,11),'clock lead to X=30.5')
check(box(-19.55,39,8.4,19.1,17.7,16),'amp tolerance')
for n,v in envs.items():
 check(v,n)
 for k,q in envs.items():
  if k<n and zb_overlap(q,v):assert q.intersect(v).val().Volume()<.001,(k,n)
 print('Clear',n,flush=True)
e16=box(0,45.9,2.5,19,22,19)
check(e16,'M16',('05_Spine',))
assert e16.intersect(rear16).val().Volume()<.001
print('Clear M16. Completed.')
# Explorable assembly containing reference clearance volumes, not print parts.
layout=cq.Assembly(name='Clearances09')
layout.add(build,name='Enclosure')
for n,v in envs.items():
 shade=(.07,.59,.56) if n in ('Cone','Rim') else (.96,.57,.19)
 layout.add(v,name='REF_'+n,color=cq.Color(*shade))
layout.save('Layout-09.step')
for file,count in [('Minimal-09.step',11),('Layout-09.step',11+len(envs))]:
 obj=cq.importers.importStep(file)
 assert obj.val().isValid() and len(obj.solids().vals())==count
 print('STEP readback OK',file,count,flush=True)
B=build.toCompound().BoundingBox()
print('Body XYZ, mm:',B.xlen,B.ylen,B.zlen)
print('Minimum Z, mm:',B.zmin)
assert abs(B.zmin)<1e-4

