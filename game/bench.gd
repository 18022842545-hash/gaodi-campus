extends RefCounted

## Keep the game's --benchmark branch in scan mode before sound_setup() and save loading.
## After ready_done=true, defer an async method that owns this RefCounted until run returns:
##   var driver = load("res://bench.gd").new()
##   await driver.run(self)
## Start with -- --benchmark [--bench-output=ABSOLUTE_PATH.json]
## Optional --bench-output emits a second copy with the raw wall-clock frame deltas.

const ROUTES = ["shushan","royal_palms","lake","classroom","courtyard","auditorium","canteen","gallery","library5","library_square"]
const MOVE_US = 2500000
const SETTLE_US = 230000
const STOP_US = 45000000
var errors: Array = []
var samples = {}
var sections = []
var start_us = 0
var door_id = -1
var venue = -1
var base = Vector3.ZERO
var distance = 0.0

func _at(sorted, fraction):
 return sorted[clampi(ceili(sorted.size()*fraction)-1,0,sorted.size()-1)]

func _stats(frames):
 var n = frames.size()
 if n == 0:
  return {"frames":0}
 var times = frames.duplicate()
 times.sort()
 var total = 0
 var over_50 = 0
 var over_33 = 0
 var over_16 = 0
 var worst_sum = 0
 var tail = maxi(1,ceili(n*.01))
 for i in n:
  var us = times[i]
  total += us
  if i >= n-tail: worst_sum += us
  if us > 50000: over_50 += 1
  if us*30 > 1000000: over_33 += 1
  if us*60 > 1000000: over_16 += 1
 return {
  "frames":n, "motion_ms":total*.001,
  "fps":snappedf(1000000.0*n/maxi(total,1),.01),
  "low_1pct_fps":snappedf(1000000.0*tail/maxi(worst_sum,1),.01),
  "worst_frame_fps":snappedf(1000000.0/maxi(times[-1],1),.01),
  "p50_ms":_at(times,.5)*.001, "p95_ms":_at(times,.95)*.001,
  "p99_ms":_at(times,.99)*.001, "max_frame_ms":times[-1]*.001,
  "frames_over_60hz":over_16,"frames_over_30hz":over_33,
  "frames_over_50ms":over_50, "one_percent_frame_count":tail
 }

func _setup(game,key):
 distance=0.
 venue=-1
 game.mode="walk"
 game.moving=false
 game.bob=0.
 game.faded=0.
 match key:
  "library_square":game.travel(0)
  "library5":
   venue=0
   game.visit(0,true)
  "gallery":
   game.wings4.go(7,2,1)
   venue=7
  "shushan":
   game.warp(Vector3(74.,81.,0),-24.,16.)
  "royal_palms":
   game.warp(Vector3(-19.,-132.,0.),15.,14.)
  "lake":
   game.travel(4)
  "classroom":
   var room=game.rooms[0]
   game.warp(Vector3(room[1]+8.95,room[2]+10.34,room[3]),180.,-.4)
   door_id=game.nearby
   if door_id!=1:
    errors.append("classroom: unexpected initial door %d"%door_id)
  "courtyard":
   game.warp(Vector3(96.7,76.,0.),70.5,8.6)
  "auditorium","canteen":
   var kind="hall" if key=="auditorium" else "canteen"
   for i in game.zones.size():
    if game.zones[i][2]==kind:
     venue=i
     break
   if venue<0:
    errors.append("missing venue: "+kind)
    return false
   game.visit(venue,true)
 base=game.player
 game.hud.queue_redraw()
 return true

func _motion(game,key,t,dt):
 var target=base
 var yaw=0.
 var pitch=0.
 var s=smoothstep(0.,1.,t)
 match key:
  "library5":
   target+=Vector3(0.,9.3*t,0.)
   yaw=17.*sin(t*TAU)
   pitch=1.-5.*s
  "library_square":
   target+=Vector3(2.36*t,8.44*t,0.)
   yaw=-3.-6.*s
   pitch=9.+4.*s
  "gallery":
   target+=Vector3(7.79*t,0,0)
   yaw=86.-49.*s
   pitch=-4.+3.*s
  "shushan":
   target+=Vector3(-3.6*t,8.1*t,0)
   yaw=-24.
   pitch=16.-7.*s
  "royal_palms":
   target+=Vector3(.94*t,7.57*t,0.)
   yaw=15.+27.*s
   pitch=14.+7.*sin(t*PI)
  "lake":
   target+=Vector3(-1.15*t,5.73*t,0.)
   yaw=54.+28.*s
   pitch=4.+2.*sin(t*PI)
  "classroom":
   if t>=.036 and door_id==1 and not game.opened.has(door_id):
    game.toggle_door(door_id)
   target+=Vector3(.259*smoothstep(.4,.56,t),-4.65*t,0.)
   yaw=180.+65.*smoothstep(.33,.99,t)
   pitch=-.4-6.*s
  "courtyard":
   target+=Vector3(6.64*t,2.71*t,0.)
   yaw=70.5-23.*s
   pitch=8.6+5.7*s
  "auditorium","canteen":
   target+=Vector3(.118*sin(t*TAU),7.22*t,0.)
   yaw=-18.+38.*s
   pitch=3.+3.*sin(t*PI) if key=="auditorium" else -.8-3.*s
 var previous=game.player
 game.drift(target-previous)
 var step=game.player.distance_to(previous)
 distance+=step
 game.yaw=deg_to_rad(yaw)
 game.pitch=deg_to_rad(pitch)
 game.moving=step>.0001
 game.elapsed+=dt
 game.hint_time-=dt
 game.faded-=dt
 game.bob+=3.03*step
 game.update_view()
 game.hud.queue_redraw()

func _timeout():
 return Time.get_ticks_usec()-start_us>STOP_US

func _measure(game,key):
 # Each crossing is separate. Do not charge camera cuts or warm-up to the moving view.
 var begin=Time.get_ticks_usec()
 if not _setup(game,key):
  return
 var setup_end=Time.get_ticks_usec()
 var post=0
 var first=0
 var warm_frames=0
 while warm_frames<3 or post-setup_end<SETTLE_US:
  await RenderingServer.frame_post_draw
  post=Time.get_ticks_usec()
  warm_frames+=1
  if warm_frames==1: first=post
  if _timeout(): return
 var last=post
 var us=[]
 var dt=0.
 var planar_frames=0
 var draws=0.0
 var draw_peak=0
 var primitives=0.0
 # Only actual presented-to-renderer intervals, including game logic and frame pacing.
 # Time.get_ticks_usec() is monotonic and independent of physics/delta smoothing.
 while true:
  await game.get_tree().process_frame
  var t=clampf(float(Time.get_ticks_usec()-post)/MOVE_US,0.,1.)
  _motion(game,key,t,dt)
  var planar=game.reflect_state
  await RenderingServer.frame_post_draw
  var now=Time.get_ticks_usec()
  var interval=now-last
  us.append(interval)
  dt=interval*.000001
  last=now
  if planar: planar_frames+=1
  var calls=int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
  draws+=calls
  draw_peak=maxi(draw_peak,calls)
  primitives+=Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
  if now-post>=MOVE_US or _timeout(): break
 samples[key]=us
 var r=_stats(us)
 r["name"]=key
 r["setup_ms"]=(setup_end-begin)*.001
 r["first_draw_ms"]=(first-setup_end)*.001
 r["warm_ms"]=(post-setup_end)*.001
 r["warm_frames"]=warm_frames
 r["path_m"]=snappedf(distance,.001)
 r["last_xyz"]=[game.player.x,game.player.y,game.player.z]
 r["planar_frames"]=planar_frames
 r["draw_calls_mean"]=snappedf(draws/us.size(),.1)
 r["draw_calls_max"]=draw_peak
 r["primitives_mean"]=roundi(primitives/us.size())
 r["zone"]=game.zone
 r["classroom"]=game.inside
 sections.append(r)
 if distance<(4.0 if key=="classroom" else 5.0):
  errors.append("%s: motion stalled (%.2f m)"%[key,distance])
 if key=="classroom" and game.inside!=0:
  errors.append("classroom: could not enter room 101")
 if venue>=0 and game.zone!=venue:
  errors.append("venue changed unexpectedly: "+key)
 if us.size()<2 or draw_peak==0:
  errors.append(key+": rendered frames unavailable")
 print("GAODI_ROUTE ",JSON.stringify(r))

func _output(report):
 for arg in OS.get_cmdline_user_args():
  if not arg.begins_with("--bench-output="):continue
  var path=arg.trim_prefix("--bench-output=")
  if not path.is_absolute_path() or path.begins_with("user://") or path.begins_with("res://") or not path.ends_with(".json") or path.get_file()=="gaodi_v2.json":
   errors.append("benchmark output must be an absolute system path to a separate .json report")
   break
  var file=FileAccess.open(path,FileAccess.WRITE)
  if not file:
   errors.append("could not create benchmark report")
   break
  var full=report.duplicate(true)
  full["frame_intervals_us"]=samples
  file.store_string(JSON.stringify(full,"  "))
  file.close()
  break
 report["ok"]=errors.is_empty()
 print("GAODI_BENCH ",JSON.stringify(report))

func run(game):
 if not "--benchmark" in OS.get_cmdline_user_args():
  return
 game.allow_save=false
 game.scan=true
 game.quiet=true
 game.shown=true
 game.set_process_input(false)
 game.set_process(false)
 start_us=Time.get_ticks_usec()
 var resolution=game.get_window().size
 var report={
  "version":1, "engine":Engine.get_version_info().string,
  "device":RenderingServer.get_video_adapter_name(),
  "driver":RenderingServer.get_current_rendering_driver_name(),
  "renderer":RenderingServer.get_current_rendering_method(),
  "size":[resolution.x,resolution.y], "scale":game.get_viewport().scaling_3d_scale,
  "quality":game.quality, "max_fps":Engine.max_fps, "vsync_mode":DisplayServer.window_get_vsync_mode(),
  "startup_to_runner_ms":start_us*.001, "timing":"monotonic_frame_post_draw",
  "low_definition":"1000000 / mean(slowest ceil(1% of frame intervals in us))"
 }
 var full=[]
 if DisplayServer.get_name()=="headless" or game.verify or game.movie:
  errors.append("benchmark requires a real display renderer without verification or tour mode")
 else:
  await RenderingServer.frame_post_draw
  report["first_draw_since_launch_ms"]=Time.get_ticks_usec()*.001
  for key in ROUTES:
   if _timeout(): break
   await game.get_tree().process_frame
   await _measure(game,key)
   if samples.has(key):full.append_array(samples[key])
  if sections.size()!=ROUTES.size():errors.append("incomplete route set")
 report["runner_ms"]=(Time.get_ticks_usec()-start_us)*.001
 report["motion"]=_stats(full)
 report["routes"]=sections
 report["errors"]=errors
 report["ok"]=errors.is_empty()
 _output(report)
 game.stop_sounds()
 game.get_tree().quit(0 if errors.is_empty() else 4)
