extends RefCounted
func click_book(g,rect):
 var e=InputEventMouseButton.new()
 e.position=(rect.get_center()-Vector2(720,405))*g.study8._scale(g.hud)+g.hud.size*.5
 e.pressed=true
 e.button_index=MOUSE_BUTTON_LEFT
 g.study8.gui(g,e)
func run(g):
 var tree=g.get_tree()
 var dir=OS.get_environment("GAODI_TEST_DIR")
 g.mode="walk"
 g.shown=false
 g.toggle_students()
 for i in 18:
  match i:
   0:g.warp(Vector3(115.35,60.05,3.90),-109.,-6.);g.switch8()
   1:g.switch8()
   2:g.warp(Vector3(115.58,58.64,3.90),-128.,-16.);g.switch8()
   3:g.switch8()
   4:g.warp(Vector3(115.35,60.05,3.90),-109.,-6.);g.seat();g.pitch=-.55;g.shown=true
   5:g.study8.open(g);g.get_viewport().disable_3d=true
   6:click_book(g,g.study8._choice(1))
   7:click_book(g,g.study8._foot(1))
   8:
    if g.study8.score()!=1 or g.study8.page!=1:push_error("click choices")
    click_book(g,g.study8._foot(2))
    if g.mode!="walk":push_error("close notes")
    g.get_viewport().disable_3d=false
    g.seat();g.shown=false;g.toggle_students();g.warp(Vector3(115.35,60.05,3.90),-109.,-6.)
   9:g.toggle_students();g.warp(Vector3(107.65,55.74,3.9),71.,-19.)
   10:g.warp(Vector3(114.3,58.635,3.9),-132.,-30.)
   11:g.warp(Vector3(115.35,60.05,3.9),-109.,-6.);g.shown=true
   12:g.seat();g.pitch=-.69;g.shown=false
   13:g.kit8.tidy();g.kit8.refresh8(1.)
   14:g.kit8.tidy();g.kit8.refresh8(1.)
   15:g.study8.open(g);g.study8.press(g,KEY_RIGHT)
   16:g.study8.press(g,KEY_RIGHT)
   17:g.study8.press(g,KEY_R);g.seat();g.power8();g.shown=true;g.open_panel("pause")
  g.update_view()
  if i in [2,3]:
   g.rig.position=Vector3(115.58,3.9+1.193,-58.64)
   g.rig.look_at(Vector3(114.22,3.9+.666,-57.56))
   g.rig.fov=rad_to_deg(2.*atan(36./88.*9./16.))
  else:g.rig.fov=52.
  g.faded=0.
  g.hint_time=10.
  g.hud.queue_redraw()
  for j in (7 if i in [0,1,4] else 3):await tree.process_frame
  await RenderingServer.frame_post_draw
  var pic=g.get_viewport().get_texture().get_image()
  var code=pic.save_png(dir.path_join("play%02d.png"%i))
  print("PHOTO8 ",i," ",code," ",g.inside," ",g.preview8," ",g.mode," ",g.sitting)
 tree.quit()
