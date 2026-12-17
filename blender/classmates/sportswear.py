"""Track trousers and court shoes. Cross sections use SI units in bind space."""
import numpy as np
from math import pi, tau, sin, cos

def curve(keys, t):
 k=np.array(keys,float);x=k[:,0];p=k[:,1:]
 m=np.gradient(p,x,axis=0)
 j=np.clip(np.searchsorted(x,t)-1,0,len(x)-2)
 h=x[j+1]-x[j];u=np.clip((t-x[j])/h,0,1)
 return (1-u)**2*((1+2*u)*p[j]+u*h*m[j])+u*u*((3-2*u)*p[j+1]-(1-u)*h*m[j+1])

def tracks(m,s,b):
 low=m.lod
 # Stripe boundaries are shared by all rows. No offset strips or intersecting piping.
 a0=pi/2-.53
 a=np.unique(np.r_[np.linspace(0,tau,18 if low else 52,endpoint=False),
                    a0+np.array([-.267,-.260,-.102,-.095,.028,.035,.185,.192])])
 stripe=((a>a0-.264)&(a<a0-.098))|((a>a0+.031)&(a<a0+.188))
 u,v=np.sin(a),np.cos(a)
 keys=[(.124,.211,.087,.094),(.145,.21,.088,.095),(.165,.21,.098,.101),
       (.21,.204,.101,.108),(.266,.197,.106,.113),(.303,.189,.11,.119),
       (.36,.171,.128,.136),(.432,.155,.139,.159),(.499,.149,.13,.151)]
 heights=np.r_[.124,.126,.14,.146,.15,.157,.166,.178,np.linspace(.19,.5,11 if low else 32)]
 rows=[];colors=[]
 for z in heights:
  x,r,d=curve(keys,z)
  fade=m.ease(.142,.192,z)
  line=z+.012*v-.007*np.sin(a*2+.3)
  ridge=np.exp(-((line-.174)/.014)**2)-.77*np.exp(-((line-.189)/.011)**2)
  knee=np.exp(-((z-.263+.017*u+.014*v)/.023)**2)*(.55-.47*v)
  delta=fade*(.0023*np.sin(a*4+z*9)+.0016*np.cos(a*6-z*11)+.0085*ridge-.007*knee+.0038*np.cos(129*line)*np.exp(-((line-.216)/.065)**2))
  dr=np.interp(z,[.124,.126,.14,.146,.15,.157,.166],[-.004,.001,.001,.0005,-.002,.0035,.001])
  zz=z-.014*(1.-m.ease(.129,.245,z))+.005*fade*np.sin(a*2.+z*17)
  yy=(d+delta+dr)*v
  # Counter the shin's forward pitch near the hem.
  zz+=(.19*yy-.15*r*u)*(1.-m.ease(.13,.25,z))
  rows.append(np.stack([s*(x+(r+delta+dr)*u),yy,zz],axis=-1))
  ao=np.interp(z,[.124,.126,.14,.146,.15,.157,.166,.34,.45],[.7,.91,.98,.94,.7,.93,1.,1.,.69])
  tone=.97+.048*np.cos(3*a+z*9)+.025*ridge-.052*knee
  colors.append(m.mix('3e4866','e2dfec',stripe*.98)*tone[:,None]*ao)
 m.grid('Trousers / tapered double stripe',rows,np.vstack(colors),b,.77,True,s<0)
 # Paint weights by row, rather than by displaced height, to avoid a kink at the knee.
 data=m.data[-1]; w=data[4];bones=data[3]
 z=np.repeat(heights,len(a))
 thigh=m.ease(.178,.388,z)
 pelvis=m.ease(.305,.458,z)*.95
 w[:,0]=thigh*(1-pelvis);w[:,1]=(1-thigh)*(1-pelvis)
 bones[:,2]=0;w[:,2]=pelvis

def court(m,s,b):
 begin=len(m.data)
 low=m.lod
 x=.211*s
 # Height, half-width, length radius, centre, colour. Welt stands proud of the upper.
 keys=[(.001,.078,.136,.047,'928c8b'),(.005,.086,.144,.048,'a9a3a2'),
       (.012,.089,.146,.048,'b1a8ac'),(.014,.089,.146,.048,'97929a'),
       (.016,.09,.147,.048,'e3dfe1'),(.029,.091,.148,.048,'f4f0ef'),
       (.034,.091,.148,.048,'e0dadd'),(.035,.089,.146,.048,'b1a9ac'),
       (.038,.089,.146,.048,'eee9e6'),(.041,.088,.146,.048,'f9f6f2'),
       (.043,.086,.144,.048,'d8d1ce'),(.046,.085,.142,.048,'ede9e6'),
       (.062,.084,.14,.047,'f7f4f1'),(.071,.082,.136,.045,'f5f2ef'),
       (.078,.078,.13,.042,'e7e2e0'),(.082,.075,.124,.039,'d3cccb'),
       (.085,.072,.118,.035,'ede8e5'),(.09,.071,.107,.025,'eee9e6'),
       (.10,.07,.096,.015,'e1dcd8'),(.114,.068,.084,.002,'d3cdcc'),
       (.13,.060,.068,-.005,'c7c2c0'),(.14,.056,.061,-.008,'b5b1b2'),
       (.145,.047,.052,-.009,'998e8a')]
 def pt(z,a,offset=0):
  r,d,y=[np.interp(z,zz,col) for col in dims]
  u=np.sin(a);v=np.cos(a)
  u=np.sign(u)*abs(u)**.79;v=np.sign(v)*abs(v)**.81
  yy=y+(d+offset)*v
  xx=x+(r+offset)*u*(1.+.064*v-.042*np.exp(-((yy-.028)/.041)**2))
  lift=.012*np.maximum(v,0)**5*(1.-m.ease(.055,.115,z))
  arch=.007*np.exp(-((yy-.014)/.036)**2)*(1.-m.ease(.008,.037,z))
  return np.stack([xx,yy,z+lift+arch],axis=-1)
 zz,*dims=np.array([k[:4] for k in keys]).T
 a=tau*np.arange(18 if low else 56)/(18 if low else 56)
 rows=[];cc=[]
 for i,(z,_,_,_,c) in enumerate(keys):
  if low and i in (1,3,6,8,10,13,15,17,21):continue
  rows.append(pt(z,a));cc.extend([m.col(c)]*len(a))
 m.grid('Court / rubber sole and leather quarters',rows,cc,b,.64)
 if not low:
  for sign in [-1,1]:
   for start,end,base,top in [(.58,1.32,.044,.085),(1.5,2.18,.046,.125),(2.56,2.15,.046,.125)]:
    m.tube('Court / curved panel seam',[pt(base+(top-base)*u,sign*(start+(end-start)*u+.064*sin(pi*u)),.0007) for u in np.linspace(0,1,14)],.00123,'bcb5b6',b,.65,6)
   for z in [.077,.081]:
    m.tube('Court / toe cap stitching',[pt(z,sign*k,.0006) for k in np.linspace(0,1.23,22)],.00085,'beb8b8' if z<.08 else 'faf6f4',b,.65,6)
   for k in range(8):
    a0=sign*(.32+k*.34)
    m.tube('Court / flex notch',[pt(h,a0,.0001) for h in [.004,.009,.013]],.00155,'88868b',b,.65,6)
 # The tongue and lace stays follow the sloping vamp.
 def tongue(t,u):
  return np.array([x+.046*u,.151-.088*t+.007*(1-u*u),.089+.051*t-.013*u*u+.002*sin(pi*t)])
 us=np.linspace(-1,1,7 if low else 21)
 m.grid('Court / tongue',[[tongue(t,u) for u in us] for t in np.linspace(0,1,5 if low else 15)],'e3dede',b,.63,False)
 if not low:
  for sign in [-1,1]:
   m.grid('Court / lace stay',[[tongue(t,sign*u)+[0,.002,.003] for u in [.71,.73,.85,1.,1.18,1.34]] for t in np.linspace(.0,1.,12)],'f9f5ef',b,.64,False,sign<0)
   m.tube('Court / bound edge',[tongue(t,sign*.727)+[0,.003,.003] for t in np.linspace(0,1,16)],.0014,'c4bdba',b,.64,6)
 for k in range(4):
  t=.09+k*.213
  if not low:
   for sign in (-1,1):
    m.ball('Court / eyelet',tongue(t,.87*sign)+[0,.004,.005],(.006,.005,.0039),'b3aaaa',b,.61,10,6)
  pts=[tongue(t+.033*u*(-1)**k,u*.88)+[0,.004,.006+.002*(1-u*u)] for u in np.linspace(-1,1,6 if low else 15)]
  m.tube('Court / laces',pts,.0046,'fcf8f2',b,.64,8)


 # Scale the entire last and all stitches together from the heel.
 factor=np.array([1.045,1.089,1.077])
 for v,n,*_ in m.data[begin:]:
  v[:]=(v-[x,-.048,0])*factor+[x,-.048,0]
  n[:]=m.normal(n/factor)
