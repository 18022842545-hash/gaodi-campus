extends RefCounted

# No scene references. Every durable choice has a stable, unique key.
const LENGTH = [120.,96.,110.,68.,112.,65.,102.,47.,60.]
const LESSON = [1,2,4,6]
const PLAY = ["yard","seat","door","late","sneak"]
var campus=preload("res://week/campus.gd").new()
var s = {}
var folder = ""
var serial = 0
var dirty = false
var save_error = false
var sounds = []
var words = JSON.parse_string(FileAccess.get_file_as_string("res://week/lines.json"))

func fresh(seed_value):
 s = {"seed":seed_value,"p":-1,"events":{},"why":[0,0,0],"debts":[],"reviews":[],
 "notice":"","ttl":0.,"elapsed":0.,"echo":"","breath":0.,"lean":0.,"out":0.,
 "flinch":0.,"hiding":false,"mode":"","clock":0.,"queue":[]}
 bell()

func note(id,value=true):
 if s.events.has(id):return false
 s.events[id]=value
 dirty=true
 return true

func flag(id):
 return s.events.has(id)

func key(id):
 return id+str(s.p)

func say(line,seconds=3.4):
 s.notice=line
 s.ttl=seconds

func change(m):
 s.mode=m
 s.clock=0.
 dirty=true

func bell():
 if s.p in LESSON:
  if not flag(key("sat")):
   note(key("missed"))
   s.debts.append(s.p)
  elif flag(key("early")) or not flag(key("notes")):
   s.debts.append(s.p)
 if s.p==7:
  for i in [1,2,3]:
   if not flag("trip"+str(i)):note("lost"+str(i))
  for id in ["trip2","trip1","trip3","caught","sketch","gift","passed","confiscated","lend","early1","out","formation"]:
   if flag(id):
    s.echo=id
    break
  if s.echo=="":s.echo="silence"
 s.p+=1
 s.t=0.
 campus.init(s)
 s.where=0
 s.hiding=false
 s.paper=0
 s.flight=0.
 s.chair=0.
 s.last_pass=-1
 s.travel=0.
 s.notice=""
 s.ttl=0.
 s.round=0
 s.direction=1
 s.combo=0
 s.sketch=0
 s.subject=0
 s.finished_art=false
 s.peek=false
 s.intro=0.
 s.delay=0.
 s.lost_at=-1
 note(key("bell"))
 sounds.append("bell")
 change("drill" if s.p==0 else ("reunion" if s.p==8 else "yard"))

func drill():
 var beat=int(s.t/10.)
 var u=fmod(s.t,10.)
 var fake=(beat+int(s.seed))%3!=0
 var turn=[6.7,7.7,6.1,5.6,7.1,5.1][(beat+int(s.seed))%6]
 var snap=beat>=10 and u>3.35 and u<4.3
 var face=u>=turn or snap
 var trick=fake and u>4.25 and u<4.98
 return [beat,u,face,trick,u>1.25 and u<turn-.85 and not snap,turn]

func train(dt,hold,axis):
 var a=drill()
 var gust=1. if (int(s.seed)+a[0]*7)%5<3 else -1.
 if a[1]>5.2:gust=-gust
 s.lean=clampf(s.lean+dt*(axis*1.34+gust*(.24+.011*a[0])),-1.2,1.2)
 s.breath=clampf(s.breath+dt*(.205 if hold else (-.52 if not a[4] else -.11)),0.,1.)
 s.flinch=clampf(s.flinch+dt*(1. if (a[4] and not hold) or s.breath>=.99 else -2.),0.,1.)
 s.out=maxf(0.,s.out-dt)
 if s.out<=0. and (s.flinch>=.96 or (a[2] and absf(s.lean)>.86)):
  if note("out"):sounds.append("bell")
  note("stumble"+str(a[0]),s.flinch>=.96)
  s.out=2.55
  s.lean=0.
  s.breath=0.
  s.flinch=0.
  say(words.called if not flag("again") else words.steady,2.5)
  note("again")

func board():
 var offset=fmod(s.t+2.*s.p,10.)
 var limit=[6.8,5.4,7.1,4.7][(int(s.t/10.)+int(s.seed))%4]
 return offset>=2. and offset<limit

func patrol():
 if s.mode!="yard" or s.p not in LESSON or not s.walk:return -1.
 return 12.-s.range

func chalk_at():
 return [5.3,3.8,6.2,4.6,5.7][(int(s.chair/8.)+int(s.seed))%5]
func chalk():
 return fmod(s.chair,8.)-chalk_at()
func target():
 return [.24,.78,.36,.67,.19][(int(s.chair/8.)+int(s.seed))%5]
func pen_row():
 return (int(s.seed)+int(s.chair/10.)*2)%3
func lesson(dt,hold,axis):
 if s.chair>40.:return
 var slot=int(s.chair/8.)
 if s.p==2 and chalk()>.55 and s.last_slot!=slot:
  s.last_slot=slot
  note("wake"+str(slot))
  say(words.wake,1.45)
  s.queue.append(words.where_to)
 if s.p==4:
  var page=int(s.chair/10.)
  if hold and s.last_slot!=page:
   if not board():
    s.low=0.
    s.last_slot=page
    note("spotted"+str(page))
    say(words.spotted,2.4)
   elif s.row==pen_row():
    s.low+=dt
    if s.low>.85:
     s.last_slot=page
     s.challenge+=1
     note("found"+str(page))
     say(words.pen,2.3)
  else:s.low=0.
 if s.p==6:
  s.shade=clampf(s.shade+axis*dt*.44,0.,1.)
  if absf(s.shade-target())<.09 and s.last_slot!=slot:
   s.stable+=dt
   if s.stable>.85:
    s.last_slot=slot
    s.challenge+=1
    note("light"+str(slot))
    say(words.light,2.)
  else:s.stable=0.

func catch():
 note("caught")
 note(key("caught")+str(int(s.t/17.)))
 s.hiding=false
 s.ttl=0.
 change("reason")

func enter(method):
 note(key("sat"),method)
 s.walk=false
 change("seat")
 s.where=0
 s.hiding=false
 s.ttl=0.

func move(place,quick=true):
 s.walk=place==0 and s.p in LESSON
 if quick:
  s.on_foot=false
  var point=campus.SPOTS[place] if s.p in LESSON else campus.BREAKS[s.p]
  s.pos=[point.x,point.y,0.]
  s.yaw=PI
 s.range=99.
 s.seen=0.
 s.where=place
 s.hiding=false
 s.travel=1.6 if quick else 0.
 s.ttl=0.
 s.combo=0
 change("yard")

func answer(n):
 var repeated=s.why[n]>0
 s.why[n]+=1
 var response=words.repeat[n] if repeated else words.replies[n]
 if repeated:note("repeat")
 if s.mode=="late":
  enter("report")
  say(response,4.)
 else:
  s.answer=n
  s.parts=[]
  s.response=words.director[int(repeated)]
  change("review")

func send(n):
 if s.flight>0. or s.chair>=40.:return
 var slot=int(s.chair/10.)
 if s.last_pass==slot:return
 s.direction=n
 s.flight=.74
 s.last_pass=slot
 s.peek=not board()
 dirty=true

func activity():
 return str(s.where) if s.p in LESSON else "b"+str(s.p)

func act(n):
 var id=activity()
 var item=words.visits[id]
 if flag("trip"+id):return
 if s.combo==0:
  s.choice=n
  s.combo=1
  s.intro=s.t
  dirty=true
  return
 if s.t-s.intro<.6:return
 s.intro=s.t
 var success=n==int(item.pattern[s.combo-1])
 if not success:
  say(item.retry,1.3)
  return
 s.combo+=1
 s.ttl=0.
 if s.combo>item.pattern.size():
  note("trip"+id,s.choice)
  if id=="b3" and s.choice==1:note("gift")
  s.combo=0
  say(item.end[int(s.choice)-1],5.)
 dirty=true

func wait_bell():
 # The classroom can skip only once the core lesson has run. Outdoors patrol still happens.
 while s.t<LENGTH[s.p]-.2 and s.mode in ["yard","seat"] and patrol()<0.:
  if not flag(key("news")):
   s.t=maxf(s.t,28.01 if s.p in LESSON else 16.01)
   tick(.05)
   break
  if s.ttl>0. or not s.queue.is_empty():break
  tick(.15)

func sketch(n):
 if s.finished_art or s.t<s.delay:return
 if not s.subject:s.subject=n
 elif n==1 and not board():
  say(words.wrong,2.)
  s.delay=s.t+1.8
  return
 elif n==1:
  s.sketch+=1
  s.delay=s.t+1.1
 elif n==2:s.delay=s.t+.55
 if s.sketch>=4:
  s.finished_art=true
  note(key("drawing"),s.subject)
  if s.subject==1:note("sketch")
  say(words.sketch[LESSON.find(s.p)][s.subject-1],4.5)
 dirty=true

func press(k):
 if s.mode=="done":return
 var n=k-KEY_1
 match s.mode:
  "drill":
   if k==KEY_SPACE and s.out<=0.:
    s.flinch=1.
    note("volunteer")
  "yard":
   if s.travel>0.:return
   if k==KEY_E and not s.walk:
    s.walk=true
    s.ttl=0.
    s.combo=0
    dirty=true
    return
   if k==KEY_ENTER and doneyard():wait_bell();return
   if k==KEY_N and not s.debts.is_empty():
    note("borrow"+str(s.debts.pop_front()))
    say(words.again if flag("lend") else words.borrow)
    note("lend")
    return
   if s.p in LESSON:
    if n in [0,1,2,3] and (n!=0 or campus.site(s)!=0 or not s.walk):move(n);return
   elif n==0:move(0);return
   if s.walk:
    if k not in [KEY_F,KEY_1]:return
    var dest=campus.site(s)
    if dest<0:return
    if dest==0 and s.p in LESSON:
     if flag(key("sat")):enter("back")
     elif s.t<=16.:enter("on_time")
     else:change("door")
    else:move(dest,false)
    return
   if k in [KEY_A,KEY_D]:act(1 if k==KEY_A else 2)
  "seat":
   if s.chair>=40.:
    if k==KEY_ENTER:wait_bell();return
    if k in [KEY_A,KEY_D]:sketch(1 if k==KEY_A else 2);return
   if k==KEY_E:
    note(key("early"))
    move(0,false)
    s.pos=[114.95,62.35,0.]
    s.yaw=PI*.5
    say(words.door if not board() else words.cover[s.direction-1])
   elif s.p==2 and k==KEY_SPACE:
    var slot=int(s.chair/8.)
    if s.last_slot==slot or s.chair>=40.:return
    if absf(chalk())<.48:
     s.last_slot=slot
     s.challenge+=1
     note("catch_chalk"+str(slot))
     say(words.chalk,2.)
    elif chalk()<-.48:say(words.too_soon,.75)
   elif s.p==4 and k in [KEY_W,KEY_S]:
    s.row=posmod(s.row+(1 if k==KEY_S else -1),3)
    s.low=0.
   elif s.p!=1:return
   elif k==KEY_A:s.direction=1
   elif k==KEY_D:s.direction=2
   elif k==KEY_SPACE:send(s.direction)
  "door":
   if n==0:change("late")
   elif n==1:change("sneak")
   elif k==KEY_E:change("yard")
  "sneak":
   if k==KEY_SPACE:
    if board():
     enter("slip")
     say(words.slip[1],2.6)
     s.queue.append_array(words.slip.slice(2))
    else:change("late");say(words.seen)
   elif k==KEY_E:change("yard")
  "late","reason":
   if n in [0,1,2]:answer(n)
  "review":
   if n in [0,1,2]:
    s.parts.append(n)
    dirty=true
    if s.parts.size()==3:
     s.reviews.append([s.answer,s.parts.duplicate()])
     change("radio")
     sounds.append("bell")
  "radio":
   if k==KEY_SPACE and s.clock>1.:change("yard")
  "reunion":
   if k==KEY_SPACE and s.t>2.:
    note("play"+str(int(s.t/10.)))
    s.t=minf(59.95,(floorf(s.t/10.)+1.)*10.)

func doneyard():
 return (s.p not in LESSON or s.where>0) and flag("trip"+activity())

func tick(dt,hold=false,axis=0.):
 if s.mode=="done":return
 s.elapsed+=dt
 s.clock+=dt
 s.ttl=maxf(0.,s.ttl-dt)
 if s.mode in ["reason","review","radio"]:
  if s.mode=="radio" and s.clock>=6.:change("yard")
  elif s.mode!="radio" and s.clock>=18.:
   press(KEY_1)
   s.clock=0.
  return
 s.t+=dt
 s.travel=maxf(0.,s.travel-dt)
 if s.p==0:train(dt,hold,axis)
 if s.p in LESSON:
  if s.mode=="seat":
   s.chair+=dt
   lesson(dt,hold,axis)
   if s.flight>0.:
    s.flight=maxf(0.,s.flight-dt)
    if not board():s.peek=true
    if s.flight<=0.:
     var event="confiscated" if s.peek else "passed"
     note(key(event)+"_"+str(s.last_pass),s.direction)
     note(event,s.direction)
     say(words.seized if s.peek else words.paper[s.direction-1][s.last_pass],3.)
   if s.chair>=40. and note(key("notes")):say(words.notes)
   if s.chair>=40. and s.t>=49.:note(key("study"))
  campus.watch(self,dt)
  if s.t>28. and note(key("news")):s.queue.append(words.news[s.p])
 if s.p==7 and s.t>22. and note("absences"):
  for i in [1,2,3]:
   if not flag("trip"+str(i)):s.queue.append(words.missed[i-1])
 if s.p in [3,5,7] and s.t>16. and note(key("news")):
  s.queue.append(words.news[s.p])
 if s.ttl<=0. and not s.queue.is_empty() and patrol()<0. and not s.hiding and s.mode in ["yard","seat"]:
  say(s.queue.pop_front(),5.)
  if s.notice.begins_with("广播"):sounds.append("bell")
 if s.t>=LENGTH[s.p] and s.mode not in ["reason","review","radio"]:
  if s.p==0 and not flag("out"):note("formation")
  if s.p==8:
   change("done")
   note("finished")
  else:bell()

func path(i):
 return folder.path_join("laugh_week_%d.json"%i)

func save():
 if folder=="":return
 var body=JSON.stringify({"state":s,"rev":serial+1,"schema":1},"",true,true)
 var file=FileAccess.open(path((serial+1)%2),FileAccess.WRITE)
 save_error=true
 if not file:return
 file.store_string(JSON.stringify([body,body.sha256_text()]))
 file.flush()
 save_error=file.get_error()!=OK
 file.close()
 if not save_error:
  dirty=false
  serial+=1

func restore():
 var ok=false
 for i in 2:
  if not FileAccess.file_exists(path(i)):continue
  var pair=JSON.new()
  if pair.parse(FileAccess.get_file_as_string(path(i)))!=OK:continue
  var a=pair.data
  if not a is Array or a.size()!=2 or not a[0] is String or a[0].sha256_text()!=a[1]:continue
  var f=JSON.parse_string(a[0])
  if not f is Dictionary or f.get("schema")!=1 or f.rev<=serial:continue
  var candidate=f.state
  if not candidate is Dictionary or not candidate.get("events") is Dictionary or candidate.p<0 or candidate.p>=LENGTH.size():continue
  serial=int(f.rev)
  s=candidate
  if not s.has("walk"):
   campus.init(s)
   if s.where>0 or s.mode=="seat" or s.p in campus.BREAKS:s.walk=false
   s.hiding=false
  for k in ["seed","p","where","paper","last_pass","direction","combo","choice","answer","subject","sketch","row","last_slot","challenge"]:
   if k in s:s[k]=int(s[k])
  ok=true
 return ok
