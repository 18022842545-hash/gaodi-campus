extends Node3D
const NET=preload("res://link10.gd")
var net=NET.new()
var g
var overlay
var sheet
var address
var code
var status
var launch
var connect_btn
var depart
var active=false
var people={}
var elapsed=0.
var wave=0.
var tag
var own_addr=""
var motor_template=null
var last=0
var joined=false
var panel
var spoke=false
func setup(main):
 g=main
 if g.verify:
  set_process(false)
  return
 overlay=CanvasLayer.new()
 overlay.layer=7
 add_child(overlay)
 sheet=Control.new()
 overlay.add_child(sheet)
 sheet.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 sheet.visible=false
 var dim=ColorRect.new()
 sheet.add_child(dim)
 dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
 dim.color=Color("04181eb4")
 panel=Panel.new()
 sheet.add_child(panel)
 panel.set_anchors_preset(Control.PRESET_CENTER)
 panel.offset_left=-346
 panel.offset_top=-252
 panel.offset_right=346
 panel.offset_bottom=252
 panel.add_theme_stylebox_override("panel",box("102f32"))
 lbl("海 心 路     /     同 游 测 试",36,28,17,"99d9c4")
 lbl("约同学来校园",34,58,33)
 lbl("最多 8 人。蓝盾房主请先填本机 26 开头的地址，再建房。",36,114,17,"bdd1ce")
 lbl("房主的 IPv4 地址",36,171,16)
 lbl("六位房间码",418,171,16)
 address=field(36,204,354,15,"例如  192.168.1.20")
 code=field(418,204,238,6,"由房主提供")
 address.text_submitted.connect(func(_s):code.grab_focus())
 code.text_submitted.connect(func(_s):dial())
 launch=button("创建局域网房间",36,280,236,"28565a",host_room)
 connect_btn=button("加入房间",284,280,178,"edc67b",dial)
 depart=button("离开房间",476,280,180,"864236",disconnect_room)
 status=lbl("",36,352,18,"f9d184")
 lbl("F10  返回校园    ·    F4  定向赛    ·    J  挥手    ·    其他任务和奖励各自计算",36,406,16,"b8d5ce")
 button("返回校园    Esc",36,442,620,"214549",hide_room)
 tag=Label.new()
 overlay.add_child(tag)
 tag.add_theme_font_override("font",g.hud.font)
 tag.add_theme_font_size_override("font_size",16)
 tag.add_theme_color_override("font_color",Color("fcdf9a"))
 tag.add_theme_stylebox_override("normal",box("103235e7"))
 tag.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
 tag.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
 tag.set_anchors_preset(Control.PRESET_TOP_LEFT)
 tag.offset_left=28;tag.offset_right=333;tag.offset_top=110;tag.offset_bottom=149
 tag.visible=false
func box(color):
 var b=StyleBoxFlat.new()
 b.bg_color=Color(color)
 b.set_corner_radius_all(7)
 return b
func lbl(msg,x,y,n,col="fff6e4"):
 var l=Label.new()
 panel.add_child(l)
 l.add_theme_font_override("font",g.hud.font)
 l.add_theme_font_size_override("font_size",n)
 l.add_theme_color_override("font_color",Color(col))
 l.text=msg
 l.position=Vector2(x,y)
 return l
func field(x,y,w,maxlen,hint):
 var e=LineEdit.new()
 panel.add_child(e)
 e.add_theme_font_override("font",g.hud.font)
 e.add_theme_font_size_override("font_size",19)
 e.max_length=maxlen
 e.placeholder_text=hint
 e.position=Vector2(x,y)
 e.size=Vector2(w,51)
 return e
func button(msg,x,y,w,col,action):
 var b=Button.new()
 panel.add_child(b)
 b.text=msg
 b.position=Vector2(x,y)
 b.size=Vector2(w,46)
 b.add_theme_font_override("font",g.hud.font)
 b.add_theme_font_size_override("font_size",18)
 b.add_theme_stylebox_override("normal",box(col))
 b.add_theme_stylebox_override("hover",box("488b87"))
 b.add_theme_color_override("font_color",Color("132e31") if col=="edc67b" else Color("fff8e7"))
 b.pressed.connect(action)
 return b
func show_room():
 if g.mode!="walk":return
 active=true
 sheet.show()
 g.open_panel("room11")
 refresh()
func hide_room():
 active=false
 sheet.hide()
 g.open_panel("walk")
func refresh():
 var online=net.alive()
 depart.disabled=not online and not net.hosting()
 connect_btn.disabled=online
 launch.disabled=online or net.hosting()
 address.editable=not online
 code.editable=not online
 if net.hosting():
  status.text="房间已创建     ·     %d / 8 人     ·     把上方地址和房间码告诉同学"%net.members
 elif net.joined:
  status.text="已经加入    ·    你是 %02d 号    ·    当前 %d / 8 人"%[net.joined,net.members]
 else:status.text=net.message if net.message!="" else "同一局域网内由一人创建房间，其他人填入地址和房间码。"
static func choose_address(addresses,typed):
 # Only bind addresses assigned to this PC. 26/8 is not a private range.
 # A virtual address must be selected explicitly, never inferred.
 var choices=[]
 for addr in addresses:
  if addr.contains(":") or not addr.is_valid_ip_address():continue
  if addr.begins_with("26.") and typed==addr:return addr
  var s=addr.split(".")
  if s.size()!=4:continue
  if addr.begins_with("192.168.") or addr.begins_with("10.") or (s[0]=="172" and int(s[1])>=16 and int(s[1])<=31):
   choices.append(addr)
 if not typed.is_empty():return typed if typed in choices else ""
 for ip in choices:
  if ip.begins_with("192.168."):return ip
 return "" if choices.is_empty() else choices[0]
func host_room():
 if net.hosting() or net.alive():return
 own_addr=choose_address(IP.get_local_addresses(),address.text.strip_edges())
 if own_addr.is_empty():
  net.message="填本机蓝盾地址，或清空地址让游戏选择本机局域网。"
  refresh()
  return
 if net.serve(own_addr,net.new_invite()):
  address.text=own_addr
  code.text=net.invite
  if not net.join(own_addr,net.invite):
   net.close()
   net.message="房间初始化失败，请重新尝试"
 refresh()
func dial():
 if net.alive() or net.hosting():return
 net.join(address.text.strip_edges(),code.text.strip_edges())
 refresh()
func disconnect_room():
 net.close()
 code.text=""
 clear_models()
 refresh()
func clear_models():
 for who in people.values():who.root.queue_free()
 people.clear()
func avatar(id,p):
 var root=Node3D.new()
 add_child(root)
 var a=g.crowd._person(root,(id+4)%8,0)
 a.rest=1.
 var nameplate=Label3D.new()
 root.add_child(nameplate)
 nameplate.font=g.hud.font
 nameplate.text="同游  %02d"%id
 nameplate.font_size=46
 nameplate.pixel_size=.0033
 nameplate.modulate=Color("ffe7a2")
 nameplate.outline_size=12
 nameplate.outline_modulate=Color("14393a")
 nameplate.billboard=BaseMaterial3D.BILLBOARD_ENABLED
 nameplate.position=Vector3.UP*2.07
 nameplate.visibility_range_end=58.
 root.position=g.v3(p.pos)
 people[id]={"root":root,"actor":a,"bike":null,"name":nameplate,"dir":p.heading}
func sync():
 for id in people.keys():
  if not net.incoming.has(id):
   people[id].root.queue_free()
   people.erase(id)
 for id in net.incoming:
  if not people.has(id):avatar(id,net.incoming[id])
 net.changed=false
func zone_key():
 if g.wings4.active:return 200+g.wings4.hall
 if g.zone>=0 and g.field6.active>=0:return 100+g.field6.active
 return g.zone
func update_people(dt):
 for id in people:
  var who=people[id]
  var p=net.incoming.get(id)
  if p==null:continue
  var at=g.v3(p.pos)
  var root=who.root
  var off=at.distance_to(root.position)
  var amt=1.-exp(-dt*15.)
  var step=off*amt if off<8. else 0.
  root.position=root.position.lerp(at,amt) if off<8. else at
  who.dir=lerp_angle(who.dir,p.heading,amt)
  root.rotation.y=-who.dir
  root.visible=p.zone==zone_key() and root.position.distance_to(g.rig.position)<200. and root.position.distance_to(g.rig.position)>1.18
  if not root.visible:continue
  var a=who.actor
  a.sk.visible=p.state!=2
  if p.state==2 and not who.bike:
   if not g.patrol.built:g.patrol.build()
   who.bike=g.patrol.bike.duplicate()
   root.add_child(who.bike)
   who.bike.transform=Transform3D.IDENTITY
  if who.bike:who.bike.visible=p.state==2
  a.style=3 if p.state==1 else 0
  a.rest=move_toward(a.rest,1. if step<.009 else 0.,dt*7.)
  g.crowd.travel15(a,step,step/maxf(dt,.0001),dt)
  g.crowd._pose(a,1.,true)
  if p.wave>0 and a.style==0:preload("res://cast9.gd").wave(a,-1.,.99,elapsed)
  who.name.text=("挥手  " if p.wave else "同游  ")+"%02d"%id
  who.name.visible=g.shown
func _process(dt):
 if g==null or not g.ready_done:return
 if not net.alive() and not net.hosting() and people.is_empty() and not joined:return
 elapsed+=dt
 wave=maxf(0.,wave-dt)
 var state=2 if g.patrol.active else 1 if g.sitting else 3 if g.fly else 0
 net.pose(g.player,g.yaw,zone_key(),state,g.mood,g.district.rainy,wave>0.)
 net.server_step(dt)
 net.client_step(dt)
 if not net.alive() and net.hosting():
  var m=net.message;net.close();net.message=m
 if net.changed:sync()
 if net.joined>0:
  joined=true
  update_people(dt)
 elif joined:
  joined=false
  g.notify(net.message)
 tag.visible=net.joined>0 and not active and g.mode=="walk" and g.shown
 tag.text="同游  %d / 8  人     ·     J  挥手     ·     F10  房间"%net.members
 if active:refresh()
func _exit_tree():
 net.close()
