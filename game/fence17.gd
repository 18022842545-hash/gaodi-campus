extends RefCounted
# The same outline and pickup axes are used for construction and collision.
const OPENING=.404
const BASE=.87
const TOP=2.38
const WIDTH=.036
const LOD=84.
var groups={}
var pieces=0
var bays=[]
var intervals=[]
var ports=[]
var batch_key
var material
var bars
var distant
var g

func prepare(raw,spots):
 for i in range(raw.outline.size()-1):
  var a=Vector2(raw.outline[i][0],raw.outline[i][1])
  var b=Vector2(raw.outline[i+1][0],raw.outline[i+1][1])
  var axis=a.direction_to(b)
  var cuts=[]
  for s in spots:
   var p=Vector2(s.base[0],s.base[1])
   if Geometry2D.get_closest_point_to_segment(p,a,b).distance_to(p)>.1:continue
   var u=axis.dot(p-a)
   var span=2.32
   if s.gate:span=28.35 if s.id=="1" else 4.41
   var lo=u-span
   var hi=u+span
   if s.id=="3":lo=u-16.56
   cuts.append([lo,hi,s])
  cuts.sort_custom(func(l,r):return l[0]<r[0])
  var start=0.
  for cut in cuts:
   line(a+axis*start,a+axis*cut[0])
   var s=cut[2]
   if not s.gate:
    var u=a+axis*cut[0]
    var v=a+axis*cut[1]
    bays.append([u,v,true])
    ports.append((u+v)*.5)
   start=cut[1]
  line(a+axis*start,b)
  if i==5:
   var centre=Vector2(spots[0].base[0],spots[0].base[1])
   var gap=Vector2(13.06,0.)
   intervals.append([a,centre+gap])
   intervals.append([centre-gap,b])
  else:intervals.append([a,b])
func line(a,b):
 var count=maxi(1,roundi(a.distance_to(b)/4.65))
 for j in count:bays.append([a.lerp(b,float(j)/count),a.lerp(b,float(j+1)/count),false])
# Used by surface (substepped pedestrian movement) and can_go (patrol bike).
func blocked(p):
 if absf(p.y)<75. and absf(p.x)<440.:return false
 for seg in intervals:
  if Geometry2D.get_closest_point_to_segment(p,seg[0],seg[1]).distance_squared_to(p)<.51*.51:return true
 return false
func make_material():
 var m=ShaderMaterial.new()
 var shader=Shader.new()
 shader.code="""shader_type spatial;
varying vec3 dims;
varying vec3 loc;
varying vec3 face;
varying float kind;
void vertex(){
 dims=INSTANCE_CUSTOM.xyz;
 kind=INSTANCE_CUSTOM.w;
 loc=VERTEX*dims;
 face=abs(NORMAL);
}
void fragment(){
 vec3 c=COLOR.rgb;
 if(kind>2.5){
  vec2 road=loc.xz;
  float speck=fract(sin(dot(floor(road*68.),vec2(37.13,78.74)))*4349.15);
  float fade=1.-smoothstep(.008,.032,length(fwidth(road)));
  c*=1.+(speck-.5)*.26*fade+.026*cos(5.*road.x+sin(14.*road.y));
 }else if(kind>0.5){
  vec2 p=vec2(face.x>.5?loc.z:loc.x,face.y>.5?loc.z:loc.y);
  bool red=kind<1.5;
  p/=red?vec2(.245,.071):vec2(.21,.064);
  vec2 fw=fwidth(p);
  if(red)p.x+=mod(floor(p.y),2.)*.5;
  vec2 d=.5-abs(fract(p)-.5);
  vec2 edge=smoothstep(vec2(.019,.063)-fw*.5,vec2(.019,.063)+max(fw*.5,vec2(.0001)),d);
  float w=1.-smoothstep(.3,1.,max(fw.x,fw.y));
  float rand=fract(sin(dot(floor(p),vec2(31.13,78.74)))*4349.15);
  c*=1.+(rand-.5)*w*(red?.27:.065);
  c=mix(c,red?vec3(.45,.29,.23):vec3(.32,.27,.20),w*(1.-min(edge.x,edge.y))*.73);
 }
 ALBEDO=c;
 ROUGHNESS=.81;
}"""
 m.shader=shader
 return m
func add(group,at,basis,dims,col,kind=0.):
 group.append([Transform3D(basis*Basis.from_scale(dims),at),Color(col).srgb_to_linear(),Color(dims.x,dims.y,dims.z,kind)])
func flush(parent,group,style,start=0.,end=0.,flat=false):
 if group.is_empty():return
 var mm=MultiMesh.new()
 mm.transform_format=MultiMesh.TRANSFORM_3D
 mm.use_colors=true
 mm.use_custom_data=true
 if flat:
  mm.mesh=QuadMesh.new()
 else:
  mm.mesh=BoxMesh.new()
 mm.instance_count=group.size()
 for i in group.size():
  var part=group[i]
  mm.set_instance_transform(i,part[0])
  mm.set_instance_color(i,part[1])
  mm.set_instance_custom_data(i,part[2])
 # Shared bounds ensure the near/far representations switch together.
 if group.size()>0 and parent.name=="Perimeter17":
  var origin=Vector3(batch_key.x*72.,-1.,-batch_key.y*72.-72.)
  mm.custom_aabb=AABB(origin-Vector3(4,0,4),Vector3(80,5,80))
 var ob=MultiMeshInstance3D.new()
 ob.multimesh=mm
 ob.material_override=style
 ob.visibility_range_begin=start
 ob.visibility_range_end=end
 ob.visibility_range_begin_margin=0.
 ob.visibility_range_end_margin=0.
 if flat or parent.name=="Perimeter17":ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 parent.add_child(ob)
func build(campus):
 g=campus
 material=make_material()
 bars=StandardMaterial3D.new()
 bars.vertex_color_use_as_albedo=true
 bars.roughness=.46
 bars.metallic=.34
 distant=bars.duplicate()
 distant.cull_mode=BaseMaterial3D.CULL_DISABLED
 distant.metallic=0.
 distant.specular_mode=BaseMaterial3D.SPECULAR_DISABLED
 var post={}
 for j in bays.size():
  var a=bays[j][0]
  var b=bays[j][1]
  var l=a.distance_to(b)
  var p=(a+b)*.5
  var tangent=a.direction_to(b)
  var basis=Basis(Vector3.UP,atan2(tangent.y,tangent.x))
  var at=Vector3(p.x,0,-p.y)
  var key=Vector2i(floori(p.x/72.),floori(p.y/72.))
  if not groups.has(key):groups[key]=[[],[],[]]
  var grp=groups[key]
  var blocks=grp[0]
  # Horizontal caps remain visible to map and aerial cameras at grazing projection.
  var cap_basis=basis*Basis(Vector3.RIGHT,-PI*.5)
  add(grp[2],at+Vector3.UP*.872,cap_basis,Vector3(l,.4,.01),"e9d7b5")
  add(grp[2],at+Vector3.UP*.4,basis,Vector3(l-.52,.84,.27),"994637")
  add(grp[2],at+Vector3.UP*.875,basis,Vector3(l-.52,.11,.31),"deceb4")
  add(blocks,at+Vector3.UP*.065,basis,Vector3(l,.19,.344),"514744")
  add(blocks,at+Vector3.UP*.467,basis,Vector3(l,.62,.321),"9f4c3c",1.)
  add(blocks,at+Vector3.UP*.819,basis,Vector3(l,.102,.387),"e7d7ba",2.)
  for edge in [a,b]:
   var code=Vector2i((edge*100.).round())
   if post.has(code):continue
   post[code]=true
   var c=Vector3(edge.x,0,-edge.y)
   add(grp[2],c+Vector3.UP*2.686,cap_basis,Vector3(.723,.723,.01),"f8eedb")
   add(grp[2],c+Vector3.UP*1.29,basis,Vector3(.59,2.58,.55),"e1d2b9")
   add(grp[2],c+Vector3.UP*2.6,basis,Vector3(.71,.18,.7),"eadcc7")
   for t in [[.066,.59,.216,"544c47",0.],[1.277,.55,2.22,"eadcc6",2.],[2.417,.638,.112,"efdfc6",2.],[2.489,.572,.068,"c5b396",0.],[2.56,.615,.089,"ede0c9",2.],[2.64,.723,.092,"f7ebd5",0.]]:
    add(blocks,c+Vector3.UP*t[0],basis,Vector3(t[1],t[2],t[1]),t[3],t[4])
  for h in [.932,TOP-.034]:
   add(grp[2],at+Vector3.UP*h,basis,Vector3(l-.52,.074,.07),"212427")
   add(blocks,at+Vector3.UP*h,basis,Vector3(l-.49,.068,.07),"202325")
  var count=maxi(4,roundi((l-.55)/.139))
  var port=bays[j][2]
  if port:count=28
  for k in count:
   var u=(l-.55)*((k+.5)/count-.5)
   if port:u=signf(k-13.5)*lerpf(OPENING*.5,l*.5-.37,(absf(k-13.5)-.5)/13.)
   var center=at+basis.x*u+Vector3.UP*1.64
   add(grp[1],center,basis,Vector3(WIDTH,1.424,WIDTH),"202327")
   if k%3==0:add(grp[2],center,basis,Vector3(.092,1.424,.032),"272b2e")
   pieces+=1
 var root=Node3D.new()
 root.name="Perimeter17"
 g.add_child(root)
 for key in groups:
  batch_key=key
  var group=groups[key]
  flush(root,group[0],material,0.,LOD)
  flush(root,group[1],bars,0.,LOD)
  flush(root,group[2],distant,LOD,0.,true)
 print("FENCE17 bays ",bays.size()," piers ",post.size()," bars ",pieces," groups ",groups.size()," ports ",ports.size())
 groups.clear()
