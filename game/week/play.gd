extends Node3D
const Day=preload("res://week/day.gd")
const Stage=preload("res://week/stage.gd")
const PaperUI=preload("res://week/panel.gd")
var d=Day.new()
var view=Stage.new()
var ui=PaperUI.new()
var g
var paused=false
var saved_at=0.
var before=[]
var keys
var testing=false

func setup(main):
 g=main
 d.campus.terrain(g.raw)
 d.campus.blocks.append_array(g.floor19.cover23)
 set_process(false)
 testing="--week-test" in OS.get_cmdline_user_args() and not OS.get_environment("GAODI_TEST_DIR").is_empty()
 d.folder=OS.get_environment("GAODI_TEST_DIR") if testing else "user://"
 if not (g.verify or g.scan):d.restore()
 if testing:call_deferred("run_test")

func run_test():
 if OS.get_environment("WEEK_RUN")=="walk":
  await load("res://week/walk_test.gd").new().run(self)
  return
 if OS.get_environment("WEEK_RUN")=="cast":
  await load("res://week/portraits.gd").new().run(self)
  return
 var ui_test=OS.get_environment("WEEK_RUN").begins_with("ui")
 await load("res://week/ui_test.gd" if ui_test else "res://week/screen_test.gd").new().run(self)

func menu():
 if d.s.is_empty():return "主线  ·  笑场"
 return ("重温" if d.s.mode=="done" else "继续")+"  ·  笑场"

func make_keys():
 if keys:return
 keys=AudioStreamPlayer.new()
 add_child(keys)
 var wav=AudioStreamWAV.new()
 wav.mix_rate=22050
 wav.format=AudioStreamWAV.FORMAT_16_BITS
 var samples=PackedByteArray()
 samples.resize(13230)
 for i in 6615:
  var t=i/22050.
  var value=0.
  for tap in [0.,.063,.127]:
   if t<tap:continue
   var u=t-tap
   value+=exp(-u*26.)*(sin(12530.*u)+sin(19453.*u)+sin(23200.*u))
  samples.encode_s16(i*2,int(value*2350.))
 wav.data=samples
 keys.stream=wav
 keys.volume_db=-9.

func open():
 if g.mode!="title9":return
 before=[g.allow_save,g.crowd.visible,g.crowd.is_processing(),g.rig.attributes]
 g.allow_save=false
 g.story9.clean()
 g.story9.screen("week20")
 g.crowd.hide()
 g.crowd.set_process(false)
 g.class5.hide()
 g.shown=false
 paused=false
 make_keys()
 if d.s.is_empty() or d.s.mode=="done":d.fresh(randi_range(1,999999))
 saved_at=d.s.elapsed
 view.build(g,self)
 view.sync(d)
 set_process(not testing)
 flush()

func flush():
 for cue in d.sounds:
  if cue=="keys":
   if not g.quiet:keys.play()
  else:g.play_sfx(cue)
 d.sounds.clear()
 if d.dirty or d.s.elapsed-saved_at>3.:
  d.save()
  saved_at=d.s.elapsed
 g.hud.queue_redraw()

func close():
 d.save()
 set_process(false)
 view.cleanup()
 g.allow_save=before[0]
 g.crowd.visible=before[1]
 g.crowd.set_process(before[2])
 g.rig.attributes=before[3]
 g.shown=true
 keys.stop()
 g.story9.title()
 g.hud.queue_redraw()

func _notification(what):
 if g and g.mode=="week20":
  if what==NOTIFICATION_WM_CLOSE_REQUEST:d.save()
  if what==NOTIFICATION_APPLICATION_FOCUS_OUT and not testing:
   paused=true
   d.save()

func walking():return not paused and d.s.mode=="yard" and d.s.walk and d.s.travel<=0.

func handle(e):
 if walking() and e is InputEventMouseMotion and (e.button_mask&MOUSE_BUTTON_MASK_RIGHT):
  d.s.yaw+=e.relative.x*.004
  d.s.pitch=clampf(d.s.pitch-e.relative.y*.003,-1.1,.9)
  return
 if e is InputEventMouseMotion or e is InputEventMouseButton:
  var pick=ui.pointer(e)
  if pick>0:handle_code(pick)
  else:g.hud.queue_redraw()
  return
 if not e is InputEventKey or not e.pressed or e.echo:return
 var code=e.physical_keycode if e.physical_keycode else e.keycode
 handle_code(code)

func handle_code(code):
 if not paused:
  code=ui.map_key(code)
  if code==0:g.hud.queue_redraw();return
 if code==KEY_P:g.mute();return
 if d.s.mode=="done":
  if code in [KEY_ENTER,KEY_ESCAPE,KEY_SPACE]:close()
  return
 if code==KEY_ESCAPE:
  paused=not paused
  d.save()
 elif paused:
  if code==KEY_ENTER:paused=false
  if code==KEY_M:close();return
 else:
  if walking() and code==KEY_TAB:
   ui.goal=(ui.goal+1)%4
   return
  d.press(code)
  view.sync(d)
 flush()

func _process(dt):
 if paused or g.background8:return
 if walking():
  var local=Vector2(g.held(KEY_D,KEY_A),g.held(KEY_W,KEY_S)+g.held(KEY_UP,KEY_DOWN))
  d.s.yaw+=g.held(KEY_RIGHT,KEY_LEFT)*dt*1.86
  walk_delta(dt,local,Input.is_physical_key_pressed(KEY_SHIFT))
 step(minf(dt,.15),Input.is_physical_key_pressed(KEY_SHIFT),g.held(KEY_D,KEY_A))

func walk_delta(dt,local,fast):
 if not walking():return
 var s=d.s
 g.player=Vector3(s.pos[0],s.pos[1],s.pos[2])
 g.moving=local.length()>.01
 if not g.moving:return
 var speed=6.45 if fast else 3.05
 var vec=Vector3(local.x,local.y,0.).normalized().rotated(Vector3.BACK,-s.yaw)
 var dist=minf(dt,.116)*speed
 if g.player.y+vec.y*dist< -160.:return
 s.on_foot=true
 g.drift(vec*dist)
 s.pos=[g.player.x,g.player.y,g.player.z]
 g.bob+=dist*1.93

func step(dt,hold=false,axis=0.):
 d.tick(dt,hold,axis)
 view.sync(d)
 flush()

func draw(h):
 ui.draw(h,d,paused)
