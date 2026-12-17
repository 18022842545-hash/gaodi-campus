extends SceneTree
const Day=preload("res://week/day.gd")
const Pilot=preload("res://week/pilot.gd")
var failures=[]
var checks=0
func check(value,msg):
 checks+=1
 if not value:failures.append(msg)
func _initialize():
 call_deferred("play")
func play():
 var dir=OS.get_environment("GAODI_TEST_DIR")
 if dir.is_empty():quit(9);return
 var run=OS.get_environment("WEEK_RUN")
 var live=run.begins_with("simpace")
 var routes=[int(run.right(1))] if live else range(9)
 for route in routes:
  var d=Day.new()
  var pilot=Pilot.new()
  pilot.path=route
  d.folder=dir.path_join(str(route))
  DirAccess.make_dir_recursive_absolute(d.folder)
  d.restore()
  d.fresh(614+route)
  var at=0.
  var stages=[]
  var resumed=false
  var prev=0
  var start=Time.get_ticks_msec()
  var last=start
  var input_log=[]
  var prev_mode=""
  var dur=[]
  while d.s.mode!="done" and d.s.elapsed<1250.:
   var dt=.05
   if live:
    await create_timer(.047).timeout
    var now=Time.get_ticks_msec()
    dt=(now-last)/1000.
    last=now
   var k=pilot.decide(d,dt)
   if k:
    input_log.append([d.s.elapsed,OS.get_keycode_string(k)])
    d.press(k)
   d.tick(dt,pilot.held,pilot.axis)
   if d.s.mode!=prev_mode:
    if live:print("MODE ",d.s.p," ",d.s.elapsed," ",d.s.mode)
    prev_mode=d.s.mode
   if d.s.p!=prev or d.s.mode=="done":
    dur.append(snappedf(d.s.elapsed-at,.01))
    stages.append(prev)
    print("STAGE ",route," ",prev," ",dur[-1]," ",d.s.elapsed)
    at=d.s.elapsed
    prev=d.s.p
   if not resumed and d.s.elapsed>188.2:
    d.save()
    var old=d
    d=Day.new()
    d.folder=old.folder
    check(d.restore(),"resume")
    check(d.s.mode==old.s.mode and absf(d.s.t-old.s.t)<.001 and d.s.events.size()==old.s.events.size(),"state")
    resumed=true
   if live and d.dirty:d.save()
  var e=d.s.events
  check(stages==range(9),"bell sequence %s"%route)
  check(d.flag("finished") and d.s.echo in d.words.memories,"ending")
  check(d.flag("tripb7"),"dorm")
  for i in 9:check(d.flag("bell"+str(i)),"bell")
  match route:
   0:check(e.get("sat1")=="on_time" and not d.flag("caught") and d.flag("passed") and d.flag("formation"),"on_time")
   1:check(e.get("sat1")=="report" and e.get("sat2")=="slip" and d.flag("early4"),"late")
   2:check(d.flag("caught") and d.flag("repeat") and d.s.reviews.size()>1 and d.flag("out"),"caught")
   3:check(d.flag("early1") and not d.flag("missed1"),"early")
   4:check(e.get("sat1")=="slip","slip")
   5,6,7:check(d.flag("trip"+str(route-4)) and d.flag("hid") and not d.flag("caught") and d.flag("lend"),"trip %s"%route)
   8:check(d.flag("caught") and d.flag("missed1"),"caught without moving")
  print("RESULT ",route," ",d.s.echo," ",d.s.elapsed," ",d.s.reviews.size()," ",e.keys())
  var out=FileAccess.open(d.folder.path_join("result.json"),FileAccess.WRITE)
  out.store_string(JSON.stringify({"times":dur,"events":e,"ending":d.s.echo,"inputs":input_log,"wall":(Time.get_ticks_msec()-start)/1000.}))
  out.close()
  d.save()
  d.save()
  var f=FileAccess.open(d.path(d.serial%2),FileAccess.WRITE)
  f.store_string("invalid")
  f.close()
  var recovery=Day.new()
  recovery.folder=d.folder
  check(recovery.restore() and recovery.s.mode=="done" and recovery.serial==d.serial-1,"backup")
 # No interaction and a held key must both allow the day to finish.
 for hold in [true,false]:
  var day=Day.new()
  day.fresh(341)
  for i in 16000:
   day.tick(.1,hold,0.)
   if day.s.mode=="done":break
  check(day.flag("out") and day.s.mode=="done","passive player")
 var day=Day.new()
 day.fresh(312)
 day.bell()
 day.enter("on_time")
 day.press(KEY_SPACE)
 day.press(KEY_SPACE)
 check(day.s.last_pass==0 and day.s.flight==.74,"one paper in flight")
 for i in 20:day.tick(.05)
 day.press(KEY_SPACE)
 check(day.s.flight==0.,"do not replay paper")
 day.move(1)
 day.s.travel=0.
 day.press(KEY_A)
 for n in day.words.visits["1"].pattern:
  for i in 15:day.tick(.05)
  day.press(KEY_A if n==1 else KEY_D)
 check(day.flag("trip1"),"visit completed")
 day.press(KEY_D)
 check(day.s.combo==0 and day.s.events.trip1==1,"no repeated visit")
 day.catch()
 day.press(KEY_1)
 check(day.s.response=="严主任　记。","first response")
 day.press(KEY_1)
 day.press(KEY_2)
 day.press(KEY_3)
 for i in 62:day.tick(.1)
 check(day.s.mode=="yard" and day.s.reviews.size()==1,"one report")
 day.catch()
 day.press(KEY_1)
 check(day.s.response=="严主任　用过。","second response")
 day.folder=dir.path_join("review")
 DirAccess.make_dir_recursive_absolute(day.folder)
 var previous=Day.new()
 previous.folder=day.folder
 previous.restore()
 day.serial=previous.serial
 day.press(KEY_2)
 day.save()
 var ret=Day.new()
 ret.folder=day.folder
 check(ret.restore() and ret.s.mode=="review" and ret.s.parts.size()==1,"review resume")
 ret.press(KEY_3)
 ret.press(KEY_1)
 check(ret.s.mode=="radio" and ret.s.reviews.size()==2,"review complete once")
 var patrols=[]
 for seed_id in 10:
  day.fresh(473+seed_id)
  day.bell()
  day.s.t=8.
  var point=day.campus.guard(day.s)[0]
  if point not in patrols:patrols.append(point)
 check(patrols.size()>=3,"variation")
 print("WEEK_TEST ",checks," failures ",failures)
 quit(0 if failures.is_empty() else 1)
