extends Node3D
const RESERVED=[1,8,15,19,27,32]
const TOPIC=["文学","历史","自然科学","艺术","地理","哲学"]
const BOOKS=[
 ["一张靠窗的课桌",
  "下课的铃响了两遍。我合上练习册，","才发现桌上多了一片叶子。","窗还开着，风把整棵树的影子","慢慢翻到了下一页。",
  "同桌说，叶子是从三楼下来的。","我探头看了看。三楼的窗台上，","一个男生正用一张没写完的草稿纸，","给一盆快蔫了的绿萝遮太阳。",
  "我把叶脉描在练习册的空白处。","快画完时，值日生来拉窗帘。","教室一下暗了。最后一根细线，","我只好凭着记忆往下画。",
  "我把那片叶子夹进书里。","多年后它从书里掉出来时，","我先认出了它身上的光，","然后才想起那间教室。"],
 ["钟楼边的旧照片",
  "整理相册时，我留意到同一棵树，","一年只长了几片叶子。","再翻十几页，它的枝杈已经伸过栏杆，","遮住一整个夏天。",
  "有张照片上，一个穿白衬衫的人","举着两把伞，独自站在树下。","照片右下角伸进来一只手，","像要把其中一把接过去。",
  "我把它拿给妈妈看。她笑了好久。","“那天我嫌他走得太慢，","把书包丢给了他。”她指着树后，","“看，蓝色的带子还露在外头。”",
  "照片背后有谁用铅笔写下日期。","字迹淡了，楼前的人也毕业了。","只有树荫还在原地，每到午后，","就沿着墙根走一遍。"],
 ["光与水面",
  "从岸上向下看，常能看见水下的石子。","把目光放平一点，水面却像一面镜子，","远处的红楼倒映在眼前。","为什么同一湖水有两种样子？",
  "光遇到空气和水的交界面，","有一部分折入水中，另一部分被反射。","从贴近水面的角度望去，反射更强。","微风又把这面镜子折成了无数小片。",
  "在窗边摆一只盛水的透明杯，","杯底压一小片有字的纸。","慢慢降低视线，留意水面上","什么时候能看清窗框的倒影。",
  "我在本子上画了两只杯子。","一只杯子里有字，一只有一扇窗。","同桌从我肩头看过来，说，","“我这里还看见了你的眼睛。”"],
 ["三支铅笔",
  "画教学楼，我带了三支铅笔。","硬的那支画檐口，软的那支画树荫。","第三支一直躺在桌上，直到傍晚，","走廊里有人背着书包跑出来。",
  "我想，他一定急着赶最后一班车。","可他在楼梯口忽然停住了，","弯下腰，把松开的鞋带","认认真真地系了两遍。",
  "隔壁班的门开了。又一个人跑出来。","他把书包换到另一边肩膀上，","两个人一齐向操场跑去。","我的铅笔还搁在那条笔直的檐口。",
  "我扔下尺子，抓起第三支，","只画了一个向前倾斜的背影。","等我回过神，纸上那些一模一样的窗，","忽然都有了各自的故事。"],
 ["风从海边来",
  "晴日午后，沙滩比海水升温快。","陆地上空的空气受热上升，","近海较凉的空气向岸边补充，","这时常会吹起海风。",
  "到了夜里，陆地散热也更快，","近地面的风向有时会倒过来。","真正吹到窗前的那阵风，","还要看当天的天气和沿途地形。",
  "这一周，午休前我都在同一扇窗旁，","看树梢朝哪边偏。","有时操场上的旗子已经扬起来，","树梢还安安静静地垂着。",
  "星期五的记录本上，只有一行小字。","“风从哪边来，今天没看清。”","下面一大片起了皱的纸，","替我记下了那场突然赶来的雨。"],
 ["同一条路",
  "如果每天经过同一条走廊，","是不是每天都能走回同一个地方？","今天有人在栏杆边背书，","昨天那里晾着一把湿伞。",
  "我试着给这条走廊画一张地图。","从楼梯口到教室，一共四十七步。","拐角有饮水机，尽头有一扇窗。","同桌看完，说我漏画了最要紧的地方。",
  "他拿过笔，在两根柱子间点了一下。","去年运动会那天，他跑完最后一棒，","我就在这里把一瓶水递给他。","那颗小圆点慢慢洇成了蓝色。",
  "路大概还是那条路。","可我们记得它，往往是因为","某天多停了一会儿，","刚好有人回头叫了自己的名字。"]]
var shelf=preload("res://shelf13.gd").new()
var paper=preload("res://paper13.gd").new()

var g
var plan
var hall=Node3D.new()
var facade=Node3D.new()
var display=Node3D.new()
var poses=[]
var nearest=-1
var rack=-1
var chosen=-1
var onseat=-1
var page=0
var enabled=false
var readers=Node3D.new()
var reader_phase=0
var shadows=[]
var occupied=[]
var audio
func add_form(parent,mesh,at,scale1=1.,angle=0.):
 var o=MeshInstance3D.new()
 o.mesh=mesh
 parent.add_child(o)
 o.position=at
 o.rotation.y=angle
 o.scale=Vector3.ONE*scale1
 return o

func sign5(parent,t,x,y,z,h,c,ang=0.,lit=false):
 var a=Label3D.new()
 a.font=g.hud.font
 a.font_size=88
 a.outline_size=0
 a.pixel_size=h/88.
 a.text=t
 a.modulate=Color(c)
 a.position=Vector3(x,z,-y)
 a.rotation.y=ang
 a.shaded=not lit
 a.double_sided=false
 a.visibility_range_end=114 if lit else 38
 parent.add_child(a)
 return a

func restore_reading(base):
 shelf.restore(base)
 chosen=shelf.last

func setup(main):
 g=main
 if g.allow_save and not g.verify and not g.scan:
  restore_reading("user://")
 plan=JSON.parse_string(FileAccess.get_file_as_string("res://books5.json"))
 add_child(hall)
 add_child(facade)
 hall.position=Vector3(-432,1480,0)
 facade.position=Vector3(-28,0,0)
 facade.add_child(display)
 hall.add_child(readers)
 hall.visible=false
 g.zones[0][13]=plan.layout
 var f=FileAccess.open("res://books5.meshdata",FileAccess.READ)
 var meshdir={}
 for part in plan.meshes:
  var mesh=ArrayMesh.new()
  for s in part[1]:
   var m=g.material(s[0])
   if s[0]=="oak5":
    m.albedo_color=Color("d8aa7b")
    m.roughness=.46
   elif s[0]=="terrazzo5":
    m.albedo_color=Color("f5f0e5")
    m.roughness=.425
   elif s[0]=="spines5":m.roughness=.64
   var n=int(s[1])
   var ar=[]
   ar.resize(Mesh.ARRAY_MAX)
   ar[Mesh.ARRAY_VERTEX]=g.read_buffer(f,n,PackedVector3Array(),12)
   ar[Mesh.ARRAY_NORMAL]=g.read_buffer(f,n,PackedVector3Array(),12)
   ar[Mesh.ARRAY_TEX_UV]=g.read_buffer(f,n,PackedVector2Array(),8)
   ar[Mesh.ARRAY_COLOR]=g.read_buffer(f,n,PackedColorArray(),16)
   mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
   mesh.surface_set_material(mesh.get_surface_count()-1,m)
  meshdir[part[0]]=mesh
 assert(f.get_position()==f.get_length())
 for row in plan.objects:
  var is_out=row[9]=="facade"
  add_form(facade if is_out else hall,meshdir[row[0]],Vector3.ZERO)
 for v in plan.labels:
  sign5(facade if v[7]=="facade" else hall,v[0],v[1],v[2],v[3],v[4],v[5],v[6])
 sign5(display,"茂 名 市 第 一 中 学",0,10.19,13.69,1.41,"f6b260",0.,true)
 sign5(display,"博文约礼     弘毅致远",0,10.19,11.87,.695,"ffc686",0.,true)
 sign5(display,"书 山 有 路 勤 为 径",0,8.535,5.65,.416,"ff7938",0.,true)
 sign5(display,"学 海 无 涯 苦 作 舟",0,8.535,5.04,.416,"ff7938",0.,true)
 for side in [-1,1]:
  for j in 5:
   add_form(hall,g.meshlib["Banyan_Geometry"],Vector3(side*(25+j%2*3),-1.24,j*6.78-13.),.89+j%2*.31,j*1.775)
   add_form(hall,g.meshlib["Palm_Geometry"],Vector3(side*19.,-.57,j*8.3-16.),1.67+.11*j,j*.88)
   add_form(hall,g.meshlib["Shrub_Geometry"],Vector3(side*16.,-.1,j*4.2-8.7),2.05,j*2.)
  for x in [4.33,11.]:
   for y in [-5.,.12,5.39]:
    var k=OmniLight3D.new()
    k.position=Vector3(x*side,3.8,y)
    k.light_color=Color("fff2d9" if x<6. else "fffaef")
    k.omni_range=7.18
    k.omni_attenuation=1.1
    k.light_energy=1.33
    k.light_specular=.23
    hall.add_child(k)
  for j in [-1,0,1]:
   add_form(hall,g.meshlib["Banyan_Geometry"],Vector3(side*9.5,-1.5,-21.5+j*3.12),.89+.11*j,j+2.)
 var floorplane=BoxMesh.new()
 floorplane.size=Vector3(141,.12,127)
 var lawn=StandardMaterial3D.new()
 lawn.albedo_color=Color("729051")
 floorplane.material=lawn
 add_form(hall,floorplane,Vector3(0,-.135,0))
 for x in [-6.,0.,6.]:
  var k=OmniLight3D.new()
  k.position=Vector3(x,3.26,-6.24)
  k.light_color=Color("ffe5c1")
  k.omni_range=6.62
  k.light_energy=1.39
  k.light_specular=.14
  hall.add_child(k)
 for obs in plan.layout:
  if obs[2]<.5:continue
  var plane=PlaneMesh.new()
  plane.size=Vector2(obs[2]*2.+1.03,obs[3]*2.+1.04)
  var m=ShaderMaterial.new()
  m.shader=Shader.new()
  m.shader.code="shader_type spatial;render_mode blend_mix,unshaded,cull_disabled,depth_draw_never; void fragment(){vec2 d=abs(UV*2.-1.); ALBEDO=vec3(.019,.015,.012); ALPHA=.41*(1.-smoothstep(.37,1.,d.x))*(1.-smoothstep(.05,1.,d.y));}"
  plane.material=m
  var n=add_form(hall,plane,Vector3(obs[0],.007,-obs[1]))
  n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 audio=AudioStreamPlayer.new()
 audio.stream=load("res://art/leafturn5.wav")
 audio.volume_db=-12.
 add_child(audio)
 refresh_readers()
 print("BOOKHALL5  ",plan.volumes," spines / ",plan.seats.size()," chairs / ",plan.racks.size()," shelves")

func refresh_readers():
 for a in readers.get_children():
  readers.remove_child(a)
  a.queue_free()
 for p in plan.readers:
  g.crowd.reader(readers,Vector3(p[0],.008,-p[1]),float(p[2]),(int(p[3])+reader_phase)%8)
 occupied.clear()
 if g.crowd.has_method("seated_reader"):
  for j in RESERVED:
   var s=plan.seats[j]
   g.crowd.seated_reader(readers,Vector3(s[0],.005,-s[1]),0. if s[2]<0 else PI,(j+reader_phase)%8)
   occupied.append(j)
 reader_phase+=3

func occupied_now(i):
 return g.crowd.enabled and occupied.has(i)

func enters(p):
 if not g.crowd.enabled:return false
 for r in plan.readers:
  if Vector2(p.x+432-r[0],p.y-r[1]).length()<.415:return true
 return false

func update_state():
 var active=g.zone==0 and not g.wings4.active and g.field6.active<0
 display.visible=g.mood!=0
 if active!=enabled:
  enabled=active
  hall.visible=enabled
  if g.music.has("birds"):g.music.birds.volume_db=-36. if active else -17.
  if not active:onseat=-1
 if active:
  for k in g.room_light:k.visible=false
  g.sun.directional_shadow_max_distance=48.
  nearest=-1
  rack=-1
  var u=Vector2(g.player.x+432,g.player.y)
  var best=1.85
  for i in plan.seats.size():
   if occupied_now(i):continue
   var a=plan.seats[i]
   var cost=Vector2(a[0],a[1]).distance_to(u)
   if cost<best:
    nearest=i
    best=cost
  var dr=1.98
  for item in plan.racks:
   var dist=Vector2(maxf(0,absf(u.x-item[0])-1.84),u.y-item[1]).length()
   if dist<dr:
    rack=int(item[2])
    dr=dist

func sit():
 if onseat>=0:
  g.player=g.before_sit
  g.sitting=false
  onseat=-1
  g.pitch=0
 elif nearest>=0:
  onseat=nearest
  var a=plan.seats[nearest]
  g.before_sit=g.player
  g.player=Vector3(a[0]-432,a[1],1480)
  g.yaw=0. if a[2]<0 else PI
  g.pitch=-.432
  g.sitting=true
  g.moving=false
  if chosen<0:chosen=int(a[3])
 else:
  g.notify("走到阅览桌旁，再按 Q 坐下")
 g.update_view()

func rustle():
 if not g.quiet and not g.verify and not g.scan:audio.play()

func open_book():
 if not enabled or g.mode!="walk":return
 if rack>=0 and onseat<0:chosen=rack
 if chosen<0:chosen=maxi(0,shelf.last)
 paper.reset(g.hud)
 g.open_panel("book5")
 show_page(chosen,shelf.pages[chosen])

func show_page(i,j):
 chosen=i
 page=j
 shelf.visit(i,j)
 rustle()
 g.hud.queue_redraw()

func handle_key(code):
 if g.mode=="book5":
  var i=chosen
  var j=page
  if code in [KEY_ESCAPE,KEY_R,KEY_E,KEY_ENTER,KEY_SPACE]:
   paper.reset(g.hud)
   rustle()
   g.hint_time=6.
   g.open_panel("walk")
   return true
  if code==KEY_B:
   shelf.pin()
   rustle()
   g.hud.queue_redraw()
   return true
  if code==KEY_J:
   var dest=shelf.next_mark(chosen,page)
   if dest>=0:
    i=dest/shelf.PAGES
    j=dest%shelf.PAGES
  elif code in [KEY_RIGHT,KEY_D,KEY_PAGEDOWN]:j=mini(page+1,shelf.PAGES-1)
  elif code in [KEY_LEFT,KEY_A,KEY_PAGEUP]:j=maxi(0,page-1)
  elif code==KEY_HOME:j=0
  elif code==KEY_END:j=shelf.PAGES-1
  elif code in [KEY_UP,KEY_DOWN] or (code>=KEY_1 and code<=KEY_6) or (code>=KEY_KP_1 and code<=KEY_KP_6):
   if code in [KEY_UP,KEY_DOWN]:i=posmod(chosen+(1 if code==KEY_DOWN else -1),BOOKS.size())
   else:i=code-KEY_1 if code<=KEY_6 else code-KEY_KP_1
   j=shelf.pages[i]
  if chosen!=i or page!=j:show_page(i,j)
  return true
 if not enabled or g.mode!="walk":return false
 if code==KEY_Q:sit();return true
 if code==KEY_R:open_book();return true
 if code==KEY_F and onseat>=0:sit();return true
 return false

func hint():
 var gate=g.field6.portal()
 if gate>=0:return "E   进入"+("报告厅" if gate==0 else "多媒体教室")
 var i=rack if rack>=0 and onseat<0 else chosen
 var action="R   打开馆内读本"
 if i>=0:
  action="R   "+("接着读" if shelf.seen[i]!=0 else "阅读")+"《"+BOOKS[i][0]+"》"
  if shelf.seen[i]!=0:action+="   第 %d 页"%(shelf.pages[i]+1)
 if onseat>=0:return action+"      /      Q   起身"
 if nearest>=0:return "Q   坐下      /      "+action
 return action if rack>=0 or (absf(g.player.x+432.)<2.2 and g.player.y< -6.) else ""

func draw_book(ui):
 paper.draw(ui,self)
