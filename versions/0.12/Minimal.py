"""Minimal 0.12, dimensions in mm. CadQuery 2.7.0. Run in its own directory.
Front = -Y. Loudspeaker radiates along -Z. Z=0 is the plane of the table.
"""
import cadquery as cq
from pathlib import Path
import math, json, struct, collections
out=Path('STL')
import os
# A full rebuild in a clean directory is the default.
trial=os.environ.get('MINIMAL_PREVIEW')=='1'
def polar(p,a,x0=0,y0=0):
 t=math.radians(a)
 return x0+p*math.cos(t),y0+p*math.sin(t)
def around(p,a,x=0,y=0):
 return p.rotate((x,y,0),(x,y,1),a)
def local(p,x,y,a):
 return around(p,a).translate((x,y,0))
# Fit data for the user's component modules.
pcb_th=1.6
esp_w,esp_l=30.,65.
amp_w,amp_l=18.6,17.7
aux_w,aux_l=15.,28.
mic_d=14.
thread2=1.65
smallfix={}
def fastener(name,x,y,z,length,dir=-1,cap=1.2):
 # z is the bearing plane under the head. Model pilot core, not cutting threads.
 shank=disc(.80,z if dir==1 else z-length,length,x,y)
 head=disc(1.86,z-cap if dir==1 else z,cap,x,y)
 smallfix[name]=head.union(shank)
def raised(p,h):
 return p.translate((0,0,h))

for group in ('Body','Samples','Option_M16'): (out/group).mkdir(parents=True,exist_ok=True)
usb_d=16.4
mute_d=12.4
usb_slot=(10.4,4.8)
pilot=2.05
port=45.0
parts={}
poses={}
build=cq.Assembly(name='Minimal012')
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
def save(n,p,c='ink',turn=0,group='Body',axis='Y'):
 # turn about Y (degrees) for printing
 s=p.val()
 assert s.isValid() and len(s.Solids())==1,(n,len(s.Solids()))
 if group=='Body':
  check(p,n)
  build.add(p,name=n,color=cq.Color(*colors[c]))
  parts[n]=p
 if turn: p=p.rotate((0,0,0),(1,0,0) if axis=='X' else (0,1,0),turn)
 bb=p.val().BoundingBox()
 pos=[(bb.xmax+bb.xmin)/2,(bb.ymax+bb.ymin)/2,bb.zmin]
 p=p.translate(tuple(-v for v in pos))
 poses[n]=[turn,pos,axis]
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
   # Sliding card rails and two tapped ears. The cross bar stops the plug pushing in.
   p=p.union(box(8.30*side,49.05,5.9,2.1,17.3,2.4))
   p=p.union(box(9.70*side,51.3,6.4,.85,12.7,4.1))
   p=p.union(box(8.82*side,51.3,9.85,2.05,12.7,1.35))
   p=p.union(box(7.25*side,41.05,4.3,4.5,4.6,4.0).edges('|Z').fillet(1.1))
   p=p.cut(disc(thread2/2,4.55,5,7.25*side,41.05))
 return p
# Dates and orientation are independent of printer coordinates. All dimensions are mm.
floor_z = 2.4
shelf_z = 10.6
seat_z = 13.2
roof_inside = 50.0
roof_top = 51.9
speaker_x = 0.0
port = 45.0
lens_height = 3.8
lens_radius = 24.0
cap_outer_radius = 27.3
cap_inner_radius = 25.55
cap_span = 13.0
cap_fix = [(x,y) for x in (-22.5,22.5) for y in (-25.6,25.6)]
pillars = [(-30.6,-41.25),(-34,38.5),(34,-38.5),(34,38.5)]
vent_angles = [6*i for i in range(-25,26)]  # front at -Y, omitted sector at +Y
vent_angles = [angle-90 for angle in vent_angles]
vent_bands = [(2.95,6.05),(7.05,10.15)]
vent_width = 4.65
# The lip and the acoustic lens detach from below as one piece.
floor = disc(59.3,0,.8).edges('<Z').fillet(.48).union(disc(57.16,0,floor_z))
# Raised-cosine profile with a zero-slope toe. It is printed continuously with the base.
slope = [(.45+(lens_radius-.45)*i/16, floor_z+lens_height*(1+math.cos(math.pi*i/16))/2) for i in range(1,17)]
acoustic_lens = (cq.Workplane('XZ').moveTo(0,floor_z-.3).lineTo(0,floor_z+lens_height).lineTo(.45,floor_z+lens_height)
                 .spline(slope,includeCurrent=True)
                 .lineTo(lens_radius,floor_z-.3).close().revolve(360,(0,0),(0,1)))
floor = floor.union(acoustic_lens)
for x,y in pillars:
    floor = floor.union(disc(4.4,floor_z-.3,shelf_z-floor_z+.3,x,y))
    floor = floor.cut(disc(1.45,-1,shelf_z+2,x,y))
    floor = floor.cut(cq.Workplane('XY').add(cq.Solid.makeCone(2.85,1.45,1.4,cq.Vector(x,y,0))))
# The power board occupies a dry pocket disconnected from the main sound path.
divider = box(0,32.8,floor_z-.2,38.6,1.8,shelf_z-floor_z+.2)
for sign in (-1,1):
    divider = divider.union(box(sign*18.6,45.05,floor_z-.2,1.8,25.0,shelf_z-floor_z+.2))
divider = divider.intersect(disc(57.15,floor_z-.4,shelf_z-floor_z+.6))
floor = floor.union(divider)
save('01_LensBase',floor,'dark')
# Structural baffle. Above it are the removable acoustic cup and the electronics.
base = disc(57.12,shelf_z,seat_z-shelf_z).cut(box(0,51,10,35.6,34.8,5))
aperture = cq.Workplane("XY").add(cq.Solid.makeCone(24.25,22.5,seat_z-shelf_z,cq.Vector(0,0,shelf_z)))
base = base.cut(aperture)
for x,y in pillars:
    base = base.union(disc(4.4,shelf_z+.6,60.0-shelf_z,x,y))
    base = base.union(disc(4.4,59.9,.7,x,y))
    base = base.cut(disc(pilot/2,shelf_z-.3,11.1,x,y))
    base = base.cut(disc(pilot/2,48.6,14,x,y))
# Rails for the serviceable rear I/O panel. The lower USB-C carrier is
# reached after taking out the flat base. The rails clear the M16 option.
base = base.union(guides(22.8,37.8))
for sign in (-1,1):
    arm = box(sign*18.95,51.25,22.8,7.5,8,2.4)
    arm = arm.intersect(disc(57.05,22.0,4))
    leg = box(sign*20.8,51.25,seat_z-.25,3.8,6,13)
    leg = leg.intersect(disc(57.05,seat_z-.5,15))
    base = base.union(leg).union(arm)
# All fasteners for the cup are outside its rear volume.
for x,y in cap_fix:
    base = base.cut(disc(pilot/2,shelf_z-.1,seat_z-shelf_z+1,x,y))
# Raised hard stops under the dogs keep the screw force off the devices.
dogs={}
alt_dogs={25.4:{},28:{}}
board_ref={}
def make_deck(prefix,x,y,w,d,h,locs,rails,ref,up):
 deck=box(x,y,1.35,w+1,d+1,1.05)
 for ay,width,depth in rails:
  deck=deck.union(box(x,y+ay,2,width,depth,h-2))
 pcb_shape=box(x,y,h,w,d,pcb_th)
 if ref=='AMP':
  # Keep the front 4.5 mm low to pass under the ESP antenna.
  board_ref[ref]=pcb_shape.union(box(x,y,h+pcb_th,w-2.6,d-2.6,2.4)).union(box(x,y+1.65,h+pcb_th,w-2.6,d-5.9,up-pcb_th))
 else:board_ref[ref]=pcb_shape.union(box(x,y,h+pcb_th,w-2.6,d-2.6,up-pcb_th))
 for idx, (a,along) in enumerate(locs):
  u=(w if a in (0,180) else d)/2
  px,py=polar(u+2.55,a,x,y)
  if a in (0,180):py+=along
  else:px+=along
  # The local +X axis points outwards. Pads project 0.94 mm across PCB edges.
  z=h+pcb_th
  post=disc(2.21,2,z-2).union(box(-1.6,0,2,1.2,3.8,z-2))
  post=post.cut(disc(thread2/2,z-4.9,5.3))
  deck=deck.union(local(post,px,py,a))
  key=box(-.685,0,z,5.61,3.95,1.9).edges('|Z').fillet(.67)
  key=key.cut(disc(1.15,z-.25,3))
  name=prefix+str(idx+1)
  dogs[name]=local(key,px,py,a)
  if ref=='ESP32':
   for size in (25.4,28):
    reach=(30-size)/2+2.55
    # Narrow inward toe with a step on its underside to keep the smaller board centred.
    toe=box((-reach-.65+2.12)/2,0,z,reach+.65+2.12,3.95,1.9).edges('|Z').fillet(.48)
    toe=toe.union(box((-reach+.25-2.38)/2,0,z-pcb_th,reach-.25-2.38,3.35,pcb_th+.4))
    toe=toe.cut(disc(1.15,z-.25,3))
    alt_dogs[size][name]=local(toe,px,py,a)
  fastener('S_'+name,px,py,z+1.9,6)
 return deck
# Board-specific rigid mounts. The amplifier remains in the dry upper region.
esp_z = 37.5
esp_back = -37.0
board_l = 65.0
board_slot = (-26.6,0,esp_z)
def orient_esp(shape):
    return shape.rotate((0,0,0),(0,1,0),-90).translate(board_slot)
def displace_ref(name,original,new):
    for key in set(smallfix)-original:
        smallfix[key]=new(smallfix[key])
    board_ref[name]=new(board_ref[name])
esp_ids=set(smallfix)
logic=make_deck('14_ESP_',0,-3.4,esp_w,esp_l,10.4,
                [(180,-11),(0,-11),(180,11),(0,11)],[(-11,16,4),(11,16,4)],'ESP32',18.4)
logic=logic.union(box(6,-36.30,2,6,.68,9.55)).union(box(0,29.625,2,10,.65,9.55))
# Clip supports and pins share the same transform as the actual board.
# The large board envelope has 18 mm over its central component area and
# 7 mm at the ends. This leaves room for the fabric sleeve to pass over it.
board_ref['ESP32']=box(0,-3.4,10.4,30,65,1.6).union(box(0,-3.4,12,27,62,5.4))
board_ref['ESP32']=board_ref['ESP32'].union(box(0,-3.4,12,24,27,16.0))
displace_ref('ESP32',esp_ids,orient_esp)
for name in list(dogs):
    dogs[name]=orient_esp(dogs[name])
for variants in alt_dogs.values():
    for name in list(variants):
        variants[name]=orient_esp(variants[name])
carrier=orient_esp(logic)
carrier_feet=[(-33.8,-19.2),(-33.8,19.2)]
for fx,fy in carrier_feet:
    # Each foot sits flat on the baffle and prints flat with the tray.
    carrier=carrier.union(box(-33.1,fy,seat_z,10.3,9,2.5))
    carrier=carrier.union(box(-29.35,fy,seat_z,2.8,9,13))
    carrier=carrier.cut(disc(1.33,seat_z-.2,3.1,fx,fy))
    fastener('S_ESP_Tray_'+str(fy),fx,fy,seat_z+2.5,5)
    base=base.cut(disc(thread2/2,shelf_z-.1,3.1,fx,fy))
# Elongated windows also cover the narrower DevKitC's different row pitch.
for side in (-1,1):
    relief=box(side*12.08,-2.5,-1,4.90,58.8,11.5)
    logic=logic.cut(relief)
    carrier=carrier.cut(orient_esp(relief))
save('20_ESP_Cradle',carrier,'soft',90)
logic_coupon=logic.union(box(0,-3.4,.8,40.5,68.6,1.6))
for side in (-1,1):
    logic_coupon=logic_coupon.cut(box(side*12.08,-2.5,.4,4.9,58.8,10.1))
sample('Logic',logic_coupon)

def add_dry_board(builder):
    # Reuse the horizontal mount geometry above the main baffle.
    previous=set(dogs)
    screws=set(smallfix)
    structure,reference=builder()
    lift=lambda solid:raised(solid,seat_z-floor_z)
    displace_ref(reference,screws,lift)
    for key in set(dogs)-previous:
        dogs[key]=lift(dogs[key])
    return lift(structure)

amp_x,amp_y=41.6,16
amp=add_dry_board(lambda:(make_deck('15_AMP_',amp_x,amp_y,amp_w,amp_l,8.4,
            [(180,-6),(0,-6),(90,-3)],[(0,13,4.2)],'AMP',16),'AMP'))
aux_x,aux_y=40.5,-12.5
aux=add_dry_board(lambda:(make_deck('16_AUX_',aux_x,aux_y,aux_w,aux_l,6.4,
            [(270,-5),(90,2)],[(10,12,2.4),(-10,12,2.4)],'AuxBoard',18),'AuxBoard'))
cup=ring(6.96,5.8,seat_z-.3,10.7).cut(box(0,0,seat_z-.8,4,16,9.9))
cup=cup.union(ring(6.96,4.45,seat_z+1.3,1.45).cut(box(0,0,seat_z+.3,4,16,4)))
cap_xy=(-23.1,40.8)
cup=cup.translate((*cap_xy,0))
for item in (amp,aux,cup):base=base.union(item)
sample('Amp',raised(amp,-seat_z+floor_z).union(box(amp_x,amp_y,.8,28.5,25.9,1.6)))
# Estimated from the user's photo, using the specified 42x24 outline.
# X goes right when facing the clock, Y increases into the speaker.
pitch_x,pitch_z=38.,20.
cx,cz=-1.4,31.4
holes=[(cx+i*pitch_x/2,cz+j*pitch_z/2) for i in (-1,1) for j in (-1,1)]
def axis_y(x,z,r,start,length):
 return cq.Workplane("XZ",origin=(x,start,z)).circle(r).extrude(length)
for x in (cx-pitch_x/2,cx+pitch_x/2):
 support=box(x,-40.1,seat_z-.2,5.8,2.4,cz+pitch_z/2+3.1-seat_z)
 support=support.union(box(x,-42.65,seat_z-.2,5.8,6.1,5.2))
 for z in [cz-pitch_z/2,cz+pitch_z/2]:
  # four small contact pads, open center for solder joints
  support=support.union(axis_y(x,z,2.85,-41.1,2.3))
  support=support.cut(axis_y(x,z,1.42,-38,7))
 base=base.union(support)
save('02_Baffle',base,'soft')
for name,q in dogs.items():
    save(name,q,'soft',90 if name.startswith('14') else 0)

# The removable mask overlaps the edge of the TM1637 digit block. The film
# sits over the face of the existing display, with a serviceable opaque frame.
bezel=box(0,-54.1,22.65,37.5,3.0,18.7).intersect(disc(57.25,22,23))
bezel=bezel.cut(box(0,-54.1,24.12,32.20,4,15.77))
save('22_Clock_Mask',bezel,'dark',-90,axis='X')

# The lower bore takes the rim from above. The captive pads are attached to
# the removable cap, so there is no loose hardware inside the chamber.
def capsule(radius,z,height):
    return cq.Workplane("XY",origin=(0,0,z)).slot2D(2*radius+cap_span,2*radius,90).extrude(height)
cap_bottom = seat_z+.3
inner = capsule(cap_inner_radius,cap_bottom-1,roof_inside-cap_bottom+1)
cap = capsule(cap_outer_radius,cap_bottom,roof_top-cap_bottom).cut(inner)
for angle in (33,147,213,327):
    pad=around(box(28.9,0,seat_z+3,10.1,4.4,2.2),angle)
    cap=cap.union(pad.intersect(capsule(cap_outer_radius,seat_z+2.9,2.45)))
for x,y in cap_fix:
    foot=disc(3.2,seat_z,3.1,x,y).cut(capsule(cap_outer_radius,seat_z-.1,.4))
    cap=cap.union(foot).cut(disc(1.45,seat_z-.2,3.6,x,y))
    cap=cap.cut(disc(2.25,seat_z+3.1,1.9,x,y))
cap_seal=capsule(cap_outer_radius,seat_z,.3).cut(capsule(cap_inner_radius,seat_z-.1,.5))
cap=cap.cut(xcyl(17,17,29,2.0,14))
save('03_Chamber',cap,'soft',180)
assert disc(25.15,seat_z,53).intersect(base).val().Volume()<.001
assert disc(23,seat_z+3,33).intersect(cap).val().Volume()<.001
print('Clear vertical driver insertion with cap removed')
print('Gross rear chamber volume, ml:',round(capsule(cap_inner_radius,cap_bottom,roof_inside-cap_bottom).val().Volume()/1000,1))
# Fabric carrier with a low curved bank of slots.
wrap=ring(59.1,57.6,1.05,63.35).cut(box(0,58,0,24,16,70))
wrap=wrap.cut(box(0,-54,20,57,20,24).edges('|Y').fillet(2.5))
# Two internal recesses at the clock face corners. Clearance while lowering the
# sleeve from above. They run from the bottom rim straight into the window.
for sign in (-1,1):
 relief=disc(58.02,.05,21).intersect(box(sign*15.8,-54.5,0,6.6,8,22))
 wrap=wrap.cut(relief)
vents=[]
for angle in vent_angles:
    for bottom,top in vent_bands:
        cutter=box(58,0,bottom,9,vent_width,top-bottom).edges('|X').fillet(.73)
        vents.append(around(cutter,angle).val())
wrap=wrap.cut(cq.Compound.makeCompound(vents))
vent_area=len(vent_angles)*sum(vent_width*(b-a)-(4-math.pi)*.73**2 for a,b in vent_bands)
print('Lower grille:',len(vents),'openings. Tangent-plane area, mm2:',round(vent_area,1))
save('04_Wrap',wrap,'dark')
rear=panel()
save('05_Spine',rear,'ink')
stop=box(0,41.05,8.3,18.9,4.2,2.4).edges('|Z').fillet(1)
stop=stop.cut(box(0,43.25,8,9,6.1,4))
for sign in (-1,1):
 stop=stop.cut(disc(1.16,7.9,4,sign*7.25,41.05))
 fastener('USB_Stop'+str(sign),sign*7.25,41.05,10.7,6)
save('13_USB_Stop',stop,'soft')
rear16=panel(True)
check(rear16,'M16',('05_Spine','13_USB_Stop'))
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
 lid=lid.cut(disc(7.4,57.9,5.2,0,y))
lid=lid.cut(disc(9.55,60,6))
face=face.cut(disc(9.55,63,3))
# Retain sensors at their outer edges. The nib faces the board centre.
# The screw head remains above the chamber roof (57.4).
sensors={}
def add_pair(prefix,x,y,dist,rise):
 global lid
 for i,ang in enumerate((0,180),1):
  xx=x-dist if i==1 else x+dist
  key=prefix+str(i)
  lid=lid.cut(disc(thread2/2,60.3,2.95,xx,y))
  p=box(1.23,0,59,6.74,4.05,1.6).edges('|Z').fillet(.62).cut(disc(1.13,58.8,3))
  p=p.union(box(4.025,0,60.5,1.05,3.2,rise+.1))
  sensors[key]=local(p,xx,y,ang)
  fastener('S_'+key,xx,y,59,4,1)
for k,x in enumerate((-30,30),1):add_pair('17_Touch_'+str(k)+'_',x,0,8.9,.8)
for k,y in enumerate((-24.5,24.5),1):add_pair('18_Mic_'+str(k)+'_',0,y,10.35,.6)
# The optical axis and the single LED are both on the centre line.
# Printed black PETG forms the holder, with lead relief and a quick-release slot.
for x in (-13.65,13.65):
    lid=lid.cut(disc(thread2/2,60.3,2.95,x))
    fastener('S_Optic'+str(x),x,0,57.5,5,1)
for y in (-17.5,17.5):
    bridge=box(-19,y,57.25,10,5.3,4.1)
    bridge=bridge.cut(box(-19,y,58.4,12,2.7,1.20))
    lid=lid.union(bridge)
lid_base=lid
for n,p in sensors.items():save(n,p,'soft')
save('06_Lid',lid,'dark',180)
diffuser=disc(9.30,60.6,4).union(disc(10.75,59,1.6))
holder=box(0,0,53.35,13.1,13.2,1.45)
for sign in (-1,1):
    holder=holder.union(box(sign*5.95,0,54.1,1.2,13.2,4.9))
    holder=holder.union(box(sign*4.85,0,56.95,2.45,13.2,2.05))
holder=holder.union(box(0,5.90,54.1,11.6,1.4,4.9))
holder=holder.cut(box(0,6.25,54.8,6.0,3.0,2.8))
holder=holder.cut(box(0,0,54.8,10.45,10.45,4.0))
holder=holder.cut(box(0,-7.0,54.8,10.45,4.0,4.2))
for side in (-1,1):
    diffuser=diffuser.union(box(side*12.3,0,59,7.6,5.35,1.6).edges('|Z').fillet(1.24))
    holder=holder.union(box(side*10.0,0,57.5,12.25,5.35,1.5).edges('|Z').fillet(1.1))
    diffuser=diffuser.cut(disc(1.15,58.7,2.4,side*13.65))
    holder=holder.cut(disc(1.15,57.1,2.4,side*13.65))
save('08_Diffuser',diffuser,'led',180)
save('10_Pixel_Holder',holder,'dark',180)
# Test the direct light path, aperture and centre indicator with the same stack.
coupon=disc(18,60.6,2.8).union(disc(17.5,63.4,1.2)).cut(disc(9.55,59,8))
for x in (-13.65,13.65):
    coupon=coupon.cut(disc(thread2/2,60.3,2.95,x))
save('Test_Optic',coupon,turn=180,group='Samples')
dot=cq.Workplane('XY',origin=(0,0,64.6)).polygon(3,14.4).extrude(.38).edges('|Z').fillet(2.7).rotate((0,0,0),(0,0,1),90)
save('09_Inlay',dot,'ink')
slots=[]
for k in range(96):
 c=cq.Workplane('XY',origin=(52.4,0,63)).slot2D(4.3,1.78,26).extrude(3)
 slots.append(c.rotate((0,0,0),(0,0,1),360*k/96).val())
if not trial:face=face.cut(cq.Compound.makeCompound(slots))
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
# Include the 1.2 mm face in both gauges. The touch sample includes the relief of +.
pad=box(0,24.5,57,32,18,9)
save('Test_Mic',lid_base.intersect(pad).union(face.intersect(pad)),turn=180,group='Samples')
# 1:1 rear cross-section, bare curved skin, sliding panel and rails
seg=wrap.intersect(box(0,54,30,46,15,6))
sample('Skin',seg.union(box(0,43.8,30,46,2,6)).union(box(-22,49.5,30,2,11.8,6)).union(box(22,49.5,30,2,11.8,6)))
# Gauge with generous cutout behind the board, same M2 spacing as the floor.
gauge=box(0,0,0,pitch_x+6,pitch_z+6,1.6).cut(box(0,0,-1,pitch_x-6,pitch_z-6,4))
for x,z in holes:
 gauge=gauge.cut(disc(1.42,-1,4,x-cx,z-cz))
sample('Clock',gauge)
# Two inexpensive trial pieces for the mounting rim and basket depth.
fit_ring = ring(27.5,22.5,0,seat_z-shelf_z)
fit_ring = fit_ring.cut(cq.Workplane("XY").add(cq.Solid.makeCone(24.25,22.5,seat_z-shelf_z)))
sample('Speaker',fit_ring)
fit_thickness = seat_z-shelf_z
template = box(0,21.5,0,62,43,2.6)
for bottom,top,width in [(-1,fit_thickness,55.8),
                         (fit_thickness,fit_thickness+3,50.4),
                         (fit_thickness+3,fit_thickness+36,46.4)]:
    template = template.cut(box(0,(bottom+top)/2,-1,width,top-bottom,5))
sample('Profile',template)
# Short print at the lower edge to check bridges and the narrow fabric bond.
sample('Vents',wrap.intersect(box(56,0,.7,12,30,11.9)))
# Open gauge for verifying the speaker rim and its clearance above the lens.
# The two towers support only the rigid outer rim. The horizontal surface
# between them represents the highest possible point of the acoustic lens.
clearance_tool=box(0,0,0,57,14,lens_height)
support_top=seat_z-floor_z
inner_gap=46.2
support_width=(57-inner_gap)/2
for side in (-1,1):
    center_x=side*(inner_gap+support_width)/2
    clearance_tool=clearance_tool.union(
        box(center_x,0,lens_height-.2,support_width,14,support_top-lens_height+.2))
sample('Lens_Gap',clearance_tool)
pad=box(30,0,58,27,22,8)
save('Test_Touch',lid_base.intersect(pad).union(face.intersect(pad)),turn=0,group='Samples')
sample('Threads', box(0,0,0,16,12,12).cut(disc(pilot/2,1,13,3.8)).cut(disc(thread2/2,1,13,-3.8)))
sample('Ports',box(0,0,0,48,25,2.8).cut(disc(usb_d/2,-1,6,-11)).cut(disc(mute_d/2,-1,6,11)))
sample('USB',rear.intersect(box(0,51,4.2,38,29,13)))
# Ensure that BOTH edges of the web actually touch the sleeve.
for body in (rear,rear16):
 for k in (-1,1):
  edge=body.intersect(box(k*13.4,58,3,2.4,5,54))
  assert edge.val().distance(wrap.val())<1.e-6
  assert edge.intersect(wrap).val().Volume()<.0001
print("Left and right rear panel seats, both panels: 0 nominal clearance and zero overlap")
if not trial:build.save('Minimal-0.12.step')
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
def touch_ref(x):
 return box(x,0,61.4,11,15,1.6).union(box(x,0,58,8,14,3.4))
def mic_ref(y):
 return disc(mic_d/2,61.2,1.6,0,y).union(disc(5.45,57.8,3.4,0,y))
mic_seals={f'MicSeal{i}':ring(3.2,1.30,62.8,.3).translate((0,y,0))
           for i,y in enumerate((-24.5,24.5))}
led=box(0,0,54.8,10,10,1.6).union(box(0,0,56.4,5,5,2.2))
envs={
 **board_ref,**smallfix,
 'ClockPCB':pcb,
 'Digits':box(0,-50.2,24.3,31.8,10.4,15.4),
 'J1':box(17.65,-46.25,cz-5.08,2.54,2.5,10.16),
 'Solder':box(cx,-42.4,cz-6,39,2,12),
 **dict(bolts()),
 **{'Pin'+str(i):box(22,-46.25,cz+(1.5-i)*2.54-.32,6.16,.64,.64) for i in range(4)},
 'Mute':box(0,45.9,44,16,22,16),
 'TTP_L':touch_ref(-30),
 'TTP_R':touch_ref(30),
 'Mic1':mic_ref(-24.5),
 'Mic2':mic_ref(24.5),
 'Pixel':led,
 **mic_seals,
 'Basket':disc(23,seat_z+3,25.4,speaker_x),
 'Magnet':disc(17,seat_z+28.4,7.6,speaker_x),
 'Rim':disc(25,seat_z+.35,2.65,speaker_x),
 'ChamberSeal':cap_seal,
 'RimSeal':ring(25,22.56,seat_z,.35).translate((speaker_x,0,0)),
 'Terminals':box(7,-25.7,seat_z+6,8,5,5),
 'Cap':disc(5.5,seat_z+2.75,22,*cap_xy),
 'USB_PCB':box(0,50.1,8.3,18,13.6,1.2),
 'USB_shell':box(0,54.25,9.5,9.2,9.5,2.5),
 'Header_L':orient_esp(box(-12.7,-3.4,1.4,3,56,9)),
 'Header_R':orient_esp(box(12.7,-3.4,1.4,3,56,9))
}
# Low-profile screw envelopes. Bearing height is specified at the lower face of each head.
def mount_screw(x,y,bearing,length,head_radius,head_height):
    return disc(1.0,bearing-length,length,x,y).union(disc(head_radius,bearing,head_height,x,y))
for i,(x,y) in enumerate(cap_fix):
    envs[f'ChamberScrew{i}'] = mount_screw(x,y,seat_z+3.1,6,2.14,1.6)
for i,(x,y) in enumerate(pillars):
    point=cq.Vector(x,y,.06)
    head=cq.Workplane('XY').add(cq.Solid.makeCone(2.73,1.39,1.34,point))
    envs[f'FloorScrew{i}']=head.union(disc(1,1.4,16.6,x,y))
for i,(x,y) in enumerate(pillars):
 envs['LidScrew'+str(i)]=disc(2.8,61.65,1.65,x,y).union(disc(1,53.65,8,x,y))
# The display now clears the closed bottom band all the way to its window.
passage=box(0,-50.2,0,31.8,10.4,39.7)
assert wrap.intersect(passage).val().Volume()<.001
print('Clock through bottom band gap, mm',round(wrap.val().distance(passage.val()),3))
check(box(25.25,-45.9,cz-5.5,10.5,4,11),'clock lead to X=30.5')
for n,v in envs.items():
 check(v,n)
 for k,q in envs.items():
  if k<n and zb_overlap(q,v):assert q.intersect(v).val().Volume()<.001,(k,n,q.intersect(v).val().Volume())
 print('Clear',n,flush=True)
e16=box(0,45.9,2.5,19,22,19)
check(e16,'M16',('05_Spine','13_USB_Stop'))
assert e16.intersect(rear16).val().Volume()<.001
for n,q in envs.items():
 if n.startswith('USB'):continue
 if zb_overlap(q,e16):assert q.intersect(e16).val().Volume()<.001,(n,'M16')
print('M16 alternate OK')
for a,b in [('Pixel','08_Diffuser'),('Magnet','03_Chamber'),('ESP32','03_Chamber'),('04_Wrap','ESP32')]:
    first=envs[a] if a in envs else parts[a]
    second=envs[b] if b in envs else parts[b]
    print('Distance, mm',a,b,round(first.val().distance(second.val()),3))
# Variant plates. DevKitC-1 v1.1 uses 25.4 x 62.74 PCB (Espressif DXF),
# whereas 28 and 30 are candidate sizes for dual USB-C clones.
for size,length,pitch in ((25.4,62.74,22.86),(28,65,25.4)):
 others=[(n,q) for n,q in {**parts,**envs}.items() if n not in ('ESP32','Header_L','Header_R') and not n.startswith('14_ESP_')]
 mount=box(0,-35.9+length/2,10.4,size,length,1.6)
 mount=mount.union(box(0,-35.9+length/2,12,size-2.1,length-2.6,5.4))
 mount=mount.union(box(0,-3.4,12,size-4.9,27,16.0))
 for sign in (-1,1):
  mount=mount.union(box(sign*pitch/2,-1.23 if size==25.4 else -3.4,1.4,2.54,55.88,9))
 mount=orient_esp(mount)
 group='ESP_'+str(int(size*10))
 (out/group).mkdir(exist_ok=True)
 for name,q in [("ESP",mount)]+list(alt_dogs[size].items()):
  for key,v in others:
   if zb_overlap(q,v):assert q.intersect(v).val().Volume()<.001,(name,size,key)
  others.append((name,q))
  if name!='ESP':save('W'+str(int(size*10))+'_'+name,q,turn=-90,group=group)
 print("Clear ESP width",size)

json.dump(poses,open('poses.json','w'))
# manifold, edge orientation and volume checks
for f in ([] if trial else sorted(out.glob('*/*.stl'))):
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
# Explorable assembly containing reference clearance volumes, not print parts.
def exploded_offset(n):
    if n.startswith('04_'):return 0,0,-100
    if n.startswith(('01_','FloorScrew')):return 0,0,0
    if n.startswith(('05_','13_','USB','Mute')):return 0,40,47
    if n.startswith('02_'):return 0,0,55
    if n.startswith(('Rim','Basket','Magnet','Terminals')):return 0,0,119
    if n.startswith(('03_','ChamberScrew','ChamberSeal')):return 0,0,177
    if n.startswith(('Clock','Digits','J1','Solder','Pin','M2_','22_')):return 0,-55,70
    if n.startswith(('06_',)):return 0,0,267
    if n.startswith('LidScrew'):return 0,0,286
    if n.startswith('07_'):return 0,0,315
    if n.startswith('09_'):return 0,0,330
    if n.startswith(('TTP','Mic','08_','10_','Pixel','S_Optic','S_17_','S_18_','17_','18_')):return 0,0,230
    if n.startswith(('ESP','Header','20_','14_','S_14_')):return -38,0,122
    return 40,0,122
expanded=cq.Assembly(name='Exploded')
for n,q in parts.items():
 expanded.add(q.translate(exploded_offset(n)),name=n,color=cq.Color(*(.19,.21,.27)))
layout=cq.Assembly(name='Clearances012')
layout.add(build,name='Enclosure')
for n,v in envs.items():
 shade=(.57,.62,.68)
 if n in ('Rim','Basket','Magnet'):shade=(.06,.32,.34)
 if n.startswith('TTP_'):shade=(.74,.12,.08)
 if n.startswith('Mic'):shade=(.11,.12,.14)
 if n=='Pixel':shade=(.83,.77,1)
 if n in ('AMP','AuxBoard'):shade=(.42,.22,.71)
 if n in ('ClockPCB','J1','Solder','USB_PCB','ESP32'):shade=(.04,.47,.4)
 if n in ('Digits','Mute','Cap'):shade=(.13,.14,.18)
 if n.startswith(('Pin','Header')):shade=(.85,.56,.14)
 layout.add(v,name='REF_'+n,color=cq.Color(*shade))
 expanded.add(v.translate(exploded_offset(n)),name='REF_'+n,color=cq.Color(*shade))
if trial:quit()
# Export the assembled design and the actual model exploded by module.
expanded.save('Exploded.step')
expread=cq.importers.importStep('Exploded.step')
assert expread.val().isValid() and len(expread.solids().vals())==len(parts)+len(envs)
print('STEP readback OK Exploded.step',len(parts)+len(envs))
layout.save('Layout-0.12.step')
for file,count in [('Minimal-0.12.step',len(parts)),('Layout-0.12.step',len(parts)+sum(len(q.val().Solids()) for q in envs.values()))]:
 obj=cq.importers.importStep(file)
 assert obj.val().isValid() and len(obj.solids().vals())==count
 print('STEP readback OK',file,count,flush=True)
B=build.toCompound().BoundingBox()
print('Body XYZ, mm:',B.xlen,B.ylen,B.zlen)
print('Minimum Z, mm:',B.zmin)
assert abs(B.zmin)<1e-4

