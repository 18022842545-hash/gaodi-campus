extends RefCounted
func key(g,k,shift=false):
 var e=InputEventKey.new()
 e.keycode=k
 e.physical_keycode=k
 e.pressed=true
 e.shift_pressed=shift
 g._input(e)
func verify_library(g,p):
 var b=g.library
 var crowd=g.crowd
 g.travel(0)
 g.warp(Vector3(-28.,8.27,.722),0.,0.)
 var forward=InputEventKey.new()
 forward.keycode=KEY_W
 forward.physical_keycode=KEY_W
 forward.pressed=true
 Input.parse_input_event(forward)
 Input.flush_buffered_events()
 g._process(.11)
 forward=forward.duplicate()
 forward.pressed=false
 Input.parse_input_event(forward)
 Input.flush_buffered_events()
 if not b.enabled:p.append("walk in through main door")
 key(g,KEY_X)
 g.travel(0)
 if b.enabled or not crowd.enabled or crowd.walkers.size()<50:p.append("crowd setup")
 g.warp(Vector3(-28,1,0),0.,0.)
 g.drift(Vector3(0,7.46,0))
 g.update_view()
 if g.outer!=0 or absf(g.player.z-.722)>.05:p.append(["library staircase",g.player])
 key(g,KEY_E)
 if not b.enabled or not b.hall.visible:p.append("library access")
 g.drift(Vector3(0,9.,0))
 g.update_view()
 if g.player.y<.88:p.append("entrance aisle")
 key(g,KEY_N)
 if crowd.generation<1 or b.readers.get_child_count()!=10:p.append("refresh")
 key(g,KEY_N,true)
 if crowd.enabled:p.append("disable")
 key(g,KEY_N,true)
 if not crowd.enabled:p.append("restore")
 var count=0
 for j in b.plan.seats.size():
  if b.occupied_now(j):continue
  var s=b.plan.seats[j]
  g.player=Vector3(s[0]-432,s[1]+.69*s[2],1480)
  g.update_view()
  var prev=g.player
  if g.surface(prev,prev)<1480. or b.nearest!=j:p.append(["aisle",j])
  key(g,KEY_Q)
  if not g.sitting or b.onseat!=j:p.append(["sit5",j])
  key(g,KEY_Q)
  if g.sitting or g.player!=prev:p.append(["stand5",j])
  count+=1
 for r in b.plan.racks:
  g.player=Vector3(r[0]-432,r[1]-1.02,1480)
  g.update_view()
  key(g,KEY_R)
  if g.mode!="book5" or b.chosen!=int(r[2]):p.append(["read5",r])
  for j in range(1,b.shelf.PAGES):
   key(g,KEY_RIGHT)
   if b.page!=j:p.append(["turn",j])
  for j in b.shelf.PAGES-1:key(g,KEY_LEFT)
  key(g,KEY_ESCAPE)
  if g.mode!="walk" or b.page!=0:p.append("close")
 key(g,KEY_F)
 if b.enabled or not g.wings4.active:p.append("stack transfer")
 key(g,KEY_F)
 if not b.enabled:p.append("stack return")
 key(g,KEY_X)
 if b.enabled or g.zone>=0:p.append("library exit")
 key(g,KEY_I)
 if not b.enabled:p.append("shortcut I")
 var seats_checked=0
 for rid in g.rooms.size():
  var r=g.rooms[rid]
  g.warp(Vector3(r[1]+8.95,r[2]+7.63,r[3]),-110.,-8.)
  if g.inside!=rid or g.class5.chair_keys.size()<5:p.append(["pupil allocation",rid])
  else:
   var s0=g.class5.chair_keys[0]
   g.player=s0
   g.sitting=true
   g.update_view()
   for pos in g.class5.chair_keys:
    if pos.distance_to(s0)<.32:p.append(["occupied desk",rid])
   seats_checked+=1
 g.travel(0)
 print("QA5 classrooms ",seats_checked," free player seats")
 print("QA LIB5  ",count," seats, 6 shelves x 4 pages, 10 readers, ",crowd.walkers.size()," students, N/Shift+N/I/E/Q/R/F/X")
func pose(g,v):
 g.player=Vector3(-432+v[0],v[1],1480)
 g.pitch=deg_to_rad(v[3])
 g.yaw=deg_to_rad(v[2])
 g.update_view()
func run(g):
 var dir=OS.get_environment("GAODI_TEST_DIR")
 var tree=g.get_tree()
 var b=g.library
 if "--film5" in OS.get_cmdline_user_args():
  await film(g)
  return
 var poses=[[0.,-8.,0.,1.6],[-2.07,-6.86,-28.,-3.6],[-6.71,-7.24,-39.,-5.],[-8.67,-1.86,-38.,-8.],[-6.61,-3.75,71.,-6.],[-1.2,2.477,15.,1.],[-10.95,-2.5,0.,-6.],[5.66,2.7,139.,-3.],[0.,-2.48,158.,-4.]]
 for i in 29:
  g.mode="walk"
  g.shown=i in [8,9,18]
  g.set_sun(0)
  match i:
   0:g.travel(0)
   1:g.warp(Vector3(-21,-21,0.),-12,11)
   2:g.travel(4)
   3:g.travel(2)
   4:g.warp(Vector3(-21,-39,0.),-7,11);g.set_sun(2)
   5:g.warp(Vector3(-27,-9,0.),-20,4)
   6:g.warp(Vector3(-28,1.,0.),0,17)
   7:g.warp(Vector3(-33,-28.6,0.),87.,0.)
   8:g.visit(0,true)
   9,10,11,12,13,14,15,16,17:pose(g,poses[i-9])
   18:pose(g,[-9.69,-6.51,0.,0.]);b.sit()
   19:b.open_book()
   20:g.visit(0,true);g.set_sun(2);pose(g,poses[2])
   21:g.warp(Vector3(-23.8,-31.5,0),-24,-2.5)
   22:g.travel(0);g.open_panel("pause")
   23:g.travel(4);g.set_sun(1)
   24:g.warp(Vector3(115.28,60.8,0.),-118.,-7.)
   25:g.warp(Vector3(107.72,54.,0.),56.,-6.)
   26:g.warp(Vector3(110,64,3.9),91.,.1)
   27:g.visit(0,true);pose(g,[-7.38,-6.43,-69.,-11.])
   28:g.warp(Vector3(-28.,-22.,0.),0.,8.);g.set_sun(1)
  g.faded=0.
  g.update_view()
  g.hud.queue_redraw()
  for u in (20 if i in [0,2,8] else 8):await tree.process_frame
  await RenderingServer.frame_post_draw
  var img=g.get_viewport().get_texture().get_image()
  var status=img.save_png(dir.path_join("v%02d.png"%i))
  print("CAP5 ",i," ",status," ",g.player," ",g.mode)
 tree.quit()


func film(g):
 var tree=g.get_tree()
 g.mode="walk"
 g.shown=false
 g.faded=0.
 g.crowd.time=0.
 g.travel(0)
 g.rig.fov=53.
 for i in 12:await tree.process_frame
 for i in 1440:
  var t=i/30.
  var s=0.
  if i==0:print("MOVIESTART ",Engine.get_frames_drawn())
  if i<135:
   s=t/4.5
   g.warp(Vector3(-27.-4.5*s,-35.+6.7*s,0.),-.8+6.5*s,12.-4.*s)
  elif i<270:
   s=(t-4.5)/4.5
   g.warp(Vector3(-35.+4.*s,-25.+3.*s,0.),32.-14.*s,1.5+6.*s)
  elif i<360:
   s=(t-9.)/3.
   g.warp(Vector3(-30.,-9.+6.2*s,0.),-25.+31.*s,4.+8.*s)
  elif i<495:
   if i==360:g.visit(0,true)
   s=(t-12.)/4.5
   pose(g,[0.,-8.+6.35*s,-2.+5.*s,1.-2.*s])
  elif i<630:
   s=(t-16.5)/4.5
   pose(g,[-6.80+.97*s,-4.09+.95*s,69.+39.*s,-4.-5.*s])
  elif i<720:
   s=(t-21.)/3.
   pose(g,[-1.87+2.51*s,2.11+.78*s,20.-27.*s,4.+2.*s])
  elif i<855:
   s=(t-24.)/4.5
   pose(g,[-6.94,-7.1+3.89*s,-41.-35.*s,-6.-3.*s])
  elif i<945:
   s=(t-28.5)/3.
   if i==855:
    pose(g,[-9.69,-6.51,0.,0.])
    g.library.sit()
   g.pitch=lerpf(-.13,-.59,smoothstep(0.,1.,s))
  elif i<1080:
   if i==945:g.library.open_book()
  elif i<1215:
   if i==1080:g.mode="walk"
   s=(t-36.)/4.5
   g.warp(Vector3(115.3,60.78-1.63*s,0.),-119.+24.*s,-7.+2.*s)
  elif i<1320:
   if i==1215:g.set_sun(1)
   s=(t-40.5)/3.5
   g.warp(Vector3(31.5,-41.6+4.25*s,0.),53.+17.*s,3.)
  else:
   if i==1320:g.set_sun(2)
   s=(t-44.)/4.
   g.warp(Vector3(-23.1-6.*s,-29.-12.8*s,2.+10.8*s),-7.+8.*s,10.-15.*s)
  g.faded=0.
  g.hud.queue_redraw()
  await tree.process_frame
 print("MOVIEEND ",Engine.get_frames_drawn())
 for k in 3:await tree.process_frame
 tree.quit()
