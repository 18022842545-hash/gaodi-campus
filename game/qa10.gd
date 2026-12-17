extends RefCounted
# x east, y north, height, bearing, pitch, vertical FOV, lighting
const POINTS=[
 [-143,-259,127,40,-21,42,0],
 [-28,-162,1.7,181,-3,54,0],
 [-47,-214,17,21,-9,46,0],
 [347,-134,45,40,-12,48,0],
 [42,-39,3.,54,1.8,45,0],
 [-28,-42,.0,-.15,7.4,47,0],
 [-155,60,80,-15,-27,45,0],
 [-338,158,71,-54,-18,49,1],
 [480,236,199,-116,-23,42,0],
 [39,-39,0.,54,2.,50,2],
 [-35,-214,8.,12,-2,48,2],
 [321,-77,32,81,-7,49,2],
 [115.35,60.05,3.9,-109.,-6.,52,0],
 [71,86,0.,-23.,12.,52,0],
 [182,-246,87,-41,-19,43,2],
 [87.8,43.5,0.,19.,10.,45,0],
 [-11,-31,0.,-24.,5.,46,1],
 [150,-187,7.,-93.,-1.2,43,0],
 [-145,-106,68,63,-14,42,0],
 [23,-58,17,47,-4,45,1],
 [-28,-190.3,.13,2,2.5,48,0],
 [-28,-53,0.,0.,7.,49,0],
 [39,-39,0.,54,2.,50,2],
 [-100,-175,11,87,-5,45,0],
 [-29,-190.3,.13,3.,2.,54,0],
 [-71,-178,8,76,-3,43,2]]
func point(g,p):
 g.set_sun(int(p[6]))
 g.warp(Vector3(p[0],p[1],p[2]),p[3],p[4])
 g.fly=p[2]>5.
 g.rig.fov=p[5]
 g.update_view()
 g.crowd._process(0.)
 g.air._process(0.)
 g.district.skytime(true)
 g.faded=0.
 g.hud.queue_redraw()
func run(g):
 var tree=g.get_tree()
 var dir=OS.get_environment("GAODI_TEST_DIR")
 g.mode="walk"
 g.shown=false
 g.crowd.set_process(false)
 if "--flight10" in OS.get_cmdline_user_args():
  await flight10(g,dir,"--sample10" in OS.get_cmdline_user_args())
  return
 for i in POINTS.size():
  g.district.rainy=i in [20,21,22,25]
  point(g,POINTS[i])
  for j in 8:await tree.process_frame
  await RenderingServer.frame_post_draw
  var pic=g.get_viewport().get_texture().get_image()
  var code=pic.save_png(dir.path_join("view%02d.png"%i))
  print("VIEW ",i," ",code," ",pic.get_size())
 var d=g.district
 g.mode="walk"
 if not (d.rainy and d.weather.emitting and g.sky_env.ssr_enabled):
  print("RAIN10 wet street failed")
  tree.quit(4)
  return
 g.story9.roam(true)
 for frame in 4:await tree.process_frame
 if d.weather.emitting or g.inside<0 or g.sky_env.ssr_enabled:
  print("RAIN10 room failed ",g.inside," ",d.weather.emitting," ",g.sky_env.ssr_enabled)
  tree.quit(4)
  return
 d.key(KEY_F6)
 for frame in 4:await tree.process_frame
 if not d.weather.emitting or not g.sky_env.ssr_enabled or d.cars.size()!=94:
  print("RAIN10 return failed")
  tree.quit(4)
  return
 d.key(KEY_F9)
 print("RAIN10 outdoor -> indoor -> street OK, 94 live cars")
 tree.quit()

func check(g,errors):
 var d=g.district
 var n=0
 g.mode="walk"
 g.warp(Vector3(-28,-161,0),180.,0.)
 g.drift(Vector3(0,-30,0))
 if absf(g.player.y+191.)>.05:errors.append("Exit gate "+str(g.player))
 g.drift(Vector3(0,30,0))
 if absf(g.player.y+161.)>.05:errors.append("Enter gate "+str(g.player))
 if d.walk_height(Vector3(-92,-169,.0),Vector3(-92,-168.,.0))!=-99.:errors.append("south wall")
 if d.walk_height(Vector3(-28,-205,.0),Vector3(-28,-204.,.0))!=-99.:errors.append("shop limit")
 if d.walk_height(Vector3(62,-184,.0),Vector3(62,-185.,.0))!=-99.:errors.append("stop")
 for route in d.data.cars:
  n+=int(route[3])
  if route[1].size()<2:errors.append("road curve")
 if n!=94 or d.data.cars.size()!=10:errors.append("route count")
 g.story9.title()
 g.story9.choose("harbor")
 if not g.fly or g.mode!="walk" or d.tour_id!=0:errors.append("title flight")
 for i in range(1,8):
  if not d.key(KEY_F7) or not g.fly or d.tour_id!=i%7:errors.append("aerial "+str(i))
 if not d.key(KEY_F6) or g.fly or g.player.y>=-187.:errors.append("street")
 if not d.key(KEY_F9) or not d.rainy:errors.append("rain")
 if not d.key(KEY_F9) or d.rainy:errors.append("clear")
 print("STREET10 gate walk, wall, stop, shop, route count ",n," / seven views / weather cycle")

# All footage comes from the current game's viewport. Metres / degrees, seconds.
const TRACKS=[
 [4,0,false,[-202,-289,141,42,-23.5,41,-2.1],[-125,-247,98,36,-19.8,43,.28]],
 [4,0,false,[-143,-176,12.7,88,-6,40,-1.8],[-75,-174.7,7.9,81,-2.3,46,1.]],
 [4,0,false,[-49,-209,17,21,-9,46,1.75],[-31,-163,5.4,3,1.4,43,-.25]],
 [4,1,false,[-51,-83,9,17,-.7,42,.72],[-33,-40,3.1,5,6,47,-.67]],
 [4,0,false,[302,-140,68,42,-20,46,-2.35],[377,-91,45,27,-13,44,.83]],
 [4,0,true,[-16,-55,1.7,-10.,3.,44,.0],[-36,-42,1.2,8.,6.,46,-.25]],
 [4,2,true,[-85,-176,13.2,85.,-6.,42,1.2],[-57,-175,6.7,78.,-2.,45,-.7]],
 [5,2,false,[38.8,-39.4,0.,55.,2.1,49,-.15],[47,-30.,4.3,58.,.55,42,.1]]]

func flight10(g,dir,sample):
 g.district.set_process(false)
 g.air.set_process(false)
 var frames=0
 for j in TRACKS.size():
  var shot=TRACKS[j]
  var a=shot[3]
  var b=shot[4]
  var count=5 if sample else int(shot[0])*24
  g.district.rainy=shot[2]
  g.set_sun(shot[1])
  g.warp(Vector3(a[0],a[1],a[2]),a[3],a[4])
  g.district.skytime(true)
  g.fly=true
  g.faded=0.
  g.shown=false
  g.hud.queue_redraw()
  for i in range(-12,count):
   var pct=maxf(float(i)/(count-1.),0.)
   var v=pct-.14*sin(TAU*pct)/TAU
   var pv=Vector3(a[0],a[1],a[2]).lerp(Vector3(b[0],b[1],b[2]),v)
   pv.z+=.48*sin(PI*v)
   g.player=pv
   g.yaw=deg_to_rad(lerpf(a[3],b[3],v))
   g.pitch=deg_to_rad(lerpf(a[4],b[4],v))
   g.rig.fov=lerpf(a[5],b[5],v)
   g.update_view()
   g.rig.rotation.z=deg_to_rad(lerpf(a[6],b[6],v))
   g.air._process(0.)
   var dt=0. if i<0 else 1./24.
   g.district._process(dt)
   g.crowd._process(dt)
   await RenderingServer.frame_post_draw
   if i<0:continue
   var image=g.get_viewport().get_texture().get_image()
   if image.save_jpg(dir.path_join("%04d.jpg"%frames),.973)!=OK:
    g.get_tree().quit(5)
    return
   frames+=1
  print("FLIGHT10 shot ",j," frames ",frames)
 g.get_tree().quit()
