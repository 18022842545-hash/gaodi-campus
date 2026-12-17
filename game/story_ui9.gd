extends RefCounted
const MODES=["title9","prologue9","talk9","log9","shot9","shutter9","end9"]
const INK=Color("1c2740")
const GOLD=INK
const WHITE=INK
const MUTED=Color("1c2740c7")
const PAPER=Color.WHITE
const BLUE=INK
const PANEL=Color("ffffffed")
var bubbles=preload("res://week/balloon.gd").new()
var s
var hits=[]
var h

func scale_for(u):
 return minf(u.size.x/1440.,u.size.y/810.)

func label(t,x,y,sz,c=WHITE,a=0.,classic=false):
 h.label(t,x,y,maxf(sz,16.3),c,a,false)

func line(x,y,x2,y2,c,w=1.):
 h.draw_line(Vector2(x,y),Vector2(x2,y2),c,w,true)

func corners(r,c,d=23.,w=2.):
 for a in [-1,1]:
  for b in [-1,1]:
   var p=r.get_center()+Vector2(a,b)*r.size*.5
   h.draw_line(p,p-Vector2(a*d,0),c,w,true)
   h.draw_line(p,p-Vector2(0,b*d),c,w,true)

func aperture(x,y,r,c):
 var p=Vector2(x,y)
 h.draw_arc(p,r,0.,TAU,56,c,2.,true)
 for i in 6:
  var a=i*TAU/6.
  h.draw_line(p+Vector2.from_angle(a)*r,p+Vector2.from_angle(a+1.92)*r*.54,c,1.8,true)

func button(key,txt,i,x,y,w,height,bright=false):
 var r=Rect2(x,y,w,height)
 var active=s.selected==i
 hits.append([r,key,i])
 h.plate(r,INK if active else PANEL,mini(24,int(height/2)))
 var c=Color.WHITE if active else INK
 var base=y+height*.5+7
 label(str(i+1),x+27,base-1,17,Color(c,.65),.5)
 label(txt,x+53,base,20,c)

func draw(u):
 var mode=s.g.mode
 if mode=="sprint9":
  s.relay.draw(u)
  return true
 if mode=="walk" and s.transition>0.:
  u.draw_rect(Rect2(Vector2.ZERO,u.size),Color(1.,1.,1.,.96*s.transition/.34))
  return true
 if mode=="walk" and s.g.shown and not s.g.race.running() and s.can_photo() and not s.g.photo_view:
  h=u
  camera()
  return true
 if mode not in MODES:return false
 h=u
 hits.clear()
 var sc=scale_for(h)
 var offset=h.size*.5-Vector2(720,405)*sc
 var whole=Rect2(-offset/sc,h.size/sc)
 h.draw_set_transform(offset,0.,Vector2.ONE*sc)
 var actions=s.actions()
 match mode:
  "title9":
   h.plate(Rect2(66,71,433,170),PANEL,29)
   label("重返茂名一中",100,155,51,INK)
   label("高地校区    ·    放学以后",104,207,21,MUTED)
   var mods=s.g.mods
   var info="共创    %d 条路线    %d 封来信"%[mods.courses.size(),mods.letters.size()]
   if mods.skipped>0:info+="    已跳过 %d 份"%mods.skipped
   h.plate(Rect2(904,686,480,80),PANEL,24)
   label(info,1360,719,17,INK,1.)
   label("地图数据 © OpenStreetMap contributors  ·  许可见 credits",1360,748,16,MUTED,1.)
   for i in actions.size():
    button(actions[i][0],actions[i][1],i,66,268+i*64,369,52)
   h.plate(Rect2(66,684,369,46),PANEL,23)
   label("↑ ↓  选择      Enter  确认      F8  "+("省电" if s.g.quality else "高清"),250,714,17,INK,.5)
  "prologue9":
   h.plate(Rect2(39,30,278,48),PANEL,24)
   label("博学广场    毕业前一天",65,61,19)
   h.plate(Rect2(1227,30,158,48),PANEL,24)
   label("空格   跳过",1306,61,18,INK,.5)
   h.plate(Rect2(320,673,800,72),PANEL,26)
   label("校刊今晚就要交了。翻到最后一页，我才发现……" if s.timer<3.0 else "我们拍了整整三年，怎么一张小满的照片都没有？",720,719,25,INK,.5)
  "talk9":
   var names=[]
   for opt in actions:names.append(opt[1])
   var actor=s.talker.get("a",{})
   var rects=bubbles.draw(h,s.speaker,"\n".join(s.lines),actor,{},names,s.selected)
   for i in rects.size():hits.append([rects[i],actions[i][0],i])
   if bubbles.more.has_area():hits.append([bubbles.more,"continue_line",-1])
  "log9":journal(whole,actions)
  "shot9","end9":postcard(whole,actions)
 h.draw_set_transform(Vector2.ZERO)
 return true

func journal(whole,actions):
 h.draw_rect(whole,Color("1c27403b"))
 h.plate(Rect2(101,72,1238,666),PAPER,27)
 line(149,162,1294,162,Color("1c27402b"))
 aperture(156,117,18,GOLD)
 label("校刊社手记",197,129,33,WHITE,0,true)
 label("第一章   /   画外的你",402,126,19,MUTED)
 label("Tab    合上手记",1287,124,18,WHITE,1.)

 label("本章进度    /    "+("故事暂停中" if not s.active and s.stage in [1,2,3,4,5] else ("已完成" if s.stage==6 else "追踪目标")),155,223,19,BLUE)
 label(s.TITLES[s.stage],152,287,43,INK,0,true)
 for i in 5:
  var x=156+i*103
  h.plate(Rect2(x,319,94,5),BLUE if i<s.stage-1 or s.stage==6 else (Color("1c2740aa") if i==s.stage-1 else Color("1c274023")),2)
  label(["约定","打听","调查","相遇","快门"][i],x+46,358,17,BLUE if i<s.stage else Color("1c27409e"),.5)
 label(s.TIPS[s.stage],155,416,19,INK)
 var guide=[
  ["可以随时离开任务，回到校园里走一走。","想继续故事时按 Tab，进度会自动保留。"],
  ["先在博学广场找到阿澈。他拿着校刊的清样，","似乎有什么话想跟你说。"],
  ["不止广场上的两个人知道消息。路过的学生、","图书馆的读者和教室里的同学都能帮你。"],
  ["I  进入图书馆。沿中央通道向前，找左侧第三排。","Y  前往博学 201。后排桌上还有一条底片。"],
  ["从"+s.found+"里找到了学海的倒影。","5  回到湖边，找西岸的红栏杆。"],
  ["合影时让所有人都入镜，再向后退一点。" if s.ending==0 else "向东看，找到红楼和水里的倒影。","按空格试拍，可以重拍或留下这张照片。"],
  ["封底已选定   ·   "+s.ENDS[s.ending],"已经发现 %d / 2 张封底。"%s.archive.size()]][s.stage]
 for j in 2:label(guide[j],155,468+34*j,18,BLUE)
 label(("已自动保存进度" if s.serial else "任务按阶段自动保存") if s.saved_ok else "本次进度保存失败",155,573,16,Color("1c2740ab"))
 if s.relay.best>0.:label("接力最佳    %.2f 秒"%s.relay.best,660,573,16,BLUE,1.)
 label("毕业留言    /    "+str(s.notes.size())+" 位同学",760,223,20,BLUE)
 label("收集 3 份和 6 份留言，合影时会有更多同学来。",760,260,17,Color("1c2740cc"))
 if s.notes.is_empty():
  line(760,302,1281,302,Color("1c274027"))
  label("「 给我们班留一句话吧。」",1014,418,29,BLUE,.5,true)
  label("靠近同学按空格，选择请对方写留言。",1015,466,18,BLUE,.5)
 for j in 4:
  var i=s.album_page*4+j
  if i>=s.notes.size():break
  var n=s.notes[i]
  var y=307+j*70
  label(n[1],760,y,18,BLUE)
  label(n[2],760,y+28,minf(17.,510./n[2].length()),INK)
  line(760,y+42,1282,y+42,Color("1c274027"))
 if s.notes.size()>4:
  for k in 2:
   var r=Rect2(1077+k*106,564,99,38)
   h.plate(r,Color("1c274011"),4)
   label("← 上一页" if k==0 else "下一页 →",r.get_center().x,589,16,BLUE,.5)
   hits.append([r,"prev" if k==0 else "next",-1])
 line(155,617,1284,617,Color("1c274025"),1.)
 var w=(1128.-(actions.size()-1)*12.)/actions.size()
 for j in actions.size():button(actions[j][0],actions[j][1],j,155+(w+12)*j,648,w,56,true)

func postcard(whole,actions):
 var selecting=s.g.mode=="shot9"
 var n=s.ending if selecting else s.preview_ending
 h.draw_rect(whole,Color("fffffff2"))
 h.plate(Rect2(62,108,843,588),PAPER,22)
 var r=Rect2(81,127,805,453)
 h.draw_rect(r,INK)
 if s.card:
  var scale=minf(r.size.x/s.card.get_width(),r.size.y/s.card.get_height())
  var sz=s.card.get_size()*scale
  h.draw_texture_rect(s.card,Rect2(r.get_center()-sz*.5,sz),false)
 else:label("没有找到这张照片",485,355,22,MUTED,.5)
 label(s.ENDS[n],104,648,36,INK,0,true)
 label("学海   /   高地校区",861,644,18,BLUE,1.)
 aperture(987,165,18,GOLD)
 label("选择封底" if selecting else "第一章   /   完",1032,171,20,GOLD)
 label("这一张，怎么样？" if selecting else ("终于同框" if n==0 else "等风停"),963,260,47,WHITE,0,true)
 var msg=["小满笑了。她翻过照片，在背面写下","你的名字，紧挨着她的名字。","「这次，拍照的人也算进去了。」"] if n==0 else ["这一次，镜头里没有一个人。","小满却说，这是她最喜欢的合影。","「你看，我们每天都在这些窗里。」"]
 if selecting:msg=["为校刊留下这张照片，","或者再靠近一点，重新构图。","选定后会保存在本机。"]
 for j in 3:label(msg[j],966,327+j*39,21,WHITE if j==2 else MUTED)
 if not selecting:label("照片已保存在本机" if s.card_path!="" else ("试拍预览" if not s.g.allow_save else "未找到照片文件"),967,469,17,GOLD)
 for j in actions.size():button(actions[j][0],actions[j][1],j,965,501+65*j,362,53)
 if s.flash>0.:h.draw_rect(whole,Color(1.,1.,.97,clampf(s.flash*3.2,0.,1.)))

func tracker(u):
 h=u
 var w=h.size.x
 if s.active:
  h.plate(Rect2(w-375,26,347,83),PANEL,22)
  aperture(w-346,52,11.,GOLD)
  label(s.TITLES[s.stage],w-320,60,21,WHITE)
  label("Tab  手记与带路",w-46,58,15,GOLD,1.)
  var text=["","找到博学广场上的阿澈","找一位同学打听小满","找书签  /  或去博学 201 调查底片" if s.route==0 else "调查底片  /  或去图书馆找书签","去学海西岸找小满","后退到取景点，按空格拍照",""][s.stage]
  if not s.g.crowd.enabled and s.stage==2:text="按 Shift + N 重新显示同学"
  label(text,w-350,90,17,MUTED)
  if not s.target.is_empty():pin()
 else:
  h.plate(Rect2(w-491,26,462,48),PANEL,22)
  label("空格  交谈      Tab  手记      M  教室      L  房间      B  相册",w-260,57,17,WHITE,.5)

func pin():
 var cam=s.g.rig
 var o=s.target
 var loc=o.pos
 var p=loc+Vector3.UP*(2.15 if o.kind in ["lead","person","goal"] else (.28 if o.kind=="camera" else .39))
 if o.has("a") and o.kind in ["lead","person"]:
  p=loc+Vector3.UP*((1.45 if o.a.style==3 else 1.54)*o.a.sk.scale.y+.135)
 var distance=Vector2(loc.x-s.g.player.x,-loc.z-s.g.player.y).length()
 var v=Vector2(p.x-cam.position.x,cam.position.z-p.z)
 var aim=angle_difference(s.g.yaw,atan2(v.x,v.y))
 var pt=cam.unproject_position(p)
 var inside=not cam.is_position_behind(p) and Rect2(115,145,h.size.x-230,h.size.y-280).has_point(pt)
 var word=o.who+("   %d m"%ceili(distance) if distance>3.5 else "")
 if not inside:
  var left=aim<0
  if absf(aim)<.45:
   pt=Vector2(h.size.x*.5,(158. if p.y>cam.position.y else h.size.y-152))
   word=("↑ " if p.y>cam.position.y else "↓ ")+word
  else:
   pt=Vector2(126 if left else h.size.x-126,h.size.y*.46)
   word=("←   "+word if left else word+"   →")
 pt.y+=sin(s.clock*3)*2.
 var len1=h.font.get_string_size(word,HORIZONTAL_ALIGNMENT_LEFT,-1,17).x+34
 h.plate(Rect2(pt.x-len1*.5,pt.y-43,len1,33),PANEL,20)
 label(word,pt.x,pt.y-20,17,GOLD,.5)
 var dx=Vector2(9,0)
 var dy=Vector2(0,10)
 h.draw_colored_polygon(PackedVector2Array([pt+dx,pt+dy,pt-dx,pt-dy]),GOLD)
 h.draw_circle(pt,3.3,INK)

func camera():
 var size=h.size
 var mid=size*.5
 var good=s.composition()
 var c=Color.WHITE if good else Color("b3243f")
 var r=Rect2(Vector2(56,56),size-Vector2(112,112))
 corners(r,c,33.,3.)
 for j in [1,2]:
  var x=r.position.x+r.size.x*j/3.
  var y=r.position.y+r.size.y*j/3.
  line(x,r.position.y,x,r.end.y,Color(1,1,1,.25))
  line(r.position.x,y,r.end.x,y,Color(1,1,1,.25))
 corners(Rect2(mid-Vector2(44,29),Vector2(88,58)),c,10.)
 h.plate(Rect2(85,80,241,43),PANEL,20)
 aperture(110,101,12.,GOLD)
 label("最后一张底片    /    01",140,108,18)
 var help="合影已入镜" if s.ending==0 else "钟楼与倒影已入镜"
 if not good:
  var aim=angle_difference(s.g.yaw,deg_to_rad(54. if s.ending==0 else 66.))
  help="向右转   →" if aim>0 else "←   向左转"
  if absf(aim)<.34:help="后退一点，调整镜头高低" if s.ending==0 else "调整镜头高低"
 h.plate(Rect2(mid.x-296,size.y-113,592,49),PANEL,22)
 label(help+"     /     空格  拍照      Tab  重新站位",mid.x,size.y-82,19,c,.5)

func gui(u,e):
 if s.g.mode not in MODES:return false
 if s.g.mode=="prologue9" and e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT:
  s.guide()
  return true
 var p=(e.position-u.size*.5)/scale_for(u)+Vector2(720,405)
 for a in hits:
  if not a[0].has_point(p):continue
  if a[2]>=0 and a[2]!=s.selected:
   s.selected=a[2]
   u.queue_redraw()
  if e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT:
   if a[1]=="continue_line":bubbles.next()
   else:s.choose(a[1])
  break
 return true
