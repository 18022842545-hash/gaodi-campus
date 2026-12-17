extends RefCounted
# Shared by story9 and week20. All placement and hit testing use the same HUD coordinates.
const NAVY=Color("1c2740")
const RED=Color("b3243f")
const GLASS=Color("ffffffeb")
var h
var pages=[]
var page=0
var signature=""
var start=0
var prior=Vector2.ZERO
var last_tick=0
var area=Rect2()
var faces=[]
var rects=[]
var problems=[]
var buttons=[]
var more=Rect2()
var last_tip=Vector2.ZERO

func split(text):
 var lines=[]
 for paragraph in text.split("\n",false):
  var rest=paragraph.strip_edges()
  while rest.length()>14:
   var cut=14
   for i in range(13,5,-1):
    if rest[i] in "，。！？……、； ":cut=i+1;break
   if rest[cut] in "，。！？、；」”":cut=mini(cut-1,13)
   lines.append(rest.left(cut))
   rest=rest.substr(cut).strip_edges()
  if not rest.is_empty():lines.append(rest)
 var result=[]
 for i in range(0,lines.size(),2):result.append(lines.slice(i,i+2))
 return result

func next():
 if page+1>=pages.size():return false
 page+=1
 start=Time.get_ticks_msec()
 return true

func point(world):
 var v=h.game.rig.unproject_position(world)
 var sc=minf(h.size.x/1440.,h.size.y/810.)
 return (v-h.size*.5)/sc+Vector2(720,405)

func head(a):
 if a==null or a.is_empty() or not is_instance_valid(a.sk) or not a.sk.is_visible_in_tree():return Rect2()
 var sk=a.sk
 var pt=sk.to_global(sk.get_bone_pose_rotation(2)*Vector3(0.,1.30,-.045)+sk.get_bone_pose_position(2))
 if h.game.rig.is_position_behind(pt):return Rect2()
 var pos=point(pt)
 var r=clampf(pos.distance_to(point(pt+h.game.rig.global_basis.x*.235*sk.scale.y)),28.,159.)
 return Rect2(pos-Vector2(r,r*1.16),Vector2(r*2.,r*2.32))

func width(text,n):
 return ceilf(h.font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x)

func valid(box):
 if not area.encloses(box):return false
 for f in faces:
  if f.intersects(box):return false
 for b in rects:
  if b.grow(6.).intersects(box):return false
 return true

func choose(size,ideal,candidates):
 var best=Rect2()
 var distance=INF
 for xy in candidates:
  var r=Rect2(xy.clamp(area.position,area.end-size),size)
  if not valid(r):continue
  var dist=r.position.distance_squared_to(ideal)
  if dist<distance:
   best=r
   distance=dist
 if distance==INF:
  for y in range(int(area.position.y),int(area.end.y-size.y),22):
   for x in range(int(area.position.x),int(area.end.x-size.x),32):
    var r=Rect2(x,y,size.x,size.y)
    if valid(r) and r.position.distance_squared_to(ideal)<distance:
     distance=r.position.distance_squared_to(ideal)
     best=r
 if distance==INF:
  problems.append("no space: "+signature)
  return Rect2(area.position,size)
 return best

func tail(box,face,alpha):
 if not area.intersects(face):return
 var c=face.get_center()
 var q=c.clamp(box.position,box.end)
 var normal=(c-q).normalized()
 var dist=maxf(0.,q.distance_to(c)-minf(face.size.x,face.size.y)*.43)
 var tip=q+normal*minf(64.,dist)
 var tangent=Vector2.RIGHT
 if c.y>=box.end.y or c.y<=box.position.y:
  q.x=clampf(q.x,box.position.x+43.,box.end.x-43.)
  q.y+=5. if c.y<box.position.y else -5.
 else:
  tangent=Vector2.DOWN
  q.y=clampf(q.y,box.position.y+38.,box.end.y-38.)
  q.x+=5. if c.x<box.position.x else -5.
 last_tip=tip
 var poly=PackedVector2Array()
 for side in [-1.,1.]:
  var from=q+tangent*side*17.
  var control=from.lerp(tip,.58)-tangent*side*7.
  for k in 9:
   var f=k/9. if side<0 else 1.-k/9.
   poly.append(from.lerp(control,f).lerp(control.lerp(tip,f),f))
 if absf((poly[0]-tip).cross(poly[-1]-tip))>8.:
  h.draw_colored_polygon(poly,Color(Color.WHITE,alpha))

func draw(hud,who,text,actor,hero,options,selected,others=[],keys=[]):
 h=hud
 var sc=minf(h.size.x/1440.,h.size.y/810.)
 var extra=h.size/sc*.5-Vector2(720,405)
 area=Rect2(Vector2(26,88)-extra,Vector2(1388,601)+extra*2.)
 buttons=[]
 rects=[]
 faces=[]
 more=Rect2()
 var now=Time.get_ticks_msec()
 var face=head(actor)
 var you=head(hero)
 for f in [face,you]:
  if f.has_area() and area.intersects(f):faces.append(f.grow(9.))
 for a in others:
  var f=head(a)
  if f.has_area() and area.intersects(f):faces.append(f.grow(4.))
 var id=who+"|"+text
 var changed=signature!=id
 if changed:
  signature=id
  pages=split(text) if text!="" else []
  page=0
  start=now
 if not pages.is_empty():
  var lines=pages[page]
  var wide=width(who,17)
  for row in lines:wide=maxf(wide,width(row,25))
  if pages.size()>1:wide=maxf(wide,width(who,17)+173.)
  var size=Vector2(wide+54.,70.+lines.size()*36.)
  var c=face.get_center()
  var side=-1. if c.x<720. else 1.
  var above=Vector2(c.x-size.x*(.5-.27*side),face.position.y-size.y-33.)
  var left=Vector2(face.position.x-size.x-34.,c.y-size.y*.6)
  var right=Vector2(face.end.x+34.,c.y-size.y*.6)
  var below=Vector2(above.x,face.end.y+38.)
  var ideal=above if above.y>=area.position.y else (left if side<0. else right)
  if ideal==above:ideal.x=clampf(ideal.x,area.position.x,area.end.x-size.x)
  if ideal==above and c.y>450.:ideal.y=face.position.y-size.y-32.
  if not face.has_area():ideal=area.position+Vector2(15.,56.)
  var snug=above
  snug.x=clampf(snug.x,area.position.x,area.end.x-size.x)
  if not valid(Rect2(snug,size)) and c.y>410.:
   snug.x=clampf(c.x-size.x*.62,area.position.x,area.end.x-size.x)
   for f in faces:
    if f.intersects(Rect2(snug,size)):snug.y=minf(snug.y,f.position.y-size.y-15.)
  var box=choose(size,ideal,[snug,ideal,above,left,right,below,Vector2(c.x-size.x*.5,above.y)])
  if not changed and prior.distance_to(box.position)<122.:
   var smooth=Rect2(prior.lerp(box.position,1.-exp(-.018*(now-last_tick))),size)
   if valid(smooth):box=smooth
  prior=box.position
  last_tick=now
  if not valid(box):problems.append("speech overlaps "+id)
  rects.append(box)
  var alpha=smoothstep(0.,160.,float(now-start))
  var anim=Rect2(box.position+box.size*.03*(1.-alpha),box.size*lerpf(.94,1.,alpha))
  if alpha>0.:
   tail(anim,face,alpha)
   h.plate(anim,Color(Color.WHITE,alpha),24)
   h.label(who,anim.position.x+27,anim.position.y+35,17,Color(RED,alpha))
   for i in lines.size():
    if width(lines[i],25)>size.x-52. or lines[i].length()>14:problems.append("overflow "+lines[i])
    h.label(lines[i],anim.position.x+27,anim.position.y+72+i*36,25,Color(NAVY,alpha))
   if pages.size()>1:
    more=box
    var hint=("%d / %d"%[page+1,pages.size()])+("    空格继续" if page<pages.size()-1 else "")
    h.label(hint,anim.end.x-26,anim.position.y+35,17,Color(NAVY,alpha*.67),1.)
 if not options.is_empty():
  var wide=0.
  for opt in options:wide=maxf(wide,width(opt,20)+73.)
  var size=Vector2(wide,options.size()*60.-10.)
  var right=you.get_center().x>=720. or not you.has_area()
  var px=you.end.x+179. if right else you.position.x-179.-wide
  var py=you.get_center().y+42.
  if not you.has_area():px=area.end.x-wide-45.;py=412.
  var preferred=Vector2(px,py)
  var stack=choose(size,preferred,[preferred,Vector2(px,area.position.y+12.),Vector2(px,you.end.y+36.),Vector2(area.end.x-wide,py),Vector2(area.position.x,py),Vector2(px,area.end.y-size.y)])
  for i in options.size():
   var wd=width(options[i],20)+73.
   var box=Rect2(stack.position+Vector2(0 if right else wide-wd,60.*i),Vector2(wd,50))
   if not valid(box):problems.append("choice overlaps "+id)
   buttons.append(box)
   rects.append(box)
   var ink=Color.WHITE if i==selected else NAVY
   h.plate(box,NAVY if i==selected else GLASS,23)
   h.label(str(i+1) if keys.is_empty() else keys[i],box.position.x+20,box.position.y+32,17,Color(ink,.65))
   h.label(options[i],box.position.x+43,box.position.y+32,20,ink)
 return buttons
