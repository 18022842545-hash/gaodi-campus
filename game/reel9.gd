extends RefCounted
# Deterministic in-engine demonstration. Render only the game's viewport.
const FPS=24
var host
var s
var g
var tick=0
var dest
var cues=[]
func frames(count,kind=""):
 for j in count:
  var dt=1./FPS
  if kind=="race":host.run_step(s.relay,dt)
  if kind=="walk":
   g.moving=true
   g.drift(Vector3(-.021,.093,0.))
   g.bob+=.31
   g.pitch=-.07-.08*smoothstep(0.,float(count),j)
   g.update_view()
  if kind=="pano":
   var a=smoothstep(0.,float(count),j)
   g.yaw=deg_to_rad(54.-6.*a)
   g.pitch=deg_to_rad(-4.-2.4*a)
   g.update_view()
  if kind=="drive":s.timer+=.036
  g.crowd._process(dt)
  s._process(dt)
  await RenderingServer.frame_post_draw
  var pic=g.get_viewport().get_texture().get_image()
  if pic.save_jpg(dest.path_join("%04d.jpg"%tick),.947)!=OK:
   push_error("frame "+str(tick))
   g.get_tree().quit(3)
   return
  tick+=1

func mark(cue):
 cues.append([tick,cue])

func run(qa):
 host=qa
 g=qa.g
 s=qa.s
 dest=OS.get_environment("GAODI_TEST_DIR").path_join("reel")
 if not dest.is_absolute_path():
  g.get_tree().quit(4)
  return
 DirAccess.make_dir_recursive_absolute(dest)
 s.set_process(false)
 g.crowd.set_process(false)
 s.title()
 for i in 6:await g.get_tree().process_frame
 await frames(50)
 host.press(KEY_1)
 await frames(82,"drive")
 host.press(KEY_SPACE)
 await frames(19)
 host.press(KEY_SPACE)
 await frames(72)
 host.press(KEY_1)
 await frames(17)
 s.guide()
 await frames(19)
 host.press(KEY_SPACE)
 await frames(51)
 s.selected=2
 await frames(9)
 host.press(KEY_3)
 await frames(40)
 host.press(KEY_1)
 await frames(11)
 await frames(62,"race")
 mark("step")
 for j in 68:host.run_step(s.relay,.044)
 await frames(49,"race")
 for j in 31:host.run_step(s.relay,.04)
 await frames(37,"race")
 for j in 24:
  if s.relay.split==3:break
  host.run_step(s.relay,.04)
 await frames(13)
 host.press(KEY_SPACE)
 mark("step")
 await frames(48)
 host.press(KEY_1)
 s.guide()
 host.press(KEY_SPACE)
 host.press(KEY_1)
 await frames(50)
 host.press(KEY_1)
 s.journal()
 await frames(36)
 host.press(KEY_1)
 await frames(29,"walk")
 g.moving=false
 host.press(KEY_SPACE)
 await frames(46)
 host.press(KEY_2)
 mark("step")
 s.guide()
 await frames(25)
 host.press(KEY_SPACE)
 await frames(59)
 host.press(KEY_1)
 s.guide()
 await frames(54,"pano")
 host.press(KEY_SPACE)
 mark("click")
 await frames(24)
 host.press(KEY_1)
 await frames(65)
 host.expect(s.stage==6 and g.mode=="end9" and s.card!=null,"film ending")
 var f=FileAccess.open(dest.path_join("reel.json"),FileAccess.WRITE)
 f.store_string(JSON.stringify({"fps":FPS,"frames":tick,"cues":cues}))
 f.close()
 print("REEL9 ",tick," ",cues," ",qa.failed)
 g.get_tree().quit(0 if qa.failed.is_empty() else 2)
