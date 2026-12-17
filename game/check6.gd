extends RefCounted
func run(g):
 var tree=g.get_tree()
 var dir=OS.get_environment("GAODI_TEST_DIR")
 g.shown=false
 g.mode="walk"
 if "--film6" in OS.get_cmdline_user_args():
  await film(g)
  return
 for j in 22:
  g.shown=j in [15,20]
  match j:
   0,20:g.warp(Vector3(115.35,60.05,3.90),-109.,-6.)
   1:g.warp(Vector3(109.10,58.97,0.),-61.,-7.)
   2:g.warp(Vector3(107.36,55.78,3.9),69.,-6.)
   3:g.warp(Vector3(111.65,62.82,3.9),85.,-1.)
   4:g.warp(Vector3(111.3,63.3,3.9),180.,-3.)
   5:g.warp(Vector3(107.18,63.58,3.9),180.,-5.)
   6:g.toggle_door(10)
   7:g.warp(Vector3(107.37,59.56,3.9),-9.,-7.)
   8:g.visit(0,true)
   9:g.player=Vector3(-438.71,-7.24,1480.);g.yaw=deg_to_rad(39.);g.pitch=-.12
   10:g.player=Vector3(-436.11,-2.38,1480.);g.yaw=deg_to_rad(28.);g.pitch=-.164
   11:g.player=Vector3(-432.,-3.68,1480.);g.yaw=PI;g.pitch=0.
   12,15:g.field6.enter(0)
   13:g.player=Vector3(-509.,3.19,1480.);g.yaw=.047;g.pitch=.159
   14:g.player=Vector3(-514.2,7.87,1480.472);g.yaw=2.548;g.pitch=-.13
   16:g.field6.enter(1)
   17:g.player=Vector3(-565.02,-2.86,1480.);g.yaw=.204;g.pitch=.102
   18:g.player=Vector3(-556.94,5.61,1480.);g.yaw=-2.53;g.pitch=-.12
   19:g.warp(Vector3(131.5,62.98,7.8),-94.,-3.);g.set_sun(2)
   21:g.travel(0)
  g.faded=0.
  g.hint_time=16.
  g.update_view()
  g.hud.queue_redraw()
  for q in (24 if j in [0,8,12,16] else 7):await tree.process_frame
  await RenderingServer.frame_post_draw
  var image=g.get_viewport().get_texture().get_image()
  var status=image.save_png(dir.path_join("s%02d.png"%j))
  print("SHOT6 ",j," ",status," ",g.player)
 tree.quit()
func at(g,x,y,z,angle,tilt):
 g.player=Vector3(x,y,z)
 g.yaw=deg_to_rad(angle)
 g.pitch=deg_to_rad(tilt)
 g.update_view()

func film(g):
 var tree=g.get_tree()
 g.shown=false
 g.crowd.time=0.
 g.mode="walk"
 g.rig.fov=53.
 g.warp(Vector3(109.,62.95,3.9),85,-3)
 for j in 12:await tree.process_frame
 for i in 1440:
  if i==0:print("MOVIESTART ",Engine.get_frames_drawn())
  var t=i/30.
  var s=0.
  if t<4.5:
   s=t/4.5
   at(g,108.79+5.14*s,63.16,3.9,82.+39.*smoothstep(.1,1.,s),-.8-5.*s)
  elif t<10.5:
   s=(t-4.5)/6.
   if i==135:g.opened[11]=true
   g.doors[11].rotation.y=.5*PI*smoothstep(5.29,6.06,t)
   at(g,114.94+.24*s,63.53-4.4*s,3.9,180.+75.*smoothstep(.36,.98,s),-5.7+1.5*s)
  elif t<15.:
   s=(t-10.5)/4.5
   at(g,115.34-.04*s,60.46-1.37*s,3.9,-119.+24.*s,-7.+4.*s)
  elif t<18.:
   s=(t-15.)/3.
   at(g,109.17+.53*s,58.76,3.9,-71.+24.*s,-4.-6.*s)
  elif t<21.:
   s=(t-18.)/3.
   g.warp(Vector3(-34.+4.5*s,-24.+3.*s,0.),22.-16.*s,6.+2.*s)
  elif t<25.5:
   if i==630:g.visit(0,true)
   s=(t-21.)/4.5
   at(g,-432.,-8.+6.34*s,1480.,1.-5.*s,.4-1.*s)
  elif t<30.:
   s=(t-25.5)/4.5
   at(g,-437.92+2.52*s,-2.13+.46*s,1480.,51.-32.*s,-7.-4.*s)
  elif t<33.:
   s=(t-30.)/3.
   at(g,-438.76,-6.9+2.78*s,1480.,-39.-39.*s,-5.-4.*s)
  elif t<37.5:
   if i==990:g.field6.enter(0)
   s=(t-33.)/4.5
   at(g,-512.14,-7.59+7.1*s,1480.,10.+12.*s,3.-2.*s)
  elif t<40.5:
   s=(t-37.5)/3.
   at(g,-512.+3.4*s,3.63,1480.,23.-16.*s,12.-3.*s)
  elif t<45.:
   if i==1215:g.field6.enter(1)
   s=(t-40.5)/4.5
   at(g,-565.02,-7.57+6.87*s,1480.,9.+8.*s,4.-2.*s)
  else:
   if i==1350:g.set_sun(2)
   s=(t-45.)/3.
   g.warp(Vector3(-22.45-5.68*s,-30.-12.28*s,2.48+8.62*s),-6.9+7.*s,10.-11.*s)
  g.faded=0.
  g.hud.queue_redraw()
  await tree.process_frame
 print("MOVIEEND ",Engine.get_frames_drawn())
 for j in 3:await tree.process_frame
 tree.quit()
