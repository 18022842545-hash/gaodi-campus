extends RefCounted
const SPOTS=[Vector2(107.05,63),Vector2(71,86),Vector2(117.4,63),Vector2(338,65)]
const BREAKS={3:Vector2(112,63),5:Vector2(96,62.8),7:Vector2(102,63)}
var blocks=[]
func _init():
 for x in [90.18,93.37,96.56,99.75]:
  for y in [61.42,53.235]:blocks.append(Rect2(x-.26,y-.26,.52,.52))
 for x in [90.14,99.75]:blocks.append(Rect2(x-.18,54.45,.36,5.52))
 blocks.append(Rect2(105.9,52.9,50.2,8.76))
func terrain(raw):
 for o in raw.obstacles:
  if absf(o[1]-68)<28 and o[0]>75 and o[0]<162:
   blocks.append(Rect2(o[0]-o[2],o[1]-o[3],o[2]*2,o[3]*2))
 for j in 16:blocks.append(Rect2(105.98+3.224*j,63.79,.36,.36))
func init(s):
 s.walk=s.p>0 and s.p<8
 if not s.get("on_foot",false):
  s.pos=[107.05,63.,0.]
  s.yaw=PI
  s.pitch=-.1
 s.seen=0.
 s.range=99.
 s.shelter=false
 s.protected_until=0.
 s.row=0
 s.low=0.
 s.shade=.5
 s.stable=0.
 s.last_slot=-1
 s.challenge=0
func here(s):return Vector2(s.pos[0],s.pos[1])
func site(s):
 if s.pos[2]>1. and here(s).distance_to(SPOTS[1])>4.:return -1
 var a=here(s)
 if s.p in BREAKS:return 0 if a.distance_to(BREAKS[s.p])<2.2 else -1
 if a.x>106.3 and a.x<115.6 and a.y>53.4 and a.y<61.2:return 0
 for j in 4:
  if a.distance_to(SPOTS[j])<([1.65,3.6,1.9,3.8][j]):return j
 return -1
func guard(s):
 var id=int(s.seed)+s.p*113
 var first=146.+float(id%7)
 var y=62.45+float(id%4)*.21
 var dist=s.t*(1.52+.055*(id%5))
 var x=94.5+float(id%2)*3.15
 var leg=first-x
 var turn=5.+float(id%3)
 if id%2==1 and dist>=leg:
  var prev=Vector2(x,y)
  dist-=leg
  for dest in [Vector2(89.,y),Vector2(89.,83.4),Vector2(119.,83.4),Vector2(89.,83.4),Vector2(89.,y),Vector2(first,y)]:
   var length=prev.distance_to(dest)
   if dist<length:
    var dir=prev.direction_to(dest)
    return [prev+dist*dir,dir]
   dist-=length
   prev=dest
  return [prev,Vector2.LEFT]
 var u=fposmod(dist,2.*(leg+turn))
 if u<leg:return [Vector2(first-u,y),Vector2.LEFT]
 if u<leg+turn:return [Vector2(x,y-(u-leg)),Vector2.DOWN*-1.]
 if u<leg+2.*turn:return [Vector2(x,y-turn+(u-leg-turn)),Vector2.DOWN]
 return [Vector2(x+u-leg-2.*turn,y),Vector2.RIGHT]
func covered(a,b):
 if a.x>100. and b.x>100. and minf(a.y,b.y)<64.2 and maxf(a.y,b.y)>64.2:return true
 var delta=b-a
 var perp=delta.orthogonal()
 var mid=(a+b)*.5
 for rect in blocks:
  var off=(rect.get_center()-mid)
  var half=rect.size*.5
  if absf(off.x)>half.x+absf(delta.x)*.5 or absf(off.y)>half.y+absf(delta.y)*.5:continue
  if absf(off.dot(perp))<=half.dot(perp.abs()):return true
 return false
func watch(d,dt):
 var s=d.s
 var route=guard(s)
 var v=here(s)-route[0]
 s.range=v.length() if s.walk and s.mode=="yard" and s.pos[2]<1. and s.travel<=0. else 99.
 var near=s.range<12.
 var looking=near and (v.normalized().dot(route[1])>.41 or s.range<1.55) and s.t>s.protected_until
 s.shelter=near and covered(route[0],here(s))
 s.hiding=s.shelter and looking
 if s.hiding:d.note("hid")
 if near and int(s.t*2.5)!=int((s.t-dt)*2.5):d.sounds.append("keys" if s.range<11.9 and int(s.t*2.5)%3==0 else "step")
 if looking and not s.shelter:s.seen+=dt
 else:s.seen=0.
 if s.seen>1.45:
  s.seen=0.
  s.protected_until=d.LENGTH[s.p]
  s.range=99.
  d.catch()
