extends RefCounted
var g
var b
var s
var count=0
var problems=[]
func bind(main):
 g=main
 b=g.library
 s=b.shelf
func expect(ok,key):
 count+=1
 if not ok:problems.append(["reading13",key,g.mode,b.chosen,b.page])
func press(key):
 if g.scan:b.handle_key(key)
 else:g.wings4.test_key(key)
func click(rect,button=MOUSE_BUTTON_LEFT):
 var e=InputEventMouseButton.new()
 e.button_index=button
 e.pressed=true
 e.position=(rect.get_center()-Vector2(720,405))*b.paper.scale_for(g.hud)+g.hud.size*.5
 g.hud._gui_input(e)
func at(i,j):
 return g.mode=="book5" and b.chosen==i and b.page==j and s.last==i and s.pages[i]==j

func check(main,errors):
 bind(main)
 var story=JSON.stringify(g.story9.state())
 expect(s.folder=="" and s.revision==0,"no user saves")
 expect(s.total(s.seen)==24 and s.total(s.marks)==0,"six books / four pages")
 for i in 6:
  var book=b.BOOKS[i]
  expect(book.size()==17,"line count")
  for line in book.slice(1):
   var width=g.hud.serif.get_string_size(line,HORIZONTAL_ALIGNMENT_LEFT,-1,34).x
   if line.is_empty() or width>748.:errors.append(["page overflow",i,line,width])
 press(KEY_Y)
 press(KEY_O)
 g.curtains.advance(1.)
 press(KEY_I)
 expect(b.enabled and g.curtains.level[5]==1.,"classroom to library")
 press(KEY_R)
 press(KEY_1)
 expect(at(0,0) and g.cap8()==20,"reader cap and alphabet")
 press(KEY_LEFT)
 press(KEY_J)
 expect(at(0,0),"first page and empty jump")
 press(KEY_RIGHT)
 press(KEY_B)
 expect(at(0,1) and s.marked(0,1),"pin first")
 press(KEY_D)
 press(KEY_B)
 expect(s.total(s.marks)==2,"two marks in one book")
 press(KEY_J)
 expect(at(0,1),"wrap")
 press(KEY_J)
 press(KEY_B)
 expect(at(0,2) and not s.marked(0,2),"remove one")
 press(KEY_3)
 press(KEY_END)
 press(KEY_B)
 press(KEY_RIGHT)
 expect(at(2,3) and s.marked(2,3),"last page")
 press(KEY_J)
 expect(at(0,1),"jump across books")
 press(KEY_J)
 press(KEY_A)
 press(KEY_ESCAPE)
 expect(g.mode=="walk" and b.enabled,"close")
 press(KEY_X)
 expect(not b.enabled,"leave")
 press(KEY_I)
 press(KEY_R)
 expect(at(2,2) and s.marked(2,3),"return to last position, independent of mark")
 press(KEY_UP)
 press(KEY_DOWN)
 expect(at(2,2),"up down resume")
 press(KEY_1)
 press(KEY_END)
 press(KEY_KP_3)
 expect(at(2,2) and s.pages[0]==3,"book memory and numpad")
 press(KEY_O)
 press(KEY_I)
 press(KEY_F5)
 expect(at(2,2) and not g.patrol.active and g.curtains.level[5]==1.,"reader shields world")
 click(b.paper.row(4))
 expect(at(4,0),"click title")
 click(b.paper.number(2))
 expect(at(4,2),"click folio")
 click(b.paper.PIN)
 expect(s.marked(4,2),"click ribbon")
 click(b.paper.PREV)
 expect(at(4,1),"mouse prev")
 click(b.paper.NEXT)
 click(b.paper.NEXT,MOUSE_BUTTON_WHEEL_DOWN)
 expect(at(4,3),"mouse next and wheel")
 click(b.paper.NEXT,MOUSE_BUTTON_WHEEL_UP)
 click(b.paper.JUMP)
 expect(at(0,1),"bookmark button")
 click(b.paper.CLOSE)
 expect(g.mode=="walk","mouse close")
 for item in b.plan.racks:
  g.player=Vector3(item[0]-432.,item[1]-1.02,1480.)
  g.update_view()
  var id=int(item[2])
  var old=s.pages[id]
  press(KEY_R)
  expect(at(id,old),"rack priority "+str(id))
  press(KEY_R)
 var seat=b.plan.seats[0]
 g.player=Vector3(seat[0]-432.,seat[1]+.69*seat[2],1480.)
 g.update_view()
 var before=g.player
 press(KEY_Q)
 press(KEY_R)
 press(KEY_J)
 expect(g.sitting and b.onseat==0 and at(0,1),"seat and jump")
 press(KEY_R)
 press(KEY_Q)
 expect(not g.sitting and g.player==before,"seat restored")
 expect(JSON.stringify(g.story9.state())==story,"story clue and story save unchanged")
 expect(s.total(s.seen)==24 and s.total(s.marks)==3,"unique pages")
 press(KEY_Y)
 expect(g.inside==5 and g.curtains.desk_shade==1.,"curtain survives reading")
 press(KEY_O)
 g.curtains.advance(1.)
 expect(g.curtains.level[5]==0. and g.curtains.desk_shade==0.,"classroom restored")
 print("SHELF13 ",count," checks, 24 pages, 6 racks, seat, story, keyboard and mouse, curtains ",problems)
 errors.append_array(problems)

func persistence(main):
 bind(main)
 var base=OS.get_environment("GAODI_TEST_DIR")
 if not g.verify or not base.is_absolute_path() or g.allow_save:
  g.get_tree().quit(4)
  return
 var dir=base.path_join("profile13")
 if DirAccess.make_dir_recursive_absolute(dir)!=OK:
  g.get_tree().quit(4)
  return
 var flags=OS.get_cmdline_user_args()
 var resume="--return13" in flags
 var fallback="--backup13" in flags
 b.restore_reading(dir)
 g.open_panel("walk")
 press(KEY_I)
 press(KEY_R)
 if resume or fallback:
  expect(at(2,3 if fallback else 2),"restore page")
  expect(s.revision==(7 if fallback else 8),"load newest valid slot")
 else:
  expect(at(0,0) and s.revision==1,"isolated new save")
  for k in [KEY_RIGHT,KEY_B,KEY_RIGHT,KEY_3,KEY_END,KEY_B,KEY_LEFT]:press(k)
  expect(at(2,2) and s.revision==8,"write slots")
 # The sixth distinct page was visited on the last write, after the backup.
 expect(s.total(s.seen)==(5 if fallback else 6) and s.total(s.marks)==2,"unique progress")
 expect(s.seen[0]==7 and s.seen[2]==(9 if fallback else 13),"visit masks")
 expect(s.pages[0]==2 and s.marked(0,1) and s.marked(2,3),"two bookmarks")
 expect(not s.failed,"disk writes")
 print("PROFILE13 ",s.revision," ",s.last," ",s.pages," ",s.seen," ",s.marks," ",problems)
 g.get_tree().quit(0 if problems.is_empty() else 3)

func snapshot(dir,stem):
 g.hud.queue_redraw()
 for i in 3:await g.get_tree().process_frame
 await RenderingServer.frame_post_draw
 var image=g.get_viewport().get_texture().get_image()
 expect(image.save_png(dir.path_join(stem+".png"))==OK,stem)
func pictures(main):
 bind(main)
 var base=OS.get_environment("GAODI_TEST_DIR")
 if not base.is_absolute_path() or DisplayServer.get_name()=="headless":
  g.get_tree().quit(4)
  return
 g.story9.roam(true)
 g.visit(0,true)
 g.faded=0.
 g.shown=true
 await snapshot(base,"hall13")
 b.open_book()
 g.get_viewport().disable_3d=true
 press(KEY_RIGHT)
 click(b.paper.PIN)
 expect(at(0,1) and s.marked(0,1),"pinned")
 await snapshot(base,"pin13")
 click(b.paper.row(2))
 click(b.paper.number(2))
 expect(at(2,2),"science")
 await snapshot(base,"turn13")
 click(b.paper.JUMP)
 expect(at(0,1),"jumped")
 await snapshot(base,"jump13")
 click(b.paper.CLOSE)
 g.get_viewport().disable_3d=false
 expect(g.mode=="walk","closed")
 print("PAPER13 ",count," checks ",problems)
 g.get_tree().quit(0 if problems.is_empty() else 3)
