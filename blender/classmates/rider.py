"""Build the live ride model with the same pond mascot as the campus."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import school as pond
import bpy
src=(root/'patrol_model.py').read_text(encoding='utf8')
# All source is from the local, original vehicle. Keep chassis and rotating wheels.
src=src[:src.index("group='rider'")].replace("bpy.ops.wm.read_factory_settings(use_empty=True)","")+"""
group='rider'
yellow='bed943'
for k in [-1,1]:
 x=k*.156
 oval((x,.164,.365),(.093,.16,.074),ink)
 oval((x,.162,.351),(.097,.166,.043),'414c59')
 pipe((x,.135,.37),(x,.213,.646),.085,navy,.099)
 oval((x,.211,.65),(.10,.103,.1),navy)
 pipe((x,.21,.66),(.126*k,-.231,.795),.096,navy,.124)
 oval((k*.129,-.181,.788),(.12,.155,.133),navy)
oval((0,-.224,.82),(.221,.181,.158),navy)
loft('Jacket',[(.778,0,-.229,.18,.155),(.867,0,-.219,.221,.179),(1.,0,-.185,.239,.192),(1.146,0,-.153,.226,.166),(1.262,0,-.116,.202,.154),(1.303,0,-.088,.133,.093)],cloth,.94)
loft('Collar',[(1.24,0,-.11,.173,.16),(1.286,0,-.067,.197,.204),(1.327,0,-.065,.19,.197)],navy,.96)
loft('Vest',[(.84,0,-.214,.228,.186),(.921,0,-.203,.24,.195),(1.,0,-.186,.245,.202),(1.143,0,-.149,.238,.18),(1.26,0,-.119,.216,.167),(1.297,0,-.103,.156,.126)],yellow,.90)
for z,y,w,d in [(.91,-.205,.245,.199),(.999,-.186,.251,.208)]:
 loft('Reflective band',[(z,0,y,w,d),(z+.035,0,y+.01,w,d)],silver,.89)
block((0,-.320,1.171),(.333,.03,.142),ink,.012,-.294)
pipe((0,-.029,.85),(0,.046,1.242),.014,navy)
for s in [-1,1]:
 pipe((s*.134,.0,.95),(s*.147,.011,1.224),.022,silver)
 pipe((s*.201,-.13,1.16),(s*.288,.021,.992),.091,cloth,.078)
 oval((s*.212,-.109,1.163),(.102,.114,.105),cloth)
 oval((s*.286,.022,.986),(.082,.09,.081),cloth)
 pipe((s*.285,.037,.981),(s*.29,.242,1.033),.078,navy,.054)
 pipe((s*.29,.159,1.015),(s*.29,.196,1.023),.068,silver)
 oval((s*.289,.253,1.051),(.075,.078,.058),'ffcc48')
 for j in range(3):oval((s*(.247+.038*j),.285,1.04),(.029,.041,.044),'ffda54')
 block((s*.102,.032,1.133),(.121,.047,.083),ink,.014)
 block((s*.102,.054,1.144),(.095,.012,.014),silver,.002)
# White rounded bicycle helmet with visor and two-tone reflective stripe.
oval((0,-.138,1.643),(.257,.207,.161),white)
loft('Helmet rim',[(1.616,0,-.108,.257,.223),(1.655,0,-.112,.266,.225),(1.694,0,-.119,.263,.218),(1.723,0,-.124,.246,.21)],'eef3fb',.91)
loft('Helmet stripe',[(1.656,0,-.112,.268,.231),(1.686,0,-.118,.267,.227)],'23548b',.9)
oval((0,.041,1.663),(.261,.175,.026),'203756',-.011)
oval((0,.11,1.707),(.049,.012,.045),'23406c')
oval((0,.123,1.709),(.03,.008,.029),'ffdd64')
for s in [-1,1]:
 oval((s*.225,-.121,1.557),(.042,.104,.117),'224475')
 oval((s*.255,-.12,1.563),(.018,.064,.068),'4368ad')
 oval((s*.267,-.112,1.56),(.012,.043,.047),white)
for k in range(-1,2):oval((k*.073,-.159,1.797-abs(k)*.008),(.016,.061,.008),ink)
""" + src[src.index('# Rear lamp'):]
src=src.replace("with (P/'online/scooter11.meshdata').open('wb') as f:", """pond.make_scene=True
pond.collection=bpy.data.collections.new('Pond rider / face')
bpy.context.scene.collection.children.link(pond.collection)
pond.lod=0
pond.data.clear()
pond.offsetX=0
pond.offsetY=0
pond.head(8)
# Permanently closed on the static helmeted face. Skip teeth and throat entirely.
pond.data[0][0][:]=pond.closed_head[0][:len(pond.data[0][0])]
pond.data[0][1][:]=pond.closed_head[1][:len(pond.data[0][1])]
from eyes16 import helmet
helmet(pond)
for face in pond.collection.objects:
 face.scale=(1.,1.,1.)
 face.location=(0,-.073,.236)
v,n,c,b,w,fcs=pond.combined()
idx=fcs[:,::-1].reshape(-1)
c[:,3]=1
batches['rider'].append((v[idx]+[0,-.073,.236],n[idx],c[idx]))
with (P/'build/scooter11.meshdata').open('wb') as f:""")
src=src.replace("if ob['group'] in", "if ob.get('group') in").replace('Patrol11.blend','PondPatrol.blend')
exec(compile(src,'vehicle-generator','exec'))
