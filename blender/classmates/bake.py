"""Editable Blender counterpart of the in-place game rig and five NLA actions."""
import bpy,math,sys,numpy as np
from mathutils import Matrix,Quaternion,Vector
from math import pi,tau,sin
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import school
scene=bpy.context.scene
school.create(0,0,False)
v,n,col,b,w,tri=school.combined()

face=(b[:,0]==2)&(v[:,1]>.031)
mask=(b==18)|(b==19)

b[mask]=2
mesh=bpy.data.meshes.new('校服奶蛙 / 肌肤、校服与鞋')
mesh.from_pydata(v.tolist(),[],tri.tolist())
mesh.update()
mesh.polygons.foreach_set("use_smooth",np.ones(len(tri),dtype=bool))
rgba=mesh.color_attributes.new(name='色彩',type='FLOAT_COLOR',domain='POINT')
c=col[:,:3].copy()
c[:,1]*=np.where(col[:,3]>.848,.96,.99)
c=np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
rgba.data.foreach_set('color',np.column_stack([c,np.ones(len(v))]).astype('f').ravel())
# Evaluate the same curved ink motif in undeformed object coordinates.
eyes=mesh.attributes.new(name='笑眼坐标',type='FLOAT_VECTOR',domain='POINT')
p=np.zeros_like(v);front=face
p[front,:2]=v[front][:,[0,2]]
eyes.data.foreach_set('vector',p.ravel())
material=bpy.data.materials.new('校服与皮肤 / 贴合曲面的绿眼与笑眼')
if bpy.app.version < (5,0,0):material.use_nodes=True
nodes=material.node_tree.nodes
links=material.node_tree.links
def node(s,x,y):
 o=nodes.new('ShaderNode'+s);o.location=(x,y);return o
def input_pin(n,i,p):
 if isinstance(p,(float,int)):n.inputs[i].default_value=p
 else:links.new(p,n.inputs[i])
def op(name,a,b,x,y):
 o=node('Math',x,y);o.operation=name
 input_pin(o,0,a);input_pin(o,1,b)
 return o.outputs[0]
attr=node('Attribute',-2180,-40);attr.attribute_name='笑眼坐标'
sep=node('SeparateXYZ',-1980,-40);links.new(attr.outputs['Vector'],sep.inputs[0])
ab=op('ABSOLUTE',sep.outputs['X'],0,-1800,150)
u=op('DIVIDE',op('SUBTRACT',ab,.080,-1610,150),.043,-1420,150)
arch=u
u2=op('MULTIPLY',u,u,-1220,160)
z=op('SUBTRACT',sep.outputs['Y'],1.365,-1600,-380)
a0=op('MULTIPLY',u,.009,-1220,-220)
a1=op('MULTIPLY',u2,.026,-1020,-20)
y=op('ADD',op('ADD',z,a0,-1020,-290),a1,-835,-200)
h=op('DIVIDE',y,.0064,-640,-160)
d=op('ADD',u2,op('MULTIPLY',h,h,-440,-105),-245,-40)
ramp=node('ValToRGB',-40,-40)
links.new(d,ramp.inputs[0])
ramp.color_ramp.elements[0].position=.83
ramp.color_ramp.elements[1].position=1.
albedo=node('VertexColor',-21,-345);albedo.layer_name='色彩'
t=node('MixRGB',242,-46);t.inputs[1].default_value=(.012,.006,.008,1.)
links.new(ramp.outputs[0],t.inputs[0]);links.new(albedo.outputs[0],t.inputs[2])
bs=nodes.get('Principled BSDF');bs.location=(471,0)
bs.inputs['Roughness'].default_value=.63
nodes.get('Material Output').location=(800,0)
# Mirror the game fabric period, material masks and ambient fill in rest space.
weave=mesh.attributes.new(name='Weave',type='FLOAT_VECTOR',domain='POINT')
cloth=((col[:,3]>=.675)&(col[:,3]<.776)).astype('f')
weave.data.foreach_set('vector',np.column_stack([(v[:,0]-.74*v[:,1])*1150.,(v[:,2]+.25*v[:,0])*1150.,cloth]).astype('f').ravel())
aux=mesh.attributes.new(name='AmbientFill',type='FLOAT',domain='POINT')
aux.data.foreach_set('value',(.39*(abs(col[:,3]-.58)<.016)+.13*(abs(col[:,3]-.77)<.007)).astype('f'))
a=node('Attribute',-2180,-800);a.attribute_name='Weave'
u=node('SeparateXYZ',-1980,-800);links.new(a.outputs['Vector'],u.inputs[0])
f=op('SINE',u.outputs[1],0,-1800,-800)
sine=op('SINE',op('ADD',u.outputs[0],f,-1610,-800),0,-1420,-800)
amount=op('MULTIPLY',op('MULTIPLY',f,sine,-1220,-800),u.outputs[2],-1020,-800)
mult=op('ADD',1.,op('MULTIPLY',.062,amount,-835,-800),-650,-800)
knit=node('MixRGB',451,-445);knit.blend_type='MULTIPLY';knit.inputs[0].default_value=1.
links.new(t.outputs[0],knit.inputs[1]);links.new(mult,knit.inputs[2])
links.new(knit.outputs[0],bs.inputs['Base Color'])
fill=node('Attribute',458,-710);fill.attribute_name='AmbientFill'
links.new(fill.outputs['Fac'],bs.inputs['Emission Strength'])
links.new(t.outputs[0],bs.inputs['Emission Color'])
bs.location=(720,0);nodes.get('Material Output').location=(1040,0)
mesh.materials.append(material)
body=bpy.data.objects.new('校服奶蛙',mesh);scene.collection.objects.link(body)
body.shape_key_add(name='捧腹笑')
mouth=body.shape_key_add(name='收嘴')
neutral=v.copy()
neutral[:len(school.closed_head[0])]=school.closed_head[0]
mouth.data.foreach_set('co',neutral.ravel())
from eyes16 import apply
apply(mesh,neutral,mouth,nodes,links,node,op,arch,y,t,ramp)
labels=['Pelvis','Chest','Head','Gear','Thigh.R','Shin.R','Foot.R','Thigh.L','Shin.L','Foot.L','Arm.R','Forearm.R','Hand.R','Arm.L','Forearm.L','Hand.L','Cuff.R','Cuff.L']
parents=[-1,0,1,1,0,4,5,0,7,8,1,10,11,1,13,14,11,14]
anchors=[(0,0,.495),(0,0,.7),(0,0,1.084),(0,-.12,.75)]
tips=[(0,0,.7),(0,0,1.084),(0,.007,1.41),(0,-.13,.95)]
for s in (-1,1):
 anchors.extend([(.149*s,0,.495),(.196*s,0,.284),(.211*s,0,.092)])
 tips.extend([(.196*s,0,.284),(.211*s,0,.092),(.211*s,.16,.074)])
for s in (-1,1):
 anchors.extend([(.278*s,0,.98),(.362*s,0,.748),(.371*s,.032,.522)])
 tips.extend([(.362*s,0,.748),(.371*s,.032,.522),(.365*s,.04,.362)])
for s in (-1,1):
 anchors.append((.371*s,.032,.522));tips.append((.37*s,.023,.563))
arm=bpy.data.armatures.new('校服奶蛙 / 绑定')
rig=bpy.data.objects.new('动作控制',arm)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for i,name in enumerate(labels):
 eb=arm.edit_bones.new(name);eb.head=anchors[i];eb.tail=tips[i]
 if parents[i]>=0:eb.parent=arm.edit_bones[labels[parents[i]]]
bpy.ops.object.mode_set(mode='OBJECT')
arm.display_type='STICK'
for i,name in enumerate(labels):
 group=body.vertex_groups.new(name=name)
 weight=(w*(b==i)).sum(1)
 ids=np.flatnonzero(weight>.000001)
 if not len(ids):continue
 bins=np.rint(weight[ids]*2000).astype('i')
 for val in np.unique(bins):
  if val>0:group.add(ids[bins==val].tolist(),float(val/2000.),'REPLACE')
mod=body.modifiers.new('动作骨架','ARMATURE');mod.object=rig
body.parent=rig
skin=rig.pose.bones
bind=[arm.bones[key].matrix_local.copy() for key in labels]
axis=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
src=school.OUT if (school.OUT/'cycles.meshdata').exists() else P.parents[1]/'game/art/npc5'
buf=np.concatenate([np.fromfile(src/(key+'.meshdata'),'<f4') for key in ('cycles','sitting','sport15')]).reshape(7,48,16,7)
def mat(k):
 x,y,z,a,tx,ty,tz=k
 M=Quaternion((a,x,y,z)).normalized().to_matrix().to_4x4()
 M.translation=Vector((tx,ty,tz))
 return axis.transposed()@M@axis
def smooth(a,b,x):
 x=min(1.,max(0.,(x-a)/(b-a)));return x*x*(3-2*x)
def push(o,label,start,repeat):
 ad=o.animation_data;act=ad.action
 act.name=label
 slot=ad.action_slot
 ad.action=None
 tr=ad.nla_tracks.new();tr.name=label
 strip=tr.strips.new(label,start,act)
 if slot:strip.action_slot=slot
 strip.extrapolation='NOTHING';strip.repeat=repeat;tr.mute=True
 return tr
tracks=[]
f0=1
actions=[(5,78,1,'Laugh','捧腹大笑'),(0,23,4,'Walk','行走'),(6,40,1,'Pivot','转身'),(4,18,5,'Jog','跑步'),(1,100,1,'Idle','待机')]
for mode,span,rep,name,ch in actions:
 label='AN_Naiwa_'+name
 scene.timeline_markers.new(ch,frame=f0)
 last={}
 for i in range(49):
  u=i/48;frame=1.+u*span
  ft=[mat(k) for k in buf[mode,i%48]]
  if mode==6:ft=[Matrix.Rotation(pi*smooth(0,1,u),4,'Z')@a for a in ft]
  for j in (11,14):
   target=ft[j].copy();bb=Vector(anchors[j+1])
   target.translation+=ft[j+1]@bb-target@bb
   ft.append(target)
  for j,nm in enumerate(labels):
   p=skin[nm];p.rotation_mode='QUATERNION'
   local=ft[j] if parents[j]<0 else ft[parents[j]].inverted()@ft[j]
   M=bind[j].inverted()@local@bind[j]
   q=M.to_quaternion()
   if j in last and q.dot(last[j])<0:q.negate()
   last[j]=q
   p.location=M.translation;p.rotation_quaternion=q
   p.keyframe_insert(data_path='location',frame=frame,group=nm)
   p.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=nm)
  laugh=smooth(.015,.23,u)*(1.-smooth(.764,.97,u)) if mode==5 else 0.
  mouth.value=1.-(.935+.065*sin(u*tau*6.))*laugh
  mouth.keyframe_insert(data_path='value',frame=frame)
 tracks.extend([push(rig,label,f0,rep),push(mesh.shape_keys,label+'_Smile',f0,rep)])
 f0+=span*rep
for tr in tracks:tr.mute=False
scene.frame_start=1;scene.frame_end=f0-1;scene.render.fps=30
scene.frame_set(26)
rig['Motion']='In-place. CMU MoCap subject 02, trials 01 and 03. Turn carries 180 degrees of yaw.'
rig['Source']='https://mocap.cs.cmu.edu/ · NSF EIA-0196217'
scene.world=bpy.data.worlds.new('Soft grey daylight')
scene.world.color=(.5,.57,.66)
def point(obj,p):
 obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
for x,y,z,power,r,colr in [(-2,2,3.5,155,2.3,(1,.88,.76)),(2,1,2.,65,2.5,(.8,.9,1)),(1,-2,2.7,185,2.2,(1,.92,.79))]:
 bpy.ops.object.light_add(type='AREA',location=(x,y,z))
 key=bpy.context.object;key.data.energy=power;key.data.shape='DISK';key.data.size=r;key.data.color=colr;point(key,(0,0,.77))
bpy.ops.mesh.primitive_plane_add(size=54,location=(0,0,-.003))
ground=bpy.context.object;ground.name='摄影棚地面'
m=bpy.data.materials.new('雾灰');m.diffuse_color=(.56,.63,.71,1);ground.data.materials.append(m)
bpy.ops.object.camera_add(location=(-1.43,3.9,.87))
cam=bpy.context.object;point(cam,(0.,0.,.70));scene.camera=cam;cam.data.lens=73
scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=True
scene.render.resolution_x=1050;scene.render.resolution_y=850;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='Khronos PBR Neutral'
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active;space.region_3d.view_perspective='CAMERA';space.overlay.show_overlays=False;space.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=body
body.select_set(True)
bpy.context.view_layer.update()
assert len(rig.animation_data.nla_tracks)==5 and len(mesh.shape_keys.animation_data.nla_tracks)==5
assert mouth.value<.24,mouth.value
print('RIG15',len(v),'vertices',len(arm.bones),'bones',len(tracks),'tracks',scene.frame_end,'frames',flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Classmate.blend'),compress=True)
if '--preview' in sys.argv:
 scene.render.filepath=str(P/'Classmate.png')
 bpy.ops.render.render(write_still=True)
