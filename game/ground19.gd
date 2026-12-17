extends RefCounted
# Ground module. World metres in XY, north is -Z in Godot.
var colors={
 "lakeside":"744c4c","tile":"d4b897","soil":"ae7354","hill":"a7a29e","nosing":"777879","road":"bcb4b1","walk":"bdb7b2","old":"c2c1c2","parking":"ada59e",
 "forecourt":"e3dbd1","apron":"e3dbd1","square":"eee9df","paving":"cfc6bb",
 "joint":"b6afa7","bay":"f0efde","red":"bd7976","green":"70a096","key":"b47170",
 "line":"faf8ed","clay":"d3ac90","grass":"707852","track":"af6771"}
var models={}
var dims={}
var mats={}
var batches={}
var clay="--clay19" in OS.get_cmdline_user_args() or OS.has_environment("CLAY19")
func material(key):
 if not mats.has(key):
  var m=StandardMaterial3D.new()
  m.resource_name="Ground19_"+key
  m.albedo_color=Color(colors[key])
  m.roughness=.94
  m.metallic_specular=.16
  if key=="tile":
   var im=Image.create(64,64,false,Image.FORMAT_RGB8)
   im.fill(Color.WHITE)
   im.fill_rect(Rect2i(0,0,2,64),Color("aa9f99"))
   im.fill_rect(Rect2i(0,0,64,2),Color("aa9f99"))
   im.generate_mipmaps()
   m.albedo_texture=ImageTexture.create_from_image(im)
   m.uv1_scale=Vector3(5.,5.,1.)
  if key in ["apron","forecourt","paving","walk","square","road","old","red","green","key","parking","track"]:
   var pavement=ShaderMaterial.new()
   pavement.shader=preload("res://paving23.gdshader")
   pavement.set_shader_parameter("stone",Color(colors[key]))
   pavement.set_shader_parameter("kind",0 if key in ["red","green","key","track"] else (1 if key in ["road","old","parking"] else 2))
   mats[key]=pavement
   return pavement
  mats[key]=m
 return mats[key]
func align_gates(boundary):
 # Shift the physical openings as well as their corresponding wall cutouts.
 # Keep the route, staging point and pickup logic from v17.
 var target={"1":[-23.72,-168.59],"2":[444.4,41.7],"3":[-288.1,166.7]}
 for s in boundary.data.spots:
  if s.gate and target.has(s.id):s.base=target[s.id]
func prepare(raw):
 raw.obstacles=raw.obstacles.filter(func(r):return not (r[2]==r[3] and r[2]<.81 and absf(r[0])<448 and absf(r[1])<169))
 raw.obstacles.append([-140.5,-7.3,.66,1.19])
 for i in 6:
  var a=deg_to_rad(-34.+60.*i)
  raw.obstacles.append([66.+2.35*cos(a),98.+2.35*sin(a),.135,.135])
func skip(n):
 if n.ends_with("_Geometry") or n.begins_with("Live_"):return true
 if n in ["花池与绿岛","庭灯","长椅","北侧球场与练习区","山径 · 林下地被","书山 · 八角凉亭"]:return true
 if n.begins_with("Courts_") or n.begins_with("Hoops_"):return true
 return clay and n in ["Field_39","Goals_39"]
func patch(n,k,ar,m):
 if n=="园路 · 灯与地理园经纬仪":
  var v=ar[Mesh.ARRAY_VERTEX]
  for i in v.size():
   if absf(v[i].x-68.51)<.21 and absf(v[i].z+92)<.21:v[i].y-=2.
  ar[Mesh.ARRAY_VERTEX]=v
 if n=="林荫路及学海" and k in ["grey","pave","stone","walnut","steel"]:return null
 if n=="博学广场 · 弧形主立面" and k in ["pave","grey"]:return null
 if n.begins_with("Outer_") and k=="pave" or n.begins_with("Field_") and k in ["track","turf"]:
  var uv=PackedVector2Array()
  for p in ar[Mesh.ARRAY_VERTEX]:uv.append(Vector2(p.x,-p.z))
  ar[Mesh.ARRAY_TEX_UV]=uv
  return material("old" if k=="pave" else ("track" if k=="track" else "grass"))
 return m
func load_models(g):
 var spec=JSON.parse_string(FileAccess.get_file_as_string("res://models19.json"))
 var f=FileAccess.open("res://models19.meshdata",FileAccess.READ)
 var textures={}
 for k in spec.textures:
  var rec=spec.textures[k]
  f.seek(int(rec[0]))
  var im=Image.new()
  var err=im.load_png_from_buffer(f.get_buffer(int(rec[1])))
  if err!=OK:
   push_error("Ground19 texture "+k)
   continue
  im.generate_mipmaps()
  textures[k]=ImageTexture.create_from_image(im)
 var materials={}
 for k in spec.materials:
  var rec=spec.materials[k]
  var m=StandardMaterial3D.new()
  m.resource_name=k
  var rgb=rec[0]
  m.albedo_color=Color(rgb[0],rgb[1],rgb[2]).linear_to_srgb()
  m.roughness=.86
  if textures.has(rec[1]):
   m.albedo_texture=textures[rec[1]]
   m.albedo_color=Color.WHITE
   if k.contains("Foliage") or k.contains("Impostor") or k in ["Mat_Fence_ChainLink","Mat_Hoop_WhiteNet","M_StoneText","Mat_Hoop_BackboardGlass"]:
    m.cull_mode=BaseMaterial3D.CULL_DISABLED
    m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
    m.alpha_scissor_threshold=.32
    if k.contains("Foliage") or k.contains("Impostor"):
     m.albedo_color=Color.WHITE
     m.emission_enabled=true
     m.emission_texture=m.albedo_texture
     m.emission=Color.BLACK
     m.emission_energy_multiplier=.115
     if k.contains("Impostor"):
      m.emission_energy_multiplier=.025
      m.albedo_color=Color("687467")
     m.metallic_specular=.055
  if rec.size()==4:
   m.metallic=rec[2]
   m.roughness=rec[3]
  materials[k]=m
 for k in spec.models:
  var mesh=ArrayMesh.new()
  dims[k]=spec.models[k].size
  for r in spec.models[k].surfaces:
   f.seek(int(r[1]))
   add_surface(g,f,mesh,int(r[2]),materials[r[0]])
  if k.ends_with("_LOD2") and k.begins_with("Plant_Broadleaf"):
   # A horizontal leaf card keeps edge-on vertical impostors visible from above.
   var ar=[]
   ar.resize(Mesh.ARRAY_MAX)
   var v=PackedVector3Array()
   var uv=PackedVector2Array()
   var norm=PackedVector3Array()
   for xy in [Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0,0),Vector2(1,1),Vector2(0,1)]:
    v.append(Vector3((xy.x-.5)*dims[k][0],dims[k][2]*.77,(xy.y-.5)*dims[k][0]))
    uv.append(xy*.243+Vector2(.253,.253))
    norm.append(Vector3.UP)
   ar[Mesh.ARRAY_VERTEX]=v
   ar[Mesh.ARRAY_NORMAL]=norm
   ar[Mesh.ARRAY_TEX_UV]=uv
   mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
   mesh.surface_set_material(mesh.get_surface_count()-1,materials["Mat_Plant_Foliage_Cutout"])
  models[k]=mesh
func add_surface(g,f,mesh,n,mat):
 var ar=[]
 ar.resize(Mesh.ARRAY_MAX)
 ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
 ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
 ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
 mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
 mesh.surface_set_material(mesh.get_surface_count()-1,mat)
func record(k,p,angle,sc,near,far,cell):
 var tag=k+"_%d_%d"%[floori(p.x/cell),floori(p.z/cell)]
 if not batches.has(tag):batches[tag]=[k,near,far,[]]
 batches[tag][3].append(Transform3D(Basis(Vector3.UP,angle)*Basis.from_scale(sc),p))
var cover23=[]
func approach23(g):
 var grid=SurfaceTool.new()
 grid.begin(Mesh.PRIMITIVE_TRIANGLES)
 grid.set_material(material("paving"))
 for i in 56:
  for j in 30:
   for v in [Vector2.ZERO,Vector2.ONE,Vector2.RIGHT,Vector2.ZERO,Vector2.DOWN,Vector2.ONE]:
    var x=-308.6+(i+v.x)*.5
    var y=111.5+(j+v.y)*.5
    grid.set_normal(Vector3.UP)
    grid.add_vertex(Vector3(x,g.ground.height(x,y)+.078,-y))
 var inst=MeshInstance3D.new()
 inst.mesh=grid.commit()
 inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 g.add_child(inst)
func clear23(g,r):
 var xy=Vector2(r[2],r[3])
 if r[5]>2 and xy.x>-314 and xy.x< -279 and xy.y>105 and xy.y<132:return false
 for d in g.side_doors:
  if Geometry2D.get_closest_point_to_segment(xy,Vector2(d[1].x,d[1].y),Vector2(d[1].x,d[1].y)+Vector2(d[2].x,d[2].y)*9.).distance_to(xy)<2.25:return false
 for z in g.zones:
  var pos=Vector2(z[3],z[4])
  if Geometry2D.get_closest_point_to_segment(xy,pos,pos+Vector2(z[5],z[6])*9.).distance_to(xy)<2.25:return false
 return true
func install(g):
 var data=JSON.parse_string(FileAccess.get_file_as_string("res://plant19.json"))
 data.plants=data.plants.filter(func(r):return clear23(g,r))
 # Leave a three-metre pedestrian opening opposite the south steps of Shitao.
 data.props=data.props.filter(func(r):return not (r[0]=="Prop_Fence_Bay" and absf(r[1]+348.5)<.1 and absf(r[2]-87.)<.1))
 # The chest-level cover in the school-day route must also have a visible trunk.
 data.plants.append(["校道","Plant_Broadleaf_Tall",111.,84.7,g.ground.height(111.,84.7),8.65,.347])
 for pt in [[-318.,116.,6.2],[-326.,122.,7.1],[-331.,113.,6.8]]:
  data.plants.append(["内院","Plant_Broadleaf_Tall",pt[0],pt[1],g.ground.height(pt[0],pt[1]),pt[2],pt[0]])
 for r in data.plants:
  if r[5]<3:continue
  g.saplings.append(Vector3(r[2],r[3],.76))
  if absf(r[3]-68.)<28. and r[2]>75. and r[2]<162.:
   var radius=clampf(r[5]*.035,.105,.305)
   cover23.append(Rect2(r[2]-radius,r[3]-radius,radius*2,radius*2))
  if r[2]==111. and r[3]==84.7:g.raw.obstacles.append([111.,84.7,.30375,.30375])
 if g.verify or DisplayServer.get_name()=="headless":return
 var f=FileAccess.open("res://ground19.meshdata",FileAccess.READ)
 var zones=JSON.parse_string(FileAccess.get_file_as_string("res://surface19.json"))
 for r in zones:
  if r[0]=="clay" and not clay:continue
  var obj=MeshInstance3D.new()
  obj.name="Ground19_"+r[0]
  var mesh=ArrayMesh.new()
  f.seek(int(r[1]))
  add_surface(g,f,mesh,int(r[2]),material(r[0]))
  obj.mesh=mesh
  obj.layers=2
  obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  g.add_child(obj)
 approach23(g)
 load_models(g)
 for r in data.plants:
  var k=r[1]
  var p=Vector3(r[2],r[4],-r[3])
  var tall=r[5]>=3
  for i in (3 if tall else 2):
   var id=k+["","_LOD1","_LOD2"][i]
   if i==2 and not models.has(id):id="Plant_Broadleaf_Round_LOD2"
   if not models.has(id):continue
   var h=r[5]/dims[id][2]
   var wide=h*(1.36 if i==2 else 1.)
   var range_m=([0.,48.,156.,1040.] if tall else [0.,26.,90.])
   if k.begins_with("Plant_Hedge_"):range_m[2]=216.
   record(id,p,r[6],Vector3(wide,h,wide),range_m[i],range_m[i+1],58.)
 for r in data.props:
  var p=Vector3(r[1],r[3],-r[2])
  var sc=Vector3(r[5],r[7],r[6])
  if models.has(r[0]+"_LOD"):
   record(r[0],p,r[4],sc,0.,78.,45.)
   record(r[0]+"_LOD",p,r[4],sc,78.,510.,45.)
  else:record(r[0],p,r[4],sc,0.,315. if r[0].contains("Fence") or r[0].contains("Hoop") else 154.,144.)
 for key in batches:
  var b=batches[key]
  var mm=MultiMesh.new()
  mm.transform_format=MultiMesh.TRANSFORM_3D
  mm.mesh=models[b[0]]
  mm.instance_count=b[3].size()
  for i in mm.instance_count:mm.set_instance_transform(i,b[3][i])
  var obj=MultiMeshInstance3D.new()
  obj.name=key
  obj.multimesh=mm
  if b[0].begins_with("Plant_"):
   var mid=b[3][0].origin
   var corner=Vector3(floorf(mid.x/58.)*58.,-2.,floorf(mid.z/58.)*58.)
   mm.custom_aabb=AABB(corner-Vector3(7,0,7),Vector3(72,28,72))
  if b[0].begins_with("Prop_") and (b[0].ends_with("_LOD") or models.has(b[0]+"_LOD")):
   var q=b[3][0].origin
   mm.custom_aabb=AABB(Vector3(floorf(q.x/45.)*45.-4.,-1.,floorf(q.z/45.)*45.-4.),Vector3(53,20,53))
  obj.visibility_range_begin=b[1]
  obj.visibility_range_end=b[2]
  obj.visibility_range_begin_margin=0.
  obj.visibility_range_end_margin=0.
  if b[1]>90 or b[0].contains("Fence") or b[0].contains("Groundcover"):obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  g.add_child(obj)
 print("GROUND19 ",data.plants.size()," plants / ",batches.size()," batches / ",data.props.size()," props / clay=",clay)
func trim_drive(ar):
 var verts=ar[Mesh.ARRAY_VERTEX]
 for i in range(0,verts.size(),3):
  var c=(verts[i]+verts[i+1]+verts[i+2])/3.
  if c.z>154. and c.z<168.6 and absf(c.x+28.)<14. and c.y<.215:
   for j in 3:verts[i+j].y-=.32
 ar[Mesh.ARRAY_VERTEX]=verts
