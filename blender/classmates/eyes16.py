"""A single curved disc per eye, driven by the same shape key as the closed face."""
import numpy as np
from closure import eye_coordinates

def colors(uv):
 x,y=uv.T
 x=(x-.105*y)/.033;y=y/.0315
 r=np.hypot(x,y)
 iris=np.clip(.45+.38*y+.29*(1.-r),0.,1.)[:,None]*np.array([.198,.405,.109])+[.037,.155,.049]
 iris*=1.-.30*np.clip((r[:,None]-.83)/.17,0.,1.)
 iris[np.hypot(x+.244,y+.091)<.525]=[.003,.004,.003]
 k=(x+.324)**2+(y-.162)**2
 iris+=np.exp(-96*k[:,None])*[.4,.438,.395]+.04*np.exp(-9*k[:,None])
 return r,np.maximum(.0,iris)**(1./2.2)

def helmet(m):
 # The static patrol mesh uses plain vertex colours. Refine just its eye triangles.
 import bpy
 v,n,c,b,w,f=m.data[0]
 uv=eye_coordinates(v)
 pick=(np.linalg.norm(uv,axis=1)[f].min(1)<.048)
 ids=f[pick]
 parts=[f[~pick]]
 p=v[ids];ns=n[ids];cs=c[ids];base=len(v)
 for j in range(2):
  def subdiv(a):
   h=(a+np.roll(a,-1,axis=1))*.5
   return np.concatenate([np.stack([a[:,i],h[:,i],h[:,i-1]],axis=1) for i in range(3)]+[h])
  p,ns,cs=map(subdiv,[p,ns,cs])
 p=p.reshape(-1,3);ns=m.normal(ns.reshape(-1,3));cs=cs.reshape(-1,4)
 dist,tone=colors(eye_coordinates(p))
 cs[dist<1,:3]=tone[dist<1]
 v=np.vstack([v,p]);n=np.vstack([n,ns]);c=np.vstack([c,cs])
 f=np.vstack([parts[0],base+np.arange(len(p)).reshape(-1,3)])
 m.data[:]=[[v,n,c,np.tile([2,0,0,0],(len(v),1)),np.tile([1.,0,0,0],(len(v),1)),f]]
 for ob in m.collection.objects:
  if not ob.name.startswith('Head /'):
   ob.hide_viewport=True;ob.hide_render=True
   continue
  new=bpy.data.meshes.new('Patrol smile')
  new.from_pydata(v.tolist(),[],f.tolist())
  new.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
  ca=new.color_attributes.new(name="Albedo",type='FLOAT_COLOR',domain='POINT')
  ca.data.foreach_set('color',np.column_stack([c[:,:3]**2.2,np.ones(len(c))]).astype('f').ravel())
  new.materials.append(m.cotton)
  ob.data=new

def apply(mesh,neutral,mouth,nodes,links,node,op,u,y,t,ramp):
 field=mesh.attributes.new(name='睁眼坐标',type='FLOAT_VECTOR',domain='POINT')
 uv=np.full_like(neutral,.5)
 uv[:112*83,:2]=eye_coordinates(neutral[:112*83])
 field.data.foreach_set('vector',uv.ravel())
 attr=node('Attribute',-2240,1100);attr.attribute_name='睁眼坐标'
 sep=node('SeparateXYZ',-2040,1100);links.new(attr.outputs['Vector'],sep.inputs[0])
 eye=node('Value',-2220,1460);eye.label='睁眼'
 drv=eye.outputs[0].driver_add("default_value").driver
 var=drv.variables.new();var.name='closure';var.type='SINGLE_PROP'
 var.targets[0].id_type='KEY';var.targets[0].id=mesh.shape_keys;var.targets[0].data_path=mouth.path_from_id('value')
 z='min(1,max(0,(closure-.446)/.384))'
 drv.expression=f'{z}**2*(3-2*{z})'
 pos={}
 def calc(name,a,b):
  depth=max([int((pin.node.location.x+2420)/180) for pin in (a,b) if hasattr(pin,'node')]+[0])
  pos[depth]=pos.get(depth,0)+1
  return op(name,a,b,-2240+180*depth,1850-182*pos[depth])
 def mul(a,b):return calc('MULTIPLY',a,b)
 def add(a,b):return calc('ADD',a,b)
 def sq(a):return mul(a,a)
 def interp(a,b):return add(mul(a,calc('SUBTRACT',1.,eye.outputs[0])),mul(b,eye.outputs[0]))
 def blend(a,b,f):
  out=node('MixRGB',max([q.node.location.x for q in (a,b,f) if hasattr(q,'node')])+200,1550)
  for j,val in enumerate([f,a,b]):
   if hasattr(val,'node'):links.new(val,out.inputs[j])
   else:out.inputs[j].default_value=(*val,1.)
  return out.outputs[0]
 x,z=sep.outputs[0],sep.outputs[1]
 qx=calc('DIVIDE',interp(mul(u,.043),add(x,mul(z,-.105))),interp(.043,.033))
 qy=calc('DIVIDE',interp(y,z),interp(.0064,.0315))
 d=add(sq(qx),sq(qy))
 links.new(d,ramp.inputs[0])
 iris=blend((.04,.155,.049),(.235,.56,.158),add(.6,mul(qy,.38)))
 black=calc('LESS_THAN',add(sq(add(qx,.244)),sq(add(qy,.091))),.525**2)
 pupil=blend(iris,(.003,.004,.003),black)
 glint=calc('EXPONENT',mul(-96.,add(sq(add(qx,.324)),sq(add(qy,-.162)))),0)
 iris=blend(pupil,(.55,.59,.49),glint)
 fade=calc('MINIMUM',1.,calc('MAXIMUM',0.,calc('DIVIDE',add(eye.outputs[0],-.27),.61)))
 links.new(blend((.01,.005,.008),iris,mul(sq(fade),add(3.,mul(-2.,fade)))),t.inputs[1])
