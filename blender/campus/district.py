"""Roads, urban silhouettes and a tree belt beyond the campus boundary."""
from pathlib import Path
import bpy, json, math, random
from mathutils import Vector as V
from math import sin,cos,pi
import numpy as np
root=Path(__file__).resolve().parent
meta=json.loads((root/'district.json').read_text('utf8'))
scene=bpy.context.scene
def link(label,me):
 o=bpy.data.objects.new(label,me);scene.collection.objects.link(o);return o
def mat(name):
 m=bpy.data.materials.new(name);m.use_nodes=True
 n=m.node_tree.nodes;link=m.node_tree.links.new
 p=n.get('Principled BSDF')
 p.inputs['Roughness'].default_value=.73
 color=n.new('ShaderNodeVertexColor');color.layer_name='Paint';link(color.outputs[0],p.inputs['Base Color'])
 return m
base=mat('Beyond | City')
def make(name,v,f,colors):
 v=np.asarray(v,dtype='f');f=np.asarray(f,dtype='i')
 me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
 me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel())
 me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype='i'))
 me.materials.append(base);me.update()
 paint=me.color_attributes.new(name='Paint',type='BYTE_COLOR',domain='CORNER')
 c=np.ones((len(f),4),dtype='f');c[:,:3]=np.clip(colors,0,1)
 paint.data.foreach_set('color_srgb',np.repeat(c,f.shape[1],axis=0).ravel())
 return me
models={}
with np.load(root/'district.npz') as data:
 for key,x,y,z,theta,scale,_ in meta['instances']:
  if key.startswith(('10_tower','10_far')) and round(x*12+y*19)%6:continue
  if key in ('10_bollard','10_lamp','10_sign') and abs(x+24)<33 and -184<y<-165:continue
  if key not in models:
   c=data[key+'c'][:,:3]/255
   if key.startswith(('10_house','10_shop','10_far','10_tower')):
    c*=.7 if key.startswith('10_house') else .79
    c[data[key+'c'][:,3]==209]*=.746
   elif key=='10_Roads':c*=.81
   models[key]=make(key,data[key+'v']*.001,data[key+'f'],c)
  o=link(key,models[key]);o.location=(x,y,z);o.rotation_euler.z=theta
  o.scale=scale if isinstance(scale,list) else [float(scale)]*3
  if key.startswith(('10_tower','10_far')):o.scale.z*=.55
  elif key.startswith('10_house'):o.scale.z*=.38 if -50<x<537 and 230<y<493 else .72
# Far stands use multiple layers of asymmetrical lobes. The near trees are separate instances.
rng=random.Random(12371);u=rng.uniform
forest=[]
for i in range(12):
 v=[];f=[];c=[]
 green=rng.choice([(.23,.314,.136),(.242,.354,.175),(.196,.268,.135),(.29,.36,.16),(.225,.324,.187)])
 def clump(x,y,z,r,h,n,trunk=False):
  start=len(v);loops=4 if not trunk else 2
  for j in range(loops):
   for k in range(n):
    a=(k+j*.33)*2*pi/n;rad=r*(1 if trunk else [.52,1,.81,.28][j]*u(.7,1.3))
    v.append((x+cos(a)*rad,y+sin(a)*rad,z+h*((j/(loops-1))+(0 if trunk else u(-.1,.1)))))
   if j:
    for k in range(n):
     t=start+(j-1)*n;f.append([t+k,t+(k+1)%n,t+n+(k+1)%n,t+n+k])
     c.append((.197,.168,.128) if trunk else np.array(green)*u(.79,1.17)*(.74+.095*j))
  for j in range(1,n-1):
   t=start+(loops-1)*n;f.append([t,t+j,t+j+1,t]);c.append(green)
 clump(0,0,-.08,.023,.77,6,True)
 for j in range(7):
  a=2*pi*j/7;r=u(.122,.245)
  clump(cos(a)*r,sin(a)*r,u(.32,.55),u(.146,.23),u(.27,.413),7)
 clump(0,0,.478,.241,.529,8)
 # Triangulate caps and rings, with a single tip per crown.
 faces=[];paint=[]
 for (a,b,d,e),rgb in zip(f,c):
  faces.append((a,b,d));paint.append(rgb)
  if a!=e:faces.append((a,d,e));paint.append(rgb)
 forest.append(make('Ridge birch',v,faces,paint))
for j,(x,y,z,h,kind) in enumerate(meta['trees']):
 if abs(x)>890 or abs(y)>730:
  if j%3:continue
 o=link('Perimeter grove',rng.choice(forest));o.location=(x,y,z);o.rotation_euler.z=u(0,6.28)
 o.scale=(h*u(1.2,1.85),h*u(1.25,1.89),h)
 if abs(x)>545 or abs(y)>262:
  if j%3:
   z0=rng.choice(forest)
   for az in (.25,2.7,4.82):
    b=link('Grove understory',z0)
    b.location=(x+cos(az)*h*.55,y+sin(az)*h*.57,z-.65)
    b.scale=(h*1.28,h*1.29,h*u(.47,.94));b.rotation_euler.z=az
# Brick plinths, powder coated bars, three gate openings and their small sentry huts.
vertices=[];faces=[];colors=[]
def box(pos,angle,l,w,height,col):
 x,y,z=pos;ca=cos(angle);sa=sin(angle);k=len(vertices)
 vertices.extend((x+ca*a*l/2-sa*b*w/2,y+sa*a*l/2+ca*b*w/2,z+t*height/2) for t in (-1,1) for b in (-1,1) for a in (-1,1))
 faces.extend([tuple(k+t for t in q) for q in [(2,3,1,0),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]])
 colors.extend([col]*6)
coords=meta['outline'];gates=[(-23.72,-168.59,0),(444.4,41.7,1.61),(-288.1,166.7,pi)]
cream=(.738,.705,.636);slate=(.199,.239,.248);iron=(.146,.157,.157);brick=(.47,.223,.178)
for p,q in zip(coords,coords[1:]):
 a,b=V(p),V(q);d=b-a;ang=math.atan2(d.y,d.x)
 count=round(d.length/3.4);gap=d.length/count
 for j in range(count):
  x,y=a.lerp(b,(j+.5)/count)
  if min(math.hypot(x-gx,y-gy) for gx,gy,_ in gates)<7.8:continue
  box((x,y,.247),ang,gap,.245,.54,cream)
  for z in (.641,1.78,2.05):box((x,y,z),ang,gap,.054,.058,iron)
  xx,yy=a.lerp(b,j/count)
  box((xx,yy,1.109),ang,.357,.375,2.24,cream);box((xx,yy,2.24),ang,.434,.444,.107,slate)
  for h in range(1,16):
   xx,yy=a.lerp(b,(j+h/16)/count);box((xx,yy,1.302),ang,.031,.03,1.65,iron)
for gx,gy,ang in gates:
 def local(x,y,z,l,w,h,col):
  box((gx+x*cos(ang)-y*sin(ang),gy+x*sin(ang)+y*cos(ang),z),ang,l,w,h,col)
 for sign in (-1,1):
  local(sign*4.46,0,1.591,.583,.587,3.205,cream)
  local(sign*4.46,0,3.249,.72,.74,.124,slate)
 for i in range(48):local(-4.11+i*.175,0,.874,.033,.074,1.71,iron)
 local(0,0,1.65,8.34,.086,.134,slate)
 local(6.32,1.72,.487,2.71,2.48,1.01,brick)
 local(6.32,1.72,1.68,2.65,2.42,1.47,slate)
 for z in (.93,2.16,2.41):local(6.32,1.72,z,2.79,2.57,.092,cream)
 for i in range(14):
  local(6.32,1.72+(i-6.5)*.218,2.84-abs(i-6.5)*.045,3.216,.243,.138,slate)
link('Campus fence',make('Rails',vertices,faces,colors))
print('DISTRICT READY',len(faces),flush=True)
