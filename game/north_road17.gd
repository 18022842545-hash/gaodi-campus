extends RefCounted
# The terrain mesh is the same one-metre lattice as Ground.height with a
# 14 mm visual offset. Preserve that offset, and keep the original data on disk.
static func centerline(road,y):
 for i in range(1,road.points.size()):
  var a=road.points[i-1]
  var b=road.points[i]
  if y<=b[1]:return lerpf(a[0],b[0],clampf((y-a[1])/(b[1]-a[1]),0.,1.))
 return float(road.points[-1][0])
static func grade(ground,road):
 var h=ground.heights
 for y in range(41,151):
  var x0=centerline(road,y)
  var profile=.75*smoothstep(43.,64.,float(y))*(1.-smoothstep(123.,147.,float(y)))
  for x in range(floori(x0)-6,ceili(x0)+7):
   var offset=(y+200)*961+x+480
   var edge=smoothstep(4.65,6.05,absf(x-x0))
   h[offset]=lerpf(profile,h[offset],edge)
 ground.heights=h
static func align_tile(ar,ground,road):
 var v=ar[Mesh.ARRAY_VERTEX]
 var norm=ar[Mesh.ARRAY_NORMAL]
 var xmin=road.points[-1][0]-7.
 var xmax=road.points[0][0]+7.
 if v.is_empty():return
 for i in v.size():
  var x=v[i].x
  var y=-v[i].z
  if x<xmin or x>xmax or y<40. or y>151.:continue
  v[i].y=ground.height(x,y)-.014
  norm[i]=Vector3(ground.height(x-1.,y)-ground.height(x+1.,y),2.,ground.height(x,y+1.)-ground.height(x,y-1.)).normalized()
 ar[Mesh.ARRAY_VERTEX]=v
 ar[Mesh.ARRAY_NORMAL]=norm
static func install(g,road):
 var surf=SurfaceTool.new()
 surf.begin(Mesh.PRIMITIVE_TRIANGLES)
 var start=road.points[0][1]
 var finish=road.points[-1][1]+.32
 var step=ceili(finish-start)
 for j in range(step+1):
  var y=minf(finish,start+j)
  var x0=centerline(road,y)
  for k in 9:
   var x=x0+(k-4)*road.width/8.
   surf.set_uv(Vector2((k-4)*.44,(y-start)*.44))
   surf.add_vertex(Vector3(x,g.ground.height(x,y)+.019,-y))
   if k==8 or j==step:continue
   var i=j*9+k
   for offset in [0,9,10,0,10,1]:surf.add_index(i+offset)
 surf.generate_normals()
 var mat=StandardMaterial3D.new()
 mat.albedo_texture=preload("res://art/pave.png")
 mat.albedo_color=Color("c6c4bd")
 mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
 mat.roughness=.89
 var ob=MeshInstance3D.new()
 ob.mesh=surf.commit()
 ob.material_override=mat
 ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 ob.layers=2
 ob.name="NorthRoad691208271"
 g.add_child(ob)