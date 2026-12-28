"""Minimal 0.11, dimensions in mm. CadQuery 2.7.0. Run in its own directory.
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
def option(n,p,turn=0):
 (out/'Alt_Pixel').mkdir(exist_ok=True)
 save(n,p,turn=turn,group='Alt_Pixel')
# Fit data. Centre of the 16-pixel board is intentionally displaced.
rx,ry=-22.6,0
led_z=51.2
ring_od,ring_id=67.8,54.2
led_radius=30.5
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
build=cq.Assembly(name='Minimal011')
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
   # Sliding card rails and two tapped ears. The cross bar stops the plug pushing in.
   p=p.union(box(8.30*side,49.05,5.9,2.1,17.3,2.4))
   p=p.union(box(9.70*side,51.3,6.4,.85,12.7,4.1))
   p=p.union(box(8.82*side,51.3,9.85,2.05,12.7,1.35))
   p=p.union(box(7.25*side,41.05,4.3,4.5,4.6,4.0).edges('|Z').fillet(1.1))
   p=p.cut(disc(thread2/2,4.55,5,7.25*side,41.05))
 return p
# floor and vertical pillars
pillars=[(-30.6,-41.25),(-34,38.5),(34,-38.5),(34,38.5)]
base=disc(59.3,0,.8).edges('<Z').fillet(.48).union(disc(57,0,2.4))
base=base.union(guides(2.4,58.2))
for x,y in pillars:
 base=base.union(disc(4.4,2,58.6,x,y)).cut(disc(pilot/2,48.6,14,x,y))
# The lower assembly has a continuous bottom. The front path starts above it.
speaker_x = 29.0
seat_z = 12.3
baffle_bottom = 9.9
roof_inside = 49.1
roof_top = 50.8
floor_z = 2.4
cap_outer_radius = 27.1
cap_inner_radius = 25.45
cap_span = 13.0
cap_fix = [(x,y) for x in (12.4,45.6) for y in (-29.65,29.65)]
baffle_fix = [(6.8,-31.25),(6.8,31.25),(40.5,-34.2),(40.5,34.2)]
rim_fix = [-29.05,29.05]
vent_z0,vent_z1 = 2.80,9.65
vent_angles = [11.6*i for i in range(-5,6)]
vent_width = 10.35
# Outline of the shelf, with ledges stepped around the clock and the USB carrier.
# Intersect with the case circle to allow the sleeve to slide on vertically.
shelf_outline = [(2.25,-33.7),(23.1,-33.7),(23.1,-62),(65,-62),
                 (65,62),(23.1,62),(23.1,33.7),(2.25,33.7)]
def shelf_blank(z,height,radius=57.15):
    outline = cq.Workplane("XY",origin=(0,0,z)).polyline(shelf_outline).close().extrude(height)
    return outline.intersect(disc(radius,z-.1,height+.2))
def pier(x,y,r=2.75):
    return disc(r,floor_z-.2,baffle_bottom-floor_z+.2,x,y)
# The U-shaped low partition contains the radiation from the front of the cone.
# Stops short of the sleeve to leave printing and insertion clearance.
partition = box(3.20,0,floor_z-.2,1.90,67.1,baffle_bottom-floor_z+.2)
for sign in (-1,1):
    partition = partition.union(box(13.13,sign*32.75,floor_z-.2,21.76,1.90,baffle_bottom-floor_z+.2))
    partition = partition.union(box(24.05,sign*44.70,floor_z-.2,1.90,24.0,baffle_bottom-floor_z+.2))
partition = partition.intersect(shelf_blank(floor_z-.4,baffle_bottom-floor_z+.6,56.97))
base = base.union(partition)
for x,y in baffle_fix:
    base = base.union(pier(x,y,3.3)).cut(disc(pilot/2,4.0,6.1,x,y))
for angle in (-52.2,-17.4,17.4,52.2):
    x,y = polar(54.1,angle)
    base = base.union(pier(x,y,2.35))
# All screws are accessible from the upper side of this floor.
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
# Two long rows of pins stay outside the two supporting shelves.
esp_x=-18.55
logic=make_deck('14_ESP_',esp_x,-3.4,esp_w,esp_l,12.4,[(180,-11),(0,-11),(180,11),(0,11)],[(-11,16,4),(11,16,4)],'ESP32',26)
# End fences for the long board, clear of the display nuts and USB shells.
logic=logic.union(box(esp_x+6,-37.0,2,6,1.55,11.55))
logic=logic.union(box(esp_x,29.625,2,10,.65,11.55))
# A third clamp at the terminal end keeps a small PCB from rocking.
ampl=make_deck('15_AMP_',-19.55,39,amp_w,amp_l,8.4,[(180,-7.12),(0,-7.12),(90,-2)],[(0,13,4.2)],'AMP',16)
aux=make_deck('16_AUX_',-46,0,aux_w,aux_l,6.4,[(270,-5),(90,2)],[(10,12,2.4),(-10,12,2.4)],'AuxBoard',18)
# Add an insulating split cup for the Ø11 capacitor. Free space underneath for leads.
cup=ring(6.96,5.8,2,10.4).cut(box(0,0,1.5,4,16,8.8))
cup=cup.union(ring(6.96,4.45,3.7,1.45).cut(box(0,0,2.9,4,16,4)))
cup=cup.translate((-43,-22,0))
for item in (logic,ampl,aux,cup):base=base.union(item)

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
for name,q in dogs.items():save(name,q,'soft')
sample('Logic',logic.union(box(esp_x,-3.4,.8,40.5,68.6,1.6)))
sample('Amp',ampl.union(box(-19.55,40.25,.8,28.5,25.9,1.6)))
# Part 02. Seat the speaker from above. Its front rim rests on a soft foam
# gasket on this shelf. The bore expands a little towards the lower passage.
baffle = shelf_blank(baffle_bottom,seat_z-baffle_bottom)
flared_bore = cq.Workplane("XY").add(cq.Solid.makeCone(24.25,22.5,seat_z-baffle_bottom,
                                              cq.Vector(speaker_x,0,baffle_bottom)))
baffle = baffle.cut(flared_bore)
for x,y in pillars:
    baffle = baffle.cut(disc(4.85,baffle_bottom-.2,4,x,y))
for x,y in baffle_fix:
    baffle = baffle.cut(disc(1.46,baffle_bottom-.2,4,x,y))
for x,y in cap_fix:
    baffle = baffle.cut(disc(pilot/2,baffle_bottom-.1,3,x,y))
for i,y in enumerate(rim_fix,1):
    baffle = baffle.union(disc(2.6,seat_z-.2,3.2,speaker_x,y))
    baffle = baffle.cut(disc(pilot/2,baffle_bottom+.8,6,speaker_x,y))
    # Clamp pads touch the fixed lip, outside the moving assembly.
    side = -1 if y<0 else 1
    clip = box(speaker_x,side*27.3,seat_z+3,7.3,7.3,1.85).edges('|Z').fillet(.78)
    clip = clip.cut(disc(1.4,seat_z+2,4,speaker_x,y))
    save(f"{9+i:02d}_Clamp",clip,'soft')
save('02_Baffle',baffle,'soft')

# Part 03. The cap forms a separate, closed rear volume. It is printed upside
# down, on its roof. The slot profile leaves room for loudspeaker terminals.
def capsule(radius,z,height):
    return cq.Workplane("XY",origin=(speaker_x,0,z)).slot2D(2*radius+cap_span,2*radius,90).extrude(height)
cap_bottom = seat_z+.25
inner = capsule(cap_inner_radius,cap_bottom-1,roof_inside-cap_bottom+1)
cap = capsule(cap_outer_radius,cap_bottom,roof_top-cap_bottom).cut(inner)
for x,y in cap_fix:
    ear = disc(2.85,seat_z,3.05,x,y).cut(capsule(cap_outer_radius,seat_z-.1,.35))
    cap = cap.union(ear).cut(disc(1.46,seat_z-.1,3.4,x,y))
    cap = cap.cut(disc(2.25,seat_z+3.05,1.9,x,y))
# Thin, compressible gasket between the continuous land and the platform.
cap_seal = capsule(cap_outer_radius,seat_z,.25).cut(capsule(cap_inner_radius,seat_z-.1,.45))
wire_hole = xcyl(0,18,28,2.0,14)
cap = cap.cut(wire_hole)
save('03_Chamber',cap,'soft',180)

# Check the worst-case boxes and the assembly path of the driver, without clips.
rising_driver = disc(25.20,seat_z,53,speaker_x,0)
assert rising_driver.intersect(baffle).val().Volume()<.001
inside_driver_coupon = disc(23.0,seat_z+3,33,speaker_x,0)
assert inside_driver_coupon.intersect(cap).val().Volume()<.001
assert cap.intersect(inner).val().Volume()<.001
print('Clear vertical driver insertion with cap and clips removed')
print('Rear chamber nominal inner volume before driver, ml:',round(capsule(cap_inner_radius,cap_bottom,roof_inside-cap_bottom).val().Volume()/1000,1))
# Fabric carrier with a low curved bank of slots.
wrap=ring(59.1,57.6,1.05,63.35).cut(box(0,58,0,24,16,70))
wrap=wrap.cut(box(0,-54,20,57,20,24).edges('|Y').fillet(2.5))
# Two internal recesses at the clock face corners. Clearance while lowering the
# sleeve from above. They run from the bottom rim straight into the window.
for sign in (-1,1):
 relief=disc(58.02,.05,21).intersect(box(sign*15.8,-54.5,0,6.6,8,22))
 wrap=wrap.cut(relief)
vents = []
for angle in vent_angles:
    cutter = box(58,0,vent_z0,9,vent_width,vent_z1-vent_z0).edges('|X').fillet(1.0)
    vents.append(around(cutter,angle).val())
wrap = wrap.cut(cq.Compound.makeCompound(vents))
# Measure the minimum tangential face area on a 58.35 mm radius envelope.
# The opening is normal to the tangent at its own centreline.
slot_area = vent_width*(vent_z1-vent_z0)-(4-math.pi)*1.0**2
print('Eleven lower vent slots, tangent-plane area, mm2:',round(len(vent_angles)*slot_area,1))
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
 lid=lid.cut(disc(7.4,57.9,4.9,0,y))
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
# Common mounts for the inclined optical guide and the alternate single-pixel tray.
for x in (-13.65,13.65):
 lid=lid.cut(disc(thread2/2,60.3,2.95,x))
 fastener('S_Optic'+str(x),x,0,59,4,1)
lid_base=lid
for n,p in sensors.items():save(n,p,'soft')
# Same skin and mic holes with either light source.
option('06P_Short',lid_base,180)
def optic():
 q=disc(9.3,60.6,4).union(disc(10.75,59,1.6))
 for i in (-1,1):
  q=q.union(box(i*12.3,0,59,7.6,5.35,1.6).edges('|Z').fillet(1.28))
  q=q.cut(disc(1.15,58.7,2.4,13.65*i))
 return q
# Flat LED tray at X=-4, Y=0. Left wire exit. The single pixel is serviceable.
lens0=optic()
# Slide in from the right before installation. Four mm wire relief at the blind end.
tray=box(-5.65,0,52.4,14.4,13,1.4)
for i in (-1,1):
 tray=tray.union(box(-5.65,i*5.9,53,14.4,1.2,6.45))
 tray=tray.union(box(-5.65,i*4.85,57.95,14.4,1.85,1.5))
 tray=tray.union(box(-11.25,i*4.5,53,3.2,3.6,6.4))
tray=tray.cut(box(-4,0,53.8,10.45,10.45,4.15))
lens_alt=lens0.union(tray)
option('08P_Pixel',lens_alt,180)
# Four bearing posts. Assembly path from below. Keep traces off the bearing land.
angles=(33,147,213,327)
def at_ring(p,a):return local(p,rx,ry,a)
ringposts=[]
ringkeys={}
for i,a in enumerate(angles,1):
 holder=disc(2.32,led_z,60.9-led_z,24.1)
 holder=holder.union(box(26.45,0,led_z+pcb_th,2.5,2.8,60.95-led_z-pcb_th))
 holder=holder.cut(disc(thread2/2,led_z-.5,6.4,24.1))
 holder=at_ring(holder,a)
 ringposts.append(holder)
 lid=lid.union(holder)
 q=box(25.30,0,led_z-1.6,6.70,4.35,1.6).edges('|Z').fillet(.83)
 q=q.cut(disc(1.15,led_z-2,3,24.1))
 label='19_Ring_'+str(i)
 ringkeys[label]=at_ring(q,a)
 px,py=polar(24.1,a,rx,ry)
 fastener('S_'+label,px,py,led_z-1.6,6,1)
save('06_Lid',lid,'dark',180)
for n,p in ringkeys.items():save(n,p,'soft')
# A swept solid couples only LED 0 to the central icon. Off-axis light needs an optical test.
emitter=rx+led_radius
lens=optic().union(cq.Workplane('XY',origin=(emitter,0,55.7)).circle(3.8).workplane(offset=3.3).center(-emitter,0).circle(9.15).loft())
save('08_Diffuser',lens,'led',180)
# Ring fixture, thin sacrificial frame without printing the lid.
coupon=box(rx,0,60.6,47,33,1.8).cut(box(rx,0,60,37,23,4))
for post in ringposts:coupon=coupon.union(post)
# Use both optics fasteners to check the LED position and the light path with the actual board.
coupon=coupon.union(box(-2.2,0,60.6,36.6,30,2.8)).union(box(0,0,63.4,32.2,26,1.2))
coupon=coupon.cut(disc(9.55,59,8))
for x in (-13.65,13.65):coupon=coupon.cut(disc(thread2/2,60.3,2.95,x))
# Trim top to one plane for printing on the face.
coupon=coupon.union(box(rx,0,62.4,47,33,2.2).cut(box(rx,0,62,37,23,4)))
coupon=coupon.union(box(-2.2,0,63.4,36.6,30,1.2)).cut(disc(9.55,59,8))
assert coupon.intersect(lens).val().Volume()<.001
save('Test_Ring',coupon,turn=180,group='Samples')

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
fit_ring = ring(27.5,22.5,0,seat_z-baffle_bottom)
fit_ring = fit_ring.cut(cq.Workplane("XY").add(cq.Solid.makeCone(24.25,22.5,seat_z-baffle_bottom)))
sample('Speaker',fit_ring)
fit_thickness = seat_z-baffle_bottom
template = box(0,21.5,0,62,43,2.6)
for bottom,top,width in [(-1,fit_thickness,55.8),
                         (fit_thickness,fit_thickness+3,50.4),
                         (fit_thickness+3,fit_thickness+36,46.4)]:
    template = template.cut(box(0,(bottom+top)/2,-1,width,top-bottom,5))
sample('Profile',template)
# Short print at the lower edge to check bridges and the narrow fabric bond.
sample('Vents',wrap.intersect(box(56,0,.7,12,30,11.9)))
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
if not trial:build.save('Minimal-0.11.step')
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
main_ring=ring(ring_od/2,ring_id/2,led_z,pcb_th).translate((rx,ry,0))
for i in range(16):
 led=at_ring(box(led_radius,0,led_z+pcb_th,5,5,2.2),i*22.5)
 main_ring=main_ring.union(led)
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
 'WS2812B':main_ring,
 'Basket':disc(23,seat_z+3,25.4,speaker_x),
 'Magnet':disc(17,seat_z+28.4,7.6,speaker_x),
 'Rim':disc(25,seat_z+.35,2.65,speaker_x),
 'ChamberSeal':cap_seal,
 'RimSeal':ring(25,22.56,seat_z,.35).translate((speaker_x,0,0)),
 'Terminals':box(speaker_x+7,-25.7,seat_z+6,8,5,5),
 'Cap':disc(5.5,5.15,22,-43,-22),
 'USB_PCB':box(0,50.1,8.3,18,13.6,1.2),
 'USB_shell':box(0,54.25,9.5,9.2,9.5,2.5),
 'Header_L':box(esp_x-12.7,-3.4,3.4,3,56,9),
 'Header_R':box(esp_x+12.7,-3.4,3.4,3,56,9)
}
# Low-profile screw envelopes. Bearing height is specified at the lower face of each head.
def mount_screw(x,y,bearing,length,head_radius,head_height):
    return disc(1.0,bearing-length,length,x,y).union(disc(head_radius,bearing,head_height,x,y))
for i,(x,y) in enumerate(baffle_fix):
    envs[f'BaffleScrew{i}'] = mount_screw(x,y,seat_z,8,2.18,1.6)
for i,(x,y) in enumerate(cap_fix):
    envs[f'ChamberScrew{i}'] = mount_screw(x,y,seat_z+3.05,6,2.14,1.6)
for i,y in enumerate(rim_fix):
    envs[f'ClipScrew{i}'] = mount_screw(speaker_x,y,seat_z+4.85,6,2.1,1.7)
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
# The single-pixel option uses the same acoustic parts.
replace={'06_Lid':lid_base,'08_Diffuser':lens_alt}
backup=[(n,q) for n,q in parts.items() if not (n in replace or n.startswith('19_'))]
backup+=[(n,q) for n,q in envs.items() if n!='WS2812B' and not n.startswith('S_19_')]
for n,q in list(replace.items())+[('LED',box(-4,0,53.8,10,10,3.8))]:
 for k,v in backup:
  if zb_overlap(q,v):assert q.intersect(v).val().Volume()<.001,('alternate',n,k)
 backup.append((n,q))
print('Alternate single-pixel tray OK')
for a,b in [('WS2812B','03_Chamber'),('Magnet','03_Chamber'),('ESP32','03_Chamber'),('04_Wrap','03_Chamber')]:
 a_model=envs[a] if a in envs else parts[a]
 print('Distance, mm',a,b,round(a_model.val().distance(parts[b].val()),3))

# Variant plates. DevKitC-1 v1.1 uses 25.4 x 62.74 PCB (Espressif DXF),
# whereas 28 and 30 are candidate sizes for dual USB-C clones.
for size,length,pitch in ((25.4,62.74,22.86),(28,65,25.4)):
 others=[(n,q) for n,q in {**parts,**envs}.items() if n not in ('ESP32','Header_L','Header_R') and not n.startswith('14_ESP_')]
 mount=box(esp_x,-35.9+length/2,12.4,size,length,1.6)
 mount=mount.union(box(esp_x,-35.9+length/2,14,size-2.1,length-2.6,24.4))
 if size==25.4:mount=mount.union(box(esp_x,29.25,14,18,8.0,3.5))
 for sign in (-1,1):
  mount=mount.union(box(esp_x+sign*pitch/2,-1.23 if size==25.4 else -3.4,3.4,2.54,55.88,9))
 group='ESP_'+str(int(size*10))
 (out/group).mkdir(exist_ok=True)
 for name,q in [("ESP",mount)]+list(alt_dogs[size].items()):
  for key,v in others:
   if zb_overlap(q,v):assert q.intersect(v).val().Volume()<.001,(name,size,key)
  others.append((name,q))
  if name!='ESP':save('W'+str(int(size*10))+'_'+name,q,turn=180,group=group)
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
 if n.startswith('04_'):return 0,0,-103
 if n.startswith('01_'):return 0,0,0
 if n.startswith(('05_','13_','USB','Mute')):return 0,38,5
 if n.startswith(('02_','BaffleScrew')):return 0,0,67
 if n.startswith(('03_','ChamberScrew','ChamberSeal')):return 0,0,162
 if n.startswith(('10_','11_','ClipScrew')):return 38,0,106
 if n.startswith(('Rim','Basket','Magnet','Terminals')):return 0,0,97
 if n.startswith(('Clock','Digits','J1','Solder','Pin','M2_')):return 0,-25,54
 if n.startswith(('06_',)):return 0,0,242
 if n.startswith('LidScrew'):return 0,0,259
 if n.startswith('07_'):return 0,0,279
 if n.startswith('09_'):return 0,0,293
 if n.startswith(('WS2812B','S_19_','19_')):return 0,0,190
 if n.startswith(('TTP','Mic','08_','S_Optic','S_17_','S_18_','17_','18_')):return 0,0,221
 return 0,0,28
expanded=cq.Assembly(name='Exploded')
for n,q in parts.items():
 expanded.add(q.translate(exploded_offset(n)),name=n,color=cq.Color(*(.19,.21,.27)))
layout=cq.Assembly(name='Clearances011')
layout.add(build,name='Enclosure')
for n,v in envs.items():
 shade=(.57,.62,.68)
 if n in ('Rim','Basket','Magnet'):shade=(.06,.32,.34)
 if n.startswith('TTP_'):shade=(.74,.12,.08)
 if n.startswith('Mic'):shade=(.11,.12,.14)
 if n=='WS2812B':shade=(.83,.77,1)
 if n in ('AMP','AuxBoard'):shade=(.42,.22,.71)
 if n in ('ClockPCB','J1','Solder','USB_PCB','ESP32'):shade=(.04,.47,.4)
 if n in ('Digits','Mute','Cap'):shade=(.13,.14,.18)
 if n.startswith(('Pin','Header')):shade=(.85,.56,.14)
 layout.add(v,name='REF_'+n,color=cq.Color(*shade))
 expanded.add(v.translate(exploded_offset(n)),name='REF_'+n,color=cq.Color(*shade))
if trial:quit()
# One colour assembly per alternative. Keep all reference hardware separate.
fallback=cq.Assembly(name="Alternate")
for n,v in backup:
 ref=n in envs or n in ('FullBasket','LED') or n.startswith('ShortScrew')
 fallback.add(v,name=('REF_' if ref else '')+n,color=cq.Color(*((.85,.62,.27) if ref else (.22,.23,.27))))
fallback.save("Layout-Pixel.step")
altread=cq.importers.importStep("Layout-Pixel.step")
assert altread.val().isValid() and len(altread.solids().vals())==len(backup)
print('STEP readback OK Layout-Pixel.step',len(backup))

expanded.save('Exploded.step')
expread=cq.importers.importStep('Exploded.step')
assert expread.val().isValid() and len(expread.solids().vals())==len(parts)+len(envs)
print('STEP readback OK Exploded.step',len(parts)+len(envs))
layout.save('Layout-0.11.step')
for file,count in [('Minimal-0.11.step',len(parts)),('Layout-0.11.step',len(parts)+sum(len(q.val().Solids()) for q in envs.values()))]:
 obj=cq.importers.importStep(file)
 assert obj.val().isValid() and len(obj.solids().vals())==count
 print('STEP readback OK',file,count,flush=True)
B=build.toCompound().BoundingBox()
print('Body XYZ, mm:',B.xlen,B.ylen,B.zlen)
print('Minimum Z, mm:',B.zmin)
assert abs(B.zmin)<1e-4

