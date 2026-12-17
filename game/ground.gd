extends RefCounted
var heights:PackedFloat32Array
var site
var tiles=[]
var contact10
var floor10
func height(x:float,y:float)->float:
 if absf(x)>479.9 or absf(y)>199.9:return 0.
 var u=x+480.
 var v=y+200.
 var i=int(v)*961+int(u)
 u-=floorf(u)
 v-=floorf(v)
 var z=(1.-maxf(u,v))*heights[i]+maxf(u-v,0.)*heights[i+1]+maxf(v-u,0.)*heights[i+961]+minf(u,v)*heights[i+962]
 if absf(x-66.)<4 and absf(y-98.)<4:
  z+=.36*(1.-smoothstep(2.63,3.39,Vector2(x-66.,y-98.).length()))
 return z
func load_ground(g):
 site=JSON.parse_string(FileAccess.get_file_as_string("res://terrain.json"))
 var f=FileAccess.open("res://elevation.meshdata",FileAccess.READ)
 heights=g.read_buffer(f,961*401,PackedFloat32Array(),4)
 var road=g.boundary17.data.north_road
 preload("res://north_road17.gd").grade(self,road)
 var list=JSON.parse_string(FileAccess.get_file_as_string("res://ground_tiles.json"))
 var sh=Shader.new()
 sh.code="""shader_type spatial;
uniform sampler2D turf:source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D walk:filter_linear_mipmap_anisotropic,repeat_disable;
uniform sampler2D pave:source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D stone:source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D dirt:source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D cover:filter_linear,repeat_disable;
uniform float wet=0.;
varying vec3 pos;
void vertex(){pos=VERTEX;}
void fragment(){
 vec3 grass=texture(turf,UV).rgb;
 vec3 s=texture(turf,UV.yx*.371).rgb;
 vec3 soil=texture(dirt,UV*1.6).rgb;
 vec3 a=mix(grass,s,.31)*mix(vec3(.183,.44,.061),vec3(.425,1.056,.112),COLOR.r);
 a=mix(a,soil*.68,smoothstep(.07,.28,COLOR.g));
 vec3 path=texture(walk,vec2(pos.x/512.,-pos.z/384.)+.5).rgb;
 float edge=min(path.r,min(path.g,path.b));
 vec3 g=texture(pave,UV*1.2).rgb;
 a=mix(a,g*.8,smoothstep(.18,.62,path.b));
 a=mix(a,texture(stone,UV*1.63).rgb*vec3(.88,.76,.62),smoothstep(.16,.72,path.g));
 a=mix(a,vec3(.16,.052,.027)+.21*soil,smoothstep(.13,.67,max(path.r-edge,0.)));
 a=mix(a,g*.76,smoothstep(.22,.75,edge));
 a=mix(a,vec3(.054,.093,.035)*(.79+.43*COLOR.r),COLOR.b);
 float ao=texture(cover,vec2(pos.x/2048.+.5,pos.z/1024.+.5)).r;
 float noise=texture(dirt,pos.xz*.026).r;
 float p=max(max(path.r,path.g),path.b);
 a=mix(a,a*vec3(1.16,1.03,.83),.66*(1.-p));
 a*=mix(.81,1.12,clamp(noise*1.95,0.,1.));
 // Agricultural plots and exposed clay only beyond the simulated campus.
 float belt=smoothstep(230.,300.,abs(pos.z))*smoothstep(.11,.35,soil.g+.21);
 if(belt>.0){
  vec2 field=vec2(pos.x+pos.z*.27,pos.z-pos.x*.18)/vec2(43.,26.);
  float r=fract(sin(dot(floor(field),vec2(13.27,4.81)))*1473.73);
  vec3 crop=mix(vec3(.043,.091,.022),vec3(.256,.235,.074),r)*(.79+.21*sin(field.y*66.));
  float clay=smoothstep(.47,.64,noise*1.6+.19*sin(pos.x*.023)+.24*cos(pos.z*.038));
  float clearing=smoothstep(175.,233.,-pos.z)*smoothstep(-145.,35.,pos.x)*(1.-smoothstep(506.,612.,pos.x))*(1.-smoothstep(486.,592.,-pos.z));
  crop=mix(crop,vec3(.52,.217,.089),clay);
  crop=mix(crop,vec3(.54,.236,.098)*(.76+noise*.68),clearing*(.67+.21*sin(field.y*.84)));
  a=mix(a,crop,belt*.83*(1.-smoothstep(.29,.74,p)));
 }
 if(abs(pos.x)<448. && abs(pos.z)<169.){a=vec3(.163,.195,.105)*(.79+.32*COLOR.r);}
 ALBEDO=a*(1.-.93*ao)*(1.-wet*.12);
 ROUGHNESS=mix(.94,.21,wet*p);
 SPECULAR=.16+.29*wet*p;
}"""
 var mat=ShaderMaterial.new()
 mat.shader=sh
 floor10=mat
 if not g.verify:
  var optical=FileAccess.open("res://optics10.meshdata",FileAccess.READ)
  var bitmap=Image.create_from_data(4096,2048,false,Image.FORMAT_L8,optical.get_buffer(4096*2048))
  contact10=ImageTexture.create_from_image(bitmap)
  mat.set_shader_parameter("cover",contact10)
 for pair in [["turf","ground.jpg"],["walk","paths.png"],["pave","pave.png"],["stone","stone.png"],["dirt","sand.jpg"]]:
  mat.set_shader_parameter(pair[0],load("res://art/"+pair[1]))
 var total=0
 for info in list:
  var n=int(info[0])
  var ni=int(info[1])
  total+=ni
  if g.verify:
   f.seek(f.get_position()+n*48+ni*4)
   continue
  var ar=[]
  ar.resize(Mesh.ARRAY_MAX)
  ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
  ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
  ar[Mesh.ARRAY_INDEX]=g.read_buffer(f,ni,PackedInt32Array(),4)
  preload("res://north_road17.gd").align_tile(ar,self,road)
  var mesh=ArrayMesh.new()
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
  var ob=MeshInstance3D.new()
  ob.mesh=mesh
  ob.material_override=mat
  ob.layers=2
  ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  g.add_child(ob)
  tiles.append(ob)
 if f.get_position()!=f.get_length():push_error("invalid elevation tiles")
 print("TERRAIN ",site.coverage," samples, ",list.size()," tiles, ",total/3," faces")
func walk_check(g,errors):
 for n in 3:
  var p=site.routes[n]
  var t=p[0]
  g.warp(Vector3(t[0],t[1],0),0,0)
  var top=0.
  for s in p:
   var dest=Vector3(s[0],s[1],0)
   var a=dest-g.player
   a.z=0.
   g.drift(a)
   top=maxf(top,g.player.z)
   if Vector2(g.player.x,g.player.y).distance_to(Vector2(dest.x,dest.y))>.19:
    errors.append(["hill",n,g.player,dest]);break
   if absf(g.player.z-height(g.player.x,g.player.y))>.025:errors.append(["height",g.player]);break
  if top<7.55:errors.append(["summit",n,top])
  print("SHUSHAN track ",n," peak ",top)
func forest_mat(local=false):
 var s=Shader.new()
 s.code="""shader_type spatial;
render_mode cull_disabled;
uniform bool distant=false;
uniform sampler2D texture1:source_color,repeat_enable,filter_linear_mipmap;
varying vec3 p;
void vertex(){
 p=VERTEX;
 p.y+=sin(p.x*.48)*sin(p.z*.33)*1.48;
}
void fragment(){
 vec2 uv=vec2(p.x+p.z*.57,p.y-.64*p.z);
 vec3 leaves=texture(texture1,uv*.163).rgb*texture(texture1,p.xz*.027).rgb;
 float d=length(CAMERA_POSITION_WORLD-p);
 if (distant && d<254.)discard;
 float f=smoothstep(210.,1750.,d);
 ALBEDO=mix(COLOR.rgb*(.67+4.1*leaves),vec3(.076,.122,.074),.43+.5*f);
 EMISSION=vec3(.047,.075,.081)*f;
 NORMAL=normalize(mix(NORMAL,(VIEW_MATRIX*vec4(0.,1.,0.,0.)).xyz,.76));
 SPECULAR=.09;
 ROUGHNESS=1.;
}"""
 var m=ShaderMaterial.new()
 m.shader=s
 m.set_shader_parameter("distant",local)
 m.set_shader_parameter("texture1",load("res://art/ground.jpg"))
 return m
