extends RefCounted
# Local replay only. Fixed input steps, no keyboard capture or desktop images.
const DT=1./24.
var g
var a
var dir
var flags
var count=0
var report=[]
func shot(prefix,i,cam=false):
 g.hud.queue_redraw()
 await RenderingServer.frame_post_draw
 var pic=g.get_viewport().get_texture().get_image()
 if pic.save_jpg(dir.path_join("%s%03d.jpg"%[prefix,i]),.976)!=OK:
  g.get_tree().quit(3)
  return
 if cam:
  var live=a.feed.get_texture().get_image()
  if live.save_jpg(dir.path_join("monitor%03d.jpg"%i),.963)!=OK:
   g.get_tree().quit(3)
   return
 count+=1

func warm():
 for i in 5:await g.get_tree().process_frame

func run(main):
 flags=OS.get_cmdline_user_args()
 g=main
 dir=OS.get_environment("GAODI_TEST_DIR")
 if not dir.is_absolute_path() or DisplayServer.get_name()=="headless" or not g.scan:
  g.get_tree().quit(4)
  return
 g.crowd.set_process(false)
 g.district.set_process(false)
 g.story9.set_process(false)
 g.story9.roam(true)
 g.shown=false
 g.hint_time=0.
 g.faded=0.
 g.get_viewport().use_taa=true
 a=g.patrol
 a.ledger=""
 if "--ride13" in flags:await chase()
 if "--exit13" in flags:await exitshot()
 if "--side13" in flags:await exitshot()
 if "--reverse13" in flags:
  await road()
  a.stop()
  await exitshot()
 if "--school13" in flags:await study()
 print("TAKE13 ",count," ",report)
 g.get_tree().quit(0 if count>0 else 4)

func chase():
 a.start()
 a.tick(DT,0.,0.,false,false)
 a.camera.global_position=a.stalls[0][0].position+Vector3(4.7,4.5,4.18)
 a.camera.look_at(a.stalls[0][0].position+Vector3(.61,1.04,.45))
 a.feed.render_target_update_mode=SubViewport.UPDATE_ALWAYS
 await warm()
 var win=-1
 var seen=-1
 var alarm=-1
 for j in 160:
  var go=j>=44 and win<0
  a.tick(DT,1. if go else 0.,0.,go,false)
  g.crowd._process(DT)
  if a.target!=null and alarm<0:alarm=j
  if a.target!=null and a.target.flee and seen<0:seen=j
  if win<0 and a.target!=null and a.distance<=2.63:
   a.key(KEY_E)
   if a.gain==1:win=j
  if j>0 and win>=0 and j>win+37:break
  if j%12==0:print("CHASE ",j," ",a.distance," ",a.speed," ",a.pos)
  await shot("ride",j,j<=77)
 report=[alarm,seen,win,a.gain,a.toast]
 if win<0 or seen<0:g.get_tree().quit(3)

func exitshot():
 a.start()
 a.next=500.
 var runner=a.suspects[0]
 a.pos=runner.at+Vector2(0,-4)
 for j in 1500:
  a.clock+=DT
  a.update_person(runner,DT)
  if runner.flee and runner.remaining<=16.5:break
 a.pos=runner.at+Vector2(6.8,-1.04)
 a.heading=-PI*.5
 a.screen=0.
 a.feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 a.toast_time=0.
 a.paint(0.)
 a.choose()
 g.shown=false
 var origin=runner.at
 var focus=a.world(origin)
 var escaped=-1
 await warm()
 for j in 100:
  a.clock+=DT
  if not runner.reached:a.update_person(runner,DT)
  a.choose()
  if runner.reached and escaped<0:escaped=j
  var point=a.world(runner.at)
  focus=focus.lerp(point,.2)
  var back="--reverse13" in flags
  var follow=focus+Vector3(4.5,1.96,.54) if back else focus-Vector3(3.45,0.,.17)+Vector3.UP*1.52
  g.rig.position=follow
  g.rig.look_at(focus+Vector3(-1.,.85,-.18) if back else focus+Vector3(1.,1.,0.))
  g.rig.fov=51.
  if "--side13" in flags:
   g.rig.position=point+Vector3(-3.69,1.36,.36)
   g.rig.look_at(point+Vector3(0.,.97,-.23))
   await shot("side",j)
   if j>=31:
    report=["side",runner.flee]
    return
   continue
  if j%20==0:print("RUN ",j," ",runner.at," ",a.escape)
  await shot("back" if back else "exit",j)
  if escaped>=0 and j>=escaped+16:break
 report=[origin,runner.at,escaped,a.escape,a.toast]
 if a.escape!=1 or not runner.reached:g.get_tree().quit(3)

func road():
 a.start()
 g.shown=false
 a.feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
 for t in 41:a.tick(DT,0.,0.,false,false)
 await warm()
 for i in 66:
  a.tick(DT,1.,0.,true,false)
  g.crowd._process(DT)
  var w=smoothstep(-6.,74.,i)
  var theta=lerpf(1.74,.05,w)
  var v=a.world(a.pos)
  g.rig.position=v+Vector3(3.31*sin(theta),1.18+.86*w,3.31*cos(theta))
  g.rig.look_at(v+Vector3(0,.92,-.41*w))
  g.rig.fov=47.+w*5.
  await shot("road",i)

func study():
 g.crowd.set_enabled(false)
 g.warp(Vector3(111.,60.91,3.90),180.,-5.)
 g.shown=false
 await warm()
 for i in 64:
  if i==10:g.curtains.press(g,false)
  if i==40:g.curtains.press(g,false)
  g.curtains.advance(DT)
  g.yaw=deg_to_rad(176.+8.*smoothstep(0.,63.,i))
  g.update_view()
  await shot("window",i)
 g.crowd.set_enabled(true)
 g.visit(0,true)
 g.library.open_book()
 var b=g.library
 g.get_viewport().disable_3d=true
 await warm()
 b.handle_key(KEY_1)
 for i in 6:
  if i==1:b.handle_key(KEY_RIGHT)
  if i==2:b.handle_key(KEY_B)
  if i==3:b.handle_key(KEY_3)
  if i==4:b.handle_key(KEY_J)
  if i==5:b.handle_key(KEY_RIGHT)
  for n in 2:await g.get_tree().process_frame
  await shot("reader",i)
 report=[b.chosen,b.page,b.shelf.total(b.shelf.marks),b.shelf.total(b.shelf.seen)]
