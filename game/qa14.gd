extends RefCounted
const Race=preload("res://race14.gd")
const Party=preload("res://party11.gd")
const Mods=preload("res://community14.gd")
func check(g,errors):
 var local=["192.168.1.12","26.0.0.8","127.0.0.1"]
 if Party.choose_address(local,"26.0.0.8")!="26.0.0.8":errors.append("virtual address")
 if Party.choose_address(local,"26.0.0.9")!="":errors.append("unassigned address")
 if Party.choose_address(local,"")!=local[0] or Party.choose_address(["26.0.0.8"],"")!="":errors.append("auto address")
 var m=Mods.new()
 for bad in [null,[],{"type":"race","title":"x","route":[0,1]},{"type":"race","title":"x","route":["林荫道","林荫道"]},{"type":"letter","title":"x","lines":["a\nb"]},{"type":"letter","title":"x","lines":["hi"],"script":"no"}]:
  if m.add(bad):errors.append("invalid mod")
 var bad_packet=Race.new()
 if bad_packet.read_packet(PackedByteArray([93,2,255])):errors.append("malformed packet")
 var originals=g.mods.courses
 var previous=g.mods.choice
 g.mods.courses=[{"title":"test a","route":PackedByteArray([2,3,4,5])},{"title":"test b","route":PackedByteArray([0,1,2,1,0])},{"title":"test c","route":PackedByteArray([5,6])}]
 g.story9.roam(true)
 for i in 3:
  g.mods.choice=i
  g.wings4.test_key(KEY_F4)
  var s=g.race.solo
  if s.state!=Race.WAIT or not g.race.frozen():
   errors.append("F4 open")
   break
  var start=g.player
  g.wings4.test_key(KEY_5)
  if g.player!=start:errors.append("warp during race")
  g.wings4.test_key(KEY_F4)
  if s.state!=Race.RUN or not g.race.frozen():errors.append("F4 start")
  s.start_ms-=3100
  for j in range(1,s.track.size()):
   var target=Race.POINTS[s.track[j]]
   var d=target-Vector2(g.player.x,g.player.y)
   g.drift(Vector3(d.x,d.y,0.))
   g.update_view()
   g.race.step()
   if s.progress.get(1)!=j+1:errors.append(["checkpoint",i,j,target,g.player])
  if s.state!=Race.DONE or s.order!=[1]:errors.append("finish")
  g.wings4.test_key(KEY_F4)
  if g.race.entered or s.state!=Race.IDLE:errors.append("race exit")
 g.mods.courses=originals
 g.mods.choice=previous
 print("RACE14 walk: two sample courses + north link / keyboard / invalid mods / address selection")

func screenshots(g):
 var tree=g.get_tree()
 var path=OS.get_environment("GAODI_TEST_DIR")
 if path.is_empty():
  tree.quit(2)
  return
 g.story9.title()
 for name in ["menu","ready","run","finish"]:
  if name=="ready":
   g.story9.roam(true)
   g.race.press(false)
  if name=="run":
   g.race.press(false)
   g.race.solo.start_ms-=3200
   g.race.step()
  if name=="finish":
   var course=g.race.solo.track
   for i in range(1,course.size()):
    var p=Race.POINTS[course[i]]
    g.warp(Vector3(p.x,p.y,0),0.,0.)
    g.race.step()
   if g.race.solo.state!=Race.DONE:
    tree.quit(3)
    return
  for j in 7:
   g.hud.queue_redraw()
   await tree.process_frame
  await RenderingServer.frame_post_draw
  var pic=g.get_viewport().get_texture().get_image()
  var code=pic.save_png(path.path_join(name+".png"))
  if code!=OK:
   tree.quit(4)
   return
  print("VIEW14 ",name," ",pic.get_size())
 tree.quit()

# Two complete headless game instances on a local ephemeral port.
func dual(g):
 var tree=g.get_tree()
 var net=g.party.net
 var dir=OS.get_environment("GAODI_TEST_DIR")
 var first="--first" in OS.get_cmdline_user_args()
 var until=Time.get_ticks_msec()+52000
 if dir.is_empty() or not DirAccess.dir_exists_absolute(dir):
  tree.quit(2)
  return
 var file=dir.path_join("race-port.txt")
 g.story9.roam(true)
 if first:
  if not net.serve("127.0.0.1","334411",0) or not net.join("127.0.0.1","334411",net.host.get_local_port()):
   tree.quit(3)
   return
  while not net.joined and Time.get_ticks_msec()<until:await tree.process_frame
  var out=FileAccess.open(file,FileAccess.WRITE)
  out.store_string(str(net.host.get_local_port()))
  out.close()
 else:
  while not FileAccess.file_exists(file) and Time.get_ticks_msec()<until:await tree.process_frame
  var port=int(FileAccess.get_file_as_string(file))
  if port<=0 or not net.join("127.0.0.1","334411",port):
   tree.quit(4)
   return
 var current=0
 var at=0
 var s=net.race
 while Time.get_ticks_msec()<until:
  await tree.process_frame
  g.race.step()
  if current==0 and net.members==2 and g.party.people.size()==1:
   if first:
    g.mods.courses=[{"title":"test","route":PackedByteArray([2,3,4,5])}]
    g.mods.choice=0
    g.race.press(false)
   current=1
  elif current==1 and s.state==Race.WAIT:
   if first:
    if s.progress.size()<2:continue
    g.race.press(false)
   else:g.race.press(false)
   current=2
  elif current==2 and s.state==Race.RUN and s.clock_ms>=0:
   var n=s.progress.get(net.joined,-1)
   if n>at and n<s.track.size() and n>0:
    var dp=Race.POINTS[s.track[n]]-Vector2(g.player.x,g.player.y)
    g.drift(Vector3(dp.x,dp.y,0))
    g.update_view()
    at=n
  elif current==2 and s.state==Race.DONE and s.order.size()==2:
   print("DUO14 PASS ",net.joined," ",s.order," ",s.times," steps ",at)
   if first:
    for i in 24:await tree.process_frame
   g.party.disconnect_room()
   tree.quit(0 if at==3 else 5)
   return
 printerr("DUO14 timeout ",current," ",net.members," ",s.state," ",s.progress)
 g.party.disconnect_room()
 tree.quit(6)
