extends RefCounted
const Cast=preload("res://cast9.gd")
# Replace only these bookmarks when the new rooms arrive. Coordinates in campus space.
const ROOMS={"study":0,"studio":6,"meal":7,"dorm":8}
var g
var root
var actors=[]
var costumes=preload("res://week/wardrobe.gd").new()
var props
var last=""
var base
var paper
var rim
var center
var kind=""
var room
var names=["gate","hill","studio","kitchen"]

var opened_here=[]
var saved_shade=0.
var chalk
func build(game,parent):
 g=game
 saved_shade=g.curtains.level[0]
 for id in [0,1]:
  if not g.opened.has(id):
   g.toggle_door(id)
   opened_here.append(id)
 root=Node3D.new()
 parent.add_child(root)
 last=""
 for i in 9:actors.append(costumes.create(g,root,i))
 chalk=Cast.shape(root,Vector3.ZERO,Vector3(.19,.044,.055),"fffde6")
 paper=Cast.shape(root,Vector3.ZERO,Vector3(.21,.009,.14),"fffbe8")
 rim=DirectionalLight3D.new()
 root.add_child(rim)
 rim.light_color=Color("ffe8cd")
 rim.light_energy=.49
 rim.light_specular=.35
 rim.rotation_degrees=Vector3(-40.,145.,0.)

func cleanup():
 g.curtains.level[0]=saved_shade
 g.curtains.paint(0)
 for id in opened_here:
  g.opened.erase(id)
  g.field6.swing(id,false)
 opened_here.clear()
 root.visible=false
 root.queue_free()
 actors.clear()
 last=""

func place(i,at,angle,mode,t):
 var a=actors[i]
 a.sk.show()
 a.sk.position=at
 a.sk.rotation=Vector3(0.,angle,0.)
 a.style=mode
 a.phase15=fposmod(t+(.13*i if mode==1 else 0.),1.)
 a.clock15=t
 a.model.set_instance_shader_parameter("seated16",1. if mode==3 else 0.)
 a.sk.set_bone_pose_scale(3,Vector3(.001,.001,.001) if mode==3 else Vector3.ONE)
 g.crowd._pose(a,0.,true)
 costumes.sync(a)
 return a

func select(s):
 if s.p==0:return "drill"
 if s.p==8:
  if s.t>=20. and s.t<23.:
   return {"trip1":"hill","trip2":"studio","trip3":"kitchen","gift":"meal","caught":"office","passed":"study","confiscated":"study","out":"drill","formation":"drill"}.get(s.echo,"gate")
  return "return"
 if s.mode in ["reason","review","radio"]:return "office"
 if s.mode=="yard" and s.walk:return "walk"
 if s.p==3:return "meal"
 if s.p==5:return "evening"
 if s.p==7:return "dorm"
 if s.mode in ["seat","sneak","late","door"]:return "study"
 return names[s.where]

func furnish():
 if is_instance_valid(props):
  props.hide()
  props.queue_free()
 props=Node3D.new()
 root.add_child(props)
 if kind=="studio":
  # Desk recorder with two spools, mic and red cue light.
  var p=base+Vector3(4.12,.80,-4.23)
  Cast.shape(props,p,Vector3(.17,.25,.45),"25423e")
  Cast.shape(props,p+Vector3(-.09,0.,0.),Vector3(.016,.18,.39),"dfdecb")
  for z in [-.106,.106]:
   var spool=Cast.shape(props,p+Vector3(-.11,0.,z),Vector3(.122,0.,.022),"3d5656",true)
   spool.rotation=Vector3(0.,0.,PI*.5)
   var hub=Cast.shape(props,p+Vector3(-.13,0.,z),Vector3(.044,0.,.022),"dedac3",true)
   hub.rotation=spool.rotation
  Cast.shape(props,p+Vector3(0.,.156,.0),Vector3(.028,.08,.028),"394748")
  Cast.shape(props,p+Vector3(0.,.229,0.),Vector3(.093,.115,.085),"343f3b")
  Cast.shape(props,p+Vector3(-.087,.116,.188),Vector3(.02,.023,.02),"b64c37")
 elif kind=="meal":
  for z in [-3.85,-4.6]:
   var p=base+Vector3(4.1,.79,z)
   Cast.shape(props,p,Vector3(.29,.026,.45),"a4b3ba")
   for col in range(3):
    var soup=Cast.shape(props,p+Vector3(0.,.04,.14*col-.14),Vector3(.12,0.,.054),["eed79e","608f3c","f2f0d9"][col],true)
    soup.rotation=Vector3.ZERO
 elif kind=="kitchen":
  var p=center+Vector3(.03,.66,.5)
  Cast.shape(props,p,Vector3(1.7,.06,.46),"a47853")
  for signum in [-1.,1.]:
   Cast.shape(props,p+Vector3(signum*.73,-.33,0),Vector3(.062,.66,.36),"754a33")
  for i in 8:
   var veg=Cast.shape(props,p+Vector3(-.58+.158*i,.07,.055*sin(i)),Vector3(.14,.10,.26),"678e3b" if i%3 else "96b94e")
   veg.rotation.y=.6*sin(i)
  props.rotation.y=1.18
  props.position=center-center.rotated(Vector3.UP,1.18)
 elif kind=="hill":
  var p=center+Vector3(.1,.81,.41)
  Cast.shape(props,p+Vector3(0.,-.052,0.),Vector3(.69,.072,.36),"874f39")
  for edge in [-.26,.26]:Cast.shape(props,p+Vector3(edge,-.452,0.),Vector3(.083,.77,.31),"714933")
  for i in 4:
   var book=Cast.shape(props,p+Vector3(0.,i*.035,0.),Vector3(.33,.032,.22),["5a826a","e6b560","ab5941","e2d3ab"][i])
   book.rotation.y=.1*sin(i)


func switch(s):
 kind=select(s)
 var pt=Vector3(-28.,-34.,.02)
 if kind=="walk":pt=Vector3(s.pos[0],s.pos[1],s.pos[2])
 elif kind in ROOMS:
  room=g.rooms[ROOMS[kind]]
  base=Vector3(room[1],room[3],-room[2])
  pt=Vector3(room[1]+7.6,room[2]+5.,room[3])
 elif kind=="hill":pt=Vector3(71,86,0)
 elif kind in ["gate","office"]:pt=Vector3(110.,62.99,0.)
 elif kind=="kitchen":pt=Vector3(334.6,64.1,0.)
 elif kind=="evening":pt=Vector3(-27.,-43.,0.)
 g.warp(pt,0.,0.)
 g.class5.hide()
 g.set_sun(2 if s.p in [5,6,7,8] else (1 if s.p==1 else 0))
 center=g.v3(g.player)
 if kind=="dorm":
  g.sun.light_energy=.024
  g.sky_env.ambient_light_energy=.045
  g.sky_env.background_energy_multiplier=.12
  for lamp in g.room_light:lamp.light_energy=.045
 furnish()
 g.sun.directional_shadow_max_distance=46.
 g.rig.fov=70. if kind=="walk" else 46.
 rim.light_energy=.24 if kind in ROOMS else .56
 if kind=="dorm":rim.light_energy=.03

func look(eye,target):
 g.rig.position=eye
 g.rig.look_at(target,Vector3.UP)

func sync(d):
 var s=d.s
 var loc=select(s)+str(s.p)
 if loc!=last:
  last=loc
  switch(s)
 var talking=s.notice.get_slice("　",0) if s.ttl>0. and s.notice.contains("　") else ""
 for a in actors:
  a.sk.hide()
  a.speaking=talking==a.who
 chalk.hide()
 paper.hide()
 var t=s.elapsed
 var c=center

 if kind=="walk":
  if s.pos[2]==0.:s.pos[2]=g.ground.height(s.pos[0],s.pos[1]) if s.pos[0]<90. or s.pos[0]>165. else 0.
  g.player=Vector3(s.pos[0],s.pos[1],s.pos[2])
  g.yaw=s.yaw
  g.pitch=s.pitch
  g.update_view()
  g.class5.hide()
  g.sun.directional_shadow_max_distance=65.
  if s.p in d.LESSON:
   var path=d.campus.guard(s)
   var at=path[0]
   var vec=path[1]
   place(1,g.v3(Vector3(at.x,at.y,g.ground.height(at.x,at.y) if at.y>65. else 0.)),atan2(-vec.x,vec.y),0,t/.78)
   if g.inside==0 or g.player.distance_to(Vector3(107.,63.,0.))<7.:
    place(6,g.v3(Vector3(107.3,57.8,0.)),PI*.5 if d.board() else -PI*.5,1,t/4.)
    for j in 4:place(j+2,g.v3(Vector3(109.637+j*.982,53.+g.SEAT_Y[2+j%2],0.)),PI*.5,3,t/4.)
   for j in range(1,4):
    var p=d.campus.SPOTS[j]
    if d.campus.here(s).distance_to(p)<19.:
     var id=[0,5,4,8][j]
     if id==4 and (g.inside==0 or actors[id].sk.visible):continue
     var delta=d.campus.here(s)-p
     if delta.length()>.84:place(id,g.v3(Vector3(p.x,p.y,g.ground.height(p.x,p.y))),atan2(-delta.x,delta.y),1,t/4.)
  else:
   var p=d.campus.BREAKS[s.p]
   place(2 if s.p==5 else 3,g.v3(Vector3(p.x,p.y-.77,0.)),PI,1,t/4.)
 elif kind=="drill":
  var a=d.drill()
  var real=s.p==0
  var out=s.out>0. if real else s.echo=="out"
  var joker=[3,2,5,2,4,4,4,5,4,4,4,5][a[0]%12]
  var breath=sin(t*39.)*.009*s.breath
  var hero=place(0,c+Vector3(.13,breath,.72 if out else 0.),PI,5 if out else 1,t/2.6 if not out else (2.55-s.out)/2.55)
  hero.sk.rotation.z=-s.lean*.15 if not out else 0.
  var turn=0.
  if a[2]:turn=1.
  elif a[3]:turn=.39*sin((a[1]-4.25)*4.3)
  elif a[1]>a[5]-.34:turn=smoothstep(a[5]-.34,a[5],a[1])
  elif a[1]<.43:turn=1.-smoothstep(0.,.43,a[1])
  var teacher=place(7,c+Vector3(-1.61,0.,.54),-.3-turn*1.84,1,t/4.)
  if a[2]:Cast.wave(teacher,1.,.65,t)
  for i in range(2,6):
   var facing=i==joker
   var offset=Vector3([-1.04,-.44,.7,1.68][i-2],0.,-1.07)
   if facing:offset=Vector3(1.28,0.,.34)
   var clown=place(i,c+offset,PI+(.57 if facing else .12),5 if (facing and a[4]) or (out and not facing) else 1,t/2.6)
   if facing and a[4]:
    Cast.wave(clown,1. if i%2 else -1.,.86,t)
    clown.sk.rotation.z=.18*sin(t*6.)
  look(c+Vector3(.15*sin(t*.56),1.48,3.93),c+Vector3(.01,.65,0.))
 elif kind=="study":
  var board=d.board()
  var teacher=place(6,base+Vector3(1.24,0.,-5.41+.48*sin(t*.48)),PI*.5 if board else -PI*.5,1,t/4.)
  if board:Cast.wave(teacher,-1.,.85,t)
  var seats=[[4,3],[3,2],[3,4],[1,2],[2,4]]
  for j in seats.size():
   var i=[0,2,3,4,5][j]
   if i==0 and s.mode in ["sneak","door","late"]:continue
   var pos=base+Vector3(2.655+.982*seats[j][0],0.,-g.SEAT_Y[seats[j][1]])
   var pal=place(i,pos,PI*.5,3,t/4.)
   if pal.speaking:
    pal.sk.rotation.y+=.87+.09*sin(t*5.)
    Cast.bend(pal.sk,2,Cast.pivot(pal.sk,2,Vector3(0.,1.14,0.)),Quaternion(Vector3.UP,.77))
    Cast.wave(pal,-1.,.67,t)
   elif s.p==4 and s.low>0. and i in [0,2,3,4,5]:
    var amount=smoothstep(0.,.4,s.low)
    pal.sk.position.y-=.17*amount
    pal.sk.rotation.x=-.24*amount
  if s.p==2 and s.chair<40. and s.last_slot!=int(s.chair/8.):
   var x=clampf(1.+d.chalk()/2.4,0.,1.)
   if d.chalk()>-2.4:
    chalk.show()
    chalk.position=teacher.sk.position.lerp(actors[0].sk.position,x)+Vector3(.04,1.21+.73*sin(x*PI),0.)
    chalk.rotation.z=x*10.
    if x>.73:Cast.wave(actors[0],1.,.8,t)
  if s.p==6:
   g.curtains.level[0]=s.shade
   g.curtains.paint(0)
   rim.light_energy=.63-.55*s.shade
  if s.flight>0.:
   var x=1.-s.flight/.74
   paper.show()
   paper.position=actors[0].sk.position.lerp(actors[2 if s.direction==1 else 3].sk.position,x)+Vector3(-.38,1.16+.72*sin(x*PI),0.)
   paper.rotation=Vector3(.66,x*4.,.36*sin(x*PI))
  if s.mode in ["sneak","door","late"]:
   look(base+Vector3(8.94,2.22,-7.91),base+Vector3(1.1,1.02,-4.92))
  elif s.p==6:look(base+Vector3(8.95,2.13,-6.12),base+Vector3(4.34,1.15,-1.96))
  else:look(base+Vector3(8.90,2.35,-5.23),base+Vector3(2.25,.82,-5.12))
 elif kind in ["meal","studio","dorm"]:
  var left=base+Vector3(4.61,0.,-3.85)
  var right=base+Vector3(4.61,0.,-4.6)
  var pair=place(4 if kind=="studio" else 3,right,PI*.5-.18,3,t/4.)
  if not s.hiding:place(0,left,PI*.5+.13,3,t/4.)
  if d.patrol()>=0.:
   place(1,base+Vector3(5.48,0.,-6.3+d.patrol()*.17),PI,0,t/.78)
  if s.combo>0:Cast.wave(pair,1.,.55,t)
  if kind=="studio":look(base+Vector3(2.54,1.34,-4.96),base+Vector3(4.59,.85,-4.44))
  elif kind=="dorm":look(base+Vector3(2.76,1.24,-3.53),base+Vector3(4.56,.89,-4.24))
  else:look(base+Vector3(2.42,1.90,-4.48),base+Vector3(4.59,.81,-4.2))
 else:
  var office=kind=="office"
  var old=kind=="return"
  var side=1 if office else (4 if old else (8 if kind=="kitchen" else (5 if kind=="hill" else 2)))
  var friend=place(side,c+Vector3(.59,0.,-.06),PI-.59,5 if old and s.t>50. else 1,t/2.6)
  if not s.hiding:
   var hero=place(0,c+Vector3(-.51,0.,0.),PI+.5,1,t/4.)
   if s.combo>0 and not office:Cast.wave(hero,1.,.59,t)

  if old or kind=="hill":Cast.wave(friend,-1.,.59,t)
  var u=d.patrol()
  if u>=0.:
   var approach=clampf(1.-u/7.,0.,1.)
   place(1,c+Vector3(-1.31-approach*4.,0.,-.35),-PI*.5,0,t/.78)
  if kind in ["gate","office"]:
   for a in actors:
    if a.sk.visible:
     var v=a.sk.position-c
     a.sk.position=c+Vector3(v.z,v.y,-v.x)
     a.sk.rotation.y+=PI*.5
   look(c+Vector3(3.45,1.43,.25),c+Vector3(0.,.71,0.))
  else:
   var near=2.5 if old and s.t>=40. else 3.21
   if kind=="kitchen":
    for a in [actors[0],actors[8]]:
     a.sk.position=c+(a.sk.position-c).rotated(Vector3.UP,1.18)
     a.sk.rotation.y+=1.18
    look(c+Vector3(2.96,1.35,1.22),c+Vector3(0.,.77,0.))
   else:look(c+Vector3(.36*sin(.29*t),1.44,near),c+Vector3(.03,.72,0.))
