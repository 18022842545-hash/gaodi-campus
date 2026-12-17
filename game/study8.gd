extends RefCounted

# In-session exercise book. Page and marks survive getting up or moving rooms.
const PAGES=[
 ["数学   /   二次函数","飞向篮筐的球",
  ["投篮后，篮球的高度 h 和水平位移 x 满足","h = 4 − 0.5(x − 2)²，单位均为米。","篮球最高能到达离地多高的地方？"],
  ["3 米","4 米","6 米"],1,
  ["观察式子中的平方项，想想它最小能取多少。","这时，篮球恰好到达抛物线的顶点。"],
  ["平方项不会小于零。","当 x = 2 时，减去的部分恰好为零，","所以球的最大高度是 4 米。"]],
 ["物理   /   声波","操场上的回声",
  ["在操场上拍一下手，0.50 秒后听到","体育馆外墙反射回来的声音。已知声速为","340 米/秒，你离正对面的墙有多远？"],
  ["85 米","170 米","340 米"],0,
  ["从拍手到听见回声，声音走了几个单程？","试着在左页图中沿箭头走一遍。"],
  ["声音来回走过 340 × 0.50 = 170 米。","你到墙面的距离只有全程的一半，","所以相距 170 ÷ 2 = 85 米。"]],
 ["数学   /   概率","同桌的笔袋",
  ["笔袋里有 3 支蓝笔和 2 支黑笔。","从中随机取出两支，不放回。","恰好一蓝一黑的概率是多少？"],
  ["3 / 10","2 / 5","3 / 5"],2,
  ["给五支笔分别编号。先数一数，任意两支","共有几种组合，再数一蓝一黑的组合。"],
  ["任选两支有 5 × 4 ÷ 2 = 10 种组合。","一蓝一黑共有 3 × 2 = 6 种组合，","所求概率是 6 / 10，也就是 3 / 5。"]],
 ["数学   /   相似三角形","旗杆有多高",
  ["平地上一根竖直的 1.5 米长竹竿，影长","是 2 米。同时，旁边竖直的旗杆在这片","平地上的影长是 16 米。旗杆有多高？"],
  ["8 米","12 米","14 米"],1,
  ["同一时刻，阳光照射角度相同。","对比竹竿和旗杆的高度与各自影长的比值。"],
  ["两个直角三角形相似，高与影长成正比。","旗杆的影子是竹竿影长的 8 倍，","所以旗杆高 1.5 × 8 = 12 米。"]]]
const WOOD=preload("res://art/oak7.png")
const INK=Color("203e46")
const BLUE=Color("255776")
const MUTE=Color("586e72")
const RED=Color("a54932")
const GREEN=Color("22664d")
const PAPER=Color("fffdf2")
const LINE=Color("c4d6d6")
const FOOT=Color("f8f4df")
var page=0
var answers=[-1,-1,-1,-1]
var hover=0

func score():
 var n=0
 for i in PAGES.size():
  if answers[i]==PAGES[i][4]:n+=1
 return n

func open(g):
 if g.mode!="walk" or not g.sitting or g.inside<0 or g.zone>=0 or g.fly:return
 hover=0
 g.library.rustle()
 g.open_panel("study8")
 g.hud.mouse_default_cursor_shape=Control.CURSOR_ARROW

func press(g,code):
 if g.mode!="study8":return
 if code in [KEY_R,KEY_ESCAPE]:
  g.library.rustle()
  g.hud.mouse_default_cursor_shape=Control.CURSOR_ARROW
  g.hint_time=8.
  g.open_panel("walk")
  return
 if code in [KEY_LEFT,KEY_RIGHT]:
  page=posmod(page+(1 if code==KEY_RIGHT else -1),PAGES.size())
  g.library.rustle()
 elif answers[page]<0:
  if code in [KEY_1,KEY_KP_1]:answers[page]=0
  elif code in [KEY_2,KEY_KP_2]:answers[page]=1
  elif code in [KEY_3,KEY_KP_3]:answers[page]=2
 hover=0
 g.hud.mouse_default_cursor_shape=Control.CURSOR_ARROW
 g.hud.queue_redraw()

func _scale(ui):
 return minf(ui.size.x/1440.,ui.size.y/810.)

func _choice(i):
 return Rect2(774,196+64*i,436,53)

func _foot(i):
 return Rect2(450+180*i,727,172,46)

func gui(g,ev):
 var ui=g.hud
 var p=(ev.position-ui.size*.5)/_scale(ui)+Vector2(720,405)
 var key=0
 for i in 3:
  if answers[page]<0 and _choice(i).has_point(p):key=[KEY_1,KEY_2,KEY_3][i]
  if _foot(i).has_point(p):key=[KEY_LEFT,KEY_RIGHT,KEY_R][i]
 if hover!=key:
  hover=key
  ui.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND if key else Control.CURSOR_ARROW
  ui.queue_redraw()
 if key and ev is InputEventMouseButton and ev.pressed and ev.button_index==MOUSE_BUTTON_LEFT:
  press(g,key)

func _line(ui,x1,y1,x2,y2,c=BLUE,w=2.):
 ui.draw_line(Vector2(x1,y1),Vector2(x2,y2),c,w,true)

func _arrow(ui,x1,y1,x2,y2,c):
 _line(ui,x1,y1,x2,y2,c,2.2)
 var d=Vector2(x2-x1,y2-y1).normalized()
 var tip=Vector2(x2,y2)
 ui.draw_colored_polygon(PackedVector2Array([tip,tip-12*d+4*d.orthogonal(),tip-12*d-4*d.orthogonal()]),c)

func _check(ui,x,y,correct):
 if correct:
  _line(ui,x-9,y,x-3,y+6,GREEN,3.)
  _line(ui,x-3,y+6,x+10,y-9,GREEN,3.)
 else:
  _line(ui,x-7,y-7,x+7,y+7,RED,3.)
  _line(ui,x-7,y+7,x+7,y-7,RED,3.)

func _backdrop(ui,offset,zoom):
 # Use the same oak grain as the classroom, with a diagonal band of daylight.
 ui.draw_set_transform(ui.size*.5,-PI/2)
 var dims=Vector2(ui.size.y,ui.size.x)
 ui.draw_texture_rect(WOOD,Rect2(-dims*.5,dims),false,Color(.95,.94,.89))
 ui.draw_set_transform(offset,0,Vector2.ONE*zoom)
 ui.draw_colored_polygon(PackedVector2Array([Vector2(-2000,-900),Vector2(-40,-900),Vector2(1310,1900),Vector2(-2000,1900)]),Color(.11,.17,.22,.15))
 ui.draw_colored_polygon(PackedVector2Array([Vector2(810,-900),Vector2(2600,-900),Vector2(2600,1900),Vector2(2160,1900)]),Color(.11,.17,.22,.12))
 # A pencil with a short exposed lead and ferrule, lying beside the open book.
 ui.draw_set_transform(offset+Vector2(1360,182)*zoom,.107,Vector2.ONE*zoom)
 ui.plate(Rect2(-8,7,24,433),Color(0,0,0,.18),9)
 ui.plate(Rect2(-11,0,22,28),Color("c97d6c"),4)
 ui.draw_rect(Rect2(-11,21,22,406),Color("1f4f56"))
 ui.draw_rect(Rect2(-8,26,6,401),Color("497179"))
 ui.draw_rect(Rect2(6,26,4,401),Color("103941"))
 ui.draw_rect(Rect2(-12,18,24,29),Color("c8b088"))
 for y in [19,23,41,45]:_line(ui,-12,y,12,y,Color("806843"),1.)
 ui.draw_colored_polygon(PackedVector2Array([Vector2(-11,427),Vector2(11,427),Vector2(0,471)]),Color("e9c591"))
 ui.draw_colored_polygon(PackedVector2Array([Vector2(-3,459),Vector2(3,459),Vector2(0,471)]),Color("253330"))
 for y in [56,59,398]:_line(ui,-10,y,10,y,Color("dbc095"),1.5)
 ui.draw_set_transform(offset,0,Vector2.ONE*zoom)

func _paper(ui):
 for i in range(9,0,-1):
  ui.plate(Rect2(168-i*1.4,68-i,1114+i*3.,640+i*2.),Color(.10,.06,.03,.037),14+i)
 ui.plate(Rect2(162,53,1116,644),Color("1e544f"),15)
 ui.plate(Rect2(170,60,1100,629),Color("427568"),10)
 for i in range(4,-1,-1):
  ui.plate(Rect2(181-i,66+i*2.6,1078+i*2,612),Color("c8b893") if i%2 else Color("eee5cc"),8)
 ui.plate(Rect2(181,65,540,612),Color("faf7ea"),9)
 ui.plate(Rect2(720,65,539,612),PAPER,9)
 for i in 31:
  ui.draw_rect(Rect2(720-i,67,1,608),Color(.24,.18,.11,.19*pow(1.-i/31.,2.)))
  ui.draw_rect(Rect2(720+i,67,1,608),Color(.24,.18,.11,.14*pow(1.-i/31.,2.)))
 for y in [181,529]:
  _line(ui,719,y,719,y+37,Color("7c776b"),3.2)
  _line(ui,720,y,720,y+37,Color("dbd4bf"),1.4)
 ui.draw_colored_polygon(PackedVector2Array([Vector2(1177,49),Vector2(1205,49),Vector2(1205,128),Vector2(1191,116),Vector2(1177,128)]),Color("a54b34"))
 _line(ui,1181,52,1181,117,Color("cf7861"),1.)
 _line(ui,229,135,670,135,LINE)
 _line(ui,774,135,1210,135,LINE)
 _line(ui,229,609,670,609,LINE)
 _line(ui,774,609,1210,609,LINE)

func _illustration(ui):
 for i in 22:_line(ui,240+i*20,337,240+i*20,577,Color("d9e3df"),1.)
 for i in 13:_line(ui,240,337+i*20,660,337+i*20,Color("d9e3df"),1.)
 match page:
  0:
   _arrow(ui,285,541,632,541,BLUE)
   _arrow(ui,285,541,285,356,BLUE)
   ui.label("h",258,370,20,BLUE,.5)
   ui.label("x",632,565,20,BLUE,.5)
   ui.label("0",271,565,18,BLUE,.5)
   var arc=PackedVector2Array()
   for j in 97:
    var x=4.8*j/96.
    arc.append(Vector2(285+x*67,541-39*(4.-.5*(x-2.)*(x-2.))))
   ui.draw_polyline(arc,BLUE,3.,true)
   for j in 13:_line(ui,419,387+12*j,419,393+12*j,MUTE,1.3)
   ui.label("2",419,565,19,BLUE,.5)
   var ball=arc[23]
   ui.draw_circle(ball,14.,Color("cc6d38"))
   ui.draw_arc(ball,14.,0,TAU,32,Color("7e442d"),1.5,true)
   ui.draw_line(ball+Vector2(-12,6),ball+Vector2(12,-6),INK,1.6,true)
   ui.draw_line(ball+Vector2(-6,-12),ball+Vector2(6,12),INK,1.6,true)
   ui.draw_arc(ball+Vector2(-13,6),12.,-1.65,.65,15,INK,1.3,true)
  1:
   ui.draw_rect(Rect2(575,375,24,153),Color("b6c4c6"))
   for i in 8:_line(ui,576,394+i*18,597,376+i*18,BLUE,1.5)
   _line(ui,575,375,575,527,BLUE,3)
   _line(ui,266,527,635,527,BLUE)
   for i in 3:ui.draw_arc(Vector2(287,452),12+i*13,-1.2,1.2,23,RED,2.8,true)
   _arrow(ui,332,424,564,424,BLUE)
   _arrow(ui,564,477,332,477,RED)
   ui.label("发出",449,409,19,BLUE,.5)
   ui.label("反射",449,507,19,RED,.5)
   ui.label("拍手处",296,558,18,MUTE,.5)
   ui.label("外墙",585,558,18,MUTE,.5)
  2:
   for i in 5:
    var x=310+70*i
    var col=Color("296ba4") if i<3 else Color("293439")
    ui.plate(Rect2(x-9,371,18,133),col,5)
    ui.draw_rect(Rect2(x-12,372,24,35),col)
    _line(ui,x+7,375,x+7,412,Color("c3cece"),2.)
    _line(ui,x-5,378,x-5,500,Color(1,1,1,.38),2.)
    _line(ui,x-9,489,x+9,489,Color("e1e5de"),2.)
    ui.draw_colored_polygon(PackedVector2Array([Vector2(x-8,502),Vector2(x+8,502),Vector2(x,522)]),col)
    ui.label(("蓝" if i<3 else "黑")+str(i+1 if i<3 else i-2),x,553,18,col,.5)
  3:
   _line(ui,256,530,643,530,BLUE)
   for a in [[284,63,84,"2 米"],[408,150,200,"16 米"]]:
    _line(ui,a[0],530,a[0],530-a[1],BLUE,4.)
    _line(ui,a[0],530-a[1],a[0]+a[2],530,Color("aa7622"),2.)
    _line(ui,a[0],530,a[0]+a[2],530,MUTE,6.)
    ui.label(a[3],a[0]+a[2]*.5,560,18,BLUE,.5)
   ui.label("1.5 米",287,455,18,BLUE,.5)
   ui.label("?",389,455,28,RED,.5)
   ui.draw_colored_polygon(PackedVector2Array([Vector2(410,381),Vector2(466,381),Vector2(466,412),Vector2(410,412)]),RED)

func draw(ui):
 var zoom=_scale(ui)
 var offset=ui.size*.5-Vector2(720,405)*zoom
 _backdrop(ui,offset,zoom)
 _paper(ui)
 var q=PAGES[page]
 var chosen=answers[page]
 var right=chosen==q[4]
 ui.label(ui.game.room_name(ui.game.inside),229,113,18,GREEN)
 ui.label("第 0%d 题    /    04"%(page+1),670,113,17,MUTE,1.)
 ui.label(q[1],229,194,39,INK,0,true)
 for i in 3:ui.label(q[2][i],230,242+35*i,21,INK)
 _illustration(ui)
 ui.label(q[0],229,649,18,BLUE)
 ui.label("示意图",670,649,16,MUTE,1.)
 ui.label("课 间 自 习     ·     练 习 本",774,113,19,GREEN)
 ui.label("选择一个答案",774,175,22,INK)
 ui.label("按 1、2、3 或点击" if chosen<0 else "已作答",1210,175,17,MUTE,1.)
 for i in 3:
  var rect=_choice(i)
  var back=Color("f1f0e6")
  var tone=BLUE
  if chosen<0 and hover==KEY_1+i:back=Color("e6eee3")
  if chosen>=0 and q[4]==i:
   back=Color("deeddd")
   tone=GREEN
  elif chosen==i:
   back=Color("f7e4d9")
   tone=RED
  ui.plate(rect,back,6)
  var y=rect.position.y+26
  ui.draw_circle(Vector2(804,y),15,tone)
  ui.label(str(i+1),804,y+6,17,PAPER,.5)
  ui.label(q[3][i],845,y+8,22,tone)
  if chosen>=0 and (chosen==i or q[4]==i):_check(ui,1177,y,q[4]==i)
 var note=q[5] if chosen<0 else q[6]
 var status="思路提示" if chosen<0 else ("答对了" if right else "正确答案为选项 "+str(q[4]+1))
 ui.label(status,774,433,24,BLUE if chosen<0 else (GREEN if right else RED))
 for i in 3:_line(ui,774,486+i*36,1210,486+i*36,LINE,1.)
 for i in note.size():ui.label(note[i],775,478+36*i,20,INK)
 for i in PAGES.size():
  var x=789+i*41
  if answers[i]<0:ui.label(str(i+1),x,649,17,MUTE,.5)
  else:_check(ui,x,642,answers[i]==PAGES[i][4])
  if i==page:_line(ui,x-12,661,x+12,661,BLUE,2.)
 ui.label("已答 %d / 4     ·     答对 %d 题"%[4-answers.count(-1),score()],1210,649,18,GREEN,1.)
 ui.plate(Rect2(438,721,564,58),Color("193b39"),16)
 for i in 3:
  var key=[KEY_LEFT,KEY_RIGHT,KEY_R][i]
  var rect=_foot(i)
  if hover==key:ui.plate(rect,Color("33655e"),9)
  ui.label(["←   上一题","下一题   →","R   合上练习本"][i],rect.get_center().x,757,19,FOOT,.5)
 ui.draw_set_transform(Vector2.ZERO)

func verify_book(g,problems):
 # Start at the 201 classroom after testing Y. Send real key events,
 # including shortcuts that would normally stand up or leave the room.
 g.wings4.test_key(KEY_F)
 var seat=g.player
 g.wings4.test_key(KEY_R)
 if not g.sitting or g.mode!="study8":
  problems.append("study8 open")
  return
 for k in [KEY_F,KEY_W,KEY_E,KEY_Y,KEY_I,KEY_9,KEY_0]:g.wings4.test_key(k)
 if g.mode!="study8" or g.player!=seat or not g.sitting:problems.append("study8 input isolation")
 g.wings4.test_key(KEY_2)
 g.wings4.test_key(KEY_1)
 if answers[0]!=1 or score()!=1:problems.append("study8 first choice")
 for k in [KEY_3,KEY_3,KEY_2]:
  g.wings4.test_key(KEY_RIGHT)
  g.wings4.test_key(k)
 if page!=3 or score()!=3 or answers.count(-1)!=0:problems.append(["study8 mark",page,score()])
 g.wings4.test_key(KEY_LEFT)
 g.wings4.test_key(KEY_ESCAPE)
 if g.mode!="walk" or g.player!=seat or page!=2:problems.append("study8 close")
 g.wings4.test_key(KEY_ESCAPE)
 for k in [KEY_F,KEY_R,KEY_1,KEY_0,KEY_Y]:g.wings4.test_key(k)
 if g.mode!="pause" or not g.sitting or g.player!=seat:problems.append("study8 pause")
 g.wings4.test_key(KEY_ESCAPE)
 g.wings4.test_key(KEY_F)
 if g.sitting:problems.append("study8 stand after close")
 g.wings4.test_key(KEY_F)
 g.wings4.test_key(KEY_R)
 if g.mode!="study8" or page!=2 or score()!=3:problems.append("study8 resume")
 g.wings4.test_key(KEY_R)
 g.wings4.test_key(KEY_F)
 g.wings4.test_key(KEY_1)
 if g.mode!="walk" or g.sitting or g.player.distance_to(seat)<30.:problems.append("study8 travel after close")
 print("STUDY8 4 questions, marks, turn, pause, resume, travel")
