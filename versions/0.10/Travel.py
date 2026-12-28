"""Check rigid-body installation paths in the STEP model. All coordinates in mm.
The sleeve is slid down 0.32 mm off-centre, then centred before the rear rail.
For the sleeve, use its uncut inner-cylinder bound above the window.
The passages check the nominal envelopes, not real tolerances or cables."""
import math,cadquery as cq
a=cq.Assembly.importStep('Layout-0.10.step')
obj={n.split('/')[-1].removeprefix('REF_'):q.located(loc) for q,n,loc,col in a}
assert len(obj)==101
top={n for n in obj if n.startswith(('06_','07_','08_','09_','17_','18_','19_','S_17_','S_18_','S_19_','S_Optic','WS28','Mic','TTP','LidScrew'))}
rear={n for n in obj if n.startswith(('05_','13_','USB','Mute'))}
low=set(obj)-top-rear-{'04_Wrap'}
bounds={n:v.BoundingBox() for n,v in obj.items()}
# A vertical pair can only collide if their XY rectangles overlap and the fixed
# part rises above the lowest point of the moving piece.
def travel(moving,fixed,name):
 calls=0
 for n in sorted(moving):
  for k in sorted(fixed):
   p=bounds[n];q=bounds[k]
   if any(min(getattr(p,t+'max'),getattr(q,t+'max')) <=max(getattr(p,t+'min'),getattr(q,t+'min'))+.00001 for t in 'xy'):continue
   if q.zmax<=p.zmin+.00001:continue
   # Only sample when XY bounds cannot certify a miss.
   dz=q.zmax-p.zmin
   h=min(0.25,dz)
   while h<dz+.00001:
    u=obj[n].translate((0,0,h))
    calls+=1
    assert u.intersect(obj[k]).Volume()<.001,(n,k,h)
    d=u.distance(obj[k])
    h+=max(.25,d*.85)
 print(name, 'OK. Additional positions sampled:',calls,flush=True)
travel(top-{'LidScrew0','LidScrew1','LidScrew2','LidScrew3'},low|rear|{'04_Wrap'},'Lid with sensors and ring, installed last')
# The panel T-rails slide along a uniform extruded profile, tested separately.
travel(rear,low-{'01_Floor'},'Rear strip against internal modules')
# Sufficient radius under the continuous bottom band when it passes the display.
corner=math.hypot(15.9,55.4)
print('Clock corner nominal R',round(corner,4),'vs sleeve inside R57.6')
# Check the path over all fixed objects with 0.32 mm bias towards the front.
# The floor's outer footless lip is below the sleeve. Start above its rim.
shell=cq.Workplane('XY',origin=(0,-.32,1.05)).circle(59.1).circle(57.6).extrude(90).val()
for n in sorted(low):
 assert shell.intersect(obj[n]).Volume()<.001,('offset band',n)
print('Front-biased descent with rigid sleeve OK. Clearance at clock corner:',round(57.6-math.hypot(15.9,55.4-.32),3))
for j in range(1,5):
 moved=obj['04_Wrap'].translate((0,-.08*j,0))
 for n in ('01_Floor','Digits','ClockPCB','02_SideBox'):
  assert moved.intersect(obj[n]).Volume()<.001,('final centering',n,j)
print('Sleeve centering OK, in increments of 0.08 mm')
