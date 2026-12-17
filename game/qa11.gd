extends RefCounted
var g
var a
var errors=[]
var count=0
func snap(id):
 if DisplayServer.get_name()=="headless":
  await g.get_tree().process_frame
  return
 for j in 7:await g.get_tree().process_frame
 await RenderingServer.frame_post_draw
 var image=g.get_viewport().get_texture().get_image()
 var result=image.save_png(OS.get_environment("GAODI_TEST_DIR").path_join("quest%02d.png"%id))
 if result!=OK:errors.append("screenshot")
 print("CAP ",id," at ",a.pos," range ",a.distance," caught ",a.caught)
func check(ok,msg):
 count+=1
 if not ok:errors.append(msg)
const B=preload("res://boundary17.gd")
func run(main):
 g=main
 a=g.patrol
 var previous=a.caught
 if "--wallet11" in OS.get_cmdline_user_args():
  var ok=previous>=2 and a.record>=2
  print("WALLET11 ",previous," ",a.record," ",ok)
  g.get_tree().quit(0 if ok else 3)
  return
 g.story9.title()
 check(g.story9.actions()[3][0]=="ride" and g.story9.selected==3,"patrol selected")
 g.story9.key(KEY_ENTER)
 check(a.active and g.mode=="ride11" and a.stalls.size()==9,"entry")
 check(not a.take(),"early")
 check(a.screen>0. and a.film_id==0 and a.suspects[0].known,"gate alarm")
 a.key(KEY_M)
 check(a.zoom,"zoom")
 a.key(KEY_M)
 a.key(KEY_ESCAPE)
 var start=a.clock
 a.tick(.1,1.,1.,false,false)
 check(a.paused and start==a.clock,"pause")
 a.key(KEY_ENTER)
 a.key(KEY_R)
 a.key(KEY_T)
 a.key(KEY_F9)
 a.key(KEY_F9)
 check(not a.can_go(Vector2(-28,-96)),"garden")
 var ids=[952167389,691208264,691208271]
 var gate_count=0
 for s in a.SPOTS:
  if not s.gate:continue
  gate_count+=1
  var gap=B.v(s.base).distance_to(B.v(s.crossing))
  check(gate_count<=3 and int(s.road_id)==ids[gate_count-1] and gap<=5.,"gate must match crossing "+str(s.id))
  print("GATE17 ",s.id," ",int(s.road_id)," gap ",gap)
 check(gate_count==3 and a.SPOTS.filter(func(s):return s.cut>=0).size()==2,"only three gates")
 check(not g.boundary17.solid(Vector2(167.7,166.)) and g.surface(Vector3(174,169,0),Vector3(174,167,0))<0.,"old gate removed")
 var road=g.boundary17.data.north_road
 var bad_road=[]
 var steepest=0.
 for lane in [-2.4,0.,2.4]:
  var last=0.
  for j in 606:
   var y=41.02+j*.2
   var x=preload("res://north_road17.gd").centerline(road,y)+lane
   var h=g.ground.height(x,y)
   a.pos=Vector2(x,y-.2)
   if not a.can_go(Vector2(x,y)) and bad_road.size()<4:bad_road.append(Vector2(x,y))
   steepest=maxf(steepest,absf(h-last)/.2)
   last=h
 print("NORTH17 grade ",steepest," blocked ",bad_road)
 check(bad_road.is_empty() and steepest<.075,"north road")
 a.pos=a.ORIGIN
 for i in 9:
  for j in 9:
   var allowed=i!=j and i!=8 and j!=8 and a.stalls[i][2].distance_to(a.stalls[j][2])<=324.
   check(a.SPOTS[i].pairs.has(float(j))==allowed,"pair table "+str(i)+" "+str(j))
 var hit=0
 for i in 2100:
  if a.draw_id((i+.5)/2100.,range(9))==8:hit+=1
 check(hit==500,"tower distribution")
 print("WEIGHT17 ",hit,"/2100")
 var near=g.boundary17
 var tower=B.v(near.data.tower)
 check(near.solid(tower),"tower base")
 for i in 11:
  for x in [-3.78,0.,3.78]:
   var q=tower+Vector2(x,.65*i)
   check(near.solid(q) and not a.can_go(q),"no gap behind tower")
 check(near.fence.ports.any(func(p):return p.distance_to(a.stalls[8][2])<.005),"tower slot")
 for k in [1,2,3,4,5,6,7,8]:
  var p=B.v(a.SPOTS[k].base)
  var n=a.stalls[k][6]
  var q=B.xyz(p+n)
  q=Vector3(q.x,-q.z,0)
  check(g.surface(q,Vector3(p.x-n.x,p.y-n.y,0))<-.01 and not a.can_go(p+n),"closed edge "+str(k))
 check(g.location17("西区楼")=="明师苑" and g.location17("西北楼")=="厚德园" and g.location17("兰蕙苑")=="兰蕙苑","map names")
 var saved_pos=a.pos
 a.pos=near.south.origin+Vector2(2.,3.)
 near.south.animate()
 check(not near.south.rail.visible,"automatic gate retraction")
 a.pos=saved_pos
 var centre=near.south.origin
 check(centre.distance_to(Vector2(-23.72,-168.59))<.01,"south alignment")
 for offset in [-12.54,-6.,0.,6.,12.54,-12.56,12.56,-15.,15.]:
  var point=Vector3(centre.x+offset,-168.6,0.)
  check((g.surface(point,Vector3(point.x,-168.45,0.))>=-.01)==(absf(offset)<12.55),"south width "+str(offset))
 check(g.surface(Vector3(-28,-169,0),Vector3(-28,-168,0))>=-.01,"south on foot")
 check(g.surface(Vector3(-448,40,0),Vector3(-446,40,0))<-.01,"west intact")
 var fence=near.fence
 check(fence.ports.size()==6 and fence.pieces>12000,"fence openings")
 var failures=[]
 for bay in fence.bays:
  for u in [0.,.25,.5,.75,1.]:
   var q=bay[0].lerp(bay[1],u)
   var pt=Vector3(q.x,q.y,0.)
   if (g.surface(pt,pt)>-.01 or a.can_go(q)) and failures.size()<5:failures.append(q)
 print("BARRIER17 ",fence.bays.size()*5," samples unblocked ",failures)
 check(failures.is_empty(),"fence collision")
 for k in 9:
  await verify_site(k)
 a.reset_group()
 check(not a.take(),"ordinary pedestrians")
 for k in [0,5]:
  a.reset_group()
  a.pos=a.ORIGIN
  a.summon(k,0)
  var b=a.suspects[0]
  b.s=b.merge_at+.11
  a.update_person(b,0.)
  check(not a.take(),"too far")
  a.pos=b.at-a.stalls[k][6]*2.67
  a.update_person(b,.08)
  check(b.flee,"flee")
  a.key(KEY_SPACE if k==0 else KEY_E)
  check(b.done and a.written and not a.take(),"one catch only")
 check(a.caught==previous+2 and a.gain==2,"reward")
 var state=JSON.parse_string(FileAccess.get_file_as_string(a.ledger.path_join("patrol11_%d.json"%(a.caught%2))))
 check(state.has("best17") and not state.has("best") and state.best17==a.record and state.meals==a.caught and state.yuan==2*a.caught,"ledger")
 var saved=[a.caught,a.record,a.ledger]
 var tmp=a.ledger.path_join("old_rules")
 DirAccess.make_dir_recursive_absolute(tmp)
 var f=FileAccess.open(tmp.path_join("patrol11_0.json"),FileAccess.WRITE)
 f.store_string(JSON.stringify({"count":33,"yuan":66,"meals":33,"best":29}))
 f.close()
 a.ledger=tmp
 a.load_wallet()
 check(a.caught==33 and a.record==0,"legacy record ignored")
 a.caught=saved[0];a.record=saved[1];a.ledger=saved[2]
 a.key(KEY_F5)
 check(not a.active and g.mode=="walk","return")
 print("PATROL11 ",count," checks ",errors)
 g.get_tree().quit(0 if errors.is_empty() else 3)
func verify_site(k):
 var info=a.SPOTS[k]
 var st=a.stalls[k]
 a.reset_group()
 a.pos=a.ORIGIN
 var bad=[]
 var samples=0
 var max_step=0.
 for i in range(1,info.drive.size()):
  var end=B.v(info.drive[i])
  while a.pos.distance_to(end)>.0001:
   var q=a.pos.move_toward(end,.16)
   if not a.can_go(q) and bad.size()<3:bad.append(q)
   max_step=maxf(max_step,absf(a.world(q).y-a.world(a.pos).y))
   a.pos=q
   samples+=1
 check(bad.is_empty() and a.pos.distance_to(st[2])<=6.5 and max_step<.24,"bike "+str(k))
 var approach=B.v(info.at)-st[6]*2.72
 var last_good=a.pos
 var reachable=false
 var min_d=100.
 while a.pos.distance_to(approach)>.01:
  var q=a.pos.move_toward(approach,.12)
  if not a.can_go(q):break
  a.pos=q
  min_d=minf(min_d,a.pos.distance_to(B.v(info.at)))
  if min_d<=3.35 and a.sight(a.pos,B.v(info.at)):
   reachable=true
   break
 check(reachable,"reach 3.7m "+str(k))
 print("APPROACH17 ",k," ",min_d," ",a.pos)
 a.pos=last_good
 print("BIKE17 ",k," samples ",samples," delta ",max_step," at ",a.pos," bad ",bad)
 a.pos=a.ORIGIN
 var prior=a.caught
 for v in info.paths.size():
  a.reset_group()
  a.pos=a.ORIGIN
  a.summon(k,v,3)
  var b=a.suspects[0]
  check(b.known==info.gate and (a.screen>0.)==info.gate and b.merge_at>=6.,"alarm "+str(k))
  if k==8:
   check(a.suspects.size()==3,"tower group")
   for actor in a.suspects:
    var clear=true
    for j in 30:
     var spot=actor.waiting.lerp(actor.route[0],j/29.)
     if g.boundary17.solid(spot) or not a.cell(spot):clear=false
    check(clear,"tower queue")
  else:
   a.allow_pair=true
   for z in 18:
    var j=a.roll()
    check(j<0 or a.stalls[j][2].distance_to(st[2])<=324.,"paired alarm")
  if k==8:
   a.surroundings()
   check(a.roll()==-1 and a.suspects[1].merge_at>b.merge_at+3.,"tower stagger")
  if not info.gate and v==0:
   var port_distance=INF
   for opening in g.boundary17.fence.ports:port_distance=minf(port_distance,opening.distance_to(st[2]))
   check(port_distance<.005,"bar alignment")
   test_passage(b,st)
  var first=b.at
  b.s=b.merge_at-.55
  a.update_person(b,0.)
  check(first.distance_to(b.at)>1.5 and not b.pickup and b.parcel.visible,"approach")
  b.s=b.merge_at
  a.update_person(b,0.)
  check(b.grip>=0. and b.grip<.015 and (info.gate or absf(b.parcel.global_position.y-1.37)<.01),"handle "+str(k))
  a.pos=b.at-st[6]*6.
  a.heading=atan2(-st[6].x,-st[6].y)
  a.update_person(b,0.)
  check(info.gate or not b.known,"facing away")
  a.heading=atan2(st[6].x,st[6].y)
  a.update_person(b,.12)
  check(b.known and b.pickup and b.flee,"resolve and pursue "+str(k))
  a.update_person(b,1.22)
  check(b.velocity>4.99,"accelerate")
  var missed=a.escape
  var invalid=[]
  var loops=0
  while not b.done and loops<3400:
   a.update_person(b,.045)
   loops+=1
   var p=b.at
   var pt=Vector3(p.x,p.y,g.ground.height(p.x,p.y))
   if (g.surface(pt,pt)<-.005 or g.boundary17.solid(p)) and invalid.size()<3:invalid.append(p)
   for hoop in g.boundary17.data.hoops:
    if B.v(hoop).distance_squared_to(p)<.66 and invalid.size()<3:invalid.append(p)
  check(b.reached and a.escape==missed+1 and a.caught==prior and not a.take(),"escape")
  check(invalid.is_empty(),"path "+str(k)+" "+b.school)
  print("ROUTE17 ",k," ",b.school," ",b.door," grip ",b.grip," invalid ",invalid)
 await g.get_tree().process_frame

func duo(main):
 g=main
 a=g.patrol
 var server="--first" in OS.get_cmdline_user_args()
 var net=g.party.net
 var tree=g.get_tree()
 var dir=OS.get_environment("GAODI_TEST_DIR")
 g.story9.title()
 g.story9.choose("friends")
 if server:
  if not net.serve("127.0.0.1","123456",0):
   tree.quit(3)
   return
  var out=FileAccess.open(dir.path_join("listen.txt"),FileAccess.WRITE)
  out.store_string(str(net.host.get_local_port()))
  out.close()
 var end=Time.get_ticks_msec()+36000
 while not FileAccess.file_exists(dir.path_join("listen.txt")) and Time.get_ticks_msec()<end:await tree.process_frame
 var port=int(FileAccess.get_file_as_string(dir.path_join("listen.txt")))
 if port<=0 or not net.join("127.0.0.1","123456",port):
  tree.quit(3)
  return
 g.warp(Vector3(-28,-69 if server else -63,0),0 if server else 180.,-4.)
 while Time.get_ticks_msec()<end and g.party.people.size()!=1:await tree.process_frame
 if g.party.people.size()!=1:
  print("DUO missing ",net.message)
  tree.quit(3)
  return
 await snap(30 if server else 31)
 g.party.hide_room()
 g.party.wave=3.
 var friend=g.party.people.values()[0]
 var old=friend.root.position
 var seen=false
 var moved=false
 for j in 52:
  if j<24:
   g.player.y+=.049 if server else -.049
   g.update_view()
  if net.incoming.size()==1 and net.incoming.values()[0].wave:seen=true
  if is_instance_valid(friend.root) and friend.root.position.distance_to(old)>.28:moved=true
  if j==24:await snap(32 if server else 33)
  await tree.process_frame
 check(moved and seen and net.updates>=10,"peer motion or wave")
 print("DUO11 ",server," moved ",moved," wave ",seen," updates ",net.updates," ",errors)
 g.party.disconnect_room()
 tree.quit(0 if errors.is_empty() else 4)


# Use the same bind positions and bone transforms as the GPU, in the frame of
# the bars. The entire 36 mm plane is forbidden outside the central opening.
func arm_cloud(actor,start_bone):
 var ar=actor.model.mesh.surface_get_arrays(0)
 var vertices=ar[Mesh.ARRAY_VERTEX]
 var bones=ar[Mesh.ARRAY_BONES]
 var weights=ar[Mesh.ARRAY_WEIGHTS]
 var rows=[]
 var side_bones=[start_bone,start_bone+1,start_bone+2,16 if start_bone==10 else 17]
 for j in vertices.size():
  var k=4*j
  if bones[k] not in side_bones:continue
  var row=[vertices[j]]
  for l in 4:
   if weights[k+l]>.0001:row.append([bones[k+l],weights[k+l]])
  rows.append(row)
 return rows
func inspect_arm(sk,rows,base):
 var poses=[]
 for k in 18:poses.append(sk.get_bone_pose(k))
 var rel=base.global_transform.affine_inverse()*sk.global_transform
 var limit=1.
 for row in rows:
  var pos=Vector3.ZERO
  for j in range(1,row.size()):
   var w=row[j]
   pos+=poses[w[0]]*row[0]*w[1]
  var q=rel*pos
  if absf(q.z)<.032:limit=minf(limit,minf(.184-absf(q.x),minf(q.y-.966,2.312-q.y)))
 return limit
func test_passage(b,st):
 var old=a.pos
 a.pos=st[2]-st[6]*2.8
 var first=b.s
 var closest=1.
 var clearance=1.
 var detail=[]
 for level in 2:
  a.pos=st[2]-st[6]*(2.8 if level==0 else 14.)
  b.s=b.merge_at-1.6
  a.update_person(b,0.)
  var courier=arm_cloud(st[4],10)
  var receiver=arm_cloud(b.body,13)
  check(courier.size()>20 and receiver.size()>20,"arm geometry")
  for frame in 61:
   b.s=b.merge_at-1.6+frame*.0475
   a.update_person(b,0.)
   if absf(b.s-b.merge_at)<.023:
    var giver=st[4].sk
    var receiver_sk=b.body.sk
    var one=giver.to_global(B.P.pivot(giver,12,Vector3(-.369,.465,-.033)))
    var two=receiver_sk.to_global(B.P.pivot(receiver_sk,15,Vector3(.369,.465,-.033)))
    check(one.distance_to(two)>.26 and one.distance_to(two)<.28,"separate handle grips")
   var q=st[0].to_local(b.parcel.global_position)
   if absf(q.z)<.16:
    var d=minf(.184-absf(q.x)-.136,q.y-.257-.966)
    if d<0. and d<clearance:print("CLIP17 ",frame," ",q)
    clearance=minf(clearance,d)
   # Full rate at the opening. Check both ends of the animation as well.
   if absf(b.s-b.merge_at)>.66 and frame%5!=0:continue
   var x=inspect_arm(st[4].sk,courier,st[0])
   var y=inspect_arm(b.body.sk,receiver,st[0])
   if minf(x,y)<closest:
    closest=minf(x,y)
    detail=[frame,level,x,y]
 print("CLEAR17 ",b.id," bag ",clearance," arm ",closest," ",detail)
 check(closest>.002 and clearance>.002,"hand or bag crossing bars "+str(b.id))
 a.pos=old
 b.s=first
 b.pickup=false
 b.known=false
 b.flee=false
 b.spotted=0.
 a.update_person(b,0.)
