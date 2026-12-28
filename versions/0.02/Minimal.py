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
# driver mounted inside, rim bonded to floor
base=cyl(R,0,54).edges('<Z').fillet(2).cut(cyl(52,3,53)).cut(hole(0,0,-1,bore,6))
save('01_Chamber',base,dark)
# removable lower alignment sleeve glued into upper cup (outside radius below 52)
save('02_Collar',ring(52-gap,48,48,6),black)
# curved front, display adheres to inside face y=-43
cup=cyl(R,54,43)
inner=cyl(52,57,43).intersect(box(0,17,56,120,120,46))
cup=cup.cut(inner).cut(hole(29,0,53,5,6))
def port(p,x,y,z,wh):return p.cut(box(x,y,z,wh[0],22,wh[1]))
cup=port(cup,0,-46,67,screen)
cup=port(cup,-11,52,64,usb)
cup=port(cup,11,52,64,switch)
save('03_Electronics',cup,dark)
# top face printed down, inner annular skirt locates lid, stop before chord
lid=cyl(R,97,3).edges('>Z').fillet(1)
skirt=ring(52-gap,49,93,4).intersect(box(0,18,92,120,120,8))
lid=lid.union(skirt)
# 67.8/54.2 ring, four radial locating tabs
for x in [-41.5,41.5]:lid=lid.cut(hole(x,0,96,2.4,6))
for x in [-8.5,8.5]:
 for y in [-8.5,8.5]:lid=lid.cut(box(x,y,96,15,16,2.8))
tabs=ring(35.8,34.3,93,4).intersect(box(0,0,92,50,80,7)).cut(box(0,0,92,36,80,7))
lid=lid.union(tabs)
pcb=ring(33.9,27.1,93,4)
assert pcb.intersect(lid).val().Volume()<.001
save('04_Lid',lid,light,True)
save('05_Mask',cyl(28,100,.6),black)
bezel=ring(54,33,100,.6)
for x in [-41.5,41.5]:bezel=bezel.cut(hole(x,0,99,2.4,3))
save('06_Bezel',bezel,black)
save('Test_LED',ring(36,32,97,1).union(tabs),dark,True,True)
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
