"""Blender 4.3.2. Run from directory with poses.json. STL files are in print coordinates."""
import bpy as b, bmesh, math,json,glob,os
from mathutils import Vector,Matrix
from math import sin,cos,pi,radians
import numpy as np
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
mode=os.getenv('MODE','parts')
s.render.engine='CYCLES';s.cycles.samples=int(os.getenv("SAMPLES",14));s.cycles.max_bounces=4
s.cycles.use_denoising=False;s.cycles.diffuse_bounces=2
s.render.resolution_percentage=int(os.getenv('SIZE',100));s.render.image_settings.file_format='PNG'
s.world=b.data.worlds.new("Studio");s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.51,.56,.64,1)
s.view_settings.view_transform="AgX";s.view_settings.look="AgX - Medium High Contrast"
def material(color,r=.54,e=0,metal=0):
 m=b.data.materials.new('finish');m.use_nodes=True
 p=m.node_tree.nodes['Principled BSDF']
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal
 if e:p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=e
 return m
d=material((.038,.042,.065));a=material((.066,.068,.106));well=material((.10,.118,.15));grey=material((.19,.224,.28))
if mode=='inside':
 d=material((.095,.12,.17));a=material((.11,.16,.22));well=material((.07,.31,.32));grey=material((.34,.4,.49))
edge=material((.09,.1,.14));black=material((.006,.006,.009));under=material((.002,.002,.003));white=material((.81,.85,.96),.41,6);silk=material((.71,.73,.68))
purple=material((.46,.11,1),.43,1.3);opal=material((.75,.71,.97),.38,.2)
copper=material((.82,.38,.06),.3,0,.68);metal=material((.49,.53,.6),.32,0,.79);bolt=material((.23,.26,.31),.35,0,.66)
pcb=material((.008,.134,.10));mint=material((.009,.25,.19));blue=material((.012,.086,.173));red=material((.62,.038,.019));vio=material((.204,.041,.38));rubber=material((.017,.017,.021),.87);fabric=material((.064,.066,.094),.89)
if mode=='hero':
 a=material((.043,.044,.074))
 white=material((.85,.89,1),.38,11)
def frame(T):
 global root
 root=b.data.objects.new('part',None);s.collection.objects.link(root);root.matrix_world=T
def finish(ob,m,bevel=0):
 ob.data.materials.append(m);ob.parent=root
 if bevel:
  mod=ob.modifiers.new('edge','BEVEL');mod.width=bevel;mod.segments=3;mod.limit_method='ANGLE'
 return ob
tr=Matrix.Translation
def rot(n,v):return Matrix.Rotation(radians(n),4,v)
def rect(x,y,z,w,v,h,m,bevel=0,ang=0):
 V=[(i*w/2,j*v/2,k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 F=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
 return solid(V,F,(x,y,z),m,bevel,Matrix.Rotation(ang,4,'Z'))
def solid(V,F,xyz,m,bevel,R):
 mesh=b.data.meshes.new("mesh");mesh.from_pydata(V,[],F);mesh.update()
 ob=b.data.objects.new('part',mesh);s.collection.objects.link(ob)
 ob.matrix_world=tr(xyz)@R
 return finish(ob,m,bevel)
def disk(x,y,z,r,h,m,axis='z',bevel=.07,r2=None):
 orient={'x':rot(90,'Y'),'y':rot(90,'X'),'z':rot(0,'Z')}[axis]
 n=72 if r>2 else 32
 V=[(rad*cos(i*2*pi/n),rad*sin(i*2*pi/n),zz) for rad,zz in ((r,-h/2),(r if r2 is None else r2,h/2)) for i in range(n)]
 F=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return solid(V,F,(x,y,z),m,bevel,orient)
def torus(x,y,z,r,t,m,axis='z'):
 b.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,major_segments=96,minor_segments=12,location=(x,y,z),rotation=(0,pi/2 if axis=='x' else 0,0));o=b.context.object
 for p in o.data.polygons:p.use_smooth=True
 return finish(o,m)
poses=json.load(open('poses.json'))
files=sorted(glob.glob('STL/Body/*.stl'))
def cad(*nums):
 for f in files:
  nm=f.split('/')[-1][:-4];i=int(nm[:2])
  if i not in nums:continue
  turn,pos=poses[nm]
  data=np.fromfile(f,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('ignore','u2')],offset=84)
  V,I=np.unique(data['v'].reshape((-1,3)),axis=0,return_inverse=True)
  M=b.data.meshes.new(nm);M.from_pydata(V.tolist(),[],I.reshape((-1,3)).tolist());M.update()
  o=b.data.objects.new(nm,M);s.collection.objects.link(o)
  o.matrix_world=rot(-turn,'Y')@tr(pos)
  finish(o,{1:d,2:well,3:a,4:d,5:a,6:d,7:a,8:opal if mode!='hero' else purple,9:a,10:d,11:d}.get(i,grey),0)
def screw(x,y,z,sign=1,length=5,r=1.86):
 disk(x,y,z+.58*sign,r,1.16,bolt)
 rect(x,y,z+1.16*sign,2.38,.35,.055,black,.02);rect(x,y,z+1.16*sign,.35,2.38,.055,black,.02)
 disk(x,y,z-sign*length/2,.87,length,bolt)
def board():
 global root
 previous=root
 frame(previous.matrix_world@tr((-.55,0,0)))
 rect(-18,-3.4,13.2,30,65,1.6,pcb,.38)
 rect(-18,10,16,18.3,19.5,4,metal,.3)
 rect(-18,23.1,14.4,17.6,7.1,1,d,.3)
 for m in range(5):rect(-24+m*3,23.6,14.98,.44,4,.09,copper)
 for m in range(4):rect(-22.5+m*3,23.6+(1 if m%2 else -1)*1.78,14.98,3,.44,.09,copper)
 for m in range(10):rect(-26.1+m*1.8,10,20.5,1.08,17,5.4,bolt,.13)
 for x in (-30.7,-5.3):
  rect(x,-3.4,11.1,2.45,55.88,2.54,d,.15)
  for q in range(22):
   y=-30.07+q*2.54
   rect(x,y,9.3,.65,.65,11.8,copper,.07)
   disk(x,y,14.07,.79,.18,copper)
   if q%2:rect(x+1.8*(1 if x<-18 else -1),y,14.04,1.1,.4,.08,silk)
 for x in (-24,-12):
  rect(x,-32.35,15.77,9.2,7.3,3.54,metal,.43);rect(x,-36,15.77,8.2,.3,2.45,black,.13);rect(x,-36.18,15.77,6.1,.23,.65,grey,.1)
  rect(x,-24.3,14.65,4.7,3.4,1.25,metal,.2);disk(x,-24.3,15.63,1.19,.84,black)
 rect(-18,-14,14.65,6.7,7,1.35,black,.13)
 for i in range(6):
  for x in (-21.7,-14.3):rect(x,-16.5+i,14.34,1,.42,.49,metal)
 for x in (-24,-20,-16,-12):
  rect(x,-4,14.45,2,1.1,.85,edge,.1)
 root=previous
 rect(-19.55,39,9.2,18.6,17.7,1.6,vio,.22);rect(-19.55,38.3,10.7,4.7,4.9,1.5,black,.2)
 for k in range(7):disk(-27.17+k*2.54,32.2,10.13,.77,.26,copper)
 rect(-19.55,44,13,9.2,4.9,6.2,mint,.28)
 for x in [-21.55,-17.55]:
  disk(x,44,16.15,1.44,.24,metal);rect(x,44,16.29,.35,2.12,.06,black)
 for x in [-26.4,-12.7]:
  for j in range(2):rect(x,37.5+2.35*j,10.65,1.7,.88,1.23,metal,.04)
 rect(-46,0,7.2,15,28,1.6,blue,.36);rect(-46,0,10,7.3,18.7,4.2,black,.36)
 for i in range(7):
  for sign in (-1,1):rect(-46+sign*4.44,(i-3)*2.54,8.4,2.3,.59,.78,metal,.08)
 disk(-43,-22,16.15,5.5,22,black,bevel=.56);disk(-43,-22,27.18,4.6,.15,metal)
 for ang in [.65,-.65]:rect(-43,-22,27.27,8,.28,.05,bolt,0,ang)
 cad(14,15,16)
 for x in [-36.10,-1.0]:
  for y in [-14.4,7.6]:screw(x,y,15.9)
 for x,y in [(-31.4,31.88),(-7.7,31.88),(-21.55,50.4)]:screw(x,y,11.9)
 for x,y in [(-51,-16.55),(-44,16.55)]:screw(x,y,9.9)
def clock():
 rect(-1.4,-44.2,31.4,42,1.6,24,blue,.5);rect(0,-50.2,32,31.8,10.4,15.4,black,.28)
 for x in [-20.4,17.6]:
  for z in [21.4,41.4]:
   disk(x,-45.8,z,1.9,1.6,metal,'y',.15);disk(x,-41,z,.95,8,bolt,'y')
   for w,h in [(2.4,.4),(.4,2.4)]:rect(x,-46.61,z,w,.06,h,d,.02)
 for x,seg in zip([-11.45,-3.9,3.9,11.45],['bc','abged','abgcd','afgcd']):
  for n,xx,z,w,h in [('a',0,5.25,4.05,.86),('g',0,0,4,.86),('d',0,-5.25,4,.86),('b',2.14,2.6,.81,4.1),('c',2.14,-2.6,.81,4.1),('e',-2.14,-2.6,.81,4.1),('f',-2.14,2.6,.81,4.1)]:
   rect(x+xx,-55.435,z+32,w,.1,h,white if n in seg else d,.045)
 for z in [30.4,33.6]:disk(0,-55.43,z,.53,.14,white,'y')
 rect(17.65,-46.25,31.4,2.54,2.5,10.16,black,.22)
 for i in range(4):rect(22,-46.25,31.4+(1.5-i)*2.54,6.16,.64,.64,copper,.04)
def driver():
 global root
 previous=root
 frame(previous.matrix_world@tr((29,0,12.65))@rot(90,'Y')@tr((-43,0,-29.9)))
 driver_model()
 root=previous

def driver_model():
 disk(14,0,29.9,15.8,14,bolt,'x',.46);disk(19,0,29.9,16.9,3.8,metal,'x',.24);disk(11,0,29.9,16.4,5.5,d,'x')
 disk(29.8,0,29.9,16.4,20.2,black,'x',.16,22.9)
 for i in range(8):
  ang=i*pi/4
  o=rect(30,19.77,29.9,21,1.3,4.0,bolt,.18)
  o.matrix_basis=tr((0,0,29.9))@rot(i*45,'X')@tr((30,19.77,0))@rot(17,'Z')
 disk(41.5,0,29.9,25,3,metal,'x',.28)
 disk(43.1,0,29.9,23.5,.4,rubber,'x',.15);torus(43.2,0,29.9,19.7,2.1,black,'x')
 disk(43.52,0,29.9,17.35,.33,edge,'x');disk(43.75,0,29.9,16.8,.34,rubber,'x')
 torus(43.98,0,29.9,8,.35,black,'x');disk(44,0,29.9,7.9,.8,black,'x',.34)
 for v in [-1,1]:rect(32,-19,29.9+v*4.8,7.5,4.0,2.3,copper,.32)
def rear():
 cad(5,13)
 disk(0,60.1,52,7.8,.78,d,'y');disk(0,60.65,52,6.84,.85,a,'y');disk(0,48.5,52,5.9,16,bolt,'y')
 rect(0,58.74,10.6,10.0,.37,4.0,black,.18);rect(0,58.99,10.6,6.35,.22,.59,edge)
 rect(0,50.1,8.9,18,13.6,1.2,blue,.12);rect(0,54.1,10.75,9.2,8.5,2.5,metal,.38)
 for x in [-7.25,7.25]:screw(x,41.05,10.7)
 def path(points,r=.195):
  cr=b.data.curves.new('mark','CURVE');cr.dimensions='3D';cr.bevel_depth=r;cr.bevel_resolution=2;cr.use_fill_caps=True
  t=cr.splines.new('POLY');t.points.add(len(points)-1)
  for u,(x,z) in zip(t.points,points):u.co=(x,61.09,52+z,1)
  ob=b.data.objects.new('mic',cr);s.collection.objects.link(ob);finish(ob,silk)
 path([(1.09*cos(t),1.85+1.09*sin(t)) for t in np.linspace(0,pi,15)]+[(-1.09,.75)])
 path([(1.09,1.85)]+[(1.09*cos(t),.1+1.09*sin(t)) for t in np.linspace(0,-pi*.52,12)])
 path([(-2.01,.44)]+[(2.01*cos(t),.02+2.01*sin(t)) for t in np.linspace(pi,1.71*pi,21)])
 path([(2.01,.48),(2.01,.04),(1.95,-.46)])
 path([(0,-2),(0,-3.18)]);path([(-1.2,-3.18),(1.2,-3.18)])
 path([(2.83,2.95),(-2.83,-2.87)],.23)
def sensors():
 cad(17,18)
 if mode!='parts':cad(8)
 for x in [-30,30]:
  rect(x,0,62.2,11,15,1.6,red,.2)
  rect(x,0,60.35,3.5,4,1.6,black,.15)
  for dx in [-2.54,0,2.54]:
   disk(x+dx,-5.8,61.27,.87,.28,copper)
   for sign in (-1,1):rect(x+dx*.6,sign*2,60.5,.58,1.6,.6,metal,.06)
  for sign in (-1,1):screw(x+sign*8.9,0,59,-1,4)
 for y in [-24.5,24.5]:
  disk(0,y,62,7,1.6,black,bevel=.16);rect(0,y,60.2,4.7,3.8,1.8,metal,.16);disk(0,y,62.85,.89,.19,edge)
  for sign in [-1,1]:
   screw(sign*10.35,y,59,-1,4)
   for q in [-1,0,1]:
    disk(q*2.54,y+sign*3.9,61.15,.88,.26,copper)
    disk(q*2.54,y+sign*3.9,60.99,.43,.09,black)
 for x in [-13.65,13.65]:screw(x,0,59,-1,4)
def ring():
 V=[];F=[]
 for i in range(160):
  h=i*2*pi/160
  for r,z in [(27.1,51.2),(33.9,51.2),(33.9,52.8),(27.1,52.8)]:V.append((-22.6+r*cos(h),r*sin(h),z))
  j=(i+1)%160
  for k in range(4):F.append((4*i+k,4*j+k,4*j+(k+1)%4,4*i+(k+1)%4))
 me=b.data.meshes.new("ring");me.from_pydata(V,[],F);me.update()
 ob=b.data.objects.new("WS2812B",me);s.collection.objects.link(ob);finish(ob,edge,.1)
 for i in range(16):
  t=i*pi/8;x=-22.6+30.5*cos(t);y=30.5*sin(t)
  rect(x,y,53.8,5,5,2,silk,.18,t)
  disk(x,y,54.89,1.96,.21,purple if i==0 else grey)
  disk(x,y,55,1.69,.09,purple if i==0 else metal)
  for j in [-1,1]:
   rect(x+j*1.65*cos(t),y+j*1.65*sin(t),51.14,1.2,2,.14,copper,.06,t)
  t+=.194
  rect(-22.6+30.5*cos(t),30.5*sin(t),53.1,1.9,1.1,.59,metal,.06,t)
 cad(19)
 for i in (33,147,213,327):
  t=radians(i);screw(-22.6+24.1*cos(t),24.1*sin(t),49.6,-1,6)
def lidbolts():
 for x,y in [(-30.6,-41.25),(-34,38.5),(34,-38.5),(34,38.5)]:screw(x,y,61.65,1,7.9,2.8)
mesh=None
def textile():
 global mesh
 if mesh is None:
  ns,nz,nt=222,188,5
  I,H=np.meshgrid(np.arange(ns),np.linspace(0,63.27,nz),indexing='ij')
  vv=[];ff=[]
  for sign in (-1,1):
   pitch=2*pi*59.6/ns;theta=H*2*pi/2.42
   t=I*2*pi/ns+(H*pitch/2.42+np.sin(theta*2)*.034)*sign/59.6
   mask=(np.cos(t[:,:-1])<.9695)
   cs=np.linspace(0,2*pi,nt,endpoint=False)[None,None,:]
   rd=(59.63+sign*.104*np.cos(theta*2)+.012*np.cos(t*9+H))[:,:,None]+.145*np.cos(cs)
   q=t[:,:,None]+.167*np.sin(cs)/59.6
   xyz=np.stack([rd*np.sin(q),rd*np.cos(q),1.07+H[:,:,None]-.09*sign*np.sin(cs)],axis=-1)
   idx=np.arange(ns*nz*nt).reshape(ns,nz,nt)+len(vv)*ns*nz*nt
   nb=np.roll(idx,-1,axis=-1)
   faces=np.stack([idx[:,:-1],idx[:,1:],nb[:,1:],nb[:,:-1]],axis=-1)
   ff.append(faces[mask].reshape(-1,4));vv.append(xyz.reshape(-1,3))
  V=np.concatenate(vv);F=np.concatenate(ff)
  mesh=b.data.meshes.new('Mesh fabric')
  mesh.vertices.add(len(V));mesh.vertices.foreach_set('co',V.astype('f').ravel())
  mesh.loops.add(4*len(F));mesh.loops.foreach_set('vertex_index',F.astype('i').ravel())
  mesh.polygons.add(len(F));mesh.polygons.foreach_set('loop_start',np.arange(0,4*len(F),4,dtype='i'))
  mesh.polygons.foreach_set('use_smooth',np.ones(len(F),dtype='?'))
  mesh.update();mesh.materials.append(fabric)
 ob=b.data.objects.new('textile',mesh);s.collection.objects.link(ob);ob.parent=root
 verts=[];faces=[]
 for k in range(441):
  q=.248+(math.tau-.496)*k/440
  for z in [1.05,64.4]:verts.append((59.17*sin(q),59.17*cos(q),z))
  if k:faces.append((2*k-2,2*k-1,2*k+1,2*k))
 skin=b.data.meshes.new('textile');skin.from_pydata(verts,[],faces);skin.update()
 ob=b.data.objects.new('skin',skin);s.collection.objects.link(ob);finish(ob,under)
 if mode=='hero':
  # Fine dark backing of the acoustic fabric.
  knit=material((.003,.003,.006),1)
  t=knit.node_tree;nl=t.nodes;out=nl['Material Output']
  transp=nl.new('ShaderNodeBsdfTransparent');mix=nl.new('ShaderNodeMixShader')
  mix.inputs[0].default_value=.47
  t.links.new(nl['Principled BSDF'].outputs[0],mix.inputs[1]);t.links.new(transp.outputs[0],mix.inputs[2])
  t.links.new(mix.outputs[0],out.inputs[0]);skin.materials.append(knit)
  for face in skin.polygons:
   if abs(face.index-220)<28:face.material_index=1
 for p in skin.polygons:p.use_smooth=True
def lighting(cam,target,scale,w,h):
 def aim(o):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 b.ops.object.camera_add(location=cam);s.camera=b.context.object;aim(s.camera);s.camera.data.type='ORTHO';s.camera.data.ortho_scale=scale;s.camera.data.clip_end=4000
 s.render.resolution_y=h;s.render.resolution_x=w
 if mode=='parts':
  light=[((-400,-400,600),5400000,550),((400,-300,-230),3200000,380),((50,200,470),5300000,520)]
 else:light=[((-220,-200,315),1740000,230),((200,110,220),1350000,230),((10,-295,70),410000,140)]
 for pos,power,radius in light:
  b.ops.object.light_add(type='AREA',location=pos);o=b.context.object;aim(o);o.data.energy=power;o.data.size=radius
 if mode=='parts':
  b.ops.mesh.primitive_plane_add(size=2800,location=(0,290,0),rotation=(pi/2,0,0));bg=material((.96,.96,.96),1,0)
  em=bg.node_tree.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.94,.97,1.,1);em.inputs[1].default_value=4.5
  bg.node_tree.links.new(em.outputs[0],bg.node_tree.nodes['Material Output'].inputs[0])
  b.context.object.data.materials.append(bg);b.context.object.visible_diffuse=False;b.context.object.visible_glossy=False
 else:
  b.ops.mesh.primitive_plane_add(size=2200,location=(0,0,-.025));b.context.object.data.materials.append(material((.66,.68,.73)))
def acoustic_hardware(stage):
 if stage=='baffle':
  for x,y in [(6.8,-31.25),(6.8,31.25),(40.5,-34.2),(40.5,34.2)]:screw(x,y,12.30,1,7.9,2.18)
 if stage=='clips':
  for y in (-29.05,29.05):screw(29,y,17.15,1,6,2.1)
 if stage=='chamber':
  for x in (12.4,45.6):
   for y in (-29.65,29.65):screw(x,y,15.35,1,6,2.14)

def cut_cad(*nums):
 palette={1:d,2:well,3:material((.057,.30,.29)),4:d,6:d,7:a,8:purple}
 cut_face=material((.17,.332,.35))
 for f in sorted(glob.glob('Section/*.stl')):
  nm=Path(f).stem;i=int(nm[:2])
  if i not in nums:continue
  data=np.fromfile(f,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('ignore','u2')],offset=84)
  V,I=np.unique(data['v'].reshape((-1,3)),axis=0,return_inverse=True)
  M=b.data.meshes.new(nm);M.from_pydata(V.tolist(),[],I.reshape((-1,3)).tolist());M.update()
  o=b.data.objects.new(nm,M);s.collection.objects.link(o)
  finish(o,palette.get(i,grey))
  M.materials.append(cut_face)
  for face in M.polygons:
   if all(abs(V[j,1])<.0004 for j in face.vertices):face.material_index=1

def section_models(make_models):
 existing=set(s.objects)
 make_models()
 b.context.view_layer.update()
 for obj in set(s.objects)-existing:
  if obj.type!='MESH':continue
  # The hardware illustration uses the same section plane as the real CAD.
  world=obj.matrix_world.copy()
  origin=world.inverted()@Vector((0,0,0))
  normal=(world.to_3x3().transposed()@Vector((0,1,0))).normalized()
  bm=bmesh.new();bm.from_mesh(obj.data)
  bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                        dist=.00003,plane_co=origin,plane_no=normal,clear_inner=True)
  boundary=[ed for ed in bm.edges if ed.is_boundary and all(abs((v.co-origin).dot(normal))<.00005 for v in ed.verts)]
  if boundary:bmesh.ops.holes_fill(bm,edges=boundary,sides=0)
  bm.to_mesh(obj.data);bm.free()

def radiation_arrow():
 path=b.data.curves.new('Sound path','CURVE');path.dimensions='3D';path.bevel_depth=.53;path.bevel_resolution=4
 path.use_fill_caps=True
 curve=path.splines.new('BEZIER');curve.bezier_points.add(4)
 for p,coords in zip(curve.bezier_points,[(29,-1.9,9.7),(30.4,-1.9,6.65),(36.2,-1.9,5.7),(54,-1.9,5.7),(67,-1.9,5.7)]):
  p.co=coords;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 amber=material((1.,.51,.069),.48,.65)
 ob=b.data.objects.new('Downward radiation into the side outlets',path);s.collection.objects.link(ob);finish(ob,amber)
 disk(68.6,-1.9,5.7,1.56,3.8,amber,'x',.06,0)

if mode=='parts':
 # The acoustic components stay in assembly order along the diagonal.
 def layer(x,z=32,up=0,phi=26,theta=-54,dx=0,dy=0):
  c=cos(radians(phi));t=sin(radians(phi));u=cos(radians(theta));v=sin(radians(theta))
  A=Matrix(((-u*t,-v*t,c,0),(-u*c,-v*c,-t,0),(v,-u,0,0),(0,0,0,1)))
  frame(rot(-13,'Y') @ tr((x,0,up)) @ A @ tr((-dx,-dy,-z)))
 layer(-388,32);textile()
 layer(-263);cad(4)
 layer(-146,20);cad(1)
 layer(-131,23,85,27,118,0,56);rear()
 layer(-61,17,51,40);board()
 layer(-61,17,105,40);clock()
 layer(-48,11,-53,33,-47,27);cad(2);acoustic_hardware('baffle')
 layer(17,26,-42,33,-47,29);driver()
 layer(68,16,-59,33,-47,29);cad(10,11);acoustic_hardware('clips')
 layer(91,31,16,30,-47,29);cad(3);acoustic_hardware('chamber')
 layer(166,52,1,41,-56,-22.6);ring()
 layer(217,60,8,34,136);sensors()
 layer(246,60,1,37,-56);cad(8)
 layer(284,62);cad(6)
 layer(338,62);lidbolts()
 layer(397,64,0,39,-56);cad(7,9)
 lighting((0,-1600,0),(0,0,0),982,3240,1310)
elif mode=='inside':
 frame(tr((-110,0,0)));cad(1,2,10,11);clock();board();driver();acoustic_hardware('baffle');acoustic_hardware('clips')
 frame(tr((26,0,0)));cad(1,2,3);rear();clock();board();acoustic_hardware('baffle');acoustic_hardware('chamber')
 frame(tr((162,0,65.02))@rot(180,'Y'));cad(6,7,9);sensors();ring()
 lighting((26,-257,1270),(26,0,20),415,2940,1160)
elif mode=='section':
 frame(tr((0,0,0)));cut_cad(1,2,3,4,6,7,8)
 # Keep the front half of the section open for the normal view and the arrow.
 driver()
 frame(tr((0,0,0)));section_models(board)
 frame(tr((0,0,0)));section_models(ring)
 frame(tr((0,0,0)));radiation_arrow()
 lighting((21,-590,143),(4,0,33),158,2190,1255)
elif mode=='hero':
 for x,phi in [(-69,-9),(69,155)]:
  frame(tr((x,0,0))@rot(phi,'Z'));cad(1,4,6,7,8,9);textile();clock();rear()
 lighting((0,-680,332),(0,0,31),287,2200,1090)
s.render.filepath=os.path.abspath(mode+'.png');b.ops.render.render(write_still=True)
