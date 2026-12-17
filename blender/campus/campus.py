"""Gaodi Campus. Blender 5.3, metres, X east / Y north / Z up."""
import bpy,sys,math,time
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
r=s.render
with bpy.data.libraries.load(str(root/'sitewide.blend'),link=False) as (src,dst):
 dst.objects=sorted(src.objects)
for o in dst.objects:s.collection.objects.link(o)
print('ARCHITECTURE',len(dst.objects),flush=True)
if (root/'original_signs.blend').exists():
 with bpy.data.libraries.load(str(root/'original_signs.blend'),link=False) as (src,dst):
  dst.objects=sorted(src.objects)
 for o in dst.objects:s.collection.objects.link(o)
 print('ORIGINAL SIGNAGE',len(dst.objects),flush=True)
else:print('No original_signs.blend present. See README for local lettering.',flush=True)
for name in ['facade.py','terrain.py','trees.py','district.py','plaza.py','plaza_garden.py','air.py']:
 path=root/name
 bpy.context.view_layer.update()
 exec(compile(path.read_text('utf8'),str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
bpy.context.view_layer.update()
s.world=bpy.data.worlds.new('Guangdong | Morning');s.world.use_nodes=True
n=s.world.node_tree.nodes;wire=s.world.node_tree.links.new
sky=n.new('ShaderNodeTexSky');sky.sun_elevation=.782;sky.sun_rotation=1.934;sky.sun_size=.043;sky.air_density=1.17;sky.sun_intensity=.756
bg=n.get('Background');wire(sky.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.23
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.794
r.engine='CYCLES';cy=s.cycles
prefs=bpy.context.preferences.addons['cycles'].preferences
cy.device='CPU'
for backend in ('OPTIX','CUDA','HIP','METAL'):
 try:
  prefs.compute_device_type=backend;prefs.get_devices()
  for d in prefs.devices:d.use=(d.type==backend)
  if any(d.use for d in prefs.devices):cy.device='GPU';break
 except (ValueError,TypeError):pass
print('CYCLES',cy.device,backend,[d.name for d in prefs.devices if d.use],flush=True)
cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.use_adaptive_sampling=True
cy.max_bounces=8;cy.diffuse_bounces=4;cy.glossy_bounces=4;cy.transparent_max_bounces=12;cy.sample_clamp_indirect=6
cy.pixel_filter_type='BLACKMAN_HARRIS';cy.filter_width=1.375
r.use_persistent_data=True;r.fps=24;r.fps_base=1
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.compression=25;r.use_stamp=False
camera=bpy.data.objects.new('Campus aerial',bpy.data.cameras.new('Flight lens'));s.collection.objects.link(camera)
s.camera=camera;camera.data.clip_end=6800;camera.data.clip_start=.15
# Each shot uses two camera points, two targets and a focal length in mm.
shots=[
 ('Campus',(-61,-663,579),(19,-570,514),(-3,-55,0),(-2,-49,0),23.2),
 ('Library',(-35,-216,63),(-28,-186,58),(-28,-57,4),(-28,-48,5),32),
 ('West',(-146,-145,135),(-142,-92,104),(-298,24,4),(-312,58,8),30),
 ('Court',(-209,75,87),(-228,43,71),(-337,106,9),(-336,103,10),34),
 ('Academies',(216,59,90),(174,41,79),(63,102,8),(38,96,9),34),
 ('Lake',(22,-63,27),(34,-54,19),(118,23,3),(107,20,5),36),
 ('Dining',(295,5,43),(311,12,34),(346,85,8),(347,82,8),36),
 ('Track',(205,-170,120),(239,-195,102),(348,-52,4),(356,-51,5),30),
 ('East',(366,-156,149),(329,-176,134),(166,35,2),(142,30,7),32),
 ('Axis',(-28,-241,186),(-28,-195,119),(-28,-16,4),(-28,-14,5),33),
 ('WestFields',(-401,-250,131),(-356,-244,117),(-220,-52,0),(-225,-52,0),34),
 ('LibraryGate',(-22,-58,2.5),(-29,-43,2.3),(-28,15,11),(-28,18,10),25),
 ('Dormitory',(126,-135,58),(149,-110,47),(211,-8,12),(212,-6,12),40),
 ('Auditorium',(-46,-191,64),(-61,-181,54),(-149,-88,5),(-149,-84,5),33),
 ('Science',(-99,14,101),(-78,16,95),(-22,98,9),(-30,109,11),29),
 ('Courtyard',(-259,85,36),(-265,95,27),(-335,120,12),(-330,119,10),37),
 ('Southeast',(157,-226,88),(131,-203,64),(106,-95,9),(94,-101,9),32),
 ('North',(5,663,548),(27,572,519),(-5,57,2),(-10,52,3),23.2),
 ('Boles',(-28,-158,4.35),(-28,-141,3.49),(-28,-83,8.4),(-28,-80,7.2),56),
 ('Plaza',(-28,-141,50),(-28,-111,40),(-28,5,6),(-28,7,5),39),
]
paths=[0,1,18,19,4,5,6,7,2,3]
span=72
def at(idx,t):
 label,eye1,eye2,aim1,aim2,mm=shots[idx]
 u=.65*t+.35*t*t*(3-2*t)
 camera.location=V(eye1).lerp(V(eye2),u)
 camera.rotation_euler=(V(aim1).lerp(V(aim2),u)-camera.location).to_track_quat('-Z','Y').to_euler()
 camera.data.lens=mm
 return label
def size(width,samples,tol,depth='8'):
 r.resolution_percentage=100;r.resolution_x=width;r.resolution_y=width*9//16
 cy.samples=samples;cy.adaptive_threshold=tol;cy.adaptive_min_samples=min(6,samples)
 r.image_settings.color_depth=depth
def frame(path):
 t=time.monotonic();r.filepath=str(path)
 bpy.ops.render.render(write_still=True)
 print('FRAME',path.name,round(time.monotonic()-t,2),'s',flush=True)
out=root/'renders';out.mkdir(exist_ok=True)
if '--proof' in sys.argv:
 size(1920,22,.031)
 for i in (1,19,0,18):
  at(i,.5);frame(out/f'proof{i:02}.png')
if '--scout' in sys.argv:
 size(768,4,.12)
 for i in range(len(shots)):
  at(i,.5);frame(out/f'try{i:02}.png')
if '--save' in sys.argv:
 size(7680,512,.005,'16')
 s.frame_start=1;s.frame_end=len(paths)*span
 for j,ix in enumerate(paths):
  s.timeline_markers.new(shots[ix][0],frame=j*span+1)
  for k in range(span):
   at(ix,k/(span-1))
   for prop in ('location','rotation_euler'):camera.keyframe_insert(data_path=prop,frame=j*span+k+1)
   camera.data.keyframe_insert(data_path='lens',frame=j*span+k+1)
 s.frame_set(1);r.filepath='//renders/Campus.png'
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    a=area.spaces.active;a.clip_end=6800;a.overlay.show_overlays=False;a.region_3d.view_perspective='CAMERA'
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Gaodi.blend'),compress=True)
if '--photos' in sys.argv:
 for i in range(len(shots)):
  label=at(i,.5)
  if i==0:size(7680,512,.005,'16')
  else:size(3840,192,.009,'8')
  frame(out/(f'{i:02}-'+label+'.png'))
if '--film' in sys.argv:
 seq=root/'frames';seq.mkdir(exist_ok=True)
 size(1920,16,.03);cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.max_bounces=5
 for j,ix in enumerate(paths):
  for k in range(span):
   at(ix,k/(span-1))
   frame(seq/('%04d.png'%(j*span+k+1)))
