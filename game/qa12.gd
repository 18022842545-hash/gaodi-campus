extends RefCounted

func all_rooms(g,i,door,errors):
 var c=g.curtains
 var r=g.rooms[i]
 var origin=Vector3(r[1],r[3],-r[2])
 if not c.available(g) or c.desk_room!=i or c.layers[i].size()!=3 or c.portable.is_empty():errors.append(["curtain selection",i,door])
 for o in c.layers[i]:
  if o.position.distance_to(origin)>.001:errors.append(["curtain origin",i])
 var before=float(door)
 if c.level[i]!=before or c.desk_shade!=before:errors.append(["curtain return",i,door])
 g.wings4.test_key(KEY_O)
 c.advance(.33)
 if c.level[i]<=0. or c.level[i]>=1. or c.desk_shade!=c.level[i]:errors.append(["curtain travel",i])
 c.advance(.8)
 if c.level[i]!=1.-before or c.desk_shade!=c.level[i] or c.moving.has(i):errors.append(["curtain stop",i])

func check(g,errors):
 var c=g.curtains
 if c.counts!=[2280,912,1140,1140,1140,1140] or c.layers.size()!=225:errors.append(["curtain mesh",c.counts])
 if c.level.count(0.)!=225:errors.append("curtain reset")
 var e=InputEventKey.new()
 e.pressed=true
 e.physical_keycode=KEY_O
 e.shift_pressed=true
 g._input(e)
 c.advance(.8)
 if c.level[5]!=.5 or c.desk_shade!=.5:errors.append("curtains half open")
 g.wings4.test_key(KEY_U)
 if c.desk_room!=-1 or c.desk_shade!=0. or c.level[5]!=.5:errors.append("curtain U legacy")
 g.wings4.test_key(KEY_U)
 if c.desk_room!=5 or c.desk_shade!=.5:errors.append("curtain U detail")
 for i in 3:g.wings4.test_key(KEY_T)
 if c.level[5]!=.5 or c.desk_shade!=.5:errors.append("curtain mood")
 g.wings4.test_key(KEY_F)
 if not g.sitting:errors.append("curtain chair")
 g.wings4.test_key(KEY_O)
 c.advance(.15)
 var a=c.level[5]
 g.wings4.test_key(KEY_O)
 if c.level[5]!=a or c.target[5]!=0. or a<=.5 or a>=1.:errors.append("curtain reverse while seated")
 c.advance(.1)
 if c.level[5]>=a:errors.append("curtain motion backwards")
 c.advance(.9)
 g.wings4.test_key(KEY_F)
 g.wings4.test_key(KEY_O)
 c.advance(.21)
 g.warp(Vector3(119.,59.,3.9),180.,0.)
 if g.inside!=6 or c.desk_shade!=0.:errors.append("curtain adjacent desk")
 g._input(e)
 c.advance(1.)
 if c.level[5]!=1. or c.level[6]!=.5 or c.desk_shade!=.5 or not c.moving.is_empty():errors.append("two curtains independently")
 g.warp(Vector3(115.,62.7,3.9),180.,0.)
 g.wings4.test_key(KEY_O)
 if g.inside!=-1 or c.target[5]!=1. or not c.moving.is_empty():errors.append("curtain gallery")
 g.wings4.test_key(KEY_Y)
 if c.desk_shade!=1.:errors.append("curtain return 201")
 g.open_panel("pause")
 g.wings4.test_key(KEY_O)
 g.open_panel("walk")
 g.fly=true
 g.wings4.test_key(KEY_O)
 g.fly=false
 if not c.moving.is_empty():errors.append("curtain unavailable")
 g.wings4.test_key(KEY_O)
 c.advance(1.)
 g.warp(Vector3(119.,59.,3.9),180.,0.)
 g.wings4.test_key(KEY_O)
 c.advance(1.)
 g.wings4.test_key(KEY_O)
 c.advance(1.)
 g.wings4.test_key(KEY_Y)
 if c.level.count(0.)!=225 or c.desk_shade!=0.:errors.append("curtain cleanup")
 print("CURTAINS12 ",c.layers.size()," rooms, 6 panels, 34 hooks, half, reversal, chair, return, neighbours, U, T, gallery, pause, flight")

func pictures(g):
 var dir=OS.get_environment("GAODI_TEST_DIR")
 if not dir.is_absolute_path() or DisplayServer.get_name()=="headless":
  g.get_tree().quit(4)
  return
 var errors=[]
 g.story9.roam(true)
 g.crowd.set_enabled(false)
 g.warp(Vector3(111.,60.91,3.90),180.,-5.)
 g.shown=false
 g.faded=0.
 g.hint_time=0.
 var c=g.curtains
 var names=["open","half","closed","again","controls"]
 for j in names.size():
  if j in [1,2,3]:
   c.press(g,j==1)
   c.advance(1.)
  if j==4:
   g.shown=true
   g.warp(Vector3(115.35,60.05,3.90),-109.,-6.)
  g.hud.queue_redraw()
  for piece in c.layers[5]+c.portable:
   var value=piece.get_instance_shader_parameter(&"drawn12")
   if (value==null and j>0) or (value!=null and not is_equal_approx(value,c.level[5])):errors.append([j,value])
  for k in 4:await g.get_tree().process_frame
  await RenderingServer.frame_post_draw
  var pic=g.get_viewport().get_texture().get_image()
  if pic.save_png(dir.path_join(names[j]+".png"))!=OK:errors.append(names[j])
  print("WINDOW12 ",names[j]," ",c.level[5]," ",pic.get_size())
 print("PANELS12 ",errors)
 g.get_tree().quit(0 if errors.is_empty() else 3)
