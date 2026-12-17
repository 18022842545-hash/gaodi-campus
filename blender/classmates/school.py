"""Fan-made character study for the campus game. Blender Z up. Local +Y points forward."""
import bpy, numpy as np, sys, math
from pathlib import Path
from math import sin, cos, pi, tau, sqrt, exp
from mathutils import Vector, Matrix
P=Path(__file__).resolve().parent
OUT=P/'build/art/npc5'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
blocks=[]
lod=0
serial=0
data=[]
def col(s):
 return np.array([int(s[i:i+2],16)/255. for i in (0,2,4)],dtype='f')
def color(c):
 return col(c) if isinstance(c,str) else np.array(c,'f')
def ease(a,b,t):
 v=np.clip((t-a)/(b-a),0,1)
 return v*v*(3-2*v)
def mix(a,b,t):
 f=np.asarray(t).reshape(-1,1)
 return color(a)*(1-f)+color(b)*f
def normal(p):
 return p/np.maximum(1.e-8,np.linalg.norm(p,axis=-1,keepdims=True))
def mesh(name,v,f,c,b=2,tag=.76,flip=False):
 v=np.asarray(v,'f').reshape(-1,3)
 f=np.asarray(f,'i')
 if flip:f=f[:,::-1]
 assert len(f) and f.shape[1]==4 and f.max()<len(v)
 tri=np.vstack([f[:,[0,1,2]],f[:,[0,2,3]]])
 norms=np.zeros_like(v)
 ns=np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]])
 for j in range(3):np.add.at(norms,tri[:,j],ns)
 norms=normal(norms)
 cr=np.broadcast_to(color(c),(len(v),3)).copy()
 cr=np.clip(cr,.0,1.)
 if make_scene:
  obm=bpy.data.meshes.new(name)
  obm.from_pydata(v.tolist(),[],f.tolist())
  obm.update()
  obm.polygons.foreach_set("use_smooth",np.ones(len(f),dtype=bool))
  ca=obm.color_attributes.new(name="Albedo",type='FLOAT_COLOR',domain='POINT')
  rgba=np.column_stack([np.where(cr<.04045,cr/12.92,((cr+.055)/1.055)**2.4),np.ones(len(v))]).astype('f')
  ca.data.foreach_set('color',rgba.ravel())
  obj=bpy.data.objects.new(name,obm)
  collection.objects.link(obj)
  obj['joint']=b
  obm.materials.append(shiny if tag<.5 else cotton)
  obj.location.x=offsetX
  obj.location.y=offsetY
  if b==19:obj.hide_render=True;obj.hide_viewport=True
 bones=np.zeros((len(v),4),'i');weights=np.zeros((len(v),4),'f')
 bones[:,0]=b;weights[:,0]=1.
 z=v[:,2]
 def blend(other,low,high):
  t=ease(low,high,z);bones[:,1]=other;weights[:,1]=1-t;weights[:,0]=t
 if b in [4,7]:blend(b+1,.21,.36)
 if b in [10,13]:blend(b+1,.662,.849)
 if name.startswith("Arm /"):
  influence=1.-ease(.513,.736,z)
  bones[:,2]=16 if b==10 else 17
  weights[:,:2]*=1.-influence[:,None]
  weights[:,2]=influence
 if b==1:blend(0,.462,.768)
 if b==2 and name.startswith("Head /"):blend(1,1.044,1.146)
 data.append([v,norms,np.column_stack([cr,np.full(len(v),tag,'f')]),bones,weights,tri])
def faces(m,n,wrap=True):
 i=np.arange((m-1)*n).reshape(-1,n)
 j=np.roll(i,-1,axis=1)
 if not wrap:i=i[:,:-1];j=j[:,:-1]
 return np.stack([i,i+n,j+n,j],axis=2).reshape(-1,4)
def grid(name,v,c,b=2,tag=.76,wrap=True,flip=False):
 v=np.array(v,'f')
 mesh(name,v,faces(len(v),v.shape[1],wrap),c,b,tag,flip)
def segments(n):
 return max(6,round(n*.42)) if lod else n
def ball(name,p,r,c,b=2,tag=.76,n=20,m=12,turn=0,transform=None):
 n=segments(n);m=segments(m)
 t=np.linspace(-pi/2+.002,pi/2-.002,m+1)
 a=np.arange(n)*tau/n
 y=np.cos(t)[:,None]
 u=np.stack([y*np.sin(a),y*np.cos(a),np.sin(t)[:,None]+np.zeros(n)],axis=2)
 if transform is not None:u=transform(u)
 v=u*np.array(r)
 if turn:v=v@np.array(Matrix.Rotation(turn,3,'Y')).T
 v+=np.asarray(p)
 if callable(c):c=c(u.reshape(-1,3),v.reshape(-1,3))
 grid(name,v,c,b,tag)
def tube(name,points,r,c,b=2,tag=.76,n=10):
 n=segments(n);rows=[]
 ps=list(map(Vector,points))
 for i,p in enumerate(ps):
  d=(ps[min(i+1,len(ps)-1)]-ps[max(0,i-1)]).normalized()
  if i==0:u=d.orthogonal().normalized()
  v=d.cross(u).normalized()
  u=v.cross(d).normalized()
  w=r if isinstance(r,(float,int)) else r[i]
  rows.append([p+w*(u*cos(j*tau/n)+v*sin(j*tau/n)) for j in range(n)])
 grid(name,rows,c,b,tag,True,True)
def loft(name,rows,c,b,n=44,fold=.0,tag=.77):
 n=segments(n)
 v=[]
 for z,x,y,r,d in rows:
  def point(a):
   k=1+fold*(.022*sin(a*7+z*9)+.019*sin(a*5-z*12)+.012*sin(a*11+z*19))
   return (x+r*k*sin(a),y+d*k*cos(a),z+fold*.003*sin(4*a+z*11))
  v.append([point(i*tau/n) for i in range(n)])
 if callable(c):
  xyz=np.array(v).reshape(-1,3)
  xyz[:,2]=xyz[:,2].reshape(-1,n).mean(axis=1).repeat(n)
  c=c(xyz)
 grid(name,v,c,b,tag)
def span(name,a,b,r,c,j=2,tag=.76):
 a=np.array(a);b=np.array(b)
 w=np.array(Vector((0,0,1)).rotation_difference(Vector(b-a).normalized()).to_matrix())
 d=np.linalg.norm(b-a)
 ball(name,(a+b)*.5,(1,1,1),c,j,tag,22,12,transform=lambda u:(u*[r,r,d*.5+r*.58])@w.T)
def smoothmat(n,rough):
 m=bpy.data.materials.new(n)
 if bpy.app.version < (5,0,0):m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 color_node=m.node_tree.nodes.new('ShaderNodeVertexColor');color_node.layer_name='Albedo'
 m.node_tree.links.new(color_node.outputs[0],bs.inputs['Base Color'])
 bs.inputs['Roughness'].default_value=rough
 return m
cotton=smoothmat('Sunlit / soft cotton',.71)
shiny=smoothmat('Glass / eyes',.22)
milk='fff7db'; navy='193660'; red='d73f4a'; shirt='f7fbff';gold='ffcf43';ink='182436'
honey=['ffc334','ffcd48','9ae3c3','ffbf36','ffc138','ffbdcc','ffb83c','ffca49','ffc239']
sys.path.insert(0,str(P))
from reference_head import build as make_face
from reference_uniform import build as make_body
def head(uid):
 start=len(data)
 make_face(sys.modules[__name__],uid)
 # Pivot the corners higher than the centre so the resting face still smiles.
 for v,n,c,b,w,f in data[start:]:
  amount=(w*(b==18)).sum(1)*np.minimum(1.,(v[:,0]/.087)**2)
  w[b==18]-=np.broadcast_to(amount[:,None],w.shape)[b==18]
  b[:,3]=19
  w[:,3]=amount
def uniform(uid):make_body(sys.modules[__name__],uid)
def book():
 for sign in [-1,1]:
  for i in range(3):
   ys=[.365,.499];xs=[.0,.169]
   def pt(x,y):
    return (x*sign,y,.971-(y-.365)*.69+.024*(x/.165)+i*.006)
   grid('Book / open pages',[[pt(x,y) for x in xs] for y in ys],['255567','f6dfc3','fff6df'][i],1,.76,False)
  for j in range(5):
   p=np.array(pt(.02,.387+.019*j))+[0,0,.002]
   q=np.array(pt(.143,.387+.019*j))+[0,0,.002]
   tube('Book / text',[p,q],.0018,'708595',1)
def combined():
 blocks=list(zip(*data))
 offsets=np.cumsum([0]+[len(s) for s in blocks[0]])
 result=[np.vstack(k) for k in blocks[:5]]
 result.append(np.vstack([v+offsets[i] for i,v in enumerate(blocks[5])]))
 return result
def pack(stream):
 v,n,c,b,w,f=combined()
 assert len(f)>0 and np.isfinite(v).all() and f.max()<len(v)
 np.asarray([len(v),f.size],'<i4').tofile(stream)
 for a in [v,n]:(a[:,[0,2,1]]*[1,1,-1]).astype('<f4').tofile(stream)
 c.astype('<f4').tofile(stream)
 b.astype('<i4').tofile(stream)
 w.astype('<f4').tofile(stream)
 # Only the front face carries these rest coordinates; skinning cannot detach the curves.
 uv=np.zeros((len(v),2),'f')
 on=(b[:,0]==2)&(v[:,1]>.031)&(c[:,3]>.84)
 uv[on]=v[on][:,[0,2]]
 uv.astype('<f4').tofile(stream)
 f[:,[0,2,1]].astype('<i4').tofile(stream)
 print('POND',uid,lod,len(v),len(f),flush=True)
def create(uid0,level=0,scene=True):
 global uid,lod,make_scene,offsetX,offsetY,collection
 uid=uid0;lod=level;make_scene=scene
 data.clear()
 offsetX=(uid%4-1.5)*1.06;offsetY=-1.32*(uid//4)
 if scene:
  collection=bpy.data.collections.new('Pond %02d'%uid)
  bpy.context.scene.collection.children.link(collection)
 if uid==8:book()
 else:
  head(uid)
  uniform(uid)
  from ribbon16 import add
  add(sys.modules[__name__],uid)
if __name__=='__main__':
 with (OUT/'pupils.meshdata').open('wb') as file:
  for level in [0,1]:
   for i in range(8):
    create(i,level,level==0)
    pack(file)
    if i==0:
     from closure import save
     save(sys.modules[__name__],level)
  create(8,0,False);pack(file)
 bpy.ops.wm.save_as_mainfile(filepath=str(P/'Uniforms.blend'),compress=True)
