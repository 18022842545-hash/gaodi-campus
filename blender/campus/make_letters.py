"""Generate the local lettering library in Blender 5.3 background mode.

Blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P make_letters.py
Optional arguments after -- include --font <KaiTi path>, --kai-only and --out <output path>.
The script uses local installed fonts only. No outlines are embedded in its source or JSON.
"""
from pathlib import Path
import argparse, collections, math, os, sys, json
import bpy, bmesh
from mathutils import Vector, Euler
from math import sin, cos, pi
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--font',type=Path)
parser.add_argument('--kai-only',action='store_true')
parser.add_argument('--out',type=Path,default=here/'original_signs.blend')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background:raise RuntimeError('请在 Blender 后台运行，避免影响编辑中的工程。')
output=args.out.resolve()
if output.exists():raise FileExistsError('输出已存在，请指定新的 --out 位置或先备份现有文件。')
if output.suffix.lower()!='.blend':raise ValueError('输出文件扩展名应为 .blend')
spec=json.loads((here/'placement.json').read_text(encoding='utf8'))
assert spec['format']==1
fonts=Path(os.environ.get('WINDIR',os.environ.get('SystemRoot','.')))/'Fonts'
kai=(args.font or fonts/'simkai.ttf').resolve()
if not kai.is_file():raise FileNotFoundError('未找到本机楷体，请通过 --font 指定本地 simkai.ttf。')
bpy.ops.wm.read_factory_settings(use_empty=True)
regular=bpy.data.fonts.load(str(kai))
cursive=regular
if not args.kai_only and (fonts/'STXINGKA.TTF').is_file():
    cursive=bpy.data.fonts.load(str((fonts/'STXINGKA.TTF').resolve()))
print('MOTTO_FONT','KaiTi' if cursive==regular else 'STXingkai')
objects=set()
paints={}
def surface(code,srgb=False):
    k=(code,srgb)
    if k not in paints:
        m=bpy.data.materials.new('Letter pigment '+code)
        m.use_nodes=True
        rgb=tuple(v/255 for v in bytes.fromhex(code))
        m.diffuse_color=(*rgb,1.)
        bs=m.node_tree.nodes.get('Principled BSDF')
        linear=[((v+.055)/1.055)**2.4 if srgb else v**2.2 for v in rgb]
        bs.inputs['Base Color'].default_value=(*linear,1.)
        bs.inputs['Roughness'].default_value=.70
        bs.inputs['IOR'].default_value=1.49
        paints[k]=m
    return paints[k]
def save_group(name,coords,color,srgb=False):
    assert len(coords)>2 and len(coords)%3==0
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(coords,[],[(i,i+1,i+2) for i in range(0,len(coords),3)])
    geo.materials.append(surface(color,srgb));geo.update()
    obj=bpy.data.objects.new(name,geo);objects.add(obj)
    return obj
def outlines(ch,typeface,offset=0.,motto=False):
    cv=bpy.data.curves.new('Transient glyph','FONT')
    cv.body=ch;cv.font=typeface;cv.offset=offset
    cv.resolution_u=4 if motto else 3;cv.align_x='CENTER';cv.align_y='CENTER'
    cv.extrude=.055 if motto else .016
    if motto:cv.size=2.33;cv.bevel_depth=.055*.14;cv.bevel_resolution=1
    temp=bpy.data.objects.new('Transient glyph',cv)
    if motto:temp.rotation_euler=(pi/2,0,0)
    bpy.context.collection.objects.link(temp)
    bpy.context.view_layer.update()
    geo=temp.to_mesh();geo.calc_loop_triangles()
    coords=[tuple(geo.vertices[i].co) for t in geo.loop_triangles for i in t.vertices]
    dims=tuple(temp.dimensions)
    temp.to_mesh_clear();bpy.data.objects.remove(temp,do_unlink=True);bpy.data.curves.remove(cv)
    if not coords:raise RuntimeError('字体不含目标字符 '+ch)
    return coords,dims
def extents(points):
    return tuple((min(axis),max(axis)) for axis in zip(*points))
def fit(v,axis,dest):
    return dest[0]+(v-axis[0])/(axis[1]-axis[0])*(dest[1]-dest[0])
# Old signage is defined in local metres, with upright Z and a horizontal yaw.
groups=collections.defaultdict(list)
for r in spec['signs']:
    x,y,z=r['position'];theta=r['angle']
    text=r['text']
    result=groups[(r['part'],r['color'])]
    for k,ch in enumerate(text):
        pts,dims=outlines(ch,regular,r['offset'])
        scale=r['height']/max(.01,dims[1],.83*dims[0])
        advance=(k-(len(text)-1)*.5)*r['pitch']
        for u,t,v in pts:
            u=u*scale+advance;v*=scale
            result.append((x+u*cos(theta)+v*sin(theta),y+u*sin(theta)-v*cos(theta),(z+t*scale)*r['zscale']))
for (part,code),points in groups.items():
    save_group('Original | SM_'+part,points,code)
for r in spec['motto']:
    pts,_=outlines(r['text'],cursive,motto=True)
    if cursive==regular:
        prior=extents(pts)
        target=list(zip(*r['bounds']))
        pts=[tuple(fit(v,ax,dest) for v,ax,dest in zip(point,prior,target)) for point in pts]
    rot=Euler((pi/2,0.,r['angle']),'XYZ').to_matrix()
    o=save_group('Original motto | '+r['text'],[tuple(rot@Vector(p)) for p in pts],r['color'],True)
    o.location=r['position']
# The two rock inscriptions were originally raster textures. Shape generated outlines to the public stone meshes.
stone_names={r['surface'] for r in spec['stones']}
with bpy.data.libraries.load(str(here/'sitewide.blend'),link=False) as (src,dst):
    assert stone_names.issubset(src.objects)
    dst.objects=sorted(stone_names)
for o in dst.objects:bpy.context.collection.objects.link(o)
bpy.context.view_layer.update()
stones=collections.defaultdict(list)
for r in spec['stones']:
    rock=bpy.data.objects[r['surface']]
    pts,_=outlines(r['text'],cursive)
    axes=extents(pts);bounds=list(zip(*r['bounds']))
    for u,v,w in pts:
        x=fit(u,axes[0],bounds[0]);z=fit(v,axes[1],bounds[2])
        hit,p,_,_=rock.ray_cast((x-rock.location.x,-10.,z-rock.location.z),(0.,1.,0.))
        if not hit:raise RuntimeError('石刻超出石面 '+r['text'])
        y=rock.location.y+p.y-.0055-w*.225
        stones[r['surface']].append((x,y,z))
for i,part in enumerate(sorted(stones)):
    save_group('Original stone | conf_rock'+str(i),stones[part],'96291b')
assert len(objects)==len(groups)+len(spec['motto'])+len(stones)
assert all(o.type=='MESH' and not o.library for o in objects)
bpy.data.libraries.write(str(output),objects,compress=True)
print('LOCAL_LETTERS',len(objects),'objects',sum(len(r['text'])for section in ('signs','motto','stones')for r in spec[section]),'letters')
