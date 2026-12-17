"""Cycle-ready landscaping for the unmodified v22 architectural shot.
Keep the exact pruning scaffold of the original six trees. Plant species,
dimensions of individual leaves and understory are visual estimates.
"""
import bpy, time, random, math
import numpy as np
from mathutils import Vector as V
from math import sin, cos, pi

started = time.monotonic()
scene = bpy.context.scene
rng = random.Random(251218)
u = rng.uniform
nr = np.random.default_rng(889)
trees = sorted([o for o in scene.objects if o.name.startswith('Shade tree')], key=lambda a:a.name)
beds = [o for o in scene.objects if o.name.startswith('Groundcover')]
assert len(trees)==6 and len(beds)==2 and all(len(o.data.vertices)==120458 for o in trees)

def material(label, color, rough=.6):
    m=bpy.data.materials.new(label)
    m.use_nodes=True
    n=m.node_tree.nodes
    p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough
    return m,n,p,m.node_tree.links.new

wood,n,p,link=material('Grove | ridged bark',(.058,.046,.033),.85)
pt=n.new('ShaderNodeNewGeometry').outputs['Position']
stretch=n.new('ShaderNodeVectorMath')
stretch.operation='MULTIPLY'
link(pt,stretch.inputs[0])
stretch.inputs[1].default_value=(1,1,.23)
def noise(x,scale,distortion):
    a=n.new('ShaderNodeTexNoise')
    link(x,a.inputs['Vector'])
    a.inputs['Scale'].default_value=scale
    a.inputs['Detail'].default_value=5.5
    a.inputs['Distortion'].default_value=distortion
    return a.outputs['Fac']
def ramp(value,pairs):
    a=n.new('ShaderNodeValToRGB')
    link(value,a.inputs[0])
    cr=a.color_ramp
    cr.elements.remove(cr.elements[1])
    for i,(t,c) in enumerate(pairs):
        e=cr.elements.new(t) if i else cr.elements[0]
        e.position=t
        e.color=(*c,1)
    return a.outputs['Color']
coarse=noise(pt,5,.31)
furrow=noise(stretch.outputs[0],45,.38)
mottle=ramp(coarse,[(.32,(.029,.022,.014)),(.49,(.076,.060,.043)),(.59,(.113,.101,.074)),(.635,(.16,.155,.129)),(.69,(.092,.095,.065))])
fissure=ramp(furrow,[(.30,(.11,)*3),(.445,(.39,)*3),(.50,(.84,)*3),(.65,(1.,)*3)])
mix=n.new('ShaderNodeMixRGB')
mix.blend_type='MULTIPLY'
mix.inputs[0].default_value=.92
link(mottle,mix.inputs[1])
link(fissure,mix.inputs[2])
link(mix.outputs[0],p.inputs['Base Color'])
bump=n.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.65
bump.inputs['Distance'].default_value=.009
link(fissure,bump.inputs['Height'])
link(bump.outputs[0],p.inputs['Normal'])

leafm=[]
for i,c in enumerate([(.020,.053,.013),(.027,.081,.019),(.046,.119,.021),(.082,.167,.033),(.133,.215,.040),(.202,.256,.051),(.174,.089,.028)]):
    m,n,p,link=material('Grove | leaf %02d'%i,c,.43)
    p.inputs['IOR'].default_value=1.41
    mix=n.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=.31
    t=n.new('ShaderNodeBsdfTranslucent')
    t.inputs[0].default_value=(c[0]*1.65,c[1]*1.64,c[2]*1.2,1)
    link(p.outputs[0],mix.inputs[1])
    link(t.outputs[0],mix.inputs[2])
    link(mix.outputs[0],n.get('Material Output').inputs[0])
    leafm.append(m)

counts=[]
def emit(label, v, f, materials, idx=None):
    mesh=bpy.data.meshes.new(label)
    for m in materials:mesh.materials.append(m)
    if isinstance(v,np.ndarray):
        mesh.vertices.add(len(v))
        mesh.vertices.foreach_set('co',v.astype('f').ravel())
        mesh.loops.add(f.size)
        mesh.loops.foreach_set('vertex_index',f.astype('i').ravel())
        mesh.polygons.add(len(f))
        mesh.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
        mesh.polygons.foreach_set('material_index',idx.astype('i'))
        mesh.update(calc_edges=True)
    else:mesh.from_pydata(v,[],f)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype='?'))
    mesh.update()
    ob=bpy.data.objects.new(label,mesh)
    scene.collection.objects.link(ob)
    counts.append(len(mesh.loops)-2*len(mesh.polygons))

def blades(label,points,dirs,shades,under=False):
    # Elliptic blades with a raised midrib, rolled sides, drooping tips.
    a=np.asarray(points,dtype='f')
    d=np.asarray(dirs,dtype='f')
    N=len(a)
    lengths=np.linalg.norm(d,axis=1,keepdims=True)
    z=np.array([0,0,1],dtype='f')
    lateral=np.cross(z,d)
    lateral[:,2]=nr.uniform(-.46,.46,N)*lengths[:,0]
    lateral*=nr.uniform(.18,.261,(N,1))*(1.13 if under else 1)
    top=np.cross(d,lateral)
    top/=np.maximum(1e-8,np.linalg.norm(top,axis=1,keepdims=True))
    bow=top*lengths*nr.uniform(.043,.146,(N,1))
    cup=top*lengths*nr.uniform(-.05,.062,(N,1))
    v=np.empty((N,11,3),dtype='f')
    v[:,0]=a
    v[:,10]=a+d
    for j,t,w in [(1,.235,.65),(4,.54,1.),(7,.804,.76)]:
        mid=a+d*t+bow*(4*t*(1-t))
        v[:,j]=mid-lateral*w+cup*w
        v[:,j+1]=mid+top*lengths*.009
        v[:,j+2]=mid+lateral*w+cup*w
    proto=np.array([(0,1,2),(0,2,3),(1,4,5),(1,5,2),(2,5,6),(2,6,3),
                    (4,7,8),(4,8,5),(5,8,9),(5,9,6),(7,10,8),(8,10,9)],dtype='i')
    f=proto[None]+np.arange(N,dtype='i')[:,None,None]*11
    emit(label,v.reshape((-1,3)),f.reshape((-1,3)),leafm,np.repeat(shades,12))

def tube(path,radii,sides):
    first=len(vs)
    phase=u(0,6.28)
    for j,pt in enumerate(path):
        tangent=(path[min(len(path)-1,j+1)]-path[max(0,j-1)]).normalized()
        if j==0:axis=tangent.orthogonal().normalized()
        else:axis=(axis-tangent*axis.dot(tangent)).normalized()
        lateral=tangent.cross(axis)
        k=len(vs)
        for i in range(sides):
            th=2*pi*i/sides
            scale=1.+.047*cos(3*th+phase)+.034*sin(5*th+phase+.09*j)
            if sides>=20:scale+=.106*cos(7*th+.14*j+phase)*math.exp(-.4*j)
            vs.append(pt+(cos(th)*axis+sin(th)*lateral)*(radii[j]*scale))
            if j:
                h=(i+1)%sides
                fs.append((k+i-sides,k+h-sides,k+h,k+i))
    fs.append(tuple(first+i for i in reversed(range(sides))))
    fs.append(tuple(k+i for i in range(sides)))

def tree(o):
    # Source order is trunk, branching pairs, terminal shoots, then old blades.
    src=np.empty((len(o.data.vertices),3),dtype='f')
    o.data.vertices.foreach_get('co',src.ravel())
    def center(k):return V(src[k:k+7].astype('d').mean(axis=0))
    A=center(0)
    B=center(7)
    phi=u(0,2*pi)
    def sway(t):
        return V((.071*sin(2*pi*t+phi),.049*sin(3*pi*t+phi),0))*sin(pi*t)
    pts=[A.lerp(B,t/15)+sway(t/15) for t in range(16)]
    tube(pts,[.206-.065*(j/15)+.148*math.exp(-j*.97)+.036*math.exp(-((j-12)/1.6)**2) for j in range(16)],24)
    pos,dirs,colors=[],[],[]
    def arm(k,depth):
        a,c,b=center(k),center(k+7),center(k+21)
        if depth==0:a+=sway((a.z-A.z)/(B.z-A.z))
        k+=28
        radius=.087*.56**depth
        bend=(c-(a+b)/2)*1.65
        path=[]
        steps=[10,7,5,4][depth]
        for j in range(steps+1):
            t=j/steps
            path.append(a.lerp(b,t)+bend*(2*t*(1-t))+V((0,0,-.034*sin(2*pi*t)/(1+depth))))
        tube(path,[radius*(1.01-.42*j/steps+.27*math.exp(-j*.99)) for j in range(steps+1)],[14,10,7,5][depth])
        if depth<3:
            for _ in range(3):k=arm(k,depth+1)
        else:
            for _ in range(13):
                p,q=center(k),center(k+7)
                m=p.lerp(q,.49)+V((u(-.028,.028),u(-.028,.028),u(-.035,.042)))
                tube([p,m,q],[.0054,.0035,.00085],3)
                base=rng.choice((1,1,2,2,2,3,3))
                for j in range(8):
                    slot=k+14+j*5
                    t=(j+.3)/8
                    pos.append(p.lerp(m,2*t) if t<.5 else m.lerp(q,2*t-1))
                    dirs.append((src[slot+4]-src[slot])*u(.79,1.06))
                    colors.append(min(5,max(0,base+(j>=6)+rng.choice((-1,0,0,0,1)))) if rng.random()>.009 else 6)
                k+=54
        return k
    k=14
    for _ in range(6):k=arm(k,0)
    assert k==len(src)
    emit('Grove | scaffold',vs,fs,[wood])
    blades('Grove | broadleaf canopy',pos,dirs,colors)

def bed(side):
    pos,dirs,colors=[],[],[]
    for j in range(1050):
        x=u(-308.23,-287.79)
        y=119+side*u(7.81,12.52)
        a=V((x,y,.311))
        phase=u(0,2*pi)
        mound=.29+.046*sin(1.94*x+y)+.031*cos(3*y-x)+u(-.048,.053)
        tone=rng.choice((0,1,1,1,2,2))
        for s in range(4):
            ang=s*2.4+phase
            reach=u(.065,.195)
            b=a+V((cos(ang)*reach,sin(ang)*reach,mound*u(.66,1.06)))
            tube([a,b],[.0046,.0016],3)
            for i in range(8):
                f=.2+.8*(i+.4)/8
                theta=ang+i*2.399+u(-.33,.33)
                length=u(.085,.159)
                pos.append(a.lerp(b,f))
                dirs.append(V((cos(theta),sin(theta),u(-.68,.28)+f*.58))*length)
                colors.append(max(0,min(5,tone+(i>=4)+(i>=7)+rng.choice((-1,0,0,0,1)))))
    emit('Grove | rooted shoots',vs,fs,[wood])
    blades('Grove | hedge',pos,dirs,colors,True)

def canopy_boxes():
    # Flowering vine on the entrance awning, based on photo 25. Soil top 3.565 m.
    # Evergreen stems with short flowering spurs and three bracts per bloom.
    for i,colour in enumerate([(.348,.014,.071),(.548,.029,.133),(.763,.092,.237),(.80,.59,.27)]):
        m,n,p,link=material('Grove | bract %d'%i,colour,.52)
        leafm.append(m)
    pos,dirs,colors=[],[],[]
    def add(a,b,i):
        pos.append(a)
        dirs.append(b)
        colors.append(i)
    for j in range(30):
        y=114.93+j*.281+u(-.038,.038)
        a=V((-305.98+u(-.03,.03),y,3.547))
        h=u(.29,.435)+.064*cos(3.65*y)
        if 116.73<y<121.33:continue
        end=a+V((u(-.04,.048),u(-.048,.048),.117))
        tube([a,end],[.013,.009],7)
        bloom=j in [0,1,3,6,7,10,14,20,22,23,27,28,29]
        for s in range(11):
            ang=s*2.4+j
            b=a+V((cos(ang)*u(.06,.214),sin(ang)*u(.08,.223),h*u(.71,1.127)))
            mid=end.lerp(b,.45)+V((u(-.033,.033),u(-.045,.045),u(-.021,.016)))
            tube([end,mid,b],[.0047,.0029,.0009],4)
            for i in range(13):
                f=(i+.25)/13
                theta=ang+i*2.399+u(-.41,.41)
                length=u(.058,.109)
                origin=end.lerp(mid,2*f) if f<.5 else mid.lerp(b,2*f-1)
                add(origin,V((cos(theta),sin(theta),u(-.72,.78)))*length,
                    rng.choice((0,1,1,2,2,3))+(i>=9))
            if bloom and s in (1,4,7,10):
                for flower in range(6):
                    spin=flower*2.399+ang
                    centre=b+V((.033*cos(spin),.034*sin(spin),u(.003,.039)))
                    tube([b,centre],[.0015,.0011],3)
                    for petal in range(3):
                        d=spin+petal*2*pi/3
                        add(centre,V((cos(d),sin(d),u(.16,1.14)))*u(.026,.041),
                            rng.choice((7,8,8,9)))
                    add(centre,V((.006,0,.014)),10)
    emit('Grove | Bougainvillea stems',vs,fs,[wood])
    blades('Grove | Bougainvillea',pos,dirs,colors,True)

for o in trees:
    vs,fs=[],[]
    tree(o)
for side in [-1,1]:
    vs,fs=[],[]
    bed(side)
vs,fs=[],[]
canopy_boxes()
for o in trees+beds:
    data=o.data
    bpy.data.objects.remove(o,do_unlink=True)
    if not data.users:bpy.data.meshes.remove(data)
vs.clear()
fs.clear()
print('GROVE',len(counts),'objects',sum(counts),'triangles',round(time.monotonic()-started,2),'sec',flush=True)
