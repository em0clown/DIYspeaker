"""Optional: run after Minimal.py using pip install lib3mf."""
import lib3mf as l,struct,math
from pathlib import Path
w=l.get_wrapper()
t=Path('3MF');t.mkdir(exist_ok=True)
def write(stem,items):
 m=w.CreateModel()
 circles=[]
 for partial,x,y in items:
  f=next(Path('STL').glob('*/'+partial+'*.stl'))
  buf=f.read_bytes();lookup={};indices=[]
  for j in range(84,len(buf),50):
   v=[struct.unpack_from('<fff',buf,j+i) for i in [12,24,36]]
   indices.append(l.Triangle(tuple(lookup.setdefault(pt,len(lookup)) for pt in v)))
  verts=[l.Position(pt) for pt in lookup]
  r=max(math.hypot(u,v) for u,v,h in lookup)
  for X,Y,R in circles:
   assert math.hypot(X-x,Y-y) > R+r+3,(f,R,r)
  circles.append((x,y,r))
  assert all(8<x+u<248 and 8<y+v<248 and h>=-.0001 for u,v,h in lookup)
  mesh=m.AddMeshObject();mesh.SetGeometry(verts,indices);mesh.SetName(f.stem)
  assert mesh.IsManifoldAndOriented() and mesh.IsValid(),f
  m.AddBuildItem(mesh,w.GetTranslationTransform(x,y,0.0))
 path=str((t/(stem+'.3mf')).absolute())
 m.QueryWriter('3mf').WriteToFile(path)
 verify=w.CreateModel();verify.QueryReader('3mf').ReadFromFile(path)
 meshes=verify.GetMeshObjects();cnt=0
 while meshes.MoveNext():
  ob=meshes.GetCurrentMeshObject()
  assert ob.IsValid() and ob.IsManifoldAndOriented()
  cnt+=1
 assert cnt==len(items)
 print(stem,cnt,'OK')
write('01_Black',[('01_',70,72),('04_',184,184),('02_',191,65)])
write('02_Black',[('06_',72,70),('07_',184,184),('03_',65,190),('05_',174,57),('09_',214,64),('10_',150,93),('11_',181,95)])
write('03_Opal',[('08_',128,128)])
# Keep the test pieces and the optional 25.4 and 28 mm keys on a single build plate.
def pack(samples):
 radii=[]
 for stem in samples:
  f=next(Path('STL').glob('*/'+stem+'.stl'))
  buf=f.read_bytes()
  r=max(math.hypot(*struct.unpack_from('<ff',buf,i+j)) for i in range(84,len(buf),50) for j in (12,24,36))
  radii.append((r,stem))
 circles=[]
 for r,stem in sorted(radii,reverse=True):
  legal=lambda x,y:all(math.hypot(X-x,Y-y) > R+r+3.25 for X,Y,R,n in circles)
  lo=math.ceil(10+r)
  xy=next(((x,y) for y in range(lo,257-lo) for x in range(lo,257-lo) if legal(x,y)),None)
  assert xy,(stem,r)
  circles.append((*xy,r,stem))
 return [(n,x,y) for x,y,r,n in circles]
small=[]
for i in range(13,20):
 group=sorted(p.stem for p in Path('STL/Body').glob(str(i)+'_*.stl'))
 for j,name in enumerate(group):
  small.append((name,128+20*(j-(len(group)-1)/2),128+(i-16)*19))
write('04_Retainers',small)
smp=pack([p.stem for p in Path('STL/Samples').glob('*.stl')])
# Two extra rows are arranged as matching sets with their print faces down.
for k,size in enumerate(('254','280')):
 for j in range(4):smp.append((f'W{size}_14_ESP_{j+1}',63+18*j,211+18*k))
write('00_Fit',smp)
