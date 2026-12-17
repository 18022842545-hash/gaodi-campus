"""Axial court. Approximate grid measured against aerial frame 163 and the 2019 view."""
import bpy,math,random
from mathutils import Vector as V
from math import pi,sin,cos
r=random.Random(7920)
s=bpy.context.scene
materials=[]
def mat(name,shade,rough=.68,metal=0):
 a=bpy.data.materials.new('Square | '+name);a.use_nodes=True
 n=a.node_tree.nodes;wire=a.node_tree.links.new;p=n.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*shade,1)
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if name.startswith('Stone'):
  pos=n.new('ShaderNodeNewGeometry').outputs['Position']
  color=(*shade,1)
  for scale,w in ((.322,.29),(7.9,.22),(162,.42)):
   noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=4
   wire(pos,noise.inputs[0]);a1=n.new('ShaderNodeMixRGB');a1.blend_type='MULTIPLY';a1.inputs[0].default_value=w
   if isinstance(color,tuple):a1.inputs[1].default_value=color
   else:wire(color,a1.inputs[1])
   wire(noise.outputs[0],a1.inputs[2]);color=a1.outputs[0]
  wire(color,p.inputs['Base Color'])
  b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=.0007
  wire(noise.outputs[0],b.inputs['Height']);wire(b.outputs[0],p.inputs['Normal'])
 materials.append(a);return len(materials)-1
granite=[mat('Stone G%d'%i,tuple(v*mul for v in (.418,.389,.346)),.53+.03*i) for i,mul in enumerate((.87,.94,.975,1.,1.03,1.087))]
trim=mat('Stone Grid',(.186,.184,.161));kerb=mat('Stone Band',(.28,.268,.25))
coat=mat('Downlights',(.041,.05,.049),.45,.45)
steel=mat('Nickel',(.467,.49,.49),.33,.75)
lamp=mat('Frosted lens',(.74,.78,.74),.38)
hedge=mat('Clipped box',(.056,.102,.018))
wood=mat('Slats',(.186,.069,.019))
slate=mat('Blue grey tile',(.068,.101,.145))
jasper=mat('Pale granite',(.462,.404,.335))
vs=[];fs=[];idx=[]
def face(corners,ma):
 k=len(vs);vs.extend(corners);fs.append(tuple(range(k,len(vs))));idx.append(ma)
def box(x,y,z,w,d,h,ma,angle=0):
 k=len(vs);ca,sa=cos(angle),sin(angle)
 vs.extend((x+ca*a*w/2-sa*b*d/2,y+sa*a*w/2+ca*b*d/2,z+c*h/2) for c in (-1,1) for b in (-1,1) for a in (-1,1))
 fs.extend(tuple(k+t for t in f) for f in [(2,3,1,0),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
 idx.extend([ma]*6)
def mesh(label,bevel=0):
 m=bpy.data.meshes.new(label);m.from_pydata(vs,[],fs);m.update()
 for a in materials:m.materials.append(a)
 m.polygons.foreach_set('material_index',idx)
 o=bpy.data.objects.new(label,m);s.collection.objects.link(o)
 if bevel:
  b=o.modifiers.new('Eased edges','BEVEL');b.width=bevel;b.segments=2;b.harden_normals=True
 vs.clear();fs.clear();idx.clear()
# The large stone bands are paired on the north-south axis and single across it.
joint=bpy.data.objects.get('Site | joint')
if joint:joint.hide_render=True
for row in range(149):
 y=-80.7+.6*row
 for j in range(144):
  x=-92.35+.9*j
  if x<-92.-(y+81)/90+.445 or x>35.55:continue
  a=r.choice(granite);w=.447;h=.297
  z=.022+r.uniform(-.001,.001)
  face([(x-w,y-h,z),(x+w,y-h,z),(x+w,y+h,z),(x-w,y+h,z)],a)
mesh('Plaza | Flamed granite')
for j in range(8):
 x=-28+(j-3.5)*15.3
 for delta in (-.62,.62):
  for k in range(99):
   box(x+delta,-80.55+.9*k,.028,.317,.895,.009,trim if k%9 else kerb)
for k in range(14):
 y=-77.4+6.6*k
 for j in range(120):box(-81.55+.9*j,y,.026,.897,.179,.006,kerb)
for x in (-82.59,26.59):
 box(x,-36,.036,.55,89,.046,coat)
 for i in range(742):box(x,-80.45+i*.12,.065,.525,.034,.027,kerb)
for x in (-47.8,-37.9,-28.,-18.1,-8.2):
 box(x,-142,.025,.322,51.87,.012,kerb)
for j in range(7):box(-28,-119-j*7.8,.026,47.81,.248,.014,kerb)
mesh('Plaza | Stone ribbons and drains')
# Plant beds along the outer returns, entrance risers and the glazed side lobbies.
for side in (-1,1):
 for k in range(4 if side==-1 else 0):
  box(-28,3.126+k*.37,.067+k*.132,23.5-k*.5,.388,.134,kerb)
 for j in range(15):
  x=-28+side*(12.92+1.18*j);y=4.42+j*.292
  box(x,y,.224,1.21,1.256,.42,kerb,side*.242)
  box(x,y,.68,1.184,1.144,.815+r.uniform(-.04,.04),hedge,side*.242)
  for q in range(3):
   xx=x+side*(q-1)*.38
   box(xx,y+.107*(q-1),1.017,.405,1.15,r.uniform(.15,.298),hedge,side*.246)
 for x1 in (29.63,15.3):
  x=-28+side*x1
  box(x,4.41+(x1-14)*.285,.246,.354,.328,.49,coat)
  box(x,4.25+(x1-14)*.285,.395,.289,.049,.087,lamp)
 for j in range(5):
  x=-28+side*55.98;y=-5.18-16.19*j
  box(x,y,.31,.46,.46,.576,kerb)
  box(x,y,2.89,.117,.117,5.24,steel)
  for a in (-.597,.597):
   box(x,y+a,5.13,.143,1.276,.097,steel)
   box(x,y+a*1.76,5.223,.322,.425,.124,coat)
   box(x,y+a*1.76,5.143,.25,.317,.044,lamp)
  for yy in (y-3.34,y+3.34):
   for t in (-.716,.716):box(x,yy+t,.242,.52,.15,.464,kerb)
   for a in range(5):box(x+side*(a-2)*.106,yy,.476,.093,2.015,.07,wood)
   for h in (.683,.818):box(x+side*.253,yy,h,.05,2.02,.112,wood)
   for t in (-.751,.751):box(x+side*.263,yy+t,.599,.054,.063,.554,coat)
 for y in (-28,-58):
  x=-28+side*55.3
  for dy in (-.34,.34):box(x,y+dy,.507,.504,.593,.967,coat)
  box(x,y,1.032,.68,1.41,.082,steel)
# East and west stone gate piers at the south entrance. Dimensions inferred from aerial perspective.
for side in (-1,1):
 x=-28+side*21.24;y=-151.27
 for dx in (-1.729,1.729):
  for dy in (-1.326,1.326):
   for z,w,h,ma in ((.409,1.31,.813,trim),(3.793,1.096,6.13,jasper),(6.82,1.21,.352,jasper),(7.117,1.275,.256,trim)):
    box(x+dx,y+dy,z,w,w,h,ma)
   for i in range(5):box(x+dx+(i-2)*.215,y+dy,7.58,.135,.891,.716,coat)
 box(x,y,5.952,4.576,3.716,.624,jasper)
 for dy in (-1.88,1.88):box(x,y+dy,5.863,2.34,.247,.58,wood)
 for n in range(9):box(x,y,6.294+n*.052,4.744-n*.078,4.114-n*.384,.073,slate)
mesh('Plaza | Gate piers, seats and lamps',.012)
# Cloth coordinates correspond to the 12 sections of the original game flag.
gold=mat('Star thread',(.985,.658,.015),.62)
def cloth(x,y,side):
 v=x/30.;i=int(v*12);f=v*12-i
 return (-28+3.26*v,-3+.26*((1-f)*sin(i*.75)+f*sin((i+1)*.75))+side*.017,15.96-.11*y-.41*v)
for x,y,rad in ((5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)):
 angle=-pi/2 if x==5 else math.atan2(5-y,5-x)
 for side in (-1,1):
  for i in range(10):
   def tip(j):
    theta=angle+pi*j/5
    rr=rad*(.381966 if j%2 else 1)
    return cloth(x+rr*cos(theta),y+rr*sin(theta),side)
   face([cloth(x,y,side),tip(i+1),tip(i)],gold)
mesh('Plaza | Embroidered stars')
print('SQUARE READY',flush=True)
