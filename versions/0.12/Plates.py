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
def names(prefixes):
 return [p.stem for p in sorted(Path('STL/Body').glob('*.stl')) if p.name.startswith(prefixes)]
write('01_Black',[('01_',70,72),('04_',184,184),('03_',191,65)])
write('02_Black',pack(names(('02_','05_','06_','20_','22_'))))
write('03_Opal',[('08_',128,128)])
write('04_Black',pack(names(('07_','09_','10_','13_','14_','15_','16_','17_','18_'))))
samples=[p.stem for p in Path('STL/Samples').glob('*.stl')]+[p.stem for p in Path('STL').glob('ESP_*/*.stl')]
write('00_Fit',pack(samples))
