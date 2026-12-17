extends RefCounted
func run(g):
 var folder=OS.get_environment("GAODI_TEST_DIR")
 g.shown=true
 g.hud.visible=true
 g.story9.title()
 g.set_sun(0)
 for j in 360:
  if j==72:
   g.story9.roam(true)
   g.open_panel("map")
  if j==120:g.open_panel("build")
  if j==168:
   g.wings4.selected=12
   g.wings4.level=3
   g.open_panel("directory")
  if j==216:
   g.open_panel("walk")
   g.faded=0.
   g.race.press(false)
   g.race.press(false)
  if j>=216:
   var t=(j-216)/24.
   g.race.solo.start_ms=Time.get_ticks_msec()-int((t-.94)*1000.)
   g.race.step()
   if t>.96:
    g.drift(Vector3(0.,6.45/24.,0.).rotated(Vector3.BACK,-g.yaw))
    g.moving=true
    g.bob=j*.21
    g.pitch=.054
    g.update_view()
  g.hud.queue_redraw()
  if j in [0,72,120,168,216]:
   for i in 5:await g.get_tree().process_frame
  await g.get_tree().process_frame
  await RenderingServer.frame_post_draw
  if g.get_viewport().get_texture().get_image().save_jpg(folder.path_join("%04d.jpg"%j),.98)!=OK:
   g.get_tree().quit(4)
   return
 print("BONUS23 ",g.race.running()," ",g.player)
 g.get_tree().quit()
