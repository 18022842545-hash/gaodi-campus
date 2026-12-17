extends RefCounted
var w
var d
var g
var dir
var kind
var checks=[]
var frame=0
func test(value,msg):
 if not value:checks.append(msg)
func key(code):
 var e=InputEventKey.new()
 e.pressed=true
 e.physical_keycode=code
 g._input(e)
func wait_frame():
 await g.get_tree().process_frame
 await RenderingServer.frame_post_draw
func shot(name):
 w.view.sync(d)
 g.hud.queue_redraw()
 var started=Time.get_ticks_msec()
 for i in 100:
  g.hud.queue_redraw()
  await wait_frame()
  if i>6 and Time.get_ticks_msec()-started>255:break
 test(w.ui.speech.problems.is_empty(),str(w.ui.speech.problems.slice(0,2)))
 var img=g.get_viewport().get_texture().get_image()
 test(img.save_png(dir.path_join(name+".png"))==OK,name)
 print("SHOT ",name," ",d.s.p," ",d.s.mode," ",g.player)
func advance(seconds):
 for i in roundi(seconds*20):d.tick(.05)
 w.view.sync(d)
 w.flush()
func run(game):
 w=game
 d=w.d
 g=w.g
 dir=d.folder
 kind=OS.get_environment("WEEK_RUN")
 Engine.max_fps=0
 for i in 6:await wait_frame()
 if kind=="rejoin":
  key(KEY_6)
  test(d.s.p==1 and d.s.mode=="seat" and d.s.direction==2,"reopen")
  await shot("resume")
  w.close()
  finish()
  return
 if kind=="shots":
  g.get_viewport().get_texture().get_image().save_png(dir.path_join("00-menu.png"))
 key(KEY_6)
 test(g.mode=="week20","menu")
 d.fresh(614)
 advance(1.9)
 if kind=="movie":
  await film()
  finish()
  return
 await shot("01-drill")
 key(KEY_SPACE)
 advance(1.25)
 await shot("02-out")
 advance(117.)
 await shot("03-gate")
 key(KEY_F)
 advance(1.)
 test(d.s.mode=="seat","enter")
 key(KEY_D)
 key(KEY_SPACE)
 advance(.35)
 await shot("04-paper")
 key(KEY_ESCAPE)
 await shot("05-pause")
 key(KEY_M)
 test(g.mode=="title9","exit")
 if kind=="leave":
  finish()
  return
 key(KEY_6)
 var saved=d.s.duplicate(true)
 advance(40.)
 key(KEY_A)
 await shot("05-drawing")
 d.s=saved
 key(KEY_E)
 advance(2.)
 await shot("06-early")
 for j in range(1,4):
  key(KEY_1+j)
  advance(1.8)
  test(d.s.mode=="yard" and d.s.where==j,"place "+str(j))
  await shot("07-place"+str(j))
  key(KEY_A)
  advance(.6)
  await shot("08-task"+str(j))
 key(KEY_E)
 key(KEY_1)
 advance(2.)
 go(Vector2(99.03,63.))
 go(Vector2(99.03,61.3))
 d.s.yaw=1.36
 for i in 70:
  if d.s.hiding:break
  advance(.2)
 test(d.s.hiding,"hide")
 await shot("09-hide")
 advance(1.)
 await shot("09-hide2")
 until(2)
 go(Vector2(99.03,63.))
 go(Vector2(107.05,63.))
 d.s.yaw=PI
 for i in 80:
  if d.s.t>16.15:break
  advance(.25)
 key(KEY_F)
 await shot("10-late")
 var atdoor=d.s.duplicate(true)
 key(KEY_1)
 await shot("10-report")
 key(KEY_1)
 await shot("10-excuse")
 d.s=atdoor
 key(KEY_2)
 await shot("11-slip")
 for i in 50:
  if d.board():break
  advance(.25)
 key(KEY_SPACE)
 test(d.s.mode=="seat","sneak")
 key(KEY_E)
 d.s.yaw=PI*.5
 for i in 600:
  if d.s.mode=="reason" or d.s.seen>.1:break
  advance(.15)
 await shot("11-director")
 advance(1.7)
 test(d.s.mode=="reason","director")
 if d.s.mode=="reason":
  await shot("12-caught")
  key(KEY_1)
  key(KEY_2)
  await shot("13-review")
  key(KEY_1)
  key(KEY_3)
  await shot("14-radio")
 until(3)
 key(KEY_1)
 advance(2.)
 await shot("15-lunch")
 key(KEY_N)
 await shot("15-notes")
 for i in [4,5,6,7,8]:
  until(i)
  if i in [5,7]:key(KEY_1);advance(2.)
  await shot("16-segment"+str(i))
 advance(21.)
 await shot("17-echo")
 advance(30.)
 await shot("18-return")
 advance(9.)
 await shot("19-end")
 test(d.s.mode=="done","done")
 key(KEY_ENTER)
 test(g.mode=="title9","return menu")
 key(KEY_6)
 for p in [2,4,6]:
  reset(p)
  key(KEY_F)
  if p==2:
   advance(d.chalk_at()-.32)
   await shot("20-chalk")
   key(KEY_SPACE)
   advance(.5)
   await shot("21-catch")
  if p==4:
   while d.s.row!=d.pen_row():key(KEY_S)
   for j in 240:
    if d.board():break
    advance(.05)
   for j in 11:d.tick(.05,true)
   await shot("22-pen")
  if p==6:
   for j in 14:d.tick(.05,false,-1.)
   await shot("23-curtain")
   for j in 30:d.tick(.05,false,1.)
   await shot("24-drawn")
 w.close()
 key(KEY_2)
 test(g.mode=="walk","roam")
 finish()
func finish():
 print("SCREEN_TEST ",checks)
 g.stop_sounds()
 g.get_tree().quit(0 if checks.is_empty() else 1)
func until(p):
 for j in 2500:
  if d.s.p>=p:return
  advance(.25)
 test(false,"period timeout "+str(p))
func reset(p):
 d.fresh(614)
 for i in p:d.bell()
 w.view.sync(d)
func go(dest):
 for j in 500:
  var v=dest-d.campus.here(d.s)
  if v.length()<.05:return
  d.s.yaw=atan2(v.x,v.y)
  var dt=minf(.05,v.length()/6.45)
  w.walk_delta(dt,Vector2.DOWN,true)
  d.tick(dt)
 test(false,"failed to reach "+str(dest))
func clip(seconds,action=""):
 print("CLIP ",frame," ",d.s.p," ",d.s.mode," ",d.s.where)
 for i in range(seconds*24):
  var hold=action=="drill" and d.drill()[4] and d.s.breath<.9
  var tilt=-signf(d.s.lean) if absf(d.s.lean)>.36 else 0.
  if action=="walk":
   if i<28:w.walk_delta(1./24.,Vector2.DOWN,false)
   elif i<50:d.s.yaw-=.068
  if action=="chase":w.walk_delta(1./24.,Vector2.DOWN,false)
  if action=="chalk" and absf(d.chalk())<.1:key(KEY_SPACE)
  if action=="pen":
   if d.s.row!=d.pen_row():key(KEY_S)
   hold=d.board() and d.s.row==d.pen_row()
  if action=="curtain":tilt=signf(d.target()-d.s.shade) if absf(d.target()-d.s.shade)>.03 else 0.
  w.step(1./24.,hold,tilt)
  await wait_frame()
  var img=g.get_viewport().get_texture().get_image()
  test(img.save_jpg(dir.path_join("%04d.jpg"%frame),.97)==OK,"jpg")
  frame+=1
func film():
 await clip(6,"drill")
 key(KEY_SPACE)
 await clip(2)
 until(1)
 await clip(3,"walk")
 key(KEY_F)
 advance(1.)
 key(KEY_A)
 key(KEY_SPACE)
 await clip(3)
 key(KEY_E)
 await clip(2,"chase")
 key(KEY_2)
 advance(1.8)
 await clip(3)
 key(KEY_3)
 advance(1.8)
 await clip(3)
 key(KEY_4)
 advance(1.8)
 await clip(3)
 reset(1)
 go(Vector2(99.03,63.))
 go(Vector2(99.03,61.3))
 d.s.yaw=1.36
 for i in 250:
  if d.s.hiding:break
  advance(.15)
 test(d.s.hiding,"film cover")
 await clip(3)
 reset(2)
 d.s.yaw=PI*.5
 for i in 250:
  if d.patrol()>-3. and d.s.range<15.:break
  advance(.1)
 await clip(3)
 for i in 50:
  if d.s.mode=="reason":break
  advance(.1)
 test(d.s.mode=="reason","film director")
 await clip(2)
 key(KEY_1)
 await clip(1)
 key(KEY_2)
 await clip(1)
 key(KEY_1)
 key(KEY_3)
 await clip(2)
 reset(2)
 key(KEY_F)
 advance(d.chalk_at()-2.5)
 await clip(5,"chalk")
 reset(4)
 key(KEY_F)
 await clip(5,"pen")
 reset(6)
 key(KEY_F)
 advance(5.3)
 await clip(6,"curtain")
 until(8)
 advance(20.)
 await clip(3)
 advance(27.)
 await clip(60-int(frame/24))
 test(frame==1440,"frames")
 print("FRAMES ",frame)
