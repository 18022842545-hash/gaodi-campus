extends RefCounted

var g
var s
var failed
var n=0
func expect(ok,msg):
 n+=1
 if not ok:
  failed.append(["story",msg,s.stage,g.mode,g.player,s.focus.get("kind","none")])
  print("FAIL9 ",msg," stage ",s.stage," mode ",g.mode," loc ",g.player," focus ",s.focus.get("kind","none"))

func press(code):
 if g.verify:g.wings4.test_key(code)
 else:s.key(code)

func advance_library():
 expect(g.library.enabled and g.library.rack!=2,"enter library away from clue")
 var before=g.player
 for i in 21:g.drift(Vector3(0,.13,0))
 for i in 10:g.drift(Vector3(-.131,0.,0.))
 g.update_view()
 s.refresh()
 expect(g.player.distance_to(before)>2.09 and g.library.rack==2 and s.focus.get("kind")=="book","walk to science book")
 print("QA9 library ",g.player,"  rack ",g.library.rack)

func guide(stage,idx=0):
 press(KEY_TAB)
 expect(g.mode=="log9","open log")
 press(KEY_1+idx)
 expect(g.mode=="walk" and s.stage==stage,"journal guided travel")
 expect(absf(g.surface(g.player,g.player)-g.player.z)<.1,"walkable landing "+str(stage))

func test_route(which):
 s.title()
 # The default on a fresh profile is now the patrol. Select the story explicitly.
 press(KEY_1)
 expect(g.mode=="prologue9","intro")
 press(KEY_SPACE)
 expect(s.active and s.stage==1 and g.mode=="walk","skip intro")
 press(KEY_SPACE)
 expect(s.panel=="ache" and g.mode=="talk9","meet Ache")
 press(KEY_1)
 expect(s.stage==2,"accept")
 guide(2)
 press(KEY_SPACE)
 expect(s.panel=="person" and g.mode=="talk9","ask passerby")
 if g.mode!="talk9":return
 var a=s.talker.a
 var p=a.sk.position
 for i in 8:
  g.crowd._process(.08)
  s.talk_pose(.08)
 expect(a.sk.position.is_equal_approx(p) and a.speaking,"stationary while speaking")
 var count=s.notes.size()
 var old=s.note_for(s.talker)
 press(KEY_2)
 expect(s.panel=="note" and s.notes.size()==count+int(old==""),"write note")
 press(KEY_1)
 press(KEY_2)
 expect(s.notes.size()==count+int(old==""),"no duplicate notes")
 press(KEY_1)
 press(KEY_1)
 expect(s.panel=="leads","branch dialogue")
 press(KEY_1+which)
 expect(not a.speaking and s.stage==3 and s.route==which,"select lead")
 var data=JSON.parse_string(JSON.stringify(s.state()))
 expect(s.valid_save(data) and not s.valid_save({"stage":8}),"checkpoint valid")
 s.stage=0
 s.restore(data)
 expect(s.stage==3 and s.route==which,"restore")
 guide(3,which)
 if which==0:advance_library()
 else:expect(g.inside==5 and s.focus.get("kind")=="desk","201 desk")
 press(KEY_SPACE)
 expect(g.mode=="talk9" and s.panel==("riddle" if which==0 else "negative"),"inspect")
 press(KEY_1+which)
 expect(s.stage==3 and g.mode=="talk9","wrong guess gives hint")
 press(KEY_1)
 expect(s.stage==4 and s.found==("书签" if which==0 else "底片"),"solve")
 guide(4)
 press(KEY_SPACE)
 expect(s.panel=="man" and g.mode=="talk9","find Man")
 press(KEY_1+which)
 expect(s.stage==5 and s.ending==which,"choice")
 guide(5)
 expect(s.can_photo() and s.composition(),"photo alignment")
 var old_yaw=g.yaw
 g.yaw+=PI
 g.update_view()
 press(KEY_SPACE)
 expect(g.mode=="walk" and s.stage==5,"reject facing away")
 g.yaw=old_yaw
 g.update_view()
 press(KEY_SPACE)
 expect(g.mode=="shot9","preview")
 press(KEY_2)
 expect(g.mode=="walk" and s.stage==5,"retake")
 press(KEY_SPACE)
 press(KEY_1)
 expect(g.mode=="end9" and s.stage==6,"complete")
 press(KEY_ENTER)
 expect(g.mode=="walk" and not s.active,"back to open world")

func check(main,problems):
 g=main
 s=g.story9
 failed=problems
 g.open_panel("walk")
 g.crowd.set_enabled(true)
 g.shown=true
 test_route(0)
 test_route(1)
 s.close()
 s.roam()
 g.warp(Vector3(35.6,-38.,0),0,0)
 g.crowd._process(.0)
 var moving=g.crowd.walkers[0]
 var p=moving.sk.position
 g.warp(Vector3(p.x,-p.z-2.32,0.),0.,-5.)
 g.crowd._process(0.)
 s.refresh()
 press(KEY_SPACE)
 expect(g.mode=="talk9" and not s.talker.is_empty() and s.talker.a.style==0,"moving pedestrian")
 if g.mode=="talk9":
  var actor=s.talker.a
  var at=actor.sk.position
  for j in 9:g.crowd._process(.1)
  expect(actor.sk.position.distance_to(at)<.02,"walker stopped")
  press(KEY_ESCAPE)
  for j in 8:g.crowd._process(.1)
  expect(actor.sk.position.distance_to(at)>.05,"walker resumes")
 press(KEY_N)
 g.crowd._process(.0)
 s.refresh()
 expect(g.crowd.walkers.size()==74,"reset crowd")
 s.stage=2
 s.guide()
 var prior=g.player
 press(KEY_SPACE)
 press(KEY_3)
 press(KEY_1)
 var game=s.relay
 expect(g.mode=="sprint9" and game.active,"relay starts")
 if game.active:
  game.simulate(.08,0.,0.,true)
  expect(game.elapsed==0.,"wait for first input")
  press(KEY_SPACE)
  expect(not game.passed,"early baton")
  for j in 80:game.simulate(.06,0.,1.,true)
  expect(game.split==0 and g.player.y< -68. and game.missed>0.,"cannot skip gate")
  press(KEY_ESCAPE)
  var t=game.elapsed
  game.simulate(.1,1.,1.,true)
  expect(s.panel=="relay_pause" and game.elapsed==t,"relay pause")
  press(KEY_1)
  press(KEY_R)
  expect(g.player==game.ORIGIN and game.elapsed==0.,"restart")
  for j in 400:
   if game.split==3:break
   run_step(game,.035)
  expect(game.split==3 and absf(g.player.y+28.)<.001,"gates in order")
  press(KEY_SPACE)
  expect(game.best>9. and game.best<11. and game.passed and s.panel=="relay_finish","timer and result")
  var record=game.best
  press(KEY_2)
  for j in 400:
   if game.split==3:break
   run_step(game,.055,false)
  press(KEY_SPACE)
  expect(game.best==record and not game.did_break,"only better times")
  press(KEY_1)
  expect(not game.active and g.mode=="walk" and g.player.distance_to(prior)<.01 and s.stage==2,"restore player and mission")
 g.visit(0,true)
 g.player=Vector3(-436.77,-1.50,1480.)
 g.yaw=PI
 g.pitch=-.1
 g.update_view()
 s.refresh()
 expect(s.focus.get("kind")=="person","reader visible")
 if s.focus.get("kind")=="person":
  press(KEY_SPACE)
  expect(s.panel=="person" and s.talker.area=="图书馆","reader in library")
  if not g.mods.letters.is_empty():
   press(KEY_3)
   if s.panel!="letter" or s.lines!=g.mods.letters[0].lines:problems.append("reader letter")
  press(KEY_ESCAPE)
 g.player=Vector3(-436.77,-5.40,1480.)
 g.yaw=0.
 g.update_view()
 s.refresh()
 expect(not s.sight(g.crowd.readers.filter(func(a):return a.sk.get_parent()==g.library.readers)[0]),"bookshelf blocks through-wall chat")
 g.warp(Vector3(115.35,60.05,3.90),-109.,-6.)
 var cls=g.crowd.readers.filter(func(a):return a.sk.get_parent()==g.class5 and a.sk.is_visible_in_tree())
 expect(not cls.is_empty(),"classmates")
 if not cls.is_empty():
  var pt=cls[0].sk.position
  g.warp(Vector3(pt.x,-pt.z+(1.15 if -pt.z<59. else -1.15),3.90),180. if -pt.z<59. else 0.,-18.)
  s.refresh()
  press(KEY_SPACE)
  expect(g.mode=="talk9" and s.talker.a.style==3,"seated classmate")
  press(KEY_ESCAPE)
  g.warp(Vector3(115.35,63.,3.90),180.,-12.)
  expect(not s.people().has(cls[0]),"outside cannot talk into room")
 s.stage=5
 s.ending=0
 s.guest_number=2
 s.guide()
 expect(s.composition() and s.cast[3].sk.visible,"4-person photo")
 for a in s.cast:
  var pos=Vector3(a.sk.position.x,-a.sk.position.z,0.)
  expect(g.surface(pos,pos)>-1.,"photo cast "+str(pos))
 s.roam()
 press(KEY_TAB)
 press(KEY_1)
 expect(s.stage==5 and s.active and s.can_photo(),"resume from free walk")
 press(KEY_TAB)
 press(KEY_2)
 expect(not s.active and g.mode=="walk","pause story")
 print("STORY9 ",n," checks / two routes / bystanders / reader / seated / camera")

func run_step(game,dt,fast=true):
 var goal=game.POINTS[mini(game.split,2)]
 var dx=goal.x-g.player.x
 game.simulate(dt,signf(dx) if absf(dx)>.14 else 0.,1.,fast)

func capture(i,count=4):
 var tree=g.get_tree()
 var dir=OS.get_environment("GAODI_TEST_DIR")
 for k in count:await tree.process_frame
 await RenderingServer.frame_post_draw
 var pic=g.get_viewport().get_texture().get_image()
 var code=pic.save_png(dir.path_join("play%02d.png"%i))
 if code!=OK:push_error("no capture")
 print("PLAY9 ",i," ",s.stage," ",g.mode," ",s.panel," ",s.focus.get("who","-")," ",s.composition())

func click(i):
 var e=InputEventMouseButton.new()
 var pt=s.ui.hits[i][0].get_center()
 e.position=(pt-Vector2(720,405))*s.ui.scale_for(g.hud)+g.hud.size*.5
 e.pressed=true
 e.button_index=MOUSE_BUTTON_LEFT
 g.hud._gui_input(e)

func run(main):
 g=main
 s=g.story9
 failed=[]
 if "--reel9" in OS.get_cmdline_user_args():
  await preload("res://reel9.gd").new().run(self)
  return
 var base=OS.get_environment("GAODI_TEST_DIR")
 if base=="" or not base.is_absolute_path():
  push_error("QA9 requires an isolated output directory")
  g.get_tree().quit(4)
  return
 s.storage=base.path_join("profile9")
 DirAccess.make_dir_recursive_absolute(s.storage)
 if "--resume9" in OS.get_cmdline_user_args():
  s.load_game()
  s.title()
  press(KEY_ENTER)
  expect(s.stage==2 and s.active and g.mode=="walk","resume mission")
  expect(s.notes.size()==1 and s.known.size()>0,"resume friends")
  expect(s.relay.best==9.58,"resume relay to hundredths")
  expect(s.archive.size()==2,"resume album")
  for i in 2:
   s.show_card(i)
   expect(s.card!=null and s.preview_ending==i,"PNG after restart")
  s.close()
  press(KEY_TAB)
  await capture(36)
  print("RESTART9 ",n," checks, stage ",s.stage," notes ",s.notes.size()," record cs ",roundi(s.relay.best*100.)," cover count ",s.archive.size()," ",failed)
  g.get_tree().quit(0 if failed.is_empty() else 2)
  return
 s.title()
 await capture(0,9)
 click(0)
 await capture(1,8)
 press(KEY_SPACE)
 await capture(2)
 press(KEY_SPACE)
 await capture(3,12)
 click(0)
 await capture(4,9)
 guide(2)
 await capture(5)
 press(KEY_SPACE)
 await capture(6,10)
 press(KEY_2)
 await capture(7)
 press(KEY_1)
 press(KEY_1)
 await capture(8)
 press(KEY_1)
 press(KEY_TAB)
 await capture(9)
 click(0)
 await capture(10)
 advance_library()
 await capture(11)
 press(KEY_SPACE)
 await capture(12)
 press(KEY_ESCAPE)
 guide(3,1)
 await capture(13)
 press(KEY_SPACE)
 await capture(14)
 press(KEY_1)
 guide(4)
 await capture(15)
 press(KEY_SPACE)
 await capture(16,9)
 press(KEY_1)
 guide(5)
 await capture(17,7)
 press(KEY_SPACE)
 await capture(18,9)
 press(KEY_1)
 await capture(19)
 press(KEY_1)
 s.stage=5
 s.ending=1
 s.guide()
 await capture(20)
 press(KEY_SPACE)
 await capture(21,8)
 press(KEY_1)
 await capture(22)
 expect(s.archive.size()==2 and s.saved_ok,"two pngs written")
 var serial=s.serial
 s.serial=0
 s.stage=0
 s.notes=[]
 s.archive={}
 s.load_game()
 expect(s.stage==6 and s.archive.size()==2 and s.notes.size()==1 and s.serial==serial,"load real save")
 s.show_card(0)
 expect(s.card!=null and s.card_path!="","open previous png")
 s.choose("other")
 expect(s.preview_ending==1 and s.card!=null,"compare pngs")
 press(KEY_1)
 s.stage=5
 s.ending=0
 s.guest_number=2
 s.guide()
 await capture(23,6)
 s.roam(true)
 await capture(24)
 s.stage=2
 s.guide()
 var p=g.crowd.walkers[0].sk.position
 g.warp(Vector3(p.x,-p.z-3.1,.0),0.,-5.)
 await capture(25,3)
 press(KEY_SPACE)
 await capture(26,10)
 press(KEY_3)
 await capture(27,7)
 press(KEY_1)
 await capture(28,7)
 for j in 23:run_step(s.relay,.088)
 await capture(29)
 for j in 35:run_step(s.relay,.088)
 await capture(30)
 press(KEY_ESCAPE)
 await capture(31)
 press(KEY_1)
 for j in 102:
  if s.relay.split==3:break
  run_step(s.relay,.08)
 await capture(32)
 press(KEY_SPACE)
 await capture(33,8)
 expect(s.relay.passed,"visible handover")
 press(KEY_1)
 await capture(34)
 var prior_best=s.relay.best
 s.serial=0
 s.stage=0
 s.relay.best=0.
 s.load_game()
 s.title()
 press(KEY_ENTER)
 expect(s.stage==2 and s.active and not s.focus.is_empty(),"real save resume")
 expect(s.relay.best==prior_best and roundi(prior_best*100.)==958,"accurate saved record")
 await capture(35)
 print("STORY9 CAPTURES ",n," checks, two PNGs, save reload, race record. Failures ",failed)
 g.get_tree().quit(0 if failed.is_empty() else 1)
