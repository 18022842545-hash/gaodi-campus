extends RefCounted
func run(g):
 g.warp(Vector3(-28,-72,0),0,0)
 var f=FileAccess.open(OS.get_environment("GAODI_TEST_DIR").path_join("walk11.txt"),FileAccess.WRITE)
 for j in range(170,-171,-1):
  var row=PackedByteArray()
  for i in range(-450,451):
   var h=g.ground.height(i,j)
   var p=Vector3(i,j,h)
   var z=g.surface(p,p)
   row.append(46 if z>-.01 and absf(z-h)<.13 else 35)
  f.store_line(row.get_string_from_ascii())
 f.close()
 print("GRID17 complete")
 g.get_tree().quit()