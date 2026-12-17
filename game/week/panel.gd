extends RefCounted
const INK=Color("1c2740")
const SUB=Color("1c2740ba")
const LINE=Color("1c27403f")
const CLAY=Color("b3243f")
const SEA=Color("1c2740")
const WHITE=Color("ffffffeb")
const TITLES=["军训","早读","上午课","午饭","下午课","傍晚","晚修","熄灯","十年后"]
const PLACES=["博学书院","书山亭子","广播站","抱朴园后门"]
const PERIOD=["九月一日","06:40","08:00","12:00","14:30","17:50","19:00","22:30","校友日"]
var h
var d
var s
var w
func line(x,y,x2,y2,color=LINE,weight=1.):
 h.draw_line(Vector2(x,y),Vector2(x2,y2),color,weight,true)
func txt(text,x,y,n=19,color=INK,align=.5):
 h.label(text,x,y,n,color,align)
func sheet(x,y,width,height):
 h.plate(Rect2(x,y,width,height),WHITE,23)
func bar(x,y,width,fraction,color):
 line(x,y,x+width,y,LINE,4.)
 line(x,y,x+width*fraction,y,color,4.)
func status(label,color=SEA):
 if label!=last_time:
  last_time=label
  show_until=s.elapsed+2.2
 if s.elapsed>show_until and color!=CLAY:return
 var width=h.font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,18).x+40.
 sheet(1404-width,29,width,42)
 txt(label,1384,57,18,color,1.)
var speech=preload("res://week/balloon.gd").new()
var selected=0
var previous=""
var goal=0
var hits=[]
var shown_mode=""
var actions=[]
var used={}
var last_time=""
var show_until=0
func map_key(k):
 if s==null or shown_mode!=s.mode:return k
 if k==KEY_SPACE and speech.next():return 0
 if not actions.is_empty():
  if k in [KEY_UP,KEY_DOWN]:
   selected=posmod(selected+(1 if k==KEY_DOWN else -1),actions.size())
   return 0
  if k in [KEY_ENTER,KEY_KP_ENTER]:return actions[selected]
  if k>=KEY_1 and k<KEY_1+actions.size() and actions[0]!=KEY_A:return actions[k-KEY_1]
 used[k]=true
 return k
func pointer(e):
 if not h:return 0
 var sc=minf(h.size.x/1440.,h.size.y/810.)
 var pt=(e.position-h.size*.5)/sc+Vector2(720,405)
 var click=e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT
 for i in speech.buttons.size():
  if speech.buttons[i].has_point(pt):
   selected=i
   return actions[i] if click and i<actions.size() else 0
 if click and speech.more.has_point(pt):speech.next()
 for r in hits:
  if click and r[0].has_point(pt):return r[1]
 return 0
func strip(text,y,n=18):
 var wd=h.font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x+44.
 h.plate(Rect2(720-wd*.5,y,wd,46),Color("ffffffee"),23)
 txt(text,720,y+30,n,Color("1c2740"))
func footer(title,choices):
 var g=h.game
 var cast=g.week.view.actors
 var hero=cast[0]
 var voice={}
 var who=""
 var text=title
 var opts=[]
 actions=[]
 var linekey=s.mode+str(s.p)+str(s.where)+str(s.combo)
 shown_mode=s.mode
 var blocked=g.week.paused or s.mode=="done"
 if not blocked:
  if s.mode in ["reason","review","late","door"]:
   for i in choices.size():
    opts.append(choices[i].substr(4))
    actions.append(KEY_1+i if i<2 or s.mode!="door" else KEY_E)
   linekey+=str(s.get("parts",[]).size())
   choices=[]
  elif s.mode=="yard" and not s.walk and s.travel<=0. and s.combo==0:
   if not d.doneyard() and s.ttl<=0.:
    for i in 2:
     opts.append(choices[i].substr(4))
     actions.append(KEY_A if i==0 else KEY_D)
    choices=choices.slice(2)
  var speaker=title.get_slice("　",0) if title.contains("　") else ""
  var roles={"我":0,"严主任":1,"陈皮":2,"沙姜":3,"细蓉":4,"白榄":5,"梁老师":6,"教官":7,"阿珍":8,"男声":4,"老阿姨声":4,"老师":6}
  if speaker in roles:
   who=speaker
   voice=cast[roles[speaker]]
   text=title.substr(title.find("　")+1)
  elif speaker=="广播":
   who="细蓉 · 校广播站"
   text=title.substr(title.find("　")+1)
 if linekey!=previous:selected=0
 previous=linekey
 selected=clampi(selected,0,maxi(0,opts.size()-1))
 if who!="" or not opts.is_empty():
  speech.draw(h,who,text if who!="" else "",voice,hero,opts,selected,[],["A","D"] if not actions.is_empty() and actions[0]==KEY_A else [])
 else:
  speech.signature=""
  speech.pages=[]
  speech.more=Rect2()
 if who=="" and title!="" and (s.mode!="drill" or s.t<11. or s.ttl>0. or blocked):strip(title,669,18)
 if s.mode=="drill" and not blocked:
  if s.t<5. and s.t>=1.5:status("空格  笑出声")
  return
 if not choices.is_empty():
  var keys=[]
  for value in choices:
   var prefix=value.get_slice(" ",0)
   var code={"H":KEY_H,"F":KEY_F,"N":KEY_N,"空格":KEY_SPACE,"回车":KEY_ENTER,"A":KEY_A,"D":KEY_D,"E":KEY_E}.get(prefix,-1)
   if not blocked and used.has(code) and prefix=="空格" and s.mode=="seat" and s.p==1 and s.chair>=10.:continue
   keys.append(value)
  if not keys.is_empty():strip("     ".join(keys),739,17)
func corner():
 var left=ceili(d.LENGTH[s.p]-s.t)
 var label="笑场   "+TITLES[s.p]+" "+PERIOD[s.p]
 if s.p in d.LESSON and s.t<16. and not d.flag(d.key("sat")):label+="    还有 %d 秒迟到"%ceili(16.-s.t)
 elif left<=10:label+="    %d 秒"%left
 var width=h.font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,18).x+40.
 sheet(36,29,width,42)
 txt(label,56,57,18,INK,0)
func drill():
 var a=d.drill()
 if s.t>=5.:status("教官回头了" if a[2] else ("肩膀动了" if a[3] else ("鬼脸来了" if a[4] else "教官背身")),CLAY if a[2] or a[4] else SEA)
 sheet(373,732,694,48)
 txt("A  站姿  D",421,763,17)
 line(466,756,676,756,LINE,3.)
 line(519,756,623,756,SEA,5.)
 var x=571+s.lean*87.
 h.draw_circle(Vector2(x,756),9.,INK if absf(s.lean)<.85 else CLAY)
 txt("Shift",747,763,17)
 bar(790,756,240,s.breath,SEA if s.breath<.8 else CLAY)
 var line1=w.jokes[a[0]%12] if a[4] else "松开 Shift 喘口气，把圆点移回中间。"
 if a[2]:line1=w.turn
 if s.t<2.:line1="同学做鬼脸时，按住 Shift 憋笑。"
 if s.ttl>0.:line1=s.notice
 footer(line1,["A   向左","D   向右","Shift   憋笑","空格   笑出声"])
func study():
 var board=d.board()
 status("粉笔声  /  正在写板书" if board else "老师看着这边",SEA if board else CLAY)
 if s.mode=="seat" and s.chair<40. and s.p!=1:
  task()
  return
 if s.mode=="door":
  footer("迟到了，教室门还开着。",["1   喊报告","2   等老师转身","E   离开"])
 elif s.mode=="late":
  footer(s.notice if s.ttl>0. else w.late,numbered(w.excuses))
 elif s.mode=="sneak":
  footer(w.slip[0],["空格   趁板书进门","E   离开"])
 else:
  var msg="趁老师写板书，把纸条递给同学。"
  if s.last_pass==int(s.chair/10.):msg="等下一张纸条传过来。"
  if s.flight>0.:msg="纸条还在半路。"
  if s.chair<40.:
   if s.ttl<=0. and s.chair>4. and s.flight<=0.:msg="纸条 %d / 4     %s     %d 秒"%[1+int(s.chair/10.),"陈皮" if s.direction==1 else "沙姜",10-int(s.chair)%10]
   footer(s.notice if s.ttl>0. else msg,["A   陈皮","D   沙姜","空格   递纸条","E   后门早退"])
  else:
   var keys=["A   画同桌","D   画老师"]
   msg="笔记的背页要不要画点什么？"
   if s.finished_art:
    keys=[]
    msg=w.sketch[d.LESSON.find(s.p)][s.subject-1]
   elif s.subject:
    keys=["A   落笔","D   遮住"]
    msg="趁老师背身画%s    ·    %d / 4"%[w.doodle[s.sketch],s.sketch+1]
    if s.t<s.delay:msg="墨迹还没干。"
   keys.append_array(["E   后门早退","回车   听到下课"])
   footer(s.notice if s.ttl>0. else msg,keys)
func task():
 var msg=""
 var controls=[]
 var n=int(s.chair/8.)
 var done=n==s.last_slot
 if s.p==2:
  var x=d.chalk()
  msg="粉笔飞到手边时按空格，别让它砸醒陈皮。"
  controls=["空格   接粉笔"]
  if x>=-2.4 and not done:
   sheet(531,592,378,48)
   line(563,616,877,616,LINE,4.)
   line(762,616,857,616,SEA,5.)
   h.draw_circle(Vector2(809.+x*100.,616),9.,CLAY)
   if absf(x)<.48:msg="接住！"
  if done:msg="梁老师又拿起了一支粉笔。"
 elif s.p==4:
  msg="第 %d 排有笔反光，等老师转身再一起低头。"%(d.pen_row()+1)
  controls=["W / S   选排","Shift   按住低头"]
  sheet(515,590,410,52)
  for i in 3:
   if i==s.row:h.plate(Rect2(525+i*135,597,120,38),INK,19)
   txt("第 %d 排"%(i+1),585+135*i,622,18,Color.WHITE if i==s.row else INK)
  if s.last_slot==int(s.chair/10.):msg="等下一排的动静。"
 elif s.p==6:
  msg="窗边嫌太亮，门口嫌太暗，把窗帘拉到短线里。"
  controls=["A   拉开","D   合上"]
  sheet(506,590,428,50)
  line(531,615,909,615,LINE,4.)
  var x=531+d.target()*378.
  line(x-34.,615,x+34.,615,SEA,6.)
  h.draw_circle(Vector2(531+s.shade*378.,615),9.,CLAY)
  if done:msg="最后一排终于看清了投影。"
 controls.append("E   后门早退")
 footer(s.notice if s.ttl>0. else msg,controls)
func numbered(arr):
 var keys=[]
 for i in arr.size():keys.append(str(i+1)+"   "+arr[i])
 return keys
func trouble():
 if s.mode=="reason":
  status("严主任  /  巡楼",CLAY)
  footer(w.reason if s.clock<2.3 else w.question,numbered(w.excuses))
 elif s.mode=="review":
  status("检讨  /  第 %d 句"%(s.parts.size()+1))

  var built=[]
  for i in s.parts.size():built.append(w.parts[i][s.parts[i]])
  if built:strip("".join(built)+"  ____",739,17)
  footer(s.response,numbered(w.parts[s.parts.size()]))
 else:
  status("校广播站")
  var parts=[]
  for i in 3:parts.append(w.parts[i][s.parts[i]])
  footer(w.report if s.clock<3.3 else w.report_after,["".join(parts)])
# The straight line from the classroom to the hill crosses the railing.
# Show the next accessible turn on the two tested outdoor approaches.
func waypoint(at,dest):
 var hill=dest.x<80.
 var gate=dest.x>300.
 if at.x>106. and at.x<116. and at.y>53. and at.y<61.85:
  var door=107.05 if at.x<111. else 115.05
  if absf(at.x-door)>.37:return Vector2(door,58.64)
  return Vector2(door,63.)
 if at.x>305. or at.y<52.:
  if gate:
   if at.x<322.:return Vector2(323.,46.)
   if at.x<327. and at.y<51.:return Vector2(328.,51.)
   return dest
  if at.x>328. and at.y>51.:return Vector2(328.,51.)
  if at.x>323. and at.y>47.:return Vector2(323.,46.)
  if at.x>162.9:return Vector2(162.,47.)
  if at.x>154.:return Vector2(162.,63.)
  return Vector2(88.,63.)
 if at.x<89.7:
  if hill:return dest
  if at.y>66.:return Vector2(87.,65.)
  if gate:return Vector2(87.,46.)
  return Vector2(96.,63.)
 if hill or gate:return Vector2(89.,63.)
 if at.x<100. and at.y<61.9:return Vector2(at.x,63.)
 return dest

func route_hint(dest):
 var at=d.campus.here(s)
 var point=waypoint(at,dest)
 var delta=point-at
 var turn=wrapf(atan2(delta.x,delta.y)-s.yaw,-PI,PI)
 var arrow="直走" if absf(turn)<.18 else ("右转" if turn>0 else "左转")
 if absf(turn)>2.76:arrow="回头"
 return arrow+"  %d 米"%ceili(delta.length())+(" 到转角" if dest!=point else "")

func walking(lesson,u,keys):
 var spot=d.campus.site(s)
 var line1=""
 var title=PLACES[goal] if lesson else {3:"饭堂",5:"球场",7:"宿舍"}[s.p]
 var dest=d.campus.SPOTS[goal] if lesson else d.campus.BREAKS[s.p]
 if spot>=0:
  var use="进门坐下" if s.t<=16. else "迟到进门"
  if d.flag(d.key("sat")):use="回座位"
  if spot!=0 or not lesson:use="看看"+(PLACES[spot] if lesson else title)
  keys.append("F   "+use)
 if lesson:keys.append("Tab   换目标")
 else:keys.append("1   快进")
 keys.append("WASD   走动")
 keys.append("左右键   转向")
 keys.append("Shift   跑")
 if not s.debts.is_empty():keys.append("N   借笔记")
 line1=title+"    "+route_hint(dest)
 if spot==goal or (not lesson and spot==0):line1=title+"到了。"
 if s.ttl>0.:line1=s.notice
 if u>=0.:
  if s.hiding:line1="这里挡住了严主任的视线。"
  elif s.seen>0.:line1="他看见你了，快找地方挡住视线！"
  else:line1="钥匙声在附近。"
 footer(line1,keys)

func yard():
 var keys=[]
 var line1=""
 var lesson=s.p in d.LESSON
 var u=d.patrol()
 if lesson:
  sheet(368,603,704,44)
  txt("快进",409,632,16,SUB)
  for i in 4:
   var r=Rect2(459+i*152,607,148,36)
   var focus=(s.walk and goal==i) or (not s.walk and s.where==i)
   if focus:h.plate(r,INK,18)
   hits.append([r,KEY_1+i])
   txt("%d  %s"%[i+1,PLACES[i]],533+152*i,632,17,Color.WHITE if focus else INK)
  if u>=0.:status("脚步声" if u<.2 else "钥匙声",CLAY)
 if s.travel>0.:
  footer("正在赶路。",[])
  return
 if s.walk:
  walking(lesson,u,keys)
  return
 else:
  var id=d.activity()
  var story=w.visits[id]
  if d.flag("trip"+id):
   line1=w.tripRepeat[s.where] if lesson else story.end[int(s.events["trip"+id])-1]
   keys=["回车   等下一声铃"]
  elif s.combo==0:
   line1=w.voices[mini(2,int(maxf(s.clock-1.6,0.)/3.8))] if id=="2" else story.start
   keys=["A   "+story.opts[0],"D   "+story.opts[1]]
  else:
   var target=int(story.pattern[s.combo-1])
   line1=story.cues[s.combo-1]+"     ·     %d / %d"%[s.combo,story.pattern.size()]
   keys=["A   "+story.keys[0],"D   "+story.keys[1]]
 keys.append("E   返回步行")
 if not s.debts.is_empty():keys.append("N   借笔记 × %d"%s.debts.size())
 if s.ttl>0.:line1=s.notice

 footer(line1,keys)
func draw(hud,day,paused):
 h=hud
 speech.buttons=[]
 hits=[]
 d=day
 s=d.s
 w=d.words
 var scale=minf(h.size.x/1440.,h.size.y/810.)
 h.draw_set_transform(h.size*.5-Vector2(720,405)*scale,0.,Vector2.ONE*scale)
 corner()
 if paused:
  footer("时间停在这里。",["回车   继续","M   存档回菜单","P   声音"])
 elif s.mode=="done":
  footer("磁带到了尽头。",["回车   回到菜单"])
 elif s.p==0:drill()
 elif s.p==8:
  var j=mini(5,int(s.t/10.))
  status("旧磁带   /   %02d"%[j+1])
  footer(w.memories[s.echo][j-2] if j in [2,3] else w.ending[j],["空格   快进一段"])
 elif s.mode=="yard":yard()
 elif s.mode in ["reason","review","radio"]:trouble()
 else:study()
 if d.save_error:status("存档失败，进度仍在本局",CLAY)
 if not paused and s.p==0 and s.t<1.5:status("Esc  暂停与存档")
