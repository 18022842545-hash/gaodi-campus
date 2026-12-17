"""Check the actual dorm .blend in read-only mode. No saving."""
import bpy, json
from mathutils import Vector
from pathlib import Path
objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]
def find(prefix):
    return [o for o in objects if o.name.startswith(prefix)]
def center(o):
    return list(round(v,3) for v in o.matrix_world @ (sum((Vector(p) for p in o.bound_box),Vector())/8))
def one(label):
    found=find(label)
    assert len(found)==1,(label,[o.name for o in found])
    return center(found[0])
beds=find('Mattress_')
fans=find('Fan_')
threshold=one('Threshold_Balcony')[1]
sink=one('Washstand')
wc=one('Toilet')
assert len(beds)==8 and len({tuple(center(o)) for o in beds})==8
assert fans and all(center(o)[2]>2 for o in fans)
assert min(wc[1],sink[1])>threshold>max(center(o)[1] for o in beds)
result=dict(blend=Path(bpy.data.filepath).name, beds={o.name:center(o) for o in beds}, fans={o.name:center(o) for o in fans},balcony_threshold_y=threshold,washstand=sink,toilet=wc)
import struct
glb=Path(bpy.data.filepath).with_suffix('.glb')
with glb.open('rb') as f:
    magic,version,total,n,kind=struct.unpack('<4sIII4s',f.read(20))
    assert magic==b'glTF' and version==2 and total==glb.stat().st_size and kind==b'JSON'
    nodes=json.loads(f.read(n))['nodes']
names={node.get('name') for node in nodes if 'mesh' in node}
required={o.name for o in beds+fans}|{'Toilet','Washstand','Threshold_Balcony'}
assert not required-names,required-names
result['exported']=sorted(required)
print('DORM PASS',result)
