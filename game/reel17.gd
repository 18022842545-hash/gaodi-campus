extends RefCounted
const B=preload("res://boundary17.gd")
var g
var a
var dir
var overlay
var marker=false
func shot(name,count=4):
 for t in count:
  await g.get_tree().process_frame
  await RenderingServer.frame_post_draw
 var image=g.get_viewport().get_texture().get_image()
 if "--film17" in OS.get_cmdline_user_args():
  if image.save_jpg(dir.path_join(name+".jpg"),.968)!=OK:g.get_tree().quit(7)
 elif image.save_png(dir.path_join(name+".png"))!=OK:g.get_tree().quit(7)
 if count>1:print("SHOT17 ",name)
func setup(i,variant=0):
 a.reset_group()
 a.pos=a.stalls[i][2]-a.stalls[i][6]*5.
 a.speed=0.
 a.heading=atan2(a.stalls[i][6].x,a.stalls[i][6].y)
 a.next=1.e6
 a.clock=0.
 a.summon(i,variant,3)
 a.next=1.e6
 a.paint(0.)
 a.bike.visible=false
 g.shown=false
 g.hud.visible=false
func step(t):
 var delta=maxf(.0,t-a.clock)
 a.clock=t
 for b in a.suspects:
  if delta>1.:
   b.s=t
   a.update_person(b,0.)
   a.update_person(b,0.)
  else:a.update_person(b,delta)
 a.surroundings()
 a.choose()
func frame(i,eye,aim,fov):
 var st=a.stalls[i][0]
 g.rig.position=st.to_global(eye)
 g.rig.look_at(st.to_global(aim))
 g.rig.fov=fov
func follow(pos,delta,aim,fov):
 g.rig.position=pos+delta
 g.rig.look_at(pos+aim)
 g.rig.fov=fov
func view(i):
 if i==8:frame(i,Vector3(12.,4.8,11.4),Vector3(-4.35,3.08,5.4),50.)
 elif i==0:frame(i,Vector3(3.82,1.88,5.8),Vector3(-.77,1.12,1.),38.)
 elif i<3:frame(i,Vector3(-5.5,2.25,7.6),Vector3(-1.69,1.26,1.42),35.)
 else:frame(i,Vector3(-1.68,1.53,1.45),Vector3(.03,1.195,0.),35.)
func run(main):
 g=main
 a=g.patrol
 dir=OS.get_environment("GAODI_TEST_DIR")
 g.story9.title()
 a.start()
 g.set_sun(0)
 g.shown=false
 g.hud.visible=false
 g.crowd.hide()
 if OS.get_environment("FINISH17")=="1":
  await finish_review()
  return
 if OS.get_environment("FENCE17")=="1":
  await perimeter_photos()
  return
 if "--film17" in OS.get_cmdline_user_args():
  await movie()
  return
 for i in [1,5,8,0,2,3,4,6,7]:
  setup(i)
  step(a.SPOTS[i].lead)
  view(i)
  await shot("site"+str(i),7)
  if i in [1,5,8]:
   frame(i,Vector3(2.82,2.36,-.31),Vector3(.0,1.27,0.),37.)
   await shot("close"+str(i))
  if i==2:
   frame(i,Vector3(-1.21,2.06,10.95),Vector3(-3.25,1.32,1.54),34.)
   await shot("north")
   frame(i,Vector3(2.82,2.38,10.36),Vector3(-2.95,1.38,1.12),36.)
   await shot("northside")
   frame(i,Vector3(.13,2.72,12.52),Vector3(-4.02,1.13,1.52),33.)
   await shot("northwide")
   frame(i,Vector3(-2.88,22.,26.1),Vector3(-3.22,.5,-1.25),44.)
   await shot("junction")
   follow(Vector3(-288,0,-41),Vector3(1,7.4,7.4),Vector3(0,0,-48.),42.)
   await shot("avenue")
   g.rig.position=Vector3(-288.,132.,-104.)
   g.rig.look_at(Vector3(-288.,0.,-104.),Vector3.FORWARD)
   g.rig.fov=58.
   await shot("corridor")
   follow(Vector3(174,0,-167.9),Vector3(-.5,5.2,11.),Vector3(0,.92,0),46.)
   await shot("former")
  if i==1:
   frame(i,Vector3(-4.,1.96,3.8),Vector3(-.44,1.14,1.2),30.)
   await shot("gate")
   frame(i,Vector3(-5.2,2.6,11.4),Vector3(-4.33,1.42,1.26),36.)
   await shot("entrance")
  if i==8:
   frame(8,Vector3(8.9,3.7,3.48),Vector3(.55,1.69,2.2),40.)
   await shot("party")
   frame(8,Vector3(27.,12.8,12.8),Vector3(-5.,11.43,6.08),58.)
   await shot("tower")
   frame(8,Vector3(10.4,3.16,2.48),Vector3(0,1.87,3.53),36.)
   await shot("group")
   frame(8,Vector3(12.6,3.87,4.22),Vector3(-1.,2.50,5.02),43.)
   await shot("group2")
  if i==5:
   for j in 6:
    var b=a.suspects[0]
    b.s=b.merge_at+[-1.27,-.77,-.33,.06,.47,.92][j]
    a.update_person(b,0.)
    frame(i,Vector3(-3.27,2.49,-.58),Vector3(0,1.14,0),36.)
    await shot("pass"+str(j))
  if i in [1,2,5]:
   g.hud.visible=true
   g.shown=true
   a.bike.visible=true
   a.pos=B.v(a.SPOTS[i].drive[-2])
   if i==2:a.pos=Vector2(-287.96,145.)
   if i==5:
    a.pos=Vector2(31.,159.)
    a.toast_time=0.
    a.focus.known=false
   a.heading=atan2(a.stalls[i][2].x-a.pos.x,a.stalls[i][2].y-a.pos.y)
   a.paint(0.)
   await shot("hud"+str(i))
   a.zoom=true
   a.paint(0.)
   await shot("zoom"+str(i))
   a.zoom=false
 await overview()
 print("PATROL17 PHOTOS DONE")
 g.get_tree().quit()
func overview():
 a.visible=false
 g.hud.visible=false
 g.rig.projection=Camera3D.PROJECTION_ORTHOGONAL
 g.sky_env.fog_enabled=false
 g.rig.size=552.
 g.rig.position=Vector3(0,194,0)
 g.rig.look_at(Vector3.ZERO,Vector3.FORWARD)
 g.rig.attributes=null
 overlay=Control.new()
 g.hud.get_parent().add_child(overlay)
 overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 overlay.draw.connect(draw)
 await shot("map",8)
func title(txt,p,w,col,size):
 var sc=overlay.size.y/1080.
 var box=StyleBoxFlat.new()
 box.bg_color=Color("0c2228ed")
 box.set_corner_radius_all(roundi(9*sc))
 overlay.draw_style_box(box,Rect2(p-Vector2(w*.5,24.)*sc,Vector2(w,48)*sc))
 overlay.draw_string(g.hud.font,p+Vector2(-w*.5,8)*sc,txt,HORIZONTAL_ALIGNMENT_CENTER,w*sc,roundi(size*sc),col)
func draw():
 var sc=overlay.size.y/1080.
 title("抓外卖    /    全校巡逻点位",Vector2(960,48)*sc,500,Color.WHITE,30)
 title("北 ↑",Vector2(1794,78)*sc,104,Color.WHITE,24)
 for k in a.SPOTS.size():
  var s=a.SPOTS[k]
  var p=g.rig.unproject_position(a.world(B.v(s.at)))
  var off=[Vector2(0,85),Vector2(-58,-79),Vector2(0,-88),Vector2(76,84),Vector2(-76,80),Vector2(66,-88),Vector2(0,85),Vector2(0,85),Vector2(-82,-88)][k]*sc
  var col=Color("ffce74") if k<3 else (Color("ff9181") if k==8 else Color("81e8e0"))
  overlay.draw_line(p,p+off,col,3.5*sc,true)
  overlay.draw_circle(p,23*sc,Color("0c2228"),true,-1.,true)
  overlay.draw_circle(p,21*sc,col,false,3*sc,true)
  overlay.draw_string(g.hud.font,p+Vector2(-21,8)*sc,s.id,HORIZONTAL_ALIGNMENT_CENTER,42*sc,roundi(24*sc),col)
  title(s.title,p+off,213. if k>=3 else 120.,col,23)
func movie():
 var sample=OS.get_environment("SAMPLE17")=="1"
 var dt=1./24.
 var agent
 var heading=Vector2.ZERO
 var caught=false
 var escaped=false
 for k in 480:
  if k==0 or k==78 or k==165:
   var id=2 if k==0 else (5 if k==78 else 8)
   setup(id)
   step(a.SPOTS[id].lead-(1.83 if id==2 else (1.85 if id==5 else 2.88)))
  if k<258:
   step(a.clock+dt)
   if k<78:
    var u=smoothstep(0.,77.,float(k))
    frame(2,Vector3(-1.21-1.45*u,2.35-.6*u,10.95-8.23*u),Vector3(-3.25+3.05*u,1.32-.16*u,1.54-.28*u),34.-3.*u)
   elif k<165:
    var u=smoothstep(78.,164.,float(k))
    frame(5,Vector3(-2.4+.72*u,1.85-.32*u,1.37+.08*u),Vector3(.0,1.19,0.),36.)
   else:
    var u=smoothstep(165.,257.,float(k))
    frame(8,Vector3(27.-20.*u,12.8-9.76*u,12.8-7.2*u),Vector3(-5.+4.86*u,11.43-9.84*u,6.08-4.63*u),56.-22.*u)
  if k==258:
   setup(1)
   agent=a.suspects[0]
   step(agent.merge_at)
   for j in 144:step(a.clock+dt)
   heading=(agent.route[2]-agent.route[1]).normalized()
   a.pos=agent.at-heading*18.
   a.heading=atan2(heading.x,heading.y)
   a.paint(0.)
   a.speed=3.6
   a.screen=0.
   a.toast_time=0.
   a.bike.visible=true
   g.hud.visible=true
   g.shown=true
  if k>=258 and k<382:
   a.tick(dt,0. if caught else 1.,0.,false,caught)
   if not caught and a.distance<3.38:
    a.key(KEY_E)
    caught=agent.done and a.gain==1
    print("TAKE17 ",k," ",caught)
  if k==382:
   setup(1)
   a.pos=a.ORIGIN
   agent=a.suspects[0]
   agent.s=agent.merge_at+1.32
   agent.flee=true
   agent.known=true
   while agent.remaining>15.5 and not agent.done:a.update_person(agent,dt)
   a.pos=agent.at-heading*29.
   a.clock=agent.s
   a.heading=atan2(heading.x,heading.y)
   a.paint(0.)
   a.screen=0.
   a.toast_time=0.
   g.hud.visible=true
   g.shown=true
  if k>=382:
   a.tick(dt,0.,0.,false,false)
   var dest=a.world(agent.door)
   var focus=agent.body.sk.global_position if not agent.done else dest
   var eye=dest+Vector3(-3.45,2.17,8.65)
   g.rig.position=eye
   g.rig.look_at(focus.lerp(dest,.13)+Vector3.UP*1.09)
   g.rig.fov=35.
   escaped=agent.reached and a.gain==1
  if not sample or k%12==0 or k==479:
   await shot("f%03d"%k,3 if sample or k in [0,78,165,258,382] else 1)
 print("FILM17 ",caught," ",escaped)
 g.get_tree().quit(0 if caught and escaped else 3)
func perimeter_photos():
 setup(2)
 step(a.SPOTS[2].lead)
 var gate=a.stalls[2][0]
 # Street viewpoint. Screen-right is local -X. Offset by the 3.18 m pickup bay.
 frame(2,Vector3(-11.35,1.73,-14.9),Vector3(-12.12,2.05,0.),36.)
 await shot("north",9)
 frame(2,Vector3(-8.,2.13,-22.4),Vector3(-9.08,1.98,0.),35.)
 await shot("northwide")
 frame(2,Vector3(-3.,2.7,11.4),Vector3(-4.9,1.57,.5),39.)
 await shot("inside")
 for i in [0,1,2,5,8,3,4,6,7]:
  setup(i)
  step(a.SPOTS[i].lead)
  if i==0:frame(i,Vector3(8.7,6.,-27.),Vector3(8.7,2.,11.),29.)
  elif i<3:frame(i,Vector3(-3.18,2.3,-16.),Vector3(-5.8,1.9,0.),37.)
  else:frame(i,Vector3(-2.4,1.75,1.31),Vector3(0,1.12,0),33.)
  await shot("site"+str(i))
  if i==5:
   frame(i,Vector3(-6.,1.75,11.5),Vector3(2.,.97,.33),36.)
   await shot("court")
   frame(i,Vector3(-1.68,1.53,1.45),Vector3(.03,1.195,0.),34.)
   await shot("transfer")
   for j in 4:
    frame(i,[Vector3(1.535,1.56,1.296),Vector3(-1.,1.63,-1.45),Vector3(-1.1,1.68,1.72),Vector3(.82,1.41,1.96)][j],Vector3(-.04,1.174,0.),36.)
    await shot("angle"+str(j))
   for j in 7:
    var b=a.suspects[0]
    b.s=b.merge_at+[-1.27,-.77,-.33,.0,.24,.47,.92][j]
    a.update_person(b,0.)
    frame(i,Vector3(.03,3.54,.24),Vector3(0.,1.,0.),44.)
    await shot("pass"+str(j))
  if i==8:
   frame(i,Vector3(12.,4.8,11.4),Vector3(-4.35,3.08,5.4),46.)
   await shot("tower")
   frame(i,Vector3(27.,12.8,12.8),Vector3(-5.,11.43,6.08),49.)
   await shot("towerFull")
   frame(i,Vector3(14.6,24.,13.7),Vector3(-4.,2.,6.),43.)
   await shot("foot")
   g.rig.position=Vector3(132.08,147.697,-60.301)
   g.rig.look_at(g.rig.position+Vector3(-.86636,-.49833,-.03289))
   g.rig.rotate_object_local(Vector3.FORWARD,-.003317)
   g.rig.fov=39.356
   await shot("frame220",8)
  if i<3 or i==5 or i==8:
   g.hud.visible=true
   g.shown=true
   a.bike.visible=true
   a.pos=B.v(a.SPOTS[i].at)-a.stalls[i][6]*15.
   a.heading=atan2(a.stalls[i][6].x,a.stalls[i][6].y)
   if i==5:
    a.heading+=PI
    a.focus.known=false
    a.toast_time=0.
    a.paint(0.)
    await shot("search")
    a.heading-=PI
    a.update_person(a.focus,.07)
   a.paint(0.)
   await shot("hud"+str(i))
   if i==8:
    a.zoom=true
    a.paint(0.)
    await shot("zoom8")
    a.zoom=false
 a.visible=false
 g.hud.visible=false
 g.rig.projection=Camera3D.PROJECTION_ORTHOGONAL
 g.sky_env.fog_enabled=false
 g.rig.size=543.
 g.rig.position=Vector3(0,209,0)
 g.rig.look_at(Vector3.ZERO,Vector3.FORWARD)
 g.rig.attributes=null
 await shot("overview",8)
 print("FENCE17 PHOTOS DONE")
 g.get_tree().quit()

func finish_review():
 for i in [2,0,1,3,4,5,6,7]:
  setup(5)
  var b=a.suspects[0]
  b.body.sk.free()
  b.body=g.crowd._person(a,i,1)
  b.parcel=a.bag(b.body.sk,true)
  step(a.SPOTS[5].lead)
  var st=a.stalls[5]
  frame(5,Vector3(-1.68,1.53,1.45),Vector3(.03,1.195,0.),34.)
  await shot("give"+str(i))
  frame(5,Vector3(-1.18,1.57,.78),Vector3(0,1.29,.052),21.)
  await shot("hand"+str(i))
  if i==2:
   st[4].sk.visible=false
   await shot("isolated")
   st[4].sk.visible=true
   b.body.model.visible=false
   await shot("outside")
   b.body.model.visible=true
   if OS.get_environment("FASTWRIST")=="1":break
 a.visible=false
 a.pos=Vector2(-28,-72)
 for view17 in [
  ["120",Vector3(-80.,76.,57.),Vector3(-23.72,3.,168.59),13.2],
  ["125",Vector3(-107.,92.,82.),Vector3(-23.72,3.,168.59),13.4],
  ["123",Vector3(-7.,37.,65.),Vector3(-23.72,3.,168.59),17.2],
  ["29",Vector3(-23.72,37,218),Vector3(-23.72,3.,168.59),33.],
  ["gate",Vector3(-23.72,9,198),Vector3(-23.72,2.,168.59),62.],
  ["arch",Vector3(-20.,5.8,188),Vector3(-42,3.3,168.59),31.]]:
  g.rig.position=view17[1]
  g.rig.look_at(view17[2])
  g.rig.fov=view17[3]
  await shot(view17[0])
 a.visible=true
 setup(0)
 step(a.SPOTS[0].lead)
 a.pos=a.stalls[0][2]-a.stalls[0][6]*2.8
 g.boundary17.south.animate()
 view(0)
 await shot("open")
 print("FINISH17 DONE")
 g.get_tree().quit()
