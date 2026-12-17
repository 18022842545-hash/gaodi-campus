extends RefCounted
var g
var dir
var frame=0
var scout=false
var timeline=[]
func vec(v):
 if v.is_empty():return Vector3.ZERO
 return Vector3(v[0],v[2],-v[1])
func capture():
 await g.get_tree().process_frame
 await RenderingServer.frame_post_draw
 var pic=g.get_viewport().get_texture().get_image()
 if pic.save_jpg(dir.path_join("%05d.jpg"%frame),.967)!=OK:
  g.get_tree().quit(8)
 frame+=1
func take(name,secs,p,q,t,u,fov,endfov=0.,behavior=""):
 var count=int(secs*24)
 if OS.has_environment("CLEAR23") and not name in ["all","gate","lake","east","courts","shitao","library","corridor","end"]:
  frame+=count
  return
 timeline.append([name,frame,count])
 print("CINE23 ",name," ",frame," ",count)
 var height=g.fine.BASE if g.fine.kind!="" else 0.
 for j in count:
  if scout and j not in [0,count/2,count-1] and behavior not in ["room","seat","book"]:continue
  var w=j/float(count-1)
  var a=lerpf(w,smoothstep(0.,1.,w),.39)
  var camera=vec(p).lerp(vec(q),a)+Vector3.UP*height
  var target=vec(t).lerp(vec(u),a)+Vector3.UP*height
  if behavior=="room":
   if j==0:g.warp(Vector3(117.85,63.54,0),250.,-4.)
   if j==62:g.toggle_door(1)
   if j<62:
    var v=smoothstep(0.,61.,float(j))
    g.warp(Vector3(117.85-2.9*v,63.54-.18*v,0),250.-70.*v,-4.+5.*v)
   elif j>=85:
    var v=clampf((j-85.)/(count-86.),0.,1.)
    var r=smoothstep(.14,.98,v)
    g.drift(Vector3(114.95+.22*r,63.36-v*4.72,0)-g.player)
    g.yaw=deg_to_rad(180+r*63)
    g.pitch=deg_to_rad(-7*r)
    g.moving=true
    g.bob=j*.155
   g.update_view()
  elif behavior=="seat":
   if j==0:
    g.seat()
    print("SEATED23 ",g.sitting)
   g.yaw=deg_to_rad(-96.-18.*a)
   g.pitch=deg_to_rad(3.-3.*a)
   g.update_view()
  elif behavior=="book":
   if j==0:
    g.shown=true
    g.hud.visible=true
    g.library.open_book()
   if j in [35,84]:g.library.handle_key(KEY_RIGHT)
   if j==60:g.library.handle_key(KEY_B)
   g.hud.queue_redraw()
  else:
   g.rig.position=camera
   g.rig.look_at(target)
   if g.fine.fan:g.fine.fan.rotate_y(.128)
  if behavior=="shift":
   g.rig.set_frustum(.05*20.25/29.,Vector2(.0,.05*.161*36./29.*(1.-a*.24)),.05,3660.)
  else:
   g.rig.projection=Camera3D.PROJECTION_PERSPECTIVE
   g.rig.fov=lerpf(float(fov),float(endfov if endfov>0 else fov),a)
  if j==0:
   g.district.skytime(true)
   if name in ["all","gate","east","courts","end"]:
    g.rig.attributes=null
    g.sky_env.fog_density=.00014 if name!="end" else .000275
   for warm in 7:await g.get_tree().process_frame
  if not scout or j in [0,count/2,count-1]:await capture()
func run(main):
 g=main
 dir=OS.get_environment("GAODI_TEST_DIR")
 scout=OS.get_environment("R18")=="scout23"
 g.shown=false
 g.hud.visible=false
 g.mode="walk"
 if OS.has_environment("CLEAR23"):
  g.get_viewport().use_taa=false
  g.get_viewport().msaa_3d=Viewport.MSAA_2X
  g.get_viewport().mesh_lod_threshold=.47
  g.get_viewport().scaling_3d_scale=1.
 g.set_sun(0)
 g.warp(Vector3(-25.,-115.,2.),0.,0.)
 g.fly=true
 g.update_view()
 var optics=g.rig.attributes
 await take("all",7,[-53,-585,430],[16,-385,306],[-24,6,0],[0,26,0],54,49)
 await take("gate",4,[-39,-218,33],[-29,-201,18],[-23,-158,5],[-24,-162,4],38,41)
 await take("lake",4,[39,-39,2.24],[44,-41,2.6],[80,5,4.4],[106,2,5.1],46,43)
 await take("east",4,[111,-29,87],[127,-18,71],[216,-12,4],[230,-7,5],42,38)
 await take("courts",4,[-190,45,112],[-215,69,95],[-310,68,7],[-323,97,8],48,46)
 g.rig.attributes=optics
 g.warp(Vector3(-280.8,113.63,0),-78.91,0.)
 await take("shitao",5,[-280.8,113.63,1.69],[-288.3,115.08,1.68],[-311,119.55,1.69],[-311,119.55,1.68],39,39,"shift")
 g.visit(12,true)
 g.fine.toggle(g)
 await take("beds",5,[0,.43,1.56],[.14,3.2,1.59],[0,5.28,1.96],[-.57,6.7,1.43],66,59)
 await take("balcony",3,[-.1,5.98,1.6],[.02,7.51,1.57],[.04,8.6,1.32],[.81,8.7,1.12],59,60)
 g.leave()
 g.warp(Vector3(-28,-52,0),0,5)
 await take("library",4,[-22,-56,2.5],[-29,-43,2.3],[-28,15,11],[-28,18,10],48,47)
 g.visit(0,true)
 var r=g.player
 await take("inside",3,[r.x,r.y,r.z+1.65],[r.x,r.y+2.1,r.z+1.62],[r.x-2.,r.y+10,r.z+1.9],[r.x+1.6,r.y+11,r.z+1.75],60,57)
 await take("book",5,[],[],[],[],50,50,"book")
 g.library.handle_key(KEY_ESCAPE)
 g.hud.visible=false
 g.shown=false
 g.leave()
 g.warp(Vector3(110,63,3.9),90,0)
 await take("corridor",4,[109,63,5.51],[116.8,63,5.54],[135,63,5.3],[138,62.9,5.33],59,56)
 await take("door",8,[],[],[],[],56,56,"room")
 await take("seat",3,[],[],[],[],58,58,"seat")
 g.visit(4,true)
 g.fine.toggle(g)
 await take("dinner",4,[-12.11,-5.58,1.64],[-12.1,-2.14,1.63],[3.4,-1.,1.2],[3.4,2.8,1.55],53,49)
 await take("meal",3,[1.49,-2.31,1.49],[2.11,-1.91,1.46],[3.71,-1.87,1.03],[3.78,-1.14,1.06],47,40)
 await take("window",4,[-4.81,-5.,1.66],[-4.36,-2.7,1.48],[-16.,-1.,1.32],[-15.,-3.34,1.31],53,49)
 g.leave()
 g.warp(Vector3(-29,-190.3,.13),3.1,3.)
 await take("street",4,[-31,-191,2.25],[-35,-187,1.84],[-29,-168,3.6],[-42,-173,1.32],54,50)
 await take("stall",3,[-41.6,-177.2,1.61],[-43.04,-175.1,1.45],[-42.5,-172.86,1.45],[-42.5,-172.88,1.12],43,41)
 await take("shop",4,[-19.9,-196,1.75],[-17.66,-198.6,1.66],[-18.4,-204,1.6],[-18.4,-203.,1.34],46,48)
 g.warp(Vector3(52,-43,1.),51.,3.)
 g.district.key(KEY_F9)
 await take("rain",4,[52,-43,2.56],[54,-44,2.54],[152,54,9],[124,61,7],42,46)
 g.district.key(KEY_F9)
 g.set_sun(2)
 g.fly=true
 g.update_view()
 await take("end",6,[54,-171,103],[4,-275,172],[-28,3,6],[-20,4,5],46,53)
 var f=FileAccess.open(dir.path_join("cuts.json"),FileAccess.WRITE)
 f.store_string(JSON.stringify(timeline))
 f.close()
 print("CINE_COMPLETE ",frame)
 g.get_tree().quit()
