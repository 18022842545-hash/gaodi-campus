"""Shape matched to the supplied school uniform portrait; Z up and face toward +Y."""
from math import pi, sin,cos,sqrt,tau
import numpy as np

def build(mod,uid):
 ball,tube,grid,mix,ease=mod.ball,mod.tube,mod.grid,mod.mix,mod.ease
 tint=mod.honey[uid]
 z0=1.238
 # One continuously skinned surface from mouth edge, over forehead/cheeks, to the nape.
 def profile(z):
  cap=np.sqrt(np.maximum(0.,1.-np.maximum(.0,(z-1.289)/.156)**2))
  base=np.sqrt(np.maximum(.0,1.-np.maximum(0.,(1.074-z)/.043)**2))
  rx=(.169+.025*ease(1.207,1.033,z)+.005*np.exp(-((z-1.29)/.056)**2))*cap*base
  ry=(.177+.012*ease(1.19,1.04,z))*cap*base
  cy=-.004+.022*ease(1.285,1.107,z)
  return rx,ry,cy
 def facial(r,a):
  # Elliptical aperture, fuller at the upper corners, narrow scoop at the lower jaw.
  v=np.sin(a); w=np.cos(a)
  rb=np.arcsin(1./np.sqrt((w/(.535+.17*v))**2+(v/.488)**2))
  t=rb+(pi-rb)*r
  dz=np.sin(t)*v
  z=z0+.207*dz
  cr=np.maximum(.00001,np.sqrt(np.maximum(.0,1.-dz**2)))
  rx,ry,cy=profile(z)
  x=np.sin(t)*w/cr*rx
  y=np.cos(t)/cr*ry+cy
  chin=np.exp(-((z-1.134)/.049)**2)*.023-.010*np.exp(-((z-1.081)/.036)**2)
  muzzle=.012*np.exp(-((z-1.312)/.051)**2)
  y+=np.maximum(0.,np.cos(t)/cr)**3*(chin+muzzle)
  y+=.0098*np.exp(-((r-.019)/.031)**2)
  z+=.014*np.maximum(0.,-v)**4*w*w*np.exp(-(r/.12)**2)+.014*w**4*np.exp(-(r/.18)**2)
  y+=.008*abs(w)**3*np.exp(-(r/.066)**2)
  return np.stack([x,y,z],axis=-1)
 start=len(mod.data)
 n=48 if mod.lod else 112;m=mod.segments(83)
 a=tau*np.arange(n)/n
 r=np.r_[0.,.0024,.005,.008,.012,.016,.021,.027,.033,.041,.05,.061,np.linspace(.075,.9995,m-12)]
 v=facial(r[:,None],a[None,:])
 x,y,z=v.reshape(-1,3).T
 # Warm soft AO around lip and neckline.
 shade=1.-.112*ease(1.135,1.04,z)-.038*ease(.15,-.085,y)-.138*np.exp(-((z-1.082)/.026)**2)*ease(.108,.20,y)
 cc=mix(tint,'632d1b',np.exp(-(r.repeat(n)/.00235)**2))*shade[:,None]
 grid('Head / continuous crown to lip',v,cc,2,.89,True,True)
 data=mod.data[-1]
 blend=(1-ease(.005,.12,r)).repeat(n)
 # Hold the brow and crescent still even when the lip closes almost completely.
 rim_height=np.interp(np.abs(x),[0.,.034,.05,.063,.08,.095,.115],[1.334,1.331,1.325,1.317,1.305,1.291,1.27])
 blend*=1.-ease(rim_height,rim_height+.016,z)
 blend[:n]=1.
 u=(np.abs(x)-.080)/.043
 mask=(np.abs(u)<1.06)&(abs(z-(1.365-.026*u**2-.009*u))<.008)&(y>.031)
 blend[mask]=0.
 assert not np.any(blend[mask]>.001)
 data[3][:,2]=18;data[4][:,:2]*=(1.-blend)[:,None];data[4][:,2]=blend
 # The throat recedes behind the teeth. Contract it with the lip while speaking.
 edge=v[0]
 def inside(amount,depth):
  e=edge.copy()
  e[:,0]*=amount
  e[:,2]=z0+(edge[:,2]-z0)*amount
  e[:,1]=.177-depth+(edge[:,1]-.177)*amount**2
  return e
 rims=[(1.,.0,'b4692b'),(.998,.002,'994423'),(.993,.005,'873626'),(.987,.011,'782b27'),(.975,.023,'62241e'),(.946,.042,'531e1d'),(.9,.067,'451819'),(.78,.091,'391616'),(.51,.119,'311316'),(.002,.134,'271213')]
 grid('Mouth / interior',[inside(k,d) for k,d,c in rims],np.repeat([mod.col(c) for k,d,c in rims],n,axis=0),18,.58,True,False)
 from smile import dentition
 dentition(mod)
 from closure import closed_skin,finish
 finish(mod,start,closed_skin(mod,profile,v,a,r),n)
