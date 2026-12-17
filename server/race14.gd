extends RefCounted
# The room owns the course, progress, clock and finish order.
# Coordinates are in the game's east/north plane, in metres.
const LABELS=["南门广场","林荫道","博学广场东","广场东路","馆前小路","学海北岸","书山路口"]
const POINTS=[Vector2(-12,-149),Vector2(-12,-98),Vector2(-12,-39),Vector2(5,-39),Vector2(5,-6),Vector2(41,-6),Vector2(41,42)]
const RADIUS=4.0
const OPEN=1
const JOIN=2
const START=3
const LEAVE=4
const IDLE=0
const WAIT=1
const RUN=2
const DONE=3
const LIMIT=16
var state=IDLE
var track=PackedByteArray()
var progress={}
var order=[]
var times={}
var clock_ms=0
var start_ms=0
var dirty=false

static func valid(course):
 if course.size()<2 or course.size()>LIMIT:return false
 for i in course.size():
  if course[i]>=LABELS.size() or (i>0 and course[i-1]==course[i]):return false
 return true

func reset():
 state=IDLE
 track.clear()
 progress.clear()
 order.clear()
 times.clear()
 clock_ms=0
 dirty=true

func drop(id):
 if state==IDLE or not progress.has(id):return
 if id==1:
  reset()
  return
 progress.erase(id)
 order.erase(id)
 times.erase(id)
 if state==RUN and order.size()==progress.size():state=DONE
 dirty=true

func act(id,command,course,now):
 if id<1 or id>8:return
 if command==OPEN and id==1 and state==IDLE and valid(course):
  track=course.duplicate()
  state=WAIT
  progress[1]=1
 elif command==JOIN and state==WAIT and not progress.has(id):
  progress[id]=1
 elif command==START and id==1 and state==WAIT:
  start_ms=now+3000
  clock_ms=-3000
  state=RUN
 elif command==LEAVE:
  drop(id)
  return
 else:return
 dirty=true

func step(now):
 if state!=RUN:return
 clock_ms=clampi(now-start_ms,-3000,3600000)
 if clock_ms>=3600000:
  state=DONE
  dirty=true

func observe(id,pose):
 if state!=RUN or clock_ms<0 or not progress.has(id) or times.has(id):return
 if pose.zone!=-1 or pose.state!=0:return
 var here=Vector2(pose.pos.x,pose.pos.y)
 if here.distance_to(POINTS[track[progress[id]]])>RADIUS:return
 progress[id]+=1
 dirty=true
 if progress[id]==track.size():
  order.append(id)
  times[id]=clock_ms
  if order.size()==progress.size():state=DONE

# A reliable snapshot is sent only on changes and a few clock updates per second.
# [type,state,count,course...,clock:i32,runners,(id,next,rank,time:u32)...]
func packet(kind):
 var b=PackedByteArray([kind,state,track.size()])
 b.append_array(track)
 var n=b.size()
 b.resize(n+5+7*progress.size())
 b.encode_s32(n,clock_ms)
 b[n+4]=progress.size()
 n+=5
 for id in progress:
  b[n]=id
  b[n+1]=progress[id]
  b[n+2]=order.find(id)+1
  b.encode_u32(n+3,times.get(id,0))
  n+=7
 return b

func read_packet(b):
 if b.size()<8 or b[1]>DONE or b[2]>LIMIT:return false
 var n=3+b[2]
 if b.size()<n+5:return false
 var count=b[n+4]
 if count>8 or b.size()!=n+5+7*count:return false
 var route=b.slice(3,n)
 if b[1]==IDLE:
  if count!=0 or not route.is_empty():return false
  reset()
  return true
 if not valid(route) or count==0:return false
 var millis=b.decode_s32(n)
 if millis< -3000 or millis>3600000:return false
 n+=5
 var ranks={}
 var positions={}
 var results={}
 for i in count:
  var id=int(b[n])
  var target=int(b[n+1])
  var rank=int(b[n+2])
  if id<1 or id>8 or positions.has(id) or target<1 or target>route.size():return false
  if (target==route.size())!=(rank!=0) or rank>count or ranks.has(rank):return false
  positions[id]=target
  if rank>0:
   ranks[rank]=id
   results[id]=b.decode_u32(n+3)
  n+=7
 if not positions.has(1):return false
 var podium=[]
 for i in ranks.size():
  if not ranks.has(i+1):return false
  podium.append(ranks[i+1])
 track=route
 state=int(b[1])
 clock_ms=millis
 progress=positions
 times=results
 order=podium
 return true
