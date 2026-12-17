"""Campus patrol. Native Z-up geometry, separate wheels and paint finishes."""
import bpy, bmesh, math, numpy as np, json
from math import cos,sin,pi
from mathutils import Vector,Matrix
from pathlib import Path
P=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
group='chassis'
palette={}
def color(h):return [int(h[i:i+2],16)/255 for i in (0,2,4)]
def done(o,h,smooth=True):
 o.name=group+' / '+h
 if h not in palette:
  m=bpy.data.materials.new(h)
  m.diffuse_color=(*[v**2.2 for v in color(h)],1)
  m.roughness=.25 if h in [ink,white,steel] else .64
  if h==steel:m.metallic=.72
  palette[h]=m
 o.data.materials.append(palette[h]);o['group']=group
 for f in o.data.polygons:f.use_smooth=smooth
 return o
def block(pos,size,h,b=.012,tilt=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
 o=bpy.context.object
 o.data.transform(Matrix.Diagonal(Vector((*size,1))))
 o.rotation_euler.x=tilt
 m=o.modifiers.new('Soft rim','BEVEL');m.width=b;m.segments=4;m.harden_normals=True
 o.modifiers.new('Weighted','WEIGHTED_NORMAL')
 return done(o,h)
def oval(pos,r,h,angle=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=18,radius=1,location=pos)
 o=bpy.context.object
 o.scale=r;o.rotation_euler.x=angle
 return done(o,h)
def pipe(a,b,r,h,r2=None):
 a,b=Vector(a),Vector(b)
 bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=r,radius2=r if r2==None else r2,depth=(b-a).length,location=(a+b)*.5)
 o=bpy.context.object;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
 return done(o,h)
def ring(at,r,dr,h):
 bpy.ops.mesh.primitive_torus_add(major_segments=54,minor_segments=14,major_radius=r,minor_radius=dr,location=at,rotation=(0,pi/2,0))
 return done(bpy.context.object,h)
def loft(name,rows,h,powr=.77,steps=36):
 verts=[];faces=[]
 for row,(z,x,y,w,d) in enumerate(rows):
  for k in range(steps):
   def sq(a):return math.copysign(abs(a)**powr,a)
   a=k*2*pi/steps
   verts.append((x+w*sq(cos(a)),y+d*sq(sin(a)),z))
   if row>0:
    i=(row-1)*steps+k;j=(row-1)*steps+(k+1)%steps
    faces.append([i,j,j+steps,i+steps])
 faces+=[list(reversed(range(steps))),list(range(len(verts)-steps,len(verts)))]
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
 return done(obj,h)
ink='142733';white='e8ede2';steel='b4c5c4';rubber='192124';navy='213448';cloth='23374a';yellow='d1ec31';silver='dce4d5';amber='fc983a';skin='b97751';teal='186964'
for i in range(2):
 group=['rear','front'][i]
 ring((0,0,0),.169,.052,rubber)
 ring((0,0,0),.122,.021,steel)
 pipe((-.073,0,0),(.073,0,0),.086 if not i else .055,'42505b')
 for j in range(9):
  a=j*2*pi/9
  pipe((0,cos(a)*.035,sin(a)*.035),(0,cos(a+.35)*.121,sin(a+.35)*.121),.012,'525d62')
 for j in range(32):
  a=j*2*pi/32
  block((0,.219*cos(a),.219*sin(a)),(.055,.006,.009),'262e2d',.002,a)
 for k in [-1,1]:
  ring((k*.051,0,0),.163,.0035,'475353')
  pipe((k*.047,0,0),(k*.084,0,0),.023,steel)
group='chassis'
block((0,.069,.219),(.402,.698,.091),ink,.041)
block((0,.141,.273),(.404,.423,.029),'344349',.011)
for i in [-1,1]:
 for k in range(6):block((i*.137,.04+k*.041,.29),(.102,.011,.006),'516161',.003)
 pipe((.072*i,-.555,.225),(.125*i,-.17,.252),.037,'343f45')
 pipe((.085*i,-.545,.22),(.161*i,-.389,.465),.022,steel)
 pipe((.083*i,.55,.22),(.085*i,.40,.638),.026,'68767d')
 for j in range(8):
  oval((.085*i+.002*j,-.544+.015*j,.26+.02*j),(.034,.031,.009),rubber)
for y in [-.555,.55]:
 for j in range(11):
  a=.45+j*.222
  block((0,y+.247*cos(a),.222+.247*sin(a)),(.151,.027,.063),white if y>0 else ink,.012,a)
loft('Scooter fairing',[(.278,0,-.186,.146,.119),(.379,0,-.25,.2,.223),(.47,0,-.347,.239,.348),(.563,0,-.366,.245,.392),(.617,0,-.37,.239,.382),(.683,0,-.36,.18,.33)],white)
loft('Stripe',[(.482,0,-.351,.243,.359),(.527,0,-.356,.246,.389),(.55,0,-.361,.248,.393)],teal)
loft('Stitched saddle',[(.636,0,-.326,.189,.342),(.675,0,-.322,.204,.394),(.714,0,-.331,.201,.391),(.754,0,-.37,.186,.31)],rubber)
block((0,-.78,.44),(.213,.054,.16),ink,.02,.14)
block((0,-.808,.445),(.17,.018,.093),'e2c24c',.007,.14)
for j in [-1,1]:
 pipe((j*.196,-.51,.625),(j*.175,-.763,.724),.015,steel)
 pipe((j*.175,-.763,.724),(0,-.788,.724),.015,steel)
 oval((j*.163,-.698,.554),(.058,.025,.028),amber)
block((0,-.771,.59),(.245,.042,.062),'c6211f',.02)
loft('Steering cowl',[(.23,0,.35,.165,.088),(.392,0,.371,.19,.105),(.607,0,.364,.234,.091),(.747,0,.324,.225,.108),(.843,0,.319,.155,.078),(.922,0,.317,.071,.059)],white)
oval((0,.424,.701),(.144,.045,.119),teal)
pipe((0,.32,.833),(0,.321,1.068),.047,steel)
oval((0,.32,1.018),(.216,.112,.102),ink)
oval((0,.396,1.016),(.163,.064,.075),'f6f3d8')
oval((0,.247,1.058),(.11,.049,.033),'5d8187')
for j in [-1,1]:
 pipe((0,.32,1.015),(j*.361,.259,1.04),.023,steel)
 pipe((j*.234,.281,1.037),(j*.369,.26,1.041),.029,rubber)
 pipe((j*.22,.318,1.04),(j*.318,.389,1.251),.009,'101d28')
 oval((j*.342,.384,1.261),(.089,.025,.057),ink)
 oval((j*.342,.362,1.261),(.078,.014,.049),'91afba')
 oval((j*.173,.393,.797),(.042,.018,.059),amber)
group='rider'
for j in [-1,1]:
 x=j*.155
 block((x,.185,.336),(.124,.285,.079),'192226',.033)
 oval((x,.189,.387),(.066,.138,.06),'222b33')
 pipe((x,.12,.384),(x,.228,.711),.076,navy,.081)
 oval((x,.213,.716),(.087,.094,.097),navy)
 pipe((x,.21,.72),(j*.096,-.265,.808),.088,cloth,.115)
 for k in range(3):oval((x,.13+.005*k,.426+.024*k),(.082,.08,.018),'1f3243',k*.13)
oval((0,-.248,.817),(.203,.18,.127),navy)
loft('Patrol shirt',[(.812,0,-.249,.186,.14),(.976,0,-.202,.169,.123),(1.196,0,-.142,.23,.129),(1.304,0,-.126,.216,.119),(1.354,0,-.113,.104,.092)],cloth)
loft('High visibility vest',[(.872,0,-.229,.192,.148),(.925,0,-.219,.192,.149),(1.07,0,-.18,.19,.148),(1.247,0,-.135,.235,.139),(1.32,0,-.129,.204,.119),(1.345,0,-.114,.105,.101)],yellow)
for z,y,w,d in [(.96,-.211,.196,.151),(1.046,-.191,.196,.151),(1.264,-.135,.239,.142)]:
 loft('Reflector',[(z,0,y,w,d),(z+.033,0,y+.008,w,d)],silver)
block((0,-.309,1.173),(.328,.023,.144),ink,.01,-.246)
for j in [-1,1]:
 pipe((.201*j,-.119,1.241),(.283*j,.003,1.022),.087,cloth,.062)
 oval((.205*j,-.117,1.239),(.084,.091,.084),cloth)
 oval((.275*j,.002,1.03),(.068,.071,.069),cloth)
 pipe((.278*j,.002,1.03),(.29*j,.248,1.045),.068,navy,.043)
 pipe((.289*j,.19,1.044),(.29*j,.219,1.044),.049,silver)
 oval((.289*j,.268,1.054),(.05,.066,.039),'273038')
 oval((.26*j,-.115,1.219),(.035,.048,.039),'3772a1')
 pipe((.135*j,-.257,1.30),(.122*j,-.379,.889),.015,white)
pipe((0,-.14,1.26),(0,-.072,1.48),.083,skin)
oval((0,-.064,1.467),(.117,.118,.151),skin)
oval((0,-.097,1.535),(.154,.174,.147),white)
loft('Helmet',[(1.433,0,-.103,.141,.161),(1.46,0,-.106,.154,.173),(1.514,0,-.096,.156,.179)],white)
loft('Helmet band',[(1.45,0,-.107,.151,.177),(1.487,0,-.099,.16,.184)],teal)
oval((0,.021,1.53),(.149,.115,.038),ink)
oval((0,.088,1.494),(.111,.04,.06),'384851')
for x in [-.070,0,.07]:oval((x,-.093,1.671),(.012,.061,.009),rubber)
for i in [-1,1]:oval((i*.132,-.085,1.438),(.024,.052,.075),ink)
# Rear lamp and trim are independent of wheel rotation.
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
batches={}
for o in list(bpy.context.scene.objects):
 obj=o.evaluated_get(deps)
 m=obj.to_mesh()
 m.calc_loop_triangles()
 ids=np.empty((len(m.loop_triangles),3),'i')
 m.loop_triangles.foreach_get('loops',ids.ravel())
 v=np.empty((len(m.vertices),3),'f')
 m.vertices.foreach_get('co',v.ravel())
 loop=np.empty(len(m.loops),'i')
 m.loops.foreach_get('vertex_index',loop)
 normals=np.empty((len(loop),3),'f')
 m.corner_normals.foreach_get('vector',normals.ravel())
 mat=np.array(obj.matrix_world)
 v=v@mat[:3,:3].T+mat[:3,3]
 normals=normals@np.linalg.inv(mat[:3,:3])
 normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-6)
 col=color(obj.data.materials[0].name)
 t=ids[:,::-1].ravel()
 batches.setdefault(o['group'],[]).append((v[loop[t]],normals[t],np.tile(col+[1.],(len(t),1))))
 obj.to_mesh_clear()
with (P/'online/scooter11.meshdata').open('wb') as f:
 for k in ['chassis','rear','front','rider']:
  xyz,n,c=[np.concatenate(ls) for ls in zip(*batches[k])]
  print('SCOOTER11',k,len(xyz)//3)
  np.array([len(xyz)],'<i4').tofile(f)
  for arr in [xyz,n]:(arr[:,[0,2,1]]*[1.,1.,-1.]).astype('<f4').tofile(f)
  c.astype('<f4').tofile(f)
for ob in bpy.context.scene.objects:
 if ob['group'] in ['rear','front']:ob.location+=Vector((0,-.555 if ob['group']=='rear' else .55,.222))
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Patrol11.blend'),compress=True)
