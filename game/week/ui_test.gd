extends RefCounted
var w
var d
var g
var dir
var checks=[]
var n=0
func test(ok,label):
 n+=1
 if not ok:checks.append(label)
func key(k):
 var ev=InputEventKey.new()
 ev.physical_keycode=k
 ev.pressed=true
 g._input(ev)
func click(r,old=false):
 var e=InputEventMouseButton.new()
 e.pressed=true
 e.button_index=MOUSE_BUTTON_LEFT
 var h=g.hud
 e.position=(r.get_center()-Vector2(720,405))*minf(h.size.x/1440.,h.size.y/810.)+h.size*.5
 if old:h._gui_input(e)
 else:g._input(e)
func snap(name,speech=null):
 var launch=Time.get_ticks_msec()
 for i in 80:
  g.hud.queue_redraw()
  await g.get_tree().process_frame
  await RenderingServer.frame_post_draw
  if i>=6 and Time.get_ticks_msec()-launch>300:break
 if speech:
  test(not speech.rects.is_empty(),"missing bubble "+name)
  test(speech.problems.is_empty(),str(speech.problems.slice(0,3)))
  for r in speech.rects:
   test(speech.area.encloses(r),name+" bounds")
   for f in speech.faces:test(not r.intersects(f),name+" face")
  print("BALLOON ",name," ",speech.rects," heads ",speech.faces)
 var image=g.get_viewport().get_texture().get_image()
 test(image.save_png(dir.path_join(name+".png"))==OK,name)
 print("IMAGE ",name," ",image.get_size())
func check_text(value,b):
 if value is Array:
  for item in value:check_text(item,b)
 elif value is Dictionary:
  for item in value.values():check_text(item,b)
 elif value is String:
  var clean=value.get_slice("　",1) if value.contains("　") else value
  var combined=""
  for part in b.split(clean):
   test(part.size()<=2,"page "+clean)
   for line in part:
    test(line.length()<=14 and b.width(line,25)<=355.,"overflow "+line)
    combined+=line
  test(combined.replace(" ","")==clean.replace(" ",""),"page lost "+clean)

func run(game):
 w=game
 d=w.d
 g=w.g
 dir=d.folder
 var s=g.story9
 var b=w.ui.speech
 print("FONT ",g.hud.font.get_font_name()," ",g.hud.font.get_font_style_name())
 await snap("00-menu")
 key(KEY_6)
 d.fresh(614)
 w.step(.02)
 for i in 2400:d.tick(.05,true,0.)
 w.step(.01)
 key(KEY_F)
 key(KEY_A)
 key(KEY_SPACE)
 for i in 18:w.step(.05)
 test(d.flag("passed"),"class")
 await snap("03-class",b)
 check_text(d.words,b)
 key(KEY_E)
 for i in 42:w.step(.05)
 key(KEY_2)
 for i in 40:w.step(.05)
 test(d.s.where==1 and d.s.mode=="yard","hill")
 await snap("01-pair",b)
 var pre=g.rig.transform
 g.rig.rotate_y(-.39)
 await snap("04-edge",b)
 g.rig.transform=pre
 test(b.buttons.size()==2,"mouse targets")
 if b.buttons.size()==2:click(b.buttons[1])
 test(d.s.combo==1 and d.s.get("choice")==2,"mouse branch")
 d.catch()
 w.step(.01)
 await snap("02-question",b)
 key(KEY_DOWN)
 await snap("02-director",b)
 test(w.ui.selected==1,"arrows")
 key(KEY_ENTER)
 test(d.s.mode=="review" and d.s.answer==1,"enter choice")
 await snap("05-review",b)
 key(KEY_1)
 await snap("05-second",b)
 key(KEY_2)
 await snap("05-third",b)
 key(KEY_3)
 test(d.s.mode=="radio","digits")
 await snap("06-radio",b)
 key(KEY_ESCAPE)
 key(KEY_M)
 test(g.mode=="title9","M")
 key(KEY_6)
 test(d.s.mode=="radio","continue")
 w.close()
 s.stage=0
 key(KEY_1)
 key(KEY_SPACE)
 key(KEY_SPACE)
 test(g.mode=="talk9","old conversation")
 var o=s.ui.bubbles
 await snap("07-talk9",o)
 for page in o.pages:
  test(page.size()<=2,"line limit")
  for text in page:test(text.length()<=14 and o.width(text,25)<=355.,"text width")
 test(o.pages.size()>1,"pagination")
 key(KEY_SPACE)
 test(o.page==1,"space next")
 await snap("08-page",o)
 key(KEY_DOWN)
 test(s.selected==1,"old keys")
 if o.buttons.size()>0:click(o.buttons[0],true)
 test(s.stage==2,"old mouse")
 key(KEY_TAB)
 await snap("09-journal")
 key(KEY_TAB)
 s.title()
 key(KEY_4)
 await snap("10-patrol")
 test(g.patrol.active,"ride")
 print("BALLOON_TEST ",n," ",checks)
 g.stop_sounds()
 g.get_tree().quit(0 if checks.is_empty() else 1)
