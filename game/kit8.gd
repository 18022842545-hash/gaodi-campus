extends Node3D

const FINISH = {"Varnish":0.26,"Band":0.31,"Rubber":0.76,"Print":0.68,"Enamel":0.37,"Paper":0.61,"Grip":0.40,"Alloy":0.33}
const GRAIN=preload("res://art/grain8.png")
const PAINT=preload("res://art/grip8.png")
const ATLAS=preload("res://desk7_atlas.png")
const SURFACE=preload("res://art/grain8_r.png")
const RIPPLE=preload("res://art/grain8_n.png")
const AO8=preload("res://art/cast8.png")
var packed8={}
var stores=PackedFloat32Array()
var last_room8=-1
var moving8=false
var mats={}
var game
var tracked=Vector2(-30.,0.)
var pulled=0.
var last_mood=-1
var leg_mats=[]
func setup(g):
 game=g
 stores.resize(42)
 var rows=JSON.parse_string(FileAccess.get_file_as_string("res://kit8.json"))
 var f=FileAccess.open("res://kit8.meshdata",FileAccess.READ)
 var batches={}
 var program=Shader.new()
 program.code="""shader_type spatial;
render_mode cull_disabled,diffuse_burley,specular_schlick_ggx;
instance uniform float drawn12 : instance_index(0) = 0.0;
uniform sampler2D pattern:source_color,filter_linear_mipmap_anisotropic,repeat_enable,hint_default_white;
uniform sampler2D roughmap:filter_linear_mipmap,repeat_enable;
uniform sampler2D ripple:hint_normal,filter_linear_mipmap,repeat_enable;
uniform sampler2D shade_map:filter_linear_mipmap,repeat_disable;
uniform bool supplies=false;
uniform float tidied[42];
uniform bool grain=false;
uniform bool backrail=false;
uniform bool seats=false;
uniform bool patterned=false;
uniform float alloy=0.;
uniform float rough=.45;
uniform vec3 daylight=vec3(1.);
uniform vec2 spot=vec2(-30.,0.);
uniform float move_by=0.;
varying vec3 local;
varying float cleared;
void vertex(){
 float yy=-VERTEX.z;
 int i=clamp(int(round((VERTEX.x-2.22)/.982)),0,6);
 int j=(yy<2.8)?(yy<1.375?0:1):((yy<5.68)?(yy<4.225?2:3):(yy<7.025?4:5));
 cleared=tidied[6*i+j];
 if(supplies && cleared>.0){
  float cy= j==0?1.035:(j==1?1.715:(j==2?3.885:(j==3?4.565:(j==4?6.685:7.365))));
  vec3 centre=vec3(2.22+.982*float(i),.76,-cy);
  vec3 offset=VERTEX-centre;
  float shrink=smoothstep(.04,.98,cleared);
  VERTEX=centre+offset*(1.-shrink)+vec3(.13*cleared,.057*sin(3.14159*cleared),0.);
 }
 if(seats){
  vec2 d=abs(VERTEX.xz-spot);
  bool mine=d.x<.41 && d.y<.36;
  VERTEX.x+=-.033+(mine?move_by:0.);
 }
 local=VERTEX;
}
void fragment(){
 vec3 a=COLOR.rgb;
 if(patterned){
  vec2 st=UV;
  if(backrail)st=vec2(st.x+.085,st.y+.36);
  a*=texture(pattern,st).rgb;
 }
 float z=local.y;
 float distwindow=abs(local.z);
 float lighting=.57+.21*(1.-smoothstep(1.,5.,distwindow))+.16*smoothstep(5.,8.5,distwindow);
 float lower=mix(.41,1.,smoothstep(.02,.85,z));
 float contact=mix(.47,1.,smoothstep(.001,.052,z));
 vec3 n=normalize((INV_VIEW_MATRIX*vec4(NORMAL,0.)).xyz);
 vec3 v=normalize((INV_VIEW_MATRIX*vec4(VIEW,0.)).xyz);
 float facing=clamp(.79+.23*n.y+.11*n.z,.4,1.1);
 float shade=lower*facing*contact;
 vec2 proj=local.xz*vec2(.1,-.1);
 if(!seats && !supplies){
  float tray=1.-smoothstep(.53,.59,abs(fract((local.x-2.22)/.982+.5)-.5)*2.);
  float cavity=smoothstep(.528,.56,z)*(1.-smoothstep(.715,.739,z))*tray;
  float inside=1.-smoothstep(.10,.206,abs(fract((local.x-2.22)/.982+.5)-.5)*.982);
  float col=distwindow<2.8?(distwindow<1.375?1.035:1.715):(distwindow<5.68?(distwindow<4.225?3.885:4.565):(distwindow<7.025?6.685:7.365));
  float inset=1.-smoothstep(.222,.279,abs(distwindow-col));
  float factor=1.-cavity*(.10+inset*(.29+.29*inside));
  a*=factor;
  shade*=mix(.85,1.,smoothstep(.1,.74,z));
 }
 if(seats){shade*=.88;}
 ROUGHNESS=rough;
 METALLIC=alloy;
 SPECULAR=.32;
 vec3 highlight=vec3(0.);
 if(grain){
  vec2 pert=texture(ripple,UV).rg*2.-1.;
  vec3 nn=normalize(n+vec3(pert.x,0.,pert.y)*.49);
  NORMAL=normalize((VIEW_MATRIX*vec4(nn,0.)).xyz);
  float finish=texture(roughmap,UV).r;
  ROUGHNESS=clamp(finish,.18,.47);
  SPECULAR=.45;
  vec3 refl=reflect(-v,nn);
  if(refl.z>.05 && n.y>.85){
   vec3 hit=local+refl*(-local.z/refl.z);
   float dx=abs(mod(hit.x,3.333)-1.666);
   float sky=(1.-smoothstep(1.15,1.59,dx))*smoothstep(.58,1.23,hit.y)*(1.-smoothstep(2.77,3.58,hit.y))*smoothstep(.12,.83,hit.x)*(1.-smoothstep(9.,9.9,hit.x));
   float fres=.031+.63*pow(1.-max(dot(v,nn),0.),4.);
   highlight=vec3(.89,.96,1.)*sky*fres*1.62*clamp(1.32-1.3*finish,.16,1.);
  }
  if(!seats && n.y>.72){
   float shadow=texture(shade_map,proj).g*(1.-cleared);
   a*=1.-.68*shadow;
   highlight*=1.-shadow;
  }
 }
 vec3 attenuation=vec3(1.)-drawn12*mix(vec3(.64,.61,.56),vec3(.27,.25,.22),smoothstep(.25,8.5,distwindow));
 ALBEDO=a*(.395+.235*shade)*attenuation;
 EMISSION=(a*shade*lighting*.49*attenuation+highlight*(1.-.91*drawn12))*daylight;
 SPECULAR*=1.-.34*drawn12;
}"""
 var indices=0
 for row in rows:
  var group=row[0]
  var key=row[1]
  var n=int(row[2])
  if not batches.has(group):batches[group]=ArrayMesh.new()
  var mesh=batches[group]
  var arr=[]
  arr.resize(Mesh.ARRAY_MAX)
  arr[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
  arr[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
  arr[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
  arr[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
  arr[Mesh.ARRAY_INDEX]=g.read_buffer(f,int(row[3]),PackedInt32Array(),4)
  indices+=int(row[3])
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
  var m=ShaderMaterial.new()
  m.shader=program
  m.set_shader_parameter("seats",group=="seats")
  m.set_shader_parameter("supplies",group=="study")
  m.set_shader_parameter("tidied",stores)
  m.set_shader_parameter("shade_map",AO8)
  m.set_shader_parameter("rough",FINISH[key])
  m.set_shader_parameter("grain",key=="Varnish")
  m.set_shader_parameter("backrail",key=="Grip")
  m.set_shader_parameter("patterned",key in ["Varnish","Print","Grip"])
  m.set_shader_parameter("roughmap",SURFACE)
  m.set_shader_parameter("ripple",RIPPLE)
  if key=="Varnish":m.set_shader_parameter("pattern",GRAIN)
  if key=="Print":m.set_shader_parameter("pattern",ATLAS)
  if key=="Grip":m.set_shader_parameter("pattern",PAINT)
  if key=="Alloy":m.set_shader_parameter("alloy",.67)
  mats[group+key]=m
  if group=="seats":leg_mats.append(m)
  mesh.surface_set_material(mesh.get_surface_count()-1,m)
 if f.get_position()!=f.get_length() or indices!=567288:push_error("kit8 data mismatch")
 f.close()
 for name8 in batches:
  var o=MeshInstance3D.new()
  o.mesh=batches[name8]
  o.name=name8
  add_child(o)
 print("KIT8 ",indices/3," triangles / ",mats.size()," finishes")
func seat_index():
 var local_x=game.player.x-position.x
 var local_y=game.player.y+position.z
 var row=clampi(roundi((local_x-2.665)/.982),0,6)
 for i in 6:
  if absf(local_y-game.SEAT_Y[i])<.08:return 6*row+i
 return -1
func tidy():
 if not visible or not game.sitting or game.inside<0:return
 var k=seat_index()
 if k<0:return
 if posmod(k*17,42) in [6,17,29]:
  game.notify("这张桌子已经是空的，按 R 可以打开练习本",1.8)
  return
 var id=game.inside*42+k
 if packed8.has(id):packed8.erase(id)
 else:packed8[id]=true
 game.library.rustle()
 game.notify("已收好桌面物品　·　Z 重新摆好" if packed8.has(id) else "桌上的东西已放回原位",1.4)
 moving8=true
func refresh8(delta):
 var room=game.swap8.active
 var force=last_room8!=room
 if not force and not moving8:return
 last_room8=room
 moving8=false
 for i in 42:
  var target=1. if packed8.has(42*room+i) else 0.
  stores[i]=target if force else move_toward(stores[i],target,delta*3.25)
  if stores[i]!=target:moving8=true
 for m in mats.values():m.set_shader_parameter("tidied",stores)
func _process(delta):
 if not visible or not game:return
 refresh8(delta)
 if last_mood!=game.mood:
  last_mood=game.mood
  var c=[Vector3(1.,.98,.96),Vector3(.96,.946,.95),Vector3(1.,.77,.59)][last_mood]
  for mat in mats.values():mat.set_shader_parameter("daylight",c)
 var before=pulled
 var chair=Vector2(game.player.x-position.x,-game.player.y-position.z)
 var selecting=game.sitting and tracked.distance_to(chair)>.24
 pulled=move_toward(pulled,.038 if game.sitting and not selecting else 0.,delta*.19)
 if selecting and pulled<=0.:
  tracked=chair
  for m in leg_mats:m.set_shader_parameter("spot",tracked)
 if before!=pulled:
  for m in leg_mats:m.set_shader_parameter("move_by",pulled)
