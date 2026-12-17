extends RefCounted
const P=preload("res://cast9.gd")
const B=preload("res://boundary17.gd")
var jacket
var patrol
func build(a,i,s):
 patrol=a
 var base=Node3D.new()
 a.add_child(base)
 var n=B.v(s.n)
 var bay=B.v(s.bay)
 base.position=a.world(bay)
 base.rotation.y=-atan2(n.x,n.y)
 var rack=Node3D.new()
 base.add_child(rack)
 if s.gate:
  for x in [-.84,.84]:
   for z in [.57,1.11]:
    P.shape(rack,Vector3(x,.517,z),Vector3(.05,1.034,.05),"25444c")
  for y in [.26,.855]:
   P.shape(rack,Vector3(0,y,.84),Vector3(1.78,.065,.62),"c69b74")
   P.shape(rack,Vector3(0,y+.066,.549),Vector3(1.78,.101,.048),"30565d")
   for x in [-.57,-.22,.22,.57]:
    if x==-.22 and y>.8:continue
    var bag=a.bag(rack)
    bag.position=Vector3(x,y+.29,.91)
    for piece in bag.get_children():
     piece.position+=bag.position
     piece.reparent(rack,false)
    bag.free()
  P.shape(rack,Vector3(-1.24,1.77,.61),Vector3(.08,3.54,.08),"485958")
  P.shape(rack,Vector3(-.88,3.5,.61),Vector3(.84,.073,.08),"485958")
  P.shape(rack,Vector3(-.44,3.43,.69),Vector3(.22,.184,.415),"edefe8").rotation.x=.46
  P.shape(rack,Vector3(-.44,3.34,.878),Vector3(.173,.128,.056),"202e37").rotation.x=.46
 patrol.g.boundary17.merge(rack,125.)
 var led=P.shape(rack,Vector3(-1.24,3.57,.61),Vector3(.116,.12,.119),"e42e2c")
 led.visible=s.gate
 led.material_override.emission_enabled=true
 led.material_override.emission=Color("ff3213")
 var courier=a.g.crowd._person(base,0,1)
 courier.sk.scale=Vector3.ONE*1.108
 courier.sk.rotation.y=PI+(.0 if s.gate else .17)
 courier.sk.position=Vector3(-.21,0,-.657 if not s.gate else -1.07)
 courier.sk.position.y=a.world(bay+n*absf(courier.sk.position.z)).y-base.position.y
 if not s.gate:
  var top=maxf(courier.sk.position.y,.175-base.position.y)
  var step=top-courier.sk.position.y
  if step>.003:
   P.shape(base,Vector3(-.21,top-.5*step,-.726),Vector3(1.68,step,1.04),"b4aca1")
  courier.sk.position.y=top
 if not jacket:
  jacket=a.g.crowd.mat.duplicate()
  var sh=Shader.new()
  sh.code=jacket.shader.code.replace("float tag=COLOR.a;","float tag=COLOR.a;\n if (tag>.669 && tag<.76) {float seam=smoothstep(.008,.015,abs(loc.x));float stripe=1.-smoothstep(.007,.012,abs(loc.y-.771));paint=mix(vec3(.025,.042,.063),mix(vec3(.033,.26,.235),vec3(.54,.65,.622),stripe),seam);if(abs(loc.x)>.326)paint=vec3(.037,.07,.083);} else if(tag>.76 && tag<.8){paint=vec3(.043,.059,.074);}")
  jacket.shader=sh
 courier.model.material_override=jacket
 var cap=Node3D.new()
 courier.sk.add_child(cap)
 var dome=MeshInstance3D.new()
 var shell=SphereMesh.new()
 shell.radius=.211
 shell.height=.158
 shell.is_hemisphere=true
 dome.mesh=shell
 dome.scale=Vector3(.93,1.,1.11)
 var finish=StandardMaterial3D.new()
 finish.albedo_color=Color("d8e1d7")
 finish.roughness=.33
 dome.material_override=finish
 cap.add_child(dome)
 for j in 2:
  var rim=P.shape(cap,Vector3(0,.004+j*.018,-.013),Vector3(.397-.006*j,0,.021),"294744" if j==0 else "9abeb1",true)
  rim.rotation.x=0
  rim.scale.z=1.24
 for side in [-1.,1.]:
  P.shape(cap,Vector3(side*.168,-.051,.016),Vector3(.033,.145,.063),"304648").rotation.x=-.16
 var parcel=a.bag(base)
 parcel.visible=false
 var slot=[base,led,bay,parcel,courier,cap,n]
 a.stalls.append(slot)
 pose_courier(slot,0.,Vector3.ZERO)
func pose_courier(st,weight,grip):
 var a=st[4]
 patrol.g.crowd._pose(a,patrol.pos.distance_squared_to(st[2])*8.,true)
 var sk=a.sk
 st[5].position=P.pivot(sk,2,Vector3(0,1.359,-.033))
 st[5].quaternion=sk.get_bone_pose_rotation(2)
 if weight>0.:arm(sk,grip,weight)
# Place the same point on each palm on one of the two ends of the handle.
# Upper arm, forearm, wrist helper and palm are independently skinned in this rig.
func arm(sk,point,w,right=false):
 var sign1=1. if right else -1.
 var end=sk.to_local(point)
 var shoulder=Vector3(.278*sign1,.98,0)
 var elbow=Vector3(.362*sign1,.748,0)
 var hand=Vector3(.369*sign1,.465,-.033)
 var start=P.pivot(sk,10,shoulder)
 var mid=start.lerp(end,.497)+Vector3(.078*sign1,-.012,-.065)
 for bone in ([13,14,15,17] if right else [10,11,12,16]):
  var upper=bone==10 or bone==13
  var q=Quaternion(((elbow-shoulder) if upper else (hand-elbow)).normalized(),((mid-start) if upper else (end-mid)).normalized())
  var src=shoulder if upper else hand
  var dst=start if upper else end
  var old=P.pivot(sk,bone,src)
  var rot=sk.get_bone_pose_rotation(bone).slerp(q,w).normalized()
  sk.set_bone_pose_rotation(bone,rot)
  sk.set_bone_pose_position(bone,old.lerp(dst,w)-rot*src)
func pass_bag(a,st,t,gate):
 # t=0 is the exact moment when both palms hold the same handle.
 var base=st[0]
 var give=smoothstep(-1.43,-.68,t)*(1.-smoothstep(.33,1.01,t))
 var receive=smoothstep(-.89,-.06,t)*(1.-smoothstep(.64,1.28,t))
 var link=Vector3(-.175,1.153,1.036) if gate else Vector3(0.,1.37-base.position.y,0.)
 var pos=link
 if t<0. and not gate:
  var u=smoothstep(-1.38,-.08,t)
  pos.z=lerpf(-.59,0.,smoothstep(.32,1.,u))
  pos.y=lerpf(.965,link.y,smoothstep(.0,.61,u))
 elif t>0.:
  var u=smoothstep(.075,.67,t)
  pos.z=lerpf(link.z,1.364 if gate else .566,u)
  pos.y=lerpf(link.y,.962,smoothstep(.55,1.,u))
  pos.x=lerpf(link.x,-.165 if gate else .31,u if gate else smoothstep(.53,1.,u))
 var world=base.to_global(pos)
 # Each palm reaches the handle on its own side of the fence.
 var grip=Vector3(.046,0.,0.) if gate else Vector3(.014,0.,-.135)
 var axis=base.global_basis*grip
 var sk=a.body.sk
 var giver_target=world+axis
 if t>.075:
  giver_target=base.to_global(link+grip+Vector3(0,0,-.45*smoothstep(.075,.50,t)))
 pose_courier(st,0. if gate else give,giver_target)
 var target=world-axis
 if not gate and t<0.:
  target=base.to_global(link-grip+Vector3(0.,0.,.36*(1.-smoothstep(-.58,-.06,t))))
 arm(sk,target,receive,not gate)
 var local_hand=P.pivot(sk,12 if gate else 15,Vector3(-.369 if gate else .369,.465,-.033))
 var carry=sk.to_global(local_hand)+axis
 if t<-.12 and not gate:
  var giver=st[4].sk
  world=giver.to_global(P.pivot(giver,12,Vector3(-.369,.465,-.033)))-axis
 if t>.64:world=carry-axis*smoothstep(.65,1.28,t)
 a.parcel.global_position=world
 a.parcel.global_basis=base.global_basis
 a.parcel.visible=true
 if absf(t)<.04:
  a.grip=carry.distance_to(world)
  if not gate:a.grip=maxf(a.grip,st[4].sk.to_global(P.pivot(st[4].sk,12,Vector3(-.369,.465,-.033))).distance_to(world+axis))