extends RefCounted
const TXT=Color("fffbef")
const MUTED=Color("b3c8c4")
const BASE=Color("0d2529ef")
const RED=Color("ff584a")
const GOLD=Color("ffce70")
const COOL=Color("80ead8")
var h
var a
func text(t,x,y,n=18,c=TXT,anchor=0.):
 h.label(t,x,y,n,c,anchor)
func box(x,y,w,height,c=BASE,r=10.):
 h.plate(Rect2(x,y,w,height),c,r)
func line(x,y,u,v,c=TXT,width=1.):
 h.draw_line(Vector2(x,y),Vector2(u,v),c,width,true)
var atlas
var mid
var ratio
var bounds=Rect2(32,570,455,175)
func mark(p):
 var q=bounds.get_center()+(p-mid)*Vector2(ratio,-ratio)
 return q.clamp(bounds.position+Vector2(9,9),bounds.end-Vector2(9,9))
func map():
 box(22,525,475,257)
 text("全校巡逻" if not a.zoom else "附近街区",38,554,18)
 text("M  切换范围      北 ↑",479,552,15,COOL,1.)
 if atlas==null:
  var pic=Image.create(901,341,false,Image.FORMAT_RGB8)
  for y in 341:
   for x in 901:
    var wall=a.field[y][x]=="#"
    var col=Color("18343b") if wall else Color("427571")
    if x>490 and x<614 and y>151 and y<245 and wall:col=Color("1b5068")
    pic.set_pixel(x,y,col)
  var road=a.g.boundary17.data.north_road
  for j in range(1,road.points.size()):
   var lo=road.points[j-1]
   var hi=road.points[j]
   for y in range(roundi(lo[1]),roundi(hi[1])+1):
    var x=roundi(lerpf(lo[0],hi[0],(y-lo[1])/(hi[1]-lo[1])))
    pic.fill_rect(Rect2i(450+x-4,170-y,8,1),Color("97b3a4"))
  var tower=a.g.boundary17.data.tower
  pic.fill_rect(Rect2i(450+roundi(tower[0])-4,170-roundi(tower[1])-6,9,11),Color("172934"))
  pic.generate_mipmaps()
  atlas=ImageTexture.create_from_image(pic)
 ratio=1.55 if a.zoom else 455./901.
 var half=bounds.size/(2.*ratio)
 mid=a.pos.clamp(Vector2(-450,-170)+half,Vector2(450,170)-half) if a.zoom else Vector2.ZERO
 h.draw_texture_rect_region(atlas,bounds,Rect2(Vector2(450+mid.x,170-mid.y)-half,2.*half))
 for r in [["图书馆",-30,29],["博学",119,89],["博文",-148,83],["致远",-257,-92],["行健馆",162,-106],["大礼堂",-137,-101],["抱朴园",338,89],["西区楼",-386,1],["西北楼",-235,96],["格致楼",-45,102],["大操场",373,-59],["学海",83,-37]]:
  var q=Vector2(r[1],r[2])
  var loc=mark(q)
  if absf(q.x-mid.x)>half.x-22. or absf(q.y-mid.y)>half.y-11.:continue
  text(a.g.location17(r[0]),loc.x,loc.y+4,13 if a.zoom else 11,Color("e3f3eb"),.5)
 if a.focus!=null and a.focus.known:
  var prev=mark(a.focus.at)
  for idx in range(a.focus.segment,a.focus.route.size()):
   var vec=mark(a.focus.route[idx])
   if prev.distance_to(vec)>1.:h.draw_dashed_line(prev,vec,Color("ffcc88"),1.65,4.,true,true)
   prev=vec
  h.draw_circle(mark(a.focus.door),7,COOL,false,1.8,true)
 for k in a.stalls.size():
  var loc=a.stalls[k][2]
  if a.zoom and (absf(loc.x-mid.x)>half.x or absf(loc.y-mid.y)>half.y):continue
  var p=mark(loc)
  h.draw_circle(p,9.,BASE,true,-1.,true)
  text(a.SPOTS[k].id,p.x,p.y+5,14,GOLD if k<3 else COOL,.5)
 for actor in a.suspects:
  if actor.done:continue
  var p=mark(actor.at if actor.known else actor.zone)
  var pulse=fposmod(a.clock*1.36,1.)
  if not actor.known:
   var r=ratio*26.+1.2*pulse
   h.draw_circle(p,r,Color(1.,.15,.1,.18),true,-1.,true)
   h.draw_circle(p,r,RED,false,2.3,true)
   continue
  h.draw_circle(p,8.+pulse*11,Color(1,.28,.18,1.-pulse),false,2.,true)
  h.draw_circle(p,6.8,TXT,true,-1.,true)
  h.draw_circle(p,5.,RED,true,-1.,true)
 var p=mark(a.pos)
 var front=Vector2(sin(a.heading),-cos(a.heading))
 var axis=front.orthogonal()
 h.draw_circle(p,10.,Color("0b292add"),true,-1.,true)
 h.draw_colored_polygon(PackedVector2Array([p+front*10,p-front*7+axis*7,p-front*3,p-front*7-axis*7]),COOL)
 text("1 南门   2 东门   3 北门",39,768,14,GOLD)
 text("A–E 围墙   塔 电塔",219,768,14,COOL)
 text("圈 搜索   ● 目标",474,768,14,RED,1.)
func draw(u,game):
 h=u
 a=game
 if not a.g.shown and not a.paused:return
 var sc=minf(h.size.x/1440.,h.size.y/810.)
 h.draw_set_transform(h.size*.5-Vector2(720,405)*sc,0,Vector2(sc,sc))
 box(28,26,314,120)
 box(45,45,6,25,GOLD,3)
 text("抓外卖",63,66,25)
 text("校园巡逻   /   %02d:%02d"%[int(a.clock/60.),int(a.clock)%60],322,64,15,MUTED,1.)
 line(46,82,324,82,Color("38605e"))
 text("本班  %d 单"%a.gain,48,121,19)
 text("%d 元"%(a.caught*2),186,121,21,GOLD,.5)
 text("%d 份饭"%a.caught,319,121,19,COOL,1.)
 if not a.written:text("本次保存失败",54,172,16,RED)
 var speed=roundi(absf(a.speed)*3.6)
 box(1222,678,190,107)
 text("%02d"%speed,1240,741,49)
 text("km/h",1311,740,16,MUTED)
 text("D" if a.speed>=0 else "R",1389,718,21,COOL,1.)
 box(1240,756,153,6,Color("345856"),3)
 box(1240,756,maxf(4,153.*speed/50.),6,GOLD,3)
 map()
 if a.screen>0 and a.feed:
  box(1040,26,372,276,BASE)
  h.draw_circle(Vector2(1063,49),5. if sin(a.clock*14)>0 else 4.,RED)
  text("监控报警     %02d"%(a.film_id+1),1079,56,17)
  text(a.SPOTS[a.film_id].title,1396,55,16,GOLD,1.)
  h.draw_texture_rect(a.feed.get_texture(),Rect2(1050,69,352,198),false)
  text("发现取餐人   ·   红点实时跟踪中",1055,291,15,TXT)
  if a.flashing>.0:h.draw_rect(Rect2(1041,27,370,274),Color(1.,.27,.18,a.flashing),false,3.)
 if a.focus!=null:
  var act=a.focus
  var delta=(act.at if act.known else act.zone)-a.pos
  var angle=wrapf(atan2(delta.x,delta.y)-a.heading,-PI,PI)
  var dir="前方" if absf(angle)<.32 else ("身后" if absf(angle)>2.60 else ("向右" if angle>0 else "向左"))
  var site=a.SPOTS[act.id]
  var prompt=site.id+"  "+site.title+"    /    "+dir+"  "+(str(ceili(delta.length()))+" m" if act.known else "约 "+str(roundi(delta.length()/10.)*10)+" m")
  box(467,34,506,55,Color("8b2c27f5"))
  text(prompt,720,69,21,TXT,.5)
  var state="监控盲区   ·   在红圈内寻找取餐人"
  if act.known:
   state=("发现保安，加速逃往" if act.flee else "取餐后前往")+a.g.location17(act.school)+"   "+str(ceili(act.remaining))+" m"
  if not act.pickup:state+="    /    约 %d 秒取餐"%maxi(0,ceili(act.merge_at-act.s))
  box(487,94,466,36,BASE,6.)
  text(state,720,118,16,GOLD,.5)
  if act.known:
   var wp=act.body.sk.global_position+Vector3.UP*(1.54*act.body.sk.scale.y+.15)
   if not a.g.rig.is_position_behind(wp):
    var spot=(a.g.rig.unproject_position(wp)-h.size*.5)/sc+Vector2(720,405)
    if Rect2(25,106,1390,558).has_point(spot):
     h.draw_circle(spot,10.,TXT,true,-1.,true)
     h.draw_circle(spot,7.,RED,true,-1.,true)
     h.draw_arc(spot,14.+sin(a.clock*7.),0.,TAU,44,RED,2.,true)
 elif a.toast_time<=0.:
  box(554,34,332,52)
  text("巡逻中    ·    等待取餐报警",720,68,19,TXT,.5)
 var caption="W 加速    S 倒车    A D 转向    Shift 提速    Q 急刹    C 回头    R 归位    Esc 暂停"
 box(510,739,694,47)
 text(caption,857,769,16,TXT,.5)
 if a.toast_time>0. or a.distance<=3.7 or a.blocked>0.:
  var msg=a.toast if a.toast_time>.0 else "空格  /  E     拦下取餐人" if a.distance<=3.7 else "前方受阻，倒车转向或按 R 归位"
  box(502,663,436,58,GOLD if a.toast_time>0. else BASE)
  text(msg,720,700,21,BASE if a.toast_time>0. else TXT,.5)
 elif a.clock<10.:
  box(500,665,440,53)
  text("取餐后靠近，按空格或 E 拦下",720,699,20,GOLD,.5)
 if a.paused:
  h.draw_rect(Rect2(-700,-600,2900,2000),Color("061b2099"))
  box(433,244,574,330,Color("0e282cfa"),16)
  text("巡逻暂停",720,310,34,TXT,.5)
  text("本班成功 %d 单    ·    错过 %d 单    ·    最佳 %d 单"%[a.gain,a.escape,a.record],720,361,19,MUTED,.5)
  text("本班收入   %d 元   +   %d 份饭"%[2*a.gain,a.gain],720,407,23,GOLD,.5)
  text("每次拦下取餐人，获得 2 元和 1 份饭。奖励仅在游戏内使用。",720,449,16,MUTED,.5)
  text("Enter  继续巡逻           X  结束并返回校园",720,525,20,TXT,.5)
 h.draw_set_transform(Vector2.ZERO,0.,Vector2.ONE)
