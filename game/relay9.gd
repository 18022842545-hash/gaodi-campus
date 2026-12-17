extends Node3D
# Straight west section of the east track. The changing gates and baton are fictional.
const PROP=preload("res://cast9.gd")
const POINTS=[Vector2(350.44,-68.),Vector2(354.10,-48.),Vector2(352.27,-28.)]
const ORIGIN=Vector3(352.27,-88.,0.)
const W=1.25
var s
var g
var active=false
var actor={}
var partner=""
var home=[]
var gates=[]
var baton
var elapsed=0.
var split=0
var best=0.
var speed=0.
var missed=0.
var did_break=false
var passed=false
var waiting=true
var age=0.

func setup(owner9):
 s=owner9
 g=s.g
 visible=false
 for i in 3:
  var dot=POINTS[i]
  var root=Node3D.new()
  add_child(root)
  root.position=Vector3(dot.x,.058,-dot.y)
  gates.append(root)
  for side in [-1.,1.]:
   var cone=MeshInstance3D.new()
   cone.mesh=CylinderMesh.new()
   cone.mesh.bottom_radius=.134
   cone.mesh.top_radius=.043
   cone.mesh.height=.415
   var mat=StandardMaterial3D.new()
   mat.albedo_color=Color("ef6e32")
   cone.material_override=mat
   root.add_child(cone)
   cone.position=Vector3(side*W,.21,0.)
   PROP.shape(root,Vector3(side*W,.009,0.),Vector3(.3,.034,.3),"8e361b")
   PROP.shape(root,Vector3(side*W,.263,0.),Vector3(.157,0.,.066),"fffade",true).rotation.x=0.
  for j in [-1,0,1]:
   PROP.shape(root,Vector3(0,.003,j*.18),Vector3(2.20,.009,.095),"fff0aa")
  for j in [-1,1]:
   for side in [-1.,1.]:
    var mark=PROP.shape(root,Vector3(side*.29,.003,1.65+j*.36),Vector3(.72,.012,.12),"fff6c9")
    mark.rotation.y=-side*.65
 baton=Node3D.new()
 add_child(baton)
 PROP.shape(baton,Vector3.ZERO,Vector3(.040,0.,.305),"d44c1a",true).rotation.x=0.
 for i in [-1,1]:PROP.shape(baton,Vector3(0,.106*i,0),Vector3(.041,0.,.018),"ffcf6a",true).rotation.x=0.

func invite():
 partner=s.talker.who
 s.open_dialog("invite",partner,"操场支线   /   最后一棒",["放学了，陪我练一趟接力？先走左边的标记区，再走右边，最后回中间。","我在终点等你交棒。跑完咱们一起回这儿，好不好？"],[["relay_start","走，去操场"],["again","再聊聊"],["bye","下次吧"]])

func enter():
 var look=s.talker.a.id
 s.release()
 home=[g.player,g.yaw,g.pitch,g.rig.fov,g.hint_time]
 actor=g.crowd._person(self,look,1)
 actor.sk.position=Vector3(POINTS[2].x,.024,-POINTS[2].y-1.82)
 actor.sk.rotation.y=PI
 visible=true
 active=true
 reset()

func reset():
 s.screen("sprint9")
 g.warp(ORIGIN,0.,-6.5)
 g.rig.fov=57.
 g.faded=0.
 g.hint_time=0.
 g.moving=false
 g.bob=0.
 elapsed=0.
 passed=false
 did_break=false
 speed=0.
 missed=0.
 split=0
 waiting=true
 age=0.
 for gate in gates:gate.visible=true
 pose(0.)
 g.hud.queue_redraw()

func back():
 if not active:return
 active=false
 visible=false
 actor.sk.queue_free()
 actor={}
 g.rig.fov=home[3]
 g.hint_time=home[4]
 g.warp(home[0],rad_to_deg(home[1]),rad_to_deg(home[2]))
 s.close()
 g.notify("接力完成    /    %.2f 秒"%elapsed if passed else "已回到出发地")

func pause():
 if not active or passed or g.mode!="sprint9":return
 s.open_dialog("relay_pause","跑道边","接力暂停   /   %.2f 秒"%elapsed,["计时已暂停。可以接着跑，也可以和"+partner+"一起回去。"],[["relay_go","继续接力"],["relay_reset","重新跑一趟"],["relay_back","结束并返回"]])

func pose(dt):
 if actor.is_empty():return
 age+=dt
 g.crowd._pose(actor,0.,true)
 PROP.wave(actor,-1.,.9 if not passed else .77,age)
 if not passed:
  var angle=g.bob*.75
  var loc=Vector3(.255+.018*sin(angle),-.244+(.017 if g.moving else .006)*cos(angle),-.532)
  baton.global_transform=g.rig.global_transform*Transform3D(Basis(Vector3.BACK,.32+.085*sin(angle)),loc)
 else:
  var grip=PROP.pivot(actor.sk,12,Vector3(-.371,.48,-.032))
  baton.global_transform=actor.sk.global_transform*Transform3D(Basis(Vector3.BACK,.21),grip+Vector3.UP*.092)

func pass_baton():
 if split<3:
  missed=1.25
  return
 passed=true
 g.moving=false
 # The stopwatch and record both operate at a resolution of one hundredth.
 elapsed=roundi(elapsed*100.)/100.
 did_break=best<=.01 or elapsed<best
 if did_break:
  best=elapsed
  s.save()
 var n=actor.sk.position-g.rig.position
 g.yaw=atan2(n.x,-n.z)
 g.pitch=-.114
 g.rig.fov=51.
 g.update_view()
 pose(.0)
 s.sound("step")
 var comment="新纪录！" if did_break else "接到了！"
 s.open_dialog("relay_finish",partner,"接棒成功    /    %.2f 秒"%elapsed,[comment+"  你跑完了 60 米，也把接力棒交到了我手上。","这条跑道上的个人最好成绩是 %.2f 秒。"%best],[["relay_back","回到刚才的地方"],["relay_reset","再跑一次"]])

func key(code):
 if code==KEY_ESCAPE:pause()
 elif code in [KEY_SPACE,KEY_ENTER,KEY_KP_ENTER]:pass_baton()
 elif code==KEY_R:reset()
 elif code==KEY_F8:g.power8()
 elif code==KEY_P:g.mute()
 return true

func tick(dt):
 if g.mode!="sprint9" or g.background8:return
 var side=g.held(KEY_D,KEY_A)+g.held(KEY_RIGHT,KEY_LEFT)
 var f=g.held(KEY_W,KEY_S)+g.held(KEY_UP,KEY_DOWN)
 simulate(dt,clampf(side,-1.,1.),clampf(f,-1.,1.),Input.is_physical_key_pressed(KEY_SHIFT))

func simulate(dt,side,f,fast):
 if g.mode!="sprint9":return
 var step=minf(dt,.116)
 missed=maxf(0.,missed-dt)
 if waiting and f>.1:waiting=false
 if not waiting:
  elapsed+=dt
  speed=move_toward(speed,f*(6.45 if fast else 4.38),step*15.)
  var pos=POINTS[mini(split,2)]
  var old=g.player
  var to_x=clampf(old.x+side*step*3.20,348.08,356.39)
  var to_y=clampf(old.y+step*speed,-88.,pos.y)
  if split<3 and to_y>=pos.y-.001:
   if absf(to_x-pos.x)<W-.06:
    split+=1
    s.sound("step")
    if split==3:
     speed=0.
     to_x=clampf(to_x,pos.x-.62,pos.x+.62)
   else:
    missed=.68
    to_y=pos.y-.08
  if split==3:
   to_x=clampf(to_x,pos.x-.62,pos.x+.62)
   to_y=pos.y
  g.drift(Vector3(to_x-old.x,to_y-old.y,0.))
  var dist=g.player.distance_to(old)
  g.moving=dist>.002
  g.bob+=dist*2.78
  g.footsteps+=dist
  if g.footsteps>1.46:
   g.play_sfx("step")
   g.footsteps=0.
  if split==3:g.yaw=atan2(POINTS[2].x-g.player.x,1.82)
  g.update_view()
 pose(step)
 g.hud.queue_redraw()

func draw(u):
 var c=u.size*.5
 var ink=Color("ffffffef")
 var cream=Color("1c2740")
 var gold=Color("1c2740")
 u.plate(Rect2(38,32,311,80),ink,24)
 u.label("最后一棒   /   60 米接力",62,65,22,cream)
 u.label("接棒同学    "+partner+"     ·     "+str(split)+" / 3",62,93,16,gold)
 u.plate(Rect2(u.size.x-266,32,225,80),ink,24)
 u.label("%05.2f 秒"%elapsed,u.size.x-155,70,29,cream,.5)
 u.label("最佳   %.2f 秒"%best if best>0 else "个人计时",u.size.x-155,96,16,gold,.5)
 var x=c.x-226
 u.plate(Rect2(x,49,452,12),ink,5)
 u.plate(Rect2(x,49,maxf(12.,452.*(g.player.y+88.)/60.),12),gold,5)
 for i in 3:
  u.draw_circle(Vector2(x+452*(i+1)/3.,55),9.,gold if split>i else Color("d5d8de"))
 var txt="W 起跑   ·   Shift 加速   ·   A / D 调整跑道"
 if not waiting:txt="W 前进     Shift 加速     A / D 左右     R 重跑     Esc 暂停"
 if split<3:
  var goal=POINTS[split]
  var dx=goal.x-g.player.x
  var dist=goal.y-g.player.y
  var ok=absf(dx)<W-.06
  var helper="沿直线跑" if ok else ("A   往左" if dx<0 else "D   往右")
  var pt=g.rig.unproject_position(Vector3(goal.x,.98,-goal.y))
  if dist<3.5:pt=c+Vector2(clampf(dx*80.,-320.,320.),-74.)
  var bx=clampf(pt.x,165.,u.size.x-165.)
  var by=clampf(pt.y-33.,192.,u.size.y-260.)
  u.plate(Rect2(bx-122,by-28,244,46),ink,23)
  u.label(helper+"    /    "+str(ceili(dist))+" m",bx,by+2,20,Color("b3243f") if not ok else cream,.5)
  u.draw_colored_polygon(PackedVector2Array([Vector2(bx-11,by+23),Vector2(bx+11,by+23),Vector2(bx,by+36)]),gold)
  if missed>0. and not waiting:txt="穿过两个橙色路锥之间的标记区，再去交棒"
 else:txt="空格   把接力棒交给"+partner
 u.plate(Rect2(c.x-312,u.size.y-112,624,54),gold if split==3 else ink,24)
 u.label(txt,c.x,u.size.y-78,20,ink if split==3 else cream,.5)
