extends Node3D

const FLOOR = 3.90
const NAMES = ["博学书院", "博文书院", "致远书院"]
const HOT = [[-27,-34,-1.2,13],[107.05,63.61,180,7],[-172.95,63.61,180,7],[-284.95,-58.39,180,7],[31.5,-41.6,53,4],[352,-56,90,0],[164,28,126,32],[46,-60,90,16],[-28,-163,0,4]]
const MAP_MARKERS=[[-28,-38],[96,62],[-176,63],[-291,-60],[119,14],[352,-56],[166,26],[52,-50],[-28,-154]]
const VISTAS=[[39,-39,0,54,4],[83.6,38.9,0,69.5,9.6],[96.7,76,0,70.5,8.6],[110,64,3.9,93.6,-.65],[115.25,61.02,0,-118.7,.2],[-22,-39,0,-6.84,10.7]]
const CAPTIONS=["学海与钟楼","博学书院入口","书院内庭","二楼长廊","教室后排","博学广场"]
var image_index=0
var still:Texture2D
const TITLE = ["博学广场", "博学书院", "博文书院", "致远书院", "学海", "东运动场", "钟楼", "六艺馆", "南门"]
const SEAT_Y = [1.0,1.75,3.85,4.6,6.65,7.4]
var daylight=preload("res://daylight.gd").new()
var ground=preload("res://ground.gd").new()
var raw
var materials={}
var meshlib={}
var fine=preload("res://fine23.gd").new()
var shift23=0.
var week=preload("res://week/play.gd").new()
var floor19=preload("res://ground19.gd").new()
var boundary17=preload("res://boundary17.gd").new()
func location17(key):
 return {"西区楼":"明师苑","西北楼":"厚德园"}.get(key,key)
var facade18=preload("res://facade18.gd").new()
var wings4=preload("res://floors.gd").new()
var doors=[]
var opened={}
var nearby=-1
var player=Vector3.ZERO
var yaw=0.0
var pitch=0.0
var rig=Camera3D.new()
var mirror:SubViewport
var reflected:Camera3D
var reflect_state=false
var photo_view=false
var prior_hud=true
var sun=DirectionalLight3D.new()
var sky_env=Environment.new()
var room_light=[]
var movie=false
var mood=0
var mode="walk"
var fly=false
var sitting=false
var before_sit
var chair
var inside=-1
var reached={}
var saplings=[]
var bounds=[]
var shapes=[]
var wings=[]
var rooms=[]
var perimeter
var zone=-1
var outer=-1
var yard=-1
var yard_level=0
var zones=[]
var exterior_pose
var side_doors=[]
func add_entrances22():
 var doors=JSON.parse_string(FileAccess.get_file_as_string("res://entries22.json"))
 for s in [-1,1]:
  raw.obstacles.append([-299.995,119.+s*10.15,8.505,2.76])
  for x in [-305.14,-301.62]:raw.obstacles.append([x,119.+s*4.08,.085,.085])
 var plan=raw.interiors.buildings
 zones[10][1]="厚德园"
 zones[14][1]="明师苑"
 for n in 4:plan[12].append(plan[12][n].duplicate())
 for n in 2:plan[14].append(["dorm","dorm","study","dorm","dorm","office"])
 for l in range(1,5):plan[14][l]=["dorm","study","dorm","dorm","dorm","dorm"]
 var info=zones[1].duplicate(true)
 info[0]=1012
 info[1]="信息楼"
 info[10]=498.
 var layout=[]
 for n in 5:layout.append(["computer","computer","study","lab" if n%2==0 else "club","computer","office"])
 plan.append(layout)
 zones.append(info)
 for row in raw.objects:
  if row[0]=="中和楼 · 室内示意":
   var lobby=row.duplicate()
   lobby[1]=info[10]
   raw.objects.append(lobby)
   break
 for row in doors:
  var dir=Vector3(row[3],row[4],0)
  var at=Vector3(row[1],row[2],0)+dir*2.5
  if row[0]==15:
   info[3]=at.x
   info[4]=at.y
   info[5]=dir.x
   info[6]=dir.y
  else:side_doors.append([int(row[0]),at,dir])
var prior_mood=0
var scan=false
var verify=false
var music={}
var bob=0.0
var moving=false
var faded=0.0
var hint_time=12.0
var flash=""
var quiet=false
var elapsed=0.0
var hud
var selected=0
var floor_sel=0
var quality=1
var stage15=preload("res://stage15.gd").new()
var background8=false
var footsteps=0.0
var day_names=["晴日", "清晨", "傍晚"]
var last_room=-1
var allow_save=false
var shown=true
var ready_done=false
var simtest=false
var story9=preload("res://story9.gd").new()
var crowd=preload("res://crowd5.gd").new()
var library=preload("res://bookhall5.gd").new()
var air=preload("res://atmos5.gd").new()
var class5=preload("res://pupils5.gd").new()
var class6=preload("res://class6.gd").new()
var curtains=preload("res://curtains12.gd").new()
var gallery6=preload("res://corridor6.gd").new()
var field6=preload("res://field6.gd").new()
var desk7=preload("res://desk7.gd").new()
var preview7=true
var focused7=false
var kit8=preload("res://kit8.gd").new()
var preview8=true
var swap8=preload("res://desk_swap8.gd").new()
var study8=preload("res://study8.gd").new()
var has5=false
var district=preload("res://urban10.gd").new()
var patrol=preload("res://patrol11.gd").new()
var party=preload("res://party11.gd").new()
var mods=preload("res://community14.gd").new()
var race=preload("res://orienteering14.gd").new()
var court10
var showcase=false

func v3(p):
 return Vector3(p.x,p.z,-p.y)

func material(key):
 if materials.has(key):return materials[key]
 var m=StandardMaterial3D.new()
 m.cull_mode=BaseMaterial3D.CULL_DISABLED
 m.roughness=.84
 m.metallic_specular=.26
 m.vertex_color_use_as_albedo=true
 m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
 match key:
  "color","leaves":
   m.vertex_color_use_as_albedo=true
   if key=="leaves":
    m.backlight_enabled=true
    m.backlight=Color(.22,.34,.16)
    m.metallic_specular=.07
  "tube":
   m.emission_enabled=true
   m.emission=Color("fff8ec")
   m.emission_energy_multiplier=1.6
  "skyglass":
   m.emission_enabled=true
   m.emission=Color("e6f3fd")
   m.emission_energy_multiplier=1.4
  "oak5","terrazzo5":
   m.albedo_texture=load("res://art/"+key+".jpg")
  "schist","ground","sand","rough":
   m.albedo_texture=load("res://art/"+key+".jpg")
   m.roughness_texture=load("res://art/"+key+"_rough.jpg")
   m.normal_enabled=true
   m.normal_texture=load("res://art/"+key+"_nor_gl.jpg")
   m.normal_scale=.68
  "turf":
   m.albedo_texture=load("res://art/ground.jpg")
   m.albedo_color=Color("93dc84")
  "glass":
   m.albedo_color=Color("223846")
   m.roughness=.12
   m.metallic=.53
  "steel":
   m.albedo_color=Color("a6afae")
   m.roughness=.36
   m.metallic=.63
  "pane":
   m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
   m.albedo_color=Color(.49,.69,.79,.044)
   m.roughness=.12
  "water":
   var sh=Shader.new()
   sh.code="""shader_type spatial;
render_mode cull_disabled;
uniform sampler2D reflected_sky:filter_linear,repeat_disable;
uniform bool planar=false;
varying vec3 at;
void vertex(){at=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
void fragment(){
 float t=TIME;
 float u=sin(at.x*1.8+at.z*3.4+t*1.2+sin(at.z*4.6-t)*0.6)+0.65*sin(at.x*5.1+at.z*4.5+t);
 float v=sin(at.z*4.3-t*1.8+sin(at.x*2.3+t))+0.6*sin(at.z*9.7+t);
 NORMAL=normalize(mat3(VIEW_MATRIX)*vec3(u*0.027,1.0,v*0.038));
 ALBEDO=vec3(0.026,0.121,0.137);ROUGHNESS=0.123;METALLIC=.49;
 if(planar){
  vec2 uv=vec2(SCREEN_UV.x,1.-SCREEN_UV.y)+vec2(.00033*u,.00069*v);
  vec3 lake=vec3(0.);
  float w=0.;
  for(int i=-3;i<=3;i++){
   float k=float(i);
   float gain=4.-abs(k);
   lake+=texture(reflected_sky,clamp(uv+vec2(.00017*v,.00128)*k,vec2(.001),vec2(.999))).rgb*gain;
   w+=gain;
  }
  lake/=w;
  float fresnel=1.-clamp(dot(NORMAL,VIEW),0.,1.);
  float f=.035+.39*pow(fresnel,4.);
  EMISSION=pow(lake,vec3(2.05))*vec3(.89,.92,.87)*f;
  ALBEDO=vec3(.027,.071,.056)*(1.-f);ROUGHNESS=.29;METALLIC=.06;SPECULAR=.065;
 }
}"""
   var water=ShaderMaterial.new()
   water.shader=sh
   materials[key]=water
   return water
  _:
   m.albedo_texture=load("res://art/"+key+".png")
   if key in ["wood","tile","walnut","blue"]:m.roughness=.43
 materials[key]=m
 return m

func read_buffer(f,n,shape,size):
 var head=var_to_bytes(shape)
 head.encode_u32(4,n)
 head.append_array(f.get_buffer(n*size))
 return bytes_to_var(head)

func load_campus():
 facade18.prepare()
 ground.load_ground(self)
 raw=JSON.parse_string(FileAccess.get_file_as_string("res://campus.json"))
 raw.courts4["8"]=[[195,-36,260,-17],[195,-3,260,14]]
 floor19.align_gates(boundary17)
 boundary17.prepare(raw)
 floor19.prepare(raw)
 rooms=raw.rooms
 wings=raw.wings
 zones=raw.zones
 add_entrances22()
 # Chunks end on surface boundaries. Keep the vertex layout unchanged.
 var chunks=JSON.parse_string(FileAccess.get_file_as_string("res://campus_parts.json"))
 var f:FileAccess
 var next_chunk=0
 for part in raw.meshes:
  var mesh=ArrayMesh.new()
  for surf in part[1]:
   if f==null or f.get_position()==f.get_length():
    if next_chunk>=chunks.size():return false
    var chunk=chunks[next_chunk]
    f=FileAccess.open("res://"+chunk.file,FileAccess.READ)
    if f==null or f.get_length()!=int(chunk.size):return false
    next_chunk+=1
   var n=int(surf[1])
   if f.get_length()-f.get_position()<48*n:return false
   if part[0].substr(0,9) in facade18.replaced:
    f.seek(f.get_position()+48*n)
    continue
   var ar=[]
   ar.resize(Mesh.ARRAY_MAX)
   ar[Mesh.ARRAY_VERTEX]=read_buffer(f,n,PackedVector3Array(),12)
   ar[Mesh.ARRAY_NORMAL]=read_buffer(f,n,PackedVector3Array(),12)
   ar[Mesh.ARRAY_TEX_UV]=read_buffer(f,n,PackedVector2Array(),8)
   ar[Mesh.ARRAY_COLOR]=read_buffer(f,n,PackedColorArray(),16)
   if part[0]=="林荫路及学海" and boundary17.south.trim(ar,surf[0]):continue
   var surfmaterial=daylight.bind(self,part[0],surf,ar)
   if part[0].begins_with("远景"):surfmaterial=ground.forest_mat()
   if part[0]=="Canopy4":surfmaterial=ground.forest_mat(true)
   if part[0]=="博学广场 · 弧形主立面" and surf[0]=="pave":
    surfmaterial=surfmaterial.duplicate()
    surfmaterial.albedo_texture=preload("res://art/plaza5.png")
    surfmaterial.uv1_scale=Vector3(2.0,2.0,1.)
    surfmaterial.roughness=.74
    court10=surfmaterial
   surfmaterial=facade18.patch(part[0],surf[0],ar,surfmaterial)
   if surfmaterial==null:continue
   surfmaterial=floor19.patch(part[0],surf[0],ar,surfmaterial)
   if surfmaterial==null:continue
   if surf[0]=="roof":surfmaterial=facade18.style(3,"5e7382")
   if surf[0]=="brick" and part[0]!="采光教室":surfmaterial=facade18.style(1,"7e3d40")
   class6.retouch(part[0],surf[0],ar)
   if part[0].begins_with("桌椅与教具"):swap8.add_surface(mesh,ar,surfmaterial,false)
   mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
   mesh.surface_set_material(mesh.get_surface_count()-1,surfmaterial)
  meshlib[part[0]]=mesh
 for row in raw.objects:
  if floor19.skip(row[0]):continue
  if row[0].begins_with("字.") and absf(row[2]+155.89)<.1:continue
  if row[0].substr(0,9) in facade18.replaced:continue
  if row[0] in ["字.008","字.009","字.010","字.011","字.012","字.013","字.014"]:continue
  if row[0] in ["庭灯","Pine_Geometry"] and absf(row[1]-227.4)<2.6 and absf(row[2]+69.)<2.1:continue
  if row[0]=="Palm_Geometry" and absf(row[1]+28.)<18. and row[2]<=-89. and row[2]>=-113.:continue
  if row[0] in ["远景 · 林带","远景 · 北林树冠","天际线 · 校外示意","Canopy4"]:continue
  if row[0]=="图书馆 · 室内示意":continue
  if row[0].ends_with("_Geometry") or row[0].begins_with("Live_"):
   if absf(row[1])>447.5 or row[2]>168.2 or row[2]< -168.:continue
   if row[0] in ["Banyan_Geometry","Knoll4_RainTree_Geometry"] and row[8]==215:
    saplings.append(Vector3(row[1],row[2],clampf(row[5]*1.02,.68,1.92)))
    continue
  var o=MeshInstance3D.new()
  o.mesh=meshlib[row[0]]
  o.position=Vector3(row[1],row[3],-row[2])
  if row[0].begins_with("桌椅与教具"):swap8.register_room(o)
  if row[0]=="采光教室":curtains.shells[o.position]=o
  if row[0].ends_with("_Geometry") or row[0].begins_with("Live_"):
   saplings.append(Vector3(row[1],row[2],clampf(row[5]*1.02,.68,1.92)))
   if row[8]==215 and row[1]>-160 and row[1]<135:patrol.cover.push_back(o)
  o.rotation.y=row[4]
  o.scale=Vector3(row[5],row[7],row[6])
  o.visibility_range_end=row[8]
  if row[8]==215:o.visibility_range_end=258
  if row[0]=="Canopy4":o.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  if row[8]==31:o.visibility_range_end=25
  if row[8]==92:o.visibility_range_end=76
  if row[0].contains("林荫路及学海"):o.layers=2
  if row[9]=="door":doors.append(o)
  if row[0].contains("采光教室"):o.extra_cull_margin=.2
  add_child(o)
 for polygon in raw.solids:
  var pts=PackedVector2Array()
  for pt in polygon:pts.append(Vector2(pt[0],pt[1]))
  shapes.append(pts)
  var rect=Rect2(pts[0],Vector2.ZERO)
  for pt in pts:rect=rect.expand(pt)
  bounds.append(rect.grow(.5))
 perimeter=PackedVector2Array()
 for pt in raw.outline:perimeter.append(Vector2(pt[0],pt[1]))
 var start=0
 for a in wings:
  a.append(start)
  start+=int(a[3])*5
 return next_chunk==chunks.size() and f.get_length()==f.get_position()

func lighting():
 if not verify:
  get_viewport().msaa_3d=Viewport.MSAA_DISABLED
  get_viewport().use_taa=true
 var w=WorldEnvironment.new()
 var sky=Sky.new()
 var pan=PanoramaSkyMaterial.new()
 pan.panorama=load("res://art/clouds.hdr")
 sky_env.sky_rotation=Vector3(0,-1.1,0)
 sky.sky_material=pan
 sky_env.sky=sky
 sky_env.background_mode=Environment.BG_SKY
 sky_env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 sky_env.ambient_light_color=Color("eeeae3")
 sky_env.ambient_light_energy=.72
 sky_env.tonemap_mode=Environment.TONE_MAPPER_ACES
 sky_env.adjustment_enabled=true
 sky_env.adjustment_contrast=1.045
 sky_env.adjustment_saturation=.94
 sky_env.tonemap_white=5.2
 sky_env.tonemap_exposure=.83
 sky_env.ssao_enabled=true
 sky_env.ssao_radius=1.65
 sky_env.ssao_intensity=3.2
 sky_env.ssao_light_affect=.71
 sky_env.ssao_ao_channel_affect=.75
 sky_env.ssr_enabled=false
 sky_env.fog_enabled=true
 sky_env.fog_density=.000117
 sky_env.fog_sky_affect=.045
 sky_env.fog_light_color=Color("d5e0eb")
 w.environment=sky_env
 add_child(w)
 add_child(sun)
 sun.shadow_enabled=true
 sun.directional_shadow_max_distance=152
 sun.shadow_bias=.018
 sun.shadow_normal_bias=.29
 sun.shadow_blur=1.36
 sun.light_angular_distance=.0
 for i in 2:
  var lamp=OmniLight3D.new()
  lamp.light_color=Color("fff2db")
  lamp.omni_range=5.15
  lamp.omni_attenuation=1.13
  lamp.light_energy=1.13
  lamp.visible=false
  add_child(lamp)
  room_light.append(lamp)
 set_sun(0)
 rig.near=.051
 rig.far=3660
 rig.fov=52
 add_child(rig)
 rig.current=true
 if not verify:
  mirror=SubViewport.new()
  reflected=Camera3D.new()
  mirror.size=Vector2i(864,486)
  mirror.render_target_update_mode=SubViewport.UPDATE_DISABLED
  add_child(mirror)
  reflected.cull_mask=1
  reflected.near=.077
  reflected.far=378
  mirror.add_child(reflected)
  reflected.current=true
  materials.water.set_shader_parameter("reflected_sky",mirror.get_texture())

func lake_view():
 if verify:return
 var enabled=quality==1 and player.x>6 and player.x<190 and player.y<38 and player.y> -112 and player.z<47 and zone<0
 if enabled:
  var lake=Vector2(98.-player.x,-34.-player.y)
  enabled=Vector2(sin(yaw),cos(yaw)).dot(lake)> -60.
 if enabled!=reflect_state:
  reflect_state=enabled
  mirror.render_target_update_mode=SubViewport.UPDATE_ALWAYS if enabled else SubViewport.UPDATE_DISABLED
  materials.water.set_shader_parameter("planar",enabled)
 if enabled:
  var aspect=get_viewport().get_visible_rect().size.aspect()
  var h=1440 if photo_view else 1080
  var size=Vector2i(roundi(h*aspect),h)
  if mirror.size!=size:mirror.size=size
  reflected.position=Vector3(rig.position.x,.104-rig.position.y,rig.position.z)
  reflected.rotation=Vector3(-pitch,-yaw,0)
  reflected.fov=rig.fov

func camera_view():
 photo_view=not photo_view
 if photo_view:prior_hud=shown
 shown=false if photo_view else prior_hud
 rig.fov=36 if photo_view else 52
 update_view()
 hud.queue_redraw()

func set_sun(i):
 mood=i
 daylight.set_day(i)
 sun.rotation_degrees=[Vector3(-54,-19,0),Vector3(-24,66,0),Vector3(-11,-73,0)][i]
 sun.light_energy=[1.06,1.16,1.31][i]
 sun.light_color=[Color("fff6ec"),Color("fff1da"),Color("ffb274")][i]
 sky_env.background_energy_multiplier=[1.46,1.22,.72][i]
 sky_env.fog_light_color=[Color("d3e0eb"),Color("d4dbe6"),Color("e2b8a0")][i]
 sky_env.ambient_light_energy=[.239,.215,.186][i]

 if focused7:
  sun.rotation_degrees=[Vector3(-13.,35.,0.),Vector3(-23.,-29.,0.),Vector3(-13.,-9.,0.)][i]
  sun.light_energy=[5.1,3.7,4.03][i]
  sun.light_color=[Color("ffdeb0"),Color("fff1db"),Color("ffae65")][i]
  sun.shadow_bias=.023
  sun.shadow_normal_bias=.23
 else:
  sun.shadow_bias=.018
  sun.shadow_normal_bias=.29
 if ready_done:district.last=-1

func switch7():
 preview7=not preview7
 daylight.apply7(preview7)
 update_view()
 notify("201   ·   写实光照与课桌细节" if preview7 else "201   ·   第六版光照与课桌",1.65)

func switch8():
 preview8=not preview8
 swap8.sync(self)
 notify("写实课桌　·　按 U 看原版" if preview8 else "原版课桌　·　按 U 看写实版",1.65)

func sound_setup():
 for k in ["step","slide","birds","bell"]:
  var a=AudioStreamPlayer.new()
  a.stream=load("res://art/"+k+".wav")
  a.volume_db={"step":-20,"slide":-16,"birds":-17,"bell":-21}[k]
  add_child(a)
  music[k]=a
 music.birds.finished.connect(func():music.birds.play())
 if not scan and not verify:music.birds.play()

func play_sfx(k):
 if verify or (scan and not movie) or quiet:return
 if k=="step":music.step.pitch_scale=randf_range(.88,1.12)
 music[k].play()

func _ready():
 movie="--tour" in OS.get_cmdline_user_args()
 var isbench="--benchmark" in OS.get_cmdline_user_args()
 showcase="--qa9" in OS.get_cmdline_user_args() or "--qa8" in OS.get_cmdline_user_args() or "--qa7" in OS.get_cmdline_user_args() or "--views6" in OS.get_cmdline_user_args() or "--film6" in OS.get_cmdline_user_args() or "--views5" in OS.get_cmdline_user_args() or "--film5" in OS.get_cmdline_user_args()
 scan="--facades18" in OS.get_cmdline_user_args() or showcase or isbench or "--captures" in OS.get_cmdline_user_args() or movie
 if "--stage15-stills" in OS.get_cmdline_user_args() or "--stage15-movie" in OS.get_cmdline_user_args():
  showcase=true
  scan=true
 if "--race14-pictures" in OS.get_cmdline_user_args() or "--duo14" in OS.get_cmdline_user_args() or "--portraits15" in OS.get_cmdline_user_args():
  showcase=true
  scan=true
 if "--shots10" in OS.get_cmdline_user_args() or "--curtains12" in OS.get_cmdline_user_args() or "--shelf13" in OS.get_cmdline_user_args():
  showcase=true
  scan=true
 if "--patrol11" in OS.get_cmdline_user_args() or "--duo11" in OS.get_cmdline_user_args():
  showcase=true
  scan=true
 verify="--verify" in OS.get_cmdline_user_args()
 if scan and "--small-test12" in OS.get_cmdline_user_args():
  quality=0
  RenderingServer.directional_shadow_atlas_set_size(1024,true)
 if not load_campus():
  push_error("校园模型文件不完整，请重新解压完整的源码包。")
  get_tree().quit(2)
  return
 lighting()
 if scan and "--small-test12" in OS.get_cmdline_user_args():
  get_viewport().use_taa=false
  sky_env.ssao_enabled=false
 sound_setup()
 hud=preload("res://hud.gd").new()
 hud.game=self
 var layer=CanvasLayer.new()
 add_child(layer)
 layer.add_child(hud)
 hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 travel(4)
 if not scan and not verify:
  var prior="user://gaodi_rooms10.json"
  if not FileAccess.file_exists(prior):prior="user://gaodi_rooms9.json"
  if not FileAccess.file_exists(prior):prior="user://gaodi_rooms8.json"
  if not FileAccess.file_exists(prior):prior="user://gaodi_rooms7.json"
  if not FileAccess.file_exists(prior):prior="user://gaodi_rooms6.json"
  if not FileAccess.file_exists(prior):prior="user://gaodi_v2.json"
  if FileAccess.file_exists(prior):
   var old=JSON.parse_string(FileAccess.get_file_as_string(prior))
   if old is Dictionary:reached=old
  Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
  allow_save=true
 wings4.setup(self)
 add_child(air)
 air.setup(self)
 add_child(crowd)
 crowd.setup(self)
 add_child(library)
 library.setup(self)
 add_child(class5)
 class5.setup(self)
 for node in [class6,gallery6,field6]:
  add_child(node)
  node.setup(self)
 add_child(desk7)
 desk7.setup(self)
 add_child(kit8)
 kit8.setup(self)
 swap8.setup(self)
 curtains.setup(self)
 var clear=[]
 for r in JSON.parse_string(FileAccess.get_file_as_string("res://desk7.json")).positions:
  if r[2]==0 and not r[3] and r[0]<6:clear.append([r[0],r[1],r[5]])
 assert(clear.size()>=9)
 class5.seats.groups.append(clear)
 class5.seats.rooms[5]=class5.seats.groups.size()-1
 daylight.apply7(true)
 has5=true
 add_child(story9)
 story9.setup(self)
 add_child(district)
 district.setup(self)
 district.register_site()
 boundary17.install(self)
 floor19.install(self)
 fine.setup(self)
 add_child(patrol)
 patrol.setup(self)
 add_child(party)
 party.setup(self)
 mods.read_all()
 race.g=self
 if not OS.get_environment("R18").begins_with("before"):
  facade18.build(self)
 ready_done=true
 add_child(week)
 week.setup(self)
 if "--facades18" in OS.get_cmdline_user_args():
  await preload("res://shots18.gd").new().run(self)
  return
 if not verify and not scan:
  if "--menu" in OS.get_cmdline_user_args():story9.title()
  else:
   rig.fov=52.
   warp(Vector3(-280.8,113.63,0),-78.91,11.30)
   shift23=1.
   update_view()
   open_panel("walk")
   shown=true
   notify("师陶苑    ·    E 进楼   G 场馆   L 楼层   F2 主菜单")
 if showcase:
  call_deferred("show5")
  return
 if isbench:call_deferred("_benchmark")
 elif movie:call_deferred("tour")
 elif scan or verify:call_deferred("exercise")

func show5():
 if "--stage15-stills" in OS.get_cmdline_user_args() or "--stage15-movie" in OS.get_cmdline_user_args():
  await stage15.record(self)
  return
 if "--portraits15" in OS.get_cmdline_user_args():
  await preload("res://portraits15.gd").new().run(self)
  return
 if "--duo14" in OS.get_cmdline_user_args():
  await preload("res://qa14.gd").new().dual(self)
  return
 if "--race14-pictures" in OS.get_cmdline_user_args():
  await preload("res://qa14.gd").new().screenshots(self)
  return
 if "--take13" in OS.get_cmdline_user_args():
  await preload("res://take13.gd").new().run(self)
  return
 if "--shelf13" in OS.get_cmdline_user_args():
  await preload("res://qa13.gd").new().pictures(self)
  return
 if "--curtains12" in OS.get_cmdline_user_args():
  await preload("res://qa12.gd").new().pictures(self)
  return
 if "--duo11" in OS.get_cmdline_user_args():
  await preload("res://qa11.gd").new().duo(self)
  return
 if "--patrol11" in OS.get_cmdline_user_args():
  await preload("res://qa11.gd").new().run(self)
  return
 if "--shots10" in OS.get_cmdline_user_args():
  await preload("res://qa10.gd").new().run(self)
  return
 if "--qa9" in OS.get_cmdline_user_args():
  await preload("res://qa9.gd").new().run(self)
  return
 if "--qa8" in OS.get_cmdline_user_args():
  await preload("res://qa8.gd").new().run(self)
  return
 if "--qa7" in OS.get_cmdline_user_args():
  preview8=false
  await preload("res://qa7.gd").new().run(self)
  return
 if "--views6" in OS.get_cmdline_user_args() or "--film6" in OS.get_cmdline_user_args():
  await preload("res://check6.gd").new().run(self)
  return
 var director=preload("res://check5.gd").new()
 await director.run(self)

func _benchmark():
 var driver=load("res://bench.gd").new()
 await driver.run(self)

func notify(t,duration=2.5):
 flash=t
 faded=duration

func hilltop():
 if photo_view:camera_view()
 warp(Vector3(71,86,0),-23,14)
 open_panel("walk")
 hint_time=6.
 notify("书山    ·    山顶亭")

func to_park(x,y):
 var save_zone=zone
 zone=-1
 for k in range(33):
  var n=1 if k==0 else 24
  for j in n:
   var a=j*TAU/n
   var pt=Vector3(x+k*.58*sin(a),y+k*.58*cos(a),0)
   pt.z=ground.height(pt.x,pt.y)
   if room_at(pt)!=-1 or absf(surface(pt,pt)-pt.z)>.08:continue
   var ok=true
   for tree in saplings:
    if absf(pt.x-tree.x)<tree.z and absf(pt.y-tree.y)<tree.z:
     ok=false
     break
   if not ok:continue
   for step in [Vector3(.5,0,0),Vector3(-.5,0,0),Vector3(0,.5,0),Vector3(0,-.5,0)]:
    if absf(surface(pt+step,pt)-pt.z)>.37:ok=false;break
   if not ok:continue
   warp(pt,rad_to_deg(yaw),0)
   open_panel("walk")
   notify("已到达所选位置" if k==0 else "已到达附近空地")
   return true
 zone=save_zone
 return false

func travel(i):
 var p=HOT[i]
 warp(Vector3(p[0],p[1],0),p[2],p[3])
 if i in [1,2,3]:
  selected=i-1
  floor_sel=0
  faded=0
 else:notify(TITLE[i],1.65)
 mode="walk"
 if ready_done and not scan and not verify:Input.mouse_mode=Input.MOUSE_MODE_CAPTURED

func warp(p,ang,tilt):
 if shift23>0.:
  shift23=0.
  rig.set_perspective(52.,.051,3660.)
 fine.clear(self)
 wings4.clear()
 zone=-1
 player=p
 if p.z==0.:player.z=ground.height(p.x,p.y)
 yaw=deg_to_rad(ang)
 pitch=deg_to_rad(tilt)
 sitting=false
 fly=false
 moving=false
 update_view()

func to_room(i):
 var r=rooms[i]
 warp(Vector3(r[1]+1.05,r[2]+10.61,r[3]),180,7)
 mode="walk"
 if not scan and not verify:Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
 faded=0

func room_name(i):
 var r=rooms[i]
 return NAMES[int(r[0])]+"   "+str(int(r[4]))+" 室"

func floor_index(z):
 return clampi(roundi(z/FLOOR),0,4)

func room_at(p):
 for a in wings:
  var x=p.x-a[1]
  var y=p.y-a[2]
  if x>.04 and x<a[3]*10 and y>0 and y<8.5:
   return int(a[4]+a[3]*floor_index(p.z)+floori(x/10))
 return -1


# Position solver. A gallery is level, each stair connects two consecutive landings.
func garden_at(p):
 if p.x<193 or p.x>293 or p.y< -42 or p.y>123:return -1
 for i in [5,6]:
  var beds=raw.courts4[str(int(zones[i][0]))]
  for j in beds.size():
   var a=beds[j]
   if p.x<a[0]+.87 or p.x>a[2]-.87 or p.y<a[1]+.87 or p.y>a[3]-.87:continue
   if i==5:
    if p.x<212.21 and p.x>200.6 and absf(p.y+10.2)<9.65:return -1
    if absf(p.x-239.92)<5.69 and absf(p.y-(-28. if j==0 else 3.8))<2.89:return -1
    if absf(p.x-214.39)<4.11 and absf(p.y-(-28. if j==0 else 3.4))<2.89:return -1
    return i*2+j
   for f in [.31,.68]:
    if absf(p.x-lerpf(a[0],a[2],f))<3.54 and absf(p.y-(a[1]+a[3])*.5+.25)<2.16:return -1
   return i*2+j
 return -1

func enter_yard(i,k):
 var a=raw.courts4[str(int(zones[i][0]))][k]
 warp(Vector3(a[0]+3.,a[1]+3.,.024),76.,9.)
 if not scan and not verify:open_panel("walk")
 notify(zones[i][1]+"  ·  模拟内院 "+str(k+1))

func surface(p,old):
 if fine.kind!="" and zone>=0:return fine.ground(p)
 if zone<0 and p.y< -169. and fine.street(p):return -99.
 if zone>=0 and wings4.active:return wings4.surface(p,old)
 if has5 and zone==0 and field6.active>=0:return field6.surface(p,old)
 if zone==0 and has5 and library.enters(p):return -99.
 if zone>=0:
  var room=zones[zone]
  var u=p.x-room[10]
  var v=p.y-room[11]
  if absf(u)>room[7]*.5-.39 or absf(v)>room[8]*.5-.43:return -99.
  for hit in room[13]:
   if absf(u-hit[0])<hit[2]+.17 and absf(v-hit[1])<hit[3]+.17:return -99.
  return room[12]
 if absf(p.x+28.)<7.92 and p.y>2.52 and p.y<8.93:
  if absf(absf(p.x+28.)-4.)<.66 and p.y>7.19:return -99.
  return .022+.14*clampf(1.+floor((p.y-2.60)/.49),0.,5.)
 var floor_no=floor_index(old.z)
 var z=floor_no*FLOOR
 for bridge in raw.links:
  var dx=absf(p.x-bridge[0])
  if dx>bridge[3]*.5+.05 or p.y<bridge[1]-.92 or p.y>bridge[2]+.55:continue
  if floor_no>0 and p.y>bridge[1]-.36 and p.y<bridge[2]-.18:return -99.
  if dx>bridge[3]*.5-.44:
   if floor_no>0:return -99.
   continue
  return z
 for bay in raw.annex:
  var dy=p.y-bay[5]
  if dy<-.24 or dy>11.8 or p.x<bay[2]-.29 or p.x>maxf(bay[3],bay[6])+.28:continue
  if p.x>bay[4]-5.74 and p.x<bay[6]-.025:continue
  if p.x>bay[6]-.025 and p.x<bay[6]+.34 and dy<8.69:return -99.
  if p.x<bay[2]+.32 or p.x>bay[3]-.35:
   if dy<8.7 or floor_no>0:return -99.
   continue
  if dy<.59 and floor_no!=0:return -99.
  if dy>=11.09 and (floor_no>0 or p.x>bay[6]):return -99.
  for r in bay[8]:
   if absf(r[0]-p.x)<r[2]+.176 and absf(r[1]-p.y)<r[3]+.176:return -99.
  return z
 for a in wings:
  var x=p.x-a[1]
  var y=p.y-a[2]
  var end=a[3]*10.
  if a[0]==1 and floor_no==0 and y>=-.17 and y<11.78:
   var wall=[-133.93,-134.83,-109.26][[53.,94.,131.].find(a[2])]
   if p.x>wall-.16 and p.x<wall+1.67 and (y<9.08 or y>10.93):return -99.
  if x< -6.32 or x>end+.34 or y<-.37 or y>12:continue
  if y>11.16:
   if y<11.81 and (x>-.36 or floor_no!=0):return -99.
   if floor_no==0:continue
   return -99.
  if y<.48:return -99.
  if x<=-5.52 and y<8.57:return -99.
  if y<8.91 and x>-.34 and x<end+.27 and (x<.31 or x>end-.33):return -99.
  if y>=8.27:
   if y<8.87 and x>-.29 and x<end+.29:
    if x<.02 or x>=end:return -99.
    var rx=fposmod(x,10)
    var i=int(a[4]+a[3]*floor_no+floori(x/10))
    if not ((absf(rx-1.05)<.399 and opened.has(i*2)) or (absf(rx-8.95)<.399 and opened.has(i*2+1))):return -99.
   if y>10.49 and absf(y-10.97)<.43 and x>=-.23 and x<end+.19 and absf(fposmod(x-.16+1.612,3.224)-1.612)<.35:return -99.
   if x< -5.74 or x>end:
    if floor_no>0:continue
   if y<8.71 and x<-5.46:return -99.
   return z
  if x<0.:
   if x>-.42 or y<.55:return -99.
   if y>=4.19 and absf(x+3)<.24:return -99.
   var t=clampf((8.28-y)/4.08,0.,1.)
   var target
   if y<4.19:target=(floor(old.z/FLOOR)+.5)*FLOOR
   else:
    var delta=t*.5 if x<-3. else 1.-t*.5
    target=(round(old.z/FLOOR-delta)+delta)*FLOOR
   if target<-.01 or target>15.61 or absf(target-old.z)>.32:return -99.
   return target
  if x>=end:return -99.
  var xx=fposmod(x,10)
  if xx<.4 or xx>9.6:return -99.
  if y>6.95 and (xx<.605 or xx>9.395):
   var pair=int(a[4]+a[3]*floor_no+floori(x/10))
   if opened.has(pair*2+(1 if xx>5. else 0)):return -99.
  if xx>.68 and xx<1.64 and y>=3.99 and y<=6.18:return -99.
  if xx>1.79 and xx<8.97 and ((y>.42 and y<2.3) or (y>3.28 and y<5.17) or (y>6.09 and y<7.96)):return -99.
  return z
 if garden_at(p)>=0:return .024
 if boundary17.solid(Vector2(p.x,p.y)):return -99.
 if p.y< -168.54 or old.y< -168.54:
  var street=district.walk_height(p,old)
  if street!=-98.:return street
 if old.z-ground.height(old.x,old.y)>.25:return -99.
 if absf(p.x)>448. or absf(p.y)>169.:return -99.
 var xy=Vector2(p.x,p.y)
 if not Geometry2D.is_point_in_polygon(xy,perimeter):return -99.
 for i in bounds.size():
  if bounds[i].has_point(xy) and Geometry2D.is_point_in_polygon(xy,shapes[i]):return -99.
 for r in raw.obstacles:
  if absf(p.x-r[0])<r[2]+.19 and absf(p.y-r[1])<r[3]+.19:return -99.
 return ground.height(p.x,p.y)

func drift(dir):
 if fly:
  player+=dir
  player.z=clampf(player.z,maxf(.1,ground.height(player.x,player.y)),185)
  return
 var steps=maxi(1,ceili(dir.length()/.085))
 for part in steps:
  for axis in 2:
   if absf(dir[axis])<.00001:continue
   var dest=player
   dest[axis]+=dir[axis]/steps
   var z=surface(dest,player)
   if z>=-.005 and absf(z-player.z)<.33:
    player=dest
    player.z=z

func check_entries22(problems):
 var routes=side_doors.duplicate()
 for i in zones.size():
  var r=zones[i]
  routes.append([i,Vector3(r[3],r[4],0),Vector3(r[5],r[6],0)])
 var passed=0
 for row in routes:
  var i=row[0]
  var at=row[1]
  var dir=row[2]
  # Approach the library beside the statue on its central axis.
  var offset=Vector3(1.85,0,0) if i==0 else Vector3.ZERO
  warp(at+dir*6.+offset,rad_to_deg(atan2(-dir.x,-dir.y)),0)
  mode="walk"
  var start=player
  drift(-dir*6.6)
  update_view()
  var point=player
  if outer!=i or surface(start,start)<-.005 or point.distance_to(start)<2.5:
   problems.append(["approach22",i,at,start,point,outer])
   continue
  wings4.test_key(KEY_E)
  if zone!=i:
   problems.append(["threshold22",i,zone])
   continue
  wings4.test_key(KEY_F)
  wings4.test_key(KEY_E)
  drift(Vector3(0,3.44,0))
  update_view()
  if not wings4.active or wings4.bay!=0:problems.append(["firstRoom22",i])
  wings4.test_key(KEY_X)
  if zone!=-1 or point.distance_to(player)>.015 or outer!=i:problems.append(["return22",i,player,point])
  else:passed+=1
 var taught=0
 for a in wings:
  var door=Vector3(a[1]-2.,a[2]+14.2,0.)
  warp(door,180,0)
  mode="walk"
  drift(Vector3(0,-4.5,0))
  drift(Vector3(3.05,0,0))
  update_view()
  if nearby<0 or surface(door,door)<-.005:
   problems.append(["academy22",door,player,nearby])
   continue
  if not opened.has(nearby):wings4.test_key(KEY_E)
  drift(Vector3(0,-2.67,0))
  update_view()
  if absf(player.y-a[2]-7.03)>.08:problems.append(["class22",a,player])
  drift(Vector3(0,2.67,0))
  update_view()
  if opened.has(nearby):wings4.test_key(KEY_E)
  drift(Vector3(-3.05,0,0))
  drift(Vector3(0,4.5,0))
  if Vector2(player.x-door.x,player.y-door.y).length()>.05:problems.append(["academyReturn22",a,player])
  else:taught+=1
 print("ACCESS22 approaches ",passed," / ",routes.size()," teaching blocks ",taught," / ",wings.size())
func closest_hall(p):
 if zone>=0 or fly or p.z>maxf(.8,ground.height(p.x,p.y)+.26):return -1
 for d in side_doors:
  if Vector2(p.x-d[1].x,p.y-d[1].y).length()<4.5:return d[0]
 for j in zones.size():
  var f=zones[j]
  if absf(p.x-f[3])<4.6 and absf(p.y-f[4])<4.6:return j
 return -1

func visit(i,from_map=false):
 var loc=zones[i]
 if from_map and zone==i and exterior_pose!=null:
  pass
 elif from_map:
  var dir=Vector3(loc[5],loc[6],0)
  var out=Vector3(loc[3],loc[4],0)
  for step in [2.15,1.0,.0,3.6]:
   zone=-1
   var opt=out+dir*step
   if surface(opt,opt)>-.05:
    out=opt
    break
  exterior_pose=[out,rad_to_deg(atan2(dir.x,dir.y)),0.]
 else:
  exterior_pose=[player,rad_to_deg(yaw)+180.,0.]
 warp(Vector3(loc[10],loc[11]-loc[8]*.5+1.46,loc[12]),0,3)
 zone=i
 if not scan and not verify:open_panel("walk")
 else:mode="walk"
 play_sfx("slide")
 faded=0
 update_view()

func leave():
 if zone<0:return
 var ret=exterior_pose
 warp(ret[0],ret[1],ret[2])
 play_sfx("slide")

func action():
 if has5 and field6.action():return
 if yard>=0:visit(yard,true)
 elif wings4.active:wings4.action()
 elif zone>=0:leave()
 elif outer>=0:visit(outer)
 else:toggle_door(nearby)

func update_view():
 var bob_y=0.
 if moving and not sitting and not fly:bob_y=.019*sin(bob*2.)
 var head=1.611+bob_y
 if sitting:head=1.192
 rig.position=v3(player)+Vector3.UP*head
 rig.rotation=Vector3(pitch,-yaw,0)
 if shift23>0.:
  rig.position.y+=.079*shift23
  rig.rotation.x-=deg_to_rad(11.30)*shift23
  rig.set_frustum(.05*lerpf(.9754655,20.25/29.,shift23),Vector2(.0,.05*.161*36./29.*shift23),.05,3660.)
 lake_view()
 sun.directional_shadow_max_distance=(910 if fly else (347 if reflect_state else 253)) if quality else 127
 if fly:
  inside=-1
  nearby=-1
  chair=null
 else:
  inside=room_at(player)
  nearby=-1
  chair=null
  var pt=v3(player)
  var best=2.28
  if not sitting:
   for i in doors.size():
    var dist=(field6.original[i] if has5 else doors[i].position).distance_to(pt)
    if dist<best:
     best=dist
     nearby=i
   if inside!=-1:
    var r=rooms[inside]
    var d=1.75
    for xx in 7:
     for yy in SEAT_Y:
      var pos=Vector3(r[1]+2.665+.982*xx,r[2]+yy,r[3])
      var delta=pos-player
      var penalty=delta.length()-.33*Vector3(sin(yaw),cos(yaw),0).dot(delta.normalized())
      if penalty<d:
       d=penalty
       chair=pos
 outer=closest_hall(player)
 if has5:
  field6.sync()
  library.update_state()
  class5.follow5()
  swap8.sync(self)
  var now7=preview7 and inside==5 and zone<0 and not fly
  if now7!=focused7:
   focused7=now7
   set_sun(mood)
   sky_env.ssao_radius=.62 if focused7 else 1.65
   sky_env.ssao_intensity=3.65 if focused7 else 3.2
   sky_env.glow_enabled=focused7
   sky_env.glow_intensity=.34
   sky_env.glow_bloom=.024
   sky_env.glow_hdr_threshold=1.35
  if focused7:sun.directional_shadow_max_distance=37.
 var yid=garden_at(player) if not fly and zone<0 and player.z<.33 else -1
 yard=yid/2 if yid>=0 else -1
 yard_level=yid%2
 if wings4.active:
  wings4.update()
  last_room=-2
  return
 if fine.kind!="":
  for lamp in room_light:lamp.visible=false
  last_room=-2
  return
 if zone>=0:
  if zone==0 and has5:
   last_room=-2
   return
  var loc=zones[zone]
  for i in 2:
   var lamp=room_light[i]
   lamp.visible=true
   lamp.position=v3(player)+Vector3(0,minf(3.44,loc[9]-.66),3.77 if i==0 else -3.77)
   lamp.omni_range=11.0
   lamp.light_energy=2.1
  last_room=-2
  return
 if inside!=last_room:
  for k in 2:
   room_light[k].omni_range=5.15
   room_light[k].light_energy=.18
   room_light[k].visible=inside>=0
   if inside>=0:
    var r=rooms[inside]
    room_light[k].position=Vector3(r[1]+2.45+k*4.92,r[3]+2.998,-r[2]-4.23)
  if inside!=-1 and allow_save and not reached.has(str(inside)):
   reached[str(inside)]=true
   var save=FileAccess.open("user://gaodi_rooms10.json",FileAccess.WRITE)
   if save:save.store_string(JSON.stringify(reached))
   if reached.size()==1 or reached.size()==rooms.size():play_sfx("bell")
   notify("已到访   "+room_name(inside)+"     ·     "+str(reached.size())+" / "+str(rooms.size()))
  last_room=inside

func toggle_door(id):
 if id<0 or id>=doors.size():return
 var r=rooms[id/2]
 var x=r[1]+(1.05 if id%2==0 else 8.95)
 if opened.has(id):
  if absf(player.y-r[2]-8.5)<.42 and absf(player.x-x)<.85:
   notify("请先离开门框")
   return
  opened.erase(id)
 else:
  opened[id]=true
 field6.swing(id,opened.has(id))

func seat():
 if sitting:
  player=before_sit
  pitch=-.09
  sitting=false
 elif chair!=null:
  before_sit=player
  player=chair
  yaw=-PI*.5
  pitch=-.37
  sitting=true
 else:return
 update_view()

func change_seat(dx,dy):
 if not sitting or inside<0:return
 var r=rooms[inside]
 var col=0
 for i in SEAT_Y.size():
  if absf(player.y-r[2]-SEAT_Y[i])<.07:col=i
 var row=clampi(roundi((player.x-r[1]-2.665)/.982)+dx,0,6)
 col=clampi(col+dy,0,5)
 player=Vector3(r[1]+2.665+.982*row,r[2]+SEAT_Y[col],r[3])
 update_view()

func show_still(n):
 image_index=posmod(int(n),VISTAS.size())
 still=load("res://album/"+str(image_index)+".png")
 open_panel("album")

func go_to_still():
 var p=VISTAS[image_index]
 if photo_view:camera_view()
 shown=true
 warp(Vector3(p[0],p[1],p[2]),p[3],p[4])
 open_panel("walk")
 hint_time=5.
 notify(CAPTIONS[image_index]+"    ·    C 取景",2.1)

func cap8():
 if background8:return 4
 if mode in ["pause","study8","book5"]:return 20
 if mode=="title9" or mode=="log9" or mode=="end9":return 20
 return 60 if quality==1 else 30

func budget8():
 if scan or verify:return
 Engine.max_fps=cap8()
 get_viewport().disable_3d=mode in ["study8","book5"] or background8

func power8():
 quality=1-quality
 facade18.detail_quality(quality)
 sky_env.ssao_enabled=quality==1
 sky_env.ssr_enabled=false
 district.last=-1
 if not verify:
  get_viewport().use_taa=quality==1
  get_viewport().scaling_3d_scale=1.0 if quality else .75
 budget8()
 update_view()
 notify("高清　·　上限 60 帧" if quality else "省电　·　上限 30 帧，降低三维渲染分辨率",1.8)
 hud.queue_redraw()

func open_panel(what):
 if what!="album":still=null
 mode=what
 budget8()
 if not scan and not verify:Input.mouse_mode=Input.MOUSE_MODE_CAPTURED if mode in ["walk","sprint9"] else Input.MOUSE_MODE_VISIBLE
 hud.queue_redraw()

func _input(ev):
 if mode=="week20":week.handle(ev);return
 if ready_done and not verify and not scan and mode in ["walk","pause"] and ev is InputEventKey and ev.pressed and not ev.echo and ev.physical_keycode==KEY_F2 and not patrol.active:
  story9.title()
  return
 if not ready_done or scan or (verify and not simtest):return
 if mode=="stage15":
  stage15.handle(ev)
  return
 if party.active:
  if ev is InputEventKey and ev.pressed and not ev.echo and ev.physical_keycode in [KEY_F10,KEY_ESCAPE]:
   party.hide_room()
   get_viewport().set_input_as_handled()
  return
 if patrol.active:
  if ev is InputEventKey and ev.pressed and not ev.echo:patrol.key(ev.physical_keycode)
  return
 if ev is InputEventKey and ev.pressed and not ev.echo:
  var code=ev.physical_keycode
  if mode=="walk" and code==KEY_F4 and not ev.alt_pressed:
   race.press(ev.shift_pressed)
   return
  if race.running() and code not in [KEY_ESCAPE,KEY_F11,KEY_P,KEY_F8]:return
  if mode=="walk" and code==KEY_F10:party.show_room();return
  if mode=="walk" and zone>=0 and code==KEY_J and fine.option(self)!="":
   fine.toggle(self)
   return
  if mode=="walk" and code==KEY_J and party.net.joined>0:party.wave=2.;notify("向同学挥手");return
  if mode=="title9" and code==KEY_F5:story9.choose("ride");return
  if mode=="title9" and code==KEY_F3:stage15.enter(self);return
  if code==KEY_F5 and mode=="walk":
   if zone>=0:notify("请先回到校园室外，再按 F5 开始巡逻")
   else:patrol.start()
   return
  if story9.key(code):return
  if district.key(code):return
  if mode=="study8":
   study8.press(self,code)
   return
  if code==KEY_F8 and mode in ["walk","pause"]:
   power8()
   return
  if mode=="pause" and code!=KEY_F11:
   if code==KEY_ESCAPE:open_panel("walk")
   return
  if has5 and library.handle_key(code):return
  if mode=="walk" and code==KEY_O:
   curtains.press(self,ev.shift_pressed)
   return
  if mode=="walk" and sitting and inside>=0 and zone<0 and code==KEY_Z:
   if preview8:kit8.tidy()
   else:notify("按 U 切回新桌椅，即可整理桌面")
   return
  if mode=="walk" and sitting and inside>=0 and zone<0 and code==KEY_R:
   study8.open(self)
   return
  if mode=="walk" and code==KEY_U:
   if swap8.nearby>=0:switch8()
   else:notify("进入任一普通教室后按 U 对比课桌，按 Y 回到 201 室")
   return
  if mode=="walk" and code==KEY_Y and yard<0 and zone not in [5,6]:
   warp(Vector3(115.35,60.05,3.90),-109.,-6.)
   hint_time=14.
   return
  if mode=="walk" and code in [KEY_J,KEY_K]:
   field6.enter(0 if code==KEY_J else 1)
   return
  if code==KEY_I and mode!="album":
   visit(0,true)
   notify("图书馆   ·   靠近书架按 R 阅读",2.7)
   return
  if mode=="walk" and code==KEY_N:
   if ev.shift_pressed:toggle_students()
   else:refresh_students()
   return
  if code==KEY_ESCAPE:
   open_panel("pause" if mode=="walk" else "walk")
   return
  if code==KEY_0:
   warp(Vector3(75,46,0),2,8)
   open_panel("walk")
   notify("书山    ·    沿浅色步道上山")
   return
  if code==KEY_B:
   if mode=="album":open_panel("walk")
   else:show_still(image_index)
   return
  if mode=="album":
   if code==KEY_LEFT:show_still(image_index-1)
   if code==KEY_RIGHT:show_still(image_index+1)
   if code>=KEY_1 and code<=KEY_6:show_still(code-KEY_1)
   if code in [KEY_ENTER,KEY_KP_ENTER]:go_to_still()
   if code!=KEY_F11:return
  if code==KEY_L:
   if mode=="directory":open_panel("walk")
   else:wings4.select_directory()
   return
  if mode=="walk" and code==KEY_Y:
   if yard>=0:enter_yard(yard,1-yard_level)
   elif zone in [5,6]:enter_yard(zone,0)
   return
  if mode=="walk" and zone>=0:
   if code==KEY_X:
    leave()
    return
   if code==KEY_PAGEUP or code==KEY_PAGEDOWN:
    if wings4.active:wings4.step_floor(1 if code==KEY_PAGEUP else -1)
    else:wings4.go(zone,0,0)
    return
   if code==KEY_F:
    if wings4.active:visit(zone,true)
    else:wings4.go(zone,0,0)
    return
  if code==KEY_G:
   open_panel("build" if mode!="build" else "walk")
   return
  if code==KEY_M:
   open_panel("map" if mode!="map" else "walk")
   return
  if code==KEY_F11:
   var win=get_window()
   win.mode=Window.MODE_WINDOWED if win.mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
   return
  if code>=KEY_1 and code<=KEY_9:
   travel(code-KEY_1)
   return
  if mode!="walk":return
  match code:
   KEY_E:action()
   KEY_F:seat()
   KEY_W,KEY_UP:change_seat(-1,0)
   KEY_S,KEY_DOWN:change_seat(1,0)
   KEY_A,KEY_LEFT:change_seat(0,-1)
   KEY_D,KEY_RIGHT:change_seat(0,1)
   KEY_C:camera_view()
   KEY_H:shown=not shown
   KEY_T:set_sun((mood+1)%3);library.update_state();notify(day_names[mood])
   KEY_V:
    if zone>=0:leave()
    if fly:
     warp(before_sit[0],before_sit[1],before_sit[2])
    else:
     if sitting:seat()
     before_sit=[player,yaw,pitch]
     fly=true
     player.z+=29
     pitch=-.51
     update_view()
   KEY_P:mute()
   KEY_R:travel(0)
 if mode=="walk":
  if ev is InputEventMouseMotion and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED:
   yaw+=ev.screen_relative.x*.0021
   pitch=clampf(pitch-ev.screen_relative.y*.0021,-1.49,1.49)
   update_view()
  if ev is InputEventMouseButton and ev.pressed and ev.button_index==MOUSE_BUTTON_LEFT:
   if Input.mouse_mode!=Input.MOUSE_MODE_CAPTURED:Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
   elif race.running():return
   elif story9.use():get_viewport().set_input_as_handled()
   elif field6.active>=0 or field6.portal()>=0:field6.action()
   elif library.enabled:
    library.open_book()
    get_viewport().set_input_as_handled()
   elif nearby>=0 or outer>=0 or wings4.active or yard>=0:action()
   elif sitting or chair!=null:seat()

func refresh_students():
 if library.onseat>=0:library.sit()
 crowd.refresh()
 library.refresh_readers()
 update_view()
 notify("校园里的同学已刷新")
func toggle_students():
 if library.onseat>=0:library.sit()
 crowd.set_enabled(not crowd.enabled)
 update_view()
 notify("已显示同学" if crowd.enabled else "已隐藏同学")

func mute():
 quiet=not quiet
 AudioServer.set_bus_mute(0,quiet)
 notify("声音已关" if quiet else "声音已开")

func stop_sounds():
 story9.fx.stop()
 story9.score.stop()
 for a in music.values():
  a.stop()
  a.stream=null

func _notification(what):
 if what==NOTIFICATION_WM_CLOSE_REQUEST:stop_sounds()
 if not ready_done or verify or scan:return
 if what==NOTIFICATION_APPLICATION_FOCUS_OUT:
  background8=true
  if patrol.active and not patrol.paused:patrol.pause()
  if mode=="sprint9":story9.relay.pause()
  if mode=="walk":open_panel("pause")
  budget8()
  AudioServer.set_bus_mute(0,true)
 if what==NOTIFICATION_APPLICATION_FOCUS_IN:
  background8=false
  budget8()
  AudioServer.set_bus_mute(0,quiet)

func held(a,b):
 return float(Input.is_physical_key_pressed(a))-float(Input.is_physical_key_pressed(b))

func _process(dt):
 if ready_done and mode=="stage15" and not scan and not background8:
  stage15.tick(dt)
  return
 if not ready_done or scan or (verify and not simtest) or mode!="walk":return
 elapsed+=dt
 if is_instance_valid(fine.fan):fine.fan.rotate_y(dt*3.1)
 curtains.advance(dt)
 hint_time-=dt
 faded-=dt
 race.step()
 var local=Vector3(held(KEY_D,KEY_A),held(KEY_W,KEY_S),held(KEY_SPACE,KEY_Q) if fly else 0.)
 if Input.is_physical_key_pressed(KEY_UP):local.y+=1
 if Input.is_physical_key_pressed(KEY_DOWN):local.y-=1
 if race.frozen():local=Vector3.ZERO
 if not sitting:yaw+=held(KEY_RIGHT,KEY_LEFT)*dt*1.86
 var fast=Input.is_physical_key_pressed(KEY_SHIFT)
 var speed=(41. if fast else 16.) if fly else (6.45 if fast else 3.05)
 moving=not sitting and local.length()>.01
 if shift23>0. and (shift23<1. or moving or fly or photo_view or absf(rad_to_deg(yaw)+78.91)>.12 or absf(rad_to_deg(pitch)-11.30)>.12):
  shift23=move_toward(shift23,0.,dt*2.55)
  if shift23==0.:rig.set_perspective(36. if photo_view else 52.,.051,3660.)
 if moving:
  var prior=player
  drift(local.normalized().rotated(Vector3.BACK,-yaw)*minf(dt,.116)*speed)
  if not race.running() and zone<0 and not fly and absf(player.x+28.)<2.92 and player.y>8.48 and player.y<8.95 and prior.y<8.5 and player.z>.60:
   visit(0)
   exterior_pose=[Vector3(-28.,7.72,.722),180.,0.]
   return
  var ds=prior.distance_to(player)
  bob+=ds*3.03
  footsteps+=ds
  if not fly and footsteps>(1.63 if fast else 1.06):
   footsteps=0.
   play_sfx("step")
 update_view()
 hud.queue_redraw()


func exercise():
 if verify:
  if "--books13" in OS.get_cmdline_user_args():
   simtest=true
   preload("res://qa13.gd").new().persistence(self)
   return
  var problems=[]
  var tests=0
  var test12=preload("res://qa12.gd").new()
  swap8.check_meshes(self,problems)
  simtest=true
  for i in rooms.size():
   var r=rooms[i]
   for k in 2:
    var number=i*2+k
    warp(Vector3(r[1]+(1.05 if k==0 else 8.95),r[2]+10.25,r[3]),180,0)
    swap8.check_room(self,i,true,problems)
    if nearby!=number:problems.append(["target",i,k,nearby])
    drift(Vector3(0,-2.43,0))
    if player.y<r[2]+8.55:problems.append(["closed",i,k])
    toggle_door(number)
    if absf(absf(doors[number].rotation.y)-PI*.5)>.001:problems.append(["swing",number])
    drift(Vector3(0,-1.62,0))
    update_view()
    if inside!=i:problems.append(["entry",i,k,player])
    test12.all_rooms(self,i,k,problems)
    swap8.check_room(self,i,true,problems)
    if k==0:
     wings4.test_key(KEY_U)
     swap8.check_room(self,i,false,problems)
     wings4.test_key(KEY_U)
     swap8.check_room(self,i,true,problems)
    drift(Vector3(0,2.76,0))
    update_view()
    if inside!=-1 or player.y<r[2]+9.1:problems.append(["exit",i,k])
    toggle_door(number)
    if absf(doors[number].rotation.y)>.001:problems.append(["shut",number])
    tests+=1
  travel(8)
  swap8.check_restored(self,problems)
  print("DESK8 ",rooms.size()," classrooms, two doorways, U in both directions, mesh restoration")
  for a in wings:
   for j in 4:
    warp(Vector3(a[1]-4.45,a[2]+9.9,FLOOR*j),180,0)
    for v in [Vector3(0,-7,0),Vector3(2.89,0,0),Vector3(0,7,0)]:drift(v)
    if absf(player.z-(j+1)*FLOOR)>.02:problems.append(["stairs",a,j,player])
    for v in [Vector3(0,-7,0),Vector3(-2.89,0,0),Vector3(0,7,0)]:drift(v)
    if absf(player.z-j*FLOOR)>.02:problems.append(["down",a,j,player])
  for i in 9:
   travel(i)
   if surface(player,player)<-.1:problems.append(["warp",i,player])
  for i in [0,29,101,134,198,224]:
   to_room(i)
   var e=InputEventKey.new()
   e.physical_keycode=KEY_E
   e.pressed=true
   _input(e)
   var key=InputEventKey.new()
   key.physical_keycode=KEY_W
   key.keycode=KEY_W
   key.pressed=true
   Input.parse_input_event(key)
   Input.flush_buffered_events()
   for t in 60:_process(.02)
   key=key.duplicate()
   key.pressed=false
   Input.parse_input_event(key)
   Input.flush_buffered_events()
   if inside!=i:problems.append(["walk",i,player,inside])
   var start=player
   e.physical_keycode=KEY_F
   _input(e)
   if not sitting:problems.append(["sit",i,player])
   change_seat(-7,-6)
   for row in 7:
    for col in 6:
     change_seat(0,0 if col==0 else 1)
     if absf(player.x-rooms[i][1]-2.665-row*.982)>.05 or absf(player.y-rooms[i][2]-SEAT_Y[col])>.05:problems.append(["chairs",i,row,col])
    change_seat(1,-6)
   _input(e)
   if player!=start or sitting:problems.append(["stand",i])
  travel(8)
  for xy in [Vector2(-28,-149),Vector2(-12,-149),Vector2(-12,-39),Vector2(5,-39),Vector2(5,-6),Vector2(41,-6),Vector2(41,42),Vector2(94.965,42),Vector2(94.965,63),Vector2(101.55,63),Vector2(101.55,55.9),Vector2(104.44,55.9),Vector2(104.44,63),Vector2(107.05,63)]:
   var dp=xy-Vector2(player.x,player.y)
   drift(Vector3(dp.x,dp.y,0))
   if xy.distance_to(Vector2(player.x,player.y))>.06:problems.append(["route",player,xy])
  update_view()
  if nearby!=10:problems.append(["route door",nearby,player])
  toggle_door(10)
  drift(Vector3(0,-3.2,0))
  update_view()
  if inside!=5 or player.z<3.86:problems.append(["route room",inside,player])
  check_entries22(problems)
  fine.check(self,problems)
  for num in zones.size():
   visit(num,true)
   var r=zones[num]
   drift(Vector3(0,3.2,0))
   if zone!=num or player.y<r[11]-r[8]*.5+4.63:problems.append(["indoor",num,player])
   action()
   if zone>=0 or outer!=num or surface(player,player)<-.01:problems.append(["outside",num,player])
   action()
   if zone!=num:problems.append(["reenter",num])
   leave()
  for lk in raw.links:
   for floor_num in range(5):
    warp(Vector3(lk[0],lk[1]-1.,floor_num*FLOOR),0,0)
    drift(Vector3(0,lk[2]-lk[1]+10.54,0))
    if floor_num==0 and player.y<lk[2]+9.28:problems.append(["bridge",lk[0],floor_num,player])
    if floor_num>0 and (player.y>lk[1] or absf(player.z-floor_num*FLOOR)>.09):problems.append(["missing upper bridge guard",lk[0],floor_num,player])
  print("BRIDGES18 ground crossings 6 / protected upper ends 24")
  for n in VISTAS.size():
   var key=InputEventKey.new()
   key.pressed=true
   key.physical_keycode=KEY_B
   _input(key)
   key.physical_keycode=KEY_1+n
   _input(key)
   if mode!="album" or still==null or image_index!=n:problems.append(["album",n])
   key.physical_keycode=KEY_ENTER
   _input(key)
   if mode!="walk" or absf(surface(player,player)-player.z)>.02:problems.append(["viewpoint",n,player])
   if n==4 and inside!=0:problems.append(["classroom camera",inside])
  wings4.verify_all(problems)
  preload("res://check5.gd").new().verify_library(self,problems)
  field6.test6(problems)
  wings4.test_key(KEY_Y)
  if inside!=5 or not focused7:problems.append("Y / 201")
  swap8.check_room(self,5,true,problems)
  wings4.test_key(KEY_U)
  swap8.check_room(self,5,false,problems)
  if not preview7 or not focused7:problems.append("lighting changed with original desks")
  wings4.test_key(KEY_U)
  swap8.check_room(self,5,true,problems)
  if not preview7 or not focused7:problems.append("lighting changed with new desks")
  print("STUDIO8 201 lighting, Y, U and desk layers")
  test12.check(self,problems)
  preload("res://qa13.gd").new().check(self,problems)
  study8.verify_book(self,problems)
  wings4.test_key(KEY_Y)
  wings4.test_key(KEY_F)
  var index8=kit8.seat_index()
  wings4.test_key(KEY_Z)
  kit8.refresh8(1.)
  if index8<0 or kit8.stores[index8]<.99:problems.append("packing desk")
  wings4.test_key(KEY_A)
  if kit8.seat_index()==index8:problems.append("seat after packing")
  wings4.test_key(KEY_D)
  wings4.test_key(KEY_Z)
  kit8.refresh8(1.)
  if kit8.stores[index8]>.01 or not kit8.packed8.is_empty():problems.append("reset desk")
  wings4.test_key(KEY_F)
  print("DESK8 pack, change seat and restore")
  if cap8()!=60:problems.append("default cap")
  wings4.test_key(KEY_F8)
  if cap8()!=30 or quality!=0:problems.append("low power")
  background8=true
  if cap8()!=4:problems.append("background cap")
  background8=false
  wings4.test_key(KEY_F8)
  if quality!=1:problems.append("restore quality")
  print("CAP8 focus + F8 logic 60/30/4")
  for i in [5,6]:
   visit(i,true)
   for j in 2:
    wings4.test_key(KEY_Y)
    var home=player
    drift(Vector3(8,0,0))
    update_view()
    if yard!=i or yard_level!=j or player.x-home.x<7.95:problems.append(["yard",i,j,player])
    drift(Vector3(0,-9,0))
    if player.y<home.y-2.2:problems.append(["yard wall",i,j])
   action()
   if zone!=i:problems.append(["yard back",zone])
   leave()
  print("QA east courtyards 4 / Y / E / inner wall")
  ground.walk_check(self,problems)
  for v in [[-403.,84.],[-425.,-144.],[403.,82.],[430.,-136.],[66.,98.],[-151.,-34.],[373.,-57.],[-374.,-90.]]:
   if not to_park(v[0],v[1]):problems.append(["ground drop",v])
  preload("res://qa9.gd").new().check(self,problems)
  preload("res://qa10.gd").new().check(self,problems)
  preload("res://qa14.gd").new().check(self,problems)
  simtest=false
  print("QA terrain branches 3 / ground landings 8 and vegetation clearance")
  print("QA ",rooms.size()," rooms ",tests, " door cycles 72 stair flights 9 spawns. W/E/F x 6, 252 seat changes, south gate to 201, venues + bridge checks, 6 album jumps. Errors ",problems.size()," ",problems.slice(0,22))
  get_tree().quit(0 if problems.is_empty() else 3)
  return
 var dir=OS.get_environment("GAODI_TEST_DIR")
 if dir.is_empty():dir="user://"
 for j in 50:
  mode="walk"
  shown=j==0 or j==5
  match j:
   0:travel(0)
   1:warp(Vector3(115.23,61.02,0),-115,-6)
   2:travel(4)
   3:warp(Vector3(18,-115,73),-15,-26);fly=true
   4:warp(Vector3(86,26,0),53,16)
   5:travel(1)
   6:mode="map"
   7:mode="build"
   8:visit(0,true)
   9:visit(8,true)
   10:visit(4,true)
   11:visit(2,true)
   12:warp(Vector3(88,34,0),21,13)
   13:warp(Vector3(121,69,0),46,7)
   14:travel(4);camera_view()
   15:show_still(0)
   16:show_still(4)
   17:go_to_still()
   18:warp(Vector3(71,70,0),-10,14)
   19:warp(Vector3(66,98,0),168,-9)
   20:warp(Vector3(71,86,0),-24,15)
   21:warp(Vector3(80,-76,115),-6,-43);fly=true
   22:warp(Vector3(-353,-48,0),-163,0)
   23:warp(Vector3(52,-40,.909),51.19,3.35);rig.fov=44.92;update_view()
   24:warp(Vector3(-401,108,42),135,-36);fly=true;rig.fov=55.
   25:warp(Vector3(432,101,42),-128,-40);fly=true
   26:warp(Vector3(-424,-150,69),41,-45);fly=true
   27:warp(Vector3(426,-151,70),-28,-46);fly=true
   28:warp(Vector3(-151,-34,0),180,-3)
   29:warp(Vector3(83.6,38.9,0),69.6,9.6);rig.fov=48.65
   30:warp(Vector3(115.25,61.02,0),-118.72,.06);rig.fov=49.4
   31:warp(Vector3(76,39,37),-11,-32);fly=true;rig.fov=57.
   32:wings4.go(0,0,0);shown=true;mode="directory"
   33:wings4.go(0,0,0);yaw=1.29;pitch=-.02;shown=true;update_view()
   34:wings4.go(0,0,0,true);yaw=.44;pitch=-.13;update_view()
   35:wings4.go(7,0,0,true);yaw=-.48;pitch=-.13;update_view()
   36:wings4.go(5,2,1,true);yaw=1.08;pitch=-.061;update_view()
   37:wings4.go(13,0,1,true);yaw=.82;pitch=-.11;update_view()
   38:wings4.go(13,0,0,true)
   39:wings4.go(1,0,1,true);yaw=-.37;pitch=-.159;update_view()
   40:wings4.go(7,0,2,true)
   41:wings4.go(0,0,0);player.x=-7.95;yaw=.16;update_view()
   42:warp(Vector3(-31,-14,0),6.2,9.0);rig.fov=49.
   43:warp(Vector3(254,-161,100),-59,-29);fly=true;rig.fov=54.
   44:warp(Vector3(-281,-130,105),62,-29);fly=true
   45:warp(Vector3(-22,-174,91),-1,-32);fly=true
   46:warp(Vector3(-120,49,0),12,11)
   47:warp(Vector3(-187,19,0),12,12)
   48:enter_yard(5,0);faded=0
   49:warp(Vector3(302,-97,110),-28,-49);fly=true
  hud.queue_redraw()
  for n in 20:await get_tree().process_frame
  await RenderingServer.frame_post_draw
  var im=get_viewport().get_texture().get_image()
  im.save_png(dir.path_join("play"+str(j)+".png"))
  print("CAPTURE ",j," draws ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)," fps ",Engine.get_frames_per_second())
 get_tree().quit()


# Repeatable in-engine tour captured from the same geometry and player controls.
func interp_frame(f,start,end):
 return smoothstep(float(start),float(end),float(f))
func tour():
 music.birds.play()
 shown=false
 for f in 1797:
  if f<108:
   var u=float(f)/108
   rig.fov=54
   warp(Vector3(82+u*4.3,36+u*1.1,0),44+u*17,13-u*2.5)
  elif f<196:
   var u=float(f-108)/88
   warp(Vector3(-20-6*u,-43+6*u,.08),-8+u*5.1,10+u*2)
  elif f<293:
   var u=float(f-196)/97
   rig.fov=41
   warp(Vector3(39+u*3,-39-u*2,.11),47+u*9,3)
  elif f<390:
   rig.fov=56
   var u=interp_frame(f,293,362)
   var t=interp_frame(f,306,364)
   warp(Vector3(118.-u*3.05,63.54-u*.18,0),250-70*t,-4+5*t)
   if f in [313,333,352]:play_sfx("step")
   if f==364:toggle_door(1)
  elif f<514:
   if f==390:shown=true;hint_time=0;faded=0
   var u=interp_frame(f,390,484)
   var t=interp_frame(f,414,507)
   var p=Vector3(114.95+.22*t,63.36-u*4.72,0)
   drift(p-player)
   yaw=deg_to_rad(180+t*63)
   pitch=deg_to_rad(-7*t)
   moving=true
   bob=f*.155
   if f in [412,431,449,469]:play_sfx("step")
   update_view()
  elif f>=1677:
   var u=interp_frame(f,1677,1796)
   rig.fov=53.
   warp(Vector3(255.-64.*u,-160.+31*u,104.-21*u),-59.-7.*u,-27.-3.*u)
   fly=true
   update_view()
  elif f>=1597:
   if f==1597:enter_yard(5,0)
   var u=interp_frame(f,1597,1677)
   yaw=deg_to_rad(76.-38.*u)
   pitch=deg_to_rad(9.+9.*u)
   drift(Vector3(.065,0,0))
   update_view()
  elif f>=1517:
   var k=int((f-1517)/80)
   if f==1517:wings4.go(13,0,k,true)
   var u=clampf((f-1517.-80*k)/80.,0.,1.)
   yaw=deg_to_rad(-42.+59.*u)
   pitch=deg_to_rad(-7.+8.*u)
   drift(Vector3(0,.007,0))
   update_view()
  elif f>=1437:
   if f==1437:wings4.go(7,0,0,true)
   var u=interp_frame(f,1437,1517)
   yaw=deg_to_rad(45.-74.*u)
   pitch=deg_to_rad(-3.-6.*u)
   update_view()
  elif f>=1197:
   if f==1197:
    rig.fov=57.
    wings4.go(0,0,0)
   var u=interp_frame(f,1197,1317)
   var v=interp_frame(f,1322,1408)
   var a=interp_frame(f,1216,1320)
   if f==1197:player.x=-6.
   drift(Vector3(-6.+6.*u-player.x,-1.94+3.89*v-player.y,0))
   yaw=deg_to_rad(78.-78.*a+33.*interp_frame(f,1367,1437))
   pitch=deg_to_rad(-2.-5.*v)
   if f in [1226,1244,1261,1282,1339,1358,1376,1394]:play_sfx("step")
   update_view()
   if f==1312:action()
  elif f>=1090:
   var u=interp_frame(f,1090,1197)
   warp(Vector3(110.-48.*u,-27.+30.*u,47.-11*u),-24.+12.*u,-23.+7.*u)
   fly=true
   update_view()
  elif f>=889:
   if f==889:
    warp(Vector3(74,81,0),-24,17.)
    rig.fov=56.
   var u=clampf((f-889.)/200.,0.,1.)
   var t=smoothstep(0.,1.,u)
   var x=74.-8.*u;var y=81.+17.*u
   drift(Vector3(x-player.x,y-player.y,0))
   yaw=deg_to_rad(-24.+27.*smoothstep(.58,1.,u))
   pitch=deg_to_rad(17.-18.*t)
   bob=(f-889)*.18
   moving=true
   if (f-889)%18==0:play_sfx("step")
   update_view()
  elif f>=771:
   if f==771:
    rig.fov=52.
    warp(Vector3(96.7,76,0),70.5,8.6)
    faded=0
   var u=interp_frame(f,771,888)
   yaw=deg_to_rad(70.5-19.*u)
   pitch=deg_to_rad(8.6+4.8*u)
   drift(Vector3(.035,.015,0))
   update_view()
  elif f>606:
   if f in [607,662,717]:visit({607:4,662:8,717:0}[f],true)
   yaw=deg_to_rad(-12+24.*((f-607)%55)/55.)
   drift(Vector3(0,.039,0))
   update_view()
  else:
   if f==514:shown=false;seat();play_sfx("bell")
   var u=interp_frame(f,518,604)
   yaw=deg_to_rad(-96.-18.*u)
   pitch=deg_to_rad(3.-3.*u)
   update_view()
  hud.queue_redraw()
  await get_tree().process_frame
 stop_sounds()
 for i in 3:await get_tree().process_frame
 get_tree().quit()
