extends RefCounted
# Dedicated room and client use the same small, fixed-format ENet protocol.
const PORT=29106
const HELLO=86
const WELCOME=87
const STATE=88
const FRAME=89
const REFUSE=90
const BYE=91
const RACE_COMMAND=92
const RACE_FRAME=93
const Race=preload("res://race14.gd")
var referee=Race.new()
var race=Race.new()
var next_clock=0
const CAP=8
const STEP=1./15.
const WIDTH=22
var host
var socket
var wire
var invite=""
var peers={}
var places={}
var joined=0
var members=0
var message=""
var pending=""
var elapsed=0.
var deadline=0
var tick=0.
var send_tick=0.
var updates=0
var location={}
var incoming={}
var session=false
var changed=false
func alive():
 return wire!=null
func hosting():
 return host!=null
func new_invite():
 return "%06d"%(100000+Crypto.new().generate_random_bytes(4).decode_u32(0)%900000)
func serve(address,code,port=PORT):
 if host!=null:return false
 host=ENetConnection.new()
 if host.create_host_bound(address,port,16,2)!=OK:
  host=null
  message="端口已被占用，房间没有创建"
  return false
 invite=code
 return true
func join(address,code,port=PORT):
 if alive():return false
 if not address.is_valid_ip_address() or address.contains(":") or address in ["0.0.0.0","255.255.255.255"] or code.length()!=6 or not code.is_valid_int():
  message="请填入 IPv4 地址和六位房间码"
  return false
 wire=ENetConnection.new()
 if wire.create_host_bound("127.0.0.1" if address=="127.0.0.1" else "0.0.0.0",0,1,2)!=OK:
  wire=null
  message="客户端网络初始化失败"
  return false
 socket=wire.connect_to_host(address,port,2)
 if not socket:
  leave("连接失败")
  return false
 pending=code
 joined=0
 deadline=Time.get_ticks_msec()+10000
 message="正在连接…"
 return true
func leave(note="已离开房间"):
 race.reset()
 if socket and joined>0:
  socket.send(0,PackedByteArray([BYE]),1)
  wire.flush()
 if wire:wire.destroy()
 wire=null
 socket=null
 joined=0
 members=0
 incoming={}
 changed=true
 location={}
 pending=""
 message=note
func close():
 leave()
 referee.reset()
 if host:host.destroy()
 host=null
 invite=""
 places={}
 peers={}
func pose(pos,heading,zone,state,mood,wet,wave):
 location={"pos":pos,"heading":heading,"zone":zone,"state":state,"mood":mood,"wet":int(wet),"wave":int(wave)}
func encode(v):
 var bytes=PackedByteArray()
 bytes.resize(WIDTH)
 bytes.encode_float(0,v.pos.x)
 bytes.encode_float(4,v.pos.y)
 bytes.encode_float(8,v.pos.z)
 bytes.encode_float(12,v.heading)
 bytes.encode_s16(16,v.zone)
 bytes[18]=v.state
 bytes[19]=v.mood
 bytes[20]=v.wet
 bytes[21]=v.wave
 return bytes
func decode(b,o):
 var pos=Vector3(b.decode_float(o),b.decode_float(o+4),b.decode_float(o+8))
 var heading=b.decode_float(o+12)
 if not pos.is_finite() or pos.length_squared()>64000000. or not is_finite(heading) or absf(heading)>10000.:return {}
 if b[o+18]>3 or b[o+19]>2 or b[o+20]>1 or b[o+21]>1:return {}
 return {"pos":pos,"heading":heading,"zone":b.decode_s16(o+16),"state":b[o+18],"mood":b[o+19],"wet":b[o+20],"wave":b[o+21]}
func drop(p):
 if not peers.has(p):return
 referee.drop(peers[p][0])
 places.erase(peers[p][0])
 peers.erase(p)
func race_action(cmd,course=PackedByteArray()):
 if not socket or not joined:return
 var b=PackedByteArray([RACE_COMMAND,cmd])
 b.append_array(course)
 socket.send(0,b,1)
 wire.flush()
func server_step(dt):
 if not host:return
 var now=Time.get_ticks_msec()
 referee.step(now)
 for i in 256:
  var ev=host.service(0)
  if ev[0]==ENetConnection.EVENT_NONE:break
  var p=ev[1]
  if ev[0]==ENetConnection.EVENT_CONNECT:
   peers[p]=[0,now+6500,now,0]
  elif ev[0]==ENetConnection.EVENT_DISCONNECT:drop(p)
  elif ev[0]==ENetConnection.EVENT_RECEIVE:
   var b=p.get_packet()
   if not peers.has(p):continue
   var entry=peers[p]
   if now-entry[2]>1000:entry[3]=0;entry[2]=now
   entry[3]+=1
   if entry[3]>75 or b.size()==0 or b.size()>WIDTH+1:
    drop(p);p.peer_disconnect_now();continue
   if b[0]==HELLO and entry[0]==0:
    var num=1
    while places.has(num):num+=1
    if b.size()!=7 or b.slice(1).get_string_from_ascii()!=invite or num>CAP:
     p.send(0,PackedByteArray([REFUSE,1 if num>CAP else 0]),1)
     drop(p)
     p.peer_disconnect_later()
     continue
    entry[0]=num
    places[num]=PackedByteArray()
    p.send(0,PackedByteArray([WELCOME,num]),1)
    if referee.state!=Race.IDLE:referee.dirty=true
   elif b[0]==RACE_COMMAND and entry[0]>0 and b.size()>=2 and b.size()<=2+Race.LIMIT:
    if b[1]==Race.OPEN or b.size()==2:
     referee.act(entry[0],b[1],b.slice(2),now)
   elif b[0]==STATE and entry[0]>0 and b.size()==WIDTH+1:
    var v=decode(b,1)
    if not v.is_empty():
     entry[1]=now+12500
     places[entry[0]]=b.slice(1)
     referee.observe(entry[0],v)
   elif b[0]==BYE:
    drop(p);p.peer_disconnect_later()
  else:break
 for p in peers.keys():
  if now>peers[p][1]:drop(p);p.peer_disconnect_now()
 if referee.dirty or (referee.state==Race.RUN and now>=next_clock):
  var info=referee.packet(RACE_FRAME)
  for p in peers:
   if peers[p][0]>0:p.send(0,info,1)
  referee.dirty=false
  next_clock=now+125
 tick+=dt
 if tick>=STEP:
  tick=fmod(tick,STEP)
  var frame=PackedByteArray([FRAME,places.size()])
  for k in places:
   if places[k].size()==WIDTH:
    frame.append(k);frame.append_array(places[k])
  for p in peers:
   if peers[p][0]>0:p.send(1,frame,0)
 host.flush()
func client_step(dt):
 if not wire:return
 var now=Time.get_ticks_msec()
 for i in 128:
  var ev=wire.service(0)
  if ev[0]==ENetConnection.EVENT_NONE:break
  if ev[0]==ENetConnection.EVENT_CONNECT:
   var hello=PackedByteArray([HELLO])
   hello.append_array(pending.to_ascii_buffer())
   socket.send(0,hello,1)
   pending=""
  elif ev[0]==ENetConnection.EVENT_RECEIVE:
   var b=ev[1].get_packet()
   if b.size()<2:continue
   if b[0]==WELCOME and b[1]>=1 and b[1]<=CAP:
    joined=b[1]
    deadline=now+12500
    message="已加入同游"
    changed=true
   elif b[0]==REFUSE:
    leave("房间已满" if b[1] else "房间码不对")
    return
   elif b[0]==RACE_FRAME and joined>0:
    race.read_packet(b)
   elif b[0]==FRAME and joined>0 and b[1]<=CAP and (b.size()-2)%(WIDTH+1)==0 and b.size()<=2+CAP*(WIDTH+1):
    var latest={}
    for j in range(2,b.size(),WIDTH+1):
     if b[j]==joined or b[j]<1 or b[j]>CAP:continue
     var actor=decode(b,j+1)
     if actor.size():latest[int(b[j])]=actor
    deadline=now+12500
    members=b[1]
    incoming=latest
    updates+=1
    changed=true
  else:
   leave("房间连接已断开")
   return
 if now>deadline:
  leave("连接超时，检查地址和同一网络")
  return
 send_tick+=dt
 if joined>0 and send_tick>=STEP and not location.is_empty():
  send_tick=fmod(send_tick,STEP)
  var msg=PackedByteArray([STATE])
  msg.append_array(encode(location))
  socket.send(1,msg,0)
 wire.flush()
