extends RefCounted
var g
func snap(name,frames=9):
 for i in frames:
  g.hud.queue_redraw()
  await g.get_tree().process_frame
 await RenderingServer.frame_post_draw
 var image=g.get_viewport().get_texture().get_image()
 var path=OS.get_environment("GAODI_TEST_DIR")
 if path.is_empty() or image.save_png(path.path_join(name+".png"))!=OK:
  push_error("no output folder")
  g.get_tree().quit(2)
 print("CAPTURE15 ",name)

func run(main):
 g=main
 var s=g.story9
 s.set_process(true)
 if OS.get_environment("ACT16")=="1":
  await motion_samples(s)
  return
 if OS.get_environment("CLASS16")=="1":
  await class16(s)
  return
 s.title()
 await snap("menu")
 s.roam(true)
 s.stage=1
 s.guide()
 s.sync_cast()
 for j in 4:await g.get_tree().process_frame
 s.refresh()
 s.use()
 await snap("talk",14)
 print("TALK15 ",g.mode)
 s.close()
 s.roam(false)
 g.crowd.set_process(false)
 g.crowd.hide()
 s.set_process(false)
 g.shown=false
 g.set_sun(0)
 g.warp(Vector3(-28,-34,0),0,0)
 var center=g.v3(Vector3(-28,-31,.012))
 var group=[]
 for id in 8:
  var a=g.crowd._person(g,id,1)
  a.sk.position=center+Vector3((id%4-1.5)*.645,0,0)
  a.sk.rotation.y=PI+.12*(id%4-1.5)
  a.phase=.17+id*.094
  g.crowd._pose(a,0.,true)
  a.sk.visible=id<4
  group.append(a)
 for row in 2:
  for id in 8:group[id].sk.visible=floori(id/4.)==row
  g.rig.position=center+Vector3(0,1.35,2.4)
  g.rig.fov=37.
  g.rig.look_at(center+Vector3(0,1.0,0))
  await snap("group"+str(row))
  g.rig.position=center+Vector3(0,1.546,1.34)
  g.rig.fov=28.
  g.rig.look_at(center+Vector3(0,1.194,0))
  await snap("faces"+str(row))
 for a in group:a.sk.hide()
 g.patrol.visible=true
 var bike=g.patrol.bike
 bike.position=center
 bike.rotation.y=PI+.54
 g.rig.position=center+Vector3(.04,1.5,1.84)
 g.rig.fov=32.
 g.rig.look_at(center+Vector3(0,1.31,0))
 await snap("rider")
 g.get_tree().quit()


func class16(s):
 s.roam(false)
 g.shown=false
 g.set_sun(0)
 g.patrol.hide_lobby()
 g.crowd.set_enabled(true)
 g.crowd.set_process(true)
 g.crowd.show()
 var initial=[]
 for a in g.crowd.walkers:initial.append(a.id)
 g.warp(Vector3(-25.,-27.8,0.),-74.,-11.)
 g.rig.fov=50.
 var start=g.crowd.time
 await snap("square",12)
 await snap("passing",14)
 g.warp(Vector3(-25.8,-30.,0.),-30.,-7.)
 g.rig.fov=51.
 await snap("avenue",10)
 print("WALK16 ",g.mode," ",g.crowd.time-start)
 if g.crowd.time<=start or g.mode!="walk":g.get_tree().quit(8);return
 g.crowd.refresh()
 for j in initial.size():
  if initial[j]!=g.crowd.walkers[j].id:
   g.get_tree().quit(9)
   return
 print("STABLE16 ",initial.size())
 g.crowd.set_process(false)
 g.crowd.hide()
 s.set_process(false)
 g.warp(Vector3(-28.,-30.,0.),0,0)
 var center=g.v3(Vector3(-28,-21.,.020))
 var group=[]
 var order=[2,3,4,5,0,1,6,7]
 var offset=0.
 for id in order:offset-=.51*g.crowd.SCALE[id]*g.crowd.WIDTH[id]
 for id in order:
  var a=g.crowd._person(g,id,1)
  var w=.51*a.sk.scale.x
  offset+=w
  a.sk.position=center+Vector3(offset,0,.036*offset*offset)
  a.sk.rotation.y=PI-offset*.090
  a.phase=.22+id*.076
  g.crowd._pose(a,0.,true)
  offset+=w
  group.append(a)
 g.rig.position=center+Vector3(0,1.12,9.55)
 g.rig.fov=29.65
 g.rig.look_at(center+Vector3(0,1.16,0))
 await snap("class")
 for a in group:g.crowd._pose(a,401.,true)
 await snap("distant",5)
 for a in group:a.sk.hide()
 var girl=group[5]
 girl.sk.show()
 girl.sk.position=center
 girl.sk.rotation.y=PI
 for shot in [["girl",.05,1,.13],["profile",-.75,1,.13],["joy",-.55,5,.37],["dash",-.75,4,.21]]:
  girl.style=shot[2]
  girl.phase15=shot[3]
  g.crowd._pose(girl,0.,true)
  g.rig.position=center+Vector3(sin(shot[1])*2.33,1.04,cos(shot[1])*2.33)
  g.rig.look_at(center+Vector3(0,.964,0))
  g.rig.fov=13.2
  await snap(shot[0],5)
 girl.sk.hide()
 g.patrol.showcase(0.)
 g.patrol.visible=true
 var bike=g.patrol.bike
 bike.position=center
 bike.rotation.y=PI+.42
 g.rig.position=center+Vector3(.04,1.5,1.84)
 g.rig.fov=33.
 g.rig.look_at(center+Vector3(0,1.34,0))
 await snap("rider")
 g.get_tree().quit()


func motion_samples(s):
 s.roam(false)
 g.shown=false
 g.set_sun(0)
 g.crowd.set_enabled(true)
 g.crowd.set_process(false)
 s.set_process(false)
 g.warp(Vector3(-28.,-31.,0.),0,0)
 g.crowd.hide()
 var base=g.v3(Vector3(-28.,-25.,.020))
 var people=[]
 var motions=[["walk",0],["run",4],["laugh",5],["turn",6],["read",2],["idle",1],["talk",1]]
 if OS.get_environment("CHAIRS16")=="1":motions=[]
 for t in motions:
  for i in 3:
   var a=g.crowd._person(g,[1,0,6][i],t[1])
   people.append(a)
   a.sk.position=base+Vector3((i-1)*1.23,0,0)
   a.sk.rotation.y=PI+[-.37,.12,.58][i]
  for j in 3:
   var phase=[.02,.48,.965][j]
   for a in people:
    a.phase15=phase
    a.speaking=t[0]=="talk"
    a.seq=0
    a.clock15=[0.,.095,1.5][j]
    if t[1]==6:a.sk.rotation.y=PI+.44+PI*smoothstep(0.,1.,phase)
    g.crowd._pose(a,0.,true)
    var op=1.-a.model.get_blend_shape_value(0)
    var lid=a.model.get_instance_shader_parameter("green16")
    if t[1]!=5 and (lid<.9999 or (op>.00001 and not a.speaking)):
     g.get_tree().quit(9)
     return
    print("SAMPLE16 ",t[0]," ",a.id," ",j," ",op," ",lid)
   g.rig.position=base+Vector3(0,1.04,5.24)
   g.rig.look_at(base+Vector3.UP*.804)
   g.rig.fov=25.4
   await snap(t[0]+str(j),4)
  for a in people:a.sk.queue_free()
  people.clear()
 g.crowd.show()
 g.warp(Vector3(115.35,60.05,3.90),-109.,-6.)
 g.class5.follow5()
 var seats=g.crowd.readers.filter(func(a):return a.sk.get_parent()==g.class5 and a.sk.is_visible_in_tree())
 if seats.is_empty():g.get_tree().quit(6);return
 var focus=seats[0]
 for a in seats:
  if a.id%2==1 and a.sk.position.z>focus.sk.position.z:focus=a
 for j in 3:
  for a in seats:
   a.phase15=[.02,.50,.965][j]
   g.crowd._pose(a,0.,true)
  var pt=focus.sk.global_position
  var sign1=-1. if pt.z> -59. else 1.
  g.rig.position=pt+Vector3(-.085+.215*j,[.61,.736,1.02][j],sign1*1.08)
  print("CHAIR16 ",focus.id," ",pt," ",g.rig.position)
  g.rig.look_at(pt+Vector3.UP*.708)
  g.rig.fov=66.
  await snap("seat"+str(j),4)
 if OS.get_environment("CHAIRS16")=="1":g.get_tree().quit();return
 g.class5.hide()
 g.patrol.start()
 g.shown=false
 g.set_sun(0)
 for j in 3:
  for k in [1,18,24][j]:g.patrol.tick(1./30.,1.,.02,false,false)
  var pt=g.patrol.bike.global_position
  g.rig.position=pt+Vector3(2.8-.3*j,1.31,-2.42+.55*j)
  g.rig.look_at(pt+Vector3.UP*.96)
  g.rig.fov=42.
  print("BIKE16 ",j," ",pt," ",g.patrol.speed)
  await snap("ride"+str(j),4)
 g.patrol.stop()
 print("ACTIONS16 27")
 g.get_tree().quit()
