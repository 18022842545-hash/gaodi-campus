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
func mark(p):
 return Vector2(205.+p.x*1.08,567.-p.y*1.08)
func road(x,y,u,v,width=4.):
 h.draw_line(mark(Vector2(x,y)),mark(Vector2(u,v)),Color("517571"),width,true)
func map():
 box(22,440,326,343)
 text("巡 逻 区",40,469,16)
 text("北 ↑",329,469,14,MUTED,1.)
 if atlas==null:
  var pic=Image.create(290,231,false,Image.FORMAT_RGB8)
  for x in 290:
   for y in 231:
    var wall=a.field[y][x+33]=="#"
    var col=Color("142d32") if wall else Color("335855")
    if x>200 and y>45 and y<137 and wall:col=Color("1f495c")
    pic.set_pixel(x,y,col)
  atlas=ImageTexture.create_from_image(pic)
 h.draw_texture_rect(atlas,Rect2(mark(Vector2(-158,78)),Vector2(313.2,249.48)),false)
 road(-99,43.,84.,43.,5.)
 road(-98,44.,-98,-8.,6.)
 road(35,44.,35,-65.,5.)
 road(-52,-80,-52,-149,8.)
 road(-3,-78,-3,-148,8.)
 road(-62,-121,7,-121,7.)
 road(-29,-121,-29,-150,8.)
 road(-65,-77,6,-77,7.)
 box(158,658,34,30,Color("14332c"),3)
 text("图书馆",174,541,12,MUTED,.5)
 text("学海",289,598,13,MUTED,.5)
 text("广场",174,607,13,MUTED,.5)
 text("南门",174,726,12,MUTED,.5)
 for dest in [Vector2(-134,63),Vector2(107,63)]:
  var d=mark(dest)
  box(d.x-5,d.y-5,10,10,COOL,1.)
  text("博文" if dest.x<0 else "博学",d.x,d.y+21,12,COOL,.5)
 if a.target!=null:
  var prev=mark(a.target.at)
  for idx in range(a.target.segment,a.target.route.size()):
   var vec=mark(a.target.route[idx])
   h.draw_dashed_line(prev,vec,Color("ffb18bbb"),1.7,4.,true,true)
   prev=vec
  h.draw_circle(mark(a.target.door),10,COOL,false,1.8,true)
 for k in a.stalls.size():
  var p=mark(a.stalls[k][2])
  h.draw_circle(p,5.,BASE,true,-1.,true)
  h.draw_circle(p,3.,GOLD,true,-1.,true)
 for actor in a.suspects:
  if actor.done or not actor.pickup:continue
  var p=mark(actor.at)
  var pulse=fposmod(a.clock*1.36,1.)
  h.draw_circle(p,8.+pulse*11,Color(1,.28,.18,1.-pulse),false,2.,true)
  h.draw_circle(p,7.3,TXT,true,-1.,true)
  h.draw_circle(p,5.7,RED,true,-1.,true)
 var p=mark(a.pos)
 var front=Vector2(sin(a.heading),-cos(a.heading))
 var axis=front.orthogonal()
 h.draw_circle(p,8.,Color("0b292ac9"),true,-1.,true)
 h.draw_colored_polygon(PackedVector2Array([p+front*9,p-front*6+axis*6,p-front*3,p-front*6-axis*6]),COOL)
 text("▲ 你",39,762,13,COOL)
 text("● 取餐点",100,762,13,GOLD)
 text("● 目标",186,762,13,RED)
 text("■ 教学楼",258,762,13,COOL)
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
  text(a.SPOTS[a.film_id][0],1396,55,16,GOLD,1.)
  h.draw_texture_rect(a.feed.get_texture(),Rect2(1050,69,352,198),false)
  text("检测到取餐动作   ·   红点实时跟踪中",1055,291,15,TXT)
  if a.flashing>.0:h.draw_rect(Rect2(1041,27,370,274),Color(1.,.27,.18,a.flashing),false,3.)
 if a.target!=null:
  var delta=a.target.at-a.pos
  var angle=wrapf(atan2(delta.x,delta.y)-a.heading,-PI,PI)
  var dir="前方" if absf(angle)<.32 else ("身后" if absf(angle)>2.60 else ("向右" if angle>0 else "向左"))
  var prompt="%s   %d m    /    %s书院还剩 %d m"%[dir,ceili(a.distance),a.target.school,ceili(a.target.remaining)]
  box(518,34,404,55,Color("8b2c27f5"))
  text(prompt,720,69,21,TXT,.5)
  var state="发现保安，正在逃跑" if a.target.flee else "已取餐，尚未发现你"
  box(598,94,244,36,BASE,6.)
  text(state,720,118,16,GOLD,.5)
  var wp=a.target.body.sk.global_position+Vector3.UP*2.12
  if not a.g.rig.is_position_behind(wp):
   var spot=(a.g.rig.unproject_position(wp)-h.size*.5)/sc+Vector2(720,405)
   if Rect2(25,106,1390,558).has_point(spot):
    h.draw_circle(spot,10.,TXT,true,-1.,true)
    h.draw_circle(spot,7.,RED,true,-1.,true)
    h.draw_arc(spot,14.+sin(a.clock*7.),0.,TAU,44,RED,2.,true)
 elif a.toast_time<=0.:
  box(554,34,332,52)
  text("巡逻中    ·    等待取餐报警",720,68,19,TXT,.5)
 var caption="W 加速    S 刹车 / 倒车    A D 转向    Shift 提速    Q 急刹    C 回头    R 归位    Esc 暂停"
 box(367,739,800,47)
 text(caption,767,769,16,TXT,.5)
 if a.toast_time>0. or a.distance<=3.7 or a.blocked>0.:
  var msg=a.toast if a.toast_time>.0 else "空格  /  E     拦下取餐人" if a.distance<=3.7 else "前方受阻，倒车转向或按 R 归位"
  box(502,663,436,58,GOLD if a.toast_time>0. else BASE)
  text(msg,720,700,21,BASE if a.toast_time>0. else TXT,.5)
 elif a.clock<10.:
  box(500,665,440,53)
  text("追上红点    ·    靠近按空格拦下",720,699,20,GOLD,.5)
 if a.paused:
  h.draw_rect(Rect2(-700,-600,2900,2000),Color("061b2099"))
  box(433,244,574,330,Color("0e282cfa"),16)
  text("巡逻暂停",720,310,34,TXT,.5)
  text("本班成功 %d 单    ·    错过 %d 单    ·    最佳 %d 单"%[a.gain,a.escape,a.record],720,361,19,MUTED,.5)
  text("本班收入   %d 元   +   %d 份饭"%[2*a.gain,a.gain],720,407,23,GOLD,.5)
  text("每次拦下取餐人，获得 2 元和 1 份饭。奖励仅在游戏内使用。",720,449,16,MUTED,.5)
  text("Enter  继续巡逻           X  结束并返回校园",720,525,20,TXT,.5)
 h.draw_set_transform(Vector2.ZERO,0.,Vector2.ONE)
