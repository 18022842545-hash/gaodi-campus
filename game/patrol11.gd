extends Node3D
const PROP=preload("res://cast9.gd")
const UI=preload("res://panel11.gd")
const B=preload("res://boundary17.gd")
var SPOTS
var field
var transfer=preload("res://handoff17.gd").new()
var locals=[]
var focus=null
var zoom=false
var shadow_before=0.
var allow_pair=true
const ORIGIN=Vector2(-28.,-72.)
var g
var panel=UI.new()
var active=false
var paused=false
var built=false
var lobby=false
var cover=[]
var hidden_trees=[]
var stems={}
var home=[]
var bike
var wheels=[]
var rider
var brake
var pos=ORIGIN
var heading=0.
var speed=0.
var turn=0.
var cam=0.
var clock=0.
var next=0.
var index=0
var batch=0
var gain=0
var escape=0
var caught=0
var record=0
var stalls=[]
var suspects=[]
var feed
var camera
var film_id=-1
var screen=0.
var alert
var motor
var paid
var beep
var toast=""
var toast_time=0.
var blocked=0.
var style=1
var flashing=0.
var ledger="user://"
var written=true
var target=null
var distance=1e5
var emergency=0.
var hold=0.
var rearview=false
func setup(game):
 g=game
 SPOTS=g.boundary17.data.spots
 field=g.boundary17.data.field
 for stem in g.saplings:
  var x=floori(stem.x/8.)
  for idx in range(x-1,x+2):
   if not stems.has(idx):stems[idx]=[]
   stems[idx].append(stem)
 visible=false
 if g.scan or g.verify:
  ledger=OS.get_environment("GAODI_TEST_DIR")
  if not ledger.is_absolute_path():ledger=""
 load_wallet()
 set_process(false)

func load_wallet():
 if ledger=="":return
 var best=-1
 for j in 2:
  var filename=ledger.path_join("patrol11_%d.json"%j)
  if not FileAccess.file_exists(filename):continue
  var value=JSON.parse_string(FileAccess.get_file_as_string(filename))
  if value is Dictionary and value.get("count") is float and value.get("count")>=0 and value.count<=999999 and value.get("yuan")==2*value.count and value.get("meals")==value.count and value.get("best17",0.) is float:
   if value.count>best:
    best=int(value.count)
    caught=best
    record=clampi(int(value.get("best17",0)),0,best)
func save_wallet():
 if ledger=="" or g.verify:return
 var file=FileAccess.open(ledger.path_join("patrol11_%d.json"%(caught%2)),FileAccess.WRITE)
 written=file!=null
 if file:
  file.store_string(JSON.stringify({"count":caught,"yuan":2*caught,"meals":caught,"best17":record}))
  file.flush()
  written=file.get_error()==OK
  file.close()

func text3(parent,msg,at,color,scale,reverse=false):
 var t=Label3D.new()
 t.font=g.hud.font
 t.font_size=75
 t.pixel_size=scale
 t.outline_size=0
 t.text=msg
 t.modulate=Color(color)
 t.position=at
 t.double_sided=false
 t.shaded=true
 if reverse:t.rotation.y=PI
 parent.add_child(t)
 return t
func model():
 bike=Node3D.new()
 add_child(bike)
 var f=FileAccess.open("res://scooter11.meshdata",FileAccess.READ)
 for j in 4:
  var n=f.get_32()
  var ar=[]
  ar.resize(Mesh.ARRAY_MAX)
  ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
  var m=ArrayMesh.new()
  m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
  var material=StandardMaterial3D.new()
  material.vertex_color_use_as_albedo=true
  material.vertex_color_is_srgb=true
  material.roughness=.34 if j==0 else .64
  material.metallic=.11 if j==0 else .013
  material.cull_mode=BaseMaterial3D.CULL_DISABLED
  m.surface_set_material(0,material)
  var ob=MeshInstance3D.new()
  ob.mesh=m
  bike.add_child(ob)
  if j==1 or j==2:
   ob.position=Vector3(0,.222,.555 if j==1 else -.55)
   wheels.append(ob)
  if j==3:rider=ob
 assert(f.get_position()==f.get_length())
 var badge=text3(rider,"保 安",Vector3(0,1.179,.332),"ffffff",.00126)
 badge.rotation.x=.25
 text3(bike,"巡  06",Vector3(0,.447,.823),"0b202b",.00058)
 brake=PROP.shape(bike,Vector3(0,.59,.795),Vector3(.205,.038,.008),"d52f22").material_override
 brake.emission_enabled=true
 brake.emission=Color("ff2815")
 var spot=SpotLight3D.new()
 bike.add_child(spot)
 spot.position=Vector3(0,1.01,-.48)
 spot.rotation.x=-.29
 spot.spot_angle=29.
 spot.spot_range=12.
 spot.light_color=Color("ffedc8")
 spot.light_energy=2.8
func bag(parent,dual=false):
 var obj=Node3D.new()
 parent.add_child(obj)
 PROP.shape(obj,Vector3(0,-.155,0),Vector3(.256,.204,.186),"cf7d34")
 PROP.shape(obj,Vector3(0,-.068,0),Vector3(.272,.049,.193),"f8c886")
 for side in [-1,1]:
  PROP.shape(obj,Vector3(0,-.159,side*.095),Vector3(.095,.079,.008),"f6e7c7")
  PROP.shape(obj,Vector3(0,-.157,side*.101),Vector3(.055,.015,.007),"be572a")
  if dual:
   for k in [-1,1]:
    var strap=PROP.shape(obj,Vector3(k*.035,-.03,side*.073),Vector3(.011,.071,.012),"fff1cc")
    strap.rotation.x=.24*side
   PROP.shape(obj,Vector3(0,.001,side*.081),Vector3(.081,.012,.012),"fff1cc")
  else:PROP.shape(obj,Vector3(.06*side,-.029,0),Vector3(.009,.073,.012),"fff1cc")
 if not dual:PROP.shape(obj,Vector3(0,.006,0),Vector3(.133,.012,.012),"fff1cc")
 g.boundary17.merge(obj,155.)
 return obj
func world(p):
 return Vector3(p.x,g.ground.height(p.x,p.y)+.034,-p.y)
func audio(path):
 var a=AudioStreamPlayer.new()
 add_child(a)
 a.stream=load("res://art/"+path+".wav")
 return a
func build():
 model()
 for i in SPOTS.size():transfer.build(self,i,SPOTS[i])
 everyday()
 beep=audio("alert11")
 paid=audio("paid11")
 motor=audio("motor11")
 motor.finished.connect(func():
  if active and not paused and not g.scan:motor.play()
 )
 if not g.verify:
  feed=SubViewport.new()
  add_child(feed)
  feed.world_3d=g.get_viewport().world_3d
  feed.size=Vector2i(576,324)
  feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
  feed.msaa_3d=Viewport.MSAA_2X
  camera=Camera3D.new()
  feed.add_child(camera)
  camera.fov=52.
  camera.far=105.
  camera.current=true
 built=true
func showcase(t):
 if active or g.verify:return
 if not built:build()
 if not lobby:
  lobby=true
  visible=true
  for s in stalls:s[0].visible=false
  g.rig.fov=43.
  bike.position=world(Vector2(-26.3,-47.))
  bike.rotation=Vector3(0,.93,0)
  brake.emission_energy_multiplier=1.3
 var d=bike.position
 var drift=.22*sin(t*.28)
 g.rig.position=d+Vector3(-1.55+drift,1.162+.053*cos(t*.31),3.99)
 g.rig.look_at(d+Vector3(-1.10,1.26,-.35))
func hide_lobby():
 if not lobby:return
 lobby=false
 visible=false
 for s in stalls:s[0].visible=true
func start():
 if active:return
 hide_lobby()
 if not built:build()
 if g.photo_view:g.camera_view()
 if g.sitting:g.seat()
 home=[g.player,g.yaw,g.pitch,g.rig.fov,g.mood,g.fly,g.shown,g.district.rainy,g.before_sit]
 shadow_before=g.sun.directional_shadow_max_distance
 active=true
 visible=true
 g.fly=false
 g.shown=true
 g.set_sun(1)
 g.warp(Vector3(ORIGIN.x,ORIGIN.y,0),0.,0.)
 g.open_panel("ride11")
 if not g.scan and not g.verify:Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
 g.district.skytime(true)
 reset()
 set_process(not g.scan and not g.verify)
func reset():
 reset_group()
 zoom=false
 pos=ORIGIN
 heading=PI
 cam=0.
 turn=0.
 speed=0.
 paused=false
 motor.stream_paused=false
 toast_time=0.
 blocked=0.
 hold=0.
 rearview=false
 next=0.
 clock=0.
 gain=0
 batch=0
 escape=0
 index=0
 screen=0.
 target=null
 film_id=-1
 if not g.scan and not g.verify:motor.play()
 summon(0)
 surroundings()
 paint(0.)
func stop():
 if not active:return
 for ob in hidden_trees:ob.visible=true
 hidden_trees.clear()
 active=false
 visible=false
 g.sun.directional_shadow_max_distance=shadow_before
 motor.stop()
 beep.stop()
 set_process(false)
 if feed:feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 for a in suspects:a.body.sk.queue_free()
 suspects=[]
 target=null
 g.set_sun(home[4])
 g.district.rainy=home[7]
 g.warp(home[0],rad_to_deg(home[1]),rad_to_deg(home[2]))
 g.rig.fov=home[3]
 g.fly=home[5]
 g.shown=home[6]
 g.before_sit=home[8]
 g.update_view()
 g.story9.close()
 g.district.skytime(true)
 g.notify("巡逻结束    ·    本班 %d 单    +%d 元    +%d 份饭"%[gain,gain*2,gain],4.)
func pause():
 paused=not paused
 rearview=false
 motor.stream_paused=paused
 if paused:beep.stop()
 if not g.scan and not g.verify:Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if paused else Input.MOUSE_MODE_CAPTURED
 if feed:feed.render_target_update_mode=SubViewport.UPDATE_ALWAYS if not paused and screen>0 else SubViewport.UPDATE_DISABLED
 g.hud.queue_redraw()
func reset_group():
 for a in suspects:a.body.sk.queue_free()
 suspects.clear()
 target=null
 focus=null
 screen=0.
 film_id=-1
 if feed:feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 for st in stalls:
  st[1].material_override.emission_energy_multiplier=0.
  st[4].sk.visible=false
  st[3].visible=false
func draw_id(u,available):
 var sum=0.
 for k in available:sum+=2.5 if k==8 else 1.
 var left=u*sum
 for k in available:
  left-=2.5 if k==8 else 1.
  if left<0.:return k
 return available.back()
func roll():
 var eligible=[]
 var anchor=-1
 var pending=0
 for a in suspects:
  if not a.done:
   anchor=a.id
   pending+=1
 if pending>=2 or anchor==8 or (pending==1 and not allow_pair):return -1
 for k in SPOTS.size():
  if k==anchor or (k==8 and pending>0):continue
  if suspects.any(func(a):return a.id==k):continue
  if anchor>=0 and not SPOTS[anchor].pairs.has(float(k)):continue
  eligible.append(k)
 if eligible.is_empty():return -1
 return draw_id(randf(),eligible)
func summon(i,variant=-1,amount=0):
 if i<0 or suspects.any(func(a):return a.id==i):return
 var st=stalls[i]
 var info=SPOTS[i]
 var n=st[6]
 var side=B.axis(n)
 var num=(randi_range(2,3) if amount==0 else amount) if i==8 else 1
 st[4].sk.visible=true
 for j in num:
  var path=info.paths[(variant+j)%info.paths.size() if variant>=0 else randi()%info.paths.size()]
  var start=B.v(info.at)+side*(.17 if info.gate else -.215)
  if not info.gate:start-=n*.104
  var route=PackedVector2Array([start])
  for xy in path.points:route.append(B.v(xy))
  var body=g.crowd._person(self,[0,6,2,5][(batch+i+j)%4],1)
  var parcel=bag(body.sk,not info.gate)
  parcel.visible=false
  var waiting=start-n*(2.32+.78*j)+side*(.67*j)
  if i==8:waiting=start-n*(2.4+.36*j)+side*(1.24*j)
  var who={"id":i,"body":body,"parcel":parcel,"at":waiting,"route":route,"s":0.,"segment":1,"pickup":false,"remaining":path.length,"done":false,"away":0.}
  who.merge_at=info.lead+3.7*j
  who.waiting=waiting
  who.lane=j
  who.flee=false
  who.velocity=1.88
  who.door=route[route.size()-1]
  who.school=path.name
  who.reached=false
  who.spotted=0.
  who.known=info.gate
  who.zone=st[2]-n*5.
  who.grip=-1.
  suspects.append(who)
  update_person(who,0.)
 allow_pair=suspects.size()==1 and randf()<.19
 batch+=1
 next=clock+maxf(23.,info.lead+10.)
 signal_cam(suspects[-num])
 choose()
func signal_cam(a):
 flashing=1.
 if SPOTS[a.id].gate:
  film_id=a.id
  screen=5.2
  var st=stalls[a.id]
  if feed:
   camera.global_position=st[0].to_global(Vector3(2.1,3.34,5.39))
   camera.look_at(st[0].to_global(Vector3(.18,1.02,2.27)))
   feed.render_target_update_mode=SubViewport.UPDATE_ALWAYS
 else:
  film_id=-1
  screen=0.
  if feed:feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 say(SPOTS[a.id].title+"   ·   "+("门口监控报警" if SPOTS[a.id].gate else ("发现取餐人" if a.known else "有人取餐，请搜索红圈")),3.2)
 if not g.scan and not g.verify:beep.play()
func cell(p):
 var x=450+roundi(p.x)
 var y=170-roundi(p.y)
 return x>=0 and x<901 and y>=0 and y<341 and field[y][x]=="."
func sight(p,q):
 var segments=ceili(p.distance_to(q)/.46)
 for j in range(1,segments):
  var v=p.lerp(q,float(j)/segments)
  if not cell(v) or g.boundary17.solid(v):return false
 return true
func look(a):
 var delta=a.at-pos
 if delta.length_squared()>38.*38.:return false
 var front=Vector2(sin(heading),cos(heading))*(-1. if rearview else 1.)
 return (delta.length_squared()<13.69 or front.dot(delta.normalized())>.757) and sight(pos,a.at)
func sees(a):
 var delta=pos-a.at
 var range2=delta.length_squared()
 if range2>25.*25. or range2<.01:return false
 var front=(a.route[a.segment]-a.at).normalized()
 var turning=a.s<a.merge_at+3.2 or fposmod(a.s+float(a.id)*.27,2.63)<.6
 if range2>36. and not turning and delta.normalized().dot(front)<.12:return false
 return sight(a.at,pos)
func reach_school(a):
 if a.done or a.at.distance_to(a.door)>.15:return false
 a.reached=true
 a.done=true
 a.away=2.
 a.body.sk.visible=false
 escape+=1
 stalls[a.id][1].material_override.emission_energy_multiplier=0.
 say("对方跑进"+g.location17(a.school)+"，已逃脱",2.45)
 return true
func update_person(a,dt):
 a.s+=dt
 if a.done:
  a.away+=dt
  if a.away>1.95:a.body.sk.visible=false
  return
 var st=stalls[a.id]
 var old=a.at
 var t=a.s-a.merge_at
 var n=st[6]
 if t<1.28:
  var phase=smoothstep(-4.3,-1.32,t)
  a.at=a.waiting.lerp(a.route[0],phase)
 if not a.known and look(a):a.known=true
 if not a.known and a.zone.distance_to(a.at)>24.:
  a.zone=(a.at/24.).round()*24.
 if t>=.04:a.pickup=true
 if a.pickup:
  if not a.flee and sees(a):
   a.flee=true
   a.spotted=1.45
  a.spotted=maxf(0.,a.spotted-dt)
  if t>=1.28:
   var aim=5.06+.22*float(a.id%3) if a.flee else 1.96
   a.velocity=move_toward(a.velocity,aim,dt*6.25)
   a.at=a.at.move_toward(a.route[a.segment],dt*a.velocity)
   a.remaining=maxf(0.,a.remaining-a.at.distance_to(old))
   if a.at.distance_to(a.route[a.segment])<.025:
    if a.segment+1<a.route.size():a.segment+=1
    elif reach_school(a):return
 var vel=a.at-old
 var body=a.body
 body.sk.position=world(a.at)
 if t<1.28:body.sk.rotation.y=-atan2(n.x,n.y)+(.0 if SPOTS[a.id].gate else -.13)
 elif vel.length_squared()>.000001:body.sk.rotation.y=atan2(-vel.x,vel.y)
 body.style=0 if vel.length()>.0001 else 1
 body.rest=0.
 body.clock15=a.s
 g.crowd.travel15(body,vel.length(),vel.length()/maxf(.0001,dt),dt)
 var dsq=pos.distance_squared_to(a.at)
 if a.id==film_id and screen>0.:dsq=0.
 body.sk.visible=dsq<155.*155.
 if body.sk.visible or g.scan:
  g.crowd._pose(body,dsq*8.,true)
  if t>=-1.76 and t<1.28:
   transfer.pass_bag(a,st,t,SPOTS[a.id].gate)
  elif a.pickup:
   a.parcel.visible=true
   var gate=SPOTS[a.id].gate
   a.parcel.position=PROP.pivot(body.sk,12 if gate else 15,Vector3(-.369 if gate else .369,.462,-.033))
   a.parcel.rotation=Vector3(.19*sin(a.s*9.),0,0)
  else:a.parcel.visible=false
 st[1].material_override.emission_energy_multiplier=2.5+2.4*sin(clock*12.)
func choose():
 target=null
 focus=null
 distance=1.e6
 var nearest=INF
 for a in suspects:
  if a.done:continue
  var d=pos.distance_to(a.at)
  var rank=d+(0. if a.pickup else 3.)+a.lane*.12
  if rank<nearest:nearest=rank;focus=a
  if a.pickup and d<distance:distance=d;target=a
func everyday():
 for i in SPOTS.size():
  var st=stalls[i]
  var n=st[6]
  for j in (4 if i==8 else (3 if i<3 else 1)):
   var a=g.crowd._person(st[0],(3*i+j+1)%8,0)
   a.at=st[2]
   a.id17=i
   a.slot=j
   a.model.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
   a.sk.visible=false
   locals.append(a)
func surroundings():
 for k in stalls.size():
  var st=stalls[k]
  var near=st[2].distance_squared_to(pos)<10000. or (screen>0. and k==film_id)
  st[0].visible=near
  if not near:continue
  var at_counter=suspects.any(func(a):return a.id==k and not a.done and a.s<a.merge_at+1.28)
  st[4].sk.visible=at_counter
  if at_counter and not suspects.any(func(a):return a.id==k and absf(a.s-a.merge_at)<1.8):transfer.pose_courier(st,0.,Vector3.ZERO)
 for a in locals:
  var st=stalls[a.id17]
  if not st[0].visible:continue
  var j=a.slot
  var t=clock*.38+j*2.1+a.id17
  var loc=Vector2(4.72*sin(t)+.4,5.7+j*.92)
  if a.id17==8:
   loc=Vector2(6.+4.*j+3.2*sin(t),8.+1.24*j) if j>0 else Vector2(2.23+sin(t)*.76,3.86)
  elif a.id17>=3:loc=Vector2(5.27+sin(t)*1.64,3.86)
  var p=st[2]+B.axis(st[6])*loc.x-st[6]*loc.y
  var dsq=pos.distance_squared_to(p)
  if screen>0. and a.id17==film_id:dsq=36.
  a.sk.visible=dsq<75.*75. and cell(p) and not g.boundary17.solid(p)
  if not a.sk.visible:continue
  a.sk.global_position=world(p)
  var tangent=B.axis(st[6])*(1. if cos(t)>0. else -1.)
  a.sk.rotation.y=atan2(-tangent.x,tangent.y)-st[0].rotation.y
  a.phase=fposmod((loc.x/.765)/a.sk.scale.y+500.,1.)
  g.crowd._pose(a,dsq*32.,true)

func say(note,seconds):
 toast=note
 toast_time=seconds
func take():
 if paused or not active:return false
 choose()
 if target==null or distance>3.7 or not sight(pos,target.at):
  if toast_time<.2:
   var note="靠近红点，进入 3.7 米内再拦下" if target!=null else "等待取餐报警"
   if target!=null and distance<=3.7:note="前方有遮挡，绕到同一侧再拦下"
   say(note,1.12)
  return false
 var a=target
 a.done=true
 a.parcel.visible=false
 a.body.style=1
 a.body.sk.rotation.y=atan2(a.at.x-pos.x,pos.y-a.at.y)
 g.crowd._pose(a.body,.01,true)
 if film_id==a.id:
  screen=0.
  if feed:feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 stalls[a.id][1].material_override.emission_energy_multiplier=0.
 gain+=1
 caught+=1
 record=maxi(gain,record)
 speed=0.
 hold=.57
 save_wallet()
 if not g.scan and not g.verify:paid.play()
 say("拦截成功     + 2 元     + 1 份饭",2.38)
 choose()
 if target==null:next=clock+3.12
 transfer.pose_courier(stalls[a.id],0.,Vector3.ZERO)
 return true
func can_go(p):
 if not cell(p) or g.boundary17.solid(p):return false
 if p.y< -167.42:return false
 for edge in range(g.perimeter.size()-1):
  var a=g.perimeter[edge]
  var b=g.perimeter[edge+1]
  if Geometry2D.get_closest_point_to_segment(p,a,b).distance_squared_to(p)<1.18:return false
 for k in 3:
  var q=p-stalls[k][2]
  var n=stalls[k][6]
  if absf(q.dot(B.axis(n)))<1.46 and absf(q.dot(n)+.84)<.94:return false
 for v in stems.get(floori(p.x/8.),[]):
  if absf(v.x-p.x)<.65 and absf(v.y-p.y)<.65:return false
 var h=g.ground.height(p.x,p.y)
 var pt=Vector3(p.x,p.y,h)
 var z=g.surface(pt,pt)
 return z>=-.001 and absf(z-h)<.13 and absf(h-g.ground.height(pos.x,pos.y))<.29
func drive(dt,throttle,steer,boost,braking):
 if hold>0.:throttle=0.;braking=true
 var goal=(13.6 if boost else 9.8)*throttle if throttle>0. else 4.45*throttle
 if braking:goal=0.
 var accel=19. if braking or speed*throttle<0. else 7.7 if throttle!=0. else 4.8
 speed=move_toward(speed,goal,accel*dt)
 turn=lerpf(turn,steer,1.-exp(-dt*12.))
 var omega=turn*lerpf(2.49,1.39,clampf(absf(speed)/14.,0.,1.))
 heading=wrapf(heading+dt*omega*(-1. if speed<-.3 else 1.),-PI,PI)
 var delta=Vector2(sin(heading),cos(heading))*speed*dt
 var steps=maxi(1,ceili(delta.length()/.17))
 for k in steps:
  var q=pos+delta/steps
  if delta.is_zero_approx() or can_go(q):
   pos=q
  else:
   speed=0.
   blocked=.8
   break
 for wheel in wheels:wheel.rotate_x(-speed*dt/.222)
 wheels[1].rotation.y=-turn*.26
 brake.emission_energy_multiplier=3.2 if braking or speed*throttle<0. else .44
 motor.volume_db=lerpf(-35.,-18.,clampf(absf(speed)/11.,0,1))
 motor.pitch_scale=.69+absf(speed)*.094
func paint(dt):
 g.sun.directional_shadow_max_distance=86. if g.quality else 57.
 var center=world(pos)
 g.player=Vector3(pos.x,pos.y,center.y-.034)
 g.yaw=heading
 bike.position=center
 var step=Vector2(sin(heading),cos(heading))*.55
 var slope=world(pos+step).y-world(pos-step).y
 bike.rotation=Vector3(atan2(slope,1.1),-heading,-turn*.14*clampf(absf(speed)/9.,0.,1.))
 rider.position.y=sin(clock*14.)*minf(absf(speed)*.00045,.005)
 cam=lerp_angle(cam,heading,1.-exp(-dt*7.7)) if dt>0 else heading
 var angle=cam+(PI if rearview else 0.)
 var dir=Vector3(sin(angle),0.,-cos(angle))
 g.rig.position=center-dir*(4.52+absf(speed)*.062)+Vector3.UP*2.6
 g.rig.look_at(center+Vector3.UP*.89+dir*1.86)
 for ob in hidden_trees:ob.visible=true
 hidden_trees.clear()
 for ob in cover:
  var offset=ob.position-g.rig.position
  if absf(offset.x)>7. or absf(offset.z)>7.:continue
  var terrain=Vector2(offset.x,offset.z)
  var axis=Vector2(dir.x,dir.z)
  if (terrain-axis*clampf(terrain.dot(axis),0.,3.75)).length()<2.34:
   ob.visible=false
   hidden_trees.append(ob)
 g.rig.fov=lerpf(49.,56.,minf(1.,absf(speed)/13.6))
 g.hud.queue_redraw()
func tick(dt,throttle,steer,boost,braking):
 if paused or not active:return
 clock+=dt
 hold=maxf(hold-dt,0.)
 toast_time=maxf(toast_time-dt,0.)
 blocked=maxf(blocked-dt,0.)
 flashing=maxf(flashing-dt,0.)
 if screen>0.:
  screen=maxf(0.,screen-dt)
  if screen==0. and feed:feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 if clock>=next and suspects.size()<3:
  var slot=roll()
  if slot>=0:summon(slot)
  else:next=clock+2.
 for i in range(suspects.size()-1,-1,-1):
  var a=suspects[i]
  update_person(a,dt)
  if a.away>1.94:
   a.body.sk.queue_free()
   suspects.remove_at(i)
 choose()
 if distance<3.7 and speed>0. and target!=null:
  var block_dir=Vector2(sin(heading),cos(heading))
  if block_dir.dot((target.at-pos).normalized())>.5:braking=true
 if distance<1.72 and speed>0. and target!=null:
  if Vector2(sin(heading),cos(heading)).dot((target.at-pos).normalized())>.64:speed=0.;throttle=0.
 drive(dt,throttle,steer,boost,braking)
 surroundings()
 choose()
 paint(dt)
func _process(dt):
 if active and not paused and not g.background8:
  var t=clampf(g.held(KEY_W,KEY_S)+g.held(KEY_UP,KEY_DOWN),-1.,1.)
  var s=clampf(g.held(KEY_D,KEY_A)+g.held(KEY_RIGHT,KEY_LEFT),-1.,1.)
  rearview=Input.is_physical_key_pressed(KEY_C)
  tick(minf(dt,.085),t,s,Input.is_physical_key_pressed(KEY_SHIFT),Input.is_physical_key_pressed(KEY_Q))
func key(code):
 if code==KEY_ESCAPE or code==KEY_P:pause()
 elif code==KEY_F5 or (paused and code==KEY_X):stop()
 elif paused:
  if code==KEY_ENTER:pause()
 elif code in [KEY_SPACE,KEY_E]:take()
 elif code==KEY_M:zoom=not zoom
 elif code==KEY_R:
  pos=ORIGIN;heading=PI;speed=0.;turn=0.;paint(0.)
 elif code==KEY_T:g.set_sun((g.mood+1)%3)
 elif code==KEY_F9:
  g.district.rainy=not g.district.rainy
  g.district.skytime(true)
 elif code==KEY_H:g.shown=not g.shown
 elif code==KEY_F8:
  g.power8()
  paint(0.)
 elif code==KEY_F11:DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if DisplayServer.window_get_mode()==DisplayServer.WINDOW_MODE_FULLSCREEN else DisplayServer.WINDOW_MODE_FULLSCREEN)
 g.hud.queue_redraw()
