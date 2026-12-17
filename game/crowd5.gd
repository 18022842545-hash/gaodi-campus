extends Node3D
# Paired lanes in campus coordinates. The entrance, both sides of the square,
# the academies and the athletics tracks each get their own small groups.
var g
var enabled=true
var generation=0
var walkers=[]
var readers=[]
var looks=[]
var poses=[]
var skin=Skin.new()
var penumbra=PlaneMesh.new()
var mat=ShaderMaterial.new()
var time=0.
var frame_no=0


const SCALE=[1.0,.785,1.086,.965,.849,1.055,1.146,.908]
const WIDTH=[1.,1.034,.951,.93,.96,.978,1.041,1.012]
const RIBBON=[false,true,false,true,false,true,false,true]
const DATA="res://art/npc5/"
# start xy, end xy, starting fraction on the lane, m/s
const LANES=[
 [36.24,-52.,36.24,32.,.184,1.31],
 [35.28,-52.,35.28,32.,.178,1.31],
 [37.62,34.,37.62,-52.,.756,1.13],
 [32.68,8.,32.68,-34.,.40,1.36],
 [-56.,-26.5,9.,-26.5,.386,1.36],
 [-55.,-25.52,8.,-25.52,.378,1.36],
 [8.,-16.,-64.,-16.,.465,1.2],
 [8.,-14.92,-64.,-14.92,.46,1.2],
 [-62.,-4.8,-36.8,-4.8,.36,1.26],
 [-17.,-3.9,8.,-3.9,.45,1.41],
 [-31.,-79.,-31.,-6.3,.84,1.32],
 [-24.,-6.4,-24.,-81.,.52,1.29],
 [-34.,-153.,-34.,-114.,.21,1.39],
 [-33.,-153.,-33.,-114.,.22,1.39],
 [-22.,-114.,-22.,-152.,.737,1.24],
 [76.,43.5,164.,43.5,.22,1.39],
 [77.,42.4,164.,42.4,.218,1.39],
 [155.,40.1,75.,40.1,.4,1.23],
 [-60.,84.3,42.,84.3,.31,1.31],
 [28.,86.,-98.,86.,.419,1.22],
 [-210.,38.,-82.,38.,.51,1.25],
 [-210.,39.,-82.,39.,.504,1.25],
 [-90.,41.,-210.,41.,.61,1.15],
 [-297.,-42.,-168.,-42.,.357,1.33],
 [-297.,-43.,-168.,-43.,.36,1.33],
 [-176.,-40.,-308.,-40.,.78,1.37],
 [172.6,-61.,172.6,13.,.91,1.26],
 [174.,150.,174.,28.,.46,1.3],
 [172.5,30.,172.5,146.,.07,1.25],
 [189.,42.,312.,42.,.54,1.39],
 [329.,44.,191.,44.,.29,1.32],
 [329.,45.,191.,45.,.298,1.32],
 [-219.,43.,-219.,146.,.85,1.25],
 [-216.,144.,-216.,44.,.70,1.20],
 [352.9,-96.,352.9,-20.,.51,1.48,.026],
 [354.1,-96.,354.1,-20.,.54,1.46,.026],
 [435.4,-20.,435.4,-94.,.64,1.37,.026],
 [355.3,-20.,355.3,-94.,.4,1.31,.026],
 [321.,-96.,321.,22.,.39,1.18],
 [-333.,-131.,-333.,-62.,.49,1.26],
 [-331.,-68.,-331.,-131.,.28,1.34],
]
# Stand facing local -Z rotated about Y. Pose 1 = talking, 2 = reading.
const STOPS=[
 [39.85,-31.45,-.95,1],[40.83,-30.83,2.11,1],
 [38.86,-45.44,-1.43,2],
 [-21.67,-29.2,1.85,1],[-23.01,-29.58,-1.26,1],
 [-35.2,-7.8,-.60,2],[-21.4,-8.2,.78,2],
 [-41.,-17.4,-1.57,1],[-39.54,-17.38,1.61,1],
 [-26.3,-155.6,.10,1],[-26.15,-154.32,3.04,1],
 [87.8,45.3,-1.03,1],[89.,45.91,2.12,1],
 [360.,-64.,-1.4,1,.032],[361.4,-63.84,1.91,1,.032]
]

func _read_mesh(f,level):
 var n=f.get_32()
 var ni=f.get_32()
 var ar=[]
 ar.resize(Mesh.ARRAY_MAX)
 ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
 ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
 ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
 ar[Mesh.ARRAY_BONES]=g.read_buffer(f,4*n,PackedInt32Array(),4)
 ar[Mesh.ARRAY_WEIGHTS]=g.read_buffer(f,4*n,PackedFloat32Array(),4)
 ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
 ar[Mesh.ARRAY_INDEX]=g.read_buffer(f,ni,PackedInt32Array(),4)
 var mesh=ArrayMesh.new()
 if level<2:
  var shape=[]
  shape.resize(Mesh.ARRAY_MAX)
  var target=FileAccess.open(DATA+"smile16_%d.meshdata"%level,FileAccess.READ)
  var count=int(target.get_length()/24)
  assert(count>0 and count<n)
  for channel in [Mesh.ARRAY_VERTEX,Mesh.ARRAY_NORMAL]:
   var values=g.read_buffer(target,count,PackedVector3Array(),12)
   values.append_array(ar[channel].slice(count))
   shape[channel]=values
  var rest=PackedVector2Array()
  rest.resize(n)
  rest.fill(Vector2(.5,.5))
  var target_points=shape[Mesh.ARRAY_VERTEX]
  # Eye coordinates on the tangent planes of the two resting cheeks.
  for i in (112*83 if level==0 else 48*35):
   var d=target_points[i]
   d.x=absf(d.x)
   d-=Vector3(.066,1.301,-.1695)
   rest[i]=Vector2(d.dot(Vector3(.73,0.,.683)),d.dot(Vector3(-.185,.963,.198)))
   if d.z>.097:rest[i].x=maxf(rest[i].x,.061)
  # Carry the fabric knot through the skull morph with its anchor point.
  var open_points=ar[Mesh.ARRAY_VERTEX]
  var colors=ar[Mesh.ARRAY_COLOR]
  if absf(colors[n-1].a-.665)<.001:
   var closest=INF
   var anchor=0
   for i in (112*83 if level==0 else 48*35):
    var dist=open_points[i].distance_squared_to(Vector3(.091,1.414,-.048))
    if dist<closest:
     closest=dist
     anchor=i
   var shift=target_points[anchor]-open_points[anchor]
   for i in range(n-1,count-1,-1):
    if absf(colors[i].a-.665)>.001:break
    target_points[i]+=shift
   shape[Mesh.ARRAY_VERTEX]=target_points
  ar[Mesh.ARRAY_TEX_UV2]=rest
  mesh.add_blend_shape("Close")
  mesh.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,[shape])
 else:
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
 mesh.surface_set_material(0,mat)
 return mesh

func setup(main):
 g=main
 mat.shader=preload("res://pond15.gdshader")
 var f=FileAccess.open(DATA+"pupils.meshdata",FileAccess.READ)
 for i in 17:looks.append(_read_mesh(f,i>>3))
 assert(f.get_position()==f.get_length())
 var s=Shader.new()
 s.code="""shader_type spatial;
render_mode blend_mix,unshaded,cull_disabled,depth_draw_never;
void fragment(){vec2 v=UV-.5; ALBEDO=vec3(.009,.012,.014); ALPHA=.51*exp(-dot(v,v)*17.5);}"""
 var m=ShaderMaterial.new()
 m.shader=s
 penumbra.size=Vector2(1.14,1.34)
 penumbra.material=m
 for i in 20:skin.add_bind(i,Transform3D.IDENTITY)
 var data=FileAccess.get_file_as_bytes(DATA+"cycles.meshdata").to_float32_array()
 data.append_array(FileAccess.get_file_as_bytes(DATA+"sitting.meshdata").to_float32_array())
 data.append_array(FileAccess.get_file_as_bytes(DATA+"sport15.meshdata").to_float32_array())
 assert(data.size()==7*48*16*7)
 for i in 336:
  var r=[]
  var p=PackedVector3Array()
  for j in 16:
   var k=7*(16*i+j)
   r.append(Quaternion(data[k],data[k+1],data[k+2],data[k+3]).normalized())
   p.append(Vector3(data[k+4],data[k+5],data[k+6]))
  poses.append([r,p])
 _spawn()
 _process(.0)

func _person(parent,id,style):
 var sk=Skeleton3D.new()
 for j in 20:sk.add_bone("B%d"%j)
 for j in [18,19]:sk.set_bone_parent(j,2)
 parent.add_child(sk)
 var model=MeshInstance3D.new()
 sk.add_child(model)
 model.skin=skin
 model.skeleton=NodePath("..")
 model.mesh=looks[id+8]
 model.set_blend_shape_value(0,1.)
 model.extra_cull_margin=.43
 if style==2:
  var book=MeshInstance3D.new()
  sk.add_child(book)
  book.skin=skin
  book.skeleton=NodePath("..")
  book.mesh=looks[16]
 var shadow=MeshInstance3D.new()
 shadow.mesh=penumbra
 shadow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 shadow.position.y=.012
 shadow.visibility_range_end=31.
 sk.add_child(shadow)
 var height=clampf(SCALE[id],.976,1.024) if style in [2,3] else SCALE[id]
 sk.scale=Vector3(height*WIDTH[id],height,height)
 return {"sk":sk,"model":model,"id":id,"style":style,"seq":walkers.size()+readers.size(),"detail":false,"last":-1,"phase":fposmod(id*.197+walkers.size()*.331,.99)}

func reader(parent:Node3D,pos:Vector3,yaw:float,variant:int)->Node3D:
 var actor=_person(parent,posmod(variant,8),2)
 readers.append(actor)
 actor.sk.position=pos
 actor.sk.rotation.y=yaw
 actor.sk.visible=enabled
 _pose(actor,0.,true)
 return actor.sk

func seated_reader(parent:Node3D,pos:Vector3,yaw:float,variant:int)->Node3D:
 var actor=_person(parent,posmod(variant,8),3)
 readers.append(actor)
 actor.sk.position=pos
 actor.sk.rotation.y=yaw
 actor.sk.scale=Vector3(WIDTH[actor.id],1.,1.)
 actor.model.set_instance_shader_parameter("seated16",1.)
 actor.sk.visible=enabled
 # Stow the backpack when seated. The desk and open book belong to the room.
 actor.sk.set_bone_pose_scale(3,Vector3(.001,.001,.001))
 _pose(actor,0.,true)
 return actor.sk

func _lane(lane,idx):
 var id=posmod(idx*5,8)
 var actor=_person(self,id,0)
 actor.a=Vector2(lane[0],lane[1])
 actor.b=Vector2(lane[2],lane[3])
 actor.len=actor.a.distance_to(actor.b)
 actor.speed=lane[5]
 actor.initial=lane[4]*actor.len+generation*11.7
 actor.height=lane[6] if lane.size()>6 else .014
 actor.rest=0.
 actor.wait=0.
 actor.pause=0.
 actor.offset=Vector2.ZERO
 walkers.append(actor)

func _spawn():
 for i in LANES.size():_lane(LANES[i],i)
 for i in g.wings.size():
  var wing=g.wings[i]
  var h=wing[2]+9.87
  _lane([wing[1]+2.,h,wing[1]+wing[3]*10.-2.,h,.205+.064*(i%5),1.22,.0],walkers.size())
  _lane([wing[1]+wing[3]*10.-1.,h,wing[1]+2.,h,.09+.139*(i%6),1.12,3.90],walkers.size())
 for pt in STOPS:
  var actor=_person(self,posmod(walkers.size()*5,8),pt[3])
  actor.social15=pt[3]==1 and walkers.size()%2==1
  actor.sk.position=Vector3(pt[0],g.ground.height(pt[0],pt[1])+(pt[4] if pt.size()>4 else .015),-pt[1])
  actor.sk.rotation.y=pt[2]
  walkers.append(actor)
 print("CAMPUS5 students ",walkers.size(),"  routes ",LANES.size()+g.wings.size()*2)

func refresh():
 for actor in walkers:
  actor.sk.visible=false
  actor.sk.queue_free()
 walkers.clear()
 generation+=1
 time=0.
 _spawn()
 set_enabled(true)

func set_enabled(on:bool):
 enabled=on
 visible=enabled
 for idx in range(readers.size()-1,-1,-1):
  var actor=readers[idx]
  if is_instance_valid(actor.sk) and not actor.sk.is_queued_for_deletion():
   actor.sk.visible=on
  else:readers.remove_at(idx)
 if on:_process(.0)

func _pose(actor,dsq,force=false):
 var close=dsq<13.*13.
 if close!=actor.detail:
  actor.detail=close
  actor.model.mesh=looks[actor.id+(0 if close else 8)]
 if not force and actor.last>=0:
  var step=1 if close else (2 if dsq<31.*31. else (4 if dsq<65.*65. else 6))
  if (frame_no+actor.seq)%step!=0:return
 var mode=actor.style
 var cycle=actor.phase if mode in [0,4,5,6] else actor.phase+time/(4.4+.37*(actor.seq%5))
 var seconds=actor.get("clock15",time)
 # A short burst of laughter between two friends on the square.
 if mode==1 and actor.get("social15",false) and not actor.get("speaking",false):
  var tick=fposmod(time+float(actor.seq%7)*2.61,15.3)
  if tick<2.6:
   mode=5
   cycle=tick/2.6
 if mode==0 and actor.get("turn15",-1.)>=0. and not actor.get("speaking",false):
  mode=6
  cycle=actor.turn15
 if actor.has("phase15"):cycle=actor.phase15
 var dash=clampf(actor.get("run15",0.),0.,1.) if mode==0 else 0.
 var laugh=smoothstep(.015,.23,cycle)*(1.-smoothstep(.764,.97,cycle)) if mode==5 else 0.
 var x=fposmod(cycle,1.)*48.
 var index=floori(x)
 var left=poses[index+48*mode]
 var right=poses[(index+1)%48+48*mode]
 actor.last=index
 var f=x-index
 var sk=actor.sk
 var blend=actor.get("rest",0.) if mode in [0,4] else 0.
 var neutral=poses[48+int(time*11+actor.seq)%48]
 for j in 16:
  var q=left[0][j].slerp(right[0][j],f)
  var p=left[1][j].lerp(right[1][j],f)
  if dash>0.:
   var run_l=poses[index+192]
   var run_r=poses[(index+1)%48+192]
   q=q.slerp(run_l[0][j].slerp(run_r[0][j],f),dash)
   p=p.lerp(run_l[1][j].lerp(run_r[1][j],f),dash)
  if blend>0:
   q=q.slerp(neutral[0][j],blend)
   p=p.lerp(neutral[1][j],blend)
  if j==2:
   var extra=.071*(1.-smoothstep(.78,1.,sk.scale.y))
   p-=q*(Vector3.UP*1.084*extra)
   sk.set_bone_pose_scale(2,Vector3.ONE*(1.+extra))
  sk.set_bone_pose_rotation(j,q)
  sk.set_bone_pose_position(j,p)
 # Each arm has a wrist anchor for soft stretching into the palm.
 for j in 2:
  var fore=11+j*3
  var sign1=1. if j==1 else -1.
  var bind=Vector3(.371*sign1,.522,-.032)
  var wrist=sk.get_bone_pose_rotation(fore+1)*bind+sk.get_bone_pose_position(fore+1)
  var q=sk.get_bone_pose_rotation(fore)
  sk.set_bone_pose_rotation(16+j,q)
  sk.set_bone_pose_position(16+j,wrist-q*bind)
 # Both lip edges meet in the neutral key. Keep oral joints rigid under Head.
 var opening=0.
 if actor.get("speaking",false):
  var beat=sin(seconds*15.+actor.seq)+.23*sin(seconds*25.+actor.seq)
  opening=.155*smoothstep(-.45,1.18,beat)*smoothstep(-.83,-.25,sin(seconds*3.1))
 opening=lerpf(opening,.935+.065*sin(cycle*TAU*6.),laugh)
 actor.model.set_blend_shape_value(0,1.-opening)
 actor.model.set_instance_shader_parameter("green16",1.-smoothstep(.17,.554,opening))

func travel15(a,distance,speed,dt):
 var target=smoothstep(1.78,2.68,speed)
 a.run15=move_toward(a.get("run15",0.),target,clampf(dt,0.,.1)*5.6)
 var step_size=lerpf(.765,1.58,a.run15)*a.sk.scale.y
 a.phase=fposmod(a.phase+distance/maxf(.2,step_size),1.)

func _process(delta):
 if not enabled or g==null:return
 var dt=clampf(delta,0.,.10) if g.mode in ["walk","title9","prologue9","talk9"] or (g.mode=="ride11" and not g.patrol.paused) else 0.
 time+=dt
 frame_no+=1
 var eye:Vector3=g.rig.position
 var body=Vector2(eye.x,-eye.z)
 var indoors=g.zone>=0
 # Give the photographer a clean line of sight only inside the story viewfinder.
 visible=not indoors and not (g.ready_done and (g.story9.relay.active or (g.shown and not g.photo_view and g.story9.can_photo())))
 for idx in range(readers.size()-1,-1,-1):
  var actor=readers[idx]
  if not is_instance_valid(actor.sk) or actor.sk.is_queued_for_deletion():
   readers.remove_at(idx)
   continue
  if not actor.sk.is_visible_in_tree():continue
  if actor.get("speaking",false):continue
  var d=eye.distance_squared_to(actor.sk.global_position)
  _pose(actor,d)
 if indoors:return
 var limit=118. if g.quality else 69.
 if g.fly:limit+=30.
 for actor in walkers:
  var sk=actor.sk
  if actor.get("speaking",false):
   if actor.style==0:actor.wait+=dt
   continue
  var point:Vector2
  var face=0.
  if actor.style==0:
   if g.patrol.active and absf(actor.height)<.5 and dt>0.:
    var here=Vector2(sk.position.x,-sk.position.z)
    var d=here.distance_to(g.patrol.pos)
    if d<11. and d>.1 and here.y> -154 and here.y<76:
     var forward=Vector2(-sin(sk.rotation.y),cos(sk.rotation.y))
     if d<4.5 or forward.dot((g.patrol.pos-here).normalized())>.23:
      actor.dash=1.7
    actor.dash=maxf(0.,actor.get("dash",0.)-dt)
    if actor.dash>0.:actor.wait-=dt*1.63
   var segment=actor.len+1.88
   var walk=fposmod(actor.initial+(time-actor.wait)*actor.speed,segment*2)
   var back=walk>=segment
   var u=fposmod(walk,segment)
   var spin=clampf((u-actor.len-.09)/(1.88-.38),0.,1.)
   var k=smoothstep(0.,1.,spin)
   actor.turn15=spin if spin>0. and spin<1. else -1.
   # Come to a stop, rotate, then accelerate away without snapping the stride phase.
   var s=minf(u,actor.len)
   if u<.39:s=.39*(2.*pow(u/.39,2.)-pow(u/.39,3.))
   if u>actor.len-.39:
    var d=clampf((actor.len-u)/.39,0.,1.)
    s=actor.len-.39*(2.*d*d-d*d*d)
   actor.rest=smoothstep(actor.len-.44,actor.len,u)
   if u<.23:actor.rest=maxf(actor.rest,1.-smoothstep(0.,.23,u))
   point=actor.a.lerp(actor.b,(actor.len-s if back else s)/actor.len)
   var dir:Vector2=actor.b-actor.a
   face=atan2(-dir.x,dir.y)+(PI if back else 0.)+PI*k
   # The two traverses in the central square yield to the east-west flow.
   if actor.seq in [10,11]:
    var blocked=false
    for j in range(4,8):
     var across=walkers[j]
     var span=across.len+1.88
     var phase=fposmod(across.initial+time*across.speed,span*2.)
     var dx=signf(across.b.x-across.a.x)*(1. if phase<span else -1.)
     var from=across.a.x if phase<span else across.b.x
     var tx=(point.x-from-dx*minf(across.len,fposmod(phase,span)))*dx/across.speed
     var dy=(across.a.y-point.y)*signf(dir.y)*(-1. if back else 1.)
     if dy>.89 and dy<1.54 and tx>-.36 and tx<dy/actor.speed+.98:
      blocked=true
      break
    actor.pause=move_toward(actor.pause,1. if blocked else 0.,dt*4.1)
    actor.wait+=dt*actor.pause
    actor.rest=maxf(actor.rest,actor.pause)
   var delta_player:Vector2=point-body
   if not g.fly and absf(g.player.z-actor.height)<1.75 and delta_player.length_squared()<1.66:
    var tangent=dir.normalized().orthogonal()
    var sign_dir=1. if tangent.dot(delta_player)>=0 else -1.
    var side=tangent*sign_dir*(.56 if actor.seq>=LANES.size() else .695)*(1.-smoothstep(.35,1.26,delta_player.length()))
    actor.offset=actor.offset.move_toward(side,dt*2.23)
   elif actor.offset!=Vector2.ZERO:
    actor.offset=actor.offset.move_toward(Vector2.ZERO,dt*.92)
   point+=actor.offset
   if body.distance_squared_to(point)>(limit+1.)*(limit+1.):
    sk.visible=false
    continue
   var dist15=actor.get("prev15",point).distance_to(point)
   actor.prev15=point
   if dist15<.75 and dt>.0001:
    travel15(actor,dist15,actor.speed*(2.63 if g.patrol.active and actor.get("dash",0.)>0. else 1.),dt)
   sk.position=Vector3(point.x,actor.height+(g.ground.height(point.x,point.y) if actor.height>0. and actor.height<1. else 0.),-point.y)
   sk.rotation.y=face
  var dist=eye.distance_squared_to(sk.position)
  var was=sk.visible
  sk.visible=dist<=limit*limit and (g.fly or sk.position.distance_squared_to(eye-Vector3.UP*1.52)>.165)
  if sk.visible:
   var running=g.patrol.active and actor.get("dash",0.)>0.
   _pose(actor,dist,not was or running)
