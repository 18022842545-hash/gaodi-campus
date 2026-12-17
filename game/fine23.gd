extends RefCounted
# Coordinates inside the two detailed rooms use the campus XY convention.
const BASE=1610.
const WALL=[[-8.15,15.79],[-15.07,11.28],[-18.03,7.],[-19.51,1.12],[-19.10,-4.23],[-16.82,-10.11],[-13.19,-14.39],[-9.29,-16.66],[5.51,-16.65],[5.51,15.79]]
var room
var kind=""
var boxes=[]
var outline=PackedVector2Array()
var back=[]
var fan
var beds=0
var count=0
var glass=0
func setup(g):
 for q in WALL:outline.append(Vector2(q[0],q[1]))
 var market=load("res://southgate.glb").instantiate()
 g.add_child(market)
 for o in market.get_children():
  if o.name.ends_with("_LOD"):
   o.queue_free()
   continue
  if o.name.begins_with("Shop"):
   o.rotation.y=PI
   o.position=Vector3(-18.4,.132,204.15)
  else:
   o.position+=Vector3(-50.,.132,172.88)
  o.visibility_range_end=122.
  o.visibility_range_end_margin=6.
  count+=1
func street(p):
 if absf(p.x+42.5)<1.14 and absf(p.y+172.88)<.86:return true
 if absf(p.x+18.4)<2.71 and p.y< -201.96:return true
 return false
func option(g):
 if kind!="":return kind
 var w=g.wings4
 if w.active and w.bay>=0:
  var t=w.plans[g.zone][w.storey][w.bay]
  if t=="dorm":return "八人宿舍"
  if t=="dining":return "圆厅饭堂"
 elif g.zone in [4,11]:return "圆厅饭堂"
 elif g.zone>=0 and "dorm" in w.plans[g.zone][0]:return "八人宿舍"
 return ""
func clear(g):
 if kind=="":return
 kind=""
 room.visible=false
 room.queue_free()
 room=null
 fan=null
 boxes.clear()
 glass=0
 g.district.last=-1
 for lamp in g.room_light:lamp.visible=false
func toggle(g):
 if kind!="":
  var prior=back
  if prior[1]:g.wings4.go(prior[0],prior[2],maxi(0,prior[3]),prior[3]>=0)
  else:g.visit(prior[0],true)
  g.player=prior[4]
  g.yaw=prior[5]
  g.pitch=prior[6]
  g.update_view()
  return
 var next=option(g)
 if next=="":return
 var w=g.wings4
 back=[g.zone,w.active,w.storey,w.bay,g.player,g.yaw,g.pitch]
 w.clear()
 kind=next
 var dining=kind=="圆厅饭堂"
 room=load("res://canteen2.glb" if dining else "res://dorm2.glb").instantiate()
 g.add_child(room)
 room.position=Vector3.UP*BASE
 beds=0
 for node in room.get_children():
  if dining:
   if not node.name.begins_with("Hall_"):
    node.visible=false
    continue
   for i in node.mesh.get_surface_count():
    var source=node.mesh.surface_get_material(i)
    if not source:continue
    if source.resource_name.begins_with("Mat_Glass"):
     var pane=StandardMaterial3D.new()
     pane.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
     pane.albedo_color=Color(.64,.74,.76,.088)
     pane.roughness=.22
     pane.metallic_specular=.19
     node.set_surface_override_material(i,pane)
     glass+=1
    if source.resource_name.begins_with("Mat_Steel"):
     var steel=source.duplicate()
     steel.metallic=.43
     steel.roughness=.57
     node.set_surface_override_material(i,steel)
   for tag in ["Table_","Col_","Rail_","DishWash","DishReturn","HandWash","SoupTable","NoticeBoard"]:
    if node.name.begins_with("Hall_"+tag):
     var bounds=node.transform*node.get_aabb()
     boxes.append(Rect2(bounds.position.x,-bounds.end.z,bounds.size.x,bounds.size.z).grow(.16))
     break
  else:
   if node.name.begins_with("Mattress_"):beds+=1
   if node.name=="Fan_Center":fan=node
   if node.name=="Door_Front":node.rotation.y=0.
   if node.name.begins_with("Ext_") and node.name!="Ext_Step":
    var yard=node.duplicate()
    room.add_child(yard)
    yard.rotation.y=PI
    yard.position=Vector3(1.,-1.,-9.2)
   if node.name=="Door_Balcony":node.rotation.y=PI*.5
   if node.name.begins_with("Door_Bath_"):node.rotation.y=PI*.49
 g.district.last=-1
 if dining:
  if not g.floor19.models.is_empty():
   var south=MeshInstance3D.new()
   south.mesh=PlaneMesh.new()
   south.mesh.size=Vector2(236.,236.)
   south.material_override=g.floor19.material("grass")
   south.position=Vector3(0.,-.099,0.)
   room.add_child(south)
   for i in 65:
    var plant=MeshInstance3D.new()
    var id="Plant_Broadleaf_Tall" if i%3==0 else "Plant_Broadleaf_Round"
    plant.mesh=g.floor19.models[id]
    var angle=1.16+i*.148
    plant.position=Vector3(cos(angle),0.,sin(angle))*(29.+fposmod(i*7.471,15.)+float(i/29)*15.)
    plant.rotation.y=i*1.388
    plant.scale=Vector3.ONE*(7.8+sin(i*1.51)*2.9)/g.floor19.dims[id][2]
    room.add_child(plant)
  for x in [-14.,-6.,1.]:
   for y in [-10.,-3.,4.,11.]:lamp(x,y,3.67,1.45,9.,Color("fff5e6"))
  g.player=Vector3(-12.15,-5.55,BASE)
  g.yaw=deg_to_rad(67.)
  g.pitch=-.04
 else:
  lamp(0.,1.83,2.97,1.06,5.2,Color("ffedd9"))
  lamp(0.,5.42,2.96,1.33,5.8,Color("fff6ed"))
  lamp(.1,8.12,2.86,1.42,5.8,Color("e4f1ff"))
  g.player=Vector3(0.,.47,BASE)
  g.yaw=0.
  g.pitch=.037
 g.moving=false
 g.update_view()
 g.play_sfx("slide")
func lamp(x,y,z,energy,radius,rgb):
 var light=OmniLight3D.new()
 light.position=Vector3(x,z,-y)
 light.light_energy=energy
 light.omni_range=radius
 light.light_color=rgb
 light.omni_attenuation=1.25
 room.add_child(light)
func ground(p):
 var q=Vector2(p.x,p.y)
 if kind=="八人宿舍":
  if absf(q.x)>1.6 or q.y<.28 or q.y>8.68:return -99.
  if q.y>.93 and q.y<5.50 and absf(q.x)>.62:return -99.
  if q.y<1.24 and q.x>1.13:return -99.
  if q.y>5.94 and q.y<7.39 and (q.x>.22 or (q.y>6.81 and q.x<-.24)):return -99.
  if q.y>7.2 and q.x<-.36:return -99.
  if q.y>8.23 and q.x>.10:return -99.
  return BASE+.03 if q.y>6.96 and q.y<7.24 else BASE
 if q.x>2.74 or not Geometry2D.is_point_in_polygon(q,outline):return -99.
 for j in outline.size():
  if Geometry2D.get_closest_point_to_segment(q,outline[j-1],outline[j]).distance_to(q)<.36:return -99.
 for box in boxes:
  if box.has_point(q):return -99.
 return BASE
func check(g,errors):
 if count!=12:errors.append("street objects")
 for id in [12,4,11]:
  g.visit(id,true)
  var pos=g.player
  toggle(g)
  if kind=="" or ground(g.player)<0:errors.append(["model arrival",id])
  if id!=12 and glass<5:errors.append(["windows",glass])
  if id==12:
   if beds!=8 or not is_instance_valid(fan):errors.append("dorm fixtures")
   g.drift(Vector3(0,7.48,0))
   if g.player.y<7.85 or ground(Vector3(1.,3.,BASE))>=0 or ground(Vector3(1.,8.5,BASE))>=0:errors.append("balcony")
   g.drift(Vector3(0,-7.48,0))
   if g.player.y>.55:errors.append("return from balcony")
  else:
   if boxes.size()<32 or ground(Vector3(-10.1,-3.9,BASE))>=0:errors.append("table")
   g.drift(Vector3(0.,9.6,0.))
   if g.player.y<3.96:errors.append("aisle")
  toggle(g)
  if g.player.distance_to(pos)>.01 or kind!="":errors.append("return")
  g.leave()
 g.wings4.go(12,0,0,true)
 toggle(g)
 toggle(g)
 if not g.wings4.active or g.wings4.bay!=0:errors.append("bedroom return")
 g.leave()
 print("LIFE23 dorm beds ",beds," fan + balcony / 2 canteens / street assets ",count)
