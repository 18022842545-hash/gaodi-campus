extends Node3D
# Local overlay for one classroom. Uses the scene sun, GI and shadow maps, never emissive.
func setup(g):
 var meta=JSON.parse_string(FileAccess.get_file_as_string("res://desk7.json"))
 var f=FileAccess.open("res://desk7.meshdata",FileAccess.READ)
 var m=ArrayMesh.new()
 for surface in meta.meshes[0][1]:
  var data=[]
  var k=int(surface[1])
  data.resize(Mesh.ARRAY_MAX)
  data[Mesh.ARRAY_VERTEX]=g.read_buffer(f,k,PackedVector3Array(),12)
  data[Mesh.ARRAY_NORMAL]=g.read_buffer(f,k,PackedVector3Array(),12)
  data[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,k,PackedVector2Array(),8)
  data[Mesh.ARRAY_COLOR]=g.read_buffer(f,k,PackedColorArray(),16)
  m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
  var mat=StandardMaterial3D.new()
  mat.cull_mode=BaseMaterial3D.CULL_DISABLED
  mat.roughness=.49
  mat.metallic_specular=.3
  mat.vertex_color_use_as_albedo=true
  if surface[0]=="desk7_atlas":
   mat.albedo_texture=preload("res://desk7_atlas.png")
   mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
   mat.roughness=.69
  elif surface[0]=="steel":
   mat.metallic=.64
   mat.albedo_color=Color("c0c1b9")
   mat.roughness=.29
  m.surface_set_material(m.get_surface_count()-1,mat)
 assert(f.get_position()==f.get_length())
 f.close()
 var o=MeshInstance3D.new()
 o.mesh=m
 o.position=Vector3(106.,3.9,-53.)
 o.visibility_range_end=22.
 o.visibility_range_end_margin=.5
 add_child(o)
 print("DESK7 ",meta.counts," real-time insert in room 201")
