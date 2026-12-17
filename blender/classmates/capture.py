"""Read only CMU 02 Vicon ASF/AMC. Produce forward-right-up trajectories in metres.
The character's +Y is forward. Source is Y up, left is +X, forward is +Z.
"""
from pathlib import Path
import hashlib, re
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.signal import find_peaks
base=Path(__file__).resolve().parent/'mocap'
checks={'02.asf':'c9f5ff45b4437b279f58b95dacf017afd3135373096274df69436a9354d796cf',
 '02_01.amc':'1503c481f4726e640c77888f0c841dd3be0694684bcd32296cf53685c6fc1492',
 '02_03.amc':'07df256876f0941ea464083162503790a05ffa021fd6d6d5b2c22ac98127762a'}
def source(f):
 d=(base/f).read_bytes()
 assert hashlib.sha256(d).hexdigest()==checks[f],f
 return d.decode('ascii')
def xyz(deg):
 return Rotation.from_euler('xyz',deg,degrees=True).as_matrix()
def solve(track):
 data=source('02.asf')
 assert 'order TX TY TZ RX RY RZ' in data
 unit=.0254/.45
 blocks,parents=data.split(':hierarchy')
 bones={}
 for piece in re.findall(r'begin\s+(.*?)\s+end',blocks,re.S):
  fields={t[0]:t[1:] for t in (l.split() for l in piece.splitlines()) if t}
  name=fields['name'][0]
  assert fields['axis'][3]=='XYZ'
  bones[name]=(unit*float(fields['length'][0])*np.array(fields['direction'],float),xyz(np.array(fields['axis'][:3],float)),fields.get('dof',[]))
 frames=[]
 for line in source(track).splitlines():
  a=line.split()
  if not a or a[0][0] in '#:':continue
  if a[0].isdigit():
   frames.append({});assert len(frames)==int(a[0])
  else:frames[-1][a[0]]=list(map(float,a[1:]))
 n=len(frames)
 roots=np.array([f['root'] for f in frames])
 pos={'root':roots[:,:3]*unit}
 orient={'root':xyz(roots[:,3:])}
 for l in parents.splitlines():
  row=l.split()
  if len(row)<2:continue
  for name in row[1:]:
   offset,axes,dof=bones[name]
   angles=np.zeros((n,3))
   if dof:angles[:,['xyz'.index(i[-1]) for i in dof]]=np.array([f[name] for f in frames])
   R=orient[row[0]]@axes@xyz(angles)@axes.T
   orient[name]=R
   pos[name]=pos[row[0]]+R@offset
 assert len(pos)==len(bones)+1
 forward=pos['root'][-10]-pos['root'][10];forward[1]=0;forward/=np.linalg.norm(forward)
 up=np.array([0.,1.,0.])
 basis=np.array([np.cross(up,forward),forward,up])
 return {key:value@basis.T for key,value in pos.items()}
if __name__=='__main__':
 for f in ['02_01.amc','02_03.amc']:
  p=solve(f)
  print(f,len(p['root']), np.round(p['root'][[0,-1]],3))
  for k in ['ltibia','rtibia','ltoes','rtoes','lradius','lhumerus','head']:
   a=p[k]-p['root']
   print(k,'vert',np.round([p[k][:,2].min(),p[k][:,2].max()],3),'relative range',np.round(a.min(0),3),np.round(a.max(0),3),'forward peaks',find_peaks(a[:,1],distance=51,prominence=.05)[0])
  for i in range(0,len(p['root']),10):
   print(i,*np.round([p['root'][i,1],p['root'][i,2],p['ltibia'][i,1]-p['root'][i,1],p['ltibia'][i,2],p['ltoes'][i,2],p['rtibia'][i,2]],3))
