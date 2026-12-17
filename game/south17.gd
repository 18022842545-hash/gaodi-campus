extends "res://gate17.gd"
# X east, Z towards Haixin Road. Portal spacing and finish estimated from 2019-20 footage.
const HALF=12.55
const END=28.35
const FOOT="5c534d"
const CAP="f0e8d5"
const WALL="a34e40"
const SILL="bfb4a4"
var origin
var game
var rail
var gate_width=1.
func plan(boundary,raw):
 b=boundary
 origin=b.v(b.data.spots[0].base)
 # Former solid gate sat 13.6 m inward. Remove those four obstacle records only.
 raw.obstacles=raw.obstacles.filter(func(r):return not (r[1]==-155. and r[0] in [-54.,-42.,-14.,-2.]))
 for side in [-1.,1.]:
  for col in [13.47,17.73,21.62]:
   for face in [-1.,1.]:
    var half=.92 if col<20 else .74
    b.boxes.append([origin+Vector2(side*col,face*2.09),Vector2(half,half)])
  b.boxes.append([origin+Vector2(side*25.,0.),Vector2(3.5,2.73)])
  b.exclusions.append([origin+Vector2(side*19.,0.),10.55])
func clear_old_curbs(vertices):
 # Lower only whole triangles on the two former driveway borders.
 for j in range(0,vertices.size(),3):
  var p=vertices[j]
  if absf(absf(p.x+28.)-12.5)>.27 or p.z<154. or p.z>168. or p.y>.21:continue
  for k in 3:vertices[j+k].y-=.25
func trim(ar,kind):
 if kind=="brick" or kind=="wall":
  assert(ar[Mesh.ARRAY_VERTEX].size()==(540 if kind=="brick" else 144))
  return true
 if kind=="stone":
  assert(ar[Mesh.ARRAY_VERTEX].size()==1224)
  for k in [Mesh.ARRAY_VERTEX,Mesh.ARRAY_NORMAL,Mesh.ARRAY_TEX_UV,Mesh.ARRAY_COLOR]:
   ar[k]=ar[k].slice(72)
 return false
func pillar(x,z,high):
 var h=6.48 if high else 4.06
 var w=1.03 if high else .76
 box(x,h*.5,z,w,h,w,"e4d9c2",2.)
 box(x,.451,z,w+.362,.924,w+.362,FOOT)
 box(x,.939,z,w+.405,.109,w+.405,"75685a")
 box(x,1.04,z,w+.195,.105,w+.195,SILL)
 box(x,h-.19,z,w+.074,.119,w+.074,SILL)
 box(x,h+.045,z,w+.178,.179,w+.178,CAP)
 box(x,h+.186,z,w+.253,.098,w+.253,"d2c7b5")
 var r=.384 if high else .296
 box(x,h+.281,z,r*2.25,.09,r*2.25,SLATE)
 box(x,h+.575,z,1.6*r,.53,1.6*r,"657479")
 for dx in [-r,r]:
  for dz in [-r,r]:
   box(x+dx,h+.58,z+dz,.048,.6,.048,"293335")
   beam(Vector3(x+dx,h+.858,z+dz),Vector3(x+dx,h+.858,z-dz),.039,SLATE)
   beam(Vector3(x+dx,h+.858,z+dz),Vector3(x-dx,h+.858,z+dz),.039,SLATE)
   beam(Vector3(x+dx,h+.858,z+dz),Vector3(x,h+1.008,z),.046,SLATE)
 box(x,h+.883,z,r*2.22,.066,r*2.22,SLATE)
func roof(x,z,along):
 var u=Vector3.RIGHT if along else Vector3.BACK
 var outward=Vector3.BACK*signf(z) if along else Vector3.RIGHT*signf(x-signf(x)*15.6)
 var base=Vector3(x,5.919,z)
 var ridge=base-outward*.39+Vector3.UP*.548
 var lip=base+outward*1.118
 beam(lip-u*1.74,lip+u*1.74,.157,CAP)
 beam(ridge-u*1.73,ridge+u*1.73,.137,"3a5559")
 for j in 23:
  var q=u*((j-11)*.147)
  beam(lip+q+Vector3.UP*.09,ridge+q,.154,"4a6268" if j%2 else "526e73")
  beam(lip+q+Vector3.UP*.173,ridge+q+Vector3.UP*.075,.054,"789093")
func arch(side):
 var c=side*15.60
 for face in [-1.,1.]:
  var z=face*2.09
  for dx in [-2.13,2.13]:pillar(c+dx,z,true)
  box(c,5.19,z,3.31,1.531,.872,"dfd0b8",2.)
  box(c,4.54,z,3.44,.17,.94,CAP)
  box(c,5.28,z+face*.477,3.285,.574,.121,"842d27")
  for h in [4.953,5.61]:box(c,h,z+face*.491,3.286,.076,.166,"aa8a68")
  for j in range(-4,5):box(c+j*.338,5.766,z+face*.499,.176,.203,.274,"a6977e")
  roof(c,z,true)
  var side_entry=side*19.684
  pillar(side*21.62,z,false)
  box(side_entry,3.126,z,3.154,.406,.53,STONE,2.)
  for i in range(-3,4):box(side_entry+i*.472,3.584,z,.145,.557,.541,STONE)
  box(side_entry,3.942,z,3.23,.235,.631,CAP)
 for dx in [-2.13,2.13]:
  box(c+dx,5.20,0,.932,1.52,3.328,STONE,2.)
  roof(c+dx,0,false)
 for j in [-1.,1.]:
  beam(Vector3(c+j*1.54,6.29,-1.61),Vector3(c-j*1.54,6.29,1.61),.09,SLATE)
 for j in range(-11,12):
  var t=j/11.
  var h=2.373-.36*t*t
  box(c+t*1.51,h*.5,.01,.033,h,.05,"34434a")
  if j<11:
   var v=t+1./11.
   beam(Vector3(c+t*1.51,h,0.),Vector3(c+v*1.51,2.373-.36*v*v,0.),.052,SLATE)
 for h in [.15,.85,1.04]:box(c,h,0,3.19,.067,.063,SLATE)
 box(side*19.68,.931,0,2.79,1.862,.084,"43555a")
 for k in [-1.,0.,1.]:box(side*19.68+k*1.33,1.,0.,.077,2.01,.148,SLATE)
func room(side):
 var x=side*25.02
 box(x,1.817,0.,6.312,3.635,4.82,WALL,1.)
 box(x,.176,0.,6.425,.38,4.947,FOOT)
 box(x,3.63,0.,6.476,.211,5.05,CAP)
 box(x,3.79,0.,6.17,.164,4.81,"846f61")
 for face in [-1.,1.]:
  var z=face*2.435
  box(x,1.965,z,4.3,1.673,.076,"37545c")
  for k in range(-2,3):box(x+k*1.037,1.96,z+face*.047,.068,1.733,.097,"adafa4")
  for h in [1.104,2.419,2.809]:box(x,h,z+face*.043,4.321,.076,.121,STONE)
  box(x,1.032,z,4.491,.119,.382,CAP)
  box(x,2.95,z,4.642,.132,.64,SILL)
  box(x,3.37,z,6.335,.072,.149,"d1c09f")
func folding():
 rail=Node3D.new()
 rail.name="Retractable"
 root.add_child(rail)
 rail.position=Vector3(-HALF-.18,.136,.12)
 var span=HALF+2.88 # Leave the pickup side clear of the courier and rack.
 var pitch=span/52.
 for i in 53:
  var x=i*pitch
  box(x,.694,0.,.057,1.297,.077,"a3a8a7")
  if i<52:
   for j in [-1.,1.]:
    beam(Vector3(x,.79+.417*j,.061*j),Vector3(x+pitch,.79-.417*j,.061*j),.045,"bac2c2")
  if i%4==0:
   box(x,.154,0.,.16,.116,.425,SLATE)
   for j in [-1.,1.]:box(x,.082,j*.165,.181,.157,.094,FOOT)
   box(x,1.385,0.,.104,.077,.144,"e49445")
 for y in [.244,1.264,1.347]:box(span*.5,y,0,span,.059,.097,"bfc4bf")
 box(span,.773,0,.386,1.422,.486,"6c787a")
 for side in [-1.,1.]:box(span,.859,side*.247,.31,.51,.015,"a83932")
 b.fence.flush(rail,masonry,b.fence.material)
 masonry.clear()
func build_south():
 root=Node3D.new()
 root.name="South17"
 root.position=b.xyz(origin)
 b.campus.add_child(root)
 for side in [-1.,1.]:
  arch(side)
  room(side)
 b.fence.flush(root,masonry,b.fence.material)
 masonry.clear()
 folding()
 game=b.campus
 b=null
 game.get_tree().process_frame.connect(animate)
func animate():
 var g=game
 if not is_instance_valid(g) or not is_instance_valid(rail):return
 var walking=Vector2(g.player.x,g.player.y)
 var pos=g.patrol.pos if g.patrol.active else walking
 var q=(pos-origin).abs()
 var open=q.y<14. and q.x<18.5
 gate_width=move_toward(gate_width,0. if open else 1.,g.get_process_delta_time()*1.38)
 if q.y<3.6 and q.x<14.:gate_width=0.
 rail.visible=gate_width>.006
 rail.scale.x=maxf(.005,gate_width)
