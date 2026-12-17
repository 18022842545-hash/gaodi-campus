extends RefCounted
var g
var w
var stage
var errors=[]
func photo(label):
 for j in 5:
  await g.get_tree().process_frame
  await RenderingServer.frame_post_draw
 var img=g.get_viewport().get_texture().get_image()
 if img.save_png(w.d.folder.path_join(label+".png"))!=OK:errors.append(label)
 print("PORTRAIT ",label)
func run(week):
 w=week
 g=w.g
 g.story9.choose("laugh")
 g.hud.hide()
 stage=w.view
 g.set_sun(0)
 g.warp(Vector3(-28.,-34.,.02),0.,0.)
 var c=g.v3(g.player)
 var names=["我","严主任","陈皮","沙姜","细蓉","白榄","梁老师","教官","阿珍"]
 var seen={}
 var order=[7,6,5,3,0,4,2,1,8]
 for j in 9:
  var id=order[j]
  var actor=stage.place(id,c+Vector3((j-4)*1.078,0.,.055*pow(j-4,2)),PI-.078*(j-4),1,.2)
  var mat=actor.model.material_override
  if actor.who!=names[id] or mat.get_shader_parameter("identity")!=id or actor.who in seen:errors.append(names[id])
  seen[actor.who]=[actor.id,str(actor.sk.scale),str(mat.get_shader_parameter("tone"))]
  var spec=stage.costumes.LOOKS[id]
  var fixed=["ffce40","26795f","ff902d","ffe4a4","71deb3","93b2ca","c5b4dc","b8bd74","f2af7b"]
  var shade=Color(fixed[id])
  var expected=Vector3(shade.r,shade.g,shade.b)
  if not mat.get_shader_parameter("tone").is_equal_approx(expected):errors.append("skin "+actor.who)
  if actor.id!=int(id in [3,4]):errors.append("mesh "+actor.who)
  if absf(actor.sk.scale.y-[1.,1.15,1.1,.86,.99,1.08,1.025,1.13,1.07][id])>.001:errors.append("size "+actor.who)
  if (spec[6]!="")!=(id in [1,6,7,8]):errors.append("coat "+actor.who)
  if actor.head.get_child_count()!=[0,5,0,0,0,0,0,4,8][id]:errors.append("head "+actor.who)
  if (spec[5]!="")!=(actor.id==1):errors.append("bow "+actor.who)
 g.rig.fov=34.
 stage.look(c+Vector3(0.,1.49,10.5),c+Vector3(0.,.84,0.))
 await photo("group")
 for a in stage.actors:a.sk.hide()
 for i in 9:
  var a=stage.actors[i]
  var ht=a.sk.scale.y
  stage.look(c+Vector3(0.,1.23,1.80)*ht,c+Vector3(0.,1.125,0.)*ht)
  for j in 3:
   a.speaking=j==1
   stage.place(i,c,PI,5 if j==2 else 1,.49 if j==2 else .21)
   if a.who!=names[i] or not a.sk.global_transform.is_finite():errors.append(names[i])
   await photo("%d_%d"%[i,j])
  a.sk.hide()
 print("CAST_CHECK ",seen," ",errors)
 g.stop_sounds()
 g.get_tree().quit(0 if errors.is_empty() else 2)
