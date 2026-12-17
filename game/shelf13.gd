extends RefCounted
# The six book indices are stable IDs shared by the shelf labels and BOOKS.
# One bit per visited page. A bookmarked page can be revisited independently
# of the last reading position or the story's paper clue.
const BOOK_COUNT=6
const PAGES=4
const FILE="gaodi_reading13_%d.json"
var last=-1
var pages=[0,0,0,0,0,0]
var seen=[0,0,0,0,0,0]
var marks=[0,0,0,0,0,0]
var revision=0
var folder=""
var failed=false

func bit_count(mask:int)->int:
 var n=0
 for j in PAGES:
  if mask&(1<<j):n+=1
 return n

func total(values)->int:
 var n=0
 for mask in values:n+=bit_count(mask)
 return n

func marked(i,j)->bool:
 return (marks[i]&(1<<j))!=0

func next_mark(i,j)->int:
 var n=BOOK_COUNT*PAGES
 for step in range(1,n+1):
  var at=(i*PAGES+j+step)%n
  if marked(at/PAGES,at%PAGES):return at
 return -1

func visit(i,j):
 if last==i and pages[i]==j and not failed:return
 last=i
 pages[i]=j
 seen[i]|=1<<j
 save()

func pin():
 if last<0:return
 marks[last]^=1<<pages[last]
 save()

func valid_int(v,limit):
 return (v is int or v is float) and v>=0 and v<limit and v==floorf(v)

func valid(d):
 if not d is Dictionary or not valid_int(d.get("version"),2) or d.version!=1:return false
 if not valid_int(d.get("revision"),2147483647) or d.revision==0 or not valid_int(d.get("last"),BOOK_COUNT):return false
 for field in ["pages","seen","marks"]:
  if not d.get(field) is Array or d[field].size()!=BOOK_COUNT:return false
  for v in d[field]:
   if not valid_int(v,PAGES if field=="pages" else (1<<PAGES)):return false
 if d.seen[int(d.last)]==0:return false
 for i in BOOK_COUNT:
  var mask=int(d.seen[i])
  if (mask&int(d.marks[i]))!=int(d.marks[i]):return false
  if mask==0 and d.pages[i]!=0:return false
  if mask!=0 and not (mask&(1<<int(d.pages[i]))):return false
 return true

func restore(base):
 folder=base
 if base.is_empty():return
 for slot in 2:
  var path=base.path_join(FILE%slot)
  if not FileAccess.file_exists(path):continue
  var f=FileAccess.open(path,FileAccess.READ)
  if f==null or f.get_length()>8192:continue
  var json=JSON.new()
  var err=json.parse(f.get_as_text())
  f.close()
  if err!=OK or not valid(json.data):continue
  var d=json.data
  if int(d.revision)<=revision or int(d.revision)%2!=slot:continue
  revision=int(d.revision)
  last=int(d.last)
  for i in BOOK_COUNT:
   pages[i]=int(d.pages[i])
   seen[i]=int(d.seen[i])
   marks[i]=int(d.marks[i])

func save():
 if folder.is_empty():return
 var serial=revision+1
 var data={"version":1,"revision":serial,"last":last,"pages":pages,"seen":seen,"marks":marks}
 # A partial write cannot damage the other slot. Retry the same slot on failure.
 var f=FileAccess.open(folder.path_join(FILE%(serial%2)),FileAccess.WRITE)
 failed=true
 if f:
  var raw=JSON.stringify(data)
  f.store_string(raw)
  f.flush()
  failed=f.get_error()!=OK or f.get_position()!=raw.length()
  f.close()
  if not failed:revision=serial
