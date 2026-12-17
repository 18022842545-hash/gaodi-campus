extends Control
var game
var ink=Color("123735")
var paper=Color("fcf8ed")
var cream=Color("efdfba")
var teal=Color("0f554d")
var mist=Color("e1ede5")
var font=SystemFont.new()
var serif=SystemFont.new()
var panel=Color(.025,.105,.106,.84)
var guide=preload("res://art/guide.png")
var hit=[]
var hover=""
var center
var shift=Vector2.ZERO
func _ready():
 font.font_names=PackedStringArray(["Source Han Sans CN","思源黑体 CN","Noto Sans SC","Microsoft YaHei UI"])
 font.font_weight=500
 var installed=OS.get_environment("USERPROFILE").path_join("AppData/Local/Microsoft/Windows/Fonts/SourceHanSansCN-Medium.otf")
 if FileAccess.file_exists(installed):
  var source=FontFile.new()
  if source.load_dynamic_font(installed)==OK:font=source
 serif=font
 mouse_filter=Control.MOUSE_FILTER_STOP
func plate(r,c,radius=9):
 var s=StyleBoxFlat.new()
 s.bg_color=c
 s.set_corner_radius_all(radius)
 draw_style_box(s,r)
func label(t,x,y,n,c,align=0,classic=false):
 var f=serif if classic else font
 var width=f.get_string_size(t,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x
 draw_string(f,Vector2(round(x-width*align),round(y)),t,HORIZONTAL_ALIGNMENT_LEFT,-1,n,c)
func btn(key,t,x,y,w,h,active=false):
 var r=Rect2(x,y,w,h)
 hit.append([r,key])
 plate(r,Color("aa572c") if key==hover else (teal if active else mist),6)
 label(t,x+w*.5,y+h*.5+6,18,paper if key==hover or active else ink,.5)
func _draw():
 if not game or not game.ready_done:return
 hit.clear()
 var g=game
 if g.party.active:return
 center=size*.5
 shift=center-Vector2(720,405)
 if g.mode=="stage15":
  g.stage15.draw(self)
  return
 if g.patrol.active:
  g.patrol.panel.draw(self,g.patrol)
  return
 if g.story9.ui.draw(self):return
 if g.mode=="week20":
  g.week.draw(self)
  return
 if g.mode=="walk":
  if g.race.draw(self):return
  if not g.shown:return
  var title="茂名市第一中学"
  if g.fine.kind!="":title=g.zones[g.zone][1]+"  ·  "+g.fine.kind
  elif g.wings4.active:title=g.wings4.caption()
  elif g.yard>=0:title=g.zones[g.yard][1]+"   /   模拟内院 "+str(g.yard_level+1)
  elif g.field6.active>=0:title=g.field6.TITLES[g.field6.active]+"  ·  模拟"
  elif g.library.enabled:title="图书馆  ·  模拟阅览厅"
  elif g.zone>=0:title=g.zones[g.zone][1]+"  ·  室内示意"
  elif g.inside>=0:title=g.room_name(g.inside)
  elif g.fly:title="校园航拍"
  else:
   for w in g.wings:
    if g.player.x>w[1]-6 and g.player.x<w[1]+10*w[3] and absf(g.player.y-w[2]-6)<6.3:
     title=g.NAMES[int(w[0])]+"    "+str(g.floor_index(g.player.z)+1)+"F"
  if g.player.y< -168.55 and g.zone<0:title="海心路  ·  南门外" if not g.fly else "高地  ·  街区航拍"
  plate(Rect2(28,26,385 if g.wings4.active else 301,76),panel)
  draw_rect(Rect2(43,42,3,43),cream)
  label(title,60,58,23,paper)
  label(("模拟房间    /    本楼层可步行    /    已到访 %d 间"%g.wings4.toured.size()) if g.wings4.active else ("高地校区    /    "+g.day_names[g.mood]+"    /    书院漫游"),60,84,15,cream)
  g.story9.ui.tracker(self)
  g.curtains.hint(self,g)
  draw_circle(center,3.6,Color(0,0,0,.43))
  draw_circle(center,2.25,paper)
  var action=""
  if g.zone>=0:action="E   回到室外"
  elif g.outer>=0:action="E   进入"+g.zones[g.outer][1]
  elif g.nearby>=0:action="E   "+("关门" if g.opened.has(g.nearby) else "开门")+"    "+str(int(g.rooms[g.nearby/2][4]))+" 室"
  if g.sitting:action="R  练习本     ·     Z  收放物品     ·     WASD  换座位     ·     F  起身"
  elif g.chair!=null:action+=("     /     " if action else "")+"F   坐下"
  if g.zone>=0:action=""
  if g.wings4.active:
   var wing=g.wings4
   if wing.key_near>=0:
    action="E   "+("关门" if wing.opened.has(wing.key_near) else "开门")+"     /     "+wing.number(wing.storey,wing.key_near%100)
   elif g.player.x< -4.5 and g.player.y<-.65:action="E   回到公共区"
  if g.library.enabled:action=g.library.hint()
  var prompt=g.story9.prompt()
  if prompt!="":action=prompt
  if action:
   var w=font.get_string_size(action,HORIZONTAL_ALIGNMENT_LEFT,-1,20).x+62
   plate(Rect2(center.x-w/2,center.y+42,w,46),panel,23)
   label(action,center.x,center.y+73,20,paper,.5)
  if g.faded>0:
   var w=font.get_string_size(g.flash,HORIZONTAL_ALIGNMENT_LEFT,-1,18).x+48
   plate(Rect2(center.x-w/2,43,w,40),panel,20)
   label(g.flash,center.x,70,18,cream,.5)
  var h="WASD  移动     I  图书馆     N  刷新同学     2  教室     V  航拍     Esc  菜单"
  if g.fly:h="WASD  移动     空格 / Q  升降     F7  机位     F9  阵雨     V  回到地面"
  elif g.player.y< -168.55 and g.zone<0:h="沿街漫步       F7  航拍       T  时段       F9  阵雨       H  隐藏界面"
  if g.nearby>=0 or g.inside>=0:h="E  开关门     F  坐下或起身     WASD  走动或换座     M  选教室     I  阅览厅     J  报告厅     K  多媒体教室"
  if g.zone>=0:h="F  进入一楼走廊       L  楼层与房间       E  回到室外       G  切换场馆"
  if g.wings4.active:h="E  开关门     L  楼层目录     PgUp / PgDn  换层     F  公共区     X  回到室外"
  if g.library.enabled:h="R  阅读    Q  坐下    J  报告厅    K  多媒体教室    F  走廊    X  离馆"
  if g.field6.active>=0:h="WASD  行走     E  返回阅览厅     J  报告厅     K  多媒体教室     X  离馆"
  if g.zone in [5,6]:h+="     Y  去内院"
  if g.fine.kind!="":h="J  返回原处     WASD  走动     L  楼层目录     X  回到室外"
  elif g.zone>=0 and g.fine.option(g)!="":h="J  参观"+g.fine.option(g)+"     F  走廊与公共区     L  楼层目录     X  出楼"
  if g.swap8.nearby>=0:h="U  对比课桌     T  换时间     E  开关门     F  坐下起身     R  坐下后自习     Shift + N  显隐同学"
  if g.yard>=0:h="WASD  走动      Y  切换内院      E  回到公共区"
  if g.story9.active and not g.fly and not g.sitting and (g.zone<0 or g.library.enabled):
   h="WASD  移动     Shift  跑步     空格  交互     Tab  手记与带路     Esc  菜单"
  if g.hint_time>0 or g.fly or g.zone>=0 or g.yard>=0:
   var w=font.get_string_size(h,HORIZONTAL_ALIGNMENT_LEFT,-1,18).x+58
   plate(Rect2(center.x-w/2,size.y-84,w,53),panel,26)
   label(h,center.x,size.y-51,18,paper,.5)
  else:
   label("Esc   菜单",size.x-39,size.y-32,16,Color(.1,.1,.1),1)
   label("Esc   菜单",size.x-40,size.y-33,16,paper,1)
  return
 if g.mode=="study8":
  g.study8.draw(self)
  return
 if g.mode=="book5":
  g.library.draw_book(self)
  return
 draw_rect(Rect2(Vector2.ZERO,size),Color(.015,.052,.065,.73))
 draw_set_transform(shift)
 if g.mode=="album":
  draw_rect(Rect2(-shift,size),Color("071616"))
  if g.still:draw_texture_rect(g.still,Rect2(0,0,1440,810),false)
  plate(Rect2(34,33,272,46),panel,9)
  label("Blender 渲染图   /   第二版",53,63,18,paper)
  btn("return","返回原处    B",1242,32,162,46)
  plate(Rect2(33,692,1374,88),Color(.014,.081,.084,.93),13)
  label("0"+str(g.image_index+1)+"   /   06",62,745,20,cream)
  label(g.CAPTIONS[g.image_index],191,747,33,paper,0,true)
  for j in 6:
   var x=555+j*52
   hit.append([Rect2(x-24,708,48,56),"slide"+str(j)])
   draw_circle(Vector2(x,736),7 if j==g.image_index else 5,cream if j==g.image_index or hover=="slide"+str(j) else Color("64827e"))
  btn("prev","←   上一张",890,711,114,49)
  btn("next","下一张   →",1016,711,114,49)
  btn("there","从这里漫游    Enter",1143,711,238,49,true)
 elif g.mode=="directory":
  var wing=g.wings4
  var i=wing.selected
  var l=wing.level
  var list=wing.plans[i][l]
  plate(Rect2(118,64,1204,684),paper,18)
  label("楼层与房间",163,136,43,ink,0,true)
  label("模拟楼层、房号和用途    /    已到访 %s 间"%wing.toured.size(),448,131,18,teal)
  btn("return","返回漫游   L",1110,95,164,50,true)
  draw_line(Vector2(165,166),Vector2(1276,166),Color("cbd6ce"),1.4)
  for j in g.zones.size():
   btn("site"+str(j),g.zones[j][1],164+(j%3)*151,197+(j/3)*69,140,57,j==i)
  draw_line(Vector2(642,198),Vector2(642,606),Color("cbd6ce"),1.4)
  label(g.zones[i][1],677,230,31,ink,0,true)
  var spacing=mini(81,590/wing.plans[i].size())
  for j in wing.plans[i].size():btn("deck"+str(j),str(j+1)+"F",678+j*spacing,252,spacing-5,42,l==j)
  for j in list.size():
   var done=wing.toured.has(wing.stamp(i,l,j))
   btn("bay"+str(j),wing.number(l,j)+"   "+wing.catalog[list[j]][0]+("   ✓" if done else ""),677+j%2*292,320+(j/2)*58,277,48,done)
  draw_line(Vector2(165,631),Vector2(1276,631),Color("cbd6ce"),1.4)
  label("选房间可直达室内，也可以沿走廊按 E 开门，从尽头楼梯上下楼。",164,693,18,teal)
  btn("legacy","去公共区",904,656,157,53)
  btn("aisle","到本层走廊",1074,656,190,53,true)
 elif g.mode=="build":
  plate(Rect2(152,99,1136,613),paper,18)
  label("走进校园",199,175,43,ink,0,true)
  label("场馆与公共空间   /   室内布局为示意",430,168,18,teal)
  btn("return","返回漫游   G",1087,134,159,46,true)
  var names=["阅览区","接待大厅","篮球场","公共区","取餐区","公共区","公共区","实验室","观众席","公共区","公共区","取餐区","公共区","画室","公共区"]
  names.append("机房大厅")
  for i in g.zones.size():
   btn("hall"+str(i),g.zones[i][1]+"  ·  "+names[i],203+i%3*351,210+(i/3)*66,331,54,i==g.zone)
  label("进入后按 F 去走廊，按 E 回到门外。",207,650,19,teal)
  btn("directory","楼层与房间   L",864,615,193,52,true)
  btn("map","教室与地图  M",1071,615,169,52,true)
 elif g.mode=="map":
  plate(Rect2(95,27,1250,756),paper,21)
  label("校园导览",136,87,39,ink,0,true)
  label("左键点数字前往地标，右键点地图到附近空地",339,81,18,teal)
  btn("ridge","书山亭",856,51,129,43)
  btn("build","场馆   G",1002,51,127,43)
  btn("return","返回漫游   M",1144,51,158,43,true)
  draw_texture_rect(guide,Rect2(120,114,1200,525),false)
  hit.append([Rect2(783,225,37,39),"ridge"])
  for i in 9:
   var p=g.MAP_MARKERS[i]
   var pt=Vector2(720+1.25*p[0],376.5-1.25*p[1])
   if hover=="go"+str(i):draw_arc(pt,23,0,TAU,40,Color("d98145"),3,true)
   hit.append([Rect2(pt-Vector2(28,23),Vector2(56,46)),"go"+str(i)])
  var marker=g.player if g.zone<0 else g.exterior_pose[0]
  var player_pt=Vector2(720+1.25*marker.x,376.5-1.25*marker.y)
  if Rect2(121,115,1198,523).has_point(player_pt):
   draw_arc(player_pt,21,0,TAU,48,Color("b3332d"),2.7,true)
   var t=Vector2(sin(g.yaw),-cos(g.yaw))
   draw_colored_polygon(PackedVector2Array([player_pt+t*31,player_pt+t.rotated(.28)*20,player_pt+t.rotated(-.28)*20]),Color("b3332d"))
  for j in 3:btn("school"+str(j),g.NAMES[j],125+j*117,655,108,38,g.selected==j)
  for j in 5:btn("floor"+str(j),str(j+1)+"F",129+j*67,705,58,36,g.floor_sel==j)
  var count=0
  for i in g.rooms.size():
   var r=g.rooms[i]
   if g.selected!=r[0] or g.floor_index(r[3])!=g.floor_sel:continue
   btn("room"+str(i),str(int(r[4])),502+count%10*82,655+47*(count/10),74,39,g.reached.has(str(i)))
   count+=1
  label("地图数据 © OpenStreetMap contributors  ·  ODbL 1.0     |     楼层、房号和道路为模拟布局    ·    深绿色为已到访的教室",720,769,14,teal,.5)
 else:
  plate(Rect2(365,104,710,602),paper,20)
  label("重返茂名一中",415,183,49,ink,0,true)
  label("画外的你    /    空格  交谈     Tab  剧情手记     Y  回到 201 室",418,221,20,teal)
  draw_line(Vector2(419,250),Vector2(1018,250),Color("cbd6ce"),1.4)
  var lines=["W A S D     行走      ·      Shift     跑步      ·      鼠标     环顾","E     开关门      ·      F     坐下起身      ·      WASD     换座","M   教室    ·    L   房间    ·    G   场馆    ·    0   书山    ·    1−9   传送","V     航拍      ·      空格 / Q     升降      ·      T     切换光线","C    取景    ·    H    隐藏界面    ·    F11    全屏    ·    P    声音"]
  for j in lines.size():label(lines[j],419,294+j*43,20,ink)
  btn("lib5","图书馆   I",418,507,182,42)
  btn("regen","刷新同学   N",626,507,182,42)
  btn("students","同学    "+("显示中" if g.crowd.enabled else "已隐藏"),833,507,182,42)
  btn("return","继续漫游",418,559,182,42,true)
  btn("map","校园导览",626,559,182,42)
  btn("quit","退出游戏",833,559,182,42)
  btn("sound","声音    "+("关" if g.quiet else "开"),418,611,182,42)
  btn("quality",("高清 60" if g.quality else "省电 30")+"    F8",626,611,182,42)
  btn("album","校园相册   B",833,611,182,42)
  label("F5  抓外卖   ·   F6  海心路   ·   F7  航拍   ·   F9  阵雨    /    © OpenStreetMap contributors",716,685,16,teal,.5)
func _gui_input(ev):
 if game.mode=="walk":return
 if not (ev is InputEventMouseMotion or ev is InputEventMouseButton):return
 if game.story9.ui.gui(self,ev):return
 if game.mode=="book5":
  game.library.paper.gui(self,game.library,ev)
  return
 if game.mode=="study8":
  if not game.scan and not game.verify:game.study8.gui(game,ev)
  return
 if game.mode=="map" and ev is InputEventMouseButton and ev.pressed and ev.button_index==MOUSE_BUTTON_RIGHT:
  var uv=ev.position-shift
  if Rect2(120,114,1200,525).has_point(uv):
   game.to_park((uv.x-720.)/1.25,(376.5-uv.y)/1.25)
  return
 var key=""
 for e in hit:
  if e[0].has_point(ev.position-shift):key=e[1];break
 if key!=hover:
  hover=key
  mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND if key else Control.CURSOR_ARROW
  queue_redraw()
 if ev is InputEventMouseButton and ev.pressed and ev.button_index==MOUSE_BUTTON_LEFT:
  if key=="return":game.open_panel("walk")
  elif key=="quit":game.stop_sounds();get_tree().quit()
  elif key=="lib5":game.visit(0,true)
  elif key=="regen":game.open_panel("walk");game.refresh_students()
  elif key=="students":game.toggle_students();queue_redraw()
  elif key=="album":game.show_still(game.image_index)
  elif key=="ridge":game.hilltop()
  elif key=="there":game.go_to_still()
  elif key=="prev":game.show_still(game.image_index-1)
  elif key=="next":game.show_still(game.image_index+1)
  elif key.begins_with("slide"):game.show_still(int(key.substr(5)))
  elif key=="map":game.open_panel("map")
  elif key=="build":game.open_panel("build")
  elif key=="directory":game.wings4.select_directory()
  elif key=="legacy":game.visit(game.wings4.selected,true)
  elif key=="aisle":game.wings4.go(game.wings4.selected,game.wings4.level,0)
  elif key.begins_with("site"):game.wings4.selected=int(key.substr(4));game.wings4.level=0
  elif key.begins_with("deck"):game.wings4.level=int(key.substr(4))
  elif key.begins_with("bay"):game.wings4.go(game.wings4.selected,game.wings4.level,int(key.substr(3)),true)
  elif key.begins_with("hall"):game.visit(int(key.substr(4)),true)
  elif key=="sound":game.mute()
  elif key=="quality":game.power8()
  elif key.begins_with("go"):game.travel(int(key.substr(2)))
  elif key.begins_with("room"):game.to_room(int(key.substr(4)))
  elif key.begins_with("school"):game.selected=int(key.substr(6))
  elif key.begins_with("floor"):game.floor_sel=int(key.substr(5))
  queue_redraw()
