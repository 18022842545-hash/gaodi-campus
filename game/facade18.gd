extends RefCounted
const FINISH=preload("res://finish18.gdshader")
var styles={}
var overrides={}
var detail_ranges=[]
func detail_quality(level):
 for pair in detail_ranges:
  pair[0].visibility_range_end=pair[1] if level else pair[1]*.7
var replaced=["Outer_07_","Outer_11_","Outer_09_","Outer_15_","Outer_17_","Outer_18_","Outer_19_","Outer_41_","Outer_03_","Outer_04_","Outer_06_","Outer_13_","Outer_23_"]
var active=false
func style(code=-1,hex="ffffff"):
 var k=str(code)+hex
 if not styles.has(k):
  var m=ShaderMaterial.new()
  m.shader=FINISH
  m.set_shader_parameter("base_id",code)
  var c=Color(hex)
  m.set_shader_parameter("base_rgb",Vector3(c.r,c.g,c.b))
  styles[k]=m
 return styles[k]
func prepare():
 active=not OS.get_environment("R18").begins_with("before")
 if active:overrides=JSON.parse_string(FileAccess.get_file_as_string("res://facade18.json"))
func patch(part,surf,ar,mat):
 if not active or not overrides.old.has(part):return mat
 var item=overrides.old[part].get(surf,null)
 if not item:return mat
 if str(item[0])=="skip":return null
 if item.size()>2:
  var ix=PackedInt32Array()
  for p in item[2]:
   for i in range(int(p[0]),int(p[1])):ix.append(i)
  ar[Mesh.ARRAY_INDEX]=ix
 if str(item[0])=="stay":return mat
 return style(int(item[0]),item[1])
func build(g):
 if not active:return
 for o in g.get_children():
  if not o is MeshInstance3D:continue
  if abs(o.position.x+288.)<8.7 and o.position.z<=-41. and o.position.z>=-200. and o.mesh==g.meshlib.get("Pine_Geometry"):o.visible=false
  elif o.mesh==g.meshlib["孔子 · 汉白玉雕像"]:o.visible=false
  elif o.mesh==g.meshlib["博学广场 · 小叶黄杨"]:o.visible=false
  elif o.mesh==g.meshlib["博学广场 · 修剪绿篱"]:o.scale.y=1.28
  elif o.mesh==g.meshlib["治学 · 石刻"] or o.mesh==g.meshlib["治学 · 石刻.001"]:
   o.scale.x=1.07
   o.scale.z=1.02
  elif o.mesh==g.meshlib["Shrub_Geometry"] and abs(o.position.x+28.)<10.8 and abs(o.position.z-108.)<.4:o.visible=false
  elif abs(o.position.x-93.886)<.02 and abs(o.position.z+48.355)<.02:o.position.x=89.2
  elif abs(o.position.x-99.04)<.02 and abs(o.position.z+48.63)<.02:o.position.x=101.5
  elif o.mesh==g.meshlib["抱朴园 · 导览牌"] or o.mesh==g.meshlib["厚积园 · 导览牌"]:o.position+=Vector3(.0,.063,.0)
  elif o.mesh==g.meshlib["学海 • 驳岸山石"]:o.scale.y=.52
 for part in ["孔子像 · 石座","治学 · 石刻","治学 · 石刻.001","陪石","陪石.001","陪石.002","陪石.003"]:
  if not g.meshlib.has(part):continue
  var mesh0=g.meshlib[part]
  for s in mesh0.get_surface_count():
   var tex=mesh0.surface_get_material(s).albedo_texture
   if not tex:continue
   var m=ShaderMaterial.new()
   m.shader=preload("res://granite18.gdshader")
   m.set_shader_parameter("base",tex)
   m.set_shader_parameter("boulder",part!="孔子像 · 石座")
   mesh0.surface_set_material(s,m)
 var materials={"Base":style(),"Glass":style().duplicate(),"Frame":style().duplicate()}
 for role in materials:materials[role].resource_name="M18_"+role
 var f=FileAccess.open("res://facade18.meshdata",FileAccess.READ)
 for row in overrides.items:
  if row.name.begins_with("SM_E_Grove") or row.name.contains("Shrub"):
   row.poses=row.poses.filter(func(t):return not (absf(t[0]-257.)<4.7 and t[1]>31.8 and t[1]<39.5))
  var ar=[]
  ar.resize(Mesh.ARRAY_MAX)
  var n=int(row.n)
  ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
  ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
  ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
  ar[Mesh.ARRAY_INDEX]=g.read_buffer(f,int(row.i),PackedInt32Array(),4)
  var mesh=ArrayMesh.new()
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
  mesh.surface_set_material(0,materials[row.role])
  var inst
  if row.poses.size():
   var mm=MultiMesh.new()
   mm.transform_format=MultiMesh.TRANSFORM_3D
   mm.mesh=mesh
   mm.instance_count=row.poses.size()
   for i in row.poses.size():
    var t=row.poses[i]
    var b=Basis(Vector3.UP,t[3])*Basis.from_scale(Vector3(t[4],t[6],t[5]))
    mm.set_instance_transform(i,Transform3D(b,Vector3(t[0],t[2],-t[1])))
   inst=MultiMeshInstance3D.new()
   inst.multimesh=mm
  else:
   inst=MeshInstance3D.new()
   inst.mesh=mesh
  inst.name=row.name
  var short_detail=inst.name.contains("Mulch") or inst.name.contains("Grove") or inst.name.ends_with("_Shrub") or inst.name.ends_with("_Clipped")
  if short_detail:
   inst.visibility_range_end=172. if inst.name.contains("Mulch") else 305.
   inst.visibility_range_end_margin=12.
   inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  else:inst.visibility_range_end=row.end
  if row.end>0:
   inst.visibility_range_end_margin=8
   inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  if inst.visibility_range_end>0:detail_ranges.append([inst,inst.visibility_range_end])
  if inst.name.begins_with("SM_D_Crown"):inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  g.add_child(inst)
 assert(f.get_position()==f.get_length())
 print("FACADE18 modules ",overrides.items.size()," bytes ",f.get_length())
