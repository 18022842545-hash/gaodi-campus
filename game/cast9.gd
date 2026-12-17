extends RefCounted
# Small props following the existing character's chest bone, in metres.
static func shape(parent,point,dims,color,round_lens=false):
 var m=MeshInstance3D.new()
 if round_lens:
  m.mesh=CylinderMesh.new()
  m.mesh.top_radius=dims.x*.5
  m.mesh.bottom_radius=dims.x*.5
  m.mesh.height=dims.z
  m.mesh.radial_segments=24
  m.rotation.x=PI*.5
 else:
  m.mesh=BoxMesh.new()
  m.mesh.size=dims
 var mat=StandardMaterial3D.new()
 mat.albedo_color=Color(color)
 mat.roughness=.46
 if color=="183c48":
  mat.roughness=.17
  mat.metallic=.48
 m.material_override=mat
 parent.add_child(m)
 m.position=point
 return m

static func dress(a,photo):
 var anchor=Node3D.new()
 a.sk.add_child(anchor)
 a.prop9=anchor
 for side in [-1.,1.]:
  var start=Vector3(side*.082,1.335,.102)
  var mid=Vector3(side*.088,1.277,.015)
  var end=Vector3(side*(.079 if photo else .013),1.162,-.166)
  for link in [[start,mid],[mid,end]]:
   var length1=link[1].distance_to(link[0])
   var strap=shape(anchor,link[0].lerp(link[1],.5),Vector3(.014,.005,length1+.006),"703a25" if photo else "104b50")
   strap.basis=Basis.looking_at(link[1]-link[0],Vector3.FORWARD,true)
 if photo:
  shape(anchor,Vector3(0,1.14,-.171),Vector3(.177,.104,.059),"242424")
  shape(anchor,Vector3(0,1.184,-.171),Vector3(.182,.023,.063),"b8b8a8")
  shape(anchor,Vector3(.007,1.199,-.176),Vector3(.062,.036,.06),"40403b")
  shape(anchor,Vector3(.064,1.202,-.175),Vector3(.020,.012,.017),"c94626")
  shape(anchor,Vector3(-.07,1.138,-.198),Vector3(.038,.071,.033),"443326")
  for spec in [[.096,.018,"b6b3a4"],[.088,.063,"141c1c"],[.082,.066,"536464"],[.076,.068,"071317"],[.058,.070,"183c48"]]:
   shape(anchor,Vector3(.004,1.139,-.199-spec[1]*.5),Vector3(spec[0],0,spec[1]),spec[2],true)
  shape(anchor,Vector3(.075,1.178,-.205),Vector3(.012,0,.008),"c93c24",true)
 else:
  shape(anchor,Vector3(0,1.103,-.164),Vector3(.091,.137,.010),"e2d9bd")
  shape(anchor,Vector3(0,1.151,-.170),Vector3(.09,.028,.006),"145958")
  shape(anchor,Vector3(0,1.108,-.171),Vector3(.028,0,.006),"ae4529",true)
  for j in 2:shape(anchor,Vector3(0,1.073-j*.013,-.172),Vector3(.058-j*.011,.005,.002),"24454d")
 update(a)

static func update(a):
 if not a.has("prop9"):return
 a.prop9.transform=Transform3D(Basis(a.sk.get_bone_pose_rotation(1)),a.sk.get_bone_pose_position(1))*Transform3D(Basis.IDENTITY,Vector3(0,-.242,-.232))

# Poses use skin matrices about bind-space pivots. Rotate both joint and offset.
static func bend(sk,bone,hinge,q):
 sk.set_bone_pose_position(bone,hinge+q*(sk.get_bone_pose_position(bone)-hinge))
 sk.set_bone_pose_rotation(bone,(q*sk.get_bone_pose_rotation(bone)).normalized())

static func pivot(sk,n,local):
 return sk.get_bone_pose_rotation(n)*local+sk.get_bone_pose_position(n)

static func wave(a,side,amount,t):
 var sk=a.sk
 var first=10 if side<0. else 13
 var o=pivot(sk,first,Vector3(.278*side,.98,0.))
 var q=Quaternion(Vector3.BACK,side*amount*.97)
 for k in range(first,first+3):bend(sk,k,o,q)
 var el=pivot(sk,first+1,Vector3(.362*side,.748,0.))
 var up=Quaternion(Vector3.BACK,side*amount*(1.99+.17*sin(t*5.)))*Quaternion(Vector3.RIGHT,-.46*amount)
 for k in range(first+1,first+3):bend(sk,k,el,up)
 var helper=16 if side<0. else 17
 bend(sk,helper,o,q)
 bend(sk,helper,el,up)
 var hand=pivot(sk,first+2,Vector3(.371*side,.522,-.032))
 bend(sk,first+2,hand,Quaternion(Vector3.BACK,amount*.17*sin(t*5.)))

static func nod(a,seconds):
 var sk=a.sk
 var o=pivot(sk,2,Vector3(0.,1.084,0.))
 var angle=.047*sin(7.*seconds)*exp(-seconds*.52)
 bend(sk,2,o,Quaternion(Vector3.RIGHT,angle))
