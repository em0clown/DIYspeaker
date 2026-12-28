# Python 3 + cadquery 2.7. Run in this directory. Dimensions in mm.
import cadquery as cq, os, math
os.makedirs('STL',exist_ok=True)
R=55; gap=.32; bore=45; screen=(51,16); usb=(14,8); switch=(13,9)
def cyl(r,z,h,x=0,y=0):
 return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)
def ring(r,i,z,h):return cyl(r,z,h).cut(cyl(i,z-1,h+2))
def box(x,y,z,a,b,h):return cq.Workplane('XY',origin=(x,y,z)).box(a,b,h,centered=(True,True,False))
def hole(x,y,z,d,h):return cyl(d/2,z,h,x,y)
asm=cq.Assembly()
parts=[]
def save(n,p,c,flip=False,test=False):
 s=p.val(); assert s.isValid() and len(s.Solids())==1,n
 if not test:
  for name,k in parts:
   assert k.intersect(p).val().Volume()<.001,(n,name)
  parts.append((n,p));asm.add(p,name=n,color=cq.Color(*c))
 if flip:p=p.rotate((0,0,0),(1,0,0),180)
 p=p.translate((0,0,-p.val().BoundingBox().zmin))
 cq.exporters.export(p,'STL/'+n+'.stl',tolerance=.025,angularTolerance=.08)
 print(n,round(s.Volume()/1000,1),flush=True)
dark=(.23,.25,.28);light=(.65,.88,1);black=(.12,.13,.15)
# M2.5 thread forming screws. All pilot dimensions need a coupon.
pilot=2.05
posts=[(x,y) for x in (-38,38) for y in (-27,27)]
base=cyl(58.5,0,3).edges('<Z').fillet(1).union(ring(55,52,2,34)).cut(hole(0,0,-1,bore,6))
cup=cyl(55,36,35).cut(cyl(52,39,35).intersect(box(0,17,38,120,120,46))).cut(hole(29,0,35,5,6))
lid=cyl(58.5,71,4).edges('>Z').fillet(1)

for x,y in posts:
 base=base.union(cyl(6,2,34,x,y)).cut(hole(x,y,24,pilot,13))
 cup=cup.union(cyl(6,38,33,x,y)).cut(hole(x,y,35,3,46))
 # driver access tube
 cup=cup.cut(hole(x,y,39,6,42))
for x,y in [(0,44),(-31,-36),(31,-36)]:
 cup=cup.union(cyl(4,38,33,x,y)).cut(hole(x,y,59,pilot,13))
 lid=lid.cut(hole(x,y,70,3,6))
 lid=lid.cut(hole(x,y,72.6,6,4))
# speaker clamp four independent fingers, shim as required
for i in range(4):
 def rot(p):return p.rotate((0,0,0),(0,0,1),45+90*i)
 base=base.union(rot(cyl(3.4,2,4,30,0))).cut(rot(hole(30,0,1,pilot,7)))
 finger=box(28.5,0,6,10,7,3).cut(hole(30,0,5,3,5))
 save('1'+str(i)+'_Clip',rot(finger),black)
base=base.cut(hole(30.5,0,-1,5,6))
assert ring(33.9,27.1,-4,4).intersect(base).val().Volume()<.001
save('01_Chamber',base,dark)
def port(p,x,y,z,wh):return p.cut(box(x,y,z,wh[0],26,wh[1]))
cup=port(cup,0,-46,42,screen)
cup=port(cup,-11,52,44,usb)
cup=port(cup,11,52,44,switch)
# strap bridges ESP32 and amplifier. feed 2.5 mm cable ties lengthwise through slots
for x,w,ys in [(-12,33,[-18,19]),(21,19,[-13,11])]:
 for y in ys:
  bridge=box(x,y,38,w,6,6).cut(box(x,y,40,w+2,3.4,1.8))
  cup=cup.union(bridge)
# display shelf at z=64 and end stops 
cup=cup.union(box(0,-39.5,39,55,9,3))
for x in [-23,23]:cup=cup.union(box(x,-42,38,5,5,7))
save('03_Electronics',cup,dark)
# slide-off wrap former. Open rear seam gives access to both sockets
wrap=ring(57,55.55,3.4,67.2).cut(box(0,58,2,44,20,98))
wrap=wrap.cut(box(0,-54,40.5,54,18,19))
save('02_Fabric',wrap,(.32,.35,.38))

# face and central translucent plug
face=cyl(57,75,1.2)
for x in (-29,29):
 lid=lid.cut(box(x,0,70,15.6,16.6,4.6))
 face=face.union(box(x,0,76,8,1.3,.65))
face=face.union(box(29,0,76,1.3,8,.65))
for x,y in [(-24,22),(24,-22)]:
 lid=lid.cut(hole(x,y,70,2.4,7))
 face=face.cut(hole(x,y,74,2.4,4))
 seat=ring(8.7,6.85,68,3).translate((x,y,0)).intersect(box(x,y,67,12,20,6))
 lid=lid.union(seat)
# shallow matching dimples
for x,y in [(-24,-22),(24,22)]:face=face.cut(hole(x,y,75.6,2,2))
lid=lid.cut(hole(0,0,70,19,7))
face=face.cut(hole(0,0,74,19,4))
plug=cyl(9.2,71,5.2).union(cyl(11,70,1))
save('07_Lens',plug,(.66,.35,.95))
save('08_Dot',cyl(4.4,76.2,.4),black)
save('04_Lid',lid,black,True)
# angled slot pattern
cutters=[]
for i in range(92):
 slot=cq.Workplane('XY',origin=(53,0,74)).slot2D(4.6,1.85,27).extrude(4)
 cutters.append(slot.rotate((0,0,0),(0,0,1),360*i/92).val())
face=face.cut(cq.Compound.makeCompound(cutters))
save('05_Keys',face,dark)
save('Test_key',box(0,0,0,22,22,4).cut(box(0,0,.4,15.6,16.6,5)),dark,test=True)
save('Test_screw',box(0,0,0,12,12,12).cut(hole(0,0,1,pilot,12)),dark,test=True)
save('Test_fit',ring(57,55.55,0,5).cut(box(0,58,0,44,20,8)),dark,test=True)
save('Test_speaker',ring(28,bore/2,0,2),dark,test=True)
plate=box(0,0,0,62,43,2)
for x,y,w in [(0,9,screen),(-11,-10,usb),(11,-10,switch)]:
 plate=plate.cut(box(x,y,-1,*w,4))
save('Test_ports',plate,dark,test=True)
asm.save('Minimal.step')
# STL closed edges
import struct,collections,glob
for f in glob.glob('STL/*.stl'):
 data=open(f,'rb').read()
 edges=collections.Counter()
 for i in range(84,len(data),50):
  a,b,c=[data[i+j:i+j+12] for j in (12,24,36)]
  for u,v in [(a,b),(b,c),(c,a)]:edges[tuple(sorted((u,v)))]+=1
 assert set(edges.values())=={2},f
 print('Closed',f)
