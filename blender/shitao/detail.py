"""Exterior surfaces in metres. Roof planter, letters, balcony hardware and cladding."""
import math, random, bpy
from mathutils import Vector as V
from math import cos, sin, tau
s=bpy.context.scene
rng=random.Random(467)
def solid(label, color, rough=.56, metal=0):
 m=bpy.data.materials.new('Court | '+label);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 for key,val in [('Base Color',(*color,1)),('Roughness',rough),('Metallic',metal)]:p.inputs[key].default_value=val
 return m
steel=solid('Bracket iron',(.054,.052,.046),.58,.63)
red=solid('Inscription',(.858,.603,.243),.44,.26)
tile=solid('Glazed charcoal',(.055,.07,.082),.4)
soil=solid('Moist soil',(.07,.044,.026))
al=solid('Brushed tube',(.38,.389,.377),.306,.75)
fixture=solid('Porcelain',(.63,.604,.54),.34)
bead=solid('Drip edge',(.28,.256,.218),.64)
seal=solid('Expansion joint',(.062,.059,.048),.87)
terrace=solid('Exposed aggregate',(.372,.364,.34),.74)
# Use locally installed KaiTi for the original lettering. No font file is distributed.
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from letters import letters
letters(s,red)
vs=[];fs=[];mi=[]
def box(x,y,z,w,d,h,m):
 j=len(vs)
 vs.extend((x+a*w/2,y+b*d/2,z+c*h/2) for c in (-1,1) for b in (-1,1) for a in (-1,1))
 fs.extend(tuple(j+t for t in f) for f in [(2,3,1,0),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
 mi.extend([m]*6)
def cyl(a,b,r,m,n=12):
 a=V(a);b=V(b);w=(b-a).normalized();u=w.orthogonal().normalized();v=w.cross(u);k=len(vs)
 for pt in (a,b):
  for i in range(n):vs.append(pt+r*(u*cos(i*tau/n)+v*sin(i*tau/n)))
 for i in range(n):
  j=(i+1)%n;fs.append((k+i,k+j,k+j+n,k+i+n));mi.append(m)
 fs.extend([tuple(k+i for i in reversed(range(n))),tuple(k+i+n for i in range(n))]);mi.extend([m,m])
def flush(label,r=.003):
 geo=bpy.data.meshes.new(label);geo.from_pydata(vs,[],fs);geo.update()
 for m in [steel,red,tile,soil,al,fixture,bead,seal,terrace]:geo.materials.append(m)
 geo.polygons.foreach_set('material_index',mi)
 obj=bpy.data.objects.new(label,geo);s.collection.objects.link(obj)
 if r:
  mod=obj.modifiers.new('Edge polish','BEVEL');mod.width=r;mod.segments=2;mod.harden_normals=True
 vs.clear();fs.clear();mi.clear()
# Leave a central opening in the flower boxes to protect the original sign.
for side in (-1,1):
 yc=119.03+side*3.35
 box(-305.98,yc,3.489,.49,2.14,.148,3)
 for j in range(9):
  for x in (-305.703,-306.258):box(x,yc-1.08+(j+.5)*.24,3.477,.076,.237,.292,2)
 for y in (yc-1.094,yc+1.094):box(-305.978,y,3.478,.596,.055,.29,2)
 box(-305.701,yc,3.629,.094,2.215,.031,2)
for y in (115.093,116.96,119.03,121.1,122.967):
 cyl((-305.638,y,3.322),(-305.925,y,3.366),.026,4)
 cyl((-305.635,y,3.322),(-305.637,y,3.322),.019,7)
for y in (114.97,123.09):
 for z in (.583,3.033):box(-307.245,y,z,.34,.354,.037,6)
for y in (114.95,123.11):
 for x in (-301.62,-305.14):
  box(x,y,.097,.212,.216,.043,0)
  for dx in (-.082,.082):
   for dy in (-.081,.081):cyl((x+dx,y+dy,.116),(x+dx,y+dy,.127),.01,4,6)
flush('Coping | Letter mounts and drainage',.004)
# Thin handrails above the masonry, ceiling fixtures and rain lines.
for x0,x1,edge,sgn,bays in [(-313.37,-359.81,133.36,-1,12),(-313.93,-382.09,106.62,1,18)]:
 spacing=(x0-x1)/bays
 for k in range(1,10):
  z=k*3.55
  y=edge+sgn*.868
  cyl((x0,y,z+1.277),(x1,y,z+1.277),.026,4)
  for j in range(bays*2+1):
   x=x0-(x0-x1)*j/(2*bays)
   cyl((x,y,z+1.06),(x,y,z+1.276),.014,4,8)
  box((x0+x1)*.5,edge+sgn*.98,z-.099,x0-x1,.017,.017,6)
  for j in range(bays):
   xx=x0-(j+.5)*spacing
   if xx<-349:continue
   yy=edge+sgn*.645
   cyl((xx,yy,z-.096),(xx,yy,z-.147),.155,6,20)
   cyl((xx,yy,z-.146),(xx,yy,z-.18),.133,5,20)
   xx=x0-(j+.04)*spacing
   box(xx,yy,z-.138,.168,.72,.086,6)
   for d in (.22,.286):
    cyl((xx-.086,edge+sgn*d,z+.075),(xx-.086,edge+sgn*d,z+3.485),.015,6,8)
 for offset in (.114,2*spacing+.11,6*spacing+.13):
  xx=x0-offset;yy=edge+sgn*1.132
  cyl((xx,yy,.124),(xx,yy,35.59),.058,6,16)
  for j in range(10):
   for z in (.51,2.9):
    h=j*3.55+z
    cyl((xx,yy,h),(xx,yy,h+.061),.066,4)
    box(xx,yy-.121*sgn,h+.033,.055,.169,.025,4)
flush('Ceramic corridor lights | Rails and gutters',0)
# Small shadow line and separate capstones at both sides of the walkway.
for side in (-1,1):
 for j in range(21):
  box(-308+j,119+side*7.5,.426,.995,.272,.042,8)
  box(-308+j,119+side*7.383,.373,.996,.015,.022,6)
 for j in range(28):
  box(-308.34+j*.9,119+side*7.338,.07,.89,.055,.008,7)
flush('Garden | Coping stones',.003)
def surface(m,kind):
 n=m.node_tree.nodes;wire=m.node_tree.links.new; p=n.get('Principled BSDF')
 def plug(x,i):
  if isinstance(x,(int,float)):i.default_value=x
  elif isinstance(x,tuple):i.default_value=x
  else:wire(x,i)
 def mix(x,y,f,mode='MULTIPLY'):
  a=n.new('ShaderNodeMixRGB');a.blend_type=mode
  plug(f,a.inputs[0]);plug(x,a.inputs[1]);plug(y,a.inputs[2]);return a.outputs[0]
 def mathop(op,a,b):
  t=n.new('ShaderNodeMath');t.operation=op;plug(a,t.inputs[0]);plug(b,t.inputs[1]);return t.outputs[0]
 def grade(f,a,b,c,d):
  t=n.new('ShaderNodeMapRange')
  for i,v in enumerate([f,a,b,c,d]):plug(v,t.inputs[i])
  return t.outputs[0]
 pos=n.new('ShaderNodeNewGeometry').outputs['Position']
 def noise(scale,detail,stretch=None):
  t=n.new('ShaderNodeTexNoise')
  if stretch:
   v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';wire(pos,v.inputs[0]);v.inputs[1].default_value=stretch
   wire(v.outputs[0],t.inputs[0])
  else:wire(pos,t.inputs[0])
  t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=detail
  return t.outputs['Fac']
 b=p.inputs['Base Color'];old=b.links[0].from_socket if b.links else tuple(b.default_value)
 fine=noise(185,3.5);soft=noise(.43,4.5)
 if kind=='building':
  # Only modulate red tiles. Keep the original vertex paint and orthogonal metre UVs.
  sep=n.new('ShaderNodeSeparateColor');wire(n.get('Gamma').outputs[0],sep.inputs[0])
  brick=grade(mathop('SUBTRACT',sep.outputs[0],sep.outputs[1]),.062,.11,0,1)
  color=mix(old,(.73,.79,.865,1),brick)
  bands=noise(2.8,4,(1.,1.,.12))
  shade=grade(bands,.285,.63,.76,1.035)
  color=mix(color,shade,.79)
  color=mix(color,grade(soft,.27,.72,.855,1.075),.73)
  for node in n:
   if node.type=='TEX_BRICK':
    node.offset=.025;node.inputs['Brick Width'].default_value=.217
    node.inputs['Row Height'].default_value=.061
    node.inputs['Mortar Size'].default_value=.00225
    node.inputs['Mortar'].default_value=(.28,.26,.235,1)
  wire(grade(fine,.25,.72,.39,.84),p.inputs['Roughness'])
 else:
  speckle=grade(fine,.285,.692,.58,1.21)
  color=mix(old,speckle,.86)
  color=mix(color,grade(soft,.32,.69,.73,1.08),.91)
  if kind=='flag':
   color=mix(color,(.83,.88,.93,1),1)
   wire(grade(noise(6,6),.283,.721,.31,.78),p.inputs['Roughness'])
  bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00065;bump.inputs['Strength'].default_value=.49
  wire(fine,bump.inputs['Height'])
  if p.inputs['Normal'].links:wire(p.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
  wire(bump.outputs[0],p.inputs['Normal'])
 wire(color,b)
for material in list(bpy.data.materials):
 if material.name=='M18_Base':surface(material,'building')
 if material.name.startswith('Stone'):surface(material,'flag')
 if material.name in ('Curb',terrace.name,tile.name):surface(material,'edge')
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.79
n=s.world.node_tree.nodes;wire=s.world.node_tree.links.new
sky=next(o for o in n if o.type=='TEX_SKY');sky.sun_size=.026;sky.air_density=1.08;sky.sun_intensity=.915
# High thin streaks of cloud. Keep the physical sun and the Nishita sky for light transport.
tex=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';wire(tex.outputs['Normal'],v.inputs[0]);v.inputs[1].default_value=(.72,.79,2.12)
noise=n.new('ShaderNodeTexNoise');wire(v.outputs[0],noise.inputs[0]);noise.inputs['Scale'].default_value=4.5;noise.inputs['Detail'].default_value=7.5
curve=n.new('ShaderNodeMapRange');wire(noise.outputs['Fac'],curve.inputs[0])
for i,val in enumerate([.445,.71,0.,.31]):curve.inputs[1+i].default_value=val
layer=n.new('ShaderNodeMixRGB');layer.blend_type='ADD';wire(curve.outputs[0],layer.inputs[0]);wire(sky.outputs[0],layer.inputs[1]);layer.inputs[2].default_value=(3.9,3.66,3.13,1)
wire(layer.outputs[0],n.get('Background').inputs[0])
print('FACADE ready',flush=True)
