extends RefCounted
# Local +Z faces the campus. Both the trim of existing wall faces and the gate kit
# use the same boundary tangent. Keep the original walkable perimeter closed.
const P=preload("res://cast9.gd")
var data=JSON.parse_string(FileAccess.get_file_as_string("res://routes11.json"))
var exclusions=[]
var boxes=[]
var campus
var south=preload("res://south17.gd").new()
var fence=preload("res://fence17.gd").new()
static func v(pair):
 return Vector2(pair[0],pair[1])
static func xyz(p,y=0.):
 return Vector3(p.x,y,-p.y)
static func axis(n):
 return Vector2(n.y,-n.x)
func prepare(raw):
 south.plan(self,raw)
 fence.prepare(raw,data.spots)
 for s in data.spots:
  var n=v(s.n)
  var b=v(s.base)
  exclusions.append([b,13. if s.gate else 9.])
  if s.id=="3":
   exclusions.append([b-axis(n)*12.+n*6.,10.5])
   for x in [-4.41,-7.03]:
    boxes.append([b+axis(n)*x-n*1.52,Vector2(.46,.46)])
  if s.cut>0:boxes.append([b-axis(n)*(9.12 if s.id=="3" else 6.3)-n*1.75,Vector2(1.61,1.61)])
 var tower=v(data.tower)
 exclusions.append([tower,10.])
 exclusions.append([tower+Vector2(-6,13),9.])
 var stop=v(data.spots[8].bay).y+.08
 var low=tower.y-4.21
 boxes.append([Vector2(tower.x,(stop+low)*.5),Vector2(4.19,(stop-low)*.5)])
 # Suppress the matching tiny trunk colliders alongside the vegetation.
 raw.obstacles=raw.obstacles.filter(func(r):return not (r[2]==r[3] and r[2]<.81 and clear_plant(r[0],r[1])))
func clear_plant(x,y):
 for spot in exclusions:
  if Vector2(x,y).distance_squared_to(spot[0])<spot[1]*spot[1]:return true
 return false
func solid(p):
 if fence.blocked(p):return true
 for pair in boxes:
  var q=(p-pair[0]).abs()
  if q.x<pair[1].x and q.y<pair[1].y:return true
 return false
func block(root,at,size,col):
 return P.shape(root,at,size,col)
func rod(root,a,b,w,col):
 var span=b-a
 var ob=block(root,(a+b)*.5,Vector3(w,span.length(),w),col)
 ob.quaternion=Quaternion(Vector3.UP,span.normalized())
 return ob
func merge(root,limit):
 var groups={}
 for item in root.get_children():
  if not item is MeshInstance3D:continue
  var shade=item.material_override.albedo_color
  if not groups.has(shade):groups[shade]=[SurfaceTool.new(),item.material_override]
  groups[shade][0].append_from(item.mesh,0,item.transform)
  item.free()
 for entry in groups.values():
  var ob=MeshInstance3D.new()
  ob.mesh=entry[0].commit()
  ob.material_override=entry[1]
  ob.visibility_range_end=limit
  root.add_child(ob)
func install(g):
 campus=g
 # Road supplied by ground19.
 fence.build(g)
 south.build_south()
 for s in data.spots:
  if s.cut>0:preload("res://gate17.gd").new().build(self,s)
 pylon()
func pylon():
 var root=Node3D.new()
 campus.add_child(root)
 root.position=xyz(v(data.tower))
 root.name="CourtTower17"
 var steel="a0a8ac"
 var brace="8b959b"
 var foot="b1aba0"
 var wall=v(data.spots[8].bay).y-v(data.tower).y-.023
 var z0=-wall+.18
 # Rectangular footing and three-sided fence end against the campus boundary.
 block(root,Vector3(0,.069,(z0+3.85)*.5),Vector3(7.72,.182,3.85-z0),foot)
 block(root,Vector3(4.86,.021,1.76),Vector3(1.96,.03,5.7),"9c5044")
 var levels=[[.61,3.1],[3.55,2.69],[6.7,2.23],[9.78,1.82],[12.7,1.47],[15.52,1.19],[18.1,.98],[20.42,.81],[22.65,.71],[24.82,.69]]
 var corners=[Vector3(-1,0,-1),Vector3(1,0,-1),Vector3(1,0,1),Vector3(-1,0,1)]
 for j in 4:
  var u=corners[j]
  var w=corners[(j+1)%4]
  block(root,u*3.1+Vector3.UP*.38,Vector3(1.05,.512,1.05),foot)
  block(root,u*3.1+Vector3.UP*.665,Vector3(.69,.081,.69),"62696b")
  for i in range(levels.size()-1):
   var l=levels[i]
   var h=levels[i+1]
   var bl=u*l[1]+Vector3.UP*l[0]
   var br=w*l[1]+Vector3.UP*l[0]
   var tl=u*h[1]+Vector3.UP*h[0]
   var tr=w*h[1]+Vector3.UP*h[0]
   rod(root,bl,tl,.179 if i<4 else .129,steel)
   rod(root,tl,tr,.109,steel)
   rod(root,bl,tr,.075,brace)
   rod(root,br,tl,.075,steel)
   if i<5:
    var half=(bl+tr)*.5
    rod(root,half,(bl+br)*.5,.061,brace)
    rod(root,bl.lerp(tl,.49),br.lerp(tr,.49),.059,steel)
  var c=Vector3(u.x*3.81,.16,z0 if u.z<0. else 3.81)
  var end=Vector3(w.x*3.81,.16,z0 if w.z<0. else 3.81)
  if j==0:continue
  for k in range(13):
   var point=c.lerp(end,k/12.)
   block(root,point+Vector3.UP*.52,Vector3(.065,1.04,.065),"60696c")
  for y in [.12,.55,1.04]:rod(root,c+Vector3.UP*y,end+Vector3.UP*y,.068,"767f82")
 block(root,Vector3(0,24.9,0),Vector3(1.96,.18,1.96),"abb3b5")
 for k in 4:
  var u=corners[k]*.902+Vector3.UP*25.
  var w=corners[(k+1)%4]*.902+Vector3.UP*25.
  rod(root,u,u+Vector3.UP*.49,.056,steel)
  rod(root,u+Vector3.UP*.49,w+Vector3.UP*.49,.052,steel)
 # The short utility crosspieces belong to the outside poles, not the tower.
 for x in [-2.7,1.83,3.68]:
  var z=-wall-(1.76 if x<0. else 2.4)
  var h=9.83 if x<0. else 8.08
  block(root,Vector3(x,h*.5,z),Vector3(.153,h,.153),"9c9d96")
  for level in [h-.33,h-1.18]:
   block(root,Vector3(x,level,z),Vector3(.11,.109,2.43),"6b7476")
   for r in [-1.,-.36,.36,1.]:block(root,Vector3(x,level+.14,z+r),Vector3(.112,.223,.112),"58625f")
 block(root,Vector3(0,.84,-wall-1.89),Vector3(1.93,1.68,1.21),"d9d8ce")
 block(root,Vector3(0,1.71,-wall-1.89),Vector3(2.03,.11,1.35),"f0eee4")
 for k in 5:block(root,Vector3(.0,1.19+.06*k,-wall-1.272),Vector3(1.47,.026,.032),"777d7d")
 merge(root,590.)
