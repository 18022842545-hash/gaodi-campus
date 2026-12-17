extends RefCounted

# Each of the four room meshes also contains a lectern, lights, boards and
# other fittings. Keep those and the window layer's bags in five shared
# meshes. Only one room ever needs a high detail set of desks.
var active=-1
var nearby=-1
var _by_origin={}
var _base=[]
var _trim=[]
var _full=[]
var _full_trim
var _without={}
var _removed={}

func _desk_vertex(p:Vector3,trim:bool)->bool:
 if p.x<=1.8 or p.x>=9. or p.z>=-.60 or p.z<=-7.86 or p.y>=1.16:return false
 if not trim:return true
 # Only the box tops, bottoms and sides of the old edge strips and two
 # sleeves per desk. The bags are in the same surface and keep their faces.
 return absf(absf(p.y-.719)-.0235)<.0001 or absf(absf(p.y-.291)-.2355)<.0001

func add_surface(mesh: ArrayMesh,ar:Array,mat,trim:bool):
 if not _without.has(mesh):
  _without[mesh]=ArrayMesh.new()
  _removed[mesh]=0
 var destination:ArrayMesh=_without[mesh]
 var vertices:PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
 var old=ar[Mesh.ARRAY_INDEX]
 var indexed=old!=null and not old.is_empty()
 var count=old.size() if indexed else vertices.size()
 var keep=PackedInt32Array()
 # Respect class6's existing curtain cutouts and leave UV2 indexing intact.
 for k in range(0,count,3):
  var a:int=old[k] if indexed else k
  var b:int=old[k+1] if indexed else k+1
  var c:int=old[k+2] if indexed else k+2
  if _desk_vertex(vertices[a],trim) and _desk_vertex(vertices[b],trim) and _desk_vertex(vertices[c],trim):continue
  keep.append(a)
  keep.append(b)
  keep.append(c)
 _removed[mesh]+=int((count-keep.size())/3)
 if keep.is_empty():return
 var filtered=ar.duplicate()
 filtered[Mesh.ARRAY_INDEX]=keep
 destination.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,filtered)
 destination.surface_set_material(destination.get_surface_count()-1,mat)

func register_room(node:MeshInstance3D):
 _by_origin[node.position]=node

func setup(g):
 for i in g.rooms.size():
  var window_layer=g.class6.get_child(i)
  var room_layer=_by_origin[window_layer.position]
  _base.append(room_layer)
  _full.append(room_layer.mesh)
  _trim.append(window_layer)
 _full_trim=_trim[0].mesh
 _by_origin.clear()
 g.kit8.visible=false
 g.desk7.visible=false

func _nearest(g)->int:
 if g.fly or g.zone>=0 or g.wings4.active:return -1
 var p=g.player
 var level=g.floor_index(p.z)
 if absf(p.z-level*g.FLOOR)>.48:return -1
 if g.inside>=0:return g.inside
 # Only the classroom immediately across the window or gallery is near.
 for wing in g.wings:
  var y=p.y-wing[2]
  if y< -2.6 or y>12.3:continue
  var bay=floori((p.x-wing[1])/10.)
  if bay>=0 and bay<wing[3]:
   return int(wing[4]+level*wing[3]+bay)
 return -1

func sync(g):
 nearby=_nearest(g)
 var next=nearby if g.preview8 else -1
 var show7=nearby==5 and g.preview7 and not g.preview8
 if g.desk7.visible!=show7:g.desk7.visible=show7
 if next==active:return
 if active>=0:
  _base[active].mesh=_full[active]
  _trim[active].mesh=_full_trim
 active=next
 if active>=0:
  _base[active].mesh=_without[_full[active]]
  _trim[active].mesh=_without[_full_trim]
  g.kit8.position=_base[active].position
 g.kit8.visible=active>=0
 g.daylight.place8(g.kit8.position if active>=0 else Vector3.ONE*-800.)
 g.curtains.swap(active)

func check_meshes(g,problems):
 var expected={"桌椅与教具":11856,"桌椅与教具.001":11724,"桌椅与教具.002":11756,"桌椅与教具.003":11780}
 if _base.size()!=225 or _without.size()!=5:problems.append(["desk count",_base.size(),_without.size()])
 for id in expected:
  var n=_removed.get(g.meshlib[id],-1)
  if n!=expected[id]:problems.append(["original desks",id,n])
 if _removed.get(_full_trim,-1)!=1512:problems.append("class6 desk trim")
 if g.kit8.get_child_count()==0:problems.append("empty kit8")

func check_room(g,id:int,enabled:bool,problems):
 var expected=id if enabled else -1
 if active!=expected or g.preview8!=enabled or g.kit8.visible!=enabled:
  problems.append(["desk activation",id,enabled,active])
 if g.desk7.visible!=(not enabled and id==5):problems.append(["desk7 overlap",id,enabled])
 if enabled and not g.kit8.position.is_equal_approx(_base[id].position):problems.append(["desk origin",id])
 if _base[id].mesh!=(_without[_full[id]] if enabled else _full[id]):problems.append(["desk layer",id,enabled])
 if _trim[id].mesh!=(_without[_full_trim] if enabled else _full_trim):problems.append(["desk trim",id,enabled])

func check_restored(g,problems):
 if active>=0 or g.kit8.visible or g.desk7.visible:problems.append("desk visibility outside")
 for i in _full.size():
  if _base[i].mesh!=_full[i] or _trim[i].mesh!=_full_trim:problems.append(["desk restore",i])
