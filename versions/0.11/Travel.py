"""Conservative rigid insertion envelopes in mm. Run after Minimal.py.
A vertical extrusion bounds the full travel to/above the assembly, not just
a set of sampled heights. Test nominal solids only, without harnesses or cloth.
"""
from math import cos,sin,radians
import cadquery as cq

a=cq.Assembly.importStep('Layout-0.11.step')
obj={n.split('/')[-1].removeprefix('REF_'):q.located(loc) for q,n,loc,col in a}
assert {"02_Baffle","03_Chamber","04_Wrap","Rim","Basket","Magnet"} <= obj.keys()
top={n for n in obj if n.startswith(('06_','07_','08_','09_','17_','18_','19_','S_17_','S_18_','S_19_','S_Optic','WS28','Mic','TTP','LidScrew'))}
rear={n for n in obj if n.startswith(('05_','13_','USB','Mute'))}
low=set(obj)-top-rear-{'04_Wrap'}
bounds={n:v.BoundingBox() for n,v in obj.items()}
def miss(slab,keys,reason):
 A=slab.BoundingBox()
 for key in sorted(keys):
  B=bounds[key]
  if all(min(getattr(A,v+'max'),getattr(B,v+'max'))-max(getattr(A,v+'min'),getattr(B,v+'min'))>1.e-5 for v in 'xyz'):
   v=slab.intersect(obj[key]).Volume()
   assert v<.0005,(key,reason,v)
 print('Clear',reason,flush=True)
def box(x,y,z,w,d):
 return cq.Workplane("XY",origin=(x,y,z)).box(w,d,75-z,centered=(True,True,False)).val()
def cyl(x,y,z,r):
 return cq.Workplane("XY",origin=(x,y,z)).circle(r).extrude(75-z).val()
# The sleeve descends before fitting the rear strip. An uncut cylinder
# bounds the whole path for everything but the display block itself.
wall=cq.Workplane('XY',origin=(0,0,1.05)).circle(59.1).circle(57.6).extrude(80).val()
miss(wall,low-{'Digits'},'unsplit full sleeve cylinder vs lower assembly except display')
clock=box(0,-50.2,0,31.8,10.4).intersect(cyl(0,0,0,65).cut(cyl(0,0,39.7,66)))
miss(clock,['04_Wrap'],'full swept volume of display through lower lip into window')
print('Display clearance, mm',round(clock.distance(obj['04_Wrap']),3))
# Above the guide foot the side profile is constant. The bare support seat
# and track are separately tested. Bound the outside of all low connectors.
miss(box(0,55,1.05,29,13.6),low-{'01_Floor'},'panel rail zone vs electronics')
miss(box(0,47.95,4.3,20,18.3),low-{'01_Floor'},'USB carrier vs boards')
miss(box(0,45.9,44,16,22),low-{'01_Floor'},'switch vs boards')
# The upper body and all protrusions have these conservative envelopes.
fixed=low|rear|{'04_Wrap'}
miss(cyl(0,0,60.6,57.05).cut(box(0,59,59,32,5.2)),fixed,'lid with rear flat')
miss(cyl(0,0,63.4,56.45),fixed,'top cover')
miss(cyl(-22.6,0,51.2,33.9),fixed,'ring and its posts')
for ang in [33,147,213,327]:
 key_sweep=box(2.7,0,49.6,6.7,4.35).rotate((-22.6,0,0),(-22.6,0,1),ang)
 miss(key_sweep,fixed,'ring key')
 t=radians(ang)
 miss(cyl(-22.6+24.1*cos(t),24.1*sin(t),48.4,1.86),fixed,'ring screw')
miss(cyl(0,0,55.7,11.71),fixed,'slanted light pipe')
miss(box(0,0,57.8,32.2,5.4),fixed,'light pipe ears')
for sign in (-1,1):
 miss(box(sign*30,0,57.8,22.2,15),fixed,'touch board and clamps')
 miss(box(0,sign*24.5,57.8,25.1,14),fixed,'microphone and clamps')
print('End of nominal path checks.')

# Continuously clear from the bottom of the driver well to each of the 11 slots.
# The shallow test slice is restricted to the front air path's plan outline so
# it cannot reach the outside via an unrelated seam.
plan = [(2.25,-33.7),(23.1,-33.7),(23.1,-65),(65,-65),
        (65,65),(23.1,65),(23.1,33.7),(2.25,33.7)]
slab = cq.Workplane("XY",origin=(0,0,6.0)).polyline(plan).close().extrude(.6).val()
air_slice = slab.cut(obj['01_Floor']).cut(obj['04_Wrap'])
front_path = next(part for part in air_slice.Solids() if part.isInside(cq.Vector(29,0,6.3)))
for i in range(-5,6):
    angle = radians(11.6*i)
    for radius in (58.35,62.2):
        probe = cq.Vector(radius*cos(angle),radius*sin(angle),6.3)
        assert front_path.isInside(probe), (i,radius)
print('Connected air path from the cone well through all 11 lower outlets.')

# No perforations, recessed screw heads or feet on the new contact face.
bed = cq.Workplane("XY",origin=(0,0,0)).circle(58.6).extrude(.12).val()
assert abs(obj['01_Floor'].intersect(bed).Volume()-bed.Volume())<.005
print('Continuous bottom verified across a diameter of 117.2 mm.')

# Top access during acoustic assembly. These sections remain constant until the
# roof, which moves away from the transducer as the cap is lifted.
speaker_lift = cyl(29,0,12.3,25.20)
pre_installation = low-{'Rim','Basket','Magnet','Terminals','RimSeal','ChamberSeal',
                        '03_Chamber','10_Clamp','11_Clamp'}
pre_installation -= {n for n in pre_installation if n.startswith(('ChamberScrew','ClipScrew'))}
miss(speaker_lift,pre_installation,'driver lift before installing its clamps and cap')
print('End of acoustic checks.')
