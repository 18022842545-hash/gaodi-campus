extends Node
var link=preload("res://link10.gd").new()
var was=0
var test=false
func _ready():
 var ip="127.0.0.1"
 for arg in OS.get_cmdline_user_args():
  if arg.begins_with("--bind="):ip=arg.trim_prefix("--bind=")
  if arg=="--room-smoke":test=true
 if test:ip="127.0.0.1"
 if not ip.is_valid_ip_address() or ip.contains(":") or not link.serve(ip,"526814" if test else link.new_invite(),0 if test else link.PORT):
  printerr("Room unavailable")
  get_tree().quit(2)
  return
 if test:
  print("ROOM SERVICE SMOKE OK LOCAL ONLY")
  get_tree().quit(0)
  return
 print("Campus / UDP ",ip,":",link.host.get_local_port(),"   room code ",link.invite)
func _process(dt):
 link.server_step(minf(dt,.25))
 if was!=link.places.size():
  was=link.places.size()
  print("Online ",was,"/8")
func _exit_tree():
 link.close()
