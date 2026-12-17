extends RefCounted
const Race=preload("res://race14.gd")
var courses=[]
var letters=[]
var skipped=0
var choice=0

static func plain(value,limit):
 if not value is String or value.is_empty() or value.length()>limit or value.strip_edges().is_empty():return false
 for i in value.length():
  var c=value.unicode_at(i)
  if c<32 or (c>=127 and c<=159) or (c>=0x2028 and c<=0x202e) or (c>=0x2066 and c<=0x2069):return false
 return true

func add(data):
 if not data is Dictionary or data.size()!=3 or not plain(data.get("title"),12):return false
 if data.get("type")=="race":
  var route=data.get("route")
  if not route is Array or route.size()>Race.LIMIT:return false
  var indices=PackedByteArray()
  for stop in route:
   if not stop is String:return false
   var i=Race.LABELS.find(stop)
   if i<0:return false
   indices.append(i)
  if not Race.valid(indices):return false
  courses.append({"title":data.title,"route":indices})
  return true
 if data.get("type")=="letter":
  var lines=data.get("lines")
  if not lines is Array or lines.size()<1 or lines.size()>2:return false
  for line in lines:
   if not plain(line,32):return false
  letters.append({"title":data.title,"lines":lines})
  return true
 return false

func read_all():
 var root=OS.get_executable_path().get_base_dir()
 if not OS.has_feature("template"):
  root=ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir()
 var path=root.path_join("mods")
 var folder=DirAccess.open(path)
 if folder!=null:
  var names=folder.get_files()
  names.sort()
  var count=0
  for file in names:
   if file.get_extension().to_lower()!="json":continue
   count+=1
   if count>64 or folder.is_link(file):
    skipped+=1
    continue
   var f=FileAccess.open(path.path_join(file),FileAccess.READ)
   if f==null or f.get_length()>8192:
    skipped+=1
    continue
   var parser=JSON.new()
   if parser.parse(f.get_as_text().trim_prefix("\ufeff"))!=OK or not add(parser.data):skipped+=1
 if courses.is_empty():
  courses.append({"title":"放学后去吹风","route":PackedByteArray([2,3,4,5])})
 print("COMMUNITY14 races=",courses.size()," letters=",letters.size()," skipped=",skipped)

func title_for(route):
 for course in courses:
  if course.route==route:return course.title
 return "房主的路线"
