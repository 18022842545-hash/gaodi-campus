"""Surface nets on a smooth union of curved, tapered fingertip volumes."""
import numpy as np
from functools import lru_cache
@lru_cache(maxsize=2)
def shape(low):
 step=.0099 if low else .0048
 grid=np.moveaxis(np.mgrid[.268:.47:step,-.08:.181:step,.313:.648:step],0,-1)
 def sdf(a,b,r,t):
  rel=grid-a;d=np.array(b)-a
  h=np.clip((rel@d)/(d@d),0.,1.)
  return np.linalg.norm(rel-h[...,None]*d,axis=-1)-(r+(t-r)*h)
 def join(a,b,k):return np.minimum(a,b)-np.maximum(.0,k-abs(a-b))**2/(4*k)
 def ellipse(p,d):
  return (np.linalg.norm((grid-p)/d,axis=-1)-1.)*min(d)
 val=ellipse([.369,.033,.473],[.043,.068,.071])
 # Smooth union from wrist to mid-forearm, skinned into the cuff anchor.
 z=grid[...,2]
 radius=np.interp(z,[.48,.507,.535,.57,.591,.60,.613],[.037,.046,.053,.066,.071,.07,.047])
 cy=np.interp(z,[.49,.54,.59,.613],[.034,.031,.022,.019])
 wrist=np.sqrt((grid[...,0]-.371)**2+((grid[...,1]-cy)/1.02)**2)-radius
 wrist=np.maximum(wrist,np.maximum(.475-z,z-.614))
 val=join(val,wrist,.016)
 for k in range(4):
  y=.031+(k-1.5)*.032
  z=[.37,.349,.341,.351][k]
  tip=[.353,y+(k-1.5)*.005,z]
  joint=[.367,y+(k-1.5)*.002,.397+.23*(z-.35)]
  initial=[.371,y*.9+.004,.451]
  d=join(sdf(initial,joint,.017,.0142),sdf(joint,tip,.0142,.0128),.005)
  val=join(val,d,.008 if k==0 else .005)
 val=join(val,sdf([.368,.077,.507],[.353,.13,.428],.025,.015),.018)
 # One vertex in each crossing cell, average all of that cell's edge intersections.
 total=np.zeros_like(grid);count=np.zeros_like(val)
 quads=[]
 for axis in range(3):
  end=np.roll(val,-1,axis)
  start_id=np.argwhere((val<0)!=(end<0))
  ids=tuple(start_id.T)
  v=grid[ids].copy()
  v[:,axis]+=step*val[ids]/(val[ids]-end[ids])
  a,b=np.eye(3,dtype=int)[[(axis+1)%3,(axis+2)%3]]
  patch=np.array([start_id,start_id-a,start_id-a-b,start_id-b]).transpose(1,0,2)
  reverse=val[ids]>0
  patch[reverse]=patch[reverse,::-1,:]
  for q in patch.transpose(1,0,2):
   ijk=tuple(q.T);total[ijk]+=v;count[ijk]+=1
  quads.append(patch)
 cells=count>0
 pts=total[cells]/count[cells,None]
 numbers=np.full(val.shape,-1,int);numbers[cells]=np.arange(len(pts))
 faces=numbers[tuple(np.vstack(quads).transpose(2,0,1))]
 assert faces.min()>=0
 edges=np.column_stack((faces.ravel(),np.roll(faces,1,axis=1).ravel()))
 for j in range(3):
  k=edges if j%2==0 else edges[:,::-1]
  avg=np.zeros_like(pts);np.add.at(avg,k[:,0],pts[k[:,1]])
  pts=.54*pts+.46*avg/np.bincount(k[:,0])[:,None]
 # Cup the inner palm and curve the finger pads along the belly.
 x,y,z=pts.T
 cup=np.exp(-((z-.457)/.057)**2)
 inner=np.clip((.391-x)/.056,0,1)
 pts[:,0]+=.0149*cup*inner-(y-.036)*.102-.0028*np.clip((y-.072)/.045,0,1)
 pts[:,0]-=.0037*np.clip((.012-y)/.028,0,1)*np.clip((.427-z)/.04,0,1)+.001*np.clip((y-.055)/.021,0,1)+.01025*np.clip((y-.092)/.036,0,1)
 pts[:,0]+=.0005*np.clip((.416-z)/.039,0,1)
 pts[:,0]+=(y-.036)*.102*np.clip((z-.513)/.05,0,1)
 # Extend the same boundary loop up the arm so there is no second skin at the wrist.
 keep=grid[cells][:,2]<.565
 faces=faces[keep[faces].all(axis=1)]
 ids,inv=np.unique(faces.ravel(),return_inverse=True)
 pts=pts[ids];faces=inv.reshape(-1,4)
 pairs=np.column_stack([faces.ravel(),np.roll(faces,-1,axis=1).ravel()])
 _,ind,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
 rim=pairs[ind[count==1]]
 idx=np.unique(rim)
 assert len(idx)==len(rim)
 theta=np.arctan2(pts[idx,0]-.371,pts[idx,1]-.026)
 link=np.searchsorted(idx,rim)
 last=idx
 rings=[(.577,.371,.024,.067),(.59,.37,.022,.071),(.615,.37,.019,.077),
        (.652,.37,.014,.083),(.69,.368,.007,.089),(.72,.365,0,.092),
        (.735,.364,.0,.093),(.747,.362,0,.094),(.758,.359,0,.095),
        (.77,.356,.0,.094),(.80,.352,0,.098),(.84,.34,0,.092),
        (.88,.325,0,.079),(.94,.299,0,.065),(.987,.277,0,.056)]
 for k,(z,x,y,r) in enumerate(rings):
  if low and k in [1,4,6,8,9,12]:continue
  loop=np.stack([x+r*np.sin(theta),y+1.02*r*np.cos(theta),np.full(len(idx),z)],axis=-1)
  new=len(pts)+np.arange(len(loop))
  a,b=link.T
  faces=np.vstack([faces,np.stack([last[b],last[a],new[a],new[b]],axis=-1)])
  pts=np.vstack([pts,loop]);last=new
 return pts,faces
def hand(m,sign,j):
 p,f=shape(m.lod)
 tint=m.mix('534f40',m.honey[m.uid],m.ease(.493,.57,p[:,2]))
 m.mesh('Hand / sculpted five fingers',p*[sign,1.,1.],f,tint,j,.89,sign<0)

 b,w=m.data[-1][3:5]
 t=m.ease(.498,.568,p[:,2])
 cuff=1.-m.ease(.513,.736,p[:,2])
 b[:,1]=j-1;b[:,2]=16 if j==12 else 17
 upper=m.ease(.662,.849,p[:,2])
 b[:,3]=j-2
 w[:,0]=1.-t;w[:,1]=t*(1.-cuff)*(1.-upper);w[:,2]=t*cuff;w[:,3]=t*(1.-cuff)*upper
