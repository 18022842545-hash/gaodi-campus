"""Shitao entrance study. Interior, glazing and surroundings are estimates."""
import bpy,bmesh,math,random
from mathutils import Vector as V
s=bpy.context.scene
rng=random.Random(1237)
Y=119.03
# The source uses disconnected, colour-coded quads. Retain per-corner colour and metric UVs.
def cut(name,choose,holes=()):
    obj=bpy.data.objects[name]
    me=obj.data
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    to_remove=[bm.faces[p.index] for p in me.polygons if choose(p)]
    source_faces={idx:bm.faces[idx] for idx,_ in holes}
    for idx,ranges in holes:
        face=source_faces[idx]
        x=face.verts[0].co.x
        assert abs(face.normal.x)>.999 and face.calc_area()>78
        y0=min(v.co.y for v in face.verts)
        y1=max(v.co.y for v in face.verts)
        z1=max(v.co.z for v in face.verts)
        def piece(a,b,c,d):
            if b<=a or d<=c:return
            ps=[(x,a,c),(x,b,c),(x,b,d),(x,a,d)]
            if face.normal.x<0: ps.reverse()
            new=bm.faces.new([bm.verts.new(p) for p in ps],face)
            new.normal_update()
            new.copy_from_face_interp(face)
        for a,b,c,d in ranges:
            piece(y0,a,0,z1);piece(a,b,0,c);piece(a,b,d,z1)
            y0=b
        piece(y0,y1,0,z1)
        to_remove.append(face)
    assert to_remove
    bmesh.ops.delete(bm,geom=to_remove,context='FACES')
    bm.normal_update();bm.to_mesh(me);bm.free();me.update()
    print('ENTRY open',name,len(to_remove))
base='SM_Y_Shitao'
cut(base,lambda p:p.index in (3174,3175,3188),[
    (3105,[(111.715,113.867,1.146,2.814),(115.136,122.924,.1,3.018),(124.193,126.345,1.146,2.814)]),
    (3107,[(117.85,121.48,.11,2.82),(122.8,124.38,1.35,2.65)])])
cut(base+'_Frame',lambda p:184<=p.index<190 or 226<=p.index<232)
cut(base+'_Glass',lambda p:636<=p.index<=657)
cut('Planters and thresholds',lambda p:-309<p.center.x<-308.6 and 117.7<p.center.y<120.4)
materials=[]
def mat(name,color,r=.5,m=0):
    a=bpy.data.materials.new('E24 '+name);a.use_nodes=True
    bs=a.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=r;bs.inputs['Metallic'].default_value=m
    materials.append(a)
    return len(materials)-1
def glaze(name,tint,rough):
    i=mat(name,tint)
    nt=materials[i].node_tree;n=nt.nodes;wire=nt.links.new
    n.remove(n.get('Principled BSDF'))
    pane=n.new('ShaderNodeBsdfTransparent');pane.inputs['Color'].default_value=(*tint,1)
    spec=n.new('ShaderNodeBsdfAnisotropic');spec.inputs['Color'].default_value=(.92,.967,.975,1)
    spec.inputs['Roughness'].default_value=rough
    pos=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise')
    wire(pos.outputs['Position'],noise.inputs[0]);noise.inputs['Scale'].default_value=1.47;noise.inputs['Detail'].default_value=2
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.55;bump.inputs['Distance'].default_value=.0014
    wire(noise.outputs['Fac'],bump.inputs['Height']);wire(bump.outputs[0],spec.inputs['Normal'])
    # Approximation for two air/glass interfaces: Rtotal = 2R/(1+R).
    fr=n.new('ShaderNodeFresnel');fr.inputs[0].default_value=1.518
    add=n.new('ShaderNodeMath');add.operation='ADD';add.inputs[1].default_value=1.;wire(fr.outputs[0],add.inputs[0])
    twice=n.new('ShaderNodeMath');twice.operation='MULTIPLY';twice.inputs[1].default_value=2.;wire(fr.outputs[0],twice.inputs[0])
    ratio=n.new('ShaderNodeMath');ratio.operation='DIVIDE';wire(twice.outputs[0],ratio.inputs[0]);wire(add.outputs[0],ratio.inputs[1])
    mix=n.new('ShaderNodeMixShader');wire(ratio.outputs[0],mix.inputs[0]);wire(pane.outputs[0],mix.inputs[1]);wire(spec.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],n.get('Material Output').inputs['Surface'])
    return i
glass=glaze('tempered',(.69,.796,.762),.018)
side=glaze('tinted',(.486,.644,.603),.027)
metal=mat('brushed steel',(.46,.505,.533),.235,.89)
seal=mat('gasket',(.014,.018,.017),.57)
frame=mat('powder-coated alloy',(.075,.092,.105),.29,.66)
wall=mat('lime plaster',(.615,.588,.52),.74)
tile=mat('ceramic wainscot',(.30,.339,.31),.24)
floor=mat('terrazzo',(.24,.245,.218),.185)
matting=mat('ribbed mat',(.081,.016,.009),.92)
fabric=mat('linen',(.395,.367,.294),.88)
wood=mat('desk',(.215,.115,.058),.46)
green=mat('garden',(.044,.106,.028),.66)
vs=[];fs=[];mi=[]
def face(points,i):
    k=len(vs);vs.extend(points);fs.append(tuple(range(k,len(vs))));mi.append(i)
def box(x,y,z,w,d,h,i):
    k=len(vs);vs.extend((x+a*w/2,y+b*d/2,z+c*h/2) for c in (-1,1) for b in (-1,1) for a in (-1,1))
    for f in [(2,3,1,0),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:
        fs.append(tuple(k+t for t in f));mi.append(i)
def pane(x,ya,yb,za,zb,i,slant=0):
    face([(x,ya,za),(x+slant,yb,za),(x+slant,yb,zb),(x,ya,zb)],i)
def rod(a,b,r,i):
    a,b=V(a),V(b);d=(b-a).normalized();u=d.orthogonal().normalized();v=d.cross(u)
    pts=[r*(u*math.cos(j*math.tau/16)+v*math.sin(j*math.tau/16)) for j in range(16)]
    for j,t in enumerate(pts):face([a+pts[j-1],a+t,b+t,b+pts[j-1]],i)
    face([a+p for p in reversed(pts)],i);face([b+p for p in pts],i)
def finish(name,bev=0):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    for a in materials:me.materials.append(a)
    me.polygons.foreach_set('material_index',mi)
    ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob)
    if bev:
        mod=ob.modifiers.new('Edge radius','BEVEL');mod.width=bev;mod.segments=3
    vs.clear();fs.clear();mi.clear();return ob
# Glass panes have minute mounting differences.
for a,b,x in [(115.13,116.13,-308.858),(116.13,117.13,-308.858),(117.13,118.07,-308.847),(118.07,119.03,-308.814),(119.03,119.99,-308.814),(119.99,120.93,-308.847),(120.93,121.93,-308.858),(121.93,122.93,-308.858)]:
    pane(x,a,b,.13,2.534,glass,rng.uniform(-.005,.005))
pane(-308.856,115.13,122.93,2.525,3.04,side)
for mid in [112.791,125.269]:
    for j in range(4):
        a=mid-1.085+j*.5425;pane(-308.98,a,a+.5425,1.133,2.83,side,rng.uniform(-.006,.006))
for a,b,z in [(117.85,121.48,.105),(122.8,124.38,1.35)]:
    pane(-317.68,a,b,z,2.82,side)
    for j in range(5):box(-317.671,a+(b-a)*j/4,1.46,.108,.055,2.79,frame)
    box(-317.669,(a+b)*.5,2.39,.093,b-a,.052,frame)
finish('E24 | Thin glass and rear doors')
for mid in [112.791,125.269]:
    for sign in (-1,1):
        box(-309.162,mid+sign*1.087,1.98,.393,.064,1.72,frame)
        box(-309.162,mid,1.98+sign*.845,.394,2.18,.062,frame)
    for j in range(3):
        yy=mid+(j-1)*.53
        box(-308.944,yy,1.982,.077,.068,1.665,seal)
    # Drawn-back drapes, two different opening widths.
    for sign in [-1,1]:
        width=rng.uniform(.28,.82)
        for j in range(48):
            def point(k,top):
                f=k/48
                return (-309.48+.045*math.sin(k*.89+.25*top),mid+sign*(1.18-width*f*(1 if top else .88)),3.06 if top else .92+.02*math.cos(k*.37))
            face([point(j,0),point(j+1,0),point(j+1,1),point(j,1)],fabric)
for sign in (-1,1):
    y=Y+sign*.125
    box(-308.802,Y+sign*.018,1.321,.042,.036,2.38,metal)
    for xx in [-308.719,-308.91]:
        rod((xx,y,.918),(xx,y,1.653),.0198,metal)
    for z in (1.005,1.566):
        rod((-308.91,y,z),(-308.719,y,z),.0148,metal)
        rod((-308.843,y,z),(-308.785,y,z),.032,metal)
    for z in (.204,2.445):
        box(-308.803,Y+sign*.867,z,.055,.166,.075,metal)
        box(-308.803,Y+sign*.485,z+.022,.046,.935,.046,metal)
    for yy in (.946,1.06,1.82):
        box(-308.824,Y+sign*yy,1.321,.037,.023,2.38,seal)
    box(-309.096,Y+sign*3.897,1.56,.483,.127,3.11,wall)
    box(-308.871,Y+sign*2.92,2.88,.14,1.907,.081,frame)
box(-308.984,Y,3.056,.42,7.82,.095,frame)
box(-308.82,Y,.14,.124,7.61,.039,metal)
box(-308.861,Y,2.478,.147,1.854,.09,frame)
# Recessed lobby and a backlit passage. Only plausible interior dressing.
box(-313.322,Y,.06,9.06,18.29,.126,floor)
box(-313.53,Y,3.342,8.49,18.26,.16,wall)
box(-309.914,Y,.128,1.942,3.48,.01,matting)
for x in [-311.37,-314.64,-317.28]:
    box(x,Y,3.13,.372,18.26,.294,wall)
    for sign in (-1,1):
        yy=Y+sign*2.81
        box(x,yy,1.615,.423,.437,3.23,wall)
        box(x,yy,.717,.455,.465,1.19,tile)
        box(x,yy,.189,.479,.474,.134,frame)
for sign in (-1,1):
    yy=Y+sign*4.13
    box(-313.44,yy,1.664,8.57,.131,3.28,wall)
    box(-313.65,yy-sign*.074,.725,8.12,.043,1.208,tile)
    box(-313.555,yy-sign*.102,1.336,8.19,.051,.041,metal)
    box(-312.062,yy+sign*2.705,.549,1.11,3.53,.858,wood)
    for j in range(3):
        box(-311.93,yy+sign*(2+j*.52),1.198,.085,.462,.325,frame)
        box(-311.94,yy+sign*(2+j*.52),1.04,.049,.053,.156,frame)
box(-311.89,Y+2.612,.597,1.65,1.83,.936,wood)
box(-311.89,Y+2.612,1.084,1.716,1.903,.067,seal)
for x in [-310.28,-313.31,-316.38]:
    for yy in [Y-1.26,Y+1.26]:
        box(x,yy,3.207,.97,.136,.139,frame)
        for dy in (-.036,.036):rod((x-.447,yy+dy,3.131),(x+.447,yy+dy,3.131),.016,wall)
finish('E24 | Lobby interior and hardware',.0025)
# Alternate view in the glass. Trees use existing geometry linked into the set.
bpy.context.view_layer.update()
trees=[o for o in s.objects if o.type=='MESH' and o.name.startswith('Shade tree')]
if trees:
    for k,(x,y,r) in enumerate([(-279,113,.55),(-269,119,.52),(-272,124,.59),(-266,130,.62),(-275,137,.64),(-264,143,.76),(-325.3,125,.73),(-332,121,.56),(-324,119,.53)]):
        src=trees[k%len(trees)]
        t=bpy.data.objects.new('E24 | East alley',src.data)
        s.collection.objects.link(t)
        t.rotation_euler.z=k*1.669;t.scale=(r,r,r)
        bottom=min(v[2] for v in src.bound_box)
        low=[v.co for v in src.data.vertices if v.co.z<bottom+.15][:120]
        if not low:
            bpy.data.objects.remove(t,do_unlink=True);continue
        origin=sum(low,V())/len(low)
        t.location=V((x,y,0))-t.rotation_euler.to_matrix()@(origin*r)
        t.visible_shadow=False
        if x>-280:t.visible_camera=False
box(-341,119,1.906,.533,24,3.829,wall)
for yy in (111,114,117,120,123,126,129):
    box(-340.715,yy,1.773,.097,2.11,1.796,frame)
    box(-340.625,yy,1.773,.118,.067,1.796,metal)
    box(-340.625,yy,2.335,.119,2.158,.072,metal)
box(-263.5,124,.159,3.05,46,.326,tile)
box(-263.1,124,.54,1.365,45,.73,green)
for i in range(15):
    box(-255,104+3.04*i,1.31,.32,.32,2.61,wall)
for i in range(300):
    box(-255,104+.152*i,1.166,.026,.026,2.31,frame)
for z in (.36,2.08):box(-255,125.2,z,.045,44,.076,frame)
finish('E24 | East alley railings')
print('ENTRY24 ready',len(trees),'candidate trees',flush=True)
