"""Phase driven student animation. Joint positions in metres, Blender Z up."""
from math import sin,cos,pi,tau,sqrt,acos
import numpy as np
from scipy.spatial.transform import Rotation
def ease(a,b,x):
 t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)
def rot(k,r):return Rotation.from_rotvec(np.eye(3)[k]*r).as_matrix()
V=lambda *x:np.array(x,dtype='d')
def av(a):
 a=np.array(a);return a/np.linalg.norm(a)
def aim(u,v):
 u=av(u);v=av(v);w=np.cross(u,v)
 return Rotation.from_rotvec(av(w)*acos(float(np.clip(np.dot(u,v),-1,1)))).as_matrix() if np.linalg.norm(w)>.000001 else np.eye(3)
def ik(root,end,aa,bb,pole):
 d=end-root;l=min(aa+bb-.0001,max(.025,np.linalg.norm(d)))
 base=av(d);p=av(pole-base*(pole@base))
 reach=(l*l+aa*aa-bb*bb)/(2*l)
 return root+reach*base+p*sqrt(max(0.,aa*aa-reach**2))
C=np.array([[1,0,0],[0,0,1],[0,-1,0]])
def pose(i,t):
 state=(0,0,0,t*1.233 if i==3 else 0.,1 if i==3 else 0.,0.,0.)
 if not state:return []
 x,y,angle,d,speed,reach,slide=state
 cycle=d/1.233%1
 w=tau*cycle
 sway=.027*speed*sin(w)+.004*sin(tau*t)
 bounce=-.041*speed-.018*cos(2*w)*speed-.009*(1-speed)
 hip=V(sway,0,.903+bounce+.002*sin(2*tau*t))
 root=rot(2,angle)
 hips=rot(2,.052*cos(w)*speed)@rot(1,.031*sin(w)*speed)
 chest=rot(2,-.083*cos(w)*speed-.063*reach)@rot(0,-.048-.073*reach)@rot(1,-.016*sin(w)*speed)
 head=rot(2,(.085 if i==3 else .18 if i==0 else .066)*sin(tau*t)+.14*reach)@rot(0,-.525+.026*sin(2*tau*t) if i==1 else -.012+.022*cos(tau*t))
 transforms=[None]*16
 def bone(n,r,o,p):
  transforms[n]=(C@root@r@C.T,C@root@(p-r@o))
 base=V(0,0,.903)
 bone(0,hips,base,hip)
 bone(1,chest,base,hip)
 neck=V(0,0,1.461);bone(2,head,neck,hip+chest@(neck-base))
 bone(3,chest@rot(0,.015*cos(2*w+.8)*speed),base,hip+V(0,-.005,.009*sin(2*w-.6)*speed))
 for side in [-1,1]:
  offset=(cycle+(.5 if side>0 else 0))%1
  l=4 if side<0 else 7
  a=10 if side<0 else 13
  # Fixed stance, swinging toe, heel plant and opposite shoulder.
  swing=max(0,(offset-.535)/.465)
  lead=.268-offset+ease(0,1,swing)
  z=.076*sin(pi*swing)**2
  theta=(.112*(1-ease(0,.12,offset))-.29*ease(.392,.563,offset)+.402*ease(.67,.991,offset))*speed
  ankle=V(.092*side,lead*1.233*speed,.092+z*speed+max(theta*.071,-theta*.135))
  org=V(side*.093,0,.903);knee0=V(side*.102,.007,.493);foot=V(side*.094,0,.092)
  st=hip+hips@(org-base)
  knee=ik(st,ankle,.410,.401,V(.108*side,1.,0))
  bone(l,aim(knee0-org,knee-st),org,st)
  bone(l+1,aim(foot-knee0,ankle-knee),knee0,knee)
  bone(l+2,rot(2,-.059*side)@rot(0,theta),foot,ankle)
  arm0=V(.197*side,0,1.384);elbow0=V(.236*side,0,1.121);hand0=V(.246*side,.042,.823)
  shoulder=hip+chest@(arm0-base)
  arc=(-.387*cos(tau*(offset-.041))*speed-.116)
  r=rot(0,arc)@rot(1,-.015*side);e=shoulder+r@(elbow0-arm0)
  fore=rot(0,arc+.104+.105*speed)@rot(1,-.022*side)
  wrist=e+fore@(hand0-elbow0)
  if i==1:
   wrist=hip+chest@(V(side*.155,.280,1.126)-base)
   e=ik(shoulder,wrist,.266,.301,V(side*.59,-.45,-1.))
   r=aim(elbow0-arm0,e-shoulder);fore=aim(hand0-elbow0,wrist-e)
  bone(a,r,arm0,shoulder);bone(a+1,fore,elbow0,e);bone(a+2,aim(V(0,.015,-.126),chest@V(-side*.05,.095,.074)) if i==1 else fore,hand0,wrist)
 packed=[]
 for r,pos in transforms:
  packed.extend([*Rotation.from_matrix(r).as_quat(),*pos])
 return [x,y,slide,*np.round(packed,7).tolist()]
