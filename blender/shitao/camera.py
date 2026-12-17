"""Four camera passes across the same 3D courtyard."""
import bpy,sys,math,time
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).resolve().parent
s=bpy.context.scene;c=s.camera;r=s.render;cy=s.cycles
r.fps=24;r.fps_base=1
r.image_settings.compression=25
r.use_persistent_data=True
s.render.film_transparent=False
s.frame_start=1;s.frame_end=480
cy.pixel_filter_type='BLACKMAN_HARRIS'
cy.filter_width=1.32
def camera(f):
 if f==0:
  c.location=(-280.8,113.63,1.69);c.rotation_euler=(V((-311,119.55,1.69))-c.location).to_track_quat('-Z','Y').to_euler()
  c.data.lens=29;c.data.shift_y=.161
  return
 shot=(f-1)//120
 t=((f-1)%120)/119
 u=.54*t+.46*t*t*(3-2*t)
 def between(a,b):return a+(b-a)*u
 if shot==0:
  c.location=(between(-279.9,-284.1),between(113.39,115.27),between(2.68,1.71))
  aim=(-311,between(119.47,119.51),c.location.z);lens=between(28,29.5);shift=between(.164,.14)
 elif shot==1:
  c.location=(between(-299.36,-300.96),between(113.76,116.87),between(3.35,3.81))
  aim=(-309.41,between(119.32,119.39),between(4.11,4.018));lens=between(46,48);shift=.002
 elif shot==2:
  c.location=(between(-293.6,-296.7),between(122.65,120.32),between(2.39,2.67))
  aim=(-309.25,between(118.25,118.85),c.location.z);lens=between(27.5,26.5);shift=between(.051,.022)
 else:
  c.location=(between(-285.42,-280.8),between(117.22,113.63),between(1.565,1.69))
  aim=(-311,between(119.44,119.55),c.location.z);lens=between(29.4,29);shift=between(.115,.161)
 c.rotation_euler=(V(aim)-c.location).to_track_quat('-Z','Y').to_euler()
 c.data.lens=lens;c.data.shift_y=shift
def setup(width,cap,target,depth='8'):
 r.resolution_x=width;r.resolution_y=width*9//16
 cy.samples=cap;cy.adaptive_threshold=target;cy.adaptive_min_samples=min(8,cap)
 r.image_settings.color_depth=depth
def render(f,name):
 start=time.monotonic()
 camera(f)
 r.filepath=str(root/name)
 bpy.ops.render.render(write_still=True)
 print('FRAME',f,name,round(time.monotonic()-start,2),'s',flush=True)
def master():
 setup(7680,1536,.003,'16')
 camera(0)
 r.filepath='//Shitao-Kai-8K.png'
if '--preview' in sys.argv:
 setup(1440,16,.035);render(0,'draft24.png')
 setup(800,6,.066)
 for f in (1,120,121,240,241,360,361,480):render(f,'test%03d.png'%f)
if '--save' in sys.argv:
 master()
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    a=area.spaces.active;a.clip_end=2400;a.overlay.show_overlays=False;a.region_3d.view_perspective='CAMERA'
 for f in range(1,481):
  camera(f)
  for key in ['location','rotation_euler']:c.keyframe_insert(data_path=key,frame=f)
  for key in ['shift_y','lens']:c.data.keyframe_insert(data_path=key,frame=f)
 s.frame_set(480)
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Shitao.blend'),compress=True)
if '--still' in sys.argv:
 master();render(0,'Shitao-Kai-8K.png')
if '--film' in sys.argv:
 setup(1920,24,.026)
 out=root/'frames';out.mkdir(exist_ok=True)
 cy.max_bounces=6;cy.glossy_bounces=3;cy.diffuse_bounces=3
 for f in range(1,481):render(f,'frames/%04d.png'%f)
