"""Ceremonial garden. Estimated from the south; XY in metres. No image textures."""
import bpy, math, random, time
from mathutils import Vector as V
from math import cos,sin,tau
start=time.monotonic()
R=random.Random(532146)
U=R.uniform
scene=bpy.context.scene
garden=bpy.data.collections.new('Parterre | South Court')
scene.collection.children.link(garden)
palette=[]
def finish(label,c,metal=.0):
    m=bpy.data.materials.new('Garden | '+label)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=.39 if metal else .78
    p.inputs['Metallic'].default_value=metal
    p.inputs['Specular IOR Level'].default_value=.18
    palette.append(m)
for i,rgb in enumerate([(.011,.027,.007),(.016,.044,.011),(.029,.068,.015),(.047,.091,.017),(.071,.113,.022),(.103,.139,.024),(.141,.173,.033),(.205,.214,.042)]):finish('Canopy '+str(i),rgb)
finish('Vermilion',(.48,.019,.009))
finish('Salmon',(.64,.089,.036))
finish('Ivory',(.64,.49,.255))
finish('Heartwood',(.069,.038,.017))
finish('Iron',(.043,.053,.046),.55)
finish('Reflector',(.38,.4,.33),.27)
Z=V((0,0,1))
def xy(t):return V((cos(t),sin(t),0))
v=[];f=[];ids=[]
def face(ps,c):
    j=len(v);v.extend(ps);f.append(tuple(range(j,len(v))));ids.append(c)
def bake(name):
    a=bpy.data.meshes.new('Court | '+name)
    a.from_pydata(v,[],f)
    for m in palette:a.materials.append(m)
    a.polygons.foreach_set('material_index',ids)
    a.update();v.clear();f.clear();ids.clear()
    return a
def plant(me,x=0,y=0,z=0,sx=1,sy=1,sz=1,a=0):
    ob=bpy.data.objects.new(me.name,me)
    garden.objects.link(ob)
    ob.location=(x,y,z);ob.rotation_euler.z=a;ob.scale=(sx,sy,sz)
    return ob
def limb(p,q,r,t,c=11,n=6):
    axis=(q-p).normalized()
    u=axis.orthogonal().normalized()
    w=axis.cross(u)
    ring=[cos(tau*i/n)*u+sin(tau*i/n)*w for i in range(n)]
    for i,k in enumerate(ring):
        b=ring[i-1]
        face([p+b*r,p+k*r,q+k*t,q+b*t],c)
    face([q+k*t for k in ring],c)
def block(x,y,z,a,b,h,c):
    pts=[V((x+a*i/2,y+b*j/2,z+h*k/2)) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
    for pair in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:
        face([pts[i] for i in pair],c)
def flush(p,l,hue,n=6,bloom=0):
    for i in range(n):
        a=U(0,tau)
        end=xy(a)*U(.66,1.16)*l+Z*U(-.34,.84)*l
        w=xy(a+1.57)*U(.145,.315)*l+Z*U(-.16,.16)*l
        mid=p+end*.51+Z*l*.135
        face([p,mid-w,p+end,mid+w],max(0,min(7,hue+R.choice((-1,0,0,1)))))
    if R.random()<bloom:
        c=R.choice((8,8,9,9,10))
        for j in range(4):
            t=j*tau/4
            vscale=.28 if bloom>.04 else .84
            o=p+Z*(.041*vscale)+xy(t)*.043
            h=xy(t+1.57)*.036
            face([p,o-h,o+Z*(.052*vscale),o+h],c)
# A tile of irregular flowering stems. Each face set is shared across beds.
def hedge(tint,floral):
    block(0,0,.382,.996,.995,.8,max(tint-3,0))
    for i in range(14):
        for j in range(14):
            x=(i+U(.05,.95))/14-.5;y=(j+U(.05,.95))/14-.5
            z=.79+.058*cos(10*x+3*y)+U(.012,.125)
            flush(V((x,y,z)),.106,tint+R.choice((-1,0,0,1)),7,floral)
    for s in (-1,1):
        for i in range(120):
            x=U(-.48,.48);z=U(.09,.85)
            flush(V((x,s*.492,z)),.109,tint-1,6,floral)
            flush(V((s*.492,x,z)),.109,tint-1,6,floral)
    return bake('Border')
def cloud(tint,pine):
    for i in range(670 if pine else 480):
        a=i*2.39996;r=math.sqrt(R.random())
        radius=.89*r*(1+.074*sin(5*a)+.054*cos(3*a))
        z=(1-r*r)**.58
        p=xy(a)*radius+Z*(.09+z*(1 if R.random()<.76 else -.68)+U(-.24,.0))
        flush(p,U(.10,.215),tint+int(z>.66),6)
    return bake('Cloud pruned pine' if pine else 'Clipped border')
dark=[cloud(i,True) for i in [0,1,1,2]]
dots=[cloud(i,False) for i in [2,3,4]]
border=[hedge(i,.0) for i in [2,3,3]]
tall=[hedge(i,.079) for i in [2,3]]
field=[hedge(i,.015) for i in [4,5,5,6]]
# Remove only proxy trees inside the footprint, retaining outer groves.
for o in list(scene.objects):
    x,y,z=o.location
    if o.name.startswith('G') and o.name[1:5].isdigit() and -43<x<-12.95 and -120<y<-77:
        bpy.data.objects.remove(o,do_unlink=True)
def band(lib,x,y,a,b,n,k,h):
    for i in range(n):
        for j in range(k):
            cx=x+a*((i+.5)/n-.5);cy=y+b*((j+.5)/k-.5)
            plant(R.choice(lib),cx,cy,.055,a/n,b/k,h*U(.958,1.027),R.choice((0,math.pi)))
# Central carpet, raised strip of red ixora, scalloped topiary and squared edge.
band(field,-28,-92.17,21.7,23.9,16,16,1.12)
band(tall,-28,-105.47,22.6,2.97,21,2,3.32)
band(border,-28,-79.7,23.9,1.26,20,1,1.49)
band(border,-28,-109.21,22.68,.71,29,1,.47)
for i in range(16):
    x=-38.58+i*1.41
    plant(R.choice(dots),x,-107.888,.38,.905,1.05,U(1.05,1.49)+.61*(abs(x+28)<3.4),U(0,tau))
for sign in [-1,1]:
    x=-28+11.56*sign
    band(border,x,-97.55,1.39,36.79,1,31,1.34)
    x=-28+13.5*sign
    band(border,x,-97.55,2.31,36.8,1,31,.38)
    for i in range(8):
        y=-113.82+i*4.612+U(-.32,.32)
        h=U(4.32,6.7)
        root=V((x,y,.07))
        tip=root+xy(U(0,tau))*.43+Z*(h-.24)
        last=root
        rot=U(0,tau)
        for k in range(9):
            t=(k+1)/9
            stem=root.lerp(tip,t)+xy(rot+k*1.616)*.125
            limb(last,stem,.113*(1-t)+.039,.107*(1-t)+.026,11,8)
            last=stem
            if k==0:continue
            a=rot+k*2.4
            w=(1.073-.51*t)*U(.82,1.29)
            p=stem+xy(a)*(1.04-t*.54)+Z*.15 if k<8 else stem
            if k<8:limb(stem,p,.046,.016)
            plant(R.choice(dark),*p,w*1.21,w*1.02,w*.78,a)
            if k in (2,4,6,8):
                q=stem-xy(a)*w*.62+Z*.061
                limb(stem,q,.036,.011)
                plant(R.choice(dark),*q,w*.93,w*.81,w*.68,-a)
        for k in [-1,1]:
            limb(root+V((k*1,.56,.06)),root+Z*1.54,.027,.021,13)
    # Recessed low floodlights along the front, clear of the statue and boulders.
    for yy in [-114.47,-110.13]:
        u=-28+sign*10.51
        block(u,yy,.118,.323,.26,.128,12)
        block(u,yy,.224,.282,.207,.085,13)
    # Densify the avenue frame. Keep the cross path and entrance clear.
    axis=-49 if sign<0 else .5
    lib=[me for me in bpy.data.meshes if me.name.startswith('Crown.wide.')]
    if lib:
        for ob in scene.objects:
            if ob.name.endswith('.wide') and abs(ob.location.x-axis)<.4 and -132<ob.location.y<-78:
                ob.scale=tuple(i*1.23 for i in ob.scale)
        for yy in [-81,-89,-107,-114,-123,-131]:
            h=U(8.68,10.92)
            plant(R.choice(lib),axis+4.55*sign,yy,.0,h*1.21,h*1.14,h,U(0,tau))
        for yy in [-84.2,-95.8,-107.1]:
            h=U(7.93,9.41)
            plant(R.choice(lib),axis,yy,.0,h*1.19,h*1.15,h,U(0,tau))
        for yy in [-89,-112,-123]:
            band(border,axis+1.85*sign,yy,2.8,8.9,2,7,.82)
plant(bake('Pine trunks, supports and lights'))
print('PLAZA GARDEN',len(garden.objects),'instances',round(time.monotonic()-start,2),'s',flush=True)
