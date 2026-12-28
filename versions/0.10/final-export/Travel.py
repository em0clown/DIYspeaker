"""Conservative rigid insertion envelopes in mm. Run after Minimal.py.
A vertical extrusion bounds the full travel to/above the assembly, not just
a set of sampled heights. Test nominal solids only, without harnesses or cloth.
"""
import math,cadquery as cq
a=cq.Assembly.importStep('Layout-0.10.step')
obj={n.split('/')[-1].removeprefix('REF_'):q.located(loc) for q,n,loc,col in a}
assert len(obj)==101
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
miss(cyl(-22.6,0,49.6,30.1),fixed,'ring keys')
for ang in [33,147,213,327]:
 t=math.radians(ang)
 miss(cyl(-22.6+24.1*math.cos(t),24.1*math.sin(t),48.4,1.86),fixed,'ring screw')
miss(cyl(0,0,55.7,11.71),fixed,'slanted light pipe')
miss(box(0,0,57.8,32.2,5.4),fixed,'light pipe ears')
for sign in (-1,1):
 miss(box(sign*30,0,57.8,22.2,15),fixed,'touch board and clamps')
 miss(box(0,sign*24.5,57.8,25.1,14),fixed,'microphone and clamps')
print('End of nominal path checks.')
