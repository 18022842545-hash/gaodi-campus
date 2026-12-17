extends RefCounted
func run(g):
 if OS.has_environment("BONUS23"):
  await preload("res://bonus23.gd").new().run(g)
  return
 if OS.get_environment("R18") in ["tour23","scout23"]:
  await preload("res://cine23.gd").new().run(g)
  return
 if OS.get_environment("R18")=="ride23" and "--film17" in OS.get_cmdline_user_args():
  await preload("res://reel17.gd").new().run(g)
  return
 var frames={
 "study23":[-280.8,113.63,1.69,-311,119.55,1.69,38.49],
 "dorm23":[0,0,2,1,1,2,68],
 "wash23":[0,0,2,1,1,2,63],
 "rice23":[0,0,2,1,1,2,53],
 "food23":[0,0,2,1,1,2,56],
 "window23":[0,0,2,1,1,2,56],
 "stall23":[-42,-177.1,1.74,-42.5,-172.88,1.26,43],
 "store23":[-18.65,-196,1.75,-18.4,-204,1.6,44],
 "shop23":[-28,-173.2,1.84,-40,-173,1.25,51],
 "mall23":[-26,-191,1.84,-26,-204,1.65,51],
 "day22":[-285.8,114.56,1.611,-309.13,119.03,5.947,42],
 "info22":[-28,90.7,1.64,-28,78.21,3.62,55],
 "foyer22":[-28,90.7,1.64,-28,78.21,3.62,55],
 "computer22":[-28,90.7,1.64,-28,78.21,3.62,55],
 "directory22":[-28,90.7,1.64,-28,78.21,3.62,55],
 "campus22":[-28,90.7,1.64,-28,78.21,3.62,55],
 "front22":[-285.8,115.25,1.64,-310,119.3,3.72,43],
 "stairs22":[-110,79,3.15,-134,98,11.1,46],
 "entry22":[154,-8,2.55,184,-14,6,46],
 "raw232":[-8.415947, 75.910061, 100.505168, -108.398741, 77.765044, 58.132738, 43.665448],
 "opt232":[14.091862, 77.805198, 107.27234, -85.906541, 78.370241, 67.863817, 37.066236],
 "c2c":[167, -18.2, 1.62, 186, -13.84, 4.4, 42],
 "c2b":[164, -8, 1.62, 186, -13.84, 5.5, 45],
 "upper":[159, 64, 5.51, 159, 94, 6, 66],
 "artfront":[72, -20, 1.63, 71, -58, 9.33, 54],
 "hallfront":[-64, -91, 1.65, -104, -97, 8.19, 51],
 "info":[-45, 93, 1.62, -31, 67, 10, 54],
 "westgate":[-358, 61, 1.62, -387, 61, 7.42, 57],
 "admin":[94, -159, 1.62, 94, -137, 9, 62],
 "southgym":[183, -57, 1.62, 185, -74, 8.21, 61],
 "shitao":[-345, 73, 1.62, -348, 98, 11.24, 68],
 "labface":[-28, 83, 1.63, -28, 105, 9.29, 59],
 "libface":[-28, -52, 1.64, -28, 18, 11, 50],
 "a140":[172.587117, -47.442492, 94.370248, 270.169423, -69.298693, 49.616772, 26.0],
 "a119":[46.525454, 70.615797, 79.095495, 70.417207, -26.488189, 22.806848, 35.603968],
 "b040":[-130.272662, -73.087143, 107.745871, -31.522349, -88.84708, 77.471929, 35.262658],
 "b025":[74.447846, -99.958676, 123.741801, -22.342087, -74.824857, 84.999839, 36.433343],
 "b256":[-231.73443, 69.4674, 101.820852, -331.734177, 69.692123, 51.298958, 47.847066],
 "b178":[458.769719, 91.125362, 115.855788, 358.77809, 92.41924, 67.30226, 37.895971],
 "b244":[-126.49916, 70.219839, 104.169172, -226.42661, 74.02834, 53.881257, 45.028282],
 "b250":[-182.617513, 78.526669, 99.677467, -282.569875, 75.440368, 51.114024, 45.823602],
 "b220":[145.910113, 67.309182, 147.090206, 46.111332, 73.6498, 95.562688, 30.703761],
 "b214":[179.943871, 78.116931, 110.720397, 79.971827, 80.48136, 72.980781, 33.772383],
 "b268":[-437.310299, 90.039376, 149.633967, -367.111817, 18.820184, 102.751425, 28.200136],
 "b232":[43.004667, 76.475015, 119.051463, -56.987903, 77.69399, 79.910807, 31.871139],
 "b196":[263.700476, 81.197436, 89.424324, 163.801603, 85.693557, 44.078211, 52.552161],
 "b163":[-29.625212, -172.875046, 122.175234, -28.684491, -72.879471, 67.266276, 43.198545],
 "academy":[46.0, -31.0, 1.95, 132.685711, 18.855666, 11.602408, 47.687851],
 "canteen":[348.657064, 27.130164, 23.945276, 354.750399, 126.944347, -4.519053, 57.778975],
 "dorm":[409.0, -192.227808, 35.190511, 338.550928, -121.256489, 20.685172, 21.215282],
 "sage":[-28.209322, -137.617802, 3.850933, -28.228493, -37.617804, 6.932995, 24.853622],
 "lake":[52,-43,2.6,152,54,9,34],
 "videoA":[-71.226648, -192.142652, 122.269389, -21.493698, -105.386478, 87.551508, 34.693603],
 "videoB":[535.296446, 93.197783, 129.008059, 435.29966, 93.999587, 80.670974, 33.570895],
 "videoC":[100.556257, -22.962848, 78.82469, 200.401814, -17.407237, 17.936824, 33.297529],
 "air":[-28,-291,93,-28,18,13,46],
 "a1":[114,39,1.62,132,53,6.8,60],
 "a2":[94,43,1.62,95,54,2.5,57],
 "b1":[353,37,1.62,348,69,6.6,45],
 "b2":[344,55,1.62,343,68,3.4,55],
 "c1":[253,-65,1.62,262,-57,6.4,63],
 "c2":[170, -13.84, 1.62, 188, -13.84, 4.5, 50],
 "d1":[-25.6,-125.5,1.62,-28,-111,3.94,44],
 "corridor":[109,63,5.51,135,63,5.2,58],
 "room":[113.5,60,5.51,110,53,5.4,68],
 "axis":[-28,-183,29,-28,-22,5,40],
 "seven":[143,-305,131,-37,8,10,42],
 "east":[-5,-79,89,137,12,4,46],
 "west":[43.218008, -3.154496, 41.396213, 143.195815, -5.261174, 20.959969, 23.482101],
 "cross":[325,-140,38,276,-52,4,41],
 "green":[317,28,18,341,70,7,52],
 "dusk":[52,-43,2.6,152,54,9,34],
 "night":[316,-115,23,265,-49,9,35]
 }
 if OS.get_environment("R18") in ["allDoors22","final23"]:
  if OS.get_environment("R18")=="allDoors22":frames.clear()
  var doors=g.side_doors.duplicate()
  for i in g.zones.size():
   var r=g.zones[i]
   doors.append([i,Vector3(r[3],r[4],0),Vector3(r[5],r[6],0)])
  for i in doors.size():
   var p=doors[i][1]+doors[i][2]*9.0
   if doors[i][0]==0:p.x+=1.85
   var t=doors[i][1]
   frames["%02d_%02d"%[i,doors[i][0]]]=[p.x,p.y,g.ground.height(p.x,p.y)+1.685,t.x,t.y,3.09,56]
 var list=OS.get_environment("SHOTS").split(",",false)
 var folder=OS.get_environment("GAODI_TEST_DIR")
 var tree=g.get_tree()
 g.shown=false
 g.hud.visible=false
 g.set_sun(0)
 var bench=OS.has_environment("BENCH18")
 if bench:
  g.crowd.set_process(false)
  g.crowd.time=2.25
  for a in g.crowd.walkers:a.phase=fposmod(a.id*.197+a.seq*.331,.99)
  g.crowd._process(0.)
 for k in frames:
  if list.size() and not k in list and not k.substr(0,2).is_valid_int():continue
  var a=frames[k]
  if k in ["dusk","night"]:g.set_sun(2)
  g.rig.projection=Camera3D.PROJECTION_PERSPECTIVE
  g.rig.fov=a[6]
  if k=="study23":g.rig.set_frustum(.05*20.25/29.,Vector2(.0,.05*.161*36./29.),.05,1800.)
  var v=Vector3(a[3]-a[0],a[4]-a[1],a[5]-a[2]).normalized()
  g.warp(Vector3(a[0],a[1],a[2]-1.611),rad_to_deg(atan2(v.x,v.y)),rad_to_deg(asin(v.z)))
  g.fly=a[2]>10
  g.update_view()
  if k in ["dorm23","wash23","rice23","food23","window23"]:
   g.visit(12 if k in ["dorm23","wash23"] else 4,true)
   g.fine.toggle(g)
   if k=="dorm23":g.pitch=.09
   if k=="wash23":
    g.player=Vector3(.02,6.35,g.fine.BASE)
    g.pitch=-.21
   if k=="food23":
    g.player=Vector3(.58,-2.04,g.fine.BASE)
    g.yaw=deg_to_rad(58.)
    g.pitch=-.2
   if k=="window23":
    g.player=Vector3(-4.8,-5.1,g.fine.BASE)
    g.yaw=deg_to_rad(-71.)
   g.update_view()
  if k=="foyer22":g.visit(15,true)
  if k=="computer22":g.wings4.go(15,0,0,true)
  g.hud.visible=k in ["directory22","campus22"]
  if g.hud.visible:
   g.shown=true
   g.wings4.selected=12
   g.wings4.level=9
   g.open_panel("directory" if k=="directory22" else "build")
  if bench:
   for level in [1,0]:
    if g.quality!=level:g.power8()
    Engine.max_fps=(60 if level else 30) if OS.has_environment("LIMIT18") else 0
    var times=[]
    for i in 85:
     await tree.process_frame
     await RenderingServer.frame_post_draw
     if i>=12:times.append(Time.get_ticks_usec())
    print("RATE ",k," ",level," ",72000000./(times[-1]-times[0])," ",times)
    Engine.max_fps=9
   continue
  if k=="night":
   g.district.skytime(true)
   g.sun.light_energy=.058
   g.sky_env.ambient_light_energy=.187
   g.sky_env.background_energy_multiplier=.026
   for layer in [g.air.sky_mat,g.air.quiet_sky]:
    layer.set_shader_parameter("rim_color",Vector3(.157,.271,.66))
    layer.set_shader_parameter("low_color",Vector3(.085,.166,.29))
   g.sky_env.fog_light_color=Color("233958")
   g.sky_env.fog_density=.0017
   for p in [[224,-61],[257,-61],[286,-62],[248,-76],[280,-76],[299,-66],[246,-82]]:
    var lamp=OmniLight3D.new()
    lamp.light_color=Color("ffdba1")
    lamp.light_energy=4.3
    lamp.omni_range=18.
    lamp.omni_attenuation=1.12
    g.add_child(lamp)
    lamp.position=Vector3(p[0],5,-p[1])
  for i in (10 if OS.has_environment("HQ18") and not k.substr(0,2).is_valid_int() else 5):await tree.process_frame
  await RenderingServer.frame_post_draw
  print("LIGHT18 ",k," ",g.sun.light_energy," ",g.sun.rotation_degrees," ",g.sky_env.tonemap_exposure," ",g.sky_env.ambient_light_energy," ",g.sky_env.adjustment_saturation)
  var vp=g.get_viewport()
  var img=vp.get_texture().get_image()
  var err=img.save_png(folder.path_join(k+".png"))
  print("VIEW ",k," ",img.get_size()," ",err," ",vp.get_render_info(0,2)," ",vp.get_render_info(0,1)," ",Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)," ",Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED)," ",Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED))
 if bench:
  Engine.max_fps=9
  for n in 4:await tree.process_frame
 tree.quit()
