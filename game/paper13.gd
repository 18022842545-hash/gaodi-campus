extends RefCounted
const OAK=preload("res://art/oak7.png")
const INK=Color("203a34")
const PINE=Color("143f39")
const SAGE=Color("42675d")
const PAPER=Color("f8f2df")
const CREAM=Color("fffae8")
const MUTED=Color("aac9b9")
const BRASS=Color("e8c280")
const RUST=Color("a5452d")
const RULE=Color("d3c9ae")
const PIN=Rect2(1083,57,226,108)
const JUMP=Rect2(101,640,312,61)
const PREV=Rect2(530,560,146,55)
const NEXT=Rect2(1150,560,146,55)
const CLOSE=Rect2(1120,652,176,58)
var hover=""

func reset(ui):
 hover=""
 ui.mouse_default_cursor_shape=Control.CURSOR_ARROW

func scale_for(ui):
 return minf(ui.size.x/1440.,ui.size.y/810.)

func row(i):
 return Rect2(95,172+74*i,324,66)
func number(i):
 return Rect2(759+81*i,560,63,55)

func key_at(b,p):
 if CLOSE.has_point(p):return "close"
 if PIN.has_point(p):return "pin"
 if JUMP.has_point(p) and b.shelf.total(b.shelf.marks)>0:return "jump"
 if PREV.has_point(p) and b.page>0:return "prev"
 if NEXT.has_point(p) and b.page<b.shelf.PAGES-1:return "next"
 for i in b.BOOKS.size():
  if row(i).has_point(p):return "book"+str(i)
 for j in b.shelf.PAGES:
  if number(j).has_point(p):return "page"+str(j)
 return ""

func gui(ui,b,e):
 if b.g.mode!="book5":return
 var scale=scale_for(ui)
 if scale<=0.:return
 var p=(e.position-ui.size*.5)/scale+Vector2(720,405)
 var key=key_at(b,p)
 if hover!=key:
  hover=key
  ui.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND if key!="" else Control.CURSOR_ARROW
  ui.queue_redraw()
 if not e is InputEventMouseButton or not e.pressed:return
 if e.button_index in [MOUSE_BUTTON_WHEEL_DOWN,MOUSE_BUTTON_WHEEL_UP]:
  b.handle_key(KEY_RIGHT if e.button_index==MOUSE_BUTTON_WHEEL_DOWN else KEY_LEFT)
 elif e.button_index==MOUSE_BUTTON_LEFT:
  var keys={"pin":KEY_B,"close":KEY_R,"jump":KEY_J,"prev":KEY_LEFT,"next":KEY_RIGHT}
  if keys.has(key):b.handle_key(keys[key])
  elif key.begins_with("book"):b.handle_key(KEY_1+int(key.substr(4)))
  elif key.begins_with("page") and int(key.substr(4))!=b.page:b.show_page(b.chosen,int(key.substr(4)))

func ribbon(h,x,y,w,ht,c):
 var a=Vector2(x,y)
 var pts=[a,a+Vector2(w,0),a+Vector2(w,ht),a+Vector2(w*.5,ht-w*.36),a+Vector2(0,ht)]
 h.draw_colored_polygon(PackedVector2Array(pts),c)

func sprig(h):
 # A pressed leaf in the margin of the page.
 var line=Color("859776")
 var bottom=Vector2(1291,258)
 var top=Vector2(1213,182)
 h.draw_line(bottom,top,line,2.,true)
 for j in 6:
  var c=bottom.lerp(top,.17+j*.136)
  var d=(Vector2(-1.,.035) if j%2==0 else Vector2(.015,-1.))*(42.-j*3.)
  var a=d.orthogonal()*.22
  h.draw_colored_polygon(PackedVector2Array([c,c+.4*d+a,c+.77*d+a*.62,c+d,c+.6*d-a*.79,c+.3*d-a*.64]),Color("87a188" if j%2==0 else "ccd3ad"))
  h.draw_line(c,c+d*.83,Color("f4f0cf"),1.1,true)

func draw(h,b):
 var shelf=b.shelf
 var i=b.chosen
 var j=b.page
 var s=scale_for(h)
 var area=Rect2(Vector2.ZERO,h.size)
 h.draw_texture_rect(OAK,area,false,Color("967556"))
 h.draw_rect(area,Color(.13,.084,.035,.47))
 h.draw_set_transform(h.size*.5-Vector2(720,405)*s,0.,Vector2.ONE*s)
 for offset in [19,12,6]:h.plate(Rect2(63-offset*.34,48+offset,1314+offset*.68,705),Color(0,0,0,.16),21)
 h.plate(Rect2(63,44,1314,711),PINE,20)
 h.draw_line(Vector2(448,52),Vector2(448,747),Color("0d302b"),4.)
 h.draw_line(Vector2(441,53),Vector2(441,747),Color("275149"),1.4)
 for k in [3,2,1]:
  h.plate(Rect2(461+k*2,57+k*2,886+k,675+k),Color("b7ac8b") if k%2 else Color("e9dcbb"),10)
 h.plate(Rect2(461,57,886,675),PAPER,10)
 for k in 16:h.draw_rect(Rect2(462+2*k,66,2,656),Color(.25,.16,.05,(1.-k/16.)*.15))
 h.draw_line(Vector2(489,75),Vector2(489,714),Color("dcd1b5"),1.,true)
 # Left cover, book selection and accessible progress for each title.
 h.label("馆内书架",107,112,31,CREAM)
 h.label("1 – 6   选书",405,110,18,BRASS,1)
 var n=shelf.total(shelf.seen)
 var total=b.BOOKS.size()*shelf.PAGES
 h.label("已翻 %d / %d 页"%[n,total],107,151,18,MUTED)
 h.plate(Rect2(244,140,160,6),Color("345f56"),3)
 h.plate(Rect2(244,140,160.*n/total,6),BRASS,3)
 for k in b.BOOKS.size():
  var r=row(k)
  var y=r.position.y
  var active=k==i
  var selected=hover=="book"+str(k)
  if active or selected:h.plate(r,Color("326354" if active else "255249"),8)
  if active:h.plate(Rect2(95,y+10,4,46),BRASS,2)
  h.label("%02d"%(k+1),111,y+33,17,BRASS)
  h.label(b.BOOKS[k][0],153,y+33,22,CREAM if active else Color("e2eee1"))
  if shelf.marks[k]!=0:ribbon(h,381,y+9,15,24,BRASS)
  for m in shelf.PAGES:
   h.plate(Rect2(154+27*m,y+46,21,4),BRASS if shelf.seen[k]&(1<<m) else Color("54796c"),2)
  h.label("%d / %d"%[shelf.bit_count(shelf.seen[k]),shelf.PAGES],394,y+53,15,MUTED,1.)
 var bookmarks=shelf.total(shelf.marks)
 h.plate(JUMP,Color("487661") if hover=="jump" and bookmarks>0 else Color("204e45"),8)
 ribbon(h,121,655,17,27,BRASS if bookmarks else MUTED)
 h.label("书签   %d"%bookmarks,154,680,21,CREAM)
 h.label("J   跳转" if bookmarks else "按 B 添加",392,679,18,BRASS if bookmarks else MUTED,1.)
 # Right leaf. The ribbon can be toggled by clicking it or by pressing B.
 h.label("%02d   /   %s"%[i+1,b.TOPIC[i]],535,133,22,RUST)
 h.label("第 %d 页    ·    共 %d 页"%[j+1,shelf.PAGES],731,132,19,SAGE)
 var pinned=shelf.marked(i,j)
 if hover=="pin":h.plate(Rect2(1080,96,162,53),Color("efe3c8"),7)
 h.label("B   取下书签" if pinned else "B   夹书签",1228,132,21,RUST if pinned or hover=="pin" else SAGE,1.)
 ribbon(h,1253,57,42,102 if pinned else 81,RUST if pinned else Color("d7c8a7"))
 if pinned:
  h.draw_circle(Vector2(1274,106),9.,BRASS)
  h.draw_circle(Vector2(1274,106),4.,RUST)
 sprig(h)
 var book=b.BOOKS[i]
 h.label(book[0],533,236,52,INK,0.,true)
 h.draw_line(Vector2(535,265),Vector2(1294,265),RULE,1.5)
 for line in 4:
  h.label(book[1+j*4+line],540,329+57*line,34,INK,0.,true)
 h.draw_line(Vector2(535,535),Vector2(1294,535),RULE,1.5)
 if j>0 and hover=="prev":h.plate(PREV,Color("e5e4cc"),8)
 if j<shelf.PAGES-1 and hover=="next":h.plate(NEXT,Color("e5e4cc"),8)
 h.label("←  上一页",603,596,21,PINE if j>0 else Color("a69f89"),.5)
 h.label("下一页  →",1223,596,21,PINE if j<shelf.PAGES-1 else Color("a69f89"),.5)
 for k in shelf.PAGES:
  var rect=number(k)
  var x=rect.get_center().x
  if k==j:h.plate(rect,PINE,7)
  elif hover=="page"+str(k):h.plate(rect,Color("e5e4cc"),7)
  h.label(str(k+1),x,596,23,CREAM if k==j else INK,.5)
  if shelf.marked(i,k):ribbon(h,x+14,560,12,18,BRASS if k==j else RUST)
  elif k!=j and shelf.seen[i]&(1<<k):h.draw_circle(Vector2(x,607),2.6,SAGE)
 h.label("原创短文    /    模拟馆藏",535,692,18,SAGE)
 var saved="本次未能保存" if shelf.failed else ("进度已自动保存" if shelf.revision>0 else "")
 h.label(saved,1047,692,18,RUST if shelf.failed else SAGE,1.)
 h.plate(CLOSE,SAGE if hover=="close" else PINE,8)
 h.label("R    合上书",1208,690,22,CREAM,.5)
 h.draw_set_transform(Vector2.ZERO)
