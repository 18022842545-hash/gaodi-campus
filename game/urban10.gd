extends Node3D
# Architectural detail lives in Blender. Far windows, leaf coverage and light states
# share a handful of materials across whole street blocks.
const CITY="""
shader_type spatial;
render_mode cull_disabled,diffuse_burley,specular_schlick_ggx;
uniform sampler2D mineral:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D rock:source_color,repeat_enable,filter_linear_mipmap;
uniform sampler2D cover:filter_linear,repeat_disable;
uniform float evening=0.;
uniform float rain=0.;
varying vec3 site;
varying vec3 local;
varying vec3 normal_os;
varying flat float seed;
float hash(vec2 p){
 vec3 q=fract(vec3(p.xyx)*.1031);
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
void vertex(){
 local=VERTEX;
 normal_os=NORMAL;
 site=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 seed=hash(MODEL_MATRIX[3].xz);
}
void fragment(){
 vec3 c=pow(max(COLOR.rgb,vec3(0.)),vec3(2.18));
 float group=COLOR.a;
 float view_d=length(CAMERA_POSITION_WORLD-site);
 float lamp=0.;
 float rough=.76;
 float glint=.0;
 vec3 light_color=vec3(1.,.605,.265);
 if(group<.37){
  vec3 dirt=texture(mineral,site.xz*.21).rgb;
  float beds=texture(rock,site.xz*.078).r;
  if(group<.18){
   vec2 cell=fract(site.xz/vec2(.6,.4));
   vec2 fwidths=max(fwidth(cell),vec2(.001));
   vec2 sel=smoothstep(vec2(.0),vec2(.009)+fwidths,min(cell,1.-cell));
   c*=vec3(.67+dirt.r*.74+.31*beds)*(.85+.15*min(sel.x,sel.y));
   rough=.85;
  }else if(group<.28){
   c*=.51+beds*2.4;
  }else{
   float worn=texture(rock,site.xz*.029).r;
   c*=.59+dirt.r*.82+.26*beds+worn*.36;
   rough=.89;
  }
  float ao=texture(cover,vec2(site.x/2048.+.5,site.z/1024.+.5)).r;
  c*=1.-ao*.88;
  float puddle=smoothstep(.08,.39,beds*1.4+dirt.g*.23)*rain;
  c*=1.-puddle*.24;
  rough=mix(rough,.20,puddle);
  glint=.16+puddle*.37;
 }else if(group<.46){
  lamp=.16+evening*3.2+rain*.34;
 }else if(group<.67){
  rough=.21;glint=.57;
  c+=vec3(.026,.055,.068)*(.57+.43*VIEW.y);
  lamp=evening*step(.53,seed)*.32;
 }else if(group<.91 && abs(normal_os.y)<.57){
  vec2 uv=vec2((abs(normal_os.x)>.5?local.z:local.x)/3.38,local.y/3.08);
  vec2 s=fract(uv);
  float rnd=hash(floor(uv)+seed*117.);
  float aa=clamp(fwidth(uv.x)+fwidth(uv.y),.007,.19);
  vec2 d=min(s,1.-s);
  float sill=smoothstep(.11-aa,.11+aa,d.x)*smoothstep(.158-aa,.158+aa,d.y)*step(.5,local.y);
  float pane=smoothstep(.155-aa,.155+aa,d.x)*smoothstep(.2-aa,.2+aa,d.y)*step(.5,local.y);
  float bars=1.-smoothstep(.007,.021+aa,min(abs(.5-s.x),abs(.68-s.y)));
  vec3 room=mix(vec3(.026,.046,.058),vec3(.117,.179,.21),rnd);
  room=mix(room,vec3(.29,.32,.33),bars*.49);
  room*=.77+.23*smoothstep(.16,.80,1.-s.y);
  c*=.79+.17*seed+.06*rnd;
  c=mix(c,vec3(.118,.122,.123),sill);
  c=mix(c,room,pane);
  c*=.7+.30*smoothstep(0.,7.,local.y);
  rough=mix(.79,.265,pane);
  lamp=evening*step(.708,rnd)*pane*(1.-bars)*(.48+.54*seed);
  light_color=mix(vec3(.87,.924,1.),vec3(1.,.59,.25),step(.795,rnd));
  glint=.16+.22*pane;
 }
 ALBEDO=c;
 ROUGHNESS=rough;
 SPECULAR=.14+glint;
 EMISSION=light_color*lamp;
}
"""
const LEAVES="""
shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform sampler2D sprig : source_color,filter_linear_mipmap,repeat_disable;
uniform bool street=false;
varying vec3 worldpos;
varying vec3 n;
void vertex(){
 worldpos=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 float sway=sin(TIME*1.3+worldpos.x*.93+worldpos.z*.37);
 VERTEX.x+=(street?.004:.0017)*sway*VERTEX.y;
 n=normalize((MODEL_MATRIX*vec4(NORMAL,0.)).xyz);
}
void fragment(){
 vec4 a=texture(sprig,UV);
 ALPHA=a.a;
 ALPHA_SCISSOR_THRESHOLD=.327;
 NORMAL=normalize(mat3(VIEW_MATRIX)*normalize(n+vec3(.0,.87,.0)));
 vec3 leaf=a.rgb*COLOR.rgb*vec3(.638,.745,.592);
 ALBEDO=leaf;
 BACKLIGHT=leaf*.53;
 EMISSION=leaf*.083;
 ROUGHNESS=.86;
 SPECULAR=.052;
}
"""
var g
var data
var asp=ShaderMaterial.new()
var maps=[]
var meshes={}
var roadblock=[]
var cars=[]
var material_set=[]
var gps=[]
var time=0.
var last=-1
var rainy=false
var contact
var planted=0
var lamp_halves=[]
var glints=[]
var trees=[]
var mobile=false
var last_outside=false
var courtyard_light=false
var tour_id=-1
var can_walk=false
var weather
var shadow_weight=.55

func setup(main):
 g=main
 data=JSON.parse_string(FileAccess.get_file_as_string("res://urban10.json"))
 data.instances=data.instances.filter(func(r):return not (r[0] in ["10_bollard","10_lamp","10_sign"] and absf(r[1]+24.)<33. and r[2]<-165. and r[2]>-184.))
 if g.verify or DisplayServer.get_name()=="headless":
  set_process(false)
  return
 contact=g.ground.contact10
 asp.shader=Shader.new()
 asp.shader.code=CITY
 asp.set_shader_parameter("mineral",load("res://art/rough.jpg"))
 asp.set_shader_parameter("rock",load("res://art/ground.jpg"))
 asp.set_shader_parameter("cover",contact)
 var file=FileAccess.open("res://urban10.meshdata",FileAccess.READ)
 for spec in data.meshes:
  var ar=[]
  ar.resize(Mesh.ARRAY_MAX)
  var n=int(spec[1])
  ar[Mesh.ARRAY_VERTEX]=g.read_buffer(file,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_NORMAL]=g.read_buffer(file,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_COLOR]=g.read_buffer(file,n,PackedColorArray(),16)
  if spec[0] in ["10_frontage","10_Roads"]:g.floor19.trim_drive(ar)
  var m=ArrayMesh.new()
  m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
  m.surface_set_material(0,asp)
  meshes[spec[0]]=m
 assert(file.get_position()==file.get_length())
 var grouped={}
 for row in data.instances:
  var k=row[0]
  if k.begins_with("10_tower_") or k.begins_with("10_far_"):
   if posmod(roundi(row[1]*12+row[2]*19),6)!=0:continue
  var scale1=Vector3.ONE
  if row[5] is Array:scale1=Vector3(row[5][0],row[5][2],row[5][1])
  else:scale1*=float(row[5])
  var at=Vector3(row[1],row[3],-row[2])
  if k.begins_with("10_tower_") or k.begins_with("10_far_"):
   scale1.y*=.55
  if k.begins_with("10_house_"):scale1.y*=.38 if row[1]>-50. and row[1]<537. and row[2]>230. and row[2]<493. else .72
  var basis=Basis(Vector3.UP,row[4])*Basis.from_scale(scale1)
  var cell=str(floori(at.x/310.))+"_"+str(floori(at.z/310.))
  var key=k+cell
  if not grouped.has(key):grouped[key]=[k,[],row[6]]
  grouped[key][1].append(Transform3D(basis,at))
 for item in grouped.values():
  var ob=plant(meshes[item[0]],item[1],0.,item[2])
  if item[0] in ["10_Roads","10_frontage"]:ob.layers=2
 for row in data.labels:
  var label=Label3D.new()
  add_child(label)
  label.font=g.hud.font
  label.font_size=82
  label.pixel_size=.0076
  label.outline_size=0
  label.text=row[0]
  label.modulate=Color("f0e4cc")
  label.position=Vector3(row[1],row[3],-row[2])
  label.rotation.y=row[4]+PI
  label.double_sided=false
  label.shaded=true
  label.visibility_range_end=136
 foliage()
 traffic()
 rain_setup()
 skytime(true)
 print("URBAN10 modules ",data.instances.size()," / ",data.meshes.size()," instances of trees ",planted," vehicles ",cars.size())

func plant(mesh,transforms,near_d=0.,far_d=0.):
 var m=MultiMesh.new()
 m.transform_format=MultiMesh.TRANSFORM_3D
 m.mesh=mesh
 m.instance_count=transforms.size()
 for j in transforms.size():m.set_instance_transform(j,transforms[j])
 var o=MultiMeshInstance3D.new()
 o.multimesh=m
 add_child(o)
 o.visibility_range_begin=near_d
 o.visibility_range_end=far_d
 return o

func add_quad(ar,p,q,r,t,tone,origin):
 var pos=[p,q,r,t]
 var uvs=[Vector2(0,1),Vector2(1,1),Vector2(1,0),Vector2(0,0)]
 for j in [0,2,1,0,3,2]:
  ar[0].append(pos[j])
  ar[1].append((pos[j]-origin).normalized())
  ar[2].append(uvs[j])
  ar[3].append(tone*Color(1,1,1,1) if j>1 else tone*Color(.49,.61,.54,1))

func canopy(style,species):
 var rng=RandomNumberGenerator.new()
 rng.seed=species*77+1061
 var ar=[PackedVector3Array(),PackedVector3Array(),PackedVector2Array(),PackedColorArray()]
 var tone=Color(.67+.11*species,.81+.027*species,.78,1.)
 var n=12 if style==0 else (7 if style==1 else 4)
 for j in n:
  var a=float(j)*2.41+species*.714
  var axis=Vector3(cos(a),0.,sin(a))
  var center=Vector3(0,.653,0)
  var across=axis*.448
  var rise=Vector3.UP*.42
  if style==0:
   var u=rng.randf_range(.11,.244)
   if j>7:u*=.53
   center+=axis*u+Vector3.UP*(rng.randf_range(-.1,.085)+(.114 if j>7 else 0.))
   across=Vector3(axis.z,0.,-axis.x)*rng.randf_range(.244,.35)
   rise=Vector3.UP*.289-axis*.118
   if j>=9:rise=axis*.281+Vector3.UP*.107
  else:
   across*=1.16 if style==1 else 1.89
   if style==1:
    across*=.858
    rise+=axis*.213
    center+=axis*.127+Vector3.UP*rng.randf_range(-.126,.064)
   elif j>=n-2:rise=Vector3(axis.z,.135,-axis.x)*.805
   if style==2:
    center.y=.40
    rise.y*=1.36
  add_quad(ar,center-across-rise,center+across-rise,center+across+rise,center-across+rise,tone,Vector3(0,.565,0))
 var a1=[]
 a1.resize(Mesh.ARRAY_MAX)
 a1[Mesh.ARRAY_VERTEX]=ar[0]
 a1[Mesh.ARRAY_NORMAL]=ar[1]
 a1[Mesh.ARRAY_TEX_UV]=ar[2]
 a1[Mesh.ARRAY_COLOR]=ar[3]
 var m=ArrayMesh.new()
 m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a1)
 var shader=ShaderMaterial.new()
 shader.shader=Shader.new()
 shader.shader.code=LEAVES
 shader.set_shader_parameter("sprig",maps[species])
 shader.set_shader_parameter("street",style==0)
 m.surface_set_material(0,shader)
 return m

func branches10():
 var file=FileAccess.open("res://arbor10.meshdata",FileAccess.READ)
 var material=ShaderMaterial.new()
 material.shader=Shader.new()
 material.shader.code="""
shader_type spatial;
render_mode cull_disabled,diffuse_burley;
varying vec3 up;
varying vec3 wood;
void vertex(){
 vec3 w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 vec3 radial=normalize(VERTEX-vec3(0.,.61,0.));
 float k=step(COLOR.r,COLOR.g);
 vec3 shade=mix(vec3(.72,.60,.45),vec3(1.),smoothstep(.21,1.07,VERTEX.y));
 wood=COLOR.rgb*shade*mix(1.,.76+.29*step(.6,VERTEX.y)+.16*radial.y,k);
 up=mat3(MODEL_MATRIX)*normalize(radial+vec3(.0,.94,.0));
 VERTEX.x+=k*.0028*sin(TIME*1.36+w.x*1.13+w.z*.7)*VERTEX.y;
}
void fragment(){
 vec3 n=normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
 if(dot(n,VIEW)<.0)n=-n;
 vec3 n2=normalize(mat3(VIEW_MATRIX)*up);
 float leaf=step(COLOR.r,COLOR.g);
 NORMAL=normalize(mix(n,n2,.81*leaf));
 ALBEDO=wood;
 BACKLIGHT=wood*.31*leaf;
 ROUGHNESS=.75;
 SPECULAR=.074;
}
"""
 var models=[]
 for j in 8:
  var ar=[]
  ar.resize(Mesh.ARRAY_MAX)
  var n=file.get_32()
  var idx=file.get_32()
  ar[Mesh.ARRAY_VERTEX]=g.read_buffer(file,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_COLOR]=g.read_buffer(file,n,PackedColorArray(),16)
  ar[Mesh.ARRAY_INDEX]=g.read_buffer(file,idx,PackedInt32Array(),4)
  var geo=ArrayMesh.new()
  geo.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
  geo.surface_set_material(0,material)
  models.append(geo)
 assert(file.get_position()==file.get_length())
 return models

func foliage():
 var f=FileAccess.open("res://optics10.meshdata",FileAccess.READ)
 f.seek(4096*2048)
 for j in 3:
  var pic=Image.create_from_data(512,512,false,Image.FORMAT_RGBA8,f.get_buffer(512*512*4))
  pic.generate_mipmaps()
  maps.append(ImageTexture.create_from_image(pic))
 var leaves=[]
 for k in 3:
  var l=[]
  for j in 3:l.append(canopy(k,j))
  leaves.append(l)
 var trunk=CylinderMesh.new()
 trunk.height=.53
 trunk.top_radius=.0116
 trunk.bottom_radius=.022
 trunk.radial_segments=7
 trunk.rings=0
 var bark=StandardMaterial3D.new()
 bark.albedo_color=Color("57483a")
 trunk.material=bark
 var buckets={}
 var models=branches10()
 data.trees=data.trees.filter(func(t):return not (absf(t[1])<448. and absf(t[2])<169. or absf(t[1]+24.)<35. and t[2]<-166. and t[2]>-185.))
 for p in data.trees:
  if absf(p[1]-257.)<4.7 and p[2]>31.8 and p[2]<39.5:continue
  if abs(p[1]+288.)<8.7 and p[2]>=41. and p[2]<=200.:continue
  if abs(p[1]-93.886)<.02 and abs(p[2]-48.355)<.02:p[1]=89.2
  if abs(p[1]-99.04)<.02 and abs(p[2]-48.63)<.02:p[1]=101.5
  var kind=p[0]
  if p[1]>-50. and p[1]<537. and p[2]>230. and p[2]<493. and kind in ["forest","grove"] and posmod(roundi(p[1]*4+p[2]*3),9)!=0:continue
  var style=0 if kind in ["avenue","native"] else (2 if kind=="forest" else 1)
  var species=int(p[5])
  var pos=Vector3(p[1],p[3],-p[2])
  var scale1=float(p[4])
  var size=68. if style==0 else 140. if style==1 else 500.
  var key=Vector4i(floori(pos.x/size),floori(pos.z/size),style+(4 if kind=="camp" else 0),species)
  var turn=fposmod(pos.x*2.728+pos.z*.67,TAU)
  var sc=Vector3(.93+.16*cos(turn),1.,.97+.18*sin(turn))*scale1
  var tr=Transform3D(Basis(Vector3.UP,turn)*Basis.from_scale(sc),pos)
  if not buckets.has(key):buckets[key]=[[],[]]
  buckets[key][0].append(tr)
  if style!=2 and kind!="camp":buckets[key][1].append(Transform3D(tr.basis,pos+Vector3.UP*scale1*.257))
  planted+=1
 for key in buckets:
  var group=buckets[key]
  var style=key.z%4
  var ob=plant(leaves[style][key.w],group[0],0.,2900.)
  if style==0:
   var variant=posmod(key.w+key.x-key.y,4)
   plant(models[variant],group[0],0.,114.)
   plant(models[variant+4],group[0],114.,298.)
   ob.visibility_range_begin=298.
   if group[1].size()>0:plant(trunk,group[1],298.,830.)
   continue
  if key.z==5:
   ob.visibility_range_begin=195.
   ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  if style==2:ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  if group[1].size()>0:plant(trunk,group[1],0.,660.)

func traffic():
 var rng=RandomNumberGenerator.new()
 rng.seed=45924
 for route in data.cars:
  var path=Curve3D.new()
  path.bake_interval=1.
  for p in route[1]:path.add_point(Vector3(p[0],p[2],-p[1]))
  var length1=path.get_baked_length()
  for i in int(route[3]):
   var car=MeshInstance3D.new()
   var style=rng.randi_range(0,5)
   if i==1 and route[0]!=691208263:style=6
   car.mesh=meshes["10_car"+str(style)]
   car.visibility_range_end=1130.
   add_child(car)
   var start=(i+rng.randf_range(.23,.77))*length1/int(route[3])
   cars.append([car,path,length1,start,route[2],route[0]])
 move_cars(0.)

func move_cars(dt):
 for entry in cars:
  var car=entry[0]
  var path=entry[1]
  var t=entry[3]
  var current=path.sample_baked(t,true)
  var tangent=path.sample_baked(minf(t+1.44,entry[2]),true)-path.sample_baked(maxf(t-1.44,0.),true)
  var approach=(g.player.x-current.x)*signf(tangent.x)
  var halt=entry[5]==691208263 and not g.fly and g.zone<0 and g.player.y< -167. and g.player.y> -185. and approach>2.2 and approach<7.3
  if not halt:entry[3]=fposmod(t+dt*entry[4],entry[2])
  car.position=current
  car.rotation=Vector3(0.,atan2(-tangent.z,tangent.x),atan2(tangent.y,Vector2(tangent.x,tangent.z).length()))

func skytime(force=false):
 if not g or g.verify or asp.shader==null:return
 var outside=g.zone<0 and g.inside<0
 var idx=int(g.mood)
 var local_sun=outside and idx==0 and not rainy
 if force or idx!=last or outside!=last_outside or local_sun!=courtyard_light:
  if local_sun!=courtyard_light:
   courtyard_light=local_sun
   g.set_sun(idx)
  if local_sun:g.sun.rotation_degrees=Vector3(-44.,114.,0.)
  last=idx
  last_outside=outside
  var env=g.sky_env
  var wet=rainy and outside
  env.ssr_enabled=wet and g.quality
  env.ssr_max_steps=96
  if g.court10:
   g.court10.roughness=.234 if wet else .74
   g.court10.albedo_color=Color("a9b4bc") if wet else Color(1.095,1.091,1.099)
  asp.set_shader_parameter("evening",1. if idx==2 else .0)
  asp.set_shader_parameter("rain",1. if wet else 0.)
  g.ground.floor10.set_shader_parameter("wet",1. if wet else 0.)
  g.air.last_tone=-1
  g.air._process(.0)
  if outside:
   env.ambient_light_color=Color("d6e2ef") if wet else [Color("efece1"),Color("ffe9cb"),Color("ccdcfa")][idx]
   env.ambient_light_energy=.44 if wet else [.56,.41,.347][idx]
   env.fog_density=.00140 if wet else [.000197,.00056,.00044][idx]
   env.fog_light_energy=.73
   env.fog_sky_affect=.056
   env.fog_light_color=Color("aec2ce") if wet else [Color("a8c9df"),Color("ecd8bd"),Color("f3c9bb")][idx]
   g.sun.light_energy=.38 if wet else [1.17,1.56,1.37][idx]
   g.sun.light_angular_distance=1.25 if wet else .48
   g.sun.shadow_blur=1.4
   env.adjustment_saturation=.81 if wet else [.962,.92,.939][idx]
   env.adjustment_contrast=1.006 if idx==0 else 1.015
   env.tonemap_exposure=1.01 if wet else [.95,.90,1.][idx]
   env.glow_enabled=true
   env.glow_intensity=.52 if idx==2 else .32
   env.glow_bloom=.019
   env.glow_hdr_threshold=1.24
  else:
   env.fog_light_energy=1.
   g.sun.light_energy=[1.06,1.16,1.31][idx]
   if g.focused7:g.sun.light_energy=[5.1,3.7,4.03][idx]
   g.sun.light_angular_distance=0.
   env.adjustment_contrast=1.045
   env.adjustment_saturation=.94
   env.tonemap_exposure=.83
   env.fog_sky_affect=.045
   env.glow_enabled=g.focused7
   if g.fine.kind!="" and idx==0:
    g.sun.rotation_degrees=Vector3(-29.,-69. if g.fine.kind=="圆厅饭堂" else 147.,0.)
    g.sun.light_energy=2.74
    g.sun.light_color=Color("fff0de")
    env.ambient_light_color=Color("edece8")
    env.ambient_light_energy=.38
    env.tonemap_exposure=.96
   elif not g.focused7:
    g.sun.rotation_degrees=[Vector3(-54,-19,0),Vector3(-24,66,0),Vector3(-11,-73,0)][idx]
  env.tonemap_mode=Environment.TONE_MAPPER_AGX if local_sun else Environment.TONE_MAPPER_ACES
  if local_sun:
   env.ambient_light_color=Color("e1e8f3")
   env.ambient_light_energy=.31
   env.tonemap_exposure=1.16
   env.adjustment_contrast=1.126
   env.adjustment_saturation=1.026
   env.fog_density=.00034
   env.glow_bloom=.006
   g.sun.light_color=Color("fff0dc")
   g.sun.light_energy=3.94
   g.sun.light_angular_distance=0.
   g.sun.shadow_blur=1.2
  for mat in [g.air.sky_mat,g.air.quiet_sky]:
   mat.set_shader_parameter("soft_day",1. if local_sun else 0.)
   mat.set_shader_parameter("rain",1. if wet else 0.)
  g.materials.water.set_shader_parameter("rain",1. if wet else 0.)
  if weather:weather.emitting=wet
 for o in glints:o.visible=outside and (idx==2 or rainy)

func _process(dt):
 if not g or g.background8:return
 skytime()
 if g.mode in ["walk","title9","talk9","prologue9","sprint9","ride11"]:
  time+=dt
  move_cars(minf(dt,.105))
 if weather:weather.global_position=g.rig.position+Vector3.UP*7.

func walk_height(p,old):
 if p.y>=-168.56 and old.y>=-168.56:return -98.
 var across=p.y<=-168.56 and old.y> -168.56 or p.y> -168.56 and old.y<=-168.56
 if across and absf(p.x-g.boundary17.south.origin.x)>g.boundary17.south.HALF:return -99.
 if p.y> -168.56:return -98.
 if p.x< -436. or p.x>425. or p.y< -204.75:return -99.
 if p.y< -182. and p.y> -185.:
  for x in [-247,-107,62,234,392]:
   if absf(p.x-x)<3.47:return -99.
 if p.y< -197.54 and p.y> -199.3 and absf(p.x+28)>16.:
  var clear=false
  for x in [-57,35,153,-218]:
   if absf(p.x-x)<5.:clear=true
  if not clear:return -99.
 if p.y< -184.75 and p.y> -187.25:
  for x in parked10:
   if absf(x-p.x)<2.69:return -99.
 var idx=floori(p.x/5.)
 for q in barrier10.get(idx,[]):
  if Vector2(p.x,p.y).distance_squared_to(q)<.19:return -99.
 return .13
var parked10=[]
var barrier10={}
func register_site():
 for row in data.instances:
  if row[0].begins_with("10_car"):parked10.append(row[1])
  elif row[0].begins_with("10_lamp") or row[0].begins_with("10_bollard") or row[0].begins_with("10_lantern"):block(row[1],row[2])
 for row in data.trees:
  if row[0]=="avenue":block(row[1],row[2])
func block(x,y):
 if y> -166. or y< -206.:return
 for dx in [-1,0,1]:
  var q=floori(x/5.)+dx
  if not barrier10.has(q):barrier10[q]=[]
  barrier10[q].append(Vector2(x,y))

func key(code):
 if g.mode!="walk":return false
 if code==KEY_F6:
  if g.photo_view:g.camera_view()
  g.warp(Vector3(-29,-190.3,.12),3.1,3.)
  skytime(true)
  g.hint_time=0.
  g.notify("海心路   ·   步行至校门    /    F7  航拍    /    F9  雨景",4.)
  return true
 if code==KEY_F7:
  if g.photo_view:g.camera_view()
  tour_id=posmod(tour_id+1,7)
  var p=[[-142,-258,119.,40,-24.],[307.,-141.,48.,40.,-13.],[-48.,-214.,23.,16.,-9.],[-158.,67.,84.,-20.,-24.],[351.,-222.,112.,-51.,-20.],[40.,-39.,21.,52.,-11.],[-101.,-175.,12.,87.,-5.]][tour_id]
  g.before_sit=[Vector3(-28.,-161.,0.),0.,0.]
  g.warp(Vector3(p[0],p[1],p[2]),p[3],p[4])
  g.fly=true
  g.update_view()
  skytime(true)
  g.notify("校园与街区  %d / 7   ·   F7  换机位    V  返回南门    T  时段    H  隐藏界面"%(tour_id+1),3.1)
  return true
 if code==KEY_F9:
  rainy=not rainy
  skytime(true)
  g.notify("阵雨   ·   室外可见" if rainy else "雨停")
  return true
 return false
func rain_setup():
 weather=GPUParticles3D.new()
 add_child(weather)
 weather.amount=17500
 weather.lifetime=1.28
 weather.local_coords=false
 weather.visibility_aabb=AABB(Vector3(-26,-32,-26),Vector3(54,49,54))
 var p=ParticleProcessMaterial.new()
 p.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
 p.emission_box_extents=Vector3(16.,2.,16.)
 p.direction=Vector3(.12,-1.,.043)
 p.spread=1.25
 p.gravity=Vector3(.8,-2.,.2)
 p.initial_velocity_min=9.
 p.initial_velocity_max=14.
 p.scale_min=.38
 p.scale_max=1.25
 weather.process_material=p
 var stroke=QuadMesh.new()
 stroke.size=Vector2(.009,.139)
 var mat=StandardMaterial3D.new()
 mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
 mat.billboard_mode=BaseMaterial3D.BILLBOARD_FIXED_Y
 mat.albedo_color=Color(.68,.8,.9,.279)
 stroke.material=mat
 weather.draw_pass_1=stroke
 weather.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 weather.emitting=false
