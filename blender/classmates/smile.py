"""A horseshoe gum ridge and progressively smaller, round-cornered teeth."""
import numpy as np
from math import sin,cos,pi

def dentition(mod):
 # x, y, z, half width, height, yaw, tilt. Continue the row back into the mouth.
 keys=[(.011,.155,1.3288,.0112,.0152,.04,.042),
       (.032,.153,1.326,.0107,.0145,.13,.14),
       (.0515,.149,1.321,.0104,.0136,.29,.26),
       (.0686,.141,1.318,.0096,.012,.58,.42),
       (.080,.128,1.31,.0092,.011,1.03,.54),
       (.082,.112,1.301,.009,.010,1.46,.5),
       (.079,.097,1.294,.0085,.009,1.84,.4)]
 def tooth(i,x,y,z,w,h,yaw,tilt,s,up):
  def crown(u):
   a,b,c=np.moveaxis(np.sign(u)*np.abs(u)**.455,-1,0)
   a=a*w*(.986+.045*c*up)
   b=b*.009
   c=c*h
   return np.stack([a*cos(yaw)+b*sin(yaw),-a*sin(yaw)+b*cos(yaw),c],axis=-1)
  def enamel(u,p):
   c=(p[:,2]-z)*up/h
   value=1-.24*mod.ease(.27,.97,c)-.39*mod.ease(.054,.084,abs(p[:,0]))
   value*=1.-.44*mod.ease(.146,.091,p[:,1])
   return mod.mix('d7b8a1','fbe6cb',mod.ease(-.009,.001,u[:,1]))*value[:,None]
  mod.ball('Enamel / crown %02d'%i,(x*s,y,z),(1,1,1),enamel,18,.54,18,12,turn=tilt*s,transform=crown)
 for s in [-1,1]:
  for i,args in enumerate(keys[:5 if mod.lod else 7]):tooth(i,*args,s,1)
  for i,(x,y,z,w) in enumerate([(.009,.205,1.144,.0093),(.027,.201,1.145,.0093),(.044,.188,1.149,.01)]):
   tooth(i,x,y,z,w,.0115,.21*i,-.075*i,s,-1)
 gum=[(s*x,y+.003,z+.009) for s in [-1,1] for x,y,z,*_ in (keys[::-1] if s<0 else keys)]
 mod.tube('Mouth / upper gum line',gum,.0095,'98483d',18,.58,10)
 mod.tube('Mouth / lower gum line',[(u*.061,.195-.027*u*u,1.133+.011*u*u) for u in np.linspace(-1,1,19)],.009,'9f4a43',18,.58,10)
 def tongue(u,p):
  return mod.mix('73282b','a5464d',mod.ease(.09,.163,p[:,1])*(1.-.26*np.exp(-(p[:,0]/.007)**2)))
 mod.ball('Mouth / tongue',(0,.125,1.158),(.064,.051,.019),tongue,18,.58,32,14)
