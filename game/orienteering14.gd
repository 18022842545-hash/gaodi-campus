extends RefCounted
const Race=preload("res://race14.gd")
var solo=Race.new()
var g
var entered=false
var last_target=-1

func session():
 return g.party.net.race if g.party.net.joined else solo

func number():
 return maxi(1,g.party.net.joined)

func running():
 return session().progress.has(number())

func frozen():
 var r=session()
 return running() and (r.state!=Race.RUN or r.clock_ms<0 or r.times.has(number()))

func action(cmd,route=PackedByteArray()):
 if g.party.net.joined:
  g.party.net.race_action(cmd,route)
 else:
  solo.act(1,cmd,route,Time.get_ticks_msec())
  step()

func press(shift):
 if g.party.net.alive() and not g.party.net.joined:
  g.notify("请稍等，房间正在连接")
  return
 var r=session()
 var id=number()
 if r.state==Race.IDLE:
  if id!=1:
   g.notify("等 01 号按 F4 发起定向赛，再按 F4 加入")
   return
  if shift:
   g.mods.choice=(g.mods.choice+1)%g.mods.courses.size()
   g.notify("下条路线    "+g.mods.courses[g.mods.choice].title+"    /    F4 发起")
   return
  action(Race.OPEN,g.mods.courses[g.mods.choice].route)
 elif r.state==Race.WAIT and not running():
  action(Race.JOIN)
 elif id==1 and r.state==Race.WAIT and not shift:
  action(Race.START)
 elif running():
  action(Race.LEAVE)
 else:
  g.notify("本局已开始，等 01 号发起下一场")

func step():
 var r=session()
 var id=number()
 if r==solo:
  r.step(Time.get_ticks_msec())
  if entered:r.observe(1,{"pos":g.player,"zone":g.zone,"state":int(g.fly or g.sitting)})
 elif solo.state!=Race.IDLE:
  solo.reset()
 if not r.progress.has(id):
  if entered:
   entered=false
   last_target=-1
   g.hint_time=6.
   g.notify("已返回校园")
  return
 if not entered:
  entered=true
  g.story9.clean()
  var start=Race.POINTS[r.track[0]]
  var d=Race.POINTS[r.track[1]]-start
  g.warp(Vector3(start.x,start.y,0.),rad_to_deg(atan2(d.x,d.y)),0.)
  g.hint_time=0.
  last_target=1
 if last_target!=r.progress[id]:
  last_target=r.progress[id]
  g.play_sfx("step")

func timer(ms):
 return "%02d:%02d.%01d"%[floori(ms/60000.),floori(ms/1000.)%60,floori(ms/100.)%10]

func draw(h):
 var r=session()
 var id=number()
 var cx=h.size.x*.5
 var cy=h.size.y*.5
 var gold=Color("ffda86")
 var mint=Color("9de8d0")
 if r.state==Race.IDLE:return false
 if not running():
  if r.state==Race.WAIT:
   h.plate(Rect2(cx-219,99,438,42),h.panel,21)
   h.label("校园定向赛   /   "+Race.LABELS[r.track[0]]+"集合    ·    F4 报名",cx,127,18,gold,.5)
  return false
 var n=r.progress[id]
 var result=r.times.has(id) or r.state==Race.DONE
 var next=r.track[mini(n,r.track.size()-1)]
 var delta=Race.POINTS[next]-Vector2(g.player.x,g.player.y)
 var left=roundi(delta.length())
 var waiting=r.state==Race.WAIT
 var title="校园定向   /   "+g.mods.title_for(r.track)
 h.plate(Rect2(cx-244,30,488,100),h.panel,10)
 h.label(title,cx-222,60,18,mint)
 h.label(("集合  %d 人"%r.progress.size()) if waiting else timer(maxi(0,r.times.get(id,r.clock_ms))),cx+222,60,18,gold,1.)
 var main="第 %02d 站    %s     ·    %d 米"%[n,Race.LABELS[next],left]
 if waiting:main=Race.LABELS[r.track[0]]+"   →   "+Race.LABELS[r.track[-1]]+"     /    %d 站"%(r.track.size()-1)
 if result:main=("冲线！  第 %d 名"%(r.order.find(id)+1)) if r.times.has(id) else "时间到"
 h.label(main,cx,103,24,h.paper,.5,true)
 for i in range(1,r.track.size()):
  var w=440./(r.track.size()-1)
  h.draw_rect(Rect2(cx-220+w*(i-1),117,w-4,4),mint if i<n else Color("476663"))
 if waiting or (not result and r.clock_ms<0):
  var txt="等 01 号开始" if id!=1 else "等同学报名，按 F4 开始" if g.party.net.joined else "按 F4 开始计时"
  if not waiting:txt=str(ceili(-r.clock_ms/1000.))
  h.plate(Rect2(cx-182,cy-40,364,80),h.panel,12)
  h.label(txt,cx,cy+(9 if waiting else 18),24 if waiting else 52,gold,.5)
 elif not result:
  # Viewer-relative navigation works even when the checkpoint is behind the player.
  var angle=atan2(delta.x,delta.y)-g.yaw
  var ahead=Vector2(sin(angle),-cos(angle))
  var o=Vector2(cx,194)
  h.draw_circle(o,33,h.panel)
  var side=ahead.orthogonal()
  h.draw_colored_polygon(PackedVector2Array([o+ahead*23,o-ahead*15+side*14,o-ahead*8,o-ahead*15-side*14]),gold)
  var pt=Race.POINTS[next]
  var world=g.v3(Vector3(pt.x,pt.y,g.ground.height(pt.x,pt.y)+1.8))
  if not g.rig.is_position_behind(world):
   var screen=g.rig.unproject_position(world)
   if screen.x>20 and screen.x<h.size.x-20 and screen.y>246 and screen.y<h.size.y-100:
    h.draw_circle(screen,15,h.panel)
    h.draw_arc(screen,11,0.,TAU,32,gold,3.,true)
    h.draw_circle(screen,3,gold)
 if r.progress.size()>1 or result:
  var x=h.size.x-264
  h.plate(Rect2(x,160,236,54+32*r.progress.size()),h.panel,9)
  h.label("同场    /    %d 人"%r.progress.size(),x+17,191,17,mint)
  var ids=r.order.duplicate()
  for who in r.progress:
   if not ids.has(who):ids.append(who)
  for j in ids.size():
   var who=ids[j]
   var row=225+j*32
   h.label("%02d 号"%who+("  ·  我" if id==who else ""),x+17,row,17,gold if who==id else h.paper)
   var status="%d / %d 站"%[r.progress[who]-1,r.track.size()-1]
   if r.times.has(who):status="#%d  "%(j+1)+timer(r.times[who])
   h.label(status,x+219,row,16,h.paper,1.)
 var hint="Shift  加速      ·      跑进金色标记 4 米内      ·      F4  "+("结束全场" if id==1 else "退出")
 if waiting:hint="其他同学按 F4 报名       /       Shift + F4  取消" if id==1 else "已报名    /    F4  退出"
 if result:hint="F4  结束全场并返回校园" if id==1 else "F4  离开比赛"
 h.plate(Rect2(cx-264,h.size.y-90,528,50),h.panel,24)
 h.label(hint,cx,h.size.y-58,18,h.paper,.5)
 return true
