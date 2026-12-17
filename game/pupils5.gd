extends Node3D
# Recycle a small pool of seated readers in the classroom nearest the player.
var g
var seats
var pool=[]
var current=-1
var lastgen=-1
var chair_keys=[]
var seat0=Vector3.ZERO
func setup(main):
 g=main
 seats=JSON.parse_string(FileAccess.get_file_as_string("res://desks5.json"))
 for i in 8:
  var pupil=g.crowd.seated_reader(self,Vector3.ZERO,PI*.5,i)
  pupil.scale.y=1.
  pool.append(pupil)
 visible=false
func follow5():
 if g.zone>=0 or g.fly or not g.crowd.enabled:
  visible=false
  lastgen=-1
  return
 var rid=g.inside
 if rid<0:
  for wing in g.wings:
   var y=g.player.y-wing[2]
   if y<8.5 or y>13.0:continue
   var j=floori((g.player.x-wing[1])/10.)
   if j>=0 and j<int(wing[3]):
    rid=int(wing[4])+int(wing[3])*g.floor_index(g.player.z)+j
    break
 visible=rid>=0
 if not visible:return
 var key=g.player if g.sitting else Vector3.ZERO
 if rid==current and g.crowd.generation==lastgen and key==seat0:return
 current=rid
 lastgen=g.crowd.generation
 seat0=key
 chair_keys.clear()
 var room=g.rooms[rid]
 var group=seats.groups[int(seats.rooms[rid])]
 var n=5+posmod(current*3+lastgen,4)
 var first=posmod(current*7+lastgen*3,group.size())
 for i in group.size():
  var c=group[(i+first)%group.size()]
  var place=Vector3(room[1]+2.665+.982*c[0]+c[2]+.019,room[2]+g.SEAT_Y[int(c[1])],room[3])
  if g.sitting and g.player.distance_to(place)<.32:continue
  chair_keys.append(place)
  if chair_keys.size()>=n:break
 for i in pool.size():
  var actor=pool[posmod(i+rid+lastgen,8)]
  actor.visible=i<chair_keys.size()
  if actor.visible:actor.position=g.v3(chair_keys[i])+Vector3(-.032,0.,0.)
