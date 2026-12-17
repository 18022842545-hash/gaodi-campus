extends Node
# 天空复用工程内的 HDR 实拍全景。不另外请求网络资源。
# 云量取自原片的红蓝通道比和亮度，天空散射、薄雾和日轮按 T 选择的时段生成。
const SKY_SHADER = """
shader_type sky;
uniform sampler2D pano : repeat_enable, filter_linear;
uniform vec3 high_color;
uniform vec3 low_color;
uniform vec3 rim_color;
uniform vec3 cloud_dark;
uniform vec3 cloud_light;
uniform vec3 disk_tint;
uniform vec3 sun_dir;
uniform float compensation;
uniform float rain=0.;
uniform float soft_day=0.;
void sky() {
    vec3 dir=EYEDIR;
    float h=max(dir.y,0.);
    vec3 clr=mix(high_color,low_color,exp(-3.4*h));
    clr=mix(clr,rim_color,exp(-9.0*h));
    float facing=max(dot(dir,sun_dir),0.);
    float c2=facing*facing;
    float c4=c2*c2;
    float c8=c4*c4;
    float c16=c8*c8;
    float c32=c16*c16;
    vec2 uv=SKY_COORDS;
    uv.x+=.258;
    // 世界中太阳保持固定，风只移动云层。TIME 周期为 3600 秒。
    uv.x+=sin(TIME*.00523598775)*.048;
    vec3 p=texture(pano,uv).rgb;
    float grey=p.r/max(p.b,.04);
    float detail=smoothstep(.468,.996,grey-.33*exp(-6.*h));
    float lum=smoothstep(.18,1.52,p.g);
    float edge=mix(detail,lum,.21)*smoothstep(.004,.125,h);
    vec3 clouds=mix(cloud_dark,cloud_light,clamp(lum*.67+detail*.33,0.,1.));
    vec3 color=mix(clr,clouds,high_color.r<.02?pow(edge,3.3)*.81:edge);
    color+=disk_tint*(.063*c4+.108*c16+.202*c32*c32);
    if (!AT_CUBEMAP_PASS) {
        float s=max(1.-facing,0.);
        float disc=1.-smoothstep(.00001,.000028,s);
        color+=disk_tint*(disc*3.8+.046/(.015+88.*s))*(1.-edge*.34);
    }
    color=mix(color,vec3(.12,.16,.19),smoothstep(.0,.32,-dir.y));
    vec3 overcast=mix(vec3(.69,.785,.887),vec3(.185,.245,.32),clamp(h*1.45,0.,1.))*(.77+.35*lum);
    vec3 daylight=mix(vec3(.174,.344,.667),vec3(1.43,1.67,1.93),exp(-4.09*h));
    color=mix(color,(daylight*vec3(.73,.82,.96)+.012*edge+.048*c32)*(AT_CUBEMAP_PASS?.21:1.),soft_day);
    COLOR=mix(color,overcast,rain*.95)*compensation;
}
"""
const LAKE_SHADER = """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D reflected_sky : filter_linear, repeat_disable;
uniform sampler2D micro_normal : filter_linear_mipmap, repeat_enable;
uniform bool planar=false;
uniform float rain=0.;
varying vec2 place;
void vertex(){
    place=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
}
void fragment(){
    float t=TIME;
    vec2 uv=place*vec2(.034,.056);
    vec2 wave=texture(micro_normal,uv+vec2(-.007,.009)*t).rg-.5;
    wave+=texture(micro_normal,uv.yx*1.7+vec2(-.015,-.004)*t).gr-.5;
    vec2 swell=vec2(sin(dot(place,vec2(1.91,2.69))+t*1.40+sin(place.y*1.91-t)),
                    sin(dot(place,vec2(2.36,-3.57))-t*1.77+.70*sin(place.x*3.11+t)));
    vec2 slope=(wave*.26+swell*.024)*(1.+rain*.69);
    vec3 up=VIEW_MATRIX[1].xyz;
    vec3 rippled=mat3(VIEW_MATRIX)*normalize(vec3(slope.x,1.,slope.y));
    NORMAL=rippled;
    // Broad falloff towards the wooded east bank, with wind drifting across the shallows.
    float east=smoothstep(77.,146.,place.x+4.8*sin(.26*place.y)+3.7*sin(.11*place.x));
    float eddy=.036*sin(dot(place,vec2(.28,.119))+2.*sin(place.y*.19))+.078*wave.x;
    ALBEDO=mix(vec3(.179,.159,.084),vec3(.089,.063,.011),east)*(1.+eddy);
    ROUGHNESS=.24;
    METALLIC=.08;
    SPECULAR=.092;
    RIM=planar ? 0.0 : .038;
    RIM_TINT=.53;
    EMISSION=vec3(.009,.008,.002);
    if(planar){
        vec2 warp=(rippled-up).xy;
        vec2 sample_uv=vec2(SCREEN_UV.x,1.-SCREEN_UV.y)+warp*vec2(.019,-.094);
        sample_uv.y+=dot(wave,vec2(.009,.021))+.0016*swell.y;
        vec2 blur=vec2(.00031*wave.x,.0015);
        vec3 lake=texture(reflected_sky,sample_uv).rgb*.5
            +.25*texture(reflected_sky,sample_uv+blur).rgb
            +.25*texture(reflected_sky,sample_uv-blur).rgb;
        float viewangle=1.-clamp(dot(rippled,VIEW),0.,1.);
        float q=viewangle*viewangle;
        float fresnel=.067+.386*q*q;
        EMISSION=mix(lake*lake,lake,.32)*vec3(.72,.82,.54)*fresnel;
        ALBEDO=vec3(.081,.101,.033)*(1.-fresnel);
        ROUGHNESS=.182+.09*rain;
        METALLIC=.032;
        SPECULAR=.045;
    }
}
"""
const LEAF_SHADER = """
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
void vertex(){
    vec3 p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    float crown=smoothstep(.18,4.9,VERTEX.y);
    float wind=sin(dot(p.xz,vec2(.29,.175))+1.24*TIME+.115*p.y);
    float ripple=sin(2.79*TIME+dot(p,vec3(1.21,1.73,2.83)));
    VERTEX+=vec3(.94,.095,.34)*((wind*.037+ripple*.009)*crown);
}
void fragment(){
    vec3 foliage=COLOR.rgb*vec3(.819,.859,.649);
    ALBEDO=foliage;
    EMISSION=foliage*.052+vec3(.0016,.003,.002);
    BACKLIGHT=vec3(.12,.21,.069);
    ROUGHNESS=.84;
    SPECULAR=.07;
}
"""
var game
var sky_mat:ShaderMaterial
var quiet_sky:ShaderMaterial
var leaf_mat:ShaderMaterial
var foliage_meshes=[]
var last_tone=-1
var last_quality=-1
var outdoor=false
var base_light:Color
var base_density:float
var base_blur:float

func setup(main):
 game=main
 if game.verify or DisplayServer.get_name()=="headless":
  set_process(false)
  return
 var env:Environment=game.sky_env
 base_light=env.ambient_light_color
 base_density=env.fog_density
 base_blur=game.sun.shadow_blur
 var sky=Sky.new()
 sky.process_mode=Sky.PROCESS_MODE_REALTIME
 sky_mat=ShaderMaterial.new()
 sky_mat.shader=Shader.new()
 sky_mat.shader.code=SKY_SHADER
 sky_mat.set_shader_parameter("pano",load("res://art/clouds.hdr"))
 quiet_sky=ShaderMaterial.new()
 quiet_sky.shader=Shader.new()
 quiet_sky.shader.code=SKY_SHADER.replace("sin(TIME*.00523598775)*.048","0.")
 quiet_sky.set_shader_parameter("pano",load("res://art/clouds.hdr"))
 sky.sky_material=sky_mat
 env.sky_rotation=Vector3.ZERO
 env.sky=sky
 if game.materials.has("water"):
  var water:ShaderMaterial=game.materials.water
  var shader=Shader.new()
  shader.code=LAKE_SHADER
  water.shader=shader
  water.set_shader_parameter("reflected_sky",game.mirror.get_texture())
  water.set_shader_parameter("micro_normal",load("res://art/sand_nor_gl.jpg"))
  water.set_shader_parameter("planar",game.reflect_state)
 leaf_mat=ShaderMaterial.new()
 leaf_mat.shader=Shader.new()
 leaf_mat.shader.code=LEAF_SHADER
 for mesh in game.meshlib.values():
  for i in mesh.get_surface_count():
   if mesh.surface_get_material(i)==game.materials.get("leaves"):
    foliage_meshes.append([mesh,i])
 _process(0.)

func _process(_dt):
 if game==null or sky_mat==null:return
 var i:int=game.mood
 var is_open:bool=game.zone<0 and game.inside<0
 if last_quality!=game.quality:
  last_quality=game.quality
  game.sky_env.sky.process_mode=Sky.PROCESS_MODE_REALTIME if last_quality else Sky.PROCESS_MODE_QUALITY
  game.sky_env.sky.sky_material=sky_mat if last_quality else quiet_sky
  for pair in foliage_meshes:
   pair[0].surface_set_material(pair[1],leaf_mat if game.quality else game.materials["leaves"])
 if last_tone==i and is_open==outdoor:return
 last_tone=i
 outdoor=is_open
 var env:Environment=game.sky_env
 var daylight=i==0
 var morning=i==1
 var c=[
  [Vector3(.014,.117,.426),Vector3(.045,.341,.96),Vector3(.241,.526,.85),Vector3(.224,.374,.542),Vector3(1.16,1.328,1.54),Vector3(.95,.948,.843)],
  [Vector3(.058,.185,.446),Vector3(.517,.755,1.09),Vector3(1.65,1.11,.789),Vector3(.452,.508,.613),Vector3(1.473,1.313,1.218),Vector3(2.,1.35,.81)],
  [Vector3(.056,.116,.272),Vector3(.462,.336,.418),Vector3(1.72,.622,.258),Vector3(.321,.223,.263),Vector3(1.31,.647,.402),Vector3(2.58,1.11,.433)]
 ][i]
 var uniforms=["high_color","low_color","rim_color","cloud_dark","cloud_light","disk_tint"]
 for layer in [sky_mat,quiet_sky]:
  for j in 6:layer.set_shader_parameter(uniforms[j],c[j])
  layer.set_shader_parameter("sun_dir",game.sun.transform.basis.z.normalized())
  layer.set_shader_parameter("compensation",1./maxf(.01,env.background_energy_multiplier))
 env.ambient_light_color=[Color("d8e8fd"),Color("d9e2f7"),Color("eee3ed")][i] if is_open else base_light
 env.ambient_light_energy=([.298,.261,.214][i] if is_open else [.239,.215,.186][i])
 env.fog_density=[.000235,.000367,.000317][i] if is_open else base_density
 game.sun.shadow_blur=(1.59 if daylight else (1.71 if morning else 1.83)) if is_open else base_blur
