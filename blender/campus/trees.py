"""Aerial canopies in metres. Place groves.json next to this script.
Coordinates from the v23 game, including its estimated tree sites. The four
trees in front of Shitao are geometry in the architecture package. Plant
shapes are stylised botanical approximations for distant cameras only.
"""
import bpy,json,random,time,math
from pathlib import Path
from mathutils import Vector as V
from math import sin,cos,tau,sqrt
start=time.monotonic()
rows=json.loads(Path(__file__).with_name('groves.json').read_bytes())
assert len(rows)==len({tuple(p[1:3]) for p in rows})==2009
scene=bpy.context.scene
group=bpy.data.collections.new('Campus | Living landscape')
scene.collection.children.link(group)
m=bpy.data.materials.new('Small leaves & branches | aerial')
m.use_nodes=True
nodes=m.node_tree.nodes
link=m.node_tree.links.new
p=nodes.get('Principled BSDF')
p.inputs['Roughness'].default_value=.78
p.inputs['Specular IOR Level'].default_value=.17
tone=nodes.new('ShaderNodeVertexColor')
tone.layer_name='Season'
instance=nodes.new('ShaderNodeObjectInfo')
gain=nodes.new('ShaderNodeValToRGB')
ramp=gain.color_ramp
ramp.elements[0].color=(.70,.80,.87,1.)
ramp.elements[1].color=(1.21,1.11,.84,1.)
gain.color_ramp.elements.new(.48).color=(.9,.97,.96,1)
product=nodes.new('ShaderNodeMixRGB')
product.blend_type='MULTIPLY'
product.inputs[0].default_value=1.
link(instance.outputs['Random'],gain.inputs[0])
link(gain.outputs[0],product.inputs[1])
link(tone.outputs['Color'],product.inputs[2])
link(product.outputs[0],p.inputs['Base Color'])
for node,x,y in [(instance,-1050,300),(gain,-830,300),(tone,-550,-30),(product,-290,280)]:
    node.location=x,y
# Linear diffuse reflectances; dark mature leaves, warmer young growth.
palette=((.016,.040,.011),(.024,.058,.015),(.038,.077,.020),(.056,.091,.021),(.079,.115,.031),(.120,.145,.041),(.173,.180,.048),(.228,.226,.056))
bark=(.064,.045,.028)
pale=(.34,.34,.30)
Z=V((0,0,1))
def xy(a): return V((cos(a),sin(a),0))
def limb(a,b,r,s,n=5,color=bark):
    start=len(vs)
    axis=(b-a).normalized()
    e=axis.orthogonal().normalized()
    v=axis.cross(e)
    offsets=[e*cos(t*tau/n)+v*sin(t*tau/n) for t in range(n)]
    for c,w in ((a,r),(b,s)):
        vs.extend(c+j*w for j in offsets)
    for t in range(n):
        i=start+t; j=start+(t+1)%n
        fs.append((i,j,j+n,i+n))
        cs.append(color)
def leaf(at,a,l,rise,w,shade):
    # Warped twin blades: angled ridge and asymmetric drooping tips.
    c=xy(a)*l
    v=xy(a+1.5708)*w+Z*U(-.7,.7)*w
    mid=at+c*.52+Z*l*(rise*.54+.12)
    tip=at+c+Z*l*rise
    idx=len(vs)
    vs.extend((at,mid-v,tip,mid+v,mid+Z*w*.36))
    colour=palette[min(7,max(0,shade))]
    for j in range(4):
        fs.append((idx+j,idx+(j+1)%4,idx+4))
        cs.append(colour)
def flush(at,a,sz,hue,count):
    for j in range(count):
        t=a+j*2.4+U(-.31,.31)
        leaf(at,t,sz*U(.6,1.26),U(-.82,.71),sz*U(.14,.36),hue+R.choice((-1,0,0,0,1)))
def canopy(kind):
    tall=kind=='tall'
    d={'tall':.289,'wide':.405,'sapling':.201,'limewash':.378}[kind]
    stem=.011 if kind=='sapling' else .019
    root=V((0,0,-.035)); foot=Z*.16
    crook=xy(U(0,tau))*U(.01,.042)+Z*U(.285,.404)
    crown=crook+Z*.44+xy(U(0,tau))*.033
    limb(root,foot,stem*1.42,stem,8,pale if kind=='limewash' else bark)
    limb(foot,crook,stem,stem*.83,8)
    limb(crook,crown,stem*.82,.003,7)
    if kind=='sapling':
        for i in range(3):
            a=xy(i*tau/3)
            limb(a*.135-Z*.015,a*.013+Z*.313,.004,.004)
    rot=U(0,tau)
    n=10 if kind=='sapling' else 17
    for j in range(n):
        t=(j+.3)/n
        angle=rot+j*2.39996+U(-.31,.31)
        lift=.42 if tall else .312
        size=d*sqrt(max(.025,1-t**2))*U(.69,.97)
        hub=crook.lerp(crown,t*.91)
        end=xy(angle)*(size*.69)+Z*(.893-lift*(1-t)+U(-.064,.035))
        elbow=hub.lerp(end,.48)+xy(angle+1)*U(-.039,.039)-Z*.025
        limb(hub,elbow,.0095,.0065)
        limb(elbow,end,.0066,.0036)
        hue=R.choice((0,1,1,2,2,3))+int(t>.68)
        for k in range(6):
            a=k*2.4+angle+U(-.26,.26)
            fork=end+xy(a)*d*U(.085,.233)+Z*U(-.07,.067)
            limb(end,fork,.0036,.0015,4)
            tone=hue+int(fork.z>end.z)+R.choice((-1,0,0,0,1))
            for i in range(4):
                b=a+i*2.4
                at=fork+xy(b)*d*U(.018,.12)+Z*U(-.046,.049)
                flush(at,b,d*U(.125,.245),tone,7)
def bush(kind):
    hedge=kind in ('hedge','chartreuse')
    bed=kind=='understory'
    for i in range(36 if bed else 28):
        a=i*2.4
        r=sqrt(R.random())
        if bed:
            end=xy(a)*r*1.34+Z*U(.18,.6)
        elif hedge:
            end=V((U(-.64,.64),U(-.38,.38),U(.68,.94)))
        else:
            end=xy(a)*r*.45+Z*(.90-r*r*.36+U(-.15,.08))
        base=V((end.x,end.y,-.09))*(1 if bed else .48)
        limb(base,end,.015,.006,4)
        tint=(5 if kind=='chartreuse' else 1)+R.randrange(3)
        for k in range(5):
            pt=end.lerp(base,U(.0,.62))
            flush(pt,a+k*2.4,U(.28,.51) if bed else U(.119,.235),tint,7)
def palm():
    hub=Z*.757+V((.025,.03,0))
    limb(-Z*.04,hub,.022,.013,10,(.087,.074,.052))
    for n in range(24):
        a=2.4*n; side=xy(a+1.5708)
        t=n/24
        direct=xy(a)*U(.265,.35)*(1-.51*t*t)
        last=hub
        for j in range(1,16):
            u=j/15
            current=hub+direct*u+Z*(.35*u-(.567-.453*t)*u*u)
            limb(last,current,.004,.002,4,palette[1])
            for s in (-1,1):
                f=U(.83,1.09)*(.022+.06*sin(math.pi*u))
                leaf(current,a+s*1.185,f,U(-.69,-.03),.012,1+R.randrange(3)+int(n>18))
            last=current
def build(kind,i):
    global vs,fs,cs
    vs,fs,cs=[],[],[]
    if kind in ('tall','wide','limewash','sapling'):canopy(kind)
    elif kind=='palm':palm()
    else:bush(kind)
    h=max(v.z for v in vs)
    # The starts of folded leaves share branch Vector instances.
    # Make independent coordinates before normalising crown height.
    vs=[(v.x,v.y,v.z/h) for v in vs]
    mesh=bpy.data.meshes.new('Crown.%s.%02d'%(kind,i))
    mesh.from_pydata(vs,[],fs)
    mesh.materials.append(m)
    attr=mesh.color_attributes.new(name='Season',type='BYTE_COLOR',domain='CORNER')
    import numpy as np
    rgba=np.ones((len(cs),4),dtype=np.float32)
    rgba[:,:3]=cs
    attr.data.foreach_set('color',np.repeat(rgba,[len(face) for face in fs],axis=0).ravel())
    mesh.update()
    return mesh
R=random.Random(2135527)
U=R.uniform
types={'wide':11,'tall':6,'limewash':2,'palm':2,'sapling':3,'chartreuse':3,'hedge':3,'shrub':4,'understory':3}
variants={kind:[build(kind,i) for i in range(count)] for kind,count in types.items()}
for idx,(kind,x,y,z,h,a) in enumerate(rows):
    ob=bpy.data.objects.new('G%04d.%s'%(idx,kind),R.choice(variants[kind]))
    group.objects.link(ob)
    ob.location=(x,y,z)
    ob.rotation_euler.z=a
    ob.scale=(h*U(.9,1.085),h*U(.92,1.07),h)
bpy.context.view_layer.update()
print('GROVES',len(group.objects),'locations,',sum(types.values()),'shared crowns,',sum(len(o.polygons) for seq in variants.values() for o in seq),'unique polygons,',round(time.monotonic()-start,2),'sec',flush=True)
