"""Sitewide Cycles finish pass, using only generated shaders. Units are metres."""
import bpy
def facade_finish(material,role):
    nt=material.node_tree
    wire=nt.links.new
    nt.nodes.clear()
    def make(typ,x,y):
        t=nt.nodes.new('ShaderNode'+typ);t.location=x,y;return t
    def put(value,socket):
        if isinstance(value,(int,float,tuple)):socket.default_value=value
        else:wire(value,socket)
    def mix(a,b,f,x,y,kind='MULTIPLY'):
        m=make('MixRGB',x,y);m.blend_type=kind
        for s,v in zip(m.inputs,[f,a,b]):put(v,s)
        return m.outputs[0]
    def grade(v,a,b,c,d,x,y):
        t=make('MapRange',x,y)
        for sock,v0 in zip(t.inputs,[v,a,b,c,d]):put(v0,sock)
        return t.outputs[0]
    def noise(coord,scale,detail,x,y):
        t=make('TexNoise',x,y);put(coord,t.inputs[0]);put(scale,t.inputs['Scale']);put(detail,t.inputs['Detail'])
        return t.outputs['Fac']
    def bump(v,depth,strength):
        t=make('Bump',980,-440);put(depth,t.inputs['Distance']);put(strength,t.inputs['Strength'])
        put(v,t.inputs['Height']);put(t.outputs[0],bs.inputs['Normal'])
    out=make('OutputMaterial',1550,390);bs=make('BsdfPrincipled',1190,390)
    wire(bs.outputs[0],out.inputs[0])
    attr=make('VertexColor',-1290,440);attr.layer_name='finish'
    gamma=make('Gamma',-1020,440);put(2.2,gamma.inputs['Gamma']);wire(attr.outputs[0],gamma.inputs[0])
    base=gamma.outputs[0]
    pos=make('NewGeometry',-1280,-440).outputs['Position']
    if role=='Frame':
        put(.51,bs.inputs['Metallic']);put(.32,bs.inputs['Roughness'])
        base=mix(base,(.87,.885,.894,1),.85,350,420)
    if role=='Glass':
        # The source facade is a single closed volume. Keep the void dark
        # and reflect the actual sky, courtyards and trees rather than transmitting into the shell.
        broad=noise(pos,.255,2.5,-530,0)
        gloss=noise(pos,1.48,2.0,-470,-478)
        base=mix(base,(.017,.026,.033,1),.69,0,473,'MIX')
        base=mix(base,grade(broad,.26,.74,.49,1.19,-82,124),1.,333,395)
        put(.228,bs.inputs['Metallic']);put(1.51,bs.inputs['IOR'])
        put(.41,bs.inputs['Coat Weight']);put(.086,bs.inputs['Coat Roughness'])
        put(grade(gloss,.28,.72,.085,.204,322,-123),bs.inputs['Roughness'])
        bump(gloss,.0024,.63)
    if role=='Base':
        # Alpha is a per-face finish index, as in the original campus data.
        def is_tag(tag,y):
            t=make('Math',-976,y);t.operation='COMPARE'
            put(attr.outputs['Alpha'],t.inputs[0]);put(tag/255,t.inputs[1]);put(.0013,t.inputs[2])
            return t.outputs[0]
        brick=is_tag(1,137);roof=is_tag(3,-95)
        base=mix(base,(.535,.584,.65,1),brick,-706,451)
        base=mix(base,(.535,.493,.457,1),roof,-443,451)
        stretch=make('VectorMath',-1032,-472);stretch.operation='MULTIPLY'
        put(pos,stretch.inputs[0]);put((1.,1.,.194),stretch.inputs[1])
        rain=noise(stretch.outputs[0],1.31,3.4,-708,-493)
        variation=noise(pos,.254,3.8,-700,-906)
        base=mix(base,grade(rain,.265,.742,.804,1.044,-490,-443),.82,-122,451)
        base=mix(base,grade(variation,.21,.73,.787,1.042,-472,-890),.91,130,454)
        uv=make('TexCoord',-1192,975).outputs['UV']
        tiles=make('TexBrick',-727,1191)
        put(uv,tiles.inputs[0]);tiles.offset=.03
        for key,val in {'Scale':1.,'Mortar Size':.00225,'Mortar Smooth':.001,'Brick Width':.217,'Row Height':.061,
                        'Color1':(.76,.72,.69,1),'Color2':(1,1,1,1),'Mortar':(.332,.297,.267,1)}.items():
            put(val,tiles.inputs[key])
        base=mix(base,tiles.outputs[0],brick,367,450)
        clay=make('TexBrick',-405,1191);clay.offset=0
        put(uv,clay.inputs[0])
        for key,val in {'Scale':1.,'Brick Width':.286,'Row Height':.314,'Mortar Size':.007,'Mortar Smooth':.004,
                        'Color1':(.79,.79,.76,1),'Color2':(1.,1.,1.,1),'Mortar':(.38,.38,.38,1)}.items():
            put(val,clay.inputs[key])
        base=mix(base,clay.outputs[0],roof,625,453)
        bump(mix(mix((.5,.5,.5,1),tiles.outputs[0],brick,75,962,'MIX'),clay.outputs[0],roof,475,901,'MIX'),.0045,.39)
        put(grade(rain,.3,.72,.495,.764,568,-200),bs.inputs['Roughness'])
        put(.405,bs.inputs['Specular IOR Level'])
    put(base,bs.inputs['Base Color'])
roles=set()
for m in bpy.data.materials:
    role=m.name.split('.')[0].removeprefix('M18_')
    if m.name.startswith('M18_') and role in ('Base','Glass','Frame'):
        facade_finish(m,role);roles.add(role)
assert len(roles)==3,roles
print('FACADE24',sorted(roles),flush=True)
