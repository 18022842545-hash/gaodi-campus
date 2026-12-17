extends Node3D
const PROP=preload("res://cast9.gd")
const UI=preload("res://panel11.gd")
const SPOTS=[
 ["广场南侧",-30.,-46.],["学海西路",6.,-31.],
 ["南门东侧",-4.,-141.],["礼堂东路",-62.,-113.],
 ["林荫道口",-61.,-28.],["南门西侧",-40.,-144.]]
const MAP="res://routes11.json"
var field
var routes
const ORIGIN=Vector2(-28.,-72.)
const GOLD="f7d078"
const BLACK="192831"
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
 var guide=JSON.parse_string(FileAccess.get_file_as_string(MAP))
 field=guide.field
 routes=guide.routes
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
  if value is Dictionary and value.get("count") is float and value.get("count")>=0 and value.count<=999999 and value.get("yuan")==2*value.count and value.get("meals")==value.count and value.get("best") is float:
   if value.count>best:
    best=int(value.count)
    caught=best
    record=clampi(int(value.best),0,best)
func save_wallet():
 if ledger=="" or g.verify:return
 var file=FileAccess.open(ledger.path_join("patrol11_%d.json"%(caught%2)),FileAccess.WRITE)
 written=file!=null
 if file:
  file.store_string(JSON.stringify({"count":caught,"yuan":2*caught,"meals":caught,"best":record}))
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
func bag(parent):
 var obj=Node3D.new()
 parent.add_child(obj)
 PROP.shape(obj,Vector3(0,-.155,0),Vector3(.256,.204,.186),"cf7d34")
 PROP.shape(obj,Vector3(0,-.068,0),Vector3(.272,.049,.193),"f8c886")
 for side in [-1,1]:
  PROP.shape(obj,Vector3(0,-.159,side*.095),Vector3(.095,.079,.008),"f6e7c7")
  PROP.shape(obj,Vector3(0,-.157,side*.101),Vector3(.055,.015,.007),"be572a")
  PROP.shape(obj,Vector3(.06*side,-.029,0),Vector3(.009,.073,.012),"fff1cc")
 PROP.shape(obj,Vector3(0,.006,0),Vector3(.133,.012,.012),"fff1cc")
 return obj
func stall(k):
 var def=SPOTS[k]
 var base=Node3D.new()
 var p=Vector2(def[1],def[2])
 add_child(base)
 base.position=world(p)
 var make=PROP.shape
 for j in [-1,1]:
  for s in [-1,1]:
   make.call(base,Vector3(j*.86,1.04,s*.307),Vector3(.062,2.08,.054),BLACK)
 for i in 3:
  make.call(base,Vector3(0,.206+.57*i,0),Vector3(1.823,.061,.754),"cda782")
 make.call(base,Vector3(0,.786,0),Vector3(1.727,1.21,.041),"244449")
 make.call(base,Vector3(0,2.077,0),Vector3(2.162,.136,1.293),"155252")
 make.call(base,Vector3(0,1.943,0),Vector3(2.002,.312,.735),"195856")
 for j in [-1,1]:
  make.call(base,Vector3(0,1.787,.388*j),Vector3(1.966,.037,.055),GOLD)
  text3(base,"0%d   /   取 餐 处"%(k+1),Vector3(0,1.95,.377*j),"fff7da",.0025,j<0)
 for j in [-1,1]:
  for i in 3:
   var package=bag(base)
   package.position=Vector3(-.532+i*.54,1.638,j*.165)
   package.scale*=.89
   if j>0 and i==2:package.name="parcel"
   var more=bag(base)
   more.position=Vector3(-.53+i*.54,1.067,j*.168)
   more.scale*=.95
 make.call(base,Vector3(-.76,2.824,0),Vector3(.067,1.55,.068),"4d5c5b")
 make.call(base,Vector3(-.32,3.543,0),Vector3(.98,.055,.052),BLACK)
 var lens=make.call(base,Vector3(.155,3.444,0),Vector3(.448,.162,.183),"fff5df")
 lens.rotation.z=-.54
 make.call(base,Vector3(.351,3.335,0),Vector3(.111,.126,.144),BLACK).rotation.z=-.54
 var beacon=make.call(base,Vector3(.0,2.237,0),Vector3(.161,.0,.2),"d73a31",true)
 beacon.rotation.x=0
 beacon.material_override.emission_enabled=true
 beacon.material_override.emission=Color("ff2c17")
 stalls.append([base,beacon,p,base.get_node("parcel")])
func world(p):
 return Vector3(p.x,maxf(.0,g.ground.height(p.x,p.y))+.034,-p.y)
func audio(path):
 var a=AudioStreamPlayer.new()
 add_child(a)
 a.stream=load("res://art/"+path+".wav")
 return a
func build():
 model()
 for i in SPOTS.size():stall(i)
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
 for a in suspects:a.body.sk.queue_free()
 suspects=[]
 for x in stalls:
  x[1].material_override.emission_energy_multiplier=0.
  x[3].visible=true
 pos=ORIGIN
 heading=0.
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
 paint(0.)
func stop():
 if not active:return
 for ob in hidden_trees:ob.visible=true
 hidden_trees.clear()
 active=false
 visible=false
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
func summon(i):
 for a in suspects:
  if a.id==i:
   index=(index+1)%SPOTS.size()
   return
 var st=stalls[i]
 var start=st[2]+Vector2(.58,-.93)
 var data=SPOTS[i]
 var route=PackedVector2Array([start])
 for xy in routes[i]:route.append(Vector2(xy[0],xy[1]))
 var body=g.crowd._person(self,(2+i*3+batch)%8,1)
 var parcel=bag(body.sk)
 parcel.visible=false
 var who={"id":i,"body":body,"parcel":parcel,"at":start+Vector2(0,-2.83),"route":route,"s":0.,"segment":1,"pickup":false,"remaining":0.,"done":false,"step":0.,"pace":minf(3.65,2.52+.11*batch),"away":0.}
 who.flee=false
 who.velocity=1.88
 who.door=route[route.size()-1]
 who.school="博文" if who.door.x<0 else "博学"
 who.reached=false
 who.spotted=0.
 for j in range(1,route.size()):who.remaining+=route[j].distance_to(route[j-1])
 suspects.append(who)
 st[3].visible=true
 update_person(who,0.)
 batch+=1
 next=clock+(9. if batch==1 else maxf(8.5,15.5-batch*.52))
 index=(i+1)%SPOTS.size()
func signal_cam(a):
 a.pickup=true
 a.parcel.visible=true
 film_id=a.id
 screen=4.
 flashing=1.
 var st=stalls[a.id]
 st[3].visible=false
 if feed:
  camera.global_position=st[0].position+Vector3(4.7,4.5,4.18)
  camera.look_at(st[0].position+Vector3(.61,1.04,.45))
  feed.render_target_update_mode=SubViewport.UPDATE_ALWAYS
 if not g.scan and not g.verify:beep.play()
func sight(p,q):
 var n=ceili(p.distance_to(q)/.72)
 for j in range(1,n):
  var v=p.lerp(q,float(j)/n)
  if Rect2(-43.,-110.,29.,25.).has_point(v) or field[78-roundi(v.y)][191+roundi(v.x)]=="#":return false
  for st in stalls:
   if absf(st[2].x-v.x)<.91 and absf(st[2].y-v.y)<.42:return false
 return true
func sees(a):
 var delta=pos-a.at
 var range2=delta.length_squared()
 if range2>25.*25. or range2<.01:return false
 var front=(a.route[a.segment]-a.at).normalized()
 var turning=a.s<=3.2 or fposmod(a.s+float(a.id)*.27,2.63)<.6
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
 if toast_time<.1:say("对方跑进"+a.school+"书院，逃脱成功",2.45)
 return true
func update_person(a,dt):
 a.s+=dt
 var st=stalls[a.id]
 var old=a.at
 if a.done:
  a.away+=dt
  if a.away>1.95:a.body.sk.visible=false
  return
 if a.s<1.6:a.at=a.at.move_toward(a.route[0],dt*1.88)
 elif not a.pickup:signal_cam(a)
 if a.pickup:
  if not a.flee and a.s>2.18 and sees(a):
   a.flee=true
   a.spotted=1.45
  a.spotted=maxf(0.,a.spotted-dt)
  if a.s>=3.58 or a.flee:
   var to_speed=5.06+.22*float(a.id%3) if a.flee else 1.96
   a.velocity=move_toward(a.velocity,to_speed,dt*6.25)
   a.at=a.at.move_toward(a.route[a.segment],dt*a.velocity)
   a.remaining=maxf(0.,a.remaining-a.at.distance_to(old))
   if a.at.distance_to(a.route[a.segment])<.025:
    if a.segment+1<a.route.size():a.segment+=1
    elif reach_school(a):return
  st[1].material_override.emission_energy_multiplier=2.5+2.4*sin(clock*12.)
 var vel=a.at-old
 var body=a.body
 body.sk.position=world(a.at)
 if vel.length_squared()>.000001:body.sk.rotation.y=atan2(-vel.x,vel.y)
 body.style=0 if vel.length()>.0001 else 1
 body.rest=.0
 body.phase+=vel.length()/(2.28 if a.flee else 1.54)
 g.crowd._pose(body,.1,true)
 if a.flee:run_pose(body)
 if a.s>1.22 and a.s<2.16:PROP.wave(body,-1.,.56*sin(PI*(a.s-1.22)/.94),a.s)
 var hand=PROP.pivot(body.sk,12,Vector3(-.246,.797,-.046))
 a.parcel.position=hand+Vector3(-.068,.012,0.)
 a.parcel.rotation.x=.184*sin(a.s*9.)
func run_pose(body):
 var swing=sin(TAU*body.phase)
 var sk=body.sk
 var tilt=Quaternion(Vector3.RIGHT,-.164)
 for j in [1,2,3,10,11,12,13,14,15]:PROP.bend(sk,j,Vector3(0,.86,0),tilt)
 for sign1 in [-1,1]:
  var b=10 if sign1<0 else 13
  var pivot=PROP.pivot(sk,b,Vector3(.197*sign1,1.384,0))
  var arm=Quaternion(Vector3.RIGHT,-.43+float(sign1)*swing*.55)
  for k in range(b,b+3):PROP.bend(sk,k,pivot,arm)
  var elbow=PROP.pivot(sk,b+1,Vector3(.236*sign1,1.121,0))
  for k in range(b+1,b+3):PROP.bend(sk,k,elbow,Quaternion(Vector3.RIGHT,1.27))
func choose():
 target=null
 distance=1.e6
 for a in suspects:
  if a.done or not a.pickup:continue
  var d=pos.distance_to(a.at)
  if d<distance:distance=d;target=a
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
 if target==null:next=minf(next,clock+2.05)
 return true
func can_go(p):
 if p.x< -144. or p.x>112. or p.y< -150.6 or p.y>66.45:return false
 if p.y< -68. and (p.x< -75 or p.x>21.):return false
 if p.y<0 and (p.x< -102. or p.x>41.):return false
 if p.y>0. and p.y<32. and (p.x< -116. or p.x>44.):return false
 if Rect2(-44.,-112.,32.,28.2).has_point(p):return false
 for st in stalls:
  if absf(st[2].x-p.x)<1.47 and absf(st[2].y-p.y)<.86:return false
 for v in stems.get(floori(p.x/8.),[]):
  if absf(v.x-p.x)<.6 and absf(v.y-p.y)<.6:return false
 var old=Vector3(pos.x,pos.y,g.ground.height(pos.x,pos.y))
 var z=g.surface(Vector3(p.x,p.y,0.),old)
 return z>=-.001 and z<.4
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
  if can_go(q):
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
 var center=world(pos)
 g.player=Vector3(pos.x,pos.y,center.y-.034)
 g.yaw=heading
 bike.position=center
 bike.rotation=Vector3(0,-heading,-turn*.14*clampf(absf(speed)/9.,0.,1.))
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
 if clock>=next and suspects.size()<3:summon(index)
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
 elif code==KEY_R:
  pos=ORIGIN;heading=0.;speed=0.;turn=0.;paint(0.)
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
