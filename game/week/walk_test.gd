extends RefCounted
var w
var d
var g
var errors=[]
var distance=0.
func check(condition,label):
 if not condition:errors.append(label)
func step_to(point):
 for i in 1300:
  var a=d.campus.here(d.s)
  var delta=point-a
  if delta.length()<.055:return true
  d.s.yaw=atan2(delta.x,delta.y)
  var dt=minf(.05,delta.length()/6.45)
  w.walk_delta(dt,Vector2.DOWN,true)
  d.tick(dt)
  var b=d.campus.here(d.s)
  distance+=a.distance_to(b)
  if b.distance_to(a)<.0001 or not w.walking():
   print("BLOCK ",a," to ",point," ",d.s.p," ",d.s.mode," ",d.s.pos)
   return false
 return false
func route(path):
 for xy in path:
  if not step_to(Vector2(xy[0],xy[1])):
   errors.append("blocked "+str(xy))
   return false
 return true
func fresh(period=1):
 d.fresh(614)
 for x in period:d.bell()
 w.view.sync(d)
func run(week):
 w=week
 g=w.g
 d=w.d
 g.story9.choose("laugh")
 fresh()
 print("here ",g.player," ",g.rooms[0])
 var paths=[
 [[107.05,59.7],[107.74,58.64],[115.06,58.64],[115.06,63.]],
 [[99.03,63],[99.03,61.3]],
 [[89,63],[87,65],[71,86]],
 [[117.4,63]],
 [[89,63],[87,46],[323,46],[328,51],[338,65]]]
 for path in paths:
  fresh()
  if route(path):print("PASS_PATH ",d.s.pos," ",d.campus.site(d.s))
 for k in 10:
  fresh()
  d.s.seed=k
  for i in 1120:
   d.s.t=i*.1
   var p=d.campus.guard(d.s)[0]
   var v=Vector3(p.x,p.y,g.ground.height(p.x,p.y) if p.y>65 else 0.)
   if g.surface(v,v)<-.01:errors.append("guard "+str(v));break
 full_day()
 stealth()
 foottrip()
 w.close()
 for i in 6:await g.get_tree().process_frame
 print("WALK_CHECK ",distance," ",errors)
 g.get_tree().quit(0 if errors.is_empty() else 2)
func wait_period():
 var p=d.s.p
 for i in 2200:
  if d.s.p!=p or d.s.mode=="done":return
  d.tick(.1)
 errors.append("bell timeout "+str(p))

func lesson(p):
 if not route([[107.05,63.],[107.05,59.79],[107.77,58.64],[111.,58.64]]):return
 w.view.sync(d)
 check(g.inside==0,"not inside")
 d.press(KEY_F)
 check(d.s.mode=="seat","no seat "+str(p))
 w.view.sync(d)
 for i in 810:
  var shift=false
  var axis=0.
  match p:
   1:
    if d.board() and d.s.last_pass<int(d.s.chair/10.):d.press(KEY_SPACE)
   2:
    if absf(d.chalk())<.12:d.press(KEY_SPACE)
   4:
    if d.s.row!=d.pen_row():d.press(KEY_S)
    shift=d.board() and d.s.row==d.pen_row()
   6:
    if absf(d.s.shade-d.target())>.02:axis=signf(d.target()-d.s.shade)
  d.tick(.05,shift,axis)
  if i%60==0:w.view.sync(d)
 var kind={1:"passed",2:"catch_chalk0",4:"found0",6:"light0"}[p]
 check(d.flag(kind) and d.flag(d.key("notes")),kind)
 print("CLASS ",p," ",kind," ",d.s.challenge)
 wait_period()

func visit():
 var target=d.campus.BREAKS[d.s.p]
 check(route([[115.05,58.64],[115.05,63.],[target.x,target.y]]),"break")
 d.press(KEY_F)
 var id=d.activity()
 check(not d.s.walk,"walk activation "+id)
 d.press(KEY_A)
 for k in d.words.visits[id].pattern:
  for frame in 18:d.tick(.05)
  d.press(KEY_A if k==1 else KEY_D)
 check(d.flag("trip"+id),"break event "+id)
 d.press(KEY_E)
 check(d.s.walk,"return "+id)
 wait_period()

func full_day():
 d.fresh(614)
 wait_period()
 for p in range(1,8):
  check(d.s.p==p,"period order")
  w.view.sync(d)
  if p in d.LESSON:lesson(p)
  else:visit()
  print("ON_FOOT ",p," ",d.s.pos," ",d.s.elapsed)
  if not errors.is_empty():return
 wait_period()
 check(d.s.mode=="done" and d.flag("finished") and not d.flag("caught"),"finish on foot")
func stealth():
 fresh()
 route([[99.03,63],[99.03,61.30]])
 d.press(KEY_H)
 check(not d.s.hiding,"H does not hide in the open")
 for i in 650:
  d.tick(.05)
  if d.s.hiding:break
 check(d.flag("hid") and not d.flag("caught"),"pillar")
 var restore=load("res://week/day.gd").new()
 restore.folder=d.folder
 d.save()
 check(restore.restore() and restore.campus.here(restore.s).distance_to(d.campus.here(d.s))<.0001 and absf(restore.s.yaw-d.s.yaw)<.0001 and restore.s.hiding,"walk save")
 print("COVER ",d.campus.guard(d.s)," ",d.s.pos)
 check(d.campus.covered(Vector2(110,83.4),Vector2(111.8,85.74)),"tree")
 check(d.campus.covered(Vector2(116.33,83.4),Vector2(116.33,80.49)),"bench")
 fresh()
 var sounds_before=d.sounds.size()
 for i in 680:
  d.tick(.05)
  if d.s.mode=="reason":break
 check(d.s.mode=="reason" and d.flag("caught"),"caught")
 check(d.sounds.size()>sounds_before and "step" in d.sounds and "keys" in d.sounds,"cues")
 check(not d.campus.covered(d.campus.guard(d.s)[0],d.campus.here(d.s)),"clear sight")
 print("CAUGHT ",d.campus.guard(d.s)," ",d.s.pos)

func foottrip():
 d.fresh(614)
 wait_period()
 var paths=[
  [[89,63],[87,65],[71,86]],
  [[117.4,63]],
  [[89,63],[87,46],[323,46],[328,51],[338,65]]]
 for j in 3:
  if d.s.p==3:wait_period()
  var p=d.s.p
  w.view.sync(d)
  var path=paths[j]
  if not route(path):return
  check(d.campus.site(d.s)==j+1,"wrong arrival")
  d.press(KEY_F)
  check(not d.s.walk and d.s.where==j+1,"open by foot")
  var id=d.activity()
  d.press(KEY_A)
  for k in d.words.visits[id].pattern:
   for n in 19:d.tick(.05)
   d.press(KEY_A if k==1 else KEY_D)
  check(d.flag("trip"+id),"finish by foot "+id)
  d.press(KEY_E)
  w.view.sync(d)
  var reverse=path.duplicate()
  reverse.pop_back()
  reverse.reverse()
  reverse.append([107.05,63.])
  if not route(reverse):return
  check(d.s.p==p,"arrived after bell")
  print("ROUND_TRIP ",id," ",d.s.t," ",d.s.pos)
  # Step inside the open door before waiting for the bell.
  if not route([[107.05,59.7]]):return
  wait_period()
  if not route([[107.05,63.]]):return
 for j in 5:
  if d.s.mode=="done":break
  wait_period()
 check(d.s.mode=="done" and d.flag("trip1") and d.flag("trip2") and d.flag("trip3"),"continuous day with three visits")
