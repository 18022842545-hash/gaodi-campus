"""Cycles architectural study. All procedural landscaping and finish dimensions are estimates."""
import bpy,math,random,os,sys,time
from pathlib import Path
from mathutils import Vector as V
from math import pi,cos,sin
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
with bpy.data.libraries.load(str(root/'architecture.blend'),link=False) as (src,dst):
 dst.objects=src.objects
def add(o):
 sc.collection.objects.link(o)
 return o
for o in dst.objects:add(o)
random.seed(329)
U=random.uniform
def mat(name,rgb,r=.64,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*rgb,1)
 p.inputs['Roughness'].default_value=r
 p.inputs['Metallic'].default_value=metal
 return m
def texture(m,scale,relief,pavers=False):
 n=m.node_tree.nodes;link=m.node_tree.links.new
 p=n.get('Principled BSDF');geo=n.new('ShaderNodeNewGeometry')
 uv=geo.outputs['Position']
 noise=n.new('ShaderNodeTexNoise');link(uv,noise.inputs[0])
 noise.inputs['Scale'].default_value=scale
 noise.inputs['Detail'].default_value=7
 b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.55;b.inputs['Distance'].default_value=relief
 link(noise.outputs['Fac'],b.inputs['Height']);link(b.outputs[0],p.inputs['Normal'])
 base=p.inputs['Base Color']; orig=base.links[0].from_socket if base.links else None
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.42
 if orig:link(orig,mix.inputs[1])
 else:mix.inputs[1].default_value=base.default_value
 link(noise.outputs['Fac'],mix.inputs[2]);link(mix.outputs[0],base)
 if not pavers:
  # Thin horizontal brick. The mesh already carries orthogonal metre UVs.
  brick=n.new('ShaderNodeTexBrick');link(n.new('ShaderNodeTexCoord').outputs['UV'],brick.inputs[0])
  for k,v in [('Scale',1.),('Mortar Size',.0018),('Brick Width',.237),('Row Height',.068),('Mortar Smooth',.001)]:
   brick.inputs[k].default_value=v
  brick.inputs['Color1'].default_value=(.64,.61,.57,1);brick.inputs['Color2'].default_value=(1,1,1,1);brick.inputs['Mortar'].default_value=(.42,.38,.36,1)
  tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=.51
  link(mix.outputs[0],tint.inputs[1]);link(brick.outputs[0],tint.inputs[2]);link(tint.outputs[0],base)
  grout=n.new('ShaderNodeBump');grout.inputs['Distance'].default_value=.002;grout.inputs['Strength'].default_value=.44
  link(brick.outputs[0],grout.inputs['Height']);link(b.outputs[0],grout.inputs['Normal']);link(grout.outputs[0],p.inputs['Normal'])
for m in list(bpy.data.materials):
 p=m.node_tree.nodes.get('Principled BSDF')
 if 'Glass' in m.name:
  p.inputs['Metallic'].default_value=.39;p.inputs['Roughness'].default_value=.085
  p.inputs['Coat Weight'].default_value=.67;p.inputs['IOR'].default_value=1.53
 elif 'Base' in m.name:texture(m,7,.007)
def mesh(name,vs,fs,ms,indices=None,bev=0):
 data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
 for m in ms:data.materials.append(m)
 if indices is not None:data.polygons.foreach_set('material_index',indices)
 ob=add(bpy.data.objects.new(name,data))
 if bev:
  b=ob.modifiers.new('Dressed edges','BEVEL');b.segments=2;b.width=bev
 return ob
granite=[mat('Stone',tuple(v*t for v in (.46,.425,.373)),U(.29,.48)) for t in (.87,.92,.96,1.,1.04,1.11)]
for m in granite:texture(m,52,.002,True)
earth=mat('Earth',(.068,.051,.029));stone=mat('Curb',(.21,.205,.183));black=mat('Powdercoat',(.028,.031,.032),.33,.56)
steel=mat('Chrome',(.37,.39,.4),.21,.82)
vs=[];fs=[];ids=[]
def cub(x,y,z,w,d,h,i):
 j=len(vs)
 vs.extend((x+a*w/2,y+b*d/2,z+c*h/2) for c in (-1,1) for b in (-1,1) for a in (-1,1))
 fs.extend(tuple(j+t for t in f) for f in [(2,3,1,0),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
 ids.extend([i]*6)
def finish(name,ms,b):
 mesh(name,vs,fs,ms,ids,b);vs.clear();fs.clear();ids.clear()
cub(-327,119,-.16,170,180,.31,6)
for i in range(32):
 for j in range(80):
  cub(-308.51+i*.9,98.05+j*.54,.037,.896,.536,U(.056,.058),random.randrange(6))
finish('Granite flags',granite+[earth],.0024)
for side in (-1,1):
 for i in range(21):
  cub(-308+i,119+side*7.5,.219,.997,.23,.388,0)
  cub(-308+i,119+side*12.8,.219,.997,.23,.388,0)
 cub(-298,119+side*10.15,.165,21,5.1,.316,1)
 for x in (-305.14,-301.62):
  cub(x,119+side*4.08,.42,.136,.136,.73,2)
  cub(x,119+side*4.08,.767,.139,.139,.055,3)
 for j in range(45):
  cub(-306.12,119+side*(.12+j*.16),.072,.22,.149,.014,2)
  for k in range(4):cub(-306.21+.055*k,119+side*(.12+j*.16),.081,.022,.137,.008,3)
for y in (118.46,119.6):
 cub(-308.822,y,1.298,.029,1.124,2.562,4)
 for dy in (-.552,.552):cub(-308.79,y+dy,1.298,.046,.038,2.56,3)
 for z in (.13,2.548):cub(-308.79,y,z,.047,1.125,.083,3)
for y in (118.89,119.17):
 cub(-308.70,y,1.28,.052,.037,.686,3)
 for z in (1.,1.565):cub(-308.745,y,z,.102,.024,.024,3)
finish('Planters and thresholds',[stone,earth,black,steel,mat('Doors',(.029,.05,.061),.115,.44)],.009)
# Branches and folded leaves in real 3D. Irregular terminal shoots, lit from the side.
bark=mat('Bark',(.093,.059,.033));texture(bark,29,.013,True)
leaves=[]
for rgb in [(.035,.104,.018),(.062,.168,.027),(.108,.193,.026),(.127,.247,.038),(.22,.31,.054),(.26,.133,.032)]:
 m=mat('Foliage',rgb,.49);n=m.node_tree.nodes;link=m.node_tree.links.new
 mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.27
 t=n.new('ShaderNodeBsdfTranslucent');t.inputs[0].default_value=(*rgb,1)
 link(n.get('Principled BSDF').outputs[0],mix.inputs[1]);link(t.outputs[0],mix.inputs[2]);link(mix.outputs[0],n.get('Material Output').inputs[0]);leaves.append(m)
def branch(a,b,r,s):
 w=(b-a).normalized();u=w.orthogonal().normalized();v=w.cross(u);k=len(vs)
 for pt,rad in ((a,r),(b,s)):
  for i in range(7):vs.append(pt+rad*(u*cos(i*2*pi/7)+v*sin(i*2*pi/7)))
 for i in range(7):
  j=(i+1)%7;fs.append((k+i,k+j,k+j+7,k+i+7));ids.append(0)
def leaf(a,t,l,d,idx):
 k=len(vs);u=V((cos(t),sin(t),d))*l;v=V((-sin(t),cos(t),U(-.52,.52)))*l*.195
 mid=a+u*.47;vs.extend((a,mid+v,mid+V((0,0,l*.066)),mid-v,a+u-V((0,0,l*.116))))
 fs.extend([(k,k+3,k+2),(k+3,k+4,k+2),(k+4,k+1,k+2),(k+1,k,k+2)]);ids.extend([idx]*4)
def spray(p,angle,L,index):
 end=p+V((cos(angle),sin(angle),U(-.55,.77)))*L
 branch(p,end,.006,.001)
 for i in range(8):
  leaf(p.lerp(end,(i+.3)/8),angle+(-1)**i*U(.44,1.41),U(.083,.198),U(-.83,.87),min(6,max(1,index+random.randint(-1,1))))
def crown(p,angle,L,r,level):
 v=V((cos(angle),sin(angle),U(.24,1.16)))*L
 end=p+v;elbow=p.lerp(end,.43)+V((U(-.13,.13),U(-.13,.13),.093))*L
 branch(p,elbow,r,r*.73);branch(elbow,end,r*.73,r*.57)
 if level:
  for i in range(3):crown(end,angle+(i-1)*1.17+U(-.64,.64),L*U(.51,.85),r*.55,level-1)
 else:
  for j in range(13):spray(end,angle+j*2.4,U(.33,.81),random.choice([1,2,2,3,4]))
for x,y,h in [(-300,128,3.1),(-293,110,3.3),(-306.2,109,2.4),(-290,129,3.45),(-319,121,3.26),(-328,116,3.52)]:
 a=V((x,y,.22));b=a+V((.27,-.26,h));branch(a,b,.248,.137)
 for i in range(6):crown(b.lerp(a,U(0,.32)),i*2.4,U(1.23,2.14),.099,3)
 finish('Shade tree',[bark]+leaves,0)
for side in [-1,1]:
 for k in range(1950):
  a=V((U(-308.4,-287.6),119+side*U(7.69,12.67),.33))
  spray(a,U(0,6.29),U(.18,.49),random.choice([2,2,3,4]))
 finish('Groundcover',[bark]+leaves,0)
for k in range(119):
 x=U(-307,-286);y=119+random.choice([-1,1])*U(3.21,7.45)
 leaf(V((x,y,.074)),U(0,6.28),U(.06,.157),.11,random.choice([3,5,6]))
finish('Windfall',[bark]+leaves,0)
world=sc.world=bpy.data.worlds.new('Morning');world.use_nodes=True
n=world.node_tree.nodes
sky=n.new('ShaderNodeTexSky');sky.sun_elevation=.56;sky.sun_rotation=1.02;sky.sun_size=.019;sky.altitude=.05
world.node_tree.links.new(sky.outputs[0],n.get('Background').inputs[0])
n.get('Background').inputs[1].default_value=.235
camera=add(bpy.data.objects.new('Courtyard',bpy.data.cameras.new('Shift lens')))
sc.camera=camera
camera.location=(-280.8,113.63,1.69)
camera.rotation_euler=(V((-311,119.55,1.69))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.lens=29;camera.data.shift_y=.161
sc.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
for backend in ['OPTIX','CUDA']:
 try:
  prefs.compute_device_type=backend;prefs.get_devices()
  for d in prefs.devices:d.use=d.type==backend
  if any(d.use for d in prefs.devices):break
 except Exception:pass
else:backend='CPU'
print('DEVICE',backend,[d.name for d in prefs.devices if d.use],flush=True)
sc.cycles.device='CPU' if backend=='CPU' else 'GPU'
sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.max_bounces=10;sc.cycles.diffuse_bounces=5;sc.cycles.glossy_bounces=5
sc.cycles.sample_clamp_indirect=6;sc.cycles.use_adaptive_sampling=True
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.81
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
low='--draft' in sys.argv
sc.render.resolution_x,sc.render.resolution_y=(1024,576) if low else (3840,2160)
sc.render.image_settings.color_depth='8' if low else '16'
sc.cycles.samples=6 if low else 768;sc.cycles.adaptive_threshold=.06 if low else .004
sys.path.insert(0,str(root))
from letters import letters
letters(sc,mat('Fixed entrance inscription',(.858,.603,.243),.44,.26))
sc.render.filepath='//Shitao-4K.png'
if '--save' in sys.argv:
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Courtyard.blend'),compress=True)
if '--still' in sys.argv or low:
 sc.render.filepath=str(root/('draft.png' if low else 'Shitao-4K.png'))
 bpy.ops.render.render(write_still=True)
