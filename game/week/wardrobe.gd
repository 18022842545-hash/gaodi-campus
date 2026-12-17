extends RefCounted
const Cast=preload("res://cast9.gd")
# Role index, original bow/no-bow mesh, face, height, width, bow, coat, collar.
const LOOKS=[
 ["我",0,"ffce40",1.,1.,"","",""],
 ["严主任",0,"26795f",1.15,1.065,"","20344a","50657c"],
 ["陈皮",0,"ff902d",1.10,1.045,"","",""],
 ["沙姜",1,"ffe4a4",.86,.96,"6352a9","",""],
 ["细蓉",1,"71deb3",.99,.986,"d52140","",""],
 ["白榄",0,"93b2ca",1.08,.89,"","",""],
 ["梁老师",0,"c5b4dc",1.025,.939,"","d8d1ed","7f628c"],
 ["教官",0,"b8bd74",1.13,1.01,"","536449","293932"],
 ["阿珍",0,"f2af7b",1.07,1.075,"","fff6e5","b75d47"]]
var shader
func create(g,parent,id):
 var spec=LOOKS[id]
 var a=g.crowd._person(parent,spec[1],1)
 a.who=spec[0]
 a.role=id
 a.sk.name="Role_"+a.who
 a.sk.scale=Vector3(spec[3]*spec[4],spec[3],spec[3])
 if not shader:
  shader=Shader.new()
  var source=load("res://pond15.gdshader").code
  source=source.replace("varying vec3 loc;", """
varying vec3 loc;
uniform vec3 tone;
uniform vec3 ribbon;
uniform vec3 jacket;
uniform vec3 lapel;
uniform int identity;
""")
  # Work in display RGB until the existing lighting conversion. The original
  # UV eye masks, oral surfaces, weights and Close blend shape remain intact.
  source=source.replace("vec3 paint=pow(max(COLOR.rgb", """
 vec3 dye=COLOR.rgb;
 float material=COLOR.a;
 if(material>.86 && dye.g>.34){dye=tone*(.8+.20*dye.r);}
 if(abs(material-.665)<.003){dye=ribbon;}
 if(identity==1||identity>=6){
  if(material>.68 && material<.76){
   dye=material<.705?lapel:jacket;
   if(identity==8 && loc.z<-.11 && abs(loc.x)<.265 && (loc.y<.9 || abs(abs(loc.x)-.153)<.026)){
    dye=vec3(.71,.25,.17);
    if(abs(loc.y-.72)<.018 || abs(loc.y-.68)<.006)dye=vec3(.97,.86,.64);
   }
   if(identity==1 && loc.x<-.275 && loc.y>.767 && loc.y<.881)dye=vec3(.74,.1,.11);
   if(loc.z<-.12 && identity!=8 && abs(loc.x)<.008){
    dye=lapel;
    if(fract(loc.y*11.)<.14)dye=vec3(.89,.84,.72);
   }
  }
  if(material>.76 && material<.8)dye=identity==7?vec3(.22,.27,.19):vec3(.135,.17,.21);
  if(material>.6 && material<.66)dye=material<.649?vec3(.18,.17,.16):vec3(.088);
 }
 vec3 paint=pow(max(dye""")
  source=source.replace("float yellow=skin*", "float yellow=(identity==0?1.:.0)*skin*")
  shader.code=source
 var mat=ShaderMaterial.new()
 mat.shader=shader
 for p in [["tone",2],["ribbon",5],["jacket",6],["lapel",7]]:
  var tint=Color(spec[p[1]]) if spec[p[1]]!="" else Color.WHITE
  mat.set_shader_parameter(p[0],Vector3(tint.r,tint.g,tint.b))
 mat.set_shader_parameter("identity",id)
 a.model.material_override=mat
 a.head=Node3D.new()
 a.sk.add_child(a.head)
 a.props=Node3D.new()
 a.sk.add_child(a.props)
 if id==1:
  glasses(a.head)
  clipboard(a.props)
 if id==7:cap(a.head,false)
 if id==8:cap(a.head,true)
 if id==6:
  var pin=oval(a.props,Vector3(-.135,.945,-.302),Vector3(.065,.065,.026),"945170")
  pin.name="Brooch"
 return a

func oval(parent,at,size3,color):
 var item=MeshInstance3D.new()
 var mesh=SphereMesh.new()
 mesh.radius=.5
 mesh.height=1.
 mesh.radial_segments=24
 mesh.rings=14
 item.mesh=mesh
 var m=StandardMaterial3D.new()
 m.albedo_color=Color(color)
 item.material_override=m
 parent.add_child(item)
 item.position=at
 item.scale=size3
 return item

func rod(parent,p,q,r,tint):
 var item=MeshInstance3D.new()
 var mesh=CylinderMesh.new()
 mesh.top_radius=r
 mesh.bottom_radius=r
 mesh.height=(q-p).length()
 mesh.radial_segments=12
 item.mesh=mesh
 var mat=StandardMaterial3D.new()
 mat.albedo_color=Color(tint)
 item.material_override=mat
 parent.add_child(item)
 item.position=(p+q)*.5
 item.quaternion=Quaternion(Vector3.UP,(q-p).normalized())
 return item

func glasses(head):
 for side in [-1.,1.]:
  var rim=MeshInstance3D.new()
  var ring=TorusMesh.new()
  ring.inner_radius=.051
  ring.outer_radius=.064
  ring.rings=40
  ring.ring_segments=10
  rim.mesh=ring
  var m=StandardMaterial3D.new()
  m.albedo_color=Color("181a20")
  rim.material_override=m
  head.add_child(rim)
  rim.position=Vector3(.083*side,1.302,-.194)
  rim.rotation=Vector3(PI*.5,-side*.22,0.)
  rim.scale=Vector3(1.,1.,.91)
  rod(head,Vector3(.143*side,1.30,-.18),Vector3(.176*side,1.29,.015),.006,"1c2026")
 rod(head,Vector3(-.028,1.305,-.204),Vector3(.028,1.305,-.204),.006,"181a20")

func clipboard(anchor):
 var board=Node3D.new()
 anchor.add_child(board)
 board.position=Vector3(-.398,.555,-.168)
 board.rotation=Vector3(-.1,.08,.045)
 Cast.shape(board,Vector3.ZERO,Vector3(.191,.267,.015),"775437")
 Cast.shape(board,Vector3(0.,0.,-.01),Vector3(.169,.235,.004),"fff6dd")
 Cast.shape(board,Vector3(0.,.114,-.016),Vector3(.085,.037,.009),"74808a")
 for j in 5:Cast.shape(board,Vector3(0.,.065-.026*j,-.014),Vector3(.113,.002,.002),"637584")
 rod(board,Vector3(.069,-.068,-.022),Vector3(.069,.076,-.022),.008,"e42130")
 rod(board,Vector3(.069,.021,-.032),Vector3(.069,.072,-.032),.003,"faefdb")

func cap(head,white):
 var cloth="fffcf4" if white else "3b4e38"
 oval(head,Vector3(0.,1.445,0.),Vector3(.395,.189,.389),cloth)
 var band=Cast.shape(head,Vector3(0.,1.404,0.),Vector3(.363,0.,.062),cloth,true)
 band.rotation=Vector3.ZERO
 if white:
  oval(head,Vector3(0.,1.526,0.),Vector3(.424,.18,.425),cloth)
  for side in [-1.,1.]:
   rod(head,Vector3(.104*side,1.098,-.2),Vector3(.154*side,1.206,-.006),.0045,"edeae4")
  oval(head,Vector3(0.,1.102,-.208),Vector3(.268,.099,.087),"c9e2df")
  for y in [1.087,1.111]:
   rod(head,Vector3(-.091,y,-.241),Vector3(.091,y,-.241),.003,"f9fff8")
 else:
  oval(head,Vector3(0.,1.389,-.159),Vector3(.33,.023,.215),"39452f")
  oval(head,Vector3(0.,1.441,-.19),Vector3(.045,.045,.012),"cab875")

func sync(a):
 var sk=a.sk
 for pair in [[a.head,2],[a.props,12 if a.role==1 else 1]]:
  var bone=pair[1]
  pair[0].transform=Transform3D(Basis(sk.get_bone_pose_rotation(bone)),sk.get_bone_pose_position(bone))
 if a.role==1:
  var laugh=1.-a.model.get_blend_shape_value(0)
  a.head.position+=a.head.basis*Vector3(0.,.079*maxf(0.,laugh-.14),-.007*laugh)
 if a.role==8:
  var laugh=1.-a.model.get_blend_shape_value(0)
  a.head.position+=a.head.basis*Vector3(0.,.014*maxf(0.,laugh-.18),-.021*laugh)
 if a.role>=6 or a.role==1:sk.set_bone_pose_scale(3,Vector3.ONE*.001)
