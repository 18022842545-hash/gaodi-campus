"""Sew both sleeve loops directly into the shoulder openings of the polo."""
import numpy as np
from math import pi

def sew(m,rows,colors,zs,white,navy,red):
 low=m.lod
 grid=np.array(rows);n=grid.shape[1]
 v=grid.reshape(-1,3);c=np.vstack(colors)
 faces=m.faces(len(grid),n)
 bones=np.zeros((len(v),4),'i');bones[:,0]=1
 weights=np.zeros((len(v),4),'f');weights[:,0]=1
 t=m.ease(.462,.768,v[:,2]);bones[:,1]=0;weights[:,0]=t;weights[:,1]=1.-t
 smooth=[]
 for s in (-1,1):
  h=4 if low else 13
  z1=np.searchsorted(zs,.932);z2=np.searchsorted(zs,1.068)
  center=(s*n//4)%n
  iz=faces[:,0]//n
  ix=faces[:,0]%n-center
  faces=faces[~((iz>=z1)&(iz<z2)&(ix>=-h)&(ix<h))]
  ids=[]
  for j in range(z1,z2):ids.append((j,-h))
  for i in range(-h,h):ids.append((z2,i))
  for j in range(z2,z1,-1):ids.append((j,h))
  for i in range(h,-h,-1):ids.append((z1,i))
  last=np.array([j*n+center+s*i for j,i in ids])
  start=v[last].copy();smooth.extend(last)
  # Uniform angular sampling at the cuff, resolved from a rounded rectangular armhole.
  phase=np.arange(len(last))*2*pi/len(last)-pi*(z2-z1)/len(last)
  u=np.sin(phase);f=np.cos(phase)
  axis=np.stack([s*u,1.075*f,.31*u],axis=-1)
  cuff=np.array([s*.349,0,.835])+axis*.114
  # Roll from the neckline across the shoulder, turning into the sleeve.
  ctrl1=start+np.stack([s*(.052+.009*u),-.013*f,-.032+.003*u],axis=-1)
  ctrl2=cuff+np.stack([-s*(.018+.004*u),.030*f,.071+.014*u],axis=-1)
  ts=np.linspace(0.,1.,7 if low else 18)[1:]
  sections=[]
  for t in ts:
   p=(1-t)**3*start+3*t*(1-t)**2*ctrl1+3*t*t*(1-t)*ctrl2+t**3*cuff
   p+=axis*(.0021*np.sin(phase*7+t*1.2)*np.sin(pi*t))[:,None]
   sections.append((p,white,.981,m.ease(.13,1.,t),t<.55))
  for z,r,tone,ao in [(.834,.114,white,.90),(.832,.115,white,.96),(.831,.115,red,1.),(.82,.115,red,1.),(.819,.115,white,1.),(.809,.115,white,1.),(.808,.115,navy,1.),(.799,.114,navy,.98),(.797,.113,navy,.92),(.796,.102,navy,.86),(.8,.093,navy,.71),(.808,.077,navy,.63),(.82,.054,navy,.55)]:
   sections.append((np.array([s*(.349+(.835-z)*.14),0,z])+axis*r,tone,ao,1.,False))
  for p,tone,ao,t,soft in sections:
   idx=len(v)+np.arange(len(p))
   # Face winding reverses across the mirrored armhole.
   quads=np.stack([last,np.roll(last,-1),np.roll(idx,-1),idx],axis=1)
   faces=np.vstack([faces,quads if s>0 else quads[:,::-1]])
   v=np.vstack([v,p])
   c=np.vstack([c,m.col(tone)*ao*(.974+.025*u[:,None])])
   arm=10 if s<0 else 13
   bones=np.vstack([bones,np.tile([1,arm,0,0],(len(p),1))])
   weights=np.vstack([weights,np.tile([1.-t,t,0.,0.],(len(p),1))])
   if soft:smooth.extend(idx)
   last=idx
 # Relax the former rectangle and match shading through the join.
 smooth=np.array(smooth)
 a,b=faces.ravel(),np.roll(faces,1,axis=1).ravel()
 count=np.maximum(1,np.bincount(a,minlength=len(v)))[:,None]
 for _ in range(5):
  buf=np.zeros_like(v)
  np.add.at(buf,a,v[b])
  v[smooth]=.52*v[smooth]+.48*(buf/count)[smooth]
  buf.fill(0);np.add.at(buf,a,c[b])
  c[smooth]=.56*c[smooth]+.44*(buf/count)[smooth]
  c[smooth]=np.maximum(c[smooth],m.col(white)*.852)
 ids,rev=np.unique(faces.ravel(),return_inverse=True)
 m.mesh('Polo / joined dropped sleeves',v[ids],rev.reshape(-1,4),c[ids],1,.74)
 m.data[-1][3][:]=bones[ids]
 m.data[-1][4][:]=weights[ids]
