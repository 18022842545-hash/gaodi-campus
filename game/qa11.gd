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
 await snap(0)
 check(g.story9.actions()[3][0]=="ride" and g.story9.selected==3,"patrol selected")
 g.story9.key(KEY_ENTER)
 check(a.active and g.mode=="ride11" and a.stalls.size()==6,"entry")
 check(not a.take(),"early")
 for i in 58:a.tick(1./30,0.,0.,false,false)
 check(a.screen>0. and a.film_id==0 and a.distance>12. and a.target!=null,"alarm")
 await snap(1)
 check(not a.take() and a.caught==previous,"distance")
 for i in 48:a.tick(1./30,1.,0.,true,false)
 await snap(2)
 for i in 100:
  a.tick(1./30,1.,0.,true,false)
  if a.distance<3.25:break
 check(a.target!=null and a.target.flee,"guard spotted")
 check(a.distance<3.7,"arrive")
 await snap(3)
 a.key(KEY_SPACE)
 check(a.caught==previous+1 and a.gain==1 and a.written,"reward")
 a.take()
 check(a.caught==previous+1,"repeat")
 for i in 18:a.tick(1./30,0.,0.,false,false)
 await snap(4)
 a.key(KEY_ESCAPE)
 var t=a.clock
 for i in 60:a.tick(.033,1.,1.,false,false)
 check(a.paused and t==a.clock,"pause")
 await snap(5)
 a.key(KEY_ENTER)
 a.key(KEY_R)
 for i in 144:a.tick(1./30,0.,.04,false,false)
 check(a.target!=null and a.target.id==1,"second alarm")
 if a.target!=null:
  a.pos=a.target.at-Vector2(0,3)
  a.paint(0.)
  a.key(KEY_E)
 check(a.caught==previous+2 and a.gain==2 and a.written,"second reward")
 a.key(KEY_R)
 a.key(KEY_T)
 a.key(KEY_F9)
 for i in 131:a.tick(1./30,0.,0.,false,false)
 await snap(6)
 a.key(KEY_F9)
 a.key(KEY_C)
 a.rearview=true
 a.paint(.02)
 await snap(7)
 for i in 1070:a.tick(1./30,0.,0.,false,false)
 check(a.caught==previous+2,"no free reward")
 await routes()
 check(not a.can_go(Vector2(-28,-96)) and not a.can_go(Vector2(120,0)) and not a.can_go(a.stalls[2][2]),"obstacles")
 a.key(KEY_F5)
 check(not a.active and g.mode=="walk","return")
 print("PATROL11 ",count," checks ",errors)
 g.get_tree().quit(0 if errors.is_empty() else 3)

func routes():
 a.rearview=false
 for k in 6:
  for v in a.suspects:v.body.sk.queue_free()
  a.suspects.clear()
  a.summon(k)
  var agent=a.suspects[0]
  var prev=a.caught
  var missed=a.escape
  a.pos=agent.at+Vector2(0,-42)
  for i in 38:a.update_person(agent,1./15.)
  check(agent.pickup and not agent.flee,"far away "+str(k))
  a.pos=agent.at+Vector2(0,-4)
  a.update_person(agent,.06)
  check(agent.flee,"sees guard "+str(k))
  var invalid=[]
  a.screen=0.
  a.feed.render_target_update_mode=SubViewport.UPDATE_DISABLED
  for j in 1420:
   a.update_person(agent,1./15.)
   var p=agent.at
   var q=Vector3(p.x,p.y,g.ground.height(p.x,p.y))
   if g.surface(q,q)<-.005 and invalid.size()<4:invalid.append(p)
   if agent.done:break
   if k<2 and agent.remaining<13.8 and agent.remaining>13.42:
    a.toast_time=0.
    a.pos=agent.at+Vector2(6 if k==0 else -7,-1.)
    a.heading=-PI*.5 if k==0 else PI*.5
    a.paint(0.)
    a.choose()
    await snap(10+k)
  a.choose()
  if k==1:
   a.paint(0.)
   await snap(12)
  check(agent.reached and a.target==null and a.escape==missed+1 and a.caught==prev and not a.take(),"escaped "+str(k))
  print("ROUTE11 ",k," ",agent.school," door ",agent.at," bad ",invalid)
  check(invalid.is_empty(),"path "+str(k))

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
