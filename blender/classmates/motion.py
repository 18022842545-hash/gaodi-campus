"""Convert CMU 02_01 and 02_03 to in-place loops on the original campus rig.
Positive Y forward, height Z, in metres. Godot drives phase by travelled distance.
"""
from math import sin,cos,tau,pi,sqrt
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
from locomotion import aim,V,rot,ik,C,ease
from capture import solve
root=Path(__file__).resolve().parent
out=root/'build/art/npc5'
out.mkdir(parents=True,exist_ok=True)
N=48
D=(.765,1.58)
def sample(clip,first,last):
 p=solve(clip)
 p={k:v[first:last] for k,v in p.items()}
 count=last-first
 def periodic(a,drift=False):
  v=a.copy()
  if drift:v-=np.arange(count)/count*(v[-1]-v[0])
  return np.interp(np.arange(N)*count/N,np.arange(count),gaussian_filter1d(v,1.4,mode='wrap'),period=count)
 def centred(a,drift=False):
  v=periodic(a,drift);return v-v.mean()
 def twist(a):
  q=p['l'+a]-p['r'+a];return centred(np.arctan2(q[:,1],q[:,0]))
 values={'lift':centred(p['root'][:,2],True),'shift':centred(p['root'][:,0],True),
         'twist':twist('hipjoint'),'turn':twist('clavicle'),'head':centred((p['head']-p['upperback'])[:,0])}
 for side in ['l','r']:
  def diff(a,b):return p[side+a]-p[side+b]
  for label,a,b in [('upper','humerus','clavicle'),('fore','radius','humerus')]:
   arm=diff(a,b)
   values[side+label]=periodic(np.unwrap(np.arctan2(arm[:,1],-arm[:,2])))
  foot=diff('toes','tibia')
  values[side+'pitch']=periodic(np.unwrap(np.arctan2(foot[:,2],foot[:,1]))+.236)
  leg=p[side+'tibia']-p['root']
  values[side+'stride']=periodic(leg[:,1])
  values[side+'ankle']=periodic(leg[:,2])
 return values
capture=[sample('02_01.amc',139,269),sample('02_03.amc',53,145)]
def mix(x,y,k):return x+(y-x)*k
def sat(x,a,b):return min(b,max(a,x))
def support(angle):
 # Support plane of the actual sole including heel, tread and toe spring.
 a=np.arange(56)*tau/56
 v=np.cos(a)
 y=.048+.136*np.sign(v)*np.abs(v)**.81
 h=.001+.012*np.maximum(v,0)**5+.007*np.exp(-((y-.014)/.036)**2)
 return float(np.max((.092-1.077*h)*cos(angle)-((y+.048)*1.089-.048)*sin(angle)))
def footstep(i,s,run,rec):
 side='l' if s>0 else 'r'
 t=(i/N+(0 if s>0 else .5))%1
 d=D[int(run)];contact=.247 if run else .537
 a=max(0,(t-contact)/(1.-contact))
 angle=min(.25,max(-.70 if run else -.52,rec[side+'pitch'][i]*.7))
 angle*=1.-ease(.025,.12,t)*(1.-ease(contact-.15,contact+.08,t))
 pos=(.5*contact-t+ease(0.,1.,a))*d
 # Lock the supporting foot against translation. During swing blend the measured ankle curve.
 swing=sin(pi*a)**2
 ankle=rec[side+'ankle'][i]
 pos=mix(pos,rec[side+'stride'][i]*(.78 if run else .68)+(.075 if run else 0),swing*.45)
 air=swing*(.046 if run else .047)+(.26 if run else .27)*max(0.,ankle+.895)*sin(pi*a)
 if run and a>0:
  # Pull the toe through under the knee. Lift early on recovery and keep a short flight.
  pos*=1.-.168*sin(pi*a)**.85
  air+=.058*(sin(2*pi*a)**2)*max(0.,cos(pi*a)*-1.)+.033*sin(pi*a)**1.2
  angle*=1.-.54*ease(.57,.71,t)*(1-ease(.72,.89,t))
 return V(s*(.172-.019*swing),pos,support(angle)+.85*air),angle
def blendrot(a,b,t):
 return a@Rotation.from_rotvec(Rotation.from_matrix(a.T@b).as_rotvec()*t).as_matrix()
def pose(mode,i,stats=None):
 i=i%N
 t=i/N;theta=t*tau
 moving=mode in [0,4];run=mode==4;read=mode==2;sit=mode==3;turn=mode==6
 rec=capture[int(run)]
 laugh=ease(.015,.23,t)*(1-ease(.764,.97,t)) if mode==5 else 0.
 pulse=sin(theta*6+.5)*laugh
 base=V(0,0,.495)
 hip=V(.006*sin(theta),0,.483+.004*sin(theta))
 lower=rot(2,.014*sin(theta))
 chest=rot(2,.025*cos(theta))@rot(0,-.11 if sit else -.023)@rot(1,-.01*sin(theta))
 head=rot(2,.126*sin(theta))@rot(0,(-.419 if read else -.363 if sit else .017)+.032*cos(theta))@rot(1,.035*sin(theta+.52))
 if moving:
  # Motion capture provides body lift, lean, shoulder counter-rotation and lateral balance.
  hip=V(sat(rec['shift'][i]*.57,-.031,.031),0,(.46 if run else .47)+rec['lift'][i]*(.775 if run else .92))
  lower=rot(2,rec['twist'][i]*1.04)@rot(1,-.027*sin(theta))
  chest=rot(2,rec['turn'][i]*1.16)@rot(0,(-.164 if run else -.045)+rec['lift'][i]*.3)@rot(1,-.58*hip[0])
  head=rot(2,rec['turn'][i]*.31)@rot(0,(-.095 if run else -.012)+.016*cos(2*theta))@rot(1,rec['head'][i]*.65)
 if turn:
  hip+=V(.026*sin(theta*2),0,-.02*sin(theta*2)**2)
  chest=rot(2,.24*sin(pi*t)**2)@chest
  head=rot(2,.48*sin(pi*t)**2)@head
 if laugh:
  hip+=V(.009*laugh*sin(theta),.029*laugh,-.016*laugh+.007*pulse)
  chest=rot(2,.03*laugh*sin(theta*2))@rot(0,laugh*(.135-.052*cos(theta*2))+.035*pulse)@chest
  head=rot(0,.189*laugh+.044*pulse)@rot(1,-.037*laugh)@rot(2,-.211*laugh)@head
 if sit:hip=V(0,-.013,.54)
 legs=[]
 for s in [-1,1]:
  org=V(.149*s,0,.495);knee0=V(.196*s,0,.284);shoe=V(.211*s,0,.092)
  ankle=V(.254*s,.009*s,.091);roll=0.;yaw=-s*.31
  if laugh:ankle[0]+=.018*s*laugh;yaw-=s*.204*laugh
  if moving:ankle,roll=footstep(i,s,run,rec)
  if sit:ankle=V(s*.167,.222+.021*s,.29);roll=-.22
  if turn:
   turn_t=t*4
   start=0 if s>0 else 1
   stage=max(0,min(2,(turn_t-start)*.5))
   f=(turn_t-start)%2
   amount=sin(pi*f)**2 if f<1 else 0.
   if turn_t<start or turn_t>=start+3:amount=0.
   ankle[2]+=.058*amount
   # Land the foot on a new heading every other beat.
   root_yaw=pi*ease(0,1,t)
   target=0.
   for k in [start,start+2]:
    previous=target
    target=pi*ease(0,1,(k+1.5)/4)
    if k+1>=3:target=pi
    if turn_t<=k+1:
     target=mix(previous,target,ease(k,k+1,turn_t))
     break
   ankle=rot(2,target-root_yaw)@ankle;yaw+=target-root_yaw
  diff=ankle-lower@(org-base)
  reach=diff[:2]-hip[:2]
  if moving or turn:hip[2]=min(hip[2],diff[2]+sqrt(max(.002,.406**2-reach@reach)))
  legs.append((s,org,knee0,shoe,ankle,roll,yaw))
 transforms=[None]*16
 def bone(j,r,o,p):
  transforms[j]=[*Rotation.from_matrix(C@r@C.T).as_quat(),*(C@(p-r@o))]
 bone(0,lower,base,hip);bone(1,chest,base,hip)
 neck=V(0,.0,1.084)
 bone(2,head,neck,hip+chest@(neck-base))
 bone(3,chest@rot(0,.011*sin(theta*2)),base,hip+V(0,-.004,.007*sin(2*theta-.7)))
 for s,org,knee0,shoe,ankle,roll,yaw in legs:
  leg=4 if s<0 else 7;arm=10 if s<0 else 13
  st=hip+lower@(org-base)
  knee=ik(st,ankle,.2161,.1926,V(.28*s,1,0))
  bone(leg,aim(knee0-org,knee-st),org,st)
  bone(leg+1,aim(shoe-knee0,ankle-knee),knee0,knee)
  bone(leg+2,rot(2,yaw)@rot(0,roll),shoe,ankle)
  org=V(s*.278,0,.98);el0=V(s*.362,0,.748);hand=V(s*.371,.032,.522)
  shoulder=hip+chest@(org-base)
  a=-.098+.055*s*sin(theta);b=.035+.04*s*sin(theta+.14)
  if moving:
   k='l' if s>0 else 'r'
   a=rec[k+'upper'][i]*(1.1 if run else 1.35)+(.07 if not run else 0)
   b=rec[k+'fore'][i]*(.83 if run else .71)-.16
  if turn:a+=.21*s*sin(theta);b+=.19*s*sin(theta)
  upper=rot(0,a)@rot(1,-s*.135)
  fore=rot(0,b)@rot(1,-s*.031)
  elbow=shoulder+upper@(el0-org);wrist=elbow+fore@(hand-el0)
  paw=fore
  if read or sit or laugh:
   if sit:target=V(s*.187,.431,.872)
   elif read:target=hip+chest@(V(s*.195,.385,.876)-base)
   else:target=hip+chest@(V(s*.193,.42992,.688+.004*pulse)-base)
   f=laugh if laugh else 1.
   # Carry the palms around the outside of the belly, then guide the elbows outwards.
   wrist=mix(wrist,target,f)+V(.115*s*sin(pi*f),.137*sin(pi*f),.015*sin(pi*f))
   mid=ik(shoulder,wrist,.247,.231,V(s*.93,-.20,-1))
   if laugh:mid=mix(mid,hip+chest@(V(s*.367,.201,.823)-base),f)
   elbow=mix(elbow,mid,ease(0,.56,f))
   upper=aim(el0-org,elbow-shoulder)
   fore=aim(hand-el0,wrist-elbow)
   v=V(-s*.085,.028,-.025) if laugh else V(-s*.035,.078,.044 if read else -.012)
   paw=blendrot(fore,aim(V(0,.005,-.071),chest@v),f)
   if laugh:
    axis=V(.92*s,-.18,.278);axis/=np.linalg.norm(axis)
    xaxis=np.cross(V(0,0,1),axis);xaxis/=np.linalg.norm(xaxis)
    frame=chest@np.array([xaxis,np.cross(axis,xaxis),axis]).T
    paw=blendrot(fore,frame,f)
  bone(arm,upper,org,shoulder);bone(arm+1,fore,el0,elbow);bone(arm+2,paw,hand,wrist)
  if stats is not None:
   stats.append([i,s,hip[2],ankle[1],ankle[2]-support(roll),np.linalg.norm(knee-ankle),np.linalg.norm(wrist-elbow)])
 return transforms
def build():
 cycles=[]
 for m in range(7):
  stats=[];raw=np.array([pose(m,i,stats) for i in range(N)],'<f4')
  assert raw.shape==(48,16,7) and np.isfinite(raw).all()
  assert np.allclose(raw[0],pose(m,N))
  for j in range(1,N):
   q=raw[j,:,:4];q[(q*raw[j-1,:,:4]).sum(1)<0]*=-1
  dif=np.abs((raw[:,:,:4]*np.roll(raw[:,:,:4],1,0)).sum(2))
  turn=np.degrees(2*np.arccos(np.clip(dif,-1,1)))
  a=np.array(stats)
  print(m,'peak dAngle %.1f at'%turn.max(),np.unravel_index(turn.argmax(),turn.shape),'min/max',a[:,2:].min(0).round(4),a[:,2:].max(0).round(4))
  if m in [0,4]:
   run=m==4
   for side in [-1,1]:
    f=a[a[:,1]==side];ph=(f[:,0]/N+(.5 if side<0 else 0))%1
    stance=ph<(.24 if run else .53)
    slip=np.ptp((ph*D[int(run)]+f[:,3])[stance]);assert slip<.0001 and abs(f[stance,4]).max()<.0001
    print('  support slide (m)',round(slip,6),'contact samples',int(stance.sum()))
  cycles.append(raw)
 cycles=np.array(cycles)
 cycles[:3].tofile(out/'cycles.meshdata')
 cycles[3].tofile(out/'sitting.meshdata')
 cycles[4:].tofile(out/'sport15.meshdata')
if __name__=='__main__':build()
