"""Conservative assembly travel, flat bottom and unobstructed outlets."""
from math import cos, radians, sin
import cadquery as cq

source = cq.Assembly.importStep('Layout-0.12.step')
solids = {name.split('/')[-1].removeprefix('REF_'): shape.located(loc)
          for shape,name,loc,_color in source}

def tube(x,y,z,r,top=80):
    return cq.Workplane("XY",origin=(x,y,z)).circle(r).extrude(top-z).val()

def slab(x,y,z,w,d,top=80):
    return cq.Workplane("XY",origin=(x,y,z)).box(w,d,top-z,centered=(True,True,False)).val()

def assert_clear(envelope,keys,action):
    a=envelope.BoundingBox()
    for name in sorted(keys):
        s=solids[name]
        b=s.BoundingBox()
        if all(min(getattr(a,c+'max'),getattr(b,c+'max'))>max(getattr(a,c+'min'),getattr(b,c+'min'))+.00001 for c in 'xyz'):
            overlap=envelope.intersect(s).Volume()
            assert overlap<.001,(action,name,overlap)
    print('Clear', action, flush=True)

cover = {n for n in solids if n.startswith(('06_','07_','08_','09_','10_','17_','18_','S_17_','S_18_','S_Optic','Pixel','Mic','TTP','LidScrew'))}
ports = {n for n in solids if n.startswith(('05_','13_','USB','Mute'))}
lower = set(solids)-cover-ports-{'04_Wrap'}
wall=tube(0,0,1.05,59.1).cut(tube(0,0,0,57.6,81))
assert_clear(wall,lower-{'Digits'},'lower modules against uncut carrier during vertical insertion')
assert_clear(slab(0,-50.2,0,31.8,10.4,39.7),['04_Wrap'],'display face passing through bottom grille')
assert_clear(slab(0,55,1.05,29,13.6),lower-{'02_Baffle','01_LensBase'},'sliding rear module against main electronics')
assert_clear(slab(0,47.95,4.3,20,18.3),lower-{'02_Baffle','01_LensBase'},'USB carrier cable bay')
assert_clear(slab(0,45.9,44,16,22),lower-{'02_Baffle','01_LensBase'},'mute switch travel')
fixed=lower|ports|{'04_Wrap'}
assert_clear(tube(0,0,60.6,57.05).cut(slab(0,59,59,32,5.2,81)),fixed,'lid rim')
assert_clear(tube(0,0,63.4,56.45),fixed,'upper face')
assert_clear(slab(0,0,53.35,32.4,13.25),fixed,'central LED cassette and diffuser')
for side in (-1,1):
    assert_clear(slab(side*30,0,57.8,22.2,15),fixed,'touch board')
    assert_clear(slab(0,side*24.5,57.8,25.1,14),fixed,'mic board')
    assert_clear(slab(-19,side*17.5,57.25,10,5.3),fixed,'wire tie bridge')

# The detachment envelope of the base extends downward. Remove the four screws first.
others=set(solids)-{'01_LensBase'}-{n for n in solids if n.startswith('FloorScrew')}
assert_clear(tube(0,0,-25,59.30,.8),others,'flat lower rim moving down')
assert_clear(tube(0,0,-25,57.16,2.4),others,'plate moving down')
assert_clear(tube(0,0,-25,24,6.20),others,'acoustic lens moving down')
for x,y in [(-30.6,-41.25),(-34,38.5),(34,-38.5),(34,38.5)]:
    assert_clear(tube(x,y,-25,4.399,10.6),others,'base boss moving down')
coveroff = fixed-{n for n in fixed if n.startswith(('03_','ChamberScrew','ChamberSeal','Rim','Basket','Magnet','Terminals'))}
assert_clear(tube(0,0,13.2,25.14),coveroff,'driver extraction after removal of cup')
# Each slit opens onto the same radial channel. Check both levels of the grille.
for height in (4.50,8.60):
    rings=tube(0,0,height-.15,62.2,height+.15)
    for n in ('01_LensBase','02_Baffle','04_Wrap','05_Spine'):
        rings=rings.cut(solids[n])
    channel=next(s for s in rings.Solids() if s.isInside(cq.Vector(26,0,height)))
    for i in range(-25,26):
        a=radians(6*i-90)
        for radius in (58.35,61):
            assert channel.isInside(cq.Vector(radius*cos(a),radius*sin(a),height)),(height,i,radius)
    print('51 connected exits at height',height)
print('All 102 lower outlets connect to the front air path.')
