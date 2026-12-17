"""One closed-mouth target shared by Godot, the Blender key and the helmeted rider."""
import numpy as np

def contour(z):
 # Open height, resting height, transverse scale, fore/aft scale, centre line.
 src=np.array([[1.03,1.03,.935,.96,.009],[1.075,1.073,.946,.922,.007],
 [1.113,1.111,.91,.896,.01],[1.169,1.166,.851,.842,.024],
 [1.215,1.202,.755,.823,.04],[1.258,1.235,.68,.785,.057],
 [1.302,1.26,.659,.764,.065],[1.348,1.293,.677,.76,.07],
 [1.384,1.322,.72,.766,.074],[1.42,1.354,.78,.79,.074],
 [1.445,1.381,.82,.815,.074]])
 xs=src[:,0];v=src[:,1:];d=np.gradient(v,xs,axis=0)
 j=np.clip(np.searchsorted(xs,z)-1,0,len(xs)-2)
 h=(xs[j+1]-xs[j])[...,None];t=(z[...,None]-xs[j,None])/h
 return np.moveaxis((1-t)**2*((1+2*t)*v[j]+h*t*d[j])+t*t*((3-2*t)*v[j+1]+(t-1)*h*d[j+1]),-1,0)

def compact(m,profile,x,y,z):
 Z,w,d,mid=contour(z);cy=profile(z)[2]
 X=x*w*(1.+.052*m.ease(1.125,1.263,z))
 Y=(y-cy)*d+mid
 Z+=.009*m.ease(1.158,1.445,z)
 front=m.ease(.025,.12,y)
 Y+=front*(.012*np.exp(-((Z-1.238)/.034)**2-(X/.074)**2)-.001*np.exp(-((Z-1.177)/.046)**2-(X/.117)**2))
 return np.stack([X,Y,Z],axis=-1)

def eye_coordinates(v):
 x,y,z=v.T
 dx=abs(x)-.066
 dy=.1695-y
 dz=z-1.301
 qy=-.185*dx+.963*dz+.198*dy
 qx=.73*dx+.683*dy
 return np.stack([np.where(dy>.097,np.maximum(qx,.061),qx),qy],axis=1)

def closed_skin(m,profile,v,a,r):
 # Opposite samples at the rim share *identical* coordinates. Interpolate to
 # the resting ellipsoid, keeping the inked part of the forehead untouched.
 x,y,z=v.transpose(2,0,1).copy()
 u=np.cos(a)
 line_x=.073*u
 line_z=1.258+.0055*u*u
 h=.151-.122*m.ease(-.035,.794,np.sin(a))
 k=(1.-m.ease(.0024,h,r[:,None]))*(1.-.045*np.minimum(1.,.087/np.maximum(.01,abs(z[0]-line_z))))
 k[0]=1.
 x+=k*(line_x-x)
 z+=k*(line_z-z)
 def front(x,z):
  rx,ry,cy=profile(z)
  y=cy+ry*np.sqrt(np.maximum(.0,1-(x/np.maximum(.001,rx))**2))
  y+=.009*np.exp(-((z-1.256)/.041)**2-(x/.089)**2)
  return y
 face_y=front(x,z)
 # Remove the raised chin and lip on contraction, fade to the original nape.
 f=m.ease(.018,.082,y)*m.ease(1.048,1.121,z)
 y+=(face_y-y)*f
 out=compact(m,profile,x,y,z)
 out[0]=out[0,np.minimum(np.arange(len(a)),(-np.arange(len(a)))%len(a))]
 eps=.0001
 def surf(x,z):return compact(m,profile,x,front(x,z),z)
 nd=m.normal(np.cross(surf(x,z+eps)-surf(x,z-eps),surf(x+eps,z)-surf(x-eps,z)))
 # Raise the actual skin, including on the low-detail mesh. No separate eyeball.
 uv=eye_coordinates(out.reshape(-1,3))
 cap=np.maximum(0.,1.-.79*(((uv[:,0]-.105*uv[:,1])/.033)**2+(uv[:,1]/.0315)**2))
 out+=nd*(.0074*cap.reshape(x.shape)**2)[:,:,None]
 m.rest_normals=(nd.reshape(-1,3), (1.-m.ease(.0,.17,cap[:,None]))*m.ease(.076,.117,y).reshape(-1,1)*m.ease(1.115,1.17,z).reshape(-1,1))
 return out.astype('f')

def finish(m,start,closed,n):
 # Internal surfaces retract behind the sealed edge. Crowns retain their
 # complete dimensions and translate into the skull instead of collapsing.
 rest=[];normal=[]
 for i,(v,nrm,c,b,w,tri) in enumerate(m.data[start:]):
  q=v.copy()
  if i==0:q=closed.reshape(-1,3).copy()
  elif i==1:
   walls=q.reshape(-1,n,3)
   for j,row in enumerate(walls):
    t=j/(len(walls)-1.)
    row[:]=closed[0]
    row[:,1]-=.135*t
    row[:,0]*=1.-.98*t
    row[:,2]+=(1.23-row[:,2])*t
  else:
   q[:,1]-=.078
   q[:,2]+=-.062 if q[:,2].mean()>1.24 else .064
  if i<2:
   ns=np.zeros_like(q)
   f=np.cross(q[tri[:,1]]-q[tri[:,0]],q[tri[:,2]]-q[tri[:,0]])
   for j in range(3):np.add.at(ns,tri[:,j],f)
   ns=m.normal(ns)
   bad=np.linalg.norm(ns,axis=1)<.5
   ns[bad]=nrm[bad]
   if i==0:
    nd,f=m.rest_normals
    ns=m.normal(ns*(1.-f)+nd*f)
    # Smooth across the two coincident lip edges.
    ns[:n]=m.normal(ns[:n]+ns[(-np.arange(n))%n])
  else:ns=nrm
  rest.append(q);normal.append(ns)
 m.closed_head=np.vstack(rest),np.vstack(normal)

def save(m,level):
 # Original pupils.meshdata layout stays unchanged. Only two shared head targets.
 with (m.OUT/('smile16_%d.meshdata'%level)).open('wb') as f:
  for a in m.closed_head:(a[:,[0,2,1]]*[1,1,-1]).astype('<f4').tofile(f)


def neckline(m,begin):
 # Carry the yoke and collar with the compact head. The rest of the body is unchanged.
 rest=[m.closed_head[0]];norm=[m.closed_head[1]]
 for v,n,c,b,w,tri in m.data[begin:]:
  q=v.copy();x,y,z=v.T
  k=m.ease(.951,1.11,z)*(1.-m.ease(.21,.382,abs(x)))
  q[:,0]*=1.-.132*k
  q[:,1]*=1.-.108*k
  q[:,2]+=.014*k
  ns=np.zeros_like(v)
  f=np.cross(q[tri[:,1]]-q[tri[:,0]],q[tri[:,2]]-q[tri[:,0]])
  for j in range(3):np.add.at(ns,tri[:,j],f)
  rest.append(q);norm.append(m.normal(ns))
 m.closed_head=np.vstack(rest),np.vstack(norm)
