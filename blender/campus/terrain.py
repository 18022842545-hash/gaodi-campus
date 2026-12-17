# SPDX-License-Identifier: MIT
"""Append the numerical v23 campus terrain to the active Blender scene.
Metres, XY horizontal, north +Y. No external images. Execute once per scene.
The heights cover the entire original grid; distant surroundings are illustrative.
"""
from pathlib import Path
import math,time
import numpy as np
import bpy

started=time.monotonic()
d=np.load(Path(__file__).resolve().with_name('terrain.npz'),allow_pickle=False)
coll=bpy.data.collections.new('V23 | Paths, sports and lake')
bpy.context.scene.collection.children.link(coll)
def rgb(s):
    x=np.frombuffer(bytes.fromhex(s),dtype=np.uint8)/255.
    return tuple(np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4))

palette=dict(square='cfc8bf',forecourt='c5bcae',road='9e9893',walk='b2aaa1',old='8c8985',
             parking='968f87',paving='b4ab9f',apron='cbc3b8',joint='968e82',bay='ede9dd',
             red='8c4140',green='3d705e',key='7e3837',line='e3dfd2',clay='bd8f71',
             lakeside='854f48',tile='c7a584',soil='916347',hill='999590',nosing='72716c',
             stoa='bdb6ab',track='6c2934',grass='334a2b',turf='304b2e',blue='475e77',
             stone='bab6ac',schist='5c574e',sand='85745d',water='454627',lawn='38452b',
             belt='30402c',cropland='405532')
palette.update(Mat_Fence_DarkGreenSteel='28443b',Mat_Fence_ChainLink='30463e',
    Mat_Hoop_BluePaint='225397',Mat_Hoop_DarkRubber='343337',Mat_Hoop_BackboardGlass='a3bfc5',
    Mat_Hoop_OrangeRim='cb591e',Mat_Hoop_WhiteNet='ddd4bd',Mat_Lamp_WhitePaint='cacbc6',
    Mat_Lamp_Lens='ccc8b3',M_WoodSlat='815433',M_CastIron='38373a',M_StoneNatural='80725f',
    Mat_Pavilion_Tile='454e58',Mat_Pavilion_RedWood='893a28',Mat_Pavilion_Stone='77736e',
    Mat_Pavilion_Plaque='292824',Mat_Railing_Wood='58382c',Mat_Sculpture_Red='a61917',
    Mat_Sculpture_Gold='d6a347',Mat_Sculpture_Pedestal='76726b',Mat_Bench_LightStone='c6c1b2')
cache={}
def paint(key):
    if key in cache:return cache[key]
    m=bpy.data.materials.new('Ground | '+key)
    m.use_nodes=True
    cache[key]=m
    nt=m.node_tree
    N=nt.nodes.new
    link=nt.links.new
    p=nt.nodes.get('Principled BSDF')
    color=rgb(palette[key])
    m.diffuse_color=(*color,1)
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=.83
    p.inputs['Specular IOR Level'].default_value=.27
    def noise(at,scale,detail=5):
        a=N('ShaderNodeTexNoise')
        a.inputs['Scale'].default_value=scale
        a.inputs['Detail'].default_value=detail
        link(at,a.inputs['Vector'])
        return a.outputs[0]
    def relief(socket,strength,dist):
        b=N('ShaderNodeBump')
        b.inputs['Strength'].default_value=strength
        b.inputs['Distance'].default_value=dist
        link(socket,b.inputs['Height'])
        link(b.outputs[0],p.inputs['Normal'])
    def colour_ramp(at,pairs):
        a=N('ShaderNodeValToRGB')
        link(at,a.inputs[0])
        cr=a.color_ramp
        cr.elements.remove(cr.elements[1])
        for i,(t,c) in enumerate(pairs):
            e=cr.elements.new(t) if i else cr.elements[0]
            e.position=t
            e.color=(*c,1)
        return a.outputs[0]
    def modulate(first,second,amt):
        f=N('ShaderNodeMixRGB')
        f.blend_type='MULTIPLY'
        f.inputs[0].default_value=amt
        link(first,f.inputs[1])
        link(second,f.inputs[2])
        return f.outputs[0]
    pt=N('ShaderNodeNewGeometry').outputs['Position']
    if key=='water':
        s=N('ShaderNodeVectorMath')
        s.operation='MULTIPLY'
        link(pt,s.inputs[0])
        s.inputs[1].default_value=(1.2,3.7,1)
        relief(noise(s.outputs[0],1.55,3),.29,.017)
        p.inputs['IOR'].default_value=1.333
        p.inputs['Specular IOR Level'].default_value=.66
        p.inputs['Roughness'].default_value=.103
        link(colour_ramp(noise(pt,.041),[(.21,rgb('2e3528')),(.67,rgb('4e4c36')),(.8,rgb('615439'))]),p.inputs['Base Color'])
    elif key=='cropland':
        # Curved, oblique lowland parcels. This is a synthetic background,
        # never a claim about actual private plots or their boundaries.
        def mixmask(a,b,mask):
            mix=N('ShaderNodeMixRGB')
            link(mask,mix.inputs[0])
            link(a,mix.inputs[1])
            if isinstance(b,tuple):mix.inputs[2].default_value=(*b,1.)
            else:link(b,mix.inputs[2])
            return mix.outputs[0]
        def mask(x,pairs):
            return colour_ramp(x,[(f,(v,v,v)) for f,v in pairs])
        land=N('ShaderNodeMapping')
        link(pt,land.inputs['Vector'])
        land.inputs['Scale'].default_value=(.0057,.0057,0.)
        land.inputs['Rotation'].default_value=(0,0,.41)
        bend=N('ShaderNodeTexNoise')
        bend.noise_dimensions='2D'
        link(land.outputs[0],bend.inputs[0])
        bend.inputs['Scale'].default_value=.52
        bend.inputs['Detail'].default_value=2.36
        shift=N('ShaderNodeVectorMath')
        shift.operation='ADD'
        link(land.outputs[0],shift.inputs[0])
        link(bend.outputs['Color'],shift.inputs[1])
        strip=N('ShaderNodeVectorMath')
        strip.operation='MULTIPLY'
        link(shift.outputs[0],strip.inputs[0])
        strip.inputs[1].default_value=(2.72,6.25,0)
        def parcel(mode):
            v=N('ShaderNodeTexVoronoi')
            v.voronoi_dimensions='2D'
            v.feature=mode
            link(strip.outputs[0],v.inputs['Vector'])
            v.inputs['Scale'].default_value=1.
            v.inputs['Randomness'].default_value=.81
            return v
        fields=parcel('F1')
        edges=parcel('DISTANCE_TO_EDGE')
        patch=colour_ramp(fields.outputs['Color'],[(.03,rgb('213423')),(.32,rgb('2f422c')),
             (.55,rgb('384a2e')),(.75,rgb('4c512f')),(.97,rgb('68583b'))])
        # Raised bunds and small access paths, softened at grazing angles.
        bund=mask(edges.outputs['Distance'],[(.0,.67),(.007,.4),(.022,0.)])
        patch=mixmask(patch,rgb('706343'),bund)
        forest=colour_ramp(noise(pt,.067,5),[(.12,rgb('111d12')),(.49,rgb('223421')),(.76,rgb('3b4c26')),(.94,rgb('435235'))])
        marsh=mask(noise(pt,.0041,4),[(.27,.0),(.422,.04),(.52,.74),(.68,1.)])
        mosaic=mixmask(forest,patch,marsh)
        # Through roads bend along a single prevailing axis, never closed
        # contour loops. Parcel boundaries provide the small perpendicular paths.
        line=N('ShaderNodeVectorMath');line.operation='DOT_PRODUCT'
        line.inputs[1].default_value=(.39,2.8,0)
        link(shift.outputs[0],line.inputs[0])
        sine=N('ShaderNodeMath');sine.operation='SINE'
        link(line.outputs['Value'],sine.inputs[0])
        path=mask(sine.outputs[0],[(.161,0.),(.174,.47),(.201,.47),(.219,0.)])
        mosaic=mixmask(mosaic,rgb('716855'),path)
        # Fade into a broad wooded verge beside the urban road network.
        axes=N('ShaderNodeSeparateXYZ')
        link(pt,axes.inputs[0])
        margins=[]
        for axis,dist in [('X',466),('Y',191)]:
            val=N('ShaderNodeMath');val.operation='ABSOLUTE'
            link(axes.outputs[axis],val.inputs[0])
            width=N('ShaderNodeMapRange')
            link(val.outputs[0],width.inputs[0])
            width.inputs['From Min'].default_value=dist
            width.inputs['From Max'].default_value=dist+67.
            margins.append(width.outputs[0])
        edge=N('ShaderNodeMath');edge.operation='MAXIMUM'
        for i,val in enumerate(margins):link(val,edge.inputs[i])
        verge=colour_ramp(noise(pt,.12,4),[(.19,rgb('1e321e')),(.51,rgb('30402c')),(.79,rgb('4c592f'))])
        mosaic=mixmask(verge,mosaic,edge.outputs[0])
        grain=noise(pt,.34,4)
        link(modulate(mosaic,grain,.39),p.inputs['Base Color'])
        relief(grain,.66,.8)
        p.inputs['Specular IOR Level'].default_value=.09
    elif key in ('lawn','turf','grass','belt'):
        base=colour_ramp(noise(pt,.196),[
            (.17,rgb('21321f')),(.47,color),(.66,tuple(np.array(color)*1.23)),(.82,rgb('5d5535'))])
        grain=noise(pt,17.,3)
        link(modulate(base,grain,.36),p.inputs['Base Color'])
        relief(grain,.49,.026)
    elif key.startswith(('M_','Mat_')):
        if any(a in key for a in ('Steel','Rim','Gold','Iron','BluePaint','Sculpture_Red')):
            p.inputs['Metallic'].default_value=.71 if 'Gold' in key or 'Steel' in key else .23
            p.inputs['Roughness'].default_value=.29
        if key in ('Mat_Hoop_WhiteNet','Mat_Fence_ChainLink'):
            ob=N('ShaderNodeTexCoord').outputs['Object']
            waves=[]
            for v in [(1.,1.,1.),(1.,1.,-1.)]:
                dot=N('ShaderNodeVectorMath')
                dot.operation='DOT_PRODUCT'
                dot.inputs[1].default_value=v
                link(ob,dot.inputs[0])
                a=N('ShaderNodeMath');a.operation='MULTIPLY';a.inputs[1].default_value=68
                link(dot.outputs['Value'],a.inputs[0])
                b=N('ShaderNodeMath');b.operation='SINE';link(a.outputs[0],b.inputs[0])
                c=N('ShaderNodeMath');c.operation='GREATER_THAN';c.inputs[1].default_value=.986;link(b.outputs[0],c.inputs[0])
                waves.append(c.outputs[0])
            union=N('ShaderNodeMath');union.operation='MAXIMUM'
            for i,w in enumerate(waves):link(w,union.inputs[i])
            link(union.outputs[0],p.inputs['Alpha'])
        if 'Glass' in key:
            p.inputs['Roughness'].default_value=.16
            p.inputs['Alpha'].default_value=.40
    else:
        lo=tuple(np.array(color)*.70)
        hi=tuple(np.array(color)*1.18)
        tint=colour_ramp(noise(pt,.33,5),[(.19,lo),(.78,hi)])
        if key in ('road','parking','old','tile','walk','square','stoa','forecourt','paving','apron'):
            w,l=(3.7,4.6) if key in ('road','old','parking') else ((.2,.2) if key=='tile' else (.9,.54))
            b=N('ShaderNodeTexBrick')
            b.offset=0
            link(pt,b.inputs[0])
            for a,v in [('Scale',1.),('Brick Width',w),('Row Height',l),('Mortar Size',.004 if w>1 else .0019),('Mortar Smooth',.001)]:b.inputs[a].default_value=v
            for a,v in [('Color1',.89),('Color2',1.),('Mortar',.46)]:b.inputs[a].default_value=(v,v,v,1.)
            tint=modulate(tint,b.outputs[0],.94)
        grain=noise(pt,52.,3)
        link(modulate(tint,grain,.16),p.inputs['Base Color'])
        relief(grain,.33,.005)
    return m

def add(name,mesh):
    ob=bpy.data.objects.new(name,mesh)
    coll.objects.link(ob)
    return ob
def make(name,verts,faces,mats,ids=None,smooth=False):
    md=bpy.data.meshes.new(name)
    md.vertices.add(len(verts));md.vertices.foreach_set('co',verts.astype('<f').ravel())
    md.loops.add(faces.size);md.loops.foreach_set('vertex_index',faces.astype('i').ravel())
    md.polygons.add(len(faces));md.polygons.foreach_set('loop_start',np.arange(len(faces),dtype='i')*3)
    for mat in mats:md.materials.append(paint(mat))
    if ids is not None:md.polygons.foreach_set('material_index',ids.astype('i').ravel())
    if smooth:md.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype='?'))
    md.update(calc_edges=True)
    return md
def height_grid():
    x,y=np.meshgrid(d['x'],d['y'])
    assert x.shape==(583,1143)
    z=d['z']*.001
    v=np.stack((x,y,z),axis=-1).reshape(-1,3)
    stride=len(x[0])
    start=np.arange(x.size,dtype='i').reshape(x.shape)[:-1,:-1].ravel()
    f=(start[:,None]+np.array([0,1,stride+1,0,stride+1,stride],dtype='i')).reshape(-1,3)
    xx,yy=np.abs(v[start,0]),np.abs(v[start,1])
    ids=np.where((xx>466)|(yy>191),2,np.where((xx>448)|(yy>169),1,0))
    md=make('Full survey',v,f,['lawn','belt','cropland'],np.repeat(ids,2),True)
    add('Site | Full elevation',md)
height_grid()
def unpack(k,scale):
    # Godot front faces wind clockwise. Flip to Blender CCW in a right-handed basis.
    return (np.cumsum(d[k],axis=1,dtype='i').T.reshape(-1,3,3)[:,[0,2,1]].reshape(-1,3).astype('f')/scale)
grid_x,grid_y,grid_z=d['x'],d['y'],d['z']*.001
def fit_grade(v,dz):
    # Align paving with the true two triangles in each height cell, including
    # the north gate's runtime grade which is absent from the v19 road mesh.
    x,y=v[:,0],v[:,1]
    i,j=np.searchsorted(grid_x,x,side='right')-1,np.searchsorted(grid_y,y,side='right')-1
    u,w=x-grid_x[i],y-grid_y[j]
    h=(1-np.maximum(u,w))*grid_z[j,i]+np.maximum(u-w,0)*grid_z[j,i+1]
    h+=np.maximum(w-u,0)*grid_z[j+1,i]+np.minimum(u,w)*grid_z[j+1,i+1]
    v[:,2]=np.maximum(v[:,2],h+dz)
for k in d.files:
    if k.startswith('site_'):
        v=unpack(k,1000.)
        if k[5:] in ('road','walk','old','parking','paving','lakeside','hill','soil','nosing','bay'):
            fit_grade(v,dict(nosing=.033,bay=.026,lakeside=.030,road=.022,walk=.022).get(k[5:],.020))
        f=np.arange(len(v),dtype='i').reshape(-1,3)
        md=make(k,v,f,[k.split('_')[-1]])
        add('Site | '+k[5:],md)
    if k.startswith('fixture_'):
        model,mat=k[8:].split('__')
        v=unpack(k,10000.)
        md=make(k,v,np.arange(len(v),dtype='i').reshape(-1,3),[mat])
        for x,y,z,t,sx,sy,sz in d['at_'+model]:
            ob=add('Site | '+model,md)
            ob.location=(x,y,z)
            ob.rotation_euler.z=t
            ob.scale=(sx,sy,sz)
d.close()
print('TERRAIN23',len(coll.objects),'objects',len(cache),'materials',
      sum(len(ob.data.polygons) for ob in coll.objects),'faces',round(time.monotonic()-started,2),'s',flush=True)
