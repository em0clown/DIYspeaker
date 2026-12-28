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
write('00_Samples',[('Test_Speaker',85,94),('Test_Ports',152,88),('Test_Touch',133,146),('Test_Slide',91,146),('Test_Rail',90,188),('Test_Threads',198,118),('Test_USB',176,160),('Test_Mic',126,37),('Test_Clock',198,49),('Test_Skin',184,216)])
write('01_Black',[('01_',70,72),('04_',184,184),('02_',191,65)])
write('02_Black',[('06_',72,70),('07_',184,184),('03_',65,190),('05_',174,57),('09_',214,64),('10_',150,93),('11_',181,95)])
write('03_Opal',[('08_',128,128)])
