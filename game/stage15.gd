extends RefCounted
# Local test stage in the live game. No external renderer or post-processing of characters.
var g
var actor={}
var elapsed=0.
var index=0
var pick=0
var orbit=0.
var zoom=1.
var show_keys=true
var paused=false
var original_shadow=0.
var previous=Vector2.ZERO
var dragging=false
const LOOP=10.0
const NAMES=["走路","待机","阅读","","跑步","捧腹笑","转身"]
var current=5
var base
var mask
var rim
func enter(main):
 g=main
 g.story9.clean()
 g.story9.screen("stage15")
 g.set_sun(0)
 g.warp(Vector3(-28.,-36.,0.),0.,0.)
 g.open_panel("stage15")
 g.crowd.set_process(false)
 g.crowd.hide()
 g.shown=false
 g.patrol.hide_lobby()
 original_shadow=g.sun.directional_shadow_max_distance
 g.sun.directional_shadow_max_distance=49.
 mask=g.rig.attributes
 var lens=CameraAttributesPractical.new()
 lens.dof_blur_far_enabled=true
 lens.dof_blur_far_distance=4.4
 lens.dof_blur_far_transition=14.
 lens.dof_blur_amount=.088
 g.rig.attributes=lens
 rim=DirectionalLight3D.new()
 rim.rotation_degrees=Vector3(-32.,145.,0.)
 rim.light_energy=.72
 rim.light_color=Color("ffe4ba")
 rim.light_specular=.82
 g.add_child(rim)
 g.sun.rotation_degrees=Vector3(-43.,-32.,0.)
 base=g.v3(Vector3(-28.,-34.,.020)) # top face of the plaza paving
 reset()
 elapsed=.74
 sync(elapsed)
func reset():
 if not actor.is_empty():actor.sk.queue_free()
 actor=g.crowd._person(g,index,2 if pick==5 else 1)
 actor.rest=0.
 elapsed=0.
 paused=false
 sync(0.)
func close():
 if not actor.is_empty():
  actor.sk.queue_free()
  actor={}
 g.shown=true
 g.crowd.set_process(not g.scan)
 g.crowd.show()
 g.sun.directional_shadow_max_distance=original_shadow
 g.rig.attributes=mask
 if is_instance_valid(rim):rim.queue_free()
 g.story9.title()
 g=null
func handle(e):
 if e is InputEventMouseButton:
  if e.button_index==MOUSE_BUTTON_LEFT:dragging=e.pressed
  if e.button_index==MOUSE_BUTTON_WHEEL_UP:zoom=clampf(zoom*.93,.53,1.45)
  if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom=clampf(zoom*1.08,.53,1.45)
 if e is InputEventMouseMotion and dragging:orbit-=e.relative.x*.008
 if not e is InputEventKey or not e.pressed or e.echo:return
 var code=e.physical_keycode
 if code in [KEY_ESCAPE,KEY_ENTER,KEY_KP_ENTER]:close();return
 if code==KEY_SPACE:paused=not paused
 if code==KEY_H:show_keys=not show_keys
 if code==KEY_R:orbit=0.;zoom=1.;elapsed=0.
 if code==KEY_TAB:index=(index+1)%8;reset()
 if code>=KEY_0 and code<=KEY_6:pick=code-KEY_0;reset()
func tick(dt):
 if not paused:elapsed+=minf(dt,.08)
 orbit+=float(int(Input.is_physical_key_pressed(KEY_RIGHT))-int(Input.is_physical_key_pressed(KEY_LEFT)))*dt*1.8
 sync(elapsed)
func sync(clock):
 var t=fposmod(clock,LOOP)
 var pos=base
 var angle=0.
 var distance=3.40
 var target=.695
 var eye=1.06
 var yaw=PI
 var phase=0.
 var m=5
 actor.rest=0.
 if pick>0:
  m=[0,0,4,5,6,2,1][pick]
  var duration=[.78,3.8,4.,4.,.585,2.6,1.34][m]
  phase=fposmod(clock/duration,1.)
  angle=.392 if m in [2,5] else (.36 if m==1 else -.89)
  if m==5:eye=1.167
  if m==6:yaw+=PI*(floorf(clock/duration)+smoothstep(0.,1.,phase))
  if m==5:distance=3.34;target=.694
 elif t<2.6:
  phase=t/2.6
  angle=.444-.24*smoothstep(.0,2.6,t)
  target=.69
  distance=3.17+.055*t
  eye=1.19
 elif t<5.4:
  m=0
  var s=t-2.6
  var travelled=1.13*(s-.5*pow(maxf(0.,s-2.45),2.)/.35)
  phase=travelled/(.765*actor.sk.scale.y)
  actor.rest=smoothstep(2.46,2.79,s)
  pos.z+=travelled
  angle=lerpf(-.32,-1.29,smoothstep(.0,2.8,s))
  eye=.81+.09*sin(s)
 elif t<6.72:
  m=6
  var u=(t-5.4)/1.32
  phase=u
  yaw+=PI*smoothstep(0.,1.,u)
  pos.z+=2.96625
  angle=lerpf(-1.29,-1.89,smoothstep(0.,1.,u))
  eye=.85
 else:
  m=4
  var s=t-6.72
  yaw+=PI
  var travelled=3.15*(s-.5*minf(s,.33)*(2.-minf(s,.33)/.33)-.5*pow(maxf(0.,s-2.9),2.)/.38)
  phase=travelled/(1.58*actor.sk.scale.y)
  actor.rest=1.-smoothstep(0.,.33,s)+smoothstep(2.9,3.28,s)
  pos.z+=2.96625-travelled
  angle=lerpf(-1.89,-2.68,smoothstep(.0,3.28,s))
  eye=.82
  distance=3.28+.2*sin(s)
 current=m
 actor.style=m
 actor.clock15=clock
 actor.phase15=fposmod(phase,1.)
 if m==5:
  yaw-=.375
  angle-=.375
  eye=1.164
 actor.sk.position=pos
 actor.sk.rotation.y=yaw
 g.crowd._pose(actor,0.,true)
 var target_y=target*actor.sk.scale.y
 if actor.sk.scale.y>1.:distance*=actor.sk.scale.y
 g.rig.position=pos+Vector3(sin(angle+orbit)*distance*zoom,eye,cos(angle+orbit)*distance*zoom)
 g.rig.fov=32.
 g.rig.attributes.dof_blur_far_distance=distance*zoom+.83
 g.rig.look_at(pos+Vector3(0,target_y,0))
 g.hud.queue_redraw()
func draw(ui):
 if not show_keys:return
 ui.plate(Rect2(25,23,218,43),Color(.045,.095,.165,.84),12)
 ui.label(("自动演示" if pick==0 else "单项动作")+"   /   "+NAMES[current]+(" Ⅱ" if paused else ""),43,51,18,Color.WHITE)
 var x=ui.size.x*.5
 var y=ui.size.y-61
 ui.plate(Rect2(x-615,y,1230,45),Color(.03,.06,.12,.79),11)
 ui.label("0 自动    1 走    2 跑    3 笑    4 转身    5 阅读    6 待机     |     拖动环视    滚轮缩放    空格暂停    Tab 换同学（大小、蝴蝶结、肤色）    H 隐藏    回车进菜单",x,y+29,16,Color.WHITE,.5)
func record(main):
 enter(main)
 if OS.get_environment("REVIEW16")=="1":
  await review_views()
  return
 show_keys="--stage15-stills" in OS.get_cmdline_user_args()
 var still=show_keys
 var folder=OS.get_environment("GAODI_TEST_DIR")
 if folder.is_empty():g.get_tree().quit(4);return
 var ts=[.1,.94,1.71,3.1,4.89,5.9,6.4,7.27,7.74,8.34,9.55] if still else range(300)
 for k in ts.size():
  var second=ts[k] if still else float(k)/30.
  # For the local video use the live stage with cuts at action boundaries.
  if not still and OS.get_environment("FILM16")=="1":
   var next_id=0 if k<78 else (1 if k<162 else (2 if k<202 else 6))
   if next_id!=index:
    index=next_id
    reset()
   if k>=78 and k<162:
    second=2.60+(second-2.60)*.92
  sync(second)
  for j in (9 if k==0 else 4 if still else 1):
   await g.get_tree().process_frame
   await RenderingServer.frame_post_draw
  var img=g.get_viewport().get_texture().get_image()
  if img.save_png(folder.path_join("frame%03d.png"%k))!=OK:
   g.get_tree().quit(3);return
 if still:
  show_keys=false
  pick=3
  reset()
  for a in [0.,.38,1.38]:
   orbit=a-.392
   zoom=.51
   sync(.832)
   g.rig.look_at(actor.sk.position+Vector3(0,1.158,0))
   for j in 6:await g.get_tree().process_frame
   await RenderingServer.frame_post_draw
   g.get_viewport().get_texture().get_image().save_png(folder.path_join("face%d.png"%int(a*100)))
  orbit=0.
  zoom=1.
  for slot in [1,2,3,4,5,6,0]:
   var e=InputEventKey.new()
   e.physical_keycode=KEY_0+slot
   e.pressed=true
   handle(e)
   sync(.832)
   for j in 3:await g.get_tree().process_frame
   await g.get_tree().process_frame
   await RenderingServer.frame_post_draw
   g.get_viewport().get_texture().get_image().save_png(folder.path_join("mode%d.png"%slot))
  if OS.get_environment("TABS16")=="1":
   pick=6
   show_keys=true
   for id in [1,2,3,4,5,6,7,0]:
    var event=InputEventKey.new()
    event.physical_keycode=KEY_TAB
    event.pressed=true
    handle(event)
    sync(.52)
    if index!=id or actor.id!=id or absf(actor.sk.scale.y-g.crowd.SCALE[id])>.001:
     g.get_tree().quit(8)
     return
    print("TAB16 ",index," ",actor.sk.scale.y)
    for j in 3:await g.get_tree().process_frame
    await RenderingServer.frame_post_draw
    g.get_viewport().get_texture().get_image().save_png(folder.path_join("tab%d.png"%id))
 var main_g=g
 close()
 print("STAGE15 ",ts.size()," mode ",main_g.mode)
 main_g.get_tree().quit(0 if main_g.mode=="title9" else 5)

# QA camera only. Keep the stage lights and pose evaluation unchanged.
func review_views():
 var folder=OS.get_environment("GAODI_TEST_DIR")
 show_keys=false
 var shots=[
  ["full",3,.832,.35,4.65,.83,.70,20.7],
  ["side",3,.832,PI/2,4.65,.82,.70,20.7],
  ["back",3,.832,PI,4.65,.82,.70,20.7],
  ["head",3,.832,.385,2.59,1.32,1.19,12.7],
  ["shoes",3,.832,.318,2.64,.38,.229,12.9],
  ["hands",3,.832,.18,2.51,.84,.72,12.3],
  ["walk",1,.213,.73,4.65,.91,.70,21.],
  ["run",2,.164,1.25,4.65,.85,.70,21.],
  ["turn",4,.51,.68,4.65,.92,.70,21.],
  ["idle",6,.50,.26,4.65,.92,.70,21.],
  ["front",3,.832,.527,4.65,1.04,.70,20.7]]
 if OS.get_environment("FACE16")=="1":
  shots=[
   ["closed",6,.5,0.,2.58,1.25,1.226,12.4],
   ["angle",6,.5,.955,2.58,1.25,1.226,12.4],
   ["low",6,.5,.33,2.58,1.25,1.226,12.4],
   ["talk",6,.5,.24,2.58,1.25,1.226,12.4],
   ["read",5,.52,.38,2.58,1.17,1.156,14.],
   ["seat",6,.5,.38,2.58,1.17,1.156,16.],
   ["phase0",3,0.,.35,2.8,1.264,1.211,12.],
   ["phase1",3,.21,.35,2.8,1.264,1.211,12.],
   ["phase2",3,.321,.35,2.8,1.264,1.211,12.],
   ["phase3",3,.421,.35,2.8,1.264,1.211,12.],
   ["phase4",3,.832,.35,2.8,1.264,1.211,12.]]
 if OS.get_environment("EYES16")=="1":
  shots=[]
  for i in 6:
   shots.append(["lid"+str(i),3,[.235,.257,.275,.292,.314,.346][i],.35,2.8,1.264,1.211,12.])
  for item in [["walk2",1,.518,-.64],["run2",2,.409,-.62],["turn2",4,.91,-.68],["idle2",6,.08,-.82],["idle3",6,1.98,.12]]:
   shots.append([item[0],item[1],item[2],item[3],4.65,.92,.70,21.])
 if OS.get_environment("FABRIC16")=="1":
  shots=[]
  for item in [["polo",.465,2.8,.975,.756,17.],["buttons",.465,2.6,1.088,.989,8.86],["cuff",.56,2.86,.995,.883,12.2],["tracks",.435,2.83,.408,.242,13.46]]:
   shots.append([item[0],3,.832,item[1],item[2],item[3],item[4],item[5]])
  for i in 7:
   shots.append(["close"+str(i),3,[2.01,2.103,2.172,2.231,2.31,2.41,2.55][i],.35,2.8,1.264,1.211,12.])
 if OS.get_environment("HEAD16")=="1":
  shots=[]
  for view in [["front",.09],["angle",.895],["side",1.65],["other",-1.49],["low_side",1.65],["low_other",-1.49],["low_front",.09],["talk",.42]]:
   shots.append([view[0],6,.5,view[1],2.91,1.204,1.198,10.7])
  shots.append(["body",6,.50,.09,4.65,.92,.70,20.7])
  shots.append(["laugh",3,.832,.35,2.78,1.25,1.19,12.7])
  shots.append(["pause",6,.5,.09,2.91,1.204,1.198,10.7])
 for shot in shots:
  pick=shot[1]
  actor.speaking=shot[0] in ["talk","pause"]
  sync(shot[2])
  if shot[0]=="seat":actor.style=3
  if actor.speaking:actor.clock15=1.5 if shot[0]=="pause" else .095;actor.seq=0
  if actor.speaking or shot[0]=="seat" or shot[0].begins_with("low"):g.crowd._pose(actor,400. if shot[0].begins_with("low") else 0.,true)
  var opening=1.-actor.model.get_blend_shape_value(0)
  var eye=actor.model.get_instance_shader_parameter("green16")
  print("EXPRESSION ",shot[0]," ",opening," ",eye)
  if (actor.style!=5 and eye<.9999) or (shot[0]=="pause" and opening>.00001):
   g.get_tree().quit(8)
   return
  if actor.style!=5 and not actor.speaking and absf(opening)>.00001:
   g.get_tree().quit(7)
   return
  var a=shot[3]+actor.sk.rotation.y-PI
  g.rig.position=actor.sk.position+Vector3(sin(a)*shot[4],shot[5],cos(a)*shot[4])
  g.rig.fov=shot[7]
  g.rig.attributes.dof_blur_far_distance=shot[4]+.73
  g.rig.look_at(actor.sk.position+Vector3.UP*shot[6])
  for j in (7 if shot[0]=="full" else 3):
   await g.get_tree().process_frame
   await RenderingServer.frame_post_draw
  if g.get_viewport().get_texture().get_image().save_png(folder.path_join(shot[0]+".png"))!=OK:
   g.get_tree().quit(3)
   return
 var main_g=g
 close()
 print("STAGE15 ",shots.size()," mode ",main_g.mode)
 main_g.get_tree().quit(0 if main_g.mode=="title9" else 5)
