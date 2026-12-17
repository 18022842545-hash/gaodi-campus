extends RefCounted
var atlases={}
var uvs
var shader=Shader.new()
var pages=[]
var mats={}
var light_tint=Vector3.ONE
func _init():
 atlases=JSON.parse_string(FileAccess.get_file_as_string("res://atlases.json"))
 uvs=FileAccess.open("res://room_uv.meshdata",FileAccess.READ)
 for i in 6:
  pages.append(load("res://art/lux%d.png"%i))
 shader.code="""shader_type spatial;
render_mode cull_disabled,diffuse_burley,specular_schlick_ggx;
instance uniform float drawn12 : instance_index(0) = 0.0;
uniform sampler2D irr:filter_linear,repeat_disable;
uniform sampler2D paint:source_color,filter_linear_mipmap_anisotropic,repeat_enable,hint_default_white;
uniform sampler2D lux7:filter_linear,repeat_disable;
uniform sampler2D oak7:source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D contact8:filter_linear_mipmap,repeat_disable;
uniform vec3 desk_origin=vec3(-800.);
uniform bool details7=false;
uniform bool wood=false;
uniform bool paving=false;
uniform bool chalk=false;
varying flat float studio;
uniform vec3 tint=vec3(1.);
uniform vec3 sun_tint=vec3(1.);
uniform float rough=.8;
uniform bool wall=false;
uniform bool metal=false;
varying vec3 local;
varying vec3 wpos;
void vertex(){
 studio=distance(MODEL_MATRIX[3].xyz,vec3(106.,3.9,-53.))<.02?1.:0.;
 local=VERTEX;
 wpos=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
 vec3 b=texture(paint,UV).rgb*COLOR.rgb*tint;
 vec3 a=texture(irr,UV2).rgb;
 vec3 indirect=min(3.*a*a,vec3(1.64));
 float outside=wall ? max(smoothstep(-.10,.03,local.z),1.-smoothstep(-9.1,-8.35,local.z)) : 0.;
 float fade=smoothstep(26.,66.,distance(CAMERA_POSITION_WORLD,wpos));
 float weight=max(outside*.76,fade*.85);
 vec3 fill=(vec3(.15,.141,.129)+indirect*vec3(1.17,1.18,1.19))*sun_tint;
 EMISSION=(b*fill+.0065)*(1.-weight);
 ALBEDO=b*mix(.045,1.,weight);
 SPECULAR=.135;
 ROUGHNESS=rough;
 METALLIC=metal?.27:0.;
 if(details7 && studio>.5){
  vec3 a7=texture(lux7,UV2).rgb;
  vec3 ambient=min(3.*a7*a7,vec3(1.55));
  if(wood){
   vec2 st=UV+fract(vec2(floor((local.x+.25)*1.0183)*.363,floor(-local.z*1.45)*.416));
   vec3 grain=texture(oak7,st).rgb;
   b=grain*vec3(1.07,1.095,1.095);
   ROUGHNESS=clamp(.29+grain.g*.36,.29,.51);
  }
  if(paving) {
   float flakes=texture(oak7,local.xz*2.7).g;
   b*=vec3(.88,.897,.936);
   ROUGHNESS=.28+.2*flakes;
  }
  vec3 incoming=(vec3(.051,.052,.054)+ambient*.96)*sun_tint;
  float blend=1.-smoothstep(8.25,10.21,-local.z);
  vec3 diffuse=b*(chalk?.83:.94);
  EMISSION=mix(EMISSION,diffuse*incoming,blend);
  ALBEDO=mix(ALBEDO,diffuse*(.61+.23*clamp(ambient.g*1.5,0.,1.)),blend);
  SPECULAR=wood?.285:(paving?.23:.126);
  METALLIC=metal?.36:0.;
 }
 if(paving && wall && distance(wpos-local,desk_origin)<.065 && local.y<.08){
  float feet=texture(contact8,vec2(local.x,-local.z)*.1).r;
  float m=1.-.69*feet;
  EMISSION*=m;
  ALBEDO*=m;
 }
 float shade=drawn12*(1.-outside)*(1.-fade);
 float depth=smoothstep(.25,8.5,-local.z);
 vec3 attenuation=vec3(1.)-shade*mix(vec3(.64,.61,.56),vec3(.27,.25,.22),depth);
 EMISSION*=attenuation;
 ALBEDO*=attenuation;
 SPECULAR*=1.-.31*shade;
}"""
func place8(at):
 var mm=mats.get("采光教室:tile")
 if mm:mm.set_shader_parameter("desk_origin",at)
func set_day(i):
 light_tint=[Vector3(1.,1.,1.),Vector3(.89,.88,.9),Vector3(.94,.72,.55)][i]
 for m in mats.values():m.set_shader_parameter("sun_tint",light_tint)
func bind(g,id,surf,arr):
 var base=g.material(surf[0])
 if not atlases.has(id):return base
 var n=int(surf[1])
 arr[Mesh.ARRAY_TEX_UV2]=g.read_buffer(uvs,n,PackedVector2Array(),8)
 var key=surf[0]
 if key in ["pane","tube","glass","skyglass"]:return base
 var ref=id+":"+key
 if mats.has(ref):return mats[ref]
 var m=ShaderMaterial.new()
 m.shader=shader
 m.set_shader_parameter("irr",pages[int(atlases[id])])
 if base.albedo_texture:m.set_shader_parameter("paint",base.albedo_texture)
 var a=base.albedo_color.srgb_to_linear()
 m.set_shader_parameter("tint",Vector3(a.r,a.g,a.b))
 m.set_shader_parameter("rough",base.roughness)
 m.set_shader_parameter("wall",id=="采光教室")
 m.set_shader_parameter("metal",key=="steel")
 m.set_shader_parameter("paving",key=="tile")
 m.set_shader_parameter("wood",key=="wood")
 m.set_shader_parameter("chalk",key=="plaster")
 m.set_shader_parameter("lux7",preload("res://art/Room201.png") if id=="采光教室" else preload("res://art/Desks201.png"))
 m.set_shader_parameter("oak7",preload("res://art/oak7.png"))
 m.set_shader_parameter("contact8",preload("res://art/cast8.png"))
 mats[ref]=m
 return m

func apply7(enabled):
 for m in mats.values():m.set_shader_parameter("details7",enabled)
