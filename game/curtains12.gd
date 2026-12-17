extends RefCounted

# Reuse the six pleated panels and their 34 hooks from class6.py. Only this
# unbaked insert has a free UV2 channel. Other surfaces retain their lightmaps.
# Original bounds, pleat count and the two ends of the gathered panel.
const PANELS=[
 [.340,1.690,10,.340,.864],
 [2.915,3.277,4,2.938,3.277],
 [3.429,3.942,5,3.429,3.833],
 [5.995,6.545,5,6.143,6.545],
 [6.780,7.330,5,6.780,7.186],
 [9.180,9.748,5,9.328,9.748]
]
const MID=[1.772,4.996,8.220]
const PARAM=&"drawn12"
const SECONDS=.88
var counts=[0,0,0,0,0,0]
var shells={}
var layers=[]
var level=PackedFloat32Array()
var target=PackedFloat32Array()
var moving={}
var portable=[]
var desk_room=-1
var desk_shade=0.
var desk7_tints=[]

func encode(ar):
 var points:PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
 var uv:PackedVector2Array=ar[Mesh.ARRAY_TEX_UV]
 var ends=PackedVector2Array()
 ends.resize(points.size())
 for j in points.size():
  var p=points[j]
  if p.y<=.77 or p.y>=3.16 or p.z<=-.44 or p.z>=-.36 or absf(p.y-3.1425)<.0001:continue
  for i in PANELS.size():
   var a=PANELS[i]
   if p.x<a[0]-.01 or p.x>a[1]+.01:continue
   var t=(p.x-a[0])/(a[1]-a[0])
   var hook=absf(p.y-3.1095)<.0001 or absf(p.y-3.1585)<.0001
   var offset=0.
   if hook:
    # Slide rigid rings along the rod without stretching the ring itself.
    t=(floorf(t*a[2])+.25)/a[2]
    offset=p.x-lerpf(a[0],a[1],t)
   else:
    uv[j]=Vector2(t,(3.119-p.y)/2.313)
   var seam=MID[i/2]
   var left=i%2==0
   var opened=lerpf(a[3],a[4],t)+offset
   var closed=lerpf(a[3] if left else seam-.014,seam+.014 if left else a[4],t)+offset
   ends[j]=Vector2(-opened if hook else opened,closed)
   counts[i]+=1
   break
 for i in PANELS.size():
  assert(counts[i]==228*PANELS[i][2])
 ar[Mesh.ARRAY_TEX_UV]=uv
 ar[Mesh.ARRAY_TEX_UV2]=ends

func setup(g):
 level.resize(g.rooms.size())
 target.resize(g.rooms.size())
 for i in g.rooms.size():
  var insert=g.class6.get_child(i)
  layers.append([shells[insert.position],g.swap8._base[i],insert])
 shells.clear()
 for o in g.kit8.get_children():
  if o is MeshInstance3D:portable.append(o)
 var legacy=g.desk7.get_child(0).mesh
 for i in legacy.get_surface_count():
  var m=legacy.surface_get_material(i)
  desk7_tints.append([m,m.albedo_color])

func available(g):
 return g.mode=="walk" and g.inside>=0 and not g.fly and g.zone<0 and not g.wings4.active and not g.patrol.active and not g.party.active

func press(g,half):
 if not available(g):return
 var i=g.inside
 var to=.5 if half else (0. if target[i]>.5 else 1.)
 if target[i]==to:return
 target[i]=to
 moving[i]=[level[i],0.,maxf(.19,SECONDS*absf(to-level[i]))]
 g.play_sfx("slide")
 g.hud.queue_redraw()

func desk_light(amount):
 desk_shade=amount
 for piece in portable:piece.set_instance_shader_parameter(PARAM,amount)

func paint(i):
 for layer in layers[i]:layer.set_instance_shader_parameter(PARAM,level[i])
 if i==desk_room:desk_light(level[i])
 if i==5:
  for pair in desk7_tints:
   var c=pair[1]
   pair[0].albedo_color=Color(c.r,c.g,c.b,1.)*Color(1.-.27*level[i],1.-.245*level[i],1.-.21*level[i],1.)

func swap(room):
 var old=desk_room
 desk_room=room
 if old>=0 and level[old]>0.:paint(old)
 if room>=0 and level[room]>0.:paint(room)
 elif desk_shade!=0.:desk_light(0.)

func advance(dt):
 if moving.is_empty():return
 for i in moving.keys():
  var step=moving[i]
  step[1]+=dt
  if step[1]>=step[2]:
   level[i]=target[i]
   moving.erase(i)
  else:
   level[i]=lerpf(step[0],target[i],smoothstep(0.,step[2],step[1]))
  paint(i)

func hint(h,g):
 if not available(g):return
 var i=g.inside
 var y=157 if g.party.net.joined>0 else 110
 h.plate(Rect2(28,y,301,43),h.panel,8)
 # The opening in the little window follows the actual cloth.
 var x=43.
 h.draw_rect(Rect2(x,y+11,29,21),h.cream,false,1.5)
 h.draw_line(Vector2(x+14.5,y+11),Vector2(x+14.5,y+32),Color(h.cream,.55),1.)
 var w=2.+level[i]*12.
 for dx in [x+1,x+28-w]:h.draw_rect(Rect2(dx,y+12,w,19),h.cream)
 h.label("O   "+("拉开窗帘" if target[i]>.5 else "合上窗帘"),85,y+28,17,h.paper)
 h.label("Shift + O   半开",308,y+27,15,h.cream,1)
