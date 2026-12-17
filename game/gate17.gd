extends RefCounted
# Gate-local +Z faces inward. From the street, the right side is -X.
var root
var b
var masonry=[]
const STONE="efe4cf"
const METAL="c1c6c6"
const SLATE="37494a"
func box(x,y,z,w,h,d,shade,kind=0.):
 b.fence.add(masonry,Vector3(x,y,z),Basis.IDENTITY,Vector3(w,h,d),shade,kind)
func beam(a,c,r,shade):
 var span=c-a
 b.fence.add(masonry,(a+c)*.5,Basis(Quaternion(Vector3.UP,span.normalized())),Vector3(r,span.length(),r),shade)
func lamp(x,y,z):
 box(x,y,z,.38,.28,.38,"202929")
 for s in [-1.,1.]:
  box(x,y,z+s*.192,.287,.162,.014,"adac91")
  box(x,y,z+s*.201,.027,.166,.016,"2f3636")
 box(x,y+.17,z,.446,.083,.446,SLATE)
 box(x,y-.15,z,.425,.062,.425,SLATE)
func lantern(x,z):
 box(x,3.30,z,.028,.46,.028,"514738")
 var shell=MeshInstance3D.new()
 shell.mesh=SphereMesh.new()
 shell.mesh.radius=.382
 shell.mesh.height=.556
 shell.position=Vector3(x,2.992,z)
 shell.material_override=StandardMaterial3D.new()
 shell.material_override.albedo_color=Color("ce291d")
 root.add_child(shell)
 for i in 14:
  var u=Vector3(cos(i*TAU/14.),0,sin(i*TAU/14.))
  for j in 8:
   var f=(j-4.)*.33
   beam(shell.position+u*.382*cos(f)+Vector3.UP*.278*sin(f),shell.position+u*.382*cos(f+.33)+Vector3.UP*.278*sin(f+.33),.012,"ee6a38")
 for y in [2.707,3.262]:box(x,y,z,.23,.068,.23,"f3bb4b")
 for i in 7:box(x+(i-3)*.031,2.55,z,.02,.26,.027,"b72413" if i%2 else "ef802a")
func canopy(x):
 for u in [x-1.31,x+1.31]:
  for z in [0.,1.52]:
   box(u,2.33,z,.432,4.66,.465,STONE,2.)
   box(u,.16,z,.478,.33,.51,"8e8374")
   box(u,4.667,z,.49,.09,.52,STONE)
   lamp(u,4.86,z)
 for z in [0.,1.52]:
  box(x,3.862,z,2.31,.704,.32,"eaddc3",2.)
  box(x,3.532,z,2.38,.143,.486,"d6c6ab",2.)
  box(x,4.219,z,3.71,.174,.83,STONE,2.)
  box(x,3.969,z-.181,.23,.146,.044,"564f43")
 box(x,4.22,.76,3.69,.13,2.595,"e6d5bb",2.)
 for s in [-1.,1.]:
  var z=.76+s*1.34
  for i in 24:
   var u=x-1.737+i*.151
   beam(Vector3(u,4.325,z),Vector3(u,4.65,.76),.159,"435558" if i%3 else SLATE)
   beam(Vector3(u-.071,4.402,z),Vector3(u-.071,4.73,.76),.061,"596867")
 box(x,4.733,.76,3.76,.12,.148,SLATE)
 lantern(x,.53)
func wave(t):
 return 2.17-.35*cos(t*TAU)
func steel(x0,x1,count,arched=true):
 for j in range(count+1):
  var t=float(j)/count
  var x=lerpf(x0,x1,t)
  var y=wave(t) if arched else 1.93
  var r=.082 if j==0 or j==count or j*2==count else .03
  box(x,(y+.08)*.5,0.,r,y-.08,r,METAL)
  if j==count:break
  var end=lerpf(x0,x1,t+1./count)
  for off in [0.,-.115]:
   beam(Vector3(x,y+off,0.),Vector3(end,(wave(t+1./count) if arched else 1.93)+off,0.),.043,"dde0dc")
 for h in [.1,.74,.842,.983]:box((x0+x1)*.5,h,0.,x1-x0,.055,.074,"b0b7ba")
func letters(txt,x,y,scale):
 var font=SystemFont.new()
 font.font_names=PackedStringArray(["KaiTi","STKaiti","SimSun","Microsoft YaHei"])
 font.font_weight=700
 for shadow in [true,false]:
  var label=Label3D.new()
  label.font=font
  label.font_size=128
  label.outline_size=0
  label.pixel_size=scale/128.
  label.text=txt
  label.modulate=Color("432b27" if shadow else "fffbee")
  label.rotation.y=PI
  label.double_sided=false
  label.position=Vector3(x,y,-.258)+(Vector3(-.033,-.04,.022) if shadow else Vector3.ZERO)
  label.visibility_range_end=96.
  root.add_child(label)
func build(boundary,s):
 b=boundary
 root=Node3D.new()
 b.campus.add_child(root)
 root.position=b.xyz(b.v(s.base))
 root.rotation.y=-atan2(s.n[0],s.n[1])
 var north=s.id=="3"
 root.name="Gate"+str(s.id)
 if north:
  box(-6.01,.006,.61,22.26,.045,5.94,"bbb4a8")
  box(-11.,.004,-3.28,12.23,.041,1.9,"c4bda9")
  box(-11.,.003,-9.12,12.23,.041,9.84,"69696a",3.)
  for j in 24:
   box(-5.16-j*.506,.043,-4.15,.498,.095,.156,"bcb2a6")
  for j in 3:
   box(-4.51-j*.6,.032,-3.05,.33,.009,1.68,"e2c258")
 else:box(-1.,.006,-3.1,12.,.045,15.4,"b7b2ab")
 steel(-4.27,4.27,66)
 for i in [-1.,1.]:
  var x=2.76*i
  box(x,1.344,-.64,.083,2.691,.083,"f8c43b")
  box(x,.387,-.64,.176,.79,.176,"efbc2c")
  for j in 3:box(x,.91+j*.262,-.64,.09,.118,.09,"4a4539")
 box(4.41,1.593,0,.56,3.19,.581,STONE,2.)
 box(4.41,3.21,0,.681,.136,.696,STONE)
 lamp(4.41,3.43,0)
 if north:
  canopy(-5.72)
  steel(-6.84,-4.6,18,false)
  box(-9.12,1.231,0.,4.17,2.462,.38,"9f493b",1.)
  for y in [2.505,2.933]:box(-9.12,y,0.,4.17,.132,.445,STONE,2.)
  for j in 9:box(-7.196-.484*j,2.717,0.,.122,.347,.266,STONE,2.)
  box(-13.88,1.388,0.,5.20,2.776,.416,"ac5241",1.)
  box(-13.88,2.798,0.,5.22,.102,.462,STONE)
  for x in [-11.21,-16.56]:
   var h=3.31 if x> -13 else 3.83
   box(x,h*.5,0.,.465,h,.498,STONE,2.)
   box(x,h-.128,0.,.568,.093,.582,STONE)
   box(x,h+.052,0.,.655,.097,.649,STONE)
   box(x,h+.177,0.,.062,.17,.062,"292625")
  letters("茂名市第一中學",-13.875,1.832,.54)
  letters("（北门）",-13.875,1.221,.341)
 else:
  box(-4.41,1.593,0.,.56,3.19,.58,STONE,2.)
  box(-4.41,3.21,0.,.68,.136,.696,STONE)
  lamp(-4.41,3.43,0)
 # The photograph does not identify which gate the close-up booth belongs to.
 var cx=-9.12 if north else -6.3
 var cz=1.75
 box(cx,.476,cz,2.71,.955,2.48,"9d4c3e",1.)
 box(cx,1.681,cz,2.633,1.478,2.385,"476067")
 for x in [-1.33,0.,1.33]:
  for z in [-1.204,1.204]:box(cx+x,1.68,cz+z,.098,1.5,.095,STONE)
 for y in [.949,2.152,2.39]:box(cx,y,cz,2.788,.093,2.569,STONE)
 for side in [-1.,1.]:
  for j in 22:
   var x=cx-1.535+j*.146
   beam(Vector3(x,2.802,cz),Vector3(x,2.509,cz+side*1.446),.147,SLATE if j%2 else "495f61")
 b.fence.flush(root,masonry,b.fence.material)
 masonry.clear()
