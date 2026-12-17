extends Node3D
# No lightmap edits. Standalone shared gallery inserts stay behind existing collision limits.
var bays=0
var planters=0
var inserts=[]
var finishes={}

func finish(g,key):
 if finishes.has(key):return finishes[key]
 var m=g.material(key).duplicate()
 if key=="steel":
  m.albedo_color=Color("d2d7d6")
  m.metallic=.66
  m.roughness=.23
  m.emission_enabled=true
  m.emission=Color(.06,.065,.07)
 elif key=="tube":
  m.emission_energy_multiplier=.54
 else:
  if key=="tile":m.albedo_color=Color("fff8ec")
  m.emission_enabled=true
  m.emission_operator=BaseMaterial3D.EMISSION_OP_MULTIPLY
  m.emission=Color(.21,.196,.173)
 finishes[key]=m
 return m

func setup(g):
 var meta=JSON.parse_string(FileAccess.get_file_as_string("res://corridor6.json"))
 var f=FileAccess.open("res://corridor6.meshdata",FileAccess.READ)
 for model in meta.meshes:
  var mesh=ArrayMesh.new()
  for s in model[1]:
   var n=int(s[1])
   var ar=[]
   ar.resize(Mesh.ARRAY_MAX)
   ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
   ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
   ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
   ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
   mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
   mesh.surface_set_material(mesh.get_surface_count()-1,finish(g,s[0]))
  inserts.append(mesh)
 assert(f.get_position()==f.get_length())
 f.close()
 assert(meta.gallery.size()==g.rooms.size())
 for i in g.rooms.size():
  var r=g.rooms[i]
  for mi in meta.gallery[i]:
   var j=int(mi)
   var o=MeshInstance3D.new()
   o.mesh=inserts[j]
   o.position=Vector3(r[1],r[3],-r[2])
   o.visibility_range_end=59. if j==0 else (48. if j>=4 else 23.)
   o.visibility_range_end_margin=1.6
   if j==0:bays+=1
   if j>=4:planters+=1
   add_child(o)
 print("CORRIDOR6 ",bays," classroom bays / ",planters," bougainvillea boxes / ",get_child_count()," shared instances")
 assert(bays==225)
