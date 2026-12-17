"""
Maoming No.1 High School (Gaodi Campus) Plant Library Generator (Blender 5.3 Python)
Generates 24 campus plant & landscape assets (+ 24 LOD1 far + 6 LOD2 ultra-far = 54 meshes)
using strictly <= 4 textures (max 2048x2048) and <= 6 materials (all foliage alpha = MASK cutout).

Categories:
  1. Palms (Royal Palm style / 外形像大王椰): Plant_Palm_Tall, Plant_Palm_Mid (+ LOD1, LOD2)
  2. Broadleaf Street Trees (阔叶行道树): Plant_Broadleaf_Round, Plant_Broadleaf_Tall,
     Plant_Broadleaf_WhiteTrunk (+ LOD1, LOD2)
  3. Newly Planted Sapling (新种小树): Plant_Sapling_Staked (+ LOD1)
  4. Flowering Trees (开花树): Plant_Flowering_Phoenix (+ LOD1, LOD2), Plant_Flowering_Purple (+ LOD1)
  5. Spherical Shrubs (球形灌木): Plant_Shrub_YellowGreen_S/L, Plant_Shrub_DarkGreen_S/L (+ LOD1)
  6. Clipped Hedges 1m + Corner (绿篱): Plant_Hedge_DarkGreen_1m/Corner,
     Plant_Hedge_YellowGreen_1m/Corner (+ LOD1)
  7. Tileable 1m Groundcover & Flowerbed: Plant_Groundcover_1m, Plant_Flowerbed_1m (+ LOD1)
  8. Xuehai Lakefront Assets: Plant_WaterLily_Leaves, Plant_WaterLily_Flower,
     Plant_Lakeside_Reeds, Plant_LakeRock_A/B/C (+ LOD1)

Run:
  blender --background --factory-startup -t 2 --python build_plants.py
Flags:
  --no-render     Skip final showcase renders (still bakes impostor atlas, saves .blend & .glb)
  --fast-render   Use 20 Cycles samples instead of 36 for quicker preview iteration
"""

import math
import os
import sys
import random
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, Euler

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
if OUT_DIR not in sys.path:
    sys.path.insert(0, OUT_DIR)

TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)



from draw_plant_textures import (
    FOLIAGE_TILES,
    SURFACE_TILES,
    tile_uv_bounds,
    generate_all_base_textures,
    dilate_alpha_rgb,
)


# =============================================================================
# 1. IMAGE I/O & MATERIAL SYSTEM (<= 4 TEXTURES, <= 6 MATERIALS, ALPHA = MASK)
# =============================================================================

def save_rgba_png(arr_rgba: np.ndarray, filepath: str, already_bottom_up: bool = False) -> bpy.types.Image:
    h, w, c = arr_rgba.shape
    assert c == 4
    img_name = os.path.basename(filepath)
    if img_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[img_name])
    img = bpy.data.images.new(name=img_name, width=w, height=h, alpha=True, float_buffer=False)
    buf = arr_rgba if already_bottom_up else np.flipud(arr_rgba)
    buf = np.clip(buf, 0.0, 1.0).astype(np.float32)
    img.pixels.foreach_set(buf.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def make_cutout_foliage_material(name: str, img: bpy.types.Image, roughness: float = 0.88, spec: float = 0.05, sss: float = 0.08):
    """
    Strictly alpha-cutout (MASK, threshold 0.5) foliage material.
    Uses ShaderNodeMath (GREATER_THAN, 0.5) so BOTH Cycles and glTF 2.0 export strict MASK cutout (no BLEND!).
    """
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        try:
            mat.blend_method = "CLIP"
        except Exception:
            pass
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.5

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"

    clip_node = nt.nodes.new("ShaderNodeMath")
    clip_node.operation = "GREATER_THAN"
    clip_node.inputs[1].default_value = 0.50

    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Subsurface Weight" in bsdf.inputs and sss > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.015

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], clip_node.inputs[0])
    nt.links.new(clip_node.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_opaque_surface_material(name: str, img_rgb: bpy.types.Image, img_bump: bpy.types.Image, roughness: float = 0.86, bump_strength: float = 0.28):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = img_rgb
    tex_b = nt.nodes.new("ShaderNodeTexImage")
    tex_b.image = img_bump

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.02

    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials(img_foliage, img_surface, img_bump, img_impostor):
    """Strictly 5 materials (<= 6 limit), all Principled BSDF. Matte-natural foliage with zero plastic glare."""
    return {
        "foliage":        make_cutout_foliage_material("Mat_Plant_Foliage_Cutout", img_foliage, roughness=0.90, spec=0.05, sss=0.08),
        "foliage_glossy": make_cutout_foliage_material("Mat_Plant_Foliage_Glossy", img_foliage, roughness=0.62, spec=0.16, sss=0.06),
        "bark_soil":      make_opaque_surface_material("Mat_Plant_Bark_Soil", img_surface, img_bump, roughness=0.88, bump_strength=0.28),
        "lake_rock":      make_opaque_surface_material("Mat_Plant_LakeRock", img_surface, img_bump, roughness=0.78, bump_strength=0.42),
        "impostor":       make_cutout_foliage_material("Mat_Plant_Impostor_Cutout", img_impostor, roughness=0.92, spec=0.04, sss=0.0),
    }


# =============================================================================
# 2. GEOMETRY & OUTWARD CANOPY NORMAL UTILITIES
# =============================================================================

FOLIAGE_MAT_NAMES = {"Mat_Plant_Foliage_Cutout", "Mat_Plant_Foliage_Glossy", "Mat_Plant_Impostor_Cutout"}


def get_or_create_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def add_tapered_tube(
    bm: bmesh.types.BMesh,
    points,
    radii,
    sides: int,
    mat_idx: int,
    tile_name: str,
    cap_bottom: bool = True,
    cap_top: bool = True,
    v_tile_segments=None,
):
    """
    Add a smooth watertight tapered curved tube along `points` with matching `radii`.
    Optionally `v_tile_segments` is a list of tile names per segment (e.g. whitewashed lower trunk!).
    """
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    n_pts = len(points)
    prev_up = Vector((0.0, 0.0, 1.0))

    for i, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == n_pts - 1:
            tangent = (p - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0.0, 0.0, 1.0))

        # Construct stable frame around tangent
        ref = Vector((1.0, 0.0, 0.0)) if abs(tangent.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        binorm = tangent.cross(ref).normalized()
        norm = binorm.cross(tangent).normalized()

        ring = []
        for s in range(sides):
            ang = (s / float(sides)) * math.tau
            offset = (math.cos(ang) * norm + math.sin(ang) * binorm) * rad
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    created_faces = []
    for i in range(n_pts - 1):
        tname = v_tile_segments[i] if (v_tile_segments is not None) else tile_name
        u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES[tname], pad=0.008)
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True
            us0 = u0 + (u1 - u0) * (s / float(sides))
            us1 = u0 + (u1 - u0) * ((s + 1) / float(sides))
            uvs = [(us0, v0), (us1, v0), (us1, v1), (us0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
            created_faces.append(f)

    if cap_bottom and len(rings[0]) >= 3:
        tname = v_tile_segments[0] if v_tile_segments else tile_name
        u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES[tname], pad=0.01)
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        f.smooth = False
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        for loop in f.loops:
            loop[uv_layer].uv = (uc, vc)
        created_faces.append(f)

    if cap_top and len(rings[-1]) >= 3:
        tname = v_tile_segments[-1] if v_tile_segments else tile_name
        u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES[tname], pad=0.01)
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx
        f.smooth = False
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        for loop in f.loops:
            loop[uv_layer].uv = (uc, vc)
        created_faces.append(f)

    # Ensure outward normals on this solid tube
    bmesh.ops.recalc_face_normals(bm, faces=created_faces)


def add_cupped_foliage_card(
    bm: bmesh.types.BMesh,
    center: Vector,
    normal_dir: Vector,
    size_xy: tuple,
    tile_name: str,
    mat_idx: int,
    roll_rad: float = 0.0,
    dome_depth: float = 0.16,
    four_tri: bool = True,
    flip_u: bool = False,
):
    """
    Add a gently cupped 3D leaf-cluster card (4 tris with central raised vertex, or 2-tri folded quad).
    Cupping avoids flat cardboard look from oblique angles!
    """
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*FOLIAGE_TILES[tile_name], pad=0.005)
    if flip_u:
        u0, u1 = u1, u0

    n = normal_dir.normalized() if normal_dir.length > 1e-6 else Vector((0.0, 0.0, 1.0))
    ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.90 else Vector((1.0, 0.0, 0.0))
    t1 = ref.cross(n).normalized()
    t2 = n.cross(t1).normalized()
    cr, sr = math.cos(roll_rad), math.sin(roll_rad)
    right = t1 * cr + t2 * sr
    up = -t1 * sr + t2 * cr

    hx, hy = size_xy[0] * 0.5, size_xy[1] * 0.5
    d = dome_depth * min(size_xy[0], size_xy[1])

    if four_tri:
        # 5-vert softly domed diamond/quad -> 4 triangles, lush curved volume!
        vc = bm.verts.new(center + n * d)
        v_bl = bm.verts.new(center - right * hx - up * hy - n * (d * 0.35))
        v_br = bm.verts.new(center + right * hx - up * hy - n * (d * 0.35))
        v_tr = bm.verts.new(center + right * hx + up * hy - n * (d * 0.35))
        v_tl = bm.verts.new(center - right * hx + up * hy - n * (d * 0.35))

        uc, vc_uv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        tris = [
            ((v_bl, v_br, vc), [(u0, v0), (u1, v0), (uc, vc_uv)]),
            ((v_br, v_tr, vc), [(u1, v0), (u1, v1), (uc, vc_uv)]),
            ((v_tr, v_tl, vc), [(u1, v1), (u0, v1), (uc, vc_uv)]),
            ((v_tl, v_bl, vc), [(u0, v1), (u0, v0), (uc, vc_uv)]),
        ]
        for verts, uvs in tris:
            f = bm.faces.new(verts)
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    else:
        # 4-vert folded quad (2 triangles) bent softly along vertical crease
        v_bl = bm.verts.new(center - right * hx - up * hy - n * (d * 0.45))
        v_br = bm.verts.new(center + right * hx - up * hy + n * (d * 0.25))
        v_tr = bm.verts.new(center + right * hx + up * hy - n * (d * 0.45))
        v_tl = bm.verts.new(center - right * hx + up * hy + n * (d * 0.25))
        f = bm.faces.new((v_bl, v_br, v_tr, v_tl))
        f.material_index = mat_idx
        f.smooth = True
        for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            loop[uv_layer].uv = uv


def finalize_plant_mesh(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list,
    location=(0.0, 0.0, 0.0),
    collection_name: str = "Plants_LOD0",
    normal_mode: str = "sphere",
    normal_center: Vector = None,
    up_bias: float = 0.18,
    ground_z0: bool = True,
):
    """
    Convert BMesh to Blender Object, ground lowest vertex to local z=0.0,
    and apply unified outward custom split normals to all foliage loops!
    """
    bm.verts.ensure_lookup_table()
    if ground_z0 and len(bm.verts) > 0:
        min_z = min(v.co.z for v in bm.verts)
        if abs(min_z) > 1e-6:
            shift_z = -min_z
            for v in bm.verts:
                v.co.z += shift_z
            if normal_center is not None:
                normal_center = Vector((normal_center.x, normal_center.y, normal_center.z + shift_z))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for m in materials:
        mesh.materials.append(m)

    # Apply unified outward canopy normals ONLY to foliage-material loops; keep bark/rock geometric normals!
    foliage_mat_indices = {i for i, m in enumerate(materials) if m and m.name in FOLIAGE_MAT_NAMES}
    if foliage_mat_indices and normal_mode != "none":
        # Compute default canopy center from foliage vertices if not provided
        if normal_center is None:
            f_verts = set()
            for poly in mesh.polygons:
                if poly.material_index in foliage_mat_indices:
                    f_verts.update(poly.vertices)
            if f_verts:
                pts = [mesh.vertices[vi].co for vi in f_verts]
                zs = [p.z for p in pts]
                cx = sum(p.x for p in pts) / len(pts)
                cy = sum(p.y for p in pts) / len(pts)
                cz = 0.5 * (min(zs) + max(zs)) - 0.18 * (max(zs) - min(zs))
                normal_center = Vector((cx, cy, cz))
            else:
                normal_center = Vector((0.0, 0.0, 1.0))

        # Gather existing corner normals for non-foliage faces
        loop_normals = [Vector((0.0, 0.0, 1.0))] * len(mesh.loops)
        for poly in mesh.polygons:
            is_foliage = poly.material_index in foliage_mat_indices
            for li in poly.loop_indices:
                vi = mesh.loops[li].vertex_index
                vco = mesh.vertices[vi].co
                if not is_foliage:
                    # Keep natural smooth/faceted normal for trunks, stakes, rocks
                    loop_normals[li] = mesh.vertices[vi].normal.copy() if poly.use_smooth else poly.normal.copy()
                else:
                    if normal_mode == "sphere":
                        d = (vco - normal_center)
                        if d.length < 1e-5:
                            d = Vector((0.0, 0.0, 1.0))
                        else:
                            d.normalize()
                        d = (d * (1.0 - up_bias) + Vector((0.0, 0.0, 1.0)) * up_bias).normalized()
                        loop_normals[li] = d
                    elif normal_mode == "hedge_x":
                        # Outward in Y + strong upward Z (identical at x=-0.5 and x=+0.5 for seamless tiling!)
                        d = Vector((0.0, vco.y - normal_center.y, max(vco.z - normal_center.z, 0.05) * 1.15))
                        if d.length < 1e-5:
                            d = Vector((0.0, 0.0, 1.0))
                        loop_normals[li] = (d.normalized() * 0.78 + Vector((0.0, 0.0, 1.0)) * 0.22).normalized()
                    elif normal_mode == "up_radial":
                        # Groundcover / flowerbed / water lily / reeds: soft upward + subtle radial outward
                        d = Vector((vco.x - normal_center.x, vco.y - normal_center.y, 0.0))
                        if d.length > 1e-5:
                            d.normalize()
                        loop_normals[li] = (d * (1.0 - up_bias) + Vector((0.0, 0.0, 1.0)) * up_bias).normalized()
                    else:
                        loop_normals[li] = Vector((0.0, 0.0, 1.0))

        mesh.normals_split_custom_set([tuple(n) for n in loop_normals])

    obj = bpy.data.objects.new(name, mesh)
    col = get_or_create_collection(collection_name)
    col.objects.link(obj)
    obj.location = Vector(location)
    return obj


# =============================================================================
# 3. CATEGORY 1: ROYAL PALM STYLE (大王椰一类高棕榈, 高/中两款 + LOD1)
# =============================================================================

def add_palm_frond_ribbon(
    bm: bmesh.types.BMesh,
    origin: Vector,
    azim: float,
    length: float,
    width: float,
    pitch_start: float,
    droop_end: float,
    segs: int,
    mat_idx: int,
    v_fold: bool = True,
    roll: float = 0.0,
):
    """Gracefully arching curved palm frond ribbon with 3D V-trough cross-section."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*FOLIAGE_TILES["palm_frond"], pad=0.004)
    um = 0.5 * (u0 + u1)

    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0.0))
    rows = []

    for i in range(segs + 1):
        t = i / float(segs)
        # Parabolic graceful arch: rises steeply from crownshaft, then sweeps outward & droops softly
        horiz = length * (t * 0.94 + 0.06 * t * t)
        vert = length * (math.sin(pitch_start) * t - droop_end * (t ** 2.15))
        center = origin + dir_xy * horiz + Vector((0.0, 0.0, vert))

        # Width envelope along frond (full across middle, tapering smoothly at base & tip)
        w_env = math.sin(math.pi * (0.12 + 0.84 * t)) ** 0.55
        hw = width * 0.5 * (0.45 + 0.65 * w_env)
        # Slight natural roll twist + V-trough droop on outer leaflet margins
        s_vec = (side_xy * math.cos(roll * t) + Vector((0.0, 0.0, 1.0)) * math.sin(roll * t)).normalized()
        drop_z = -hw * 0.28 * (0.4 + 0.6 * t)

        if v_fold:
            v_l = bm.verts.new(center - s_vec * hw + Vector((0.0, 0.0, drop_z)))
            v_m = bm.verts.new(center + Vector((0.0, 0.0, hw * 0.08)))
            v_r = bm.verts.new(center + s_vec * hw + Vector((0.0, 0.0, drop_z)))
            rows.append((v_l, v_m, v_r, v0 + (v1 - v0) * t))
        else:
            v_l = bm.verts.new(center - s_vec * hw + Vector((0.0, 0.0, drop_z * 0.6)))
            v_r = bm.verts.new(center + s_vec * hw + Vector((0.0, 0.0, drop_z * 0.6)))
            rows.append((v_l, v_r, v0 + (v1 - v0) * t))

    for i in range(segs):
        if v_fold:
            l0, m0, r0, vt0 = rows[i]
            l1, m1, r1, vt1 = rows[i + 1]
            # Wind counter-clockwise from above (+Z geometric normal!) so Cycles never shadow-terminates!
            f1 = bm.faces.new((l0, l1, m1, m0))
            f2 = bm.faces.new((m0, m1, r1, r0))
            for f, uvs in (
                (f1, [(u0, vt0), (u0, vt1), (um, vt1), (um, vt0)]),
                (f2, [(um, vt0), (um, vt1), (u1, vt1), (u1, vt0)]),
            ):
                f.material_index = mat_idx
                f.smooth = True
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
        else:
            l0, r0, vt0 = rows[i]
            l1, r1, vt1 = rows[i + 1]
            f = bm.faces.new((l0, l1, r1, r0))
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, vt0), (u0, vt1), (u1, vt1), (u1, vt0)]):
                loop[uv_layer].uv = uv


def build_palm(name: str, mats: dict, tall: bool, lod: int, location=(0.0, 0.0, 0.0), seed: int = 11):
    """
    Royal Palm style (外形像大王椰):
    - Tall: ~12.0m tall (3.5-4 building stories per photo 07 & 10), whitewashed base 1.2m, green crownshaft, 20 fronds
    - Mid:  ~8.0m tall (per video 058/060), natural ringed ash-grey trunk, green crownshaft, 16 fronds
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage_glossy"]]
    m_bark, m_leaf = 0, 1

    if tall:
        trunk_h = 8.4
        cs_h = 1.65
        base_r = 0.25
        swell_r = 0.265
        top_r = 0.17
        frond_len = 3.35
        frond_w = 1.52
        white_base = True
    else:
        trunk_h = 5.2
        cs_h = 1.20
        base_r = 0.20
        swell_r = 0.21
        top_r = 0.14
        frond_len = 2.65
        frond_w = 1.26
        white_base = False

    # Build smooth ringed trunk + green crownshaft
    sides = 10 if lod == 0 else 6
    n_seg = 10 if lod == 0 else 4
    pts = []
    rads = []
    tiles = []
    lean_x = 0.18 if tall else -0.14
    lean_y = 0.10 if tall else 0.12

    for i in range(n_seg + 1):
        t = i / float(n_seg)
        z = trunk_h * t
        # Slight organic S-sway and characteristic royal palm subtle mid-lower swell
        px = lean_x * math.sin(t * math.pi * 0.85)
        py = lean_y * (t ** 1.3)
        swell = math.sin(t * math.pi) * (swell_r - 0.5 * (base_r + top_r))
        r = base_r * (1.0 - t) + top_r * t + swell * 0.65
        if i == 0:
            r *= 1.12  # subtle root flare
        pts.append((px, py, z))
        rads.append(r)
        if i < n_seg:
            if white_base and z < 1.25:
                tiles.append("palm_bark_white")
            else:
                tiles.append("palm_bark")

    # Green crownshaft rising smoothly from top of ash-grey trunk
    cs_steps = 3 if lod == 0 else 1
    top_x, top_y, _ = pts[-1]
    for j in range(1, cs_steps + 1):
        t = j / float(cs_steps)
        z = trunk_h + cs_h * t
        r = top_r * (1.03 - 0.16 * t)
        pts.append((top_x + lean_x * 0.04 * t, top_y + lean_y * 0.04 * t, z))
        rads.append(r)
        tiles.append("palm_crownshaft")

    add_tapered_tube(bm, pts, rads, sides=sides, mat_idx=m_bark, tile_name="palm_bark", v_tile_segments=tiles)

    crown_origin = Vector(pts[-1]) + Vector((0.0, 0.0, -0.12))

    # Tiered arching feathery fronds
    if lod == 0:
        tiers = [
            # (count, len_mul, pitch_start, droop_end, z_off, roll_amp)
            (5, 0.74, 1.18, 0.42,  0.14, 0.14),   # upper erect young fronds
            (9, 1.00, 0.72, 0.78,  0.04, 0.26),   # main arching horizontal crown
            (9, 0.96, 0.34, 0.92, -0.10, 0.30),   # lower sweeping fronds
        ]
        if not tall:
            tiers = [
                (4, 0.74, 1.15, 0.42,  0.12, 0.14),
                (7, 1.00, 0.70, 0.78,  0.02, 0.24),
                (7, 0.94, 0.32, 0.92, -0.08, 0.28),
            ]
        segs = 5
        v_fold = True
    else:
        tiers = [
            (3, 0.76, 1.12, 0.44,  0.10, 0.10),
            (5, 1.00, 0.66, 0.80,  0.00, 0.18),
            (4, 0.92, 0.28, 0.94, -0.10, 0.20),
        ]
        segs = 3
        v_fold = False

    for ti, (cnt, lmul, pitch, droop, zoff, ramp) in enumerate(tiers):
        for k in range(cnt):
            az = (k / float(cnt)) * math.tau + ti * 0.43 + rng.uniform(-0.14, 0.14)
            L = frond_len * lmul * rng.uniform(0.92, 1.08)
            W = frond_w * (0.88 if ti == 0 else 1.02) * rng.uniform(0.94, 1.06)
            add_palm_frond_ribbon(
                bm,
                origin=crown_origin + Vector((0.0, 0.0, zoff)),
                azim=az,
                length=L,
                width=W,
                pitch_start=pitch + rng.uniform(-0.08, 0.08),
                droop_end=droop + rng.uniform(-0.06, 0.06),
                segs=segs,
                mat_idx=m_leaf,
                v_fold=v_fold,
                roll=rng.uniform(-ramp, ramp),
            )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere",
        normal_center=crown_origin + Vector((0.0, 0.0, -0.8)),
        up_bias=0.35,
    )


# =============================================================================
# 4. BROADLEAF & FLOWERING TREES HELPER (REAL BRANCHES + MULTI-LOBE FLUFFY CANOPY)
# =============================================================================

def populate_lobe_foliage(
    bm: bmesh.types.BMesh,
    lobes,
    mat_idx: int,
    tile_weights,
    card_size_range,
    cards_per_lobe: int,
    four_tri: bool,
    rng: random.Random,
    inner_shadow_tile: str = "broadleaf_shadow",
    inner_ratio: float = 0.26,
    dome_depth: float = 0.17,
):
    """
    Populate multi-lobed volumetric canopy with layered inner-shadow cards + outer sunlit cards.
    Uses golden-angle Fibonacci spherical distribution + organic jitter so canopies look
    genuinely full and fluffy from EVERY angle (ground eye-level, 3/4, AND top-down aerial)!
    """
    tiles_pool = []
    for tname, w in tile_weights:
        tiles_pool.extend([tname] * w)

    golden = math.pi * (3.0 - math.sqrt(5.0))
    for (cx, cy, cz, rx, ry, rz, lobe_mul) in lobes:
        cnt = max(4, int(round(cards_per_lobe * lobe_mul)))
        n_inner = int(cnt * inner_ratio)
        n_outer = cnt - n_inner

        # Inner dark depth shell (blocks sky peek-through and builds lush shadow depth!)
        for i in range(n_inner):
            y_u = 1.0 - 2.0 * ((i + 0.5) / max(n_inner, 1))
            r_xy = math.sqrt(max(1.0 - y_u * y_u, 0.0))
            th = golden * i + rng.uniform(-0.35, 0.35)
            d = Vector((math.cos(th) * r_xy, math.sin(th) * r_xy, y_u))
            rad_scale = rng.uniform(0.32, 0.62)
            pos = Vector((cx + d.x * rx * rad_scale, cy + d.y * ry * rad_scale, cz + d.z * rz * rad_scale))
            sz = rng.uniform(*card_size_range) * rng.uniform(0.95, 1.18)
            # Tilt slightly off-tangent so cards interlock volumetrically
            n_dir = (d + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.25, 0.35)))).normalized()
            add_cupped_foliage_card(
                bm, pos, n_dir, (sz, sz * rng.uniform(0.88, 1.12)),
                inner_shadow_tile, mat_idx,
                roll_rad=rng.uniform(0.0, math.tau),
                dome_depth=dome_depth, four_tri=four_tri, flip_u=rng.random() < 0.5,
            )

        # Outer sunlit billowy leaf shell
        for i in range(n_outer):
            y_u = 1.0 - 2.0 * ((i + 0.5) / max(n_outer, 1))
            # Slightly bias upward/sideward coverage so underside shows branches while crown looks full
            y_u = max(-0.82, y_u)
            r_xy = math.sqrt(max(1.0 - y_u * y_u, 0.0))
            th = golden * (i + 7) + rng.uniform(-0.28, 0.28)
            d = Vector((math.cos(th) * r_xy, math.sin(th) * r_xy, y_u))
            rad_scale = rng.uniform(0.74, 1.03)
            pos = Vector((cx + d.x * rx * rad_scale, cy + d.y * ry * rad_scale, cz + d.z * rz * rad_scale))
            sz = rng.uniform(*card_size_range)
            # Mix radial-facing cards & cross-tilted cards (~25%) so silhouette never turns thin edge-on!
            if i % 4 == 0:
                cross_dir = Vector((-d.y, d.x, 0.35)).normalized()
                n_dir = (d * 0.55 + cross_dir * 0.45).normalized()
            else:
                n_dir = (d + Vector((rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), rng.uniform(-0.18, 0.30)))).normalized()
            tname = rng.choice(tiles_pool)
            add_cupped_foliage_card(
                bm, pos, n_dir, (sz, sz * rng.uniform(0.86, 1.14)),
                tname, mat_idx,
                roll_rad=rng.uniform(0.0, math.tau),
                dome_depth=dome_depth, four_tri=four_tri, flip_u=rng.random() < 0.5,
            )


def build_broadleaf_tree(name: str, mats: dict, style: str, lod: int, location=(0.0, 0.0, 0.0), seed: int = 21):
    """
    3 distinct broadleaf street trees (外形像小叶榕/香樟/秋枫一类岭南常绿阔叶树):
      - style="round":      Full lush umbrella dome (H=8.5m, W=6.8m)
      - style="tall":       Upright multi-tiered oval avenue tree (H=9.8m, W=5.6m)
      - style="whitetrunk": Spreading street tree with lower 1.2m whitewashed trunk (H=6.8m, W=5.2m, <= 1500 tris!)
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_bark, m_leaf = 0, 1

    if style == "round":
        fork_z = 2.45
        base_r, fork_r = 0.27, 0.18
        limb_defs = [
            ((0.0, 0.0, fork_z), (1.75, 0.45, 4.9), (2.45, 0.70, 5.8), 0.13, 0.045),
            ((0.0, 0.0, fork_z), (-1.55, 0.95, 5.0), (-2.30, 1.35, 5.9), 0.13, 0.045),
            ((0.0, 0.0, fork_z), (-0.40, -1.75, 4.8), (-0.65, -2.45, 5.7), 0.125, 0.042),
            ((0.0, 0.0, fork_z), (0.85, -1.35, 5.1), (1.45, -2.05, 6.1), 0.12, 0.040),
            ((0.0, 0.0, fork_z), (0.15, 1.45, 5.3), (0.35, 2.05, 6.6), 0.125, 0.042),
            ((0.0, 0.0, fork_z), (-0.15, -0.10, 5.6), (0.10, 0.15, 7.1), 0.135, 0.045),
        ]
        lobes = [
            (0.00,  0.00, 5.75, 2.55, 2.55, 1.85, 1.45),
            (1.45,  0.42, 5.20, 1.75, 1.65, 1.45, 0.90),
            (-1.38, 0.85, 5.30, 1.75, 1.70, 1.45, 0.90),
            (-0.45,-1.48, 5.10, 1.75, 1.70, 1.40, 0.90),
            (0.95, -1.25, 5.25, 1.60, 1.60, 1.35, 0.80),
            (0.20,  1.35, 5.55, 1.65, 1.60, 1.40, 0.80),
            (-0.12, 0.08, 6.75, 1.95, 1.90, 1.25, 0.90),
        ]
        card_sz = (1.35, 1.78) if lod == 0 else (1.95, 2.45)
        cards_per_lobe = 48 if lod == 0 else 11
        tile_w = [("broadleaf_deep", 5), ("broadleaf_mid", 3)]
        whitewash = False
        crown_center = Vector((0.0, 0.0, 5.35))

    elif style == "tall":
        fork_z = 2.85
        base_r, fork_r = 0.25, 0.165
        limb_defs = [
            ((0.0, 0.0, fork_z), (1.15, 0.55, 5.5), (1.70, 0.85, 6.8), 0.12, 0.042),
            ((0.0, 0.0, fork_z), (-1.20, 0.65, 5.7), (-1.75, 0.95, 7.1), 0.12, 0.042),
            ((0.0, 0.0, fork_z), (-0.30, -1.25, 5.4), (-0.55, -1.80, 6.7), 0.115, 0.040),
            ((0.0, 0.0, fork_z), (0.85, -0.95, 6.0), (1.25, -1.35, 7.6), 0.11, 0.038),
            ((0.0, 0.0, fork_z), (0.05, 0.15, 6.4), (0.15, 0.25, 8.4), 0.13, 0.042),
        ]
        lobes = [
            (0.05,  0.10, 6.50, 1.75, 1.75, 1.85, 1.15),
            (1.30,  0.65, 5.95, 1.40, 1.35, 1.35, 0.90),
            (-1.35, 0.70, 6.25, 1.40, 1.35, 1.40, 0.90),
            (-0.35,-1.35, 5.80, 1.45, 1.40, 1.30, 0.90),
            (0.95, -1.05, 6.80, 1.30, 1.30, 1.35, 0.85),
            (0.10,  0.20, 8.20, 1.55, 1.50, 1.45, 1.00),
            (-0.35, 0.45, 7.50, 1.30, 1.25, 1.25, 0.75),
        ]
        card_sz = (1.28, 1.68) if lod == 0 else (1.85, 2.30)
        cards_per_lobe = 48 if lod == 0 else 11
        tile_w = [("broadleaf_deep", 4), ("broadleaf_mid", 4)]
        whitewash = False
        crown_center = Vector((0.0, 0.0, 6.30))

    else:  # "whitetrunk" — medium-large street tree with lower 1.2m whitewashed trunk (<= 1500 tris!)
        fork_z = 2.25
        base_r, fork_r = 0.21, 0.145
        limb_defs = [
            ((0.0, 0.0, fork_z), (1.35, 0.35, 4.1), (1.90, 0.55, 4.8), 0.105, 0.036),
            ((0.0, 0.0, fork_z), (-1.25, 0.70, 4.2), (-1.85, 1.05, 4.9), 0.105, 0.036),
            ((0.0, 0.0, fork_z), (-0.30, -1.30, 4.0), (-0.50, -1.85, 4.7), 0.10, 0.035),
            ((0.0, 0.0, fork_z), (0.75, -1.00, 4.3), (1.15, -1.45, 5.1), 0.095, 0.034),
            ((0.0, 0.0, fork_z), (0.05, 0.10, 4.6), (0.15, 0.15, 5.6), 0.105, 0.036),
        ]
        lobes = [
            (0.00,  0.00, 4.65, 2.05, 2.05, 1.55, 1.28),
            (1.15,  0.32, 4.30, 1.38, 1.35, 1.15, 0.80),
            (-1.10, 0.62, 4.38, 1.38, 1.35, 1.15, 0.80),
            (-0.28,-1.12, 4.22, 1.38, 1.35, 1.12, 0.80),
            (0.72, -0.88, 4.42, 1.28, 1.28, 1.12, 0.72),
            (0.08,  0.12, 5.42, 1.55, 1.50, 1.05, 0.85),
        ]
        card_sz = (1.18, 1.52) if lod == 0 else (1.70, 2.15)
        cards_per_lobe = 42 if lod == 0 else 10
        tile_w = [("broadleaf_deep", 4), ("broadleaf_mid", 4)]
        whitewash = True
        crown_center = Vector((0.0, 0.0, 4.55))

    # Build organic curved trunk (lower 1.2m whitewashed if style == "whitetrunk")
    t_sides = 8 if lod == 0 else 5
    if whitewash:
        t_pts = [
            (0.0, 0.0, 0.0),
            (0.03, -0.02, 0.60),
            (0.05, -0.02, 1.20),   # crisp lime-paint top line at 1.20m!
            (0.03, 0.01, 1.80),
            (0.0, 0.0, fork_z + 0.15),
        ]
        t_rads = [base_r * 1.18, base_r * 0.96, base_r * 0.88, fork_r * 1.05, fork_r]
        t_tiles = ["bark_whitewash", "bark_whitewash", "broadleaf_bark", "broadleaf_bark"]
    else:
        t_pts = [
            (0.0, 0.0, 0.0),
            (0.05, -0.03, fork_z * 0.35),
            (-0.02, 0.04, fork_z * 0.72),
            (0.0, 0.0, fork_z + 0.18),
        ]
        t_rads = [base_r * 1.22, base_r * 0.96, base_r * 0.86, fork_r]
        t_tiles = ["broadleaf_bark"] * (len(t_pts) - 1)

    add_tapered_tube(bm, t_pts, t_rads, sides=t_sides, mat_idx=m_bark, tile_name="broadleaf_bark", v_tile_segments=t_tiles)

    # Primary & secondary limbs
    limb_sides = 6 if lod == 0 else 4
    use_limbs = limb_defs if lod == 0 else limb_defs[:3]
    for p0, p1, p2, r0, r2 in use_limbs:
        pts_l = [p0, p1, p2] if lod == 0 else [p0, p1]
        rads_l = [r0, 0.55 * (r0 + r2), r2] if lod == 0 else [r0, r2 * 1.4]
        add_tapered_tube(bm, pts_l, rads_l, sides=limb_sides, mat_idx=m_bark, tile_name="broadleaf_bark")

    populate_lobe_foliage(
        bm, lobes, m_leaf, tile_w, card_sz, cards_per_lobe,
        four_tri=(lod == 0), rng=rng,
        inner_shadow_tile="broadleaf_shadow",
        inner_ratio=0.25 if lod == 0 else 0.18,
    )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere", normal_center=crown_center, up_bias=0.22,
    )


# =============================================================================
# 5. CATEGORY 3: NEWLY PLANTED STAKED SAPLING (细干、三角木支撑、树坑露红土)
# =============================================================================

def build_sapling_staked(name: str, mats: dict, lod: int, location=(0.0, 0.0, 0.0), seed: int = 31):
    """
    Newly planted campus sapling (reference: 12_书山亭子.jpeg, 27_红色人行道.jpg, fence_ref.jpg):
    - Total height ~3.6m, compact upright young crown ~1.55m dia
    - Slender trunk (r=0.042m -> 0.020m)
    - 3-pole wooden tripod support tied around trunk at z=1.65m with cloth lashing collar, pole tips crossing 0.22m above tie
    - Exposed Maoming reddish-brown laterite soil tree pit mound (dia ~1.18m, z=0..0.055m)
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_bark, m_leaf = 0, 1
    uv_layer = bm.loops.layers.uv.verify()

    # 1. Exposed reddish-brown soil tree-pit mound (clean closed disc z=0.0..0.055m)
    pit_sides = 14 if lod == 0 else 8
    pit_r = 0.59
    u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES["red_soil"], pad=0.008)
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ur, vr = 0.48 * (u1 - u0), 0.48 * (v1 - v0)

    v_top_c = bm.verts.new((0.0, 0.0, 0.052))
    v_bot_c = bm.verts.new((0.0, 0.0, 0.0))
    ring_top = []
    ring_bot = []
    for s in range(pit_sides):
        ang = (s / float(pit_sides)) * math.tau
        rad_j = pit_r * (1.0 + 0.06 * math.sin(ang * 3.0 + 0.5) + 0.04 * math.cos(ang * 5.0))
        x, y = math.cos(ang) * rad_j, math.sin(ang) * rad_j
        ring_top.append(bm.verts.new((x * 0.90, y * 0.90, 0.022 + 0.008 * math.sin(ang * 4.0))))
        ring_bot.append(bm.verts.new((x, y, 0.0)))

    pit_faces = []
    for s in range(pit_sides):
        sn = (s + 1) % pit_sides
        a0 = (s / float(pit_sides)) * math.tau
        a1 = (sn / float(pit_sides)) * math.tau
        # Top organic slope
        f1 = bm.faces.new((v_top_c, ring_top[s], ring_top[sn]))
        f2 = bm.faces.new((ring_top[s], ring_bot[s], ring_bot[sn], ring_top[sn]))
        f3 = bm.faces.new((v_bot_c, ring_bot[sn], ring_bot[s]))
        for f in (f1, f2, f3):
            f.material_index = m_bark
            f.smooth = (f != f3)
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (uc + (co.x / pit_r) * ur, vc + (co.y / pit_r) * vr)
            pit_faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=pit_faces)

    # 2. Slender sapling trunk + ascending young branches
    t_sides = 6 if lod == 0 else 4
    add_tapered_tube(
        bm,
        [(0.0, 0.0, 0.02), (0.015, 0.01, 1.10), (-0.01, 0.02, 2.05), (0.01, 0.0, 2.95)],
        [0.044, 0.036, 0.027, 0.016],
        sides=t_sides, mat_idx=m_bark, tile_name="broadleaf_bark",
    )
    if lod == 0:
        for az, zh, reach, top_z in [
            (0.3, 1.95, 0.52, 2.95),
            (2.2, 2.05, 0.48, 3.05),
            (4.1, 1.90, 0.54, 2.90),
            (5.4, 2.25, 0.42, 3.25),
        ]:
            p0 = (0.0, 0.0, zh)
            p1 = (math.cos(az) * reach * 0.55, math.sin(az) * reach * 0.55, 0.5 * (zh + top_z))
            p2 = (math.cos(az) * reach, math.sin(az) * reach, top_z)
            add_tapered_tube(bm, [p0, p1, p2], [0.020, 0.014, 0.008], sides=4, mat_idx=m_bark, tile_name="bark_dark_twig")

    # 3. Triangular 3-pole wooden tripod support (meeting at z=1.65m, crossing 0.24m past tie!)
    stake_sides = 6 if lod == 0 else 4
    tie_z = 1.65
    foot_r = 0.68
    for k in range(3):
        ang = (k / 3.0) * math.tau + 0.35
        # Slight tangential offset so 3 poles nest around the trunk cleanly without clipping!
        tan_off = Vector((-math.sin(ang), math.cos(ang), 0.0)) * 0.048
        rad_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        foot = rad_dir * foot_r + tan_off * 0.3
        foot.z = 0.0
        tie_pt = rad_dir * 0.055 + tan_off + Vector((0.0, 0.0, tie_z))
        # Extend pole 0.24m past the tie point just like photo 12 & 27!
        pole_dir = (tie_pt - foot).normalized()
        tip = tie_pt + pole_dir * 0.24
        # Slight bottom push down to exact z=0
        add_tapered_tube(bm, [foot, tie_pt, tip], [0.025, 0.022, 0.019], sides=stake_sides, mat_idx=m_bark, tile_name="wood_stake")

    # Cloth/hemp lashing collar tying poles around trunk at z=1.65m
    add_tapered_tube(
        bm,
        [(0.0, 0.0, tie_z - 0.07), (0.0, 0.0, tie_z + 0.07)],
        [0.088, 0.088],
        sides=8 if lod == 0 else 5,
        mat_idx=m_bark, tile_name="lashing_tie",
    )

    # 4. Compact upright natural oval young crown (z = 1.95m .. 3.65m, matching 12_书山亭子.jpeg)
    lobes = [
        (0.00,  0.00, 2.75, 0.56, 0.56, 0.78, 1.10),
        (0.24,  0.16, 2.60, 0.42, 0.42, 0.48, 0.72),
        (-0.26, 0.14, 2.70, 0.42, 0.42, 0.50, 0.72),
        (0.02, -0.26, 2.58, 0.42, 0.42, 0.46, 0.68),
        (0.00,  0.02, 3.28, 0.36, 0.36, 0.44, 0.78),
    ]
    populate_lobe_foliage(
        bm, lobes, m_leaf,
        tile_weights=[("sapling_leaf", 5), ("broadleaf_mid", 2)],
        card_size_range=(0.56, 0.78) if lod == 0 else (0.85, 1.08),
        cards_per_lobe=28 if lod == 0 else 6,
        four_tri=(lod == 0), rng=rng,
        inner_shadow_tile="broadleaf_deep", inner_ratio=0.18,
    )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere", normal_center=Vector((0.0, 0.0, 2.55)), up_bias=0.25,
    )


# =============================================================================
# 6. CATEGORY 4: FLOWERING TREES (凤凰木式橙红花 + 紫花小树)
# =============================================================================

def build_flowering_phoenix(name: str, mats: dict, lod: int, location=(0.0, 0.0, 0.0), seed: int = 41):
    """
    Flamboyant / Phoenix tree style (外形像凤凰木, photo 10 bottom-right):
    - Wide flat-topped spreading umbrella crown: H=7.6m, crown diameter=8.2m!
    - Sturdy spreading limbs branching low from z=2.3m
    - Feathery emerald bipinnate green lower canopy + fiery orange-red blossoms crowning the wide flat top!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_bark, m_leaf = 0, 1

    # Sturdy trunk with natural bend
    add_tapered_tube(
        bm,
        [(0.0, 0.0, 0.0), (0.08, -0.05, 1.10), (0.04, 0.03, 2.35)],
        [0.32, 0.25, 0.21],
        sides=8 if lod == 0 else 5, mat_idx=m_bark, tile_name="broadleaf_bark",
    )

    # 6 wide umbrella-spreading limbs
    limb_specs = [
        (0.20, 3.15, 5.45),
        (1.25, 3.00, 5.55),
        (2.30, 3.25, 5.35),
        (3.35, 3.05, 5.50),
        (4.40, 3.20, 5.40),
        (5.45, 2.95, 5.60),
    ]
    use_limbs = limb_specs if lod == 0 else limb_specs[::2]
    for az, reach, tz in use_limbs:
        p0 = (0.04, 0.03, 2.25)
        p1 = (math.cos(az) * reach * 0.52, math.sin(az) * reach * 0.52, 4.15)
        p2 = (math.cos(az) * reach, math.sin(az) * reach, tz)
        add_tapered_tube(
            bm, [p0, p1, p2] if lod == 0 else [p0, p2],
            [0.14, 0.095, 0.045] if lod == 0 else [0.14, 0.055],
            sides=6 if lod == 0 else 4, mat_idx=m_bark, tile_name="broadleaf_bark",
        )

    # Lower spreading feathery emerald foliage layer (umbrella underside & mid)
    green_lobes = [
        (0.0, 0.0, 5.35, 2.45, 2.45, 0.95, 1.15),
    ]
    for az, reach, tz in limb_specs:
        green_lobes.append((math.cos(az) * reach * 0.85, math.sin(az) * reach * 0.85, tz - 0.15, 1.65, 1.60, 0.85, 0.88))

    populate_lobe_foliage(
        bm, green_lobes, m_leaf,
        tile_weights=[("phoenix_foliage", 6), ("broadleaf_mid", 1)],
        card_size_range=(1.40, 1.85) if lod == 0 else (2.15, 2.65),
        cards_per_lobe=28 if lod == 0 else 6,
        four_tri=(lod == 0), rng=rng,
        inner_shadow_tile="broadleaf_deep", inner_ratio=0.22,
    )

    # Upper flat-topped billowing fiery orange-red blossom canopy!
    flower_lobes = [
        (0.0, 0.0, 6.25, 2.55, 2.55, 0.85, 1.25),
    ]
    for az, reach, tz in limb_specs:
        flower_lobes.append((math.cos(az) * reach * 0.90, math.sin(az) * reach * 0.90, tz + 0.55, 1.65, 1.60, 0.78, 0.95))

    populate_lobe_foliage(
        bm, flower_lobes, m_leaf,
        tile_weights=[("phoenix_flower", 6), ("phoenix_foliage", 1)],
        card_size_range=(1.35, 1.78) if lod == 0 else (2.10, 2.60),
        cards_per_lobe=29 if lod == 0 else 7,
        four_tri=(lod == 0), rng=rng,
        inner_shadow_tile="phoenix_foliage", inner_ratio=0.14,
    )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere", normal_center=Vector((0.0, 0.0, 4.65)), up_bias=0.32,
    )


def build_flowering_purple(name: str, mats: dict, lod: int, location=(0.0, 0.0, 0.0), seed: int = 42):
    """
    Purple/pink flowering small campus tree (外形像美丽异木棉/宫粉紫荆, photo 09_钟塔楼_街景.jpg):
    - Height ~4.6m, airy multi-branching crown diameter ~3.6m, <= 1500 tris
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_bark, m_leaf = 0, 1

    add_tapered_tube(
        bm,
        [(0.0, 0.0, 0.0), (-0.04, 0.03, 0.85), (0.02, -0.02, 1.75)],
        [0.135, 0.105, 0.085],
        sides=7 if lod == 0 else 5, mat_idx=m_bark, tile_name="broadleaf_bark",
    )

    branches = [
        (0.4, 1.25, 3.25),
        (1.9, 1.18, 3.40),
        (3.4, 1.28, 3.15),
        (4.9, 1.15, 3.35),
        (0.9, 0.45, 3.75),
    ]
    use_b = branches if lod == 0 else branches[:3]
    for az, reach, tz in use_b:
        p0 = (0.02, -0.02, 1.65)
        p1 = (math.cos(az) * reach * 0.55, math.sin(az) * reach * 0.55, 2.55)
        p2 = (math.cos(az) * reach, math.sin(az) * reach, tz)
        add_tapered_tube(
            bm, [p0, p1, p2] if lod == 0 else [p0, p2],
            [0.062, 0.042, 0.020] if lod == 0 else [0.060, 0.026],
            sides=5 if lod == 0 else 4, mat_idx=m_bark, tile_name="broadleaf_bark",
        )

    lobes = [
        (0.00, 0.00, 3.30, 1.32, 1.32, 0.98, 1.28),
        (0.84, 0.34, 3.12, 0.92, 0.88, 0.74, 0.82),
        (-0.42, 0.80, 3.24, 0.90, 0.90, 0.74, 0.82),
        (-0.82,-0.36, 3.08, 0.94, 0.90, 0.72, 0.82),
        (0.30, -0.78, 3.20, 0.88, 0.88, 0.72, 0.80),
        (0.10,  0.12, 3.82, 1.02, 1.00, 0.72, 0.90),
    ]
    populate_lobe_foliage(
        bm, lobes, m_leaf,
        tile_weights=[("purple_flower", 5), ("broadleaf_mid", 2)],
        card_size_range=(0.82, 1.12) if lod == 0 else (1.28, 1.65),
        cards_per_lobe=44 if lod == 0 else 10,
        four_tri=(lod == 0), rng=rng,
        inner_shadow_tile="broadleaf_deep", inner_ratio=0.22,
    )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere", normal_center=Vector((0.0, 0.0, 2.95)), up_bias=0.24,
    )


# =============================================================================
# 7. CATEGORY 5: SPHERICAL SHRUBS (黄绿/深绿各一款, 大小两档, <= 500 tris)
# =============================================================================

def add_organic_dome_core(bm: bmesh.types.BMesh, rx: float, ry: float, rz: float, z_center: float, u_segs: int, v_rings: int, mat_idx: int, tile_name: str, seed: int):
    """Watertight flattened organic shrub inner core so foliage looks dense with zero see-through holes."""
    rng = random.Random(seed)
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES[tile_name], pad=0.008)

    temp = bmesh.new()
    bmesh.ops.create_uvsphere(temp, u_segments=u_segs, v_segments=v_rings, radius=1.0)
    for v in temp.verts:
        # Subtle organic bumpiness + flatten bottom onto z=0.02
        p = v.co
        n = 1.0 + 0.07 * math.sin(p.x * 4.5 + seed) * math.cos(p.y * 4.5 - seed)
        x = p.x * rx * n
        y = p.y * ry * n
        z = max(0.02, z_center + p.z * rz * n)
        v.co = Vector((x, y, z))

    bmesh.ops.recalc_face_normals(temp, faces=temp.faces)
    vmap = {v: bm.verts.new(v.co) for v in temp.verts}
    for f in temp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = True
        for loop in nf.loops:
            co = loop.vert.co
            ang = (math.atan2(co.y, co.x) / math.tau) % 1.0
            vt = min(max(co.z / max(z_center + rz, 0.1), 0.0), 1.0)
            loop[uv_layer].uv = (u0 + (u1 - u0) * ang, v0 + (v1 - v0) * vt)
    temp.free()


def build_spherical_shrub(name: str, mats: dict, yellow_green: bool, large: bool, lod: int, location=(0.0, 0.0, 0.0), seed: int = 51):
    """
    Clipped yet naturally leafy spherical campus shrub (fence_ref.jpg, 20_孔子像_正面.jpg):
      - Yellow-green S: dia 0.92m, H 0.75m; L: dia 1.46m, H 1.15m
      - Dark-green   S: dia 0.96m, H 0.80m; L: dia 1.56m, H 1.25m
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_core, m_leaf = 0, 1

    if yellow_green:
        r_xy = 0.72 if large else 0.45
        h_z = 1.14 if large else 0.75
        leaf_tile = "shrub_yellowgreen"
        core_tile = "core_yellowgreen"
    else:
        r_xy = 0.77 if large else 0.47
        h_z = 1.24 if large else 0.80
        leaf_tile = "shrub_darkgreen"
        core_tile = "core_darkgreen"

    # Compact dark shadowed inner foliage core (~64 tris LOD0, ~24 tris LOD1)
    core_z = h_z * 0.42
    add_organic_dome_core(
        bm,
        rx=r_xy * 0.70, ry=r_xy * 0.70, rz=h_z * 0.44, z_center=core_z,
        u_segs=8 if lod == 0 else 6,
        v_rings=5 if lod == 0 else 3,
        mat_idx=m_core, tile_name=core_tile, seed=seed,
    )

    # Outer fluffy leaf-cluster shell
    n_cards = 84 if lod == 0 else 22
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_cards):
        # Upper hemisphere + slightly below equator so shrub rests lushly on lawn!
        t = (i + 0.5) / float(n_cards)
        y_u = 1.0 - 1.52 * t  # 1.0 down to -0.52
        r_h = math.sqrt(max(1.0 - y_u * y_u, 0.0))
        th = golden * i + rng.uniform(-0.22, 0.22)
        d = Vector((math.cos(th) * r_h, math.sin(th) * r_h, y_u))
        rad_j = rng.uniform(0.84, 1.00)
        pos = Vector((
            d.x * r_xy * 0.86 * rad_j,
            d.y * r_xy * 0.86 * rad_j,
            max(0.14 * h_z, core_z + d.z * (h_z * 0.50) * rad_j),
        ))
        sz = (r_xy * rng.uniform(0.68, 0.92)) if lod == 0 else (r_xy * rng.uniform(1.02, 1.25))
        n_dir = (d + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(-0.15, 0.25)))).normalized()
        add_cupped_foliage_card(
            bm, pos, n_dir, (sz, sz * rng.uniform(0.88, 1.12)),
            leaf_tile, m_leaf,
            roll_rad=rng.uniform(0.0, math.tau),
            dome_depth=0.14,
            four_tri=(lod == 0),
            flip_u=(rng.random() < 0.5),
        )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere", normal_center=Vector((0.0, 0.0, h_z * 0.34)), up_bias=0.22,
    )


# =============================================================================
# 8. CATEGORY 6: SEAMLESS 1m HEDGES + 90-DEGREE CORNERS (<= 250 tris/m)
# =============================================================================

def add_beveled_hedge_core_box(bm: bmesh.types.BMesh, x0, x1, y0, y1, z0, z1, mat_idx, tile_name):
    """Watertight slightly-chamfered inner hedge prism (20-28 tris)."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES[tile_name], pad=0.008)
    temp = bmesh.new()
    bmesh.ops.create_cube(temp, size=1.0)
    sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    for v in temp.verts:
        # Slight upward taper for clipped hedge batter
        taper = 0.94 if v.co.z > 0.0 else 1.0
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy * taper, cz + v.co.z * sz))
    bmesh.ops.recalc_face_normals(temp, faces=temp.faces)
    vmap = {v: bm.verts.new(v.co) for v in temp.verts}
    for f in temp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = False
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, uv in zip(nf.loops, uvs):
            loop[uv_layer].uv = uv
    temp.free()


def build_hedge_straight(name: str, mats: dict, yellow_green: bool, lod: int, location=(0.0, 0.0, 0.0), seed: int = 61):
    """
    Seamless 1.00m clipped flat-top hedge segment (x in [-0.50, +0.50], width 0.66m, height 0.68m).
    Core spans exact x=[-0.50, +0.50]; overhanging leafy cards blend seamlessly across tile joints!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_core, m_leaf = 0, 1

    leaf_tile = "shrub_yellowgreen" if yellow_green else "shrub_darkgreen"
    core_tile = "core_yellowgreen" if yellow_green else "core_darkgreen"

    # Inner core: exact 1.00m length along X, width 0.50m, height 0.58m
    add_beveled_hedge_core_box(bm, -0.50, 0.50, -0.25, 0.25, 0.0, 0.58, m_core, core_tile)

    # Outer clipped-yet-leafy foliage cards (LOD0 ~184 tris <= 250; LOD1 = 36 tris = 19.6% <= 25%!)
    if lod == 0:
        # Top flat clipped carpet (3 rows x 8 cols across x in [-0.47, +0.47] -> lush seamless overhang!)
        for ix in range(8):
            x = -0.47 + (ix / 7.0) * 0.94
            for iy in (-0.19, 0.0, 0.19):
                pos = Vector((x + rng.uniform(-0.025, 0.025), iy + rng.uniform(-0.03, 0.03), 0.62 + rng.uniform(-0.025, 0.025)))
                nd = Vector((rng.uniform(-0.18, 0.18), iy * 0.9 + rng.uniform(-0.15, 0.15), 1.0)).normalized()
                add_cupped_foliage_card(bm, pos, nd, (0.36, 0.36), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.10, four_tri=False)

        # Front (+Y) and Back (-Y) vertical lush leafy faces (3 height rows x 8 cols each side)
        for side in (-1.0, 1.0):
            for iz, z_lvl in enumerate((0.16, 0.36, 0.54)):
                for ix in range(8):
                    x = -0.47 + (ix / 7.0) * 0.94 + (0.03 if iz == 1 else -0.02)
                    x = max(-0.48, min(0.48, x))
                    pos = Vector((x, side * (0.28 + rng.uniform(-0.02, 0.03)), z_lvl + rng.uniform(-0.025, 0.025)))
                    nd = Vector((rng.uniform(-0.22, 0.22), side, 0.35 if iz < 2 else 0.78)).normalized()
                    add_cupped_foliage_card(bm, pos, nd, (0.36, 0.35), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.10, four_tri=False)

        # Soft corner-shoulder bevel cards along top-front & top-back edges
        for side in (-1.0, 1.0):
            for ix in range(7):
                x = -0.45 + (ix / 6.0) * 0.90
                pos = Vector((x, side * 0.24, 0.60 + rng.uniform(-0.02, 0.02)))
                nd = Vector((rng.uniform(-0.15, 0.15), side * 0.65, 0.76)).normalized()
                add_cupped_foliage_card(bm, pos, nd, (0.35, 0.34), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.10, four_tri=False)
    else:
        # LOD1: 12 large covering cards (24 tris + 12 core = 36 tris -> 19.6% <= 25%!)
        for ix in range(4):
            x = -0.38 + (ix / 3.0) * 0.76
            add_cupped_foliage_card(bm, Vector((x, 0.0, 0.62)), Vector((0.0, 0.0, 1.0)), (0.56, 0.62), leaf_tile, m_leaf, roll_rad=ix * 1.1, dome_depth=0.08, four_tri=False)
        for side in (-1.0, 1.0):
            for ix in range(4):
                x = -0.38 + (ix / 3.0) * 0.76
                add_cupped_foliage_card(bm, Vector((x, side * 0.28, 0.34)), Vector((0.0, side, 0.28)).normalized(), (0.52, 0.56), leaf_tile, m_leaf, roll_rad=ix * 0.9, dome_depth=0.08, four_tri=False)

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="hedge_x", normal_center=Vector((0.0, 0.0, 0.25)), up_bias=0.25,
    )


def build_hedge_corner(name: str, mats: dict, yellow_green: bool, lod: int, location=(0.0, 0.0, 0.0), seed: int = 63):
    """
    Seamless 90-degree L-corner hedge block (connects straight segment at x=-0.50 to straight segment at y=-0.50).
    Bounding footprint matches 1m grid corner cleanly, height 0.68m, <= 250 tris!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_core, m_leaf = 0, 1

    leaf_tile = "shrub_yellowgreen" if yellow_green else "shrub_darkgreen"
    core_tile = "core_yellowgreen" if yellow_green else "core_darkgreen"

    # Two overlapping watertight arms forming a crisp 90-deg corner:
    # Arm X: x in [-0.50, +0.25], y in [-0.25, +0.25]
    # Arm Y: x in [-0.25, +0.25], y in [-0.50, -0.25] (non-overlapping with Arm X -> zero coplanar duplicate faces!)
    add_beveled_hedge_core_box(bm, -0.50, 0.25, -0.25, 0.25, 0.0, 0.58, m_core, core_tile)
    add_beveled_hedge_core_box(bm, -0.25, 0.25, -0.50, -0.25, 0.0, 0.58, m_core, core_tile)

    if lod == 0:
        # Top L-surface cards (dense lush flat clipped top)
        top_pts = [
            (-0.45, 0.18), (-0.20, 0.18), (0.05, 0.18), (0.20, 0.18),
            (-0.45, 0.00), (-0.20, 0.00), (0.02, 0.00), (0.20, 0.00),
            (-0.45, -0.18), (-0.20, -0.18), (0.02, -0.18), (0.20, -0.18),
            (-0.16, -0.38), (0.02, -0.38), (0.18, -0.38),
            (-0.16, -0.46), (0.16, -0.46),
        ]
        for tx, ty in top_pts:
            pos = Vector((tx + rng.uniform(-0.02, 0.02), ty + rng.uniform(-0.02, 0.02), 0.62 + rng.uniform(-0.02, 0.02)))
            nd = Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 1.0)).normalized()
            add_cupped_foliage_card(bm, pos, nd, (0.37, 0.37), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.10, four_tri=False)

        # Outer +Y wall (x in [-0.46, +0.25]) & Outer +X wall (y in [-0.46, +0.25]) — 3 height tiers x 6 cols
        for iz, z_lvl in enumerate((0.16, 0.36, 0.56)):
            for k in range(6):
                t = k / 5.0
                x = -0.46 + t * 0.71
                nd = Vector((0.0, 1.0, 0.35 if iz < 2 else 0.82)).normalized()
                add_cupped_foliage_card(bm, Vector((x, 0.27, z_lvl)), nd, (0.35, 0.35), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.10, four_tri=False)
                y = -0.46 + t * 0.71
                nd2 = Vector((1.0, 0.0, 0.35 if iz < 2 else 0.82)).normalized()
                add_cupped_foliage_card(bm, Vector((0.27, y, z_lvl)), nd2, (0.35, 0.35), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.10, four_tri=False)

        # Inner concave faces (-Y for x in [-0.45, -0.25], -X for y in [-0.45, -0.25])
        for z_lvl in (0.18, 0.38, 0.56):
            for p_xy, n_xy in [
                ((-0.44, -0.27), (0.0, -1.0)),
                ((-0.34, -0.27), (-0.4, -0.9)),
                ((-0.26, -0.27), (-0.7, -0.7)),
                ((-0.27, -0.34), (-0.9, -0.4)),
                ((-0.27, -0.44), (-1.0, 0.0)),
            ]:
                nd = Vector((n_xy[0], n_xy[1], 0.38)).normalized()
                add_cupped_foliage_card(bm, Vector((p_xy[0], p_xy[1], z_lvl)), nd, (0.34, 0.34), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.09, four_tri=False)
    else:
        # LOD1: 6 cards (12 tris) + 24 core = 36 tris (~21% of LOD0=160+ tris!)
        for tx, ty in [(-0.28, 0.0), (0.04, 0.04), (0.0, -0.28)]:
            add_cupped_foliage_card(bm, Vector((tx, ty, 0.62)), Vector((0.0, 0.0, 1.0)), (0.60, 0.60), leaf_tile, m_leaf, roll_rad=0.4, dome_depth=0.08, four_tri=False)
        for p, n in [
            ((-0.14, 0.28, 0.34), (0, 1, 0.3)),
            ((0.28, -0.12, 0.34), (1, 0, 0.3)),
            ((-0.28, -0.28, 0.34), (-0.7, -0.7, 0.3)),
        ]:
            add_cupped_foliage_card(bm, Vector(p), Vector(n).normalized(), (0.72, 0.58), leaf_tile, m_leaf, roll_rad=0.2, dome_depth=0.08, four_tri=False)

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="sphere", normal_center=Vector((-0.08, -0.08, 0.20)), up_bias=0.35,
    )


# =============================================================================
# 9. CATEGORY 7: TILEABLE 1m x 1m GROUNDCOVER & FLOWERBED (<= 250 tris)
# =============================================================================

def build_ground_patch(name: str, mats: dict, is_flowerbed: bool, lod: int, location=(0.0, 0.0, 0.0), seed: int = 71):
    """
    Seamless 1.00m x 1.00m tileable low groundcover (H~0.22m) or ornamental flowerbed (H~0.32m).
    Low mulch mat + periodic lush angled tuft cards so 3x3 tiling has zero grid seams!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["bark_soil"], mats["foliage"]]
    m_base, m_leaf = 0, 1

    leaf_tile = "flowerbed" if is_flowerbed else "groundcover"
    base_tile = "flower_mulch" if is_flowerbed else "ground_mulch"
    h_max = 0.28 if is_flowerbed else 0.19

    # Subtle 1m x 1m grounded mulch mat (thin closed box z=0.0..0.025m -> 12 tris, never z-fights!)
    add_beveled_hedge_core_box(bm, -0.50, 0.50, -0.50, 0.50, 0.0, 0.024, m_base, base_tile)

    if lod == 0:
        # 7x7 lush periodic jittered grid + paired angled cross-tufts (~188 tris <= 250!)
        grid = 7
        for ix in range(grid):
            for iy in range(grid):
                bx = -0.45 + (ix / float(grid - 1)) * 0.90 + rng.uniform(-0.035, 0.035)
                by = -0.45 + (iy / float(grid - 1)) * 0.90 + rng.uniform(-0.035, 0.035)
                sz = rng.uniform(0.30, 0.42)
                pos = Vector((bx, by, h_max * rng.uniform(0.55, 0.92)))
                nd = Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 1.0)).normalized()
                add_cupped_foliage_card(bm, pos, nd, (sz, sz), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.12, four_tri=False)

                if (ix + iy) % 2 == 0 or is_flowerbed:
                    ang = rng.uniform(0.0, math.tau)
                    pos2 = Vector((bx + rng.uniform(-0.03, 0.03), by + rng.uniform(-0.03, 0.03), h_max * rng.uniform(0.42, 0.72)))
                    nd2 = Vector((math.cos(ang) * 0.82, math.sin(ang) * 0.82, 0.58)).normalized()
                    add_cupped_foliage_card(bm, pos2, nd2, (sz * 0.92, sz * 0.78), leaf_tile, m_leaf, roll_rad=rng.uniform(-0.5, 0.5), dome_depth=0.10, four_tri=False)
    else:
        # LOD1: 9 wider cards = 18 tris + 12 mat = 30 tris (~17% of LOD0!)
        for ix in range(3):
            for iy in range(3):
                bx = -0.34 + (ix / 2.0) * 0.68
                by = -0.34 + (iy / 2.0) * 0.68
                pos = Vector((bx, by, h_max * 0.72))
                nd = Vector((rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), 1.0)).normalized()
                add_cupped_foliage_card(bm, pos, nd, (0.58, 0.58), leaf_tile, m_leaf, roll_rad=rng.uniform(0, math.tau), dome_depth=0.08, four_tri=False)

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="up_radial", normal_center=Vector((0.0, 0.0, 0.0)), up_bias=0.82,
    )


# =============================================================================
# 10. CATEGORY 8: XUEHAI ASSETS (睡莲叶簇、带花簇、岸边水草、湖石三块)
# =============================================================================

def add_lily_pad_disc(bm: bmesh.types.BMesh, center: Vector, radius: float, rot_z: float, tile_name: str, mat_idx: int, detailed: bool = True):
    """Slightly cupped octagonal floating water lily pad (8 tris detailed, 2 tris LOD1)."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*FOLIAGE_TILES[tile_name], pad=0.004)
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.5 * (u1 - u0), 0.5 * (v1 - v0)

    if detailed:
        # Center slightly depressed onto water, outer 8 rim vertices gently upturned by 1.2cm!
        v_ctr = bm.verts.new(center)
        rim_v = []
        rim_uv = []
        for k in range(8):
            a = (k / 8.0) * math.tau
            wx = math.cos(a + rot_z) * radius
            wy = math.sin(a + rot_z) * radius
            edge_lift = 0.010 + 0.004 * math.sin(a * 3.0)
            rim_v.append(bm.verts.new(center + Vector((wx, wy, edge_lift))))
            rim_uv.append((uc + math.cos(a) * ru, vc + math.sin(a) * rv))
        for k in range(8):
            kn = (k + 1) % 8
            f = bm.faces.new((v_ctr, rim_v[k], rim_v[kn]))
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, [(uc, vc), rim_uv[k], rim_uv[kn]]):
                loop[uv_layer].uv = uv
    else:
        cr, sr = math.cos(rot_z), math.sin(rot_z)
        corners = [(-1, -1, u0, v0), (1, -1, u1, v0), (1, 1, u1, v1), (-1, 1, u0, v1)]
        vs = []
        uvs = []
        for cx, cy, u, v in corners:
            wx = (cx * cr - cy * sr) * radius
            wy = (cx * sr + cy * cr) * radius
            vs.append(bm.verts.new(center + Vector((wx, wy, 0.0))))
            uvs.append((u, v))
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        f.smooth = True
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv


def add_sculpted_water_lily_flower(bm: bmesh.types.BMesh, center: Vector, radius: float, rot_z: float, mat_idx: int, detailed: bool = True):
    """
    3D cupped water lily blossom (3 stacked cupped petal rosettes mapped to lily_flower tile!).
    Reads beautifully both from lakeside eye level and aerial view!
    """
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*FOLIAGE_TILES["lily_flower"], pad=0.005)
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.5 * (u1 - u0), 0.5 * (v1 - v0)

    layers = [
        (radius * 1.00, 0.042, 0.008, 0.0),
        (radius * 0.78, 0.075, 0.018, 0.32),
        (radius * 0.52, 0.095, 0.032, 0.65),
    ] if detailed else [
        (radius * 1.00, 0.055, 0.012, 0.0),
    ]

    segs = 8 if detailed else 4
    for r_l, lift, z_base, a_off in layers:
        v_ctr = bm.verts.new(center + Vector((0.0, 0.0, z_base)))
        rim_v = []
        rim_uv = []
        for k in range(segs):
            a = (k / float(segs)) * math.tau
            wx = math.cos(a + rot_z + a_off) * r_l
            wy = math.sin(a + rot_z + a_off) * r_l
            rim_v.append(bm.verts.new(center + Vector((wx, wy, z_base + lift))))
            rim_uv.append((uc + math.cos(a) * ru, vc + math.sin(a) * rv))
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((v_ctr, rim_v[k], rim_v[kn]))
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, [(uc, vc), rim_uv[k], rim_uv[kn]]):
                loop[uv_layer].uv = uv


def build_water_lily_cluster(name: str, mats: dict, with_flowers: bool, lod: int, location=(0.0, 0.0, 0.0), seed: int = 81):
    """
    Floating water lily cluster for Xuehai pond (<= 300 tris LOD0, <= 25% LOD1):
      - Leaves only: 14 varied V-notched floating pads (dia ~1.40m)
      - With flowers: 11 floating pads + 3 sculpted 3D pink-white golden-centered water lily blossoms!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["foliage_glossy"]]
    m_leaf = 0

    pad_specs = [
        (0.00, 0.00, 0.21, 0.000),
        (0.30, 0.14, 0.19, 0.003),
        (-0.28, 0.19, 0.20, 0.005),
        (-0.18,-0.28, 0.18, 0.002),
        (0.24, -0.26, 0.17, 0.006),
        (0.52, -0.05, 0.16, 0.001),
        (-0.50,-0.04, 0.17, 0.004),
        (0.05,  0.42, 0.16, 0.007),
        (-0.42, 0.42, 0.14, 0.002),
        (0.44,  0.40, 0.15, 0.005),
        (0.06, -0.48, 0.15, 0.003),
        (-0.46,-0.38, 0.14, 0.006),
        (0.46, -0.40, 0.13, 0.002),
        (-0.08, 0.22, 0.15, 0.009),
    ]
    use_pads = pad_specs[:11] if with_flowers else pad_specs
    if lod == 1:
        use_pads = use_pads[:9]

    for idx, (px, py, rad, z_stagger) in enumerate(use_pads):
        tname = "lily_pad_a" if (idx % 3 != 0) else "lily_pad_b"
        add_lily_pad_disc(
            bm, Vector((px, py, z_stagger)), rad * rng.uniform(0.92, 1.08),
            rot_z=rng.uniform(0.0, math.tau),
            tile_name=tname, mat_idx=m_leaf, detailed=(lod == 0),
        )

    if with_flowers:
        flower_pts = [
            (0.06,  0.04, 0.125),
            (-0.24, 0.12, 0.105),
            (0.22, -0.20, 0.095),
        ]
        for fx, fy, frad in flower_pts:
            add_sculpted_water_lily_flower(
                bm, Vector((fx, fy, 0.015)), frad,
                rot_z=rng.uniform(0.0, math.tau),
                mat_idx=m_leaf, detailed=(lod == 0),
            )

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="up_radial", normal_center=Vector((0.0, 0.0, -0.5)), up_bias=0.92,
    )


def build_lakeside_reeds(name: str, mats: dict, lod: int, location=(0.0, 0.0, 0.0), seed: int = 83):
    """
    Xuehai lakeside water grass / reeds tussock (13_学海栈道.jpeg):
    Arching fountain of curved grassy reed-fan ribbons (H ~1.05m, dia ~1.15m, <= 500 tris).
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    mat_list = [mats["foliage"]]
    m_leaf = 0
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = tile_uv_bounds(*FOLIAGE_TILES["lakeside_reeds"], pad=0.004)

    n_ribbons = 26 if lod == 0 else 10
    segs = 3 if lod == 0 else 1

    for i in range(n_ribbons):
        az = (i / float(n_ribbons)) * math.tau + rng.uniform(-0.18, 0.18)
        r_off = rng.uniform(0.0, 0.34)
        base = Vector((math.cos(az) * r_off, math.sin(az) * r_off, 0.0))
        h = rng.uniform(0.68, 1.08) * (1.0 - 0.35 * r_off)
        w = rng.uniform(0.46, 0.68)
        lean = rng.uniform(0.16, 0.36) * (0.6 + r_off * 1.4)

        # Card orientation: tangent or radial mix so zero blind angles!
        card_ang = az + (math.pi * 0.5 if i % 2 == 0 else rng.uniform(-0.4, 0.4))
        right = Vector((math.cos(card_ang), math.sin(card_ang), 0.0))
        out_dir = Vector((math.cos(az), math.sin(az), 0.0))

        rows = []
        for s in range(segs + 1):
            t = s / float(segs)
            c_pt = base + out_dir * (lean * (t ** 1.6)) + Vector((0.0, 0.0, h * t))
            hw = w * 0.5 * (0.85 + 0.25 * t)
            v_l = bm.verts.new(c_pt - right * hw)
            v_r = bm.verts.new(c_pt + right * hw)
            rows.append((v_l, v_r, v0 + (v1 - v0) * t))

        for s in range(segs):
            l0, r0, vt0 = rows[s]
            l1, r1, vt1 = rows[s + 1]
            f = bm.faces.new((l0, r0, r1, l1))
            f.material_index = m_leaf
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, vt0), (u1, vt0), (u1, vt1), (u0, vt1)]):
                loop[uv_layer].uv = uv

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="up_radial", normal_center=Vector((0.0, 0.0, 0.0)), up_bias=0.72,
    )


def build_lake_rock(name: str, mats: dict, variant: str, lod: int, location=(0.0, 0.0, 0.0), seed: int = 85):
    """
    Weathered subtropical granite / yellow-grey campus & Xuehai landscape boulders (3 distinct shapes):
      - A (大卧石): 2.20m x 1.45m x 1.05m
      - B (中立石): 1.35m x 1.05m x 1.15m
      - C (小伴石): 0.85m x 0.65m x 0.48m
    Watertight manifold closed mesh grounded flat on z=0.0!
    """
    bm = bmesh.new()
    mat_list = [mats["lake_rock"]]
    m_rock = 0
    uv_layer = bm.loops.layers.uv.verify()

    if variant == "A":
        dims = (1.10, 0.72, 0.56)
        tile_name = "lake_rock"
        ph = (1.1, 2.3, 0.7)
    elif variant == "B":
        dims = (0.68, 0.52, 0.64)
        tile_name = "lake_rock_moss"
        ph = (2.7, 0.9, 1.8)
    else:
        dims = (0.43, 0.33, 0.27)
        tile_name = "lake_rock"
        ph = (4.1, 3.2, 2.5)

    u_segs = 16 if lod == 0 else 8
    v_segs = 10 if lod == 0 else 5
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)

    sx, sy, sz = dims
    p1, p2, p3 = ph
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Multi-frequency weathered boulder sculpting (rounded granite ridges + gentle facets)
        d1 = 0.14 * math.sin(nx * 2.4 + p1) * math.cos(ny * 2.2 + p2)
        d2 = 0.09 * math.cos(nz * 3.1 + nx * 1.9 + p3)
        d3 = 0.05 * math.sin((nx - ny) * 4.2 + nz * 3.0)
        sc = 1.0 + d1 + d2 + d3
        x = nx * sx * sc
        y = ny * sy * sc
        # Flatten bottom smoothly so boulder sits firmly in soil/waterbank with zero air gaps!
        z_raw = (nz + 0.86) * sz * sc
        if nz < -0.55:
            z_raw = max(0.0, z_raw * 0.22)
        z = max(0.0, z_raw)
        # Subtle natural taper toward top for upright rock B
        if variant == "B" and z > sz * 0.7:
            t_top = (z - sz * 0.7) / max(sz, 0.1)
            x *= max(0.62, 1.0 - 0.28 * t_top)
            y *= max(0.68, 1.0 - 0.22 * t_top)
        v.co = Vector((x, y, z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    u0, v0, u1, v1 = tile_uv_bounds(*SURFACE_TILES[tile_name], pad=0.008)
    max_z = max(v.co.z for v in bm.verts)
    for f in bm.faces:
        f.material_index = m_rock
        f.smooth = True
        for loop in f.loops:
            co = loop.vert.co
            ang = (math.atan2(co.y, co.x) / math.tau) % 1.0
            vt = min(max(co.z / max(max_z, 0.01), 0.0), 1.0)
            loop[uv_layer].uv = (u0 + (u1 - u0) * ang, v0 + (v1 - v0) * vt)

    col_name = "Plants_LOD0" if lod == 0 else "Plants_LOD1"
    return finalize_plant_mesh(
        name, bm, mat_list, location=location, collection_name=col_name,
        normal_mode="none",
    )


# =============================================================================
# 11. LOD2 ULTRA-FAR IMPOSTOR BAKER & 3-CARD BUILDER (6 BIG TREES)
# =============================================================================

BIG_TREE_KEYS = [
    "Plant_Palm_Tall",
    "Plant_Palm_Mid",
    "Plant_Broadleaf_Round",
    "Plant_Broadleaf_Tall",
    "Plant_Broadleaf_WhiteTrunk",
    "Plant_Flowering_Phoenix",
]


def setup_daylight_cycles(samples: int = 36, transparent_bg: bool = False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 16  # Important for stacked foliage cutout rays!
    scene.render.film_transparent = transparent_bg

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent_bg else "RGB"

    scene.view_settings.view_transform = (
        "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    )
    scene.view_settings.exposure = -0.35

    world = bpy.data.worlds.get("Daylight_World") or bpy.data.worlds.new("Daylight_World")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_elevation = math.radians(44.0)
    # Front-3/4 right-side daylight sun (illuminates front of trees naturally toward -Y cameras!)
    sky.sun_rotation = math.radians(218.0)
    sky.air_density = 1.0
    sky.aerosol_density = 0.85
    sky.ozone_density = 1.0
    bg.inputs["Strength"].default_value = 0.075
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def bake_impostor_atlas(big_tree_objs: dict, filepath: str) -> tuple:
    """
    Render crisp orthographic transparent portraits of the 6 actual 3D big trees into a
    single 2048x2048 RGBA impostor atlas (3 cols x 2 rows, each cell 682x1024 -> padded cleanly to 2048x2048).
    Returns (bpy_image, uv_map_dict, extents_dict).
    """
    scene = bpy.context.scene
    setup_daylight_cycles(samples=12, transparent_bg=True)

    # Cell layout: 3 columns x 2 rows inside 2048x2048 (col widths ~682, row height 1024)
    cell_w, cell_h = 682, 1024
    scene.render.resolution_x = cell_w
    scene.render.resolution_y = cell_h

    # Hide all objects while baking one tree at a time
    orig_hide = {o.name: o.hide_render for o in bpy.data.objects}
    orig_loc = {o.name: o.location.copy() for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.hide_render = True

    cam_data = bpy.data.cameras.new("Cam_ImpostorBake")
    cam_data.type = "ORTHO"
    cam_obj = bpy.data.objects.new("Cam_ImpostorBake", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    atlas = np.zeros((2048, 2048, 4), dtype=np.float32)
    uv_map = {}
    extents = {}
    tmp_png = os.path.join(TEX_DIR, "_tmp_impostor_cell.png")

    for idx, key in enumerate(BIG_TREE_KEYS):
        obj = big_tree_objs[key]
        obj.hide_render = False
        obj.location = Vector((0.0, 0.0, 0.0))
        bpy.context.view_layer.update()

        verts = [v.co for v in obj.data.vertices]
        min_x, max_x = min(v.x for v in verts), max(v.x for v in verts)
        min_y, max_y = min(v.y for v in verts), max(v.y for v in verts)
        min_z, max_z = min(v.z for v in verts), max(v.z for v in verts)
        span_xy = max(max_x - min_x, max_y - min_y) * 1.06
        span_z = (max_z - min_z) * 1.04
        # Match ortho camera aspect (cell_w / cell_h = 0.666)
        aspect = cell_w / float(cell_h)
        ortho_h = max(span_z, span_xy / aspect)
        ortho_w = ortho_h * aspect
        # Blender ortho_scale = longest dimension (height here since cell_h > cell_w!)
        cam_data.ortho_scale = ortho_h
        cam_obj.location = Vector((0.0, -25.0, ortho_h * 0.5))
        cam_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)

        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)

        # Load rendered PNG pixels (already bottom-to-top in Blender!)
        tmp_img = bpy.data.images.load(tmp_png, check_existing=False)
        px = np.array(tmp_img.pixels[:], dtype=np.float32).reshape((cell_h, cell_w, 4))
        bpy.data.images.remove(tmp_img)

        # Dilate RGB into transparent border so mipmaps stay crisp
        px = dilate_alpha_rgb(px, iterations=10)

        col = idx % 3
        row = idx // 3  # 0 = bottom row, 1 = top row
        x0 = col * cell_w
        y0 = row * cell_h
        atlas[y0:y0 + cell_h, x0:x0 + cell_w] = px

        uv_map[key] = (
            (x0 + 3) / 2048.0,
            (y0 + 3) / 2048.0,
            (x0 + cell_w - 3) / 2048.0,
            (y0 + cell_h - 3) / 2048.0,
        )
        extents[key] = (ortho_w, ortho_h)

        obj.hide_render = True
        obj.location = orig_loc[obj.name]

    # Cleanup temp camera & temp PNG
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    if os.path.isfile(tmp_png):
        os.remove(tmp_png)
    for o in bpy.data.objects:
        if o.name in orig_hide:
            o.hide_render = orig_hide[o.name]
            o.location = orig_loc[o.name]

    img_imp = save_rgba_png(atlas, filepath, already_bottom_up=True)
    return img_imp, uv_map, extents


def build_tree_lod2_impostor(name: str, mat_impostor, uv_bounds, ortho_wh, location=(0.0, 0.0, 0.0)):
    """
    Ultra-far LOD2 big tree: strictly 3 intersecting vertical cards (60 deg apart = 6 triangles total!).
    Reads cleanly from every horizontal & oblique aerial angle at ultra-far distance!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_bounds
    hw = ortho_wh[0] * 0.5
    h = ortho_wh[1]

    for k in range(3):
        ang = (k / 3.0) * math.pi  # 0, 60, 120 deg
        dx, dy = math.cos(ang) * hw, math.sin(ang) * hw
        v_bl = bm.verts.new((-dx, -dy, 0.0))
        v_br = bm.verts.new((dx, dy, 0.0))
        v_tr = bm.verts.new((dx, dy, h))
        v_tl = bm.verts.new((-dx, -dy, h))
        f = bm.faces.new((v_bl, v_br, v_tr, v_tl))
        f.material_index = 0
        f.smooth = True
        for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            loop[uv_layer].uv = uv

    return finalize_plant_mesh(
        name, bm, [mat_impostor], location=location, collection_name="Plants_LOD2",
        normal_mode="sphere", normal_center=Vector((0.0, 0.0, h * 0.45)), up_bias=0.35,
    )


# =============================================================================
# 12. RENDERING HELPERS (1600x900 DAYLIGHT + SCENES + SIDE-BY-SIDE COLLAGES)
# =============================================================================

def make_camera(name: str, loc, target, lens: float = 42.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 400.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def add_temp_plane(name, loc, size_xy, color_rgb, roughness=0.88, rot_z=0.0, metallic=0.0):
    bm = bmesh.new()
    sx, sy = size_xy
    v0 = bm.verts.new((-sx * 0.5, -sy * 0.5, 0.0))
    v1 = bm.verts.new((sx * 0.5, -sy * 0.5, 0.0))
    v2 = bm.verts.new((sx * 0.5, sy * 0.5, 0.0))
    v3 = bm.verts.new((-sx * 0.5, sy * 0.5, 0.0))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    mat = bpy.data.materials.new(name + "_Mat")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    obj.data.materials.append(mat)
    return obj


def add_temp_box(name, loc, size_xyz, color_rgb, roughness=0.82, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)), verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    mat = bpy.data.materials.new(name + "_Mat")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    obj.data.materials.append(mat)
    return obj


def render_to(cam_obj, filepath: str):
    bpy.context.scene.camera = cam_obj
    bpy.context.scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {filepath}")


def render_all_deliverables(lod0_objs: dict, lod1_objs: dict, lod2_objs: dict, samples: int = 32):
    """
    Render all required 1600x900 daylight renders + side-by-side comparison collages.
    Runs AFTER plants.blend and plants.glb are saved, so temporary staging never pollutes deliverables!
    """
    setup_daylight_cycles(samples=samples, transparent_bg=False)

    # Hide all original assets initially; we instance cleanly per shot!
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = True

    temp_objs = []

    def cleanup_temp():
        nonlocal temp_objs
        for o in temp_objs:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        temp_objs = []

    def place(src_obj, name, loc, rot_z_deg=0.0, scale=1.0):
        inst = bpy.data.objects.new(name, src_obj.data)
        bpy.context.scene.collection.objects.link(inst)
        inst.location = Vector(loc)
        inst.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        inst.scale = Vector((scale, scale, scale))
        temp_objs.append(inst)
        return inst

    def add_ground(color=(0.145, 0.175, 0.072), size=240.0, z=-0.004):
        g = add_temp_plane("Tmp_Ground", (0.0, 0.0, z), (size, size), color, roughness=0.95)
        temp_objs.append(g)
        return g

    # ------------------------------------------------------------------
    # SHOT 1: FULL FAMILY GROUP SHOT (全套合影 — all 24 LOD0 assets!)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    # Back row (Y = +6.5): The 6 big trees spaced clearly
    place(lod0_objs["Plant_Palm_Tall"],            "G_PalmT",  (-16.5, 6.5, 0.0), 15)
    place(lod0_objs["Plant_Palm_Mid"],             "G_PalmM",  (-11.2, 6.2, 0.0), -25)
    place(lod0_objs["Plant_Broadleaf_Tall"],       "G_BrT",    (-5.2,  6.8, 0.0), 10)
    place(lod0_objs["Plant_Broadleaf_Round"],      "G_BrR",    (1.8,   6.8, 0.0), 35)
    place(lod0_objs["Plant_Broadleaf_WhiteTrunk"], "G_BrW",    (8.6,   6.2, 0.0), -15)
    place(lod0_objs["Plant_Flowering_Phoenix"],    "G_Phoe",   (16.2,  6.8, 0.0), 20)

    # Mid row (Y = -0.8): Sapling, Purple flowering tree, Shrubs (4), Hedges (4)
    place(lod0_objs["Plant_Flowering_Purple"],     "G_Purp",   (-12.5, -0.5, 0.0), 18)
    place(lod0_objs["Plant_Sapling_Staked"],       "G_Sapl",   (-8.5,  -0.8, 0.0), 22)
    place(lod0_objs["Plant_Shrub_YellowGreen_L"],  "G_ShYL",   (-5.4,  -1.0, 0.0), 0)
    place(lod0_objs["Plant_Shrub_YellowGreen_S"],  "G_ShYS",   (-3.6,  -1.2, 0.0), 40)
    place(lod0_objs["Plant_Shrub_DarkGreen_L"],    "G_ShDL",   (-1.5,  -1.0, 0.0), 25)
    place(lod0_objs["Plant_Shrub_DarkGreen_S"],    "G_ShDS",   (0.4,   -1.2, 0.0), 60)
    # Hedges: 2 straight + corner for dark green, 2 straight + corner for yellow green
    place(lod0_objs["Plant_Hedge_DarkGreen_1m"],     "G_HD1",  (2.4,  -1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_DarkGreen_1m"],     "G_HD2",  (3.4,  -1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_DarkGreen_Corner"], "G_HDC",  (4.4,  -1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_YellowGreen_1m"],   "G_HY1",  (6.4,  -1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_YellowGreen_1m"],   "G_HY2",  (7.4,  -1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_YellowGreen_Corner"],"G_HYC", (8.4,  -1.0, 0.0), 0)

    # Front row (Y = -4.2): Groundcover, Flowerbed, Water Lilies (on mini pond strip), Reeds, Lake Rocks A/B/C
    place(lod0_objs["Plant_Groundcover_1m"],       "G_GC1",    (-8.8, -4.4, 0.0), 0)
    place(lod0_objs["Plant_Groundcover_1m"],       "G_GC2",    (-7.8, -4.4, 0.0), 0)
    place(lod0_objs["Plant_Flowerbed_1m"],         "G_FB1",    (-5.8, -4.4, 0.0), 0)
    place(lod0_objs["Plant_Flowerbed_1m"],         "G_FB2",    (-4.8, -4.4, 0.0), 0)
    pond_strip = add_temp_plane("G_Pond", (-0.8, -4.5, 0.002), (5.0, 2.2), (0.09, 0.13, 0.07), roughness=0.12)
    temp_objs.append(pond_strip)
    place(lod0_objs["Plant_WaterLily_Leaves"],     "G_WL1",    (-2.0, -4.5, 0.004), 10)
    place(lod0_objs["Plant_WaterLily_Flower"],     "G_WL2",    (0.2,  -4.5, 0.004), -20)
    place(lod0_objs["Plant_Lakeside_Reeds"],       "G_Reed",   (2.6,  -4.4, 0.0), 15)
    place(lod0_objs["Plant_LakeRock_A"],           "G_RkA",    (5.6,  -4.3, 0.0), 10)
    place(lod0_objs["Plant_LakeRock_B"],           "G_RkB",    (8.0,  -4.3, 0.0), -18)
    place(lod0_objs["Plant_LakeRock_C"],           "G_RkC",    (9.8,  -4.4, 0.0), 25)

    cam = make_camera("Cam_Group", loc=(0.5, -29.5, 8.8), target=(0.5, 1.5, 3.8), lens=32.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_group.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 2: CAT 1 — PALMS CLOSE-UP (大王椰高/中两款, full headroom + grounded base!)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    place(lod0_objs["Plant_Palm_Tall"], "P1", (-3.1, 0.0, 0.0), 12)
    place(lod0_objs["Plant_Palm_Mid"],  "P2", (3.2,  0.0, 0.0), -25)
    cam = make_camera("Cam_Cat1", loc=(0.0, -22.5, 5.6), target=(0.0, 0.0, 5.8), lens=32.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat1_palms.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 3: CAT 2 — BROADLEAF STREET TREES (3 款: 圆冠、高冠、刷白树干)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    place(lod0_objs["Plant_Broadleaf_Round"],      "B1", (-6.8, 0.0, 0.0), 15)
    place(lod0_objs["Plant_Broadleaf_Tall"],       "B2", (0.2,  0.4, 0.0), -10)
    place(lod0_objs["Plant_Broadleaf_WhiteTrunk"], "B3", (6.5, -0.3, 0.0), 22)
    cam = make_camera("Cam_Cat2", loc=(0.0, -21.5, 4.2), target=(0.0, 0.0, 4.4), lens=34.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat2_broadleaf.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 4: CAT 3 — STAKED SAPLING CLOSE-UP (新种小树: 细干/三角木/红土坑, full framing!)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    place(lod0_objs["Plant_Sapling_Staked"], "S1", (-1.15, 0.0, 0.0), 18)
    place(lod0_objs["Plant_Sapling_Staked"], "S2", (1.35, 0.4, 0.0), 135)
    cam = make_camera("Cam_Cat3", loc=(0.1, -7.2, 2.05), target=(0.1, 0.15, 1.75), lens=36.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat3_sapling.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 5: CAT 4 — FLOWERING TREES (凤凰木式橙红花 + 紫花小树)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    place(lod0_objs["Plant_Flowering_Phoenix"], "F1", (-3.2, 0.2, 0.0), 15)
    place(lod0_objs["Plant_Flowering_Purple"],  "F2", (4.5, -0.6, 0.0), -20)
    cam = make_camera("Cam_Cat4", loc=(0.6, -15.8, 3.8), target=(0.4, 0.0, 3.5), lens=34.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat4_flowering.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 6: CAT 5 — SPHERICAL SHRUBS (黄绿/深绿大小两档, clean side margins!)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    place(lod0_objs["Plant_Shrub_YellowGreen_L"], "Sh1", (-2.6, 0.0, 0.0), 10)
    place(lod0_objs["Plant_Shrub_YellowGreen_S"], "Sh2", (-0.9, -0.3, 0.0), 45)
    place(lod0_objs["Plant_Shrub_DarkGreen_S"],   "Sh3", (0.8,  -0.3, 0.0), 20)
    place(lod0_objs["Plant_Shrub_DarkGreen_L"],   "Sh4", (2.6,  0.0, 0.0), -15)
    cam = make_camera("Cam_Cat5", loc=(0.0, -8.2, 2.7), target=(0.0, 0.0, 0.55), lens=40.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat5_shrubs.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 7: CAT 6 — SEAMLESS HEDGES + CORNERS (clean U-shape showing seamless straights & corners!)
    # ------------------------------------------------------------------
    add_ground(color=(0.30, 0.30, 0.29))
    # Dark green L-hedge: 3 straight + corner + 2 straight (turned nicely so corner is hero!)
    for k in range(3):
        place(lod0_objs["Plant_Hedge_DarkGreen_1m"], f"HD_X{k}", (-3.5 + k * 1.0, 1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_DarkGreen_Corner"], "HD_C", (-0.5, 1.0, 0.0), 0)
    for k in range(2):
        place(lod0_objs["Plant_Hedge_DarkGreen_1m"], f"HD_Y{k}", (-0.5, 0.0 - k * 1.0, 0.0), 90)
    # Yellow-green L-hedge mirrored right beside it
    for k in range(3):
        place(lod0_objs["Plant_Hedge_YellowGreen_1m"], f"HY_X{k}", (1.0 + k * 1.0, 1.0, 0.0), 0)
    place(lod0_objs["Plant_Hedge_YellowGreen_Corner"], "HY_C", (4.0, 1.0, 0.0), 0)
    for k in range(2):
        place(lod0_objs["Plant_Hedge_YellowGreen_1m"], f"HY_Y{k}", (4.0, 0.0 - k * 1.0, 0.0), 90)

    cam = make_camera("Cam_Cat6", loc=(0.3, -8.6, 5.2), target=(0.3, 0.3, 0.30), lens=36.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat6_hedges.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 8: CAT 7 — TILEABLE GROUNDCOVER & FLOWERBED (3x2 seamless patches each)
    # ------------------------------------------------------------------
    add_ground(color=(0.32, 0.31, 0.29))
    for ix in range(3):
        for iy in range(2):
            place(lod0_objs["Plant_Groundcover_1m"], f"GC_{ix}_{iy}", (-2.8 + ix * 1.0, -0.5 + iy * 1.0, 0.0), 0)
            place(lod0_objs["Plant_Flowerbed_1m"],   f"FB_{ix}_{iy}", (0.8 + ix * 1.0, -0.5 + iy * 1.0, 0.0), 0)
    cam = make_camera("Cam_Cat7", loc=(0.0, -4.6, 2.7), target=(0.0, 0.0, 0.15), lens=38.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat7_groundcover.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 9: CAT 8 — XUEHAI ASSETS CLOSE-UP (睡莲叶簇、带花簇、岸边水草、湖石三块)
    # ------------------------------------------------------------------
    # Half olive-green pond water (front, calibrated to 标准色 #6f6332), half grassy shore (back)
    temp_objs.append(add_temp_plane("Pond_W", (0.0, -2.0, -0.002), (30.0, 8.0), (0.14, 0.12, 0.042), roughness=0.08))
    temp_objs.append(add_temp_plane("Shore_G", (0.0, 4.0, 0.001), (30.0, 8.0), (0.145, 0.175, 0.072), roughness=0.95))
    place(lod0_objs["Plant_WaterLily_Leaves"], "X_WL1", (-2.1, -1.6, 0.001), 15)
    place(lod0_objs["Plant_WaterLily_Flower"], "X_WL2", (-0.1, -1.4, 0.001), -25)
    place(lod0_objs["Plant_Lakeside_Reeds"],   "X_Rd1", (2.6,  -0.3, 0.0), 10)
    place(lod0_objs["Plant_Lakeside_Reeds"],   "X_Rd2", (-3.1, -0.1, 0.0), 75)
    place(lod0_objs["Plant_LakeRock_A"],       "X_RkA", (-1.6,  1.2, 0.0), 8)
    place(lod0_objs["Plant_LakeRock_B"],       "X_RkB", (0.8,   1.3, 0.0), -20)
    place(lod0_objs["Plant_LakeRock_C"],       "X_RkC", (1.9,   0.7, 0.0), 30)
    cam = make_camera("Cam_Cat8", loc=(0.0, -6.6, 2.8), target=(0.0, 0.0, 0.40), lens=38.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_cat8_xuehai_assets.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 10: LOD COMPARISON (LOD0 vs LOD1 vs LOD2 side-by-side)
    # ------------------------------------------------------------------
    add_ground(color=(0.145, 0.175, 0.072))
    place(lod0_objs["Plant_Broadleaf_Round"], "L0_B", (-9.0, 0.0, 0.0), 0)
    place(lod1_objs["Plant_Broadleaf_Round_LOD1"], "L1_B", (-1.8, 0.0, 0.0), 0)
    place(lod2_objs["Plant_Broadleaf_Round_LOD2"], "L2_B", (5.2, 0.0, 0.0), 0)
    place(lod0_objs["Plant_Palm_Tall"], "L0_P", (-9.0, 8.0, 0.0), 0)
    place(lod1_objs["Plant_Palm_Tall_LOD1"], "L1_P", (-1.8, 8.0, 0.0), 0)
    place(lod2_objs["Plant_Palm_Tall_LOD2"], "L2_P", (5.2, 8.0, 0.0), 0)
    cam = make_camera("Cam_LOD", loc=(-1.8, -24.0, 5.6), target=(-1.8, 3.0, 5.0), lens=34.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_lod_compare.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 11: MINI-SCENE A — 仿 fence_ref.jpg (strictly non-overlapping road & brick curb!)
    # ------------------------------------------------------------------
    temp_objs.append(add_temp_plane("F_Grass", (4.0, 0.0, -0.010), (140.0, 140.0), (0.140, 0.170, 0.070), roughness=0.95))
    # Strictly non-overlapping L-junction road (z = -0.006)
    temp_objs.append(add_temp_plane("F_RoadN", (12.0, 8.2, -0.006), (56.0, 5.4), (0.48, 0.46, 0.43), roughness=0.86))
    temp_objs.append(add_temp_plane("F_RoadW", (-10.0, -6.5, -0.006), (5.4, 34.8), (0.48, 0.46, 0.43), roughness=0.86))
    # Strictly non-overlapping red-brick sidewalk curb (z = -0.005)
    temp_objs.append(add_temp_plane("F_CurbN", (16.3, 4.9, -0.005), (46.0, 1.2), (0.38, 0.17, 0.15), roughness=0.90))
    temp_objs.append(add_temp_plane("F_CurbW", (-6.1, -10.3, -0.005), (1.2, 31.6), (0.38, 0.17, 0.15), roughness=0.90))
    temp_objs.append(add_temp_plane("F_Pad",   (8.0, -8.0, -0.003), (17.0, 17.0), (0.36, 0.37, 0.36), roughness=0.88))
    temp_objs.append(add_temp_plane("F_Red",   (8.5, -8.5, -0.002), (14.8, 14.8), (0.34, 0.07, 0.09), roughness=0.72))
    temp_objs.append(add_temp_plane("F_Grn",   (9.0, -9.2, -0.001), (13.4, 12.6), (0.05, 0.24, 0.16), roughness=0.72))
    temp_objs.append(add_temp_plane("F_Key",   (6.4, -6.2,  0.000), (4.9, 5.7), (0.34, 0.07, 0.09), roughness=0.72))
    # Simple dark court fence posts + rails matching fence_ref.jpg silhouette (so plants are the star!)
    for i in range(6):
        temp_objs.append(add_temp_box(f"F_PostN{i}", (i * 3.0, 0.0, 2.0), (0.08, 0.08, 4.0), (0.04, 0.07, 0.05), 0.5))
    for i in range(1, 5):
        temp_objs.append(add_temp_box(f"F_PostW{i}", (0.0, -i * 3.0, 2.0), (0.08, 0.08, 4.0), (0.04, 0.07, 0.05), 0.5))
    for zh in (0.08, 2.0, 3.96):
        temp_objs.append(add_temp_box(f"F_RailN_{zh}", (7.5, 0.0, zh), (15.0, 0.05, 0.06), (0.04, 0.07, 0.05), 0.5))
        temp_objs.append(add_temp_box(f"F_RailW_{zh}", (0.0, -6.0, zh), (0.05, 12.0, 0.06), (0.04, 0.07, 0.05), 0.5))
    # Benches inside court perimeter
    for bx, by, rz in [(2.2, -0.65, 0), (8.2, -0.65, 0), (0.65, -4.5, 90), (0.65, -8.5, 90)]:
        temp_objs.append(add_temp_box(f"F_Bench_{bx}_{by}", (bx, by, 0.22), (1.5, 0.40, 0.44), (0.68, 0.68, 0.66), 0.8, math.radians(rz)))

    # PLANTS matching fence_ref.jpg:
    # 1. Yellow-green & dark-green spherical shrubs tucked right outside the fence corner!
    shrub_placements = [
        ("Plant_Shrub_YellowGreen_L", (-1.1, -0.4, 0.0), 15),
        ("Plant_Shrub_DarkGreen_L",   (-1.9, -2.1, 0.0), 40),
        ("Plant_Shrub_YellowGreen_S", (-1.1, -3.5, 0.0), 80),
        ("Plant_Shrub_YellowGreen_L", (-1.8, -5.2, 0.0), 25),
        ("Plant_Shrub_DarkGreen_S",   (-1.2, -7.2, 0.0), 50),
        ("Plant_Shrub_YellowGreen_L", (-1.5, -9.2, 0.0), 110),
        ("Plant_Shrub_YellowGreen_S", (1.6,  1.2,  0.0), 20),
        ("Plant_Shrub_YellowGreen_L", (3.6,  1.4,  0.0), 65),
        ("Plant_Shrub_DarkGreen_L",   (5.6,  1.1,  0.0), 10),
        ("Plant_Shrub_YellowGreen_S", (7.6,  1.2,  0.0), 95),
        ("Plant_Shrub_DarkGreen_L",   (12.2, 1.3,  0.0), 35),
        ("Plant_Shrub_YellowGreen_L", (14.4, 1.2,  0.0), 55),
    ]
    for idx, (k, loc, rz) in enumerate(shrub_placements):
        place(lod0_objs[k], f"FS_Sh{idx}", loc, rz)

    # 2. Spaced newly-planted staked saplings along the red-brick sidewalk with exposed red soil tree pits!
    sapling_locs = [
        (-3.9, -9.2), (-3.9, -5.4), (-3.9, -1.6), (-3.2, 2.2),
        (0.2, 3.3), (3.8, 3.3), (7.4, 3.3), (11.0, 3.3), (14.6, 3.3),
    ]
    for idx, (sx, sy) in enumerate(sapling_locs):
        place(lod0_objs["Plant_Sapling_Staked"], f"FS_Sap{idx}", (sx, sy, 0.0), idx * 47)

    # 3. Clipped dark-green hedge along the far road edge + lush campus trees behind the road!
    for k in range(12):
        place(lod0_objs["Plant_Hedge_DarkGreen_1m"], f"FS_Hdg{k}", (-4.0 + k * 1.0, 11.4, 0.0), 0)
    place(lod0_objs["Plant_Hedge_DarkGreen_Corner"], "FS_HdgC", (8.0, 11.4, 0.0), 0)
    place(lod0_objs["Plant_Broadleaf_Round"],      "FS_Tr1", (-1.5, 14.5, 0.0), 12)
    place(lod0_objs["Plant_Broadleaf_Tall"],       "FS_Tr2", (5.5,  14.8, 0.0), -22)
    place(lod0_objs["Plant_Broadleaf_WhiteTrunk"], "FS_Tr3", (12.5, 14.2, 0.0), 35)
    place(lod0_objs["Plant_Flowering_Purple"],     "FS_Tr4", (-9.5, 12.8, 0.0), 15)
    for ix in range(4):
        place(lod0_objs["Plant_Groundcover_1m"], f"FS_GC{ix}", (-2.8 + ix, 2.2, 0.0), 0)

    cam = make_camera("Cam_SceneFence", loc=(-3.5, -17.5, 10.8), target=(4.2, 1.2, 1.4), lens=32.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_scene_fence.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 12: MINI-SCENE B — 仿学海岸边 (natural sloped shoreline + grassy rock island + distant green bank!)
    # ------------------------------------------------------------------
    # Wide Xuehai olive-green pond water (标准色 #6f6332)
    temp_objs.append(add_temp_plane("X_Water", (8.0, 4.0, 0.0), (140.0, 140.0), (0.145, 0.125, 0.044), roughness=0.07))
    # Continuous sloped left lakeside lawn bank (solid prism sloping cleanly into water — no floating corner!)
    temp_objs.append(add_temp_box("X_BankLeft", (-18.0, 4.0, 0.04), (32.0, 70.0, 0.28), (0.145, 0.175, 0.072), 0.95, math.radians(-16)))
    # Distant far-shore landscaped bank across the pond so horizon is lush campus greenery, not empty ocean!
    temp_objs.append(add_temp_box("X_BankFar", (12.0, 28.0, 0.15), (90.0, 24.0, 0.45), (0.140, 0.170, 0.070), 0.95, math.radians(6)))
    # Natural low rounded grassy earth island mound in Xuehai pond under the 3 lake rocks (like 060.jpg!)
    bm_isl = bmesh.new()
    bmesh.ops.create_uvsphere(bm_isl, u_segments=20, v_segments=8, radius=1.0)
    for v in bm_isl.verts:
        v.co = Vector((6.6 + v.co.x * 3.1, 4.9 + v.co.y * 2.2, max(-0.25, v.co.z * 0.36 - 0.06)))
    m_isl = bpy.data.meshes.new("X_Island_M")
    bm_isl.to_mesh(m_isl)
    bm_isl.free()
    o_isl = bpy.data.objects.new("X_Island", m_isl)
    bpy.context.scene.collection.objects.link(o_isl)
    mat_isl = bpy.data.materials.new("X_Island_Mat")
    bsdf_isl = mat_isl.node_tree.nodes.get("Principled BSDF")
    bsdf_isl.inputs["Base Color"].default_value = (0.145, 0.175, 0.072, 1.0)
    bsdf_isl.inputs["Roughness"].default_value = 0.95
    o_isl.data.materials.append(mat_isl)
    temp_objs.append(o_isl)

    # Reddish-brown lakeside boardwalk + warm cedar wooden railing (matching 13_学海栈道.jpeg!)
    temp_objs.append(add_temp_box("X_Walk", (-2.2, 0.0, 0.22), (2.4, 28.0, 0.22), (0.36, 0.20, 0.16), 0.85, math.radians(-16)))
    for i in range(-9, 11):
        t = i * 1.4
        px = -1.1 + t * math.sin(math.radians(16))
        py = t * math.cos(math.radians(16))
        temp_objs.append(add_temp_box(f"X_RPost{i}", (px, py, 0.78), (0.12, 0.12, 1.05), (0.36, 0.18, 0.08), 0.82))
    temp_objs.append(add_temp_box("X_RailTop", (-1.1, 0.0, 1.22), (0.10, 28.0, 0.08), (0.38, 0.20, 0.09), 0.80, math.radians(-16)))
    temp_objs.append(add_temp_box("X_RailMid", (-1.1, 0.0, 0.72), (0.08, 28.0, 0.06), (0.36, 0.18, 0.08), 0.82, math.radians(-16)))

    # Floating water lily clusters (leaves + flowers) on Xuehai water!
    for idx, (lx, ly, fl, rz) in enumerate([
        (1.6, -2.4, True,  15), (3.1, -1.5, False, 55), (2.3,  0.4, True, -30),
        (4.2, -3.2, False, 80), (1.8,  2.8, True,  42), (3.8,  1.9, False, 110),
        (5.6,  0.2, True, -15), (4.8,  2.6, False, 20),
    ]):
        k = "Plant_WaterLily_Flower" if fl else "Plant_WaterLily_Leaves"
        place(lod0_objs[k], f"XS_WL{idx}", (lx, ly, 0.002), rz)

    # Lush lakeside reeds along water edge & around boulder island
    for idx, (rx, ry, rz, sc) in enumerate([
        (-0.3, -4.2, 10, 1.0), (0.1, -2.6, 55, 0.95), (0.4, -0.8, 120, 1.1),
        (0.8, 1.2, 25, 1.0), (1.3, 3.4, 85, 1.05), (1.8, 5.6, 150, 1.0),
        (5.2, 3.5, 40, 1.15), (7.8, 4.4, 95, 0.95), (4.5, 5.5, 10, 1.05),
    ]):
        place(lod0_objs["Plant_Lakeside_Reeds"], f"XS_Rd{idx}", (rx, ry, -0.02), rz, sc)

    # Weathered granite lake boulders firmly seated on island & left lawn!
    place(lod0_objs["Plant_LakeRock_A"], "XS_Rk1", (6.8,  4.8, 0.12), 25, 1.20)
    place(lod0_objs["Plant_LakeRock_B"], "XS_Rk2", (5.4,  5.2, 0.10), -15, 1.05)
    place(lod0_objs["Plant_LakeRock_C"], "XS_Rk3", (8.1,  4.2, 0.08), 50, 1.15)
    place(lod0_objs["Plant_LakeRock_A"], "XS_Rk4", (-5.2, 2.5, 0.18), -20, 1.0)
    place(lod0_objs["Plant_LakeRock_C"], "XS_Rk5", (-3.8, 1.2, 0.18), 35, 1.0)

    # Lakeside trees on left shore bank + lush far-shore campus skyline (ZERO trees standing in water!)
    place(lod0_objs["Plant_Broadleaf_Round"],      "XS_Tr1", (-6.2, -1.8, 0.18), 20)
    place(lod0_objs["Plant_Broadleaf_Tall"],       "XS_Tr2", (-7.5,  6.5, 0.18), -15)
    place(lod0_objs["Plant_Flowering_Phoenix"],    "XS_Tr3", (-2.2, 12.2, 0.18), 40)
    place(lod0_objs["Plant_Palm_Tall"],            "XS_Pm1", (-11.0, 1.5, 0.18), 10)
    place(lod0_objs["Plant_Palm_Tall"],            "XS_Pm2", (-9.5,  9.5, 0.18), 60)
    place(lod0_objs["Plant_Palm_Mid"],             "XS_Pm3", (-5.5, 15.0, 0.18), -30)
    # Far-shore lakeside park treeline across the pond
    place(lod0_objs["Plant_Flowering_Purple"],     "XS_Pp1", (6.5,  17.5, 0.34), 25)
    place(lod0_objs["Plant_Broadleaf_Round"],      "XS_FT1", (13.0, 18.5, 0.34), 45)
    place(lod0_objs["Plant_Broadleaf_Tall"],       "XS_FT2", (1.5,  19.0, 0.34), -35)
    place(lod0_objs["Plant_Palm_Tall"],            "XS_FP1", (19.0, 19.5, 0.34), 15)
    place(lod0_objs["Plant_Shrub_DarkGreen_L"],    "XS_Sh1", (6.6,   5.4, 0.22), 15)
    place(lod0_objs["Plant_Shrub_YellowGreen_S"],  "XS_Sh2", (-4.8,  4.2, 0.18), 45)
    place(lod0_objs["Plant_Flowerbed_1m"],         "XS_FB1", (-3.8, -0.5, 0.18), -16)
    place(lod0_objs["Plant_Flowerbed_1m"],         "XS_FB2", (-3.5, -1.5, 0.18), -16)

    cam = make_camera("Cam_SceneXuehai", loc=(-2.2, -9.8, 2.35), target=(2.8, 4.6, 1.30), lens=32.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_scene_xuehai.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # SHOT 13: AERIAL MIXED GROVE (44 trees — calibrated to 2020 frame 220 标准色!)
    # ------------------------------------------------------------------
    temp_objs.append(add_temp_plane("A_Grass", (0.0, 0.0, -0.010), (180.0, 180.0), (0.145, 0.175, 0.072), roughness=0.95))
    # Strictly staggered z-heights so zero path/brick z-fighting!
    temp_objs.append(add_temp_plane("A_BrickBase", (0.0, 0.0, -0.006), (8.6, 80.0), (0.37, 0.17, 0.15), roughness=0.90, rot_z=math.radians(8)))
    temp_objs.append(add_temp_plane("A_Path1",     (0.0, 0.0, -0.004), (6.4, 80.0), (0.56, 0.52, 0.48), roughness=0.88, rot_z=math.radians(8)))
    temp_objs.append(add_temp_plane("A_Path2",     (0.0, -3.5, -0.002), (80.0, 4.2), (0.56, 0.52, 0.48), roughness=0.88, rot_z=math.radians(-6)))

    rng_a = random.Random(2026)
    tree_specs = [
        # Royal palm avenue along the main path (8 palms)
        ("Plant_Palm_Tall", -5.8, -14.0), ("Plant_Palm_Tall", -5.0, -7.5),
        ("Plant_Palm_Mid",  -4.2,  3.5),  ("Plant_Palm_Tall", -3.4, 10.5),
        ("Plant_Palm_Tall",  5.5, -13.0), ("Plant_Palm_Mid",   6.2, -6.5),
        ("Plant_Palm_Tall",  7.2,  4.5),  ("Plant_Palm_Mid",   8.0, 11.5),
        # Dense mixed broadleaf canopy clusters (24 broadleaf trees of all 3 shapes!)
        ("Plant_Broadleaf_Round", -18.5, -14.5), ("Plant_Broadleaf_Tall", -13.0, -15.5),
        ("Plant_Broadleaf_WhiteTrunk", -11.0, -9.5), ("Plant_Broadleaf_Round", -19.5, -7.5),
        ("Plant_Broadleaf_Tall", -14.5, -3.5), ("Plant_Broadleaf_Round", -21.0, 2.5),
        ("Plant_Broadleaf_Round", -15.2, 6.2), ("Plant_Broadleaf_Tall", -10.2, 8.8),
        ("Plant_Broadleaf_WhiteTrunk", -17.5, 13.5), ("Plant_Broadleaf_Round", -11.5, 15.8),
        ("Plant_Broadleaf_Tall", -23.0, 10.0), ("Plant_Broadleaf_Round", -8.5, -17.0),
        ("Plant_Broadleaf_Round", 13.0, -15.0), ("Plant_Broadleaf_Tall", 19.0, -13.5),
        ("Plant_Broadleaf_WhiteTrunk", 12.2, -8.5), ("Plant_Broadleaf_Round", 18.0, -7.0),
        ("Plant_Broadleaf_Tall", 23.5, -4.5), ("Plant_Broadleaf_Round", 14.5, 4.2),
        ("Plant_Broadleaf_Tall", 20.5, 5.5), ("Plant_Broadleaf_Round", 13.0, 11.2),
        ("Plant_Broadleaf_WhiteTrunk", 19.5, 12.5), ("Plant_Broadleaf_Round", 24.5, 9.8),
        ("Plant_Broadleaf_Tall", 15.0, 17.0), ("Plant_Broadleaf_Round", 8.5, 18.0),
        # Flowering accent trees (4 Phoenix + 4 Purple)
        ("Plant_Flowering_Phoenix", -14.0, 1.5), ("Plant_Flowering_Phoenix", 15.8, -1.2),
        ("Plant_Flowering_Phoenix", -4.5, 17.5), ("Plant_Flowering_Phoenix", 22.5, 16.0),
        ("Plant_Flowering_Purple",  -9.5, 2.2),  ("Plant_Flowering_Purple",  10.2, 1.8),
        ("Plant_Flowering_Purple",  -16.5, -10.5), ("Plant_Flowering_Purple", 11.5, -11.5),
        # Newly planted saplings in open lawn zones (4 saplings)
        ("Plant_Sapling_Staked", -8.8, -4.2), ("Plant_Sapling_Staked", -6.5, -1.8),
        ("Plant_Sapling_Staked",  9.8, -2.5), ("Plant_Sapling_Staked", 11.8, -4.8),
    ]  # Total = 44 trees (> 30)!

    for idx, (k, tx, ty) in enumerate(tree_specs):
        sc = rng_a.uniform(0.90, 1.12)
        place(lod0_objs[k], f"AG_Tr{idx}", (tx, ty, 0.0), rng_a.uniform(0, 360), sc)

    # Hedges, spherical shrubs & flowerbeds framing the campus paths
    for k in range(8):
        place(lod0_objs["Plant_Hedge_DarkGreen_1m"], f"AG_HD{k}", (-12.0 + k * 1.0, -5.8, 0.0), 0)
        place(lod0_objs["Plant_Hedge_YellowGreen_1m"], f"AG_HY{k}", (9.5 + k * 1.0, 2.2, 0.0), 0)
    for idx, (k, sx, sy) in enumerate([
        ("Plant_Shrub_YellowGreen_L", -7.2, 5.5), ("Plant_Shrub_DarkGreen_L", -8.8, 5.0),
        ("Plant_Shrub_YellowGreen_S", -6.2, 7.2), ("Plant_Shrub_DarkGreen_L", 9.6, 7.5),
        ("Plant_Shrub_YellowGreen_L", 11.2, 6.8), ("Plant_Shrub_DarkGreen_S", 8.8, 9.2),
    ]):
        place(lod0_objs[k], f"AG_Sh{idx}", (sx, sy, 0.0), idx * 45)
    for ix in range(4):
        for iy in range(2):
            place(lod0_objs["Plant_Flowerbed_1m"], f"AG_FB_{ix}_{iy}", (-11.5 + ix, 4.0 + iy, 0.0), 0)
            place(lod0_objs["Plant_Groundcover_1m"], f"AG_GC_{ix}_{iy}", (9.5 + ix, -7.2 + iy, 0.0), 0)

    cam = make_camera("Cam_AerialGrove", loc=(0.0, -40.0, 40.0), target=(0.0, 2.0, 2.5), lens=32.0)
    temp_objs.append(cam)
    render_to(cam, os.path.join(OUT_DIR, "render_aerial_grove.png"))
    cleanup_temp()

    # ------------------------------------------------------------------
    # Automated CIE-Lab & Hex color readout on render_aerial_grove.png vs 2020 frame 220 standard!
    sample_aerial_colors(os.path.join(OUT_DIR, "render_aerial_grove.png"))


def _srgb_to_lab(rgb01):
    """Convert sRGB [0..1] triple to CIE-Lab (D65)."""
    def inv_g(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = inv_g(rgb01[0]), inv_g(rgb01[1]), inv_g(rgb01[2])
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = (0.2126729 * r + 0.7151522 * g + 0.0721750 * b) / 1.00000
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883
    def f(t):
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(x), f(y), f(z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def sample_aerial_colors(render_path: str):
    if not os.path.isfile(render_path):
        return
    im = bpy.data.images.load(render_path, check_existing=False)
    w, h = im.size[0], im.size[1]
    arr = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, 4))[..., :3]
    bpy.data.images.remove(im)
    # arr is bottom-to-top; flip to top-down for readable box coords
    img = np.flipud(arr)
    # Classify green pixels: tree canopies (darker deep green luma 0.06..0.38) vs sunlit lawn (luma 0.42..0.68)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    is_green = (g > r * 1.03) & (g > b * 1.18)
    y_mask = np.zeros((h, w), dtype=bool)
    y_mask[100:h - 40, 60:w - 60] = True

    canopy_mask = is_green & y_mask & (luma >= 0.06) & (luma <= 0.38)
    lawn_mask = is_green & y_mask & (luma > 0.42) & (luma <= 0.68)

    print("=" * 76)
    print("COLOR CALIBRATION READOUT (render_aerial_grove.png vs 标准色.json)")
    print("=" * 76)
    for label, mask, ref_str in [
        ("Rendered Canopy (median)", canopy_mask, "Ref 2020 Canopy: #2a381c~#303b1d, Lab [22.4, -9.0, 11.8]"),
        ("Rendered Lawn   (median)", lawn_mask,   "Ref 2020 Lawn:   #778148~#6f813f, Lab [51.5, -10.8, 22.7]"),
    ]:
        if np.any(mask):
            med = np.median(img[mask], axis=0)
            hx = "#{:02x}{:02x}{:02x}".format(int(round(med[0] * 255)), int(round(med[1] * 255)), int(round(med[2] * 255)))
            lab = _srgb_to_lab(med)
            p25 = np.percentile(img[mask], 25, axis=0)
            p75 = np.percentile(img[mask], 75, axis=0)
            hx25 = "#{:02x}{:02x}{:02x}".format(int(round(p25[0] * 255)), int(round(p25[1] * 255)), int(round(p25[2] * 255)))
            hx75 = "#{:02x}{:02x}{:02x}".format(int(round(p75[0] * 255)), int(round(p75[1] * 255)), int(round(p75[2] * 255)))
            print(f"  {label}: {hx} (IQR {hx25}..{hx75}), Lab [{lab[0]:.1f}, {lab[1]:.1f}, {lab[2]:.1f}]  |  {ref_str}")
        else:
            print(f"  {label}: NO PIXELS MATCHED")


# =============================================================================
# 13. MAIN ENTRYPOINT
# =============================================================================

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def main():
    do_render = "--no-render" not in sys.argv
    fast_render = "--fast-render" in sys.argv
    samples = 20 if fast_render else 34

    clear_scene()

    # 1. Generate the 3 base procedural botanical atlases (<= 2048x2048)
    img_foliage, img_surface, img_bump = generate_all_base_textures(TEX_DIR, save_rgba_png)

    # Create placeholder 4th texture for impostor material before baking real 3D trees into it
    imp_path = os.path.join(TEX_DIR, "tex_impostor_atlas.png")
    img_imp_placeholder = save_rgba_png(np.zeros((64, 64, 4), dtype=np.float32), imp_path, already_bottom_up=True)

    mats = build_materials(img_foliage, img_surface, img_bump, img_imp_placeholder)

    # 2. Build all 24 LOD0 assets + 24 LOD1 far assets in clean grid layout
    lod0 = {}
    lod1 = {}

    def reg(key, fn_call_lod0, fn_call_lod1):
        lod0[key] = fn_call_lod0()
        lod1[key + "_LOD1"] = fn_call_lod1()

    # Row 0 (Y = 0): Big & Medium Trees
    reg("Plant_Palm_Tall",
        lambda: build_palm("Plant_Palm_Tall", mats, tall=True,  lod=0, location=(-18.0, 0.0, 0.0), seed=11),
        lambda: build_palm("Plant_Palm_Tall_LOD1", mats, tall=True, lod=1, location=(-18.0, 14.0, 0.0), seed=11))
    reg("Plant_Palm_Mid",
        lambda: build_palm("Plant_Palm_Mid", mats, tall=False, lod=0, location=(-12.0, 0.0, 0.0), seed=12),
        lambda: build_palm("Plant_Palm_Mid_LOD1", mats, tall=False, lod=1, location=(-12.0, 14.0, 0.0), seed=12))
    reg("Plant_Broadleaf_Round",
        lambda: build_broadleaf_tree("Plant_Broadleaf_Round", mats, "round", lod=0, location=(-5.0, 0.0, 0.0), seed=21),
        lambda: build_broadleaf_tree("Plant_Broadleaf_Round_LOD1", mats, "round", lod=1, location=(-5.0, 14.0, 0.0), seed=21))
    reg("Plant_Broadleaf_Tall",
        lambda: build_broadleaf_tree("Plant_Broadleaf_Tall", mats, "tall", lod=0, location=(2.5, 0.0, 0.0), seed=22),
        lambda: build_broadleaf_tree("Plant_Broadleaf_Tall_LOD1", mats, "tall", lod=1, location=(2.5, 14.0, 0.0), seed=22))
    reg("Plant_Broadleaf_WhiteTrunk",
        lambda: build_broadleaf_tree("Plant_Broadleaf_WhiteTrunk", mats, "whitetrunk", lod=0, location=(9.5, 0.0, 0.0), seed=23),
        lambda: build_broadleaf_tree("Plant_Broadleaf_WhiteTrunk_LOD1", mats, "whitetrunk", lod=1, location=(9.5, 14.0, 0.0), seed=23))
    reg("Plant_Flowering_Phoenix",
        lambda: build_flowering_phoenix("Plant_Flowering_Phoenix", mats, lod=0, location=(17.5, 0.0, 0.0), seed=41),
        lambda: build_flowering_phoenix("Plant_Flowering_Phoenix_LOD1", mats, lod=1, location=(17.5, 14.0, 0.0), seed=41))

    # Row 1 (Y = -8): Small trees, Shrubs, Hedges
    reg("Plant_Flowering_Purple",
        lambda: build_flowering_purple("Plant_Flowering_Purple", mats, lod=0, location=(-16.0, -8.0, 0.0), seed=42),
        lambda: build_flowering_purple("Plant_Flowering_Purple_LOD1", mats, lod=1, location=(-16.0, 22.0, 0.0), seed=42))
    reg("Plant_Sapling_Staked",
        lambda: build_sapling_staked("Plant_Sapling_Staked", mats, lod=0, location=(-11.0, -8.0, 0.0), seed=31),
        lambda: build_sapling_staked("Plant_Sapling_Staked_LOD1", mats, lod=1, location=(-11.0, 22.0, 0.0), seed=31))
    reg("Plant_Shrub_YellowGreen_S",
        lambda: build_spherical_shrub("Plant_Shrub_YellowGreen_S", mats, True, False, lod=0, location=(-7.5, -8.0, 0.0), seed=51),
        lambda: build_spherical_shrub("Plant_Shrub_YellowGreen_S_LOD1", mats, True, False, lod=1, location=(-7.5, 22.0, 0.0), seed=51))
    reg("Plant_Shrub_YellowGreen_L",
        lambda: build_spherical_shrub("Plant_Shrub_YellowGreen_L", mats, True, True,  lod=0, location=(-5.0, -8.0, 0.0), seed=52),
        lambda: build_spherical_shrub("Plant_Shrub_YellowGreen_L_LOD1", mats, True, True, lod=1, location=(-5.0, 22.0, 0.0), seed=52))
    reg("Plant_Shrub_DarkGreen_S",
        lambda: build_spherical_shrub("Plant_Shrub_DarkGreen_S", mats, False, False, lod=0, location=(-2.5, -8.0, 0.0), seed=53),
        lambda: build_spherical_shrub("Plant_Shrub_DarkGreen_S_LOD1", mats, False, False, lod=1, location=(-2.5, 22.0, 0.0), seed=53))
    reg("Plant_Shrub_DarkGreen_L",
        lambda: build_spherical_shrub("Plant_Shrub_DarkGreen_L", mats, False, True,  lod=0, location=(0.0, -8.0, 0.0), seed=54),
        lambda: build_spherical_shrub("Plant_Shrub_DarkGreen_L_LOD1", mats, False, True, lod=1, location=(0.0, 22.0, 0.0), seed=54))
    reg("Plant_Hedge_DarkGreen_1m",
        lambda: build_hedge_straight("Plant_Hedge_DarkGreen_1m", mats, False, lod=0, location=(3.0, -8.0, 0.0), seed=61),
        lambda: build_hedge_straight("Plant_Hedge_DarkGreen_1m_LOD1", mats, False, lod=1, location=(3.0, 22.0, 0.0), seed=61))
    reg("Plant_Hedge_DarkGreen_Corner",
        lambda: build_hedge_corner("Plant_Hedge_DarkGreen_Corner", mats, False, lod=0, location=(5.5, -8.0, 0.0), seed=62),
        lambda: build_hedge_corner("Plant_Hedge_DarkGreen_Corner_LOD1", mats, False, lod=1, location=(5.5, 22.0, 0.0), seed=62))
    reg("Plant_Hedge_YellowGreen_1m",
        lambda: build_hedge_straight("Plant_Hedge_YellowGreen_1m", mats, True, lod=0, location=(8.0, -8.0, 0.0), seed=63),
        lambda: build_hedge_straight("Plant_Hedge_YellowGreen_1m_LOD1", mats, True, lod=1, location=(8.0, 22.0, 0.0), seed=63))
    reg("Plant_Hedge_YellowGreen_Corner",
        lambda: build_hedge_corner("Plant_Hedge_YellowGreen_Corner", mats, True, lod=0, location=(10.5, -8.0, 0.0), seed=64),
        lambda: build_hedge_corner("Plant_Hedge_YellowGreen_Corner_LOD1", mats, True, lod=1, location=(10.5, 22.0, 0.0), seed=64))

    # Row 2 (Y = -13): Groundcover, Flowerbed, Xuehai assets
    reg("Plant_Groundcover_1m",
        lambda: build_ground_patch("Plant_Groundcover_1m", mats, False, lod=0, location=(-12.0, -13.0, 0.0), seed=71),
        lambda: build_ground_patch("Plant_Groundcover_1m_LOD1", mats, False, lod=1, location=(-12.0, 27.0, 0.0), seed=71))
    reg("Plant_Flowerbed_1m",
        lambda: build_ground_patch("Plant_Flowerbed_1m", mats, True, lod=0, location=(-9.5, -13.0, 0.0), seed=72),
        lambda: build_ground_patch("Plant_Flowerbed_1m_LOD1", mats, True, lod=1, location=(-9.5, 27.0, 0.0), seed=72))
    reg("Plant_WaterLily_Leaves",
        lambda: build_water_lily_cluster("Plant_WaterLily_Leaves", mats, False, lod=0, location=(-6.0, -13.0, 0.0), seed=81),
        lambda: build_water_lily_cluster("Plant_WaterLily_Leaves_LOD1", mats, False, lod=1, location=(-6.0, 27.0, 0.0), seed=81))
    reg("Plant_WaterLily_Flower",
        lambda: build_water_lily_cluster("Plant_WaterLily_Flower", mats, True, lod=0, location=(-3.0, -13.0, 0.0), seed=82),
        lambda: build_water_lily_cluster("Plant_WaterLily_Flower_LOD1", mats, True, lod=1, location=(-3.0, 27.0, 0.0), seed=82))
    reg("Plant_Lakeside_Reeds",
        lambda: build_lakeside_reeds("Plant_Lakeside_Reeds", mats, lod=0, location=(0.5, -13.0, 0.0), seed=83),
        lambda: build_lakeside_reeds("Plant_Lakeside_Reeds_LOD1", mats, lod=1, location=(0.5, 27.0, 0.0), seed=83))
    reg("Plant_LakeRock_A",
        lambda: build_lake_rock("Plant_LakeRock_A", mats, "A", lod=0, location=(4.0, -13.0, 0.0), seed=85),
        lambda: build_lake_rock("Plant_LakeRock_A_LOD1", mats, "A", lod=1, location=(4.0, 27.0, 0.0), seed=85))
    reg("Plant_LakeRock_B",
        lambda: build_lake_rock("Plant_LakeRock_B", mats, "B", lod=0, location=(7.5, -13.0, 0.0), seed=86),
        lambda: build_lake_rock("Plant_LakeRock_B_LOD1", mats, "B", lod=1, location=(7.5, 27.0, 0.0), seed=86))
    reg("Plant_LakeRock_C",
        lambda: build_lake_rock("Plant_LakeRock_C", mats, "C", lod=0, location=(10.5, -13.0, 0.0), seed=87),
        lambda: build_lake_rock("Plant_LakeRock_C_LOD1", mats, "C", lod=1, location=(10.5, 27.0, 0.0), seed=87))

    # 3. Bake 2048x2048 RGBA Impostor Atlas from the 6 built 3D big trees & build LOD2 ultra-far cards!
    big_trees = {k: lod0[k] for k in BIG_TREE_KEYS}
    img_imp, imp_uvs, imp_extents = bake_impostor_atlas(big_trees, imp_path)
    # Rebind impostor material to the newly baked image and purge any orphan placeholder
    for n in mats["impostor"].node_tree.nodes:
        if n.type == "TEX_IMAGE":
            n.image = img_imp
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)

    lod2 = {}
    for idx, k in enumerate(BIG_TREE_KEYS):
        base_loc = lod0[k].location
        lod2[k + "_LOD2"] = build_tree_lod2_impostor(
            k + "_LOD2", mats["impostor"], imp_uvs[k], imp_extents[k],
            location=(base_loc.x, 34.0, 0.0),
        )

    # 4. Pack strictly the 4 textures & purge any unused orphans before saving clean deliverables
    bpy.ops.file.pack_all()
    for im in list(bpy.data.images):
        if im.name == "Render Result" or im.users == 0:
            try:
                bpy.data.images.remove(im)
            except Exception:
                pass

    # Print triangle summary
    def _tris(o):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        n = len(bm.faces)
        bm.free()
        return n

    print("=" * 76)
    print("PLANT LIBRARY TRIANGLE SUMMARY")
    print("=" * 76)
    for k in lod0:
        t0 = _tris(lod0[k])
        t1 = _tris(lod1[k + "_LOD1"])
        t2_str = f" | LOD2={_tris(lod2[k + '_LOD2']):2d}" if (k + "_LOD2") in lod2 else ""
        print(f"  {k:32s} LOD0={t0:4d} | LOD1={t1:3d} ({100.0*t1/max(t0,1):4.1f}%){t2_str}")
    print(f"Materials: {len(bpy.data.materials)} | Images: {len([i for i in bpy.data.images if i.name != 'Render Result'])}")

    # 5. Save clean plants.blend & export plants.glb
    blend_path = os.path.join(OUT_DIR, "plants.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] {blend_path}")

    glb_path = os.path.join(OUT_DIR, "plants.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    print(f"[EXPORTED] {glb_path}")

    # 6. Render showcase shots & reference comparisons
    if do_render:
        render_all_deliverables(lod0, lod1, lod2, samples=samples)


if __name__ == "__main__":
    main()
