"""Polo with a continuous rolled collar, placket, shaped shoulders and cuffs."""
from math import pi,tau,sin,cos
import numpy as np
from sportswear import curve

def top(m,navy,red,white):
 low=m.lod
 profile=[
  [.409,.254,.235,.022],[.43,.327,.304,.037],[.438,.345,.319,.043],
  [.455,.35,.324,.047],[.46,.35,.324,.048],[.466,.355,.329,.05],
  [.49,.362,.338,.058],[.565,.37,.357,.067],[.64,.373,.36,.075],
  [.739,.355,.346,.071],[.81,.34,.326,.063],[.866,.326,.307,.052],
  [.91,.318,.286,.044],[.946,.322,.262,.032],[.992,.316,.228,.016],
  [1.033,.289,.209,.004],[1.068,.241,.183,.002],
  [1.095,.176,.157,.005],[1.111,.076,.064,.011]]
 def shirt(a,z):
  r,d,y=curve(profile,z)
  u,v=np.sin(a),np.cos(a)
  flank=(u*u)**.86
  dr=0.
  for i,(h,depth,width) in enumerate([(.486,.007,.017),(.542,.011,.023),(.611,.008,.025),(.70,.005,.024)]):
   axis=h+.021*v+.013*np.sin(2*a+i*1.5)+.007*np.sin(a*3+.8*i)
   t=(z-axis)/width
   dr+=depth*(np.exp(-t*t)-.82*np.exp(-((t+1.27)/1.06)**2))
  dr*=flank*m.ease(.455,.49,z)
  dr+=.0031*flank*np.sin(a*11+z*14)*np.exp(-((z-.89)/.131)**2)
  dr+=.0024*np.sin(a*6+z*9)*m.ease(.81,.48,z)
  zz=z-.052*np.maximum(0.,v)**2*m.ease(.8,.434,z)+.026*u*u*m.ease(.82,.436,z)
  zz+=(.016-.046*u*u)*np.exp(-((z-.88)/.128)**2)
  zz-=.024*np.maximum(0.,v)**14*m.ease(1.006,1.09,z)
  return np.stack([u*(r+dr),y+(d+dr)*v,zz],axis=-1)
 n=44 if low else 124
 aa=tau*np.arange(n)/n
 zs=np.unique(np.r_[np.array(profile)[:,0],np.linspace(.47,1.087,28 if low else 86),.822,.823,.847,.848,.868,.869,.909,.910])
 rows=[];colors=[]
 def yarn(z):
  return navy if .823<=z<=.847 else red if .869<=z<=.909 else 'dedbea' if z<.462 else white
 for z in zs:
  rows.append(shirt(aa,z))
  ao=.989-.074*m.ease(.634,.436,z)-.13*m.ease(.984,1.097,z)
  ao-=.04*np.exp(-((z-.46)/.004)**2)
  shoulder=np.abs(np.sin(aa))**6*np.exp(-((z-.947)/.113)**2)
  palms=np.maximum(0.,np.cos(aa))**8*np.exp(-((z-.669)/.094)**2)
  colors.append(m.col(yarn(z))*(ao-.048*shoulder-.118*palms-.018*np.cos(4*aa+3*z))[:,None])
 from shoulders import sew
 sew(m,rows,colors,zs,white,navy,red)
 if not low:
  m.tube('Polo / hem topstitch',shirt(np.linspace(.0,tau,n+1),.457),.00125,'cbc8da',1,.74,6)
  for s in (-1,1):
   m.tube('Polo / side seam',[shirt(s*1.52,z) for z in np.linspace(.438,.806,48)],.0011,'c8c5d2',1,.74,6)
 # Turn the material under at the edge. Same surface from one point around to the other.
 def collar(a,t):
  v=cos(a);u=sin(a);front=max(v,0)
  neck=np.array([.19*u,.016+.187*v,1.098-.047*front**3])
  hem=shirt(a,1.073-.075*front**4)
  normal=np.array([u*.58,v*.62,.77])
  hem+=normal*.0046
  return neck*(1-t)+hem*t+normal*(.005*sin(pi*t)**.96)
 ca=np.linspace(0.,1.,36 if low else 105)
 rows=[];cs=[]
 for t,h,shade in [(0,-.013,.65),(0,-.004,.85),(.03,.0,1.),(.13,.0,1.04),(.34,.0,1.),(.56,.0,.97),(.78,.0,.965),(.94,.0,.97),(1.,-.001,.93),(1.,-.0045,.72),(.965,-.007,.6),(.91,-.011,.60)]:
  if low and t in (.13,.56,.78,.965):continue
  start=.146+.222*t+.012*max(0,-h/.013)
  aa=start+(tau-2*start)*ca
  rows.append([collar(a,t)+np.array([.48*sin(a),.57*cos(a),.85])*h for a in aa])
  cs.extend([m.col(navy)*shade]*len(aa))
 m.grid('Collar / rolled knit and turnback',rows,np.array(cs),1,.7,False,True)
 for end in [0,-1]:
  lip=np.array(rows)[:,end]
  inner=lip.copy()
  inner[:,1]-=.009
  inner[:,2]-=.007
  m.grid('Collar / folded return',[lip,inner],navy,1,.70,False,end==0)
 # Ribbed placket. Open out into a V at the neckline.
 def tab(x,z):
  a=np.arcsin(x/curve(profile,z)[0])
  return shirt(a,z)+[0,.00145,.0007]
 def width(z):return .020+.011*m.ease(1.002,1.059,z)
 zs=np.unique(np.r_[np.linspace(.909,1.059,11 if low else 25)])
 for s in [-1,1]:
  rows=[];cs=[]
  for z in zs:
   start=.021*m.ease(1.008,1.051,z)
   rows.append([tab(s*x,z)+[0,.00065*sin(t*pi/4)+.004*m.ease(1.008,1.052,z)*(1.-t/4)**2,.0032*m.ease(1.008,1.052,z)*(1.-t/4)] for t,x in enumerate(np.linspace(start,width(z),5))])
   cs.extend([m.col(white)*.968]*5)
  m.grid('Placket / overlap',rows,cs,1,.74,False,s<0)
  m.tube('Placket / topstitch',[tab(s*width(z),z) for z in zs],.00074,'c5c0ce',1,.71,6)
 # The open V carries the same pigment as the neck, shaded under the facing.
 lining=[]
 for z in np.linspace(1.014,1.085,15):
  w=.001+.021*m.ease(1.014,1.051,z)
  lining.append([tab(t*w,z)+[0,.0003,0] for t in [-1.,0.,1.]])
 m.grid('Placket / inside V',lining,m.col(m.honey[m.uid])*.89,1,.89,False,True)
 for x,z in [(0,.956),(0,.984),(0,1.012)]:
  slope=tab(x,z+.001)-tab(x,z-.001)
  slope/=np.linalg.norm(slope)
  face=np.array([0.,slope[2],-slope[1]])
  c=tab(x,z)+.00121*face
  def disc(u):
   return u[...,0,None]*np.array([.0076,0.,0.])+u[...,1,None]*.0023*face+u[...,2,None]*.0076*slope
  m.ball('Polo / button',c,(1,1,1),'404764',1,.54,14,8,transform=disc)
