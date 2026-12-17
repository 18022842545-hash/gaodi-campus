extends SceneTree
const Link=preload("res://link10.gd")
var room=Link.new()
var team=[]
const Race=preload("res://race14.gd")
func race_checks():
 var lead
 for p in team:
  if p.joined==1:lead=p
 if not lead:return "no host"
 var guest=team[1] if team[1]!=lead else team[0]
 var course=PackedByteArray([0,1,2])
 guest.race_action(Race.OPEN,course)
 lead.race_action(Race.OPEN,PackedByteArray([0,0]))
 wait_test(8)
 if room.referee.state!=Race.IDLE:return "invalid route or guest accepted"
 lead.race_action(Race.OPEN,course)
 wait_test(12)
 for p in team:
  if p.race.state!=Race.WAIT or p.race.track!=course:return "route"
  if p!=lead:p.race_action(Race.JOIN)
 guest.race_action(Race.START)
 wait_test(14)
 if lead.race.progress.size()!=8 or lead.race.state!=Race.WAIT:return "registration"
 lead.race_action(Race.START)
 wait_test(8)
 for p in team:p.pose(Vector3(-12,-98,0),0,-1,0,0,false,false)
 wait_test(12)
 if guest.race.state!=Race.RUN or guest.race.progress[1]!=1:return "countdown"
 for p in team:p.pose(Vector3(-12,-39,0),0,-1,0,0,false,false)
 wait_test(14)
 room.referee.start_ms=Time.get_ticks_msec()-240
 wait_test(14)
 if lead.race.progress[1]!=1:return "skipped stop"
 for p in team:p.pose(Vector3(-12,-98,0),0,-1,2,0,false,false)
 wait_test(12)
 if lead.race.progress[1]!=1:return "bike accepted"
 for p in team:p.pose(Vector3(-12,-98,0),0,-1,0,0,false,false)
 wait_test(15)
 for p in team:
  if p.race.progress[p.joined]!=2:return "checkpoint"
 guest.pose(Vector3(-12,-39,0),0,-1,0,0,false,false)
 wait_test(15)
 if lead.race.order!=[guest.joined]:return "first"
 for p in team:p.pose(Vector3(-12,-39,0),0,-1,0,0,false,false)
 wait_test(18)
 for p in team:
  if p.race.state!=Race.DONE or p.race.order.size()!=8:return "finish"
  if p.race.order!=lead.race.order or p.race.times!=lead.race.times:return "ranking"
 lead.race_action(Race.LEAVE)
 wait_test(10)
 for p in team:
  if p.race.state!=Race.IDLE:return "reset"
 lead.race_action(Race.OPEN,course)
 wait_test(10)
 guest.race_action(Race.JOIN)
 wait_test(10)
 lead.leave()
 wait_test(15)
 if guest.race.state!=Race.IDLE:return "host quit"
 print("RACE14 PASS 8 clients, course, lobby, countdown, order, times, reset, disconnect")
 return ""
func wait_test(count):
 for i in count:
  room.server_step(.027)
  for cl in team:cl.client_step(.027)
  OS.delay_msec(5)
func check():
 if not room.serve("127.0.0.1","240671",0):return "bind"
 var port=room.host.get_local_port()
 var bad=Link.new()
 team.append(bad)
 if not bad.join("127.0.0.1","240675",port):return "invalid start"
 wait_test(25)
 if bad.alive() or bad.message!="房间码不对" or room.places.size()!=0:return "invalid accepted"
 team.clear()
 for i in 8:
  var p=Link.new()
  team.append(p)
  p.pose(Vector3(i,3.5,0.),.1*i,-1,0,1,true,i==1)
  if not p.join("127.0.0.1","240671",port):return "join"
 wait_test(50)
 for p in team:
  if p.joined<=0 or p.incoming.size()!=7 or p.members!=8 or p.updates==0:return "roster"
  for j in 8:
   if p==team[j]:continue
   var row=p.incoming[team[j].joined]
   if row.pos.x!=float(j) or row.wave!=int(j==1) or row.zone!=-1 or row.mood!=1 or row.wet!=1:return "values"
 var overflow=Link.new()
 overflow.join("127.0.0.1","240671",port)
 team.append(overflow)
 wait_test(18)
 if overflow.alive() or overflow.message!="房间已满" or room.places.size()!=8:return "capacity"
 team.erase(overflow)
 var a=team[0]
 a.leave()
 wait_test(19)
 if room.places.size()!=7 or team[3].incoming.size()!=6:return "leave"
 a.join("127.0.0.1","240671",port)
 a.pose(Vector3(3,0,0),.25,-1,0,2,false,true)
 wait_test(35)
 if a.joined==0 or a.incoming.size()!=7 or team[2].incoming[a.joined].pos!=Vector3(3,0,0):return "rejoin"
 var malformed=PackedByteArray()
 malformed.resize(22)
 malformed.encode_float(0,NAN)
 if not room.decode(malformed,0).is_empty():return "invalid inputs"
 return race_checks()
func _initialize():
 var err=check()
 for p in team:p.close()
 room.close()
 if err.is_empty():print("ROOM10 PASS code rejection / 8 admitted / 56 remote states / ninth refused / leave / reconnect / malformed input")
 else:printerr("ROOM10 FAIL ",err)
 quit(0 if err.is_empty() else 3)
