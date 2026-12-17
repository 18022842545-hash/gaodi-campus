extends Node3D
# Two separate interior studies. Use independent coordinates, no change to the campus footprint.
const BASE=[-509.,-562.]
const TITLES=["图书馆  ·  报告厅","多媒体教室"]
var g
var spaces=[]
var walls=[]
var active=-1
var leaf=[]
var hinges={}
var original=[]
func assemble(key,n):
 var doc=JSON.parse_string(FileAccess.get_file_as_string("res://"+key+".json"))
 var file=FileAccess.open("res://"+key+".meshdata",FileAccess.READ)
 var space=Node3D.new()
 add_child(space)
 space.position=Vector3(BASE[n],1480,0)
 spaces.append(space)
 space.visible=false
 walls.append(doc.layout)
 for part in doc.meshes:
  var m=ArrayMesh.new()
  for surface in part[1]:
   var data=[]
   var k=int(surface[1])
   data.resize(Mesh.ARRAY_MAX)
   data[Mesh.ARRAY_VERTEX]=g.read_buffer(file,k,PackedVector3Array(),12)
   data[Mesh.ARRAY_NORMAL]=g.read_buffer(file,k,PackedVector3Array(),12)
   data[Mesh.ARRAY_TEX_UV]=g.read_buffer(file,k,PackedVector2Array(),8)
   data[Mesh.ARRAY_COLOR]=g.read_buffer(file,k,PackedColorArray(),16)
   m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
   var mat=g.material(surface[0])
   if surface[0]=="terrazzo5":mat.albedo_color=Color("dfd2bb")
   if surface[0]=="oak5":mat.albedo_color=Color("d49862")
   m.surface_set_material(m.get_surface_count()-1,mat)
  if part[0].ends_with("竖窗"):
   leaf.append(m)
  else:g.library.add_form(space,m,Vector3.ZERO)
 assert(file.get_position()==file.get_length())
 file.close()
 for y in [-6.1,-.2,6.4]:
  for x in [-3.9,3.9]:
   var bulb=OmniLight3D.new()
   space.add_child(bulb)
   bulb.omni_range=8.8
   bulb.omni_attenuation=1.18
   bulb.position=Vector3(x,4.67 if n==1 else 5.18,-y)
   bulb.light_color=Color("fff2df" if n==1 else "fff8ee")
   bulb.light_energy=3.42 if n==0 else 2.43

func write(n,t,x,y,z,h,c):
 g.library.sign5(spaces[n],t,x,y,z,h,c,0.,true)

func setup(main):
 g=main
 assemble("hall6",0)
 assemble("lecture6",1)
 write(0,"茂 名 市 第 一 中 学",-.21,9.643,4.60,.226,"535868")
 write(0,"书 香 高 地",-.21,9.644,3.63,.555,"993e34")
 write(0,"阅 读   /   分 享   /   交 流",-.21,9.642,2.65,.155,"576077")
 write(0,"茂名一中",4.107,6.052,1.26,.138,"efd8a1")
 write(1,"茂 名 市 第 一 中 学     ·     校 园 讲 堂",0,8.722,4.944,.238,"ff4935")
 write(1,"学 海 讲 堂",0,8.762,3.35,.677,"f7fcff")
 write(1,"地 理     /     从 书 山 到 海 湾",0,8.761,2.425,.288,"b2e6ff")
 write(1,"茂 名 市 第 一 中 学",0,8.761,1.734,.155,"eff9fe")
 assert(leaf.size()==2)
 for i in g.doors.size():
  var item=g.doors[i]
  item.mesh=leaf[i%2]
  original.append(item.position)
  item.position.x+=(-.634 if i%2==0 else .634)
  item.position.z+=.163
  item.visibility_range_end=61.
 print("FIELD6 ",original.size()," hinged doors, stage + lecture hall")

func swing(i,opened):
 var x=((-1. if i%2==0 else 1.)*PI*.5) if opened else 0.
 if g.verify or g.scan:g.doors[i].rotation.y=x
 else:
  if hinges.has(i) and hinges[i].is_valid():hinges[i].kill()
  var anim=create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
  anim.tween_property(g.doors[i],"rotation:y",x,.412 if opened else .33)
  hinges[i]=anim
  g.play_sfx("slide")

func sync():
 var idx=-1
 if g.zone==0 and not g.wings4.active:
  for i in 2:
   if absf(g.player.x-BASE[i])<12.:idx=i
 if active!=idx:
  active=idx
  for i in 2:spaces[i].visible=i==active
 if active>=0:
  for l in g.room_light:l.visible=false

func portal():
 if not g.library.enabled or g.sitting or g.player.y> -7.5:return -1
 for i in 2:
  if absf(g.player.x+432.-(-4.72 if i==0 else 4.72))<1.27:return i
 return -1

func enter(i):
 if g.zone!=0:g.visit(0,true)
 g.wings4.clear()
 g.sitting=false
 g.fly=false
 g.player=Vector3(BASE[i],-8.1 if i==0 else -7.85,1480)
 g.moving=false
 g.yaw=0.
 g.pitch=.046
 g.faded=0.
 g.update_view()
 g.play_sfx("slide")
 g.notify("报告厅   ·   从舞台两侧走上台" if i==0 else "多媒体教室   ·   沿两侧通道走到前排",3.)

func back():
 var i=active
 g.visit(0,true)
 g.player=Vector3(-432.+(-4.72 if i==0 else 4.72),-7.31,1480)
 g.pitch=-.03
 g.update_view()

func action():
 if active>=0:
  back()
  return true
 var n=portal()
 if n<0:return false
 enter(n)
 return true

func surface(p,old):
 var x=p.x-BASE[active]
 var y=p.y
 if absf(x)>(8.53 if active==0 else 6.818) or absf(y)>(9.57 if active==0 else 8.62):return -99.
 for a in walls[active]:
  if absf(x-a[0])<a[2]+.173 and absf(y-a[1])<a[3]+.178:return -99.
 if active==0:
  var u=absf(x)
  if absf(u-6.33)<.74 and y>=4.2 and y<5.15:
   return 1480.+.118*clampf(1.+floor((y-4.21)/.312),1.,3.)
  if u<7.56 and y>5.015:
   if u>7.21 or y<5.14:
    if absf(u-6.33)>.74:return -99.
    return 1480.354
   if old.z<1480.28:return -99.
   return 1480.472
 return 1480.

func test6(qa):
 var k=preload("res://check5.gd").new()
 if original.size()!=450 or leaf.size()!=2:qa.append("hinge models")
 for i in 2:
  g.visit(0,true)
  var side=-1. if i==0 else 1.
  g.drift(Vector3(0,.98,0))
  g.drift(Vector3(4.72*side,0,0))
  g.drift(Vector3(0,-.86,0))
  g.update_view()
  k.key(g,KEY_E)
  if active!=i or g.library.enabled or not spaces[i].visible:qa.append(["entrance:",i])
  g.drift(Vector3(0,3,0))
  var row=walls[i][3 if i==0 else 1]
  if absf(g.player.y-(float(row[1])-float(row[3])-.178))>.09:qa.append(["seat block",i,g.player])
  g.drift(Vector3(0,-1.0,0))
  var d=3.16 if i==0 else 3.02
  g.drift(Vector3(d,0,0))
  g.drift(Vector3(0,3.85-g.player.y,0))
  if g.player.y<3.61:qa.append(["aisle",i,g.player])
  if i==0:
   g.drift(Vector3(6.33-d,0,0))
   g.drift(Vector3(0,2.37,0))
   if g.player.z<1480.46:qa.append(["stage",g.player])
   g.drift(Vector3(0,-2.37,0))
   if g.player.z>1480.01:qa.append(["down",g.player])
  k.key(g,KEY_E)
  if active>=0 or not g.library.enabled:qa.append("return to main")
  k.key(g,KEY_J if i==0 else KEY_K)
  if active!=i:qa.append("direct shortcut")
  k.key(g,KEY_X)
  if active!=-1 or g.zone!=-1:qa.append("out")
 print("QA6 J / K / E / X, aisles, seat collision, stage stairs, 450 hinge leaves")
