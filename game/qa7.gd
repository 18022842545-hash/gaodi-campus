extends RefCounted
func run(g):
 var tree=g.get_tree()
 var dir=OS.get_environment("GAODI_TEST_DIR")
 g.mode="walk"
 g.shown=false
 for i in 10:
  match i:
   0:g.warp(Vector3(115.35,60.05,3.90),-109.,-6.);g.switch7()
   1:g.switch7()
   2:g.toggle_students()
   3:g.warp(Vector3(114.48,58.68,3.90),-113.,-32.)
   4:g.warp(Vector3(114.85,55.9,3.90),-117.,-11.)
   5:g.warp(Vector3(107.46,55.95,3.9),65.,-7.)
   6:g.warp(Vector3(115.35,60.05,3.90),-109.,-6.);g.set_sun(1)
   7:g.set_sun(2)
   8:g.set_sun(0);g.toggle_students();g.warp(Vector3(114.79,58.59,3.90),-88.,-10.)
   9:g.shown=true;g.warp(Vector3(115.35,60.05,3.9),-109.,-6.)
  g.update_view()
  g.faded=0.
  g.hint_time=14.
  g.hud.queue_redraw()
  for j in (21 if i<2 else 7):await tree.process_frame
  await RenderingServer.frame_post_draw
  var image=g.get_viewport().get_texture().get_image()
  var code=image.save_png(dir.path_join("q%02d.png"%i))
  print("QA7 ",i," ",code," ",g.inside," ",g.focused7)
 tree.quit()
