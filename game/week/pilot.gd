extends RefCounted
# Real-time and accelerated tests share the same human-paced input policy.
var elapsed=0.
var next=0.
var held=false
var axis=0.
var path=0
var reaction=0.
var count=0
var moves=[]
func decide(d,dt):
 elapsed+=dt
 var s=d.s
 if elapsed<next:return 0
 count+=1
 next=elapsed+.31+.16*absf(sin(count*1.37))
 held=false
 axis=0.
 if s.p==0:
  var a=d.drill()
  held=a[4] and s.breath<.89 and (path!=2 or s.t>15.)
  if absf(s.lean)>.31 and path!=2:axis=-signf(s.lean)
  return 0
 if s.mode in ["reason","review"]:
  if s.clock<2.:return 0
  next=elapsed+2.1
  return KEY_1 if s.mode=="reason" else KEY_1+s.parts.size()
 if s.mode=="door" and s.clock>2.:return KEY_1+int(path==4 or (path==1 and s.p==2))
 if s.mode=="late" and s.clock>2.:return KEY_1
 if s.mode=="sneak" and s.clock>1. and d.board():return KEY_SPACE
 if s.mode=="seat":
  if path==3 and s.chair>14. and not d.flag(d.key("early")):return KEY_E
  if s.chair<40. and s.p==2:return KEY_SPACE if absf(d.chalk())<.35 else 0
  if s.chair<40. and s.p==4:
   if s.row!=d.pen_row():return KEY_S
   held=d.board()
   return 0
  if s.chair<40. and s.p==6:
   if absf(d.target()-s.shade)>.085:axis=signf(d.target()-s.shade)
   return 0
  if s.chair<40. and s.last_pass<int(s.chair/10.) and s.chair>1. and (d.board() or path==2):
   next=elapsed+1.36
   return KEY_SPACE
  if s.chair>=40. and s.clock>46. and path==1 and s.p==4 and not d.flag(d.key("early")):return KEY_E
  if s.chair>=40. and s.clock>46. and int(s.t)%6==0:return KEY_D
  return 0
 if s.mode!="yard" or s.travel>0.:return 0
 if s.walk and s.p not in d.LESSON and s.t>3.:return KEY_1
 if s.p in d.LESSON and s.walk:
  if path==2 and s.p in [1,2] and not d.flag(d.key("caught")+str(int((s.t-1)/17.))) and s.protected_until==0.:return 0
  if path in [5,6,7] and s.p==1 and not d.flag("hid"):
   # Unit fixture moves along the corridor to the west side of a pillar.
   s.pos[0]=maxf(99.03,s.pos[0]-1.)
   if s.pos[0]<99.1:s.pos[1]=maxf(61.3,s.pos[1]-.65)
   return 0
 if s.t<3.1:return 0
 if not s.debts.is_empty() and s.t>=8. and s.p not in d.LESSON:
  next=elapsed+4.
  return KEY_N
 if s.p in d.LESSON:
  var place=0
  if path==1:
   if s.p in [1,2] and s.t<21.:return 0
   if s.p==4 and d.flag(d.key("early")):place=3
   if s.p==6:place=2
  if path==2:place=[0,1,2,0,3,0,0][s.p]
  if path==3 and d.flag(d.key("early")):place=2
  if path==4 and s.t<24.:return 0
  if path in [5,6,7]:place=path-4
  if path==8:return 0
  if s.where!=place:return KEY_1+place
  if not place:return KEY_F
 var id=d.activity()
 if d.flag("trip"+id):return 0
 if s.ttl>0.:return 0
 next=elapsed+2.3+.67*sin(count)
 if s.combo==0:return KEY_A if path!=1 else KEY_D
 return KEY_A if d.words.visits[id].pattern[s.combo-1]==1 else KEY_D
