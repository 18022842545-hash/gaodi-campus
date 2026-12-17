extends RefCounted
# Independent, playable wings. Only one venue is in memory at a time.
const BASE=1540.0
const H=3.9
var g
var plans
var catalog
var root
var selected=0
var level=0
var hall=-1
var top=0
var count=0
var panels={}
var opened={}
var toured={}
var key_near=-1
var bay=-1
var storey=0
var all_rooms=0
var active=false

func setup(owner):
 g=owner
 plans=g.raw.interiors.buildings
 catalog=g.raw.interiors.catalog
 for rooms in plans:all_rooms+=rooms.size()*rooms[0].size()
 var prior="user://gaodi_wings10.json"
 if not FileAccess.file_exists(prior):prior="user://gaodi_wings9.json"
 if not FileAccess.file_exists(prior):prior="user://gaodi_wings8.json"
 if not FileAccess.file_exists(prior):prior="user://gaodi_wings7.json"
 if not FileAccess.file_exists(prior):prior="user://gaodi_wings6.json"
 if not FileAccess.file_exists(prior):prior="user://gaodi_wings4.json"
 if g.allow_save and FileAccess.file_exists(prior):
  var logbook=JSON.parse_string(FileAccess.get_file_as_string(prior))
  if logbook is Dictionary:toured=logbook

func clear():
 if not active:return
 active=false
 panels.clear()
 opened.clear()
 if is_instance_valid(root):
  root.visible=false
  root.queue_free()
 root=null

func add(model,x,y,z):
 var item=MeshInstance3D.new()
 item.mesh=g.meshlib[model]
 item.position=Vector3(x,z,-y)
 root.add_child(item)
 return item

func signboard(t,x,y,z,size,angle=0.):
 var a=Label3D.new()
 a.font=g.hud.font
 a.font_size=68
 a.outline_size=1
 a.pixel_size=size/68.
 a.text=t
 a.modulate=Color("fff0c5")
 a.position=Vector3(x,z,-y)
 a.rotation.y=angle
 a.visibility_range_end=31
 root.add_child(a)

func number(l,r):
 return str((l+1)*100+r+1)

func stamp(i,l,r):
 return "%d-%d-%d"%[i,l,r]

func build(i):
 clear()
 hall=i
 top=plans[i].size()-1
 count=plans[i][0].size()
 root=Node3D.new()
 g.add_child(root)
 root.position.y=BASE
 active=true
 add("Foot4",0,0,0)
 for l in range(top+1):
  var z=l*H
  add("Step4" if l<top else "Top4",0,0,z)
  signboard(g.zones[i][1]+"   /   "+str(l+1)+" F",-6.75,-3.505,z+1.747,.242,PI)
  add("End4",count*9-4.5,0,z)
  for r in count:
   var key=plans[i][l][r]
   var x=r*9
   add("Gallery4",x,0,z)
   add("Room4_"+key,x,0,z)
   panels[l*100+r]=add("Panel4",x,0,z)
   signboard(number(l,r)+"    "+catalog[key][0],x,-.25,z+2.752,.172)
 # Nearby foliage and a facing gallery seen through the windows are scenic models.
 for j in range(-2,count+2):
  for side in [-1,1]:
   var s=.95+.127*posmod(i+3*j+side,6)
   var tree=add("Banyan_Geometry",j*8.76+side*1.77,1.6+side*(16.8+(j%3)),0)
   tree.scale=Vector3.ONE*s
   tree.rotation.y=j*.75+i
   var palm=add("Palm_Geometry",j*9.32,2+side*10.4,0)
   palm.scale=Vector3.ONE*(1.76+posmod(2*i+j,5)*.19)
   palm.rotation.y=j
 add("Vista4",count*4.5,48,-.18)
 add("Vista4",count*4.5,-43,-.18).rotation.y=PI

func go(i,l,r,enter=false):
 if not active or hall!=i:
  g.visit(i,true)
  build(i)
 selected=i
 level=l
 g.zone=i
 g.player=Vector3(9*r,1.49 if enter else -1.94,BASE+H*l)
 g.yaw=0.
 g.pitch=-.065
 g.moving=false
 g.sitting=false
 g.fly=false
 if enter:slide(l*100+r,true,true)
 g.faded=0
 if not g.scan and not g.verify:g.open_panel("walk")
 else:g.mode="walk"
 g.update_view()

func select_directory():
 if g.zone>=0:
  selected=g.zone
  level=storey if active else 0
 g.open_panel("directory")

func slide(id,state,instant=false):
 if state:opened[id]=true
 else:opened.erase(id)
 var x=(id%100)*9+(1.79 if state else 0.)
 var leaf=panels[id]
 if g.verify or instant:leaf.position.x=x
 else:
  leaf.create_tween().set_trans(Tween.TRANS_SINE).tween_property(leaf,"position:x",x,.31)
  g.play_sfx("slide")

func action():
 if key_near>=0:
  if absf(g.player.y)<.46 and opened.has(key_near):
   g.notify("先走出门框，再关门")
   return
  slide(key_near,not opened.has(key_near))
 elif g.player.x< -4.5 and g.player.y<-.65:g.visit(hall,true)
 else:select_directory()

func surface(p,old):
 var l=clampi(roundi((old.z-BASE)/H),0,top)
 var z=BASE+l*H
 var x=p.x
 var y=p.y
 if y< -3.33 or x< -8.62 or x>count*9-4.87:return -99.
 if x< -4.5:
  if y<-.19:return z
  if x> -4.87 or y>4.46:return -99.
  var initial=clampi(floori((old.z-BASE+.02)/H),0,top)
  if y>3.47:return BASE+initial*H+H*.5 if initial<top else -99.
  if absf(x+6.75)<.312:return -99.
  if x< -6.75:
   if initial>=top:return -99.
   return BASE+initial*H+H*.50*clampf(y/3.3,0.,1.)
  var above=clampi(ceili((old.z-BASE-.02)/H),0,top)
  if above==0:return -99.
  return BASE+above*H-H*.50*clampf(y/3.3,0.,1.)
 if y<-.462:return z
 if y>6.73:return -99.
 var r=roundi(x/9.)
 var u=x-r*9.
 if r<0 or r>=count or absf(u)>4.105:return -99.
 if y<.312 and (absf(u)>.56 or not opened.has(l*100+r)):return -99.
 for hit in catalog[plans[hall][l][r]][1]:
  if absf(u-hit[0])<hit[2]+.174 and absf(y-hit[1])<hit[3]+.174:return -99.
 return z

func update():
 storey=clampi(roundi((g.player.z-BASE)/H),0,top)
 var j=clampi(roundi(g.player.x/9.),0,count-1)
 bay=j if g.player.y>.283 and g.player.x> -4.5 else -1
 key_near=storey*100+j if absf(g.player.x-j*9)<1.45 and absf(g.player.y)<2.34 else -1
 if bay>=0 and g.allow_save:
  var k=stamp(hall,storey,bay)
  if not toured.has(k):
   toured[k]=true
   var f=FileAccess.open("user://gaodi_wings10.json",FileAccess.WRITE)
   if f:f.store_string(JSON.stringify(toured))
 for i in 2:
  var lamp=g.room_light[i]
  lamp.visible=true
  lamp.omni_range=7.1
  lamp.light_energy=1.24 if i==0 else 1.48
  lamp.position=Vector3(9*j,BASE+storey*H+3.1,1.73 if i==0 else -3.51)
  if g.player.x< -4.5:lamp.position=Vector3(-6.75,g.player.z+2.47,1.4 if i==0 else -2.84)

func caption():
 var label=g.zones[hall][1]+"   /   "
 if bay>=0:return label+number(storey,bay)+"  "+catalog[plans[hall][storey][bay]][0]
 return label+str(storey+1)+"F  "+("楼梯间" if g.player.x< -4.50 else "走廊")

func step_floor(dl):
 var l=clampi(storey+dl,0,top)
 go(hall,l,clampi(roundi(g.player.x/9.),0,count-1))
 g.notify(g.zones[hall][1]+"   /   "+str(l+1)+" 楼")
func verify_all(problems):
 var stair=0
 var tests=0
 for i in plans.size():
  go(i,0,0)
  for l in range(top+1):
   for r in count:
    if r>0:g.drift(Vector3(9,0,0))
    g.update_view()
    var id=l*100+r
    if key_near!=id:problems.append(["find",i,id,g.player])
    g.drift(Vector3(0,2.51,0))
    if g.player.y>-.42:problems.append(["closed4",i,id])
    g.action()
    g.drift(Vector3(0,2.18,0))
    g.update_view()
    if bay!=r or storey!=l or g.player.y<1.49:problems.append(["open4",i,id,g.player])
    g.drift(Vector3(0,-1.94-g.player.y,0))
    g.update_view()
    g.action()
    if bay!=-1 or opened.has(id) or absf(g.player.y+1.94)>.04:problems.append(["exit4",i,id,g.player])
    tests+=1
   if l<top:
    g.drift(Vector3(-7.87-g.player.x,0,0))
    g.drift(Vector3(0,5.91,0))
    g.drift(Vector3(2.23,0,0))
    g.drift(Vector3(0,-5.91,0))
    g.drift(Vector3(5.64,0,0))
    if absf(g.player.z-BASE-H*(l+1))>.024 or absf(g.player.x)>.02:problems.append(["up4",i,l,g.player])
    stair+=1
  for l in range(top,0,-1):
   g.drift(Vector3(-5.64-g.player.x,0,0))
   g.drift(Vector3(0,5.91,0))
   g.drift(Vector3(-2.23,0,0))
   g.drift(Vector3(0,-5.91,0))
   if absf(g.player.z-BASE-H*(l-1))>.024:problems.append(["down4",i,l,g.player])
   stair+=1
  g.update_view()
  g.action()
  if active or g.zone!=i:problems.append(["return4",i])
  g.leave()
  if g.zone!=-1 or g.outer!=i:problems.append(["outside4",i])
 if tests!=all_rooms:problems.append(["number4",tests,all_rooms])
 for code in [KEY_L,KEY_L]:
  test_key(code)
  if g.mode not in ["walk","directory"]:problems.append(["room menu",g.mode])
 g.visit(7,true)
 test_key(KEY_F)
 test_key(KEY_PAGEUP)
 test_key(KEY_PAGEUP)
 if storey!=2 or not active:problems.append(["floor keys",storey])
 test_key(KEY_L)
 if g.mode!="directory" or selected!=7 or level!=2:problems.append(["menu select",selected,level])
 test_key(KEY_L)
 test_key(KEY_PAGEDOWN)
 test_key(KEY_E)
 g.drift(Vector3(0,3.44,0))
 g.update_view()
 if bay!=0 or storey!=1:problems.append(["walk in",bay,storey])
 test_key(KEY_X)
 if active or g.zone!=-1 or g.outer!=7:problems.append(["exit key",g.zone,g.outer])
 for i in plans.size():
  var last=plans[i].size()-1
  var n=plans[i][last].size()-1
  go(i,last,n,true)
  if bay!=n or storey!=last or not opened.has(last*100+n):problems.append(["directory",i,last,n])
  g.leave()
 print("QA controls L/F/PgUp/PgDn/E/X, direct arrival in ",plans.size()," final rooms")
 print("QA expansion ",plans.size()," buildings ",tests," door cycles ",stair," stair flights")
func test_key(code):
 var key=InputEventKey.new()
 key.pressed=true
 key.physical_keycode=code
 g._input(key)
