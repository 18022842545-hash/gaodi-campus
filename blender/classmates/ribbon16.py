"""Cloth loops sewn at a shared crown vertex. One set of shapes per LOD."""
import numpy as np
from math import tau,pi,sin,cos
palette={1:'d02d48',3:'f58aaf',5:'414778',7:'cf2645'}
def add(m,uid):
 if uid not in palette:return
 color=palette[uid]
 v=m.data[0][0]
 i=np.argmin(np.linalg.norm(v-[.091,.048,1.414],axis=1))
 out=np.array([.507,.248,.825]);out/=np.linalg.norm(out)
 along=np.array([.85,0,-.522]);along/=np.linalg.norm(along)
 up=np.cross(out,along)
 centre=v[i]+out*.022
 # Ears splay above the tangent to the crown, with a concave stitched fold inside each one.
 for s in [-1,1]:
  rows=[];cs=[]
  a=np.arange(10 if m.lod else 24)*tau/(10 if m.lod else 24)
  for t,r in [(0,.32),(.2,.52),(.57,.86),(.82,1.),(.94,.97),(1.,.86),(1.025,.57),(1.012,.23),(.982,.01)]:
   h=r*(.038*np.sin(a))
   depth=r*(.022*np.cos(a)-.006*np.cos(3*a))*(.7+.3*t)
   delta=(.008+.075*t)*s
   p=centre+along*delta+np.outer(h+.018*t,out)+np.outer(depth-.005*t,up)
   rows.append(p)
   cs.extend(m.col(color)*(.88+.093*np.sin(a)-.19*np.cos(4*a)*(1-t)*.7-.16*(t>1))[:,None])
  m.grid('Ribbon / gathered wing',rows,cs,2,.665,True,s>0)
 m.ball('Ribbon / wrapped knot',centre,(.022,.025,.024),color,2,.665,18,12)
 m.ball('Ribbon / tucked base',v[i]+out*.005,(.019,.021,.016),color,2,.665,12,8)
 print('BOW',uid,m.lod,i, np.round(v[i],4),np.round(m.closed_head[0][i],4))
