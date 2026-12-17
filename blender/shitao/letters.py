from pathlib import Path
import os
def letters(s,red):
 import bpy
 file=Path(os.environ.get('CAMPUS_KAITI','C:/Windows/Fonts/simkai.ttf'))
 if not file.exists():
  print('No local KaiTi installed. Leave the facade clear.',flush=True);return
 font=bpy.data.fonts.load(str(file),check_existing=True)
 for j,ch in enumerate('师陶苑'):
  cv=bpy.data.curves.new('letter','FONT');cv.body=ch;cv.font=font;cv.resolution_u=3;cv.extrude=.016;cv.align_x='CENTER';cv.align_y='CENTER'
  ob=bpy.data.objects.new('glyph',cv);s.collection.objects.link(ob);bpy.context.view_layer.update()
  mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
  scale=.754/max(.01,ob.dimensions.y,.83*ob.dimensions.x)
  for v in mesh.vertices:
   u,t,w=v.co*scale;v.co=(-308.97+w,119.03+u+(j-1)*1.38,4.018+t)
  mesh.update();mesh.materials.append(red)
  glyph=bpy.data.objects.new('Original inscription',mesh);s.collection.objects.link(glyph)
  bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(cv)
 bpy.data.fonts.remove(font)
