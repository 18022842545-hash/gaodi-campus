extends Node3D
# Campus coordinates are east / north / height. World-space targets are converted once.
const START=Vector3(-27.2,-30.3,.016)
const LAKE=Vector3(39.72,-38.78,.016)
const PHOTO=Vector3(36.24,-41.38,0.)
const BOOK=Vector3(-434.7,3.97,1481.25)
const DESK=Vector3(114.19,60.40,4.66)
const SAVE="gaodi_story10_%d.json"
var storage="user://"
const CASTING=preload("res://cast9.gd")
const TITLES=["画外的你","缺席的那个人","人群里的消息","两条线索","风从学海来","最后一张底片","画外的你"]
const ENDS=["把你也拍进去","她眼里的夏天"]
const TIPS=[
 "从博学广场出发，帮校刊社补拍毕业特辑的封底。",
 "和广场上的阿澈交谈。面向他，按空格。",
 "找一位同学打听小满。走动的同学也可以叫住。",
 "在图书馆找《光与水面》，或去博学 201 找底片。",
 "到学海西岸，跟靠在栏杆旁的小满聊聊。",
 "去岸边的取景点，用鼠标构图，按空格拍照。",
 "合上手记继续漫游。也可以再拍一次，试试另一个结局。"]
var ui=preload("res://story_ui9.gd").new()
var relay=preload("res://relay9.gd").new()
var g
var stage=0
var active=false
var route=0
var ending=0
var found=""
var archive={}
var known={}
var notes=[]
var serial=0
var saved_ok=true
var cast=[]
var paper
var focus={}
var target={}
var talker={}
var letter_index=0
var return_turn=0.
var old_pose=[]
var speaker=""
var tag=""
var lines=[]
var options=[]
var selected=0
var panel=""
var clock=0.
var timer=0.
var fx=AudioStreamPlayer.new()
var score=AudioStreamPlayer.new()
var card=null
var capture=null
var card_path=""
var preview_ending=0
var album_page=0
var flash=0.
var guest_number=0
var lens=false
var transition=0.

func setup(main):
 g=main
 ui.s=self
 add_child(relay)
 relay.setup(self)
 add_child(fx)
 add_child(score)
 score.volume_db=-14.
 fx.volume_db=-11.
 score.stream=load("res://art/story9/theme.wav")
 for id in [1,4,6,2]:
  var person=g.crowd._person(self,id,1)
  person.sk.visible=false
  cast.append(person)
 CASTING.dress(cast[0],false)
 CASTING.dress(cast[1],true)
 paper=Node3D.new()
 add_child(paper)
 paper.position=g.v3(DESK)
 paper.rotation.y=.23
 for detail in [[0.,0.,.254,.147,"f4e0ae"],[.001,.003,.20,.107,"392a23"],[.001,.004,.176,.075,"a26a48"],[-.061,.005,.008,.075,"312728"],[.061,.005,.008,.075,"312728"]]:
  var part=MeshInstance3D.new()
  part.mesh=BoxMesh.new()
  part.mesh.size=Vector3(detail[2],.002,detail[3])
  var mat=StandardMaterial3D.new()
  mat.albedo_color=Color(detail[4])
  part.material_override=mat
  part.position=Vector3(detail[0],detail[1],0)
  paper.add_child(part)
 paper.visible=false
 if g.allow_save:load_game()
 set_process(not g.verify and (not g.scan or "--qa9" in OS.get_cmdline_user_args()))

func sound(which):
 if g.quiet or g.verify or g.scan:return
 fx.stream=load("res://art/story9/"+which+".wav")
 fx.play()

func theme():
 if not g.verify and not g.scan and not g.quiet:
  score.volume_db=-14.
  score.play()

func valid_save(d):
 if not d is Dictionary:return false
 for k in ["stage","route","ending","serial"]:
  if not (d.get(k) is int or d.get(k) is float):return false
 if not (int(d.stage) in range(7) and int(d.route) in [0,1] and int(d.ending) in [0,1]):return false
 if not d.get("archive") is Dictionary or not d.get("notes") is Array or not d.get("known") is Dictionary:return false
 for n in d.notes:
  if not n is Array or n.size()!=3:return false
  for v in n:
   if not v is String:return false
 for k in d.archive:
  var v=d.archive[k]
  if not k in ["0","1"] or not v is String or v!=v.get_file() or not (v.begins_with("gaodi9_") or v.begins_with("gaodi10_")) or not v.ends_with(".png"):return false
 return true

func restore(d):
 serial=int(d.serial)
 stage=int(d.stage)
 route=int(d.route)
 ending=int(d.ending)
 found=str(d.get("found",""))
 archive=d.archive
 known=d.known
 notes=d.notes
 guest_number=mini(2,int(float(d.get("guests",0))))
 relay.best=maxi(0,int(d.get("relay_cs",0)))/100.

func load_game():
 for pat in [SAVE,"gaodi_story9_%d.json"]:
  if restore_pair(pat):return

func restore_pair(pat):
 var found_save=false
 for n in 2:
  var path=storage.path_join(pat%n)
  if not FileAccess.file_exists(path):continue
  var data=JSON.parse_string(FileAccess.get_file_as_string(path))
  if valid_save(data) and int(data.serial)>serial:
   restore(data)
   found_save=true
 return found_save

func writable():
 return g.allow_save or (g.scan and storage!="user://" and "--qa9" in OS.get_cmdline_user_args())

func state():
 return {"stage":stage,"route":route,"ending":ending,"serial":serial,"found":found,"known":known,"notes":notes,"archive":archive,"guests":guest_number,"relay_cs":roundi(relay.best*100.)}

func save():
 if not writable():return
 serial+=1
 var f=FileAccess.open(storage.path_join(SAVE%(serial%2)),FileAccess.WRITE)
 saved_ok=f!=null
 if f:
  f.store_string(JSON.stringify(state()))
  f.flush()
  saved_ok=f.get_error()==OK
  f.close()
 if not saved_ok:g.notify("未能保存进度，本次仍可继续",4.)

func clean():
 lens=false
 if g.photo_view:g.camera_view()
 g.shown=true
 g.rig.fov=52.
 g.faded=0.
 g.moving=false

func screen(mode):
 if mode!="title9" and g.patrol.lobby:g.patrol.hide_lobby()
 timer=0.
 selected=0
 ui.hits.clear()
 g.open_panel(mode)

func title():
 active=false
 clean()
 g.set_sun(2)
 g.warp(Vector3(39,-39,6.),47.,-6.)
 screen("title9")
 selected=0 if stage in [1,2,3,4,5] else 3
 g.patrol.showcase(0.)
 theme()
 sync_cast()

func start():
 clean()
 active=true
 if stage==0 or stage==6:
  stage=1
  route=0
  ending=0
  guest_number=0
  found=""
  save()
  g.set_sun(2)
  g.warp(Vector3(-32.,-51.,5.),6.,0.)
  screen("prologue9")
  if not score.playing:theme()
  sync_cast()
 else:
  guide()

func roam(home=false):
 active=false
 clean()
 if home:
  g.set_sun(0)
  g.warp(Vector3(115.35,60.05,3.90),-109.,-6.)
 screen("walk")
 sync_cast()
 refresh()
 g.hint_time=8.
 g.notify("自由漫游    ·    空格  交谈     Tab  剧情手记     F8  省电",4.)

func progress(n):
 if n in [2,5]:transition=.34
 stage=n
 active=n>0 and n<6
 save()
 sync_cast()
 refresh()
 sound("step")

func place(i,at,angle):
 var a=cast[i]
 a.sk.position=g.v3(at)
 a.sk.rotation.y=deg_to_rad(angle)
 a.sk.visible=true
 g.crowd._pose(a,0.,true)
 CASTING.update(a)

func sync_cast():
 for a in cast:a.sk.visible=false
 if active and stage==1:place(0,START,175.)
 if active and stage==4:place(1,LAKE,113.)
 if active and stage==5 and ending==0:
  place(1,LAKE,127.)
  place(0,LAKE+Vector3(-.48,.72,.0),138.)
  if guest_number>0:place(2,LAKE+Vector3(.20,-.83,.0),114.)
  if guest_number>1:place(3,LAKE+Vector3(-1.08,1.40,.0),149.)
 paper.visible=active and stage==3

func guide(which=-1):
 clean()
 active=true
 if not g.crowd.enabled:g.crowd.set_enabled(true)
 if stage==3 and which!=-1:
  route=which
  save()
 screen("walk")
 match stage:
  1:g.warp(Vector3(-27.45,-33.22,0),4.9,-4.)
  2:g.warp(Vector3(-22.65,-32.,0),5.,-5.)
  3:
   if route==0:
    g.visit(0,true)
    g.player=Vector3(-432.,.82,1480.)
    g.yaw=deg_to_rad(-29.)
    g.pitch=-.08
    g.update_view()
   else:g.warp(Vector3(115.35,60.05,3.90),-107.,-28.)
  4:g.warp(Vector3(37.4,-40.48,0.),53.8,-6.)
  5:g.warp(PHOTO,48. if ending==0 else 54.,-6.4 if ending==0 else 2.0)
  _:roam();return
 g.faded=0.
 g.hint_time=7.
 sync_cast()
 g.crowd._process(0.)
 refresh()

func _process(dt):
 if g.background8 or not g.ready_done:return
 if relay.active:
  if g.mode=="sprint9" and not g.scan:relay.tick(dt)
  elif relay.passed:
   relay.pose(minf(dt,.08))
  return
 var d=minf(dt,.08)
 clock+=d
 timer+=d
 flash=maxf(0.,flash-d)
 transition=maxf(0.,transition-d)
 if score.playing and not g.mode in ["prologue9","title9","end9"]:
  score.volume_db-=d*19.
  if score.volume_db< -58.:score.stop()
 if g.mode=="title9":
  g.patrol.showcase(timer)
 elif g.mode=="prologue9":
  var t=smoothstep(0.,6.5,timer)
  g.player=Vector3(-32.,-51.,5.).lerp(Vector3(-27.45,-33.22,0.),t)
  g.yaw=deg_to_rad(6.-1.1*t)
  g.pitch=deg_to_rad(3.+sin(t*PI)*4.-7.*t)
  g.update_view()
  if timer>=6.55:guide()
 elif g.mode=="talk9":
  talk_pose(d)
 elif g.mode=="walk":
  refresh()
 elif g.mode not in ["shot9","log9","end9"]:return
 for a in cast:
  if a.sk.visible and not a.get("speaking",false):
   g.crowd._pose(a,0.,true)
   if stage==5:
    var offset=a.sk.position-g.rig.position
    if can_photo():a.sk.rotation.y=atan2(offset.x,offset.z)
    if a.sk==cast[1 if guest_number==0 else 2].sk:CASTING.wave(a,-1.,1.,clock)
   CASTING.update(a)
 g.hud.queue_redraw()

# Everyday names and anecdotes are fictional. A person's key stays with a route or reader.
const SUR=["许","方","苏","何","莫","梁","冯","林","陈","温","邓","杨","周","黎","杜","黄","廖","罗","谭","吴","邱","钟","谢"]
const GIVEN=["南星","一舟","知夏","小树","晴","以安","溪","阿元","宇","怀远","悦","桐","嘉宁","子涵","昭","晓楠","景行","越","子琪"]
const REMEMBER=[
 ["我刚好在等人。你也来躲最后一节体育课？","最开心的居然是下雨天，我们四个人挤一把伞。"],
 ["还记得入学拍照吗？我把校徽戴反了。","拍集体照那天，镜头后面的人笑得最开心。"],
 ["跑慢点，鞋带都快散了！","谢谢你在我跑完最后一圈的时候，陪我又走了一圈。"],
 ["听，那边又在打预备铃。","以后再听到铃声，我肯定还是会下意识地找书。"],
 ["你有没有觉得，今天的影子特别长？","记得把晚霞也拍下来，给赶不上放学的人看。"],
 ["我在给我们班的纪念册想名字，你有灵感吗？","我们没等到蝉停下来，就先放暑假了。"],
 ["今天好多人在互相签校服。我的笔都写没水了。","最不想洗的，是写满同桌名字的那件白校服。"],
 ["毕业之前，我要把校园的路再走一遍。","上学一共三年，走出校门只要三秒。"],
 ["刚刚差一点就把手里的书抱回家了。","那本借了三次的书，我终于在最后一页写下了再见。"],
 ["听说校刊要出最后一期了，还有空位吗？","等会儿过桥，别走太快。我想再看一眼水里的钟楼。"],
 ["嘘，我刚把这道题看懂，别让我忘了。","再借我一次橡皮吧，还你的时候，我们就能再见一面。"],
 ["你看，窗台那盆薄荷又长出来了。","我记得的夏天，闻起来像粉笔灰和刚削好的铅笔。"],
 ["我在想明天还会不会六点就醒。","最想念的，是早读时隔壁班读到不同的那一页。"],
 ["你见过谁把借书卡当书签，又把书还回去吗？我。","借书卡背面，还有第一次来这里时画的座位图。"],
 ["等风小一点再走吧，刚才卷子都飞出去了。","我不是故意走得慢，是这条路以后很难再一起走了。"],
 ["刚拍了一卷照片，冲出来应该都是模糊的。","希望以后有人看照片的时候，能听见我们笑。"]]

func identity(a):
 var sk=a.sk
 if sk.get_parent()==g.crowd:
  var i=g.crowd.walkers.find(a)
  return ["p"+str(i),i,"运动场" if sk.position.x>300 else ("学海岸边" if sk.position.x>31 and sk.position.x<45 and sk.position.z>0 else ("博学广场" if absf(sk.position.x+28)<38 and sk.position.z>0 and sk.position.z<82 else "校园小路"))]
 if sk.get_parent()==g.class5:
  var k=g.class5.pool.find(sk)
  var i=g.class5.current*8+k
  return ["r"+str(i),90+i,g.room_name(g.class5.current)]
 var j=sk.get_index()
 return ["b"+str(j),76+j,"图书馆"]

func human(a):
 var info=identity(a)
 var n=info[1]
 var nm=SUR[posmod(n*7+4,SUR.size())]+GIVEN[posmod(n*3+2,GIVEN.size())]
 var line=posmod(n*13+2,REMEMBER.size())
 if info[2]=="图书馆":line=[8,13,10,5][n%4]
 elif a.style==3:line=[10,11,12,14,6][n%5]
 elif info[2]=="运动场":line=[2,0,14][n%3]
 elif info[2]=="学海岸边":line=[4,9,15][n%3]
 return {"a":a,"key":info[0],"id":n,"area":info[2],"who":nm,"line":line,"kind":"person","pos":a.sk.global_position}

func people():
 if not g.crowd.enabled or g.fly or g.wings4.active or g.yard>=0:return []
 if g.library.enabled or (g.inside>=0 and g.zone<0):return g.crowd.readers
 if g.zone>=0:return []
 return g.crowd.walkers

func sight(a):
 if not is_instance_valid(a.sk) or not a.sk.is_visible_in_tree() or a.sk.is_queued_for_deletion():return false
 var pos=a.sk.global_position
 if absf(pos.y-g.player.z)>.86:return false
 if g.library.enabled:
  if a.sk.get_parent()!=g.library.readers:return false
  var here=Vector2(g.player.x+432.,g.player.y)
  var there=Vector2(pos.x+432.,-pos.z)
  for r in g.library.plan.racks:
   if Geometry2D.segment_intersects_segment(here,there,Vector2(r[0]-1.87,r[1]),Vector2(r[0]+1.87,r[1]))!=null:return false
 elif g.inside>=0:
  if a.sk.get_parent()!=g.class5 or g.class5.current!=g.inside:return false
 return true

func score_actor(a,dist):
 if not is_instance_valid(a.sk):return INF
 var dv:Vector3=a.sk.global_position-g.rig.global_position
 var ds=Vector2(dv.x,dv.z).length()
 if ds>dist or ds<.39 or not sight(a):return INF
 var dir=Vector2(sin(g.yaw),-cos(g.yaw))
 var cosine=Vector2(dv.x,dv.z).normalized().dot(dir)
 if cosine<.62 or absf(g.pitch)>.99:return INF
 return ds*.24+(1.-cosine)*4.6

func nearby():
 var best=INF
 var choice=null
 for a in people():
  var weight=score_actor(a,3.45)
  if weight<best:
   choice=a
   best=weight
 if choice!=null:return human(choice)
 return {}

func marker(txt,p,kind="goal"):
 return {"who":txt,"pos":g.v3(p),"kind":kind}

func can_photo():
 return active and stage==5 and not g.fly and g.zone<0 and not g.sitting and g.player.distance_to(PHOTO)<1.46

func composition():
 if not can_photo():return false
 if ending==0:
  if g.player.distance_to(LAKE)<3.16:return false
  for a in cast:
   if not a.sk.visible:continue
   for off in [.01,1.59*a.sk.scale.y]:
    var p=a.sk.position+Vector3.UP*off
    if g.rig.is_position_behind(p):return false
    var q=g.rig.unproject_position(p)/g.hud.size
    if q.x<.09 or q.x>.91 or q.y<.05 or q.y>.966:return false
  return true
 return absf(angle_difference(g.yaw,deg_to_rad(66.)))<.42 and absf(g.pitch-.076)<.25

func refresh():
 var framing=can_photo() and g.shown and not g.photo_view
 if framing!=lens or framing:
  lens=framing
  if not g.photo_view:
   var fov=clampf(42.5*maxf(1.,1.51/g.hud.size.aspect()),42.5,76.) if framing and ending==0 else 52.
   if absf(fov-g.rig.fov)>.01:
    g.rig.fov=fov
    g.lake_view()
 target={}
 focus={}
 if not g.ready_done or g.mode!="walk" or g.photo_view:return
 var outdoor=g.zone<0 and g.inside<0 and g.yard<0
 if active:
  match stage:
   1,4:
    var a=cast[0 if stage==1 else 1]
    if outdoor:
     target={"kind":"lead","who":"阿澈" if stage==1 else "小满","a":a,"pos":a.sk.position}
     if not g.fly and score_actor(a,3.56)<INF:focus=target
   2:
    if outdoor and g.crowd.enabled:
     target=marker("问问同学",Vector3(-22.4,-29.4,0.))
   3:
    if g.library.enabled:
     target=marker("《光与水面》",BOOK,"book")
     if g.library.rack==2 and not g.sitting:focus=target
    elif g.zone<0 and g.inside==5:
     target=marker("桌上的底片",DESK,"desk")
     if g.player.distance_to(DESK)<2.17:focus=target
    elif outdoor:
     target=marker("图书馆",Vector3(-28.,7.8,1.)) if route==0 else marker("博学 201",Vector3(115.,63.3,3.9))
   5:
    if outdoor:
     target=marker("取景点",PHOTO,"camera")
     if can_photo():focus=target
 if focus.is_empty() and not g.fly:
  focus=nearby()
  if active and stage==2 and not focus.is_empty():target=focus

func prompt():
 if focus.is_empty():return ""
 match focus.kind:
  "person","lead":return "空格    和 "+focus.who+" 交谈"
  "book":return "空格    找出书签     ·     R    阅读原文"
  "desk":return "空格    对光查看底片"
 return ""

func open_dialog(p,name,sub,text,opts):
 ui.bubbles.signature=""
 panel=p
 speaker=name
 tag=sub
 lines=text
 options=opts
 screen("talk9")

func face(person):
 talker=person
 var a=person.a
 a.speaking=true
 return_turn=a.sk.rotation.y
 old_pose=[g.pitch,g.yaw,g.rig.fov,a.phase]
 talk_pose(0.)

func talk_pose(dt):
 if talker.is_empty():return
 var a=talker.a
 var sit=a.style==3
 var eye=g.rig.position
 var base=a.sk.global_position
 var diff=base-eye
 var k=1.-exp(-dt*10.)
 var along=atan2(diff.x,-diff.z)
 if not sit:a.sk.rotation.y=lerp_angle(a.sk.rotation.y,atan2(diff.x,diff.z),k)
 var style=a.style
 if style==0:a.style=1
 a.phase=old_pose[3]+.11*sin(timer*.67)
 g.crowd._pose(a,0.,true)
 a.style=style
 CASTING.nod(a,timer)
 CASTING.update(a)
 var dist=Vector2(diff.x,diff.z).length()
 var head=(1.236 if sit else (1.177 if style==2 else 1.286))*a.sk.scale.y
 var tilt=atan2(diff.y+head,dist)-clampf(.165/maxf(.58,dist),.04,.22)
 g.yaw=lerp_angle(g.yaw,along-.024,k)
 g.pitch=lerpf(g.pitch,tilt,k)
 g.rig.fov=lerpf(g.rig.fov,clampf(79.*a.sk.scale.y/maxf(.96,dist),24.,68.),k)
 g.rig.rotation=Vector3(g.pitch,-g.yaw,0)
 g.lake_view()

func release():
 if talker.is_empty():return
 var a=talker.a
 a.sk.rotation.y=return_turn
 a.speaking=false
 a.phase=old_pose[3]
 g.pitch=old_pose[0]
 g.yaw=old_pose[1]
 g.rig.fov=old_pose[2]
 talker={}
 g.update_view()

func close():
 release()
 screen("walk")
 g.faded=0.
 refresh()

func note_for(person):
 for n in notes:
  if n[0]==person.key:return n[2]
 return ""

func smalltalk():
 var p=talker
 var seen=known.has(p.key)
 var memo=note_for(p)
 var hi=REMEMBER[p.line][0]
 if stage==6 and not seen:hi="校刊的封底我看了！这次，谁也不会忘记按快门的人了。"
 elif memo!="":hi="嗨，又见面啦！我写的那句话，还在你手记里吗？"
 elif seen:hi="又是你呀！上次走得急，有什么想问的？"
 known[p.key]=true
 save()
 var opts=[]
 if active and stage in [2,3,4,5]:opts.append(["ask","问问小满的下落" if stage==2 else "聊聊拍摄的事"])
 else:opts.append(["local","附近有什么好去处？"])
 opts.append(["note","请你写一句毕业留言" if memo=="" else "再看一眼你的留言"])
 if p.a.sk.get_parent()==g.crowd and g.zone<0 and not g.sitting:
  opts.append(["relay_invite","一起去操场跑接力？"])
 elif not g.mods.letters.is_empty():
  opts.append(["letter","听一封校园来信"])
 opts.append(["bye","挥手道别"])
 open_dialog("person",p.who,p.area+("  /  老朋友" if seen else "  /  初次见面"),[hi],opts)

func show_letter():
 var letters=g.mods.letters
 if letters.is_empty() or talker.is_empty():return
 var data=letters[letter_index%letters.size()]
 letter_index+=1
 var opts=[["again","再聊两句"],["bye","挥手道别"]]
 if letters.size()>1:opts.push_front(["letter","再听下一封"])
 open_dialog("letter",talker.who,"校园来信  /  "+data.title,data.lines,opts)

func use():
 if g.mode!="walk" or g.photo_view or g.fly or not g.shown:return false
 refresh()
 if focus.is_empty():return false
 match focus.kind:
  "lead":
   face(focus)
   if stage==1:
    open_dialog("ache","阿澈","校刊社  /  编辑",["你看，毕业特辑里每一页都有咱们，唯独少了小满。","她说拍照的人不用露脸。可她也在我们班里啊。"],[["promise","把相机给我，我去找她"],["later","我想先逛逛"]])
   else:
    open_dialog("man","小满","校刊社  /  摄影",["你怎么知道我在这儿？以前每次拍完，我都会来这儿等风停。","快看，水里的钟楼终于不晃了。还剩一张底片，你想拍什么？"],[["group","换我掌镜，你和阿澈一起入镜"],["land","听你的，拍钟楼和它的倒影"],["bye","再想一想"]])
  "person":
   face(focus)
   smalltalk()
  "book":
   open_dialog("riddle","夹在书里的纸条","自然科学架  /  《光与水面》",["「一座钟楼在天上，另一座钟楼倒着走。","最后一张，等风停再拍。  —— 小满」"],[["wrong","书山的山顶"],["solve_book","学海的岸边"],["wrong","运动场看台"]])
  "desk":
   open_dialog("negative","最后一排的底片","博学书院  /  201 室",["底片上有一道红色栏杆。远处的钟楼下面，还有一座倒过来的钟楼。","纸套上写着小满的字迹。她说想回到这个地方。"],[["solve_desk","沿着栏杆去学海"],["wrong","回广场找校牌"],["wrong","去书山找钟楼"]])
  "camera":snap()
 return true

func ask():
 var p=talker
 if stage==2:
  var hi=["刚碰见她往还书处跑。她总把要拍的地方写在书签上。","我替她收过器材，博学 201 后排好像还留着一条底片。","小满？刚才她跟我借了笔，说要在书签上写点东西。"][p.id%3]
  open_dialog("leads",p.who,p.area+"  /  消息", [hi,"图书馆那本《光与水面》和 201 的底片，你可以先查一个。"],[["lib","追查书签  ·  图书馆"],["room","查找底片  ·  博学 201"],["again","先聊点别的"]])
 elif stage==3:
  open_dialog("hint",p.who,p.area,["进图书馆后沿中间的通道走到左边第三排。","找不到书也没关系，去博学 201 最后一排看看。"],[["lib","改跟书签这条线"],["room","改跟底片这条线"],["bye","谢谢，回头见"]])
 elif stage==4:
  open_dialog("hint",p.who,p.area,["你要去学海吗？我看见有人站在西岸的红色栏杆边。","要是能收到三份留言，大家也愿意赶过去一起拍。"],[["note","留一句话给我们班吧"],["bye","我去找找"]])
 else:
  open_dialog("hint",p.who,p.area,["学海边向东看，等大家都进入画面再按快门。","按 Tab 打开手记，可以直接回到取景点。"],[["note","也给我写句话吧"],["bye","多谢啦"]])

func local():
 var p=talker
 var spot=p.id%3
 if p.area=="图书馆":spot=2
 if p.area=="运动场":spot=1
 if p.area=="学海岸边":spot=0
 open_dialog("local",p.who,p.area,[["我总去图书馆的靠窗位。走累了，随便找本书翻翻吧。","推荐你去学海。站在红栏杆边，水里还能看到钟楼。","去书山吧！从山顶往下看，校园就像一张摊开的地图。"][spot]],[["walk"+str(spot),["帮我带路去图书馆","帮我带路去学海","帮我带路去书山"][spot]],["again","再聊一会儿"],["bye","下次见"]])

func write_note():
 var p=talker
 var msg=note_for(p)
 var fresh=msg==""
 if fresh:
  msg=REMEMBER[p.line][1]
  for j in REMEMBER.size():
   var used=false
   for rec in notes:
    if rec[2]==msg:used=true;break
   if not used:break
   msg=REMEMBER[(p.line+j+1)%REMEMBER.size()][1]
  notes.push_front([p.key,p.who,msg])
  album_page=0
  save()
  sound("step")
 var tail="已收进手记。再遇见我时，你还能翻到这句话。" if fresh else "还在呢！别嫌我的字太难看。"
 if fresh and notes.size()==3:tail="凑齐三份啦！拍合影时我会再叫上一个同学。"
 if fresh and notes.size()==6:tail="六份啦！大家都想和小满拍一张。"
 open_dialog("note",p.who,"毕业留言  /  第 %02d 位同学"%notes.size(),["「"+msg+"」",tail],[["again","再聊两句"],["bye","收好手记，道别"]])

func journal():
 album_page=0
 screen("log9")

func actions():
 match g.mode:
  "title9":return [["begin","继续故事" if stage in [1,2,3,4,5] else ("重温故事" if stage==6 else "剧情  ·  画外的你")],["free","自由漫游"],["harbor","海心路  ·  街区航拍"],["ride","抓外卖  ·  骑车巡逻"],["friends","多人同游  ·  测试"],["laugh",g.week.menu()]]
  "talk9":return options
  "shot9":return [["accept","选作封底"],["retake","再拍一次"]]
  "end9":
   var a=[["return","继续漫游"]]
   if archive.size()>1:a.append(["other","另一张照片"])
   if card_path!="":a.append(["folder","打开照片目录"])
   return a
  "log9":
   var a=[]
   if stage==0:a.append(["begin","开始故事"])
   elif stage==6:a.append(["restart","重玩本章"])
   elif not active:a.append(["begin","继续故事"])
   elif stage==3:
    a.append(["there_lib","带我去图书馆"])
    a.append(["there_room","带我去 201"])
   else:a.append(["there","带我去任务点"])
   if active:a.append(["pause","暂停故事"])
   if not archive.is_empty():a.append(["album","看封底照片"])
   a.append(["return","回到校园"])
   return a
 return []

func choose(k):
 if k=="laugh":g.week.open();return
 if k=="relay_invite":relay.invite()
 elif k=="relay_start":relay.enter()
 elif k=="relay_go":screen("sprint9")
 elif k=="relay_reset":relay.reset()
 elif k=="relay_back":relay.back()
 elif k=="bye" or k=="return":
  close()
 elif k=="begin":start()
 elif k=="free":roam(true)
 elif k=="friends":
  roam(false)
  g.set_sun(0)
  g.warp(Vector3(-28,-69,0.),0.,2.)
  g.party.show_room()
 elif k=="ride":
  roam(false)
  g.warp(Vector3(-28,-72,0),0.,1.)
  g.patrol.start()
 elif k=="harbor":
  roam(true)
  g.district.tour_id=-1
  g.district.key(KEY_F7)
 elif k=="restart":
  open_dialog("again","重玩第一章","画外的你",["重新从博学广场开始，选择另一条线索和结局。","已经收集的留言和保存到电脑的照片都会保留。"],[["begin","重新开始"],["journal","回到手记"]])
 elif k=="journal":journal()
 elif k=="pause":roam()
 elif k=="later":close();roam()
 elif k=="there":guide()
 elif k=="there_lib":guide(0)
 elif k=="there_room":guide(1)
 elif k=="again":smalltalk()
 elif k=="ask":ask()
 elif k=="note":write_note()
 elif k=="local":local()
 elif k=="letter":show_letter()
 elif k.begins_with("walk"):
  close()
  if k=="walk0":g.visit(0,true)
  elif k=="walk1":g.warp(PHOTO,54.,4.)
  else:g.hilltop()
  g.notify("同学带你来到了"+["图书馆","学海","书山"][int(k.right(1))])
 elif k=="promise":
  close()
  if not g.crowd.enabled:g.crowd.set_enabled(true)
  progress(2)
  g.notify("找附近的同学打听小满   ·   Tab 可带路",3.)
 elif k in ["lib","room"]:
  route=0 if k=="lib" else 1
  close()
  progress(3)
  g.notify("I   去图书馆找书签" if route==0 else "Y   去博学 201 找底片",3.)
 elif k=="wrong":
  var book=panel=="riddle"
  open_dialog(panel,"再想想","冲洗中的回忆",["两座钟楼上下相对，风一吹，下面的那座就碎了。","哪儿能看到这样的倒影？"],[["solve_book" if book else "solve_desk","学海的水面"],["bye","先放回原处"]])
 elif k in ["solve_book","solve_desk"]:
  route=0 if k=="solve_book" else 1
  found="书签" if route==0 else "底片"
  close()
  progress(4)
  g.notify("解开了"+found+"的线索，去学海找小满   ·   Tab 可带路",4.)
 elif k=="group" or k=="land":
  ending=0 if k=="group" else 1
  guest_number=(1 if notes.size()>=3 else 0)+(1 if notes.size()>=6 else 0)
  close()
  progress(5)
  g.notify("后退几步，站到取景点    ·    Tab 可带路",3.)
 elif k=="accept":keep()
 elif k=="retake":
  capture=null
  card=null
  close()
 elif k=="album":
  show_card(ending if archive.has(str(ending)) else 1-ending)
 elif k=="other":show_card(1-preview_ending)
 elif k=="folder" and card_path!="" and g.allow_save:OS.shell_open(ProjectSettings.globalize_path("user://"))
 elif k in ["prev","next"]:
  album_page=posmod(album_page+(1 if k=="next" else -1),maxi(1,ceili(notes.size()/4.)))
  g.hud.queue_redraw()

func key(code):
 var m=g.mode
 if m=="sprint9":return relay.key(code)
 if code==KEY_ESCAPE and relay.active:
  if relay.passed:relay.back()
  else:screen("sprint9")
  return true
 if m=="walk":
  if code==KEY_TAB:
   journal()
   return true
  if code==KEY_SPACE and not g.fly:return use()
  return false
 if m not in ui.MODES:return false
 if code==KEY_F11:return false
 if code==KEY_P:
  g.mute()
  return true
 if code==KEY_F8:
  g.power8()
  return true
 if m=="shutter9":return true
 if m=="prologue9":
  if code in [KEY_ESCAPE,KEY_ENTER,KEY_KP_ENTER,KEY_SPACE]:guide()
  return true
 if code==KEY_ESCAPE or (m=="log9" and code==KEY_TAB):
  if m=="title9":roam(true)
  elif m=="shot9":choose("retake")
  elif m=="talk9" and panel=="again":journal()
  else:close()
  return true
 if m=="log9" and code in [KEY_LEFT,KEY_RIGHT]:
  choose("prev" if code==KEY_LEFT else "next")
  return true
 if m=="talk9" and code==KEY_SPACE and ui.bubbles.next():
  g.hud.queue_redraw()
  return true
 var choices=actions()
 if choices.is_empty():return true
 if code in [KEY_UP,KEY_W,KEY_LEFT]:selected=posmod(selected-1,choices.size())
 if code in [KEY_DOWN,KEY_S,KEY_RIGHT]:selected=posmod(selected+1,choices.size())
 var i=-1
 if code>=KEY_1 and code<KEY_1+choices.size():i=code-KEY_1
 if code in [KEY_ENTER,KEY_KP_ENTER,KEY_SPACE]:i=selected
 if i>=0 and i<choices.size():choose(choices[i][0])
 g.hud.queue_redraw()
 return true

func snap():
 if not composition():
  g.notify("让所有人从头到脚都在画面里" if ending==0 else "向东转，让钟楼和倒影一起入镜",2.)
  return
 if g.verify:
  screen("shot9")
  return
 # Read only this viewport. The OS desktop never enters the picture.
 screen("shutter9")
 sound("click")
 g.hud.hide()
 await get_tree().process_frame
 await RenderingServer.frame_post_draw
 capture=g.get_viewport().get_texture().get_image()
 g.hud.show()
 if capture==null or capture.is_empty():
  close()
  g.notify("照片没有拍好，再来一次吧")
  return
 card=ImageTexture.create_from_image(capture)
 flash=.28
 screen("shot9")

func keep():
 card_path=""
 preview_ending=ending
 if writable() and capture!=null:
  var file="gaodi10_%s_%d_%d.png"%["friends" if ending==0 else "lake",int(Time.get_unix_time_from_system()),serial]
  if capture.save_png(storage.path_join(file))==OK:
   archive[str(ending)]=file
   card_path=file
 capture=null
 progress(6)
 theme()
 screen("end9")

func show_card(index):
 preview_ending=index
 card_path=archive.get(str(index),"")
 var img=Image.new()
 if card_path!="" and img.load(storage.path_join(card_path))==OK:card=ImageTexture.create_from_image(img)
 else:
  card_path=""
  card=null
 screen("end9")
