extends Node3D
# The new window insert is independent of the original lightmap atlas.
var replacement_count=0
var rod_count=0

func retouch(id,material_id,ar):
 if id=="采光教室" and material_id=="color":
  var p=ar[Mesh.ARRAY_VERTEX]
  var c=ar[Mesh.ARRAY_COLOR]
  for j in p.size():
   if absf(p[j].z)<.15:c[j]=Color("463d35").srgb_to_linear()
  ar[Mesh.ARRAY_COLOR]=c
 elif id.begins_with("桌椅与教具"):
  var v=ar[Mesh.ARRAY_VERTEX]
  if material_id=="color":
   var ix=PackedInt32Array()
   for j in range(0,v.size(),3):
    # Only omit the old folded strips. Preserve every vertex, UV2 and all other triangle indices.
    if v[j].z>-.551 and v[j+1].z>-.551 and v[j+2].z>-.551:
     replacement_count+=1
     continue
    ix.append(j)
    ix.append(j+1)
    ix.append(j+2)
   ar[Mesh.ARRAY_INDEX]=ix
  elif material_id=="steel":
   for j in v.size():
    if v[j].y>3.2 and v[j].z>-.55:
     v[j].y-=.107
     rod_count+=1
   ar[Mesh.ARRAY_VERTEX]=v
  elif material_id=="flag":
   for j in v.size():
    v[j].y=3.382+(v[j].y-3.14)*.59
    v[j].z=-4.26+(v[j].z+4.26)*.59
   ar[Mesh.ARRAY_VERTEX]=v

func setup(g):
 var meta=JSON.parse_string(FileAccess.get_file_as_string("res://class6.json"))
 var f=FileAccess.open("res://class6.meshdata",FileAccess.READ)
 var mesh=ArrayMesh.new()
 for s in meta.meshes[0][1]:
  var n=int(s[1])
  var ar=[]
  ar.resize(Mesh.ARRAY_MAX)
  ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
  ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
  if s[0]=="color":g.curtains.encode(ar)
  elif s[0]=="class6_atlas":
   var empty_uv=PackedVector2Array()
   empty_uv.resize(n)
   ar[Mesh.ARRAY_TEX_UV2]=empty_uv
  var m
  if s[0] in ["class6_atlas","color"]:
   # The original lightmaps supply soft indirect light to the old desks and walls.
   # Use a modest matching fill for this independent insert.
   var sh=Shader.new()
   sh.code="""shader_type spatial;
render_mode cull_disabled;
instance uniform float drawn12 : instance_index(0) = 0.0;
uniform sampler2D paint:source_color,filter_linear_mipmap_anisotropic,repeat_disable,hint_default_white;
varying vec3 loc;
varying flat float cloth;
void vertex(){
 cloth=UV2.x>0.0?1.:0.;
 if(UV2.y>0.){
  VERTEX.x=mix(abs(UV2.x),UV2.y,drawn12);
  if(cloth>.5){
   float hem=clamp(UV.y,0.,1.);
   float bow=sin(3.14159*drawn12)*hem*hem;
   VERTEX.z+=.021*bow*sin(6.2*UV.x+3.*drawn12);
   VERTEX.y-=.019*sin(3.14159*UV.x)*drawn12*hem;
   NORMAL=normalize(NORMAL*vec3(mix(.83,.39,drawn12),1.,1.));
  }
 }
 loc=VERTEX;
}
void fragment(){
 vec3 tone=COLOR.rgb*texture(paint,UV).rgb;
 float near_window=1.-smoothstep(.45,1.32,-loc.z);
 float dim=1.-drawn12*(.51-.25*smoothstep(.3,8.5,-loc.z));
 ALBEDO=tone*.9*dim;
 EMISSION=(tone*(.385+.25*near_window)+.004)*dim;
 if(cloth>.5){
  float u=abs(mod(loc.x-1.772+1.612,3.224)-1.612);
  float sky=(1.-smoothstep(1.24,1.48,u))*smoothstep(.92,1.21,loc.y)*(1.-smoothstep(2.83,3.12,loc.y));
  float bar=1.-smoothstep(.01,.072,abs(mod(u+.3545,.709)-.3545));
  float trim=1.-smoothstep(.006,.024,min(UV.x,1.-UV.x));
  float stitch=1.-smoothstep(.001,.0035,abs(UV.y-.966));
  tone*=1.-.16*trim-.17*stitch;
  float transmission=sky*(1.-.24*bar)*(1.-.26*(1.-smoothstep(.01,.075,abs(loc.y-2.48))));
  ALBEDO=tone*.53;
  EMISSION=tone*(.32+vec3(1.,.96,.84)*.68*transmission);
 }
 ROUGHNESS=.79;
 SPECULAR=.12;
}"""
   m=ShaderMaterial.new()
   m.shader=sh
   if s[0]=="class6_atlas":
    m.set_shader_parameter("paint",preload("res://class6_atlas.png"))
  else:
   m=g.material(s[0])
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
  mesh.surface_set_material(mesh.get_surface_count()-1,m)
  g.swap8.add_surface(mesh,ar,m,true)
 assert(f.get_position()==f.get_length())
 f.close()
 for r in g.rooms:
  var o=MeshInstance3D.new()
  o.mesh=mesh
  o.position=Vector3(r[1],r[3],-r[2])
  o.visibility_range_end=25.
  o.visibility_range_end_margin=.65
  add_child(o)
 print("CLASS6 ",get_child_count()," shared classroom inserts, ",replacement_count," old curtain triangles omitted, ",rod_count," curtain rail vertices lowered")
 assert(replacement_count==4*720)
 assert(rod_count==4*108)
