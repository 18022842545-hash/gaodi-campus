"""
Student dorm room round 2 (8-person, based on two real photos of the school dorm) for the campus game.
Run:  blender --background --factory-startup -t 2 --python dorm2_build.py -- [--no-render] [--quick]

Outputs next to this file:
  dorm2.blend, dorm2.glb, dorm2_lod.glb, dorm2_colliders.glb
  1600x900 renders dorm2_render_*.png (or preview/q_dorm2_*.png with --quick)

Coordinate system: Z up, metres. Room origin = front-door centre on floor.
Main room: x in [-1.8, 1.8], y in [0, 7.0], z in [0, 3.3], extending toward +Y.
Rear balcony + washstand outside at y in [7.2, 8.9]; WC & shower block beside it on -X.
Two switchable wall skins: white wall + black silhouette decals (WallDecals),
and striped wallpaper to 2.6 m (WallStripe_Panels + WallHandwrite).
"""
import math
import os
import random
import shutil
import subprocess
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
TEXT_DIR = os.path.join(OUT_DIR, "dorm2_textures")
PREVIEW_DIR = os.path.join(OUT_DIR, "preview")
for d in (TEXT_DIR, PREVIEW_DIR):
    os.makedirs(d, exist_ok=True)

QUICK = "--quick" in sys.argv
DO_RENDER = "--no-render" not in sys.argv

# ---------------------------------------------------------------------------
# Texture atlas region bookkeeping (2048x2048)
# ---------------------------------------------------------------------------
SIGN_W = SIGN_H = 2048
SIGN_RECTS_PX = {
    "duty": (0, 0, 512, 340),
    "inspect": (512, 0, 1024, 340),
    "notice": (0, 340, 512, 564),
    "wc_plate": (0, 564, 256, 784),
    "shower_plate": (256, 564, 512, 784),
    "water_tip": (512, 564, 768, 784),
    "quiet_plate": (768, 564, 1024, 784),
    "schedule": (512, 784, 896, 984),
    "blank": (1792, 880, 2040, 1016),
    "paper": (1536, 256, 2048, 520),
    "handwrite": (1536, 560, 2048, 720),
    "sil_people": (0, 1024, 1024, 1424),
    "sil_world": (1024, 1024, 1184, 1644),
    "stickers": (1184, 1024, 1728, 1440),
}
for _k in range(4):
    SIGN_RECTS_PX[f"lk{_k}"] = (1024, _k * 256, 1536, (_k + 1) * 256)
for _k in range(8):
    _c, _r = _k % 2, _k // 2
    SIGN_RECTS_PX[f"nametag{_k}"] = (1536 + _c * 256, _r * 64, 1536 + (_c + 1) * 256, (_r + 1) * 64)

FAB_W = FAB_H = 2048
FAB_RECTS_PX = {
    "floral": (0, 0, 512, 1024),
    "plaid_rb": (512, 0, 1024, 1024),
    "cartoon_blue": (1024, 0, 1536, 1024),
    "cartoon_pink": (1536, 0, 2048, 1024),
    "mat": (0, 1024, 512, 2048),
    "sheet_blue": (512, 1024, 1024, 2048),
    "towel": (1024, 1024, 1536, 2048),
    "gingham_green": (1536, 1024, 2048, 2048),
}


def sign_uv(name):
    x0, y0, x1, y1 = SIGN_RECTS_PX[name]
    return (x0 / SIGN_W, 1.0 - y1 / SIGN_H, x1 / SIGN_W, 1.0 - y0 / SIGN_H)


def fab_uv(name):
    x0, y0, x1, y1 = FAB_RECTS_PX[name]
    return (x0 / FAB_W, 1.0 - y1 / FAB_H, x1 / FAB_W, 1.0 - y0 / FAB_H)


def swatch_uv(idx):
    idx = int(idx) % 16
    col, row = idx % 4, idx // 4
    eps = 0.012
    u0, u1 = col / 4.0 + eps, (col + 1) / 4.0 - eps
    v0, v1 = 1.0 - (row + 1) / 4.0 + eps, 1.0 - row / 4.0 - eps
    return (u0, v0, u1, v1)


# ---------------------------------------------------------------------------
# bmesh helpers
# ---------------------------------------------------------------------------
def _recalc(temp):
    bmesh.ops.recalc_face_normals(temp, faces=temp.faces)
    temp.normal_update()


def _assign_uv(temp, mat_idx, mode="plain", swatch=None, sign=None, sign_dir=(0, 0, -1),
               uv_scale=1.0, fab=None):
    uv_layer = temp.loops.layers.uv.verify()
    xs = [v.co.x for v in temp.verts]
    ys = [v.co.y for v in temp.verts]
    zs = [v.co.z for v in temp.verts]
    mn = Vector((min(xs), min(ys), min(zs)))
    mx = Vector((max(xs), max(ys), max(zs)))
    ext = Vector((max(mx.x - mn.x, 1e-4), max(mx.y - mn.y, 1e-4), max(mx.z - mn.z, 1e-4)))
    suv = swatch_uv(swatch if swatch is not None else 0)
    suv_sign = sign_uv(sign) if sign else None
    fuv = fab_uv(fab if fab else "floral")
    blank = sign_uv("blank")
    blank_u = 0.5 * (blank[0] + blank[2]), 0.5 * (blank[1] + blank[3])
    sd = Vector(sign_dir).normalized()

    for f in temp.faces:
        f.material_index = mat_idx
        n = f.normal
        for loop in f.loops:
            co = loop.vert.co
            if mode == "floor":
                uv = (co.x * uv_scale, co.y * uv_scale)
            elif mode == "wallpaper":
                if abs(n.z) > 0.7:
                    uu, vv = co.x, co.y
                elif abs(n.x) > abs(n.y):
                    uu, vv = co.y, co.z
                else:
                    uu, vv = co.x, co.z
                uv = (uu * uv_scale, vv * uv_scale)
            elif mode in ("swatch", "fabric"):
                rect = suv if mode == "swatch" else fuv
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                if az >= ax and az >= ay:
                    a, b = 0, 1
                elif ax >= ay:
                    a, b = 1, 2
                else:
                    a, b = 0, 2
                na = (co[a] - mn[a]) / ext[a]
                nb = (co[b] - mn[b]) / ext[b]
                uv = (rect[0] + na * (rect[2] - rect[0]), rect[1] + nb * (rect[3] - rect[1]))
            elif mode == "sign":
                if suv_sign is not None and n.dot(sd) > 0.80:
                    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                    if ax >= ay and ax >= az:
                        a, b = 1, 2
                    elif ay >= az:
                        a, b = 0, 2
                    else:
                        a, b = 0, 1
                    na = (co[a] - mn[a]) / ext[a]
                    nb = (co[b] - mn[b]) / ext[b]
                    uv = (suv_sign[0] + na * (suv_sign[2] - suv_sign[0]),
                          suv_sign[1] + nb * (suv_sign[3] - suv_sign[1]))
                else:
                    uv = blank_u
            else:  # plain
                uv = (co.x * 0.35 + 0.5, co.z * 0.35 + 0.5)
            loop[uv_layer].uv = uv


def _new_mb():
    bm = bmesh.new()
    bm.loops.layers.uv.verify()
    return {"bm": bm, "mats": []}


def _mi(mb, mat):
    if mat not in mb["mats"]:
        mb["mats"].append(mat)
    return mb["mats"].index(mat)


def _merge(dst_bm, src):
    dst_uv = dst_bm.loops.layers.uv.verify()
    src_uv = src.loops.layers.uv.verify()
    vmap = {}
    for v in src.verts:
        vmap[v] = dst_bm.verts.new(v.co)
    for f in src.faces:
        nf = dst_bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
        for sl, dl in zip(f.loops, nf.loops):
            dl[dst_uv].uv = sl[src_uv].uv


def p_box(mb, center, size, mat, rot=None, bevel=0.0, uv="plain", swatch=None, sign=None,
          sign_dir=(0, 0, -1), uv_scale=1.0, fab=None):
    sx, sy, sz = size
    temp = bmesh.new()
    bmesh.ops.create_cube(temp, size=1.0)
    bmesh.ops.transform(temp, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)), verts=temp.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(temp, geom=list(temp.edges), offset=bevel, segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(temp, matrix=m, verts=temp.verts)
    _recalc(temp)
    for f in temp.faces:
        f.smooth = False
    _assign_uv(temp, _mi(mb, mat), uv, swatch, sign, sign_dir, uv_scale, fab)
    _merge(mb["bm"], temp)
    temp.free()


def p_soft(mb, center, size, mat, rot=None, cuts=2, power=4.0, uv="swatch", swatch=None, fab=None,
           wrinkle=0.0, wrinkle_seed=0.0):
    """Rounded 'soft' block: cube subdivided then mapped to a superellipsoid surface, with gentle wrinkles."""
    sx, sy, sz = size
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    temp = bmesh.new()
    bmesh.ops.create_cube(temp, size=1.0)
    bmesh.ops.transform(temp, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)), verts=temp.verts)
    bmesh.ops.subdivide_edges(temp, edges=list(temp.edges), cuts=cuts, use_grid_fill=True)
    p = power
    smin = max(min(sx, sy, sz), 1e-4)
    for v in temp.verts:
        c = Vector((v.co.x / hx, v.co.y / hy, v.co.z / hz))
        r = (abs(c.x) ** p + abs(c.y) ** p + abs(c.z) ** p) ** (1.0 / p)
        if r > 1.0:
            c = c / r
        if wrinkle > 0.0:
            w1 = (math.sin(c.x * 5.1 + wrinkle_seed * 1.7) + math.sin(c.y * 4.3 + wrinkle_seed * 2.3)
                  + math.sin(c.z * 4.7 + wrinkle_seed * 0.9)) / 3.0
            w2 = math.sin(c.x * 2.6 + c.y * 3.1 + wrinkle_seed * 1.1)
            disp = wrinkle * smin * (0.55 * w1 + 0.45 * w2)
            cl = math.sqrt(c.x * c.x + c.y * c.y + c.z * c.z) or 1.0
            c = c + Vector((c.x, c.y, c.z)) / cl * (disp * 0.6)
        v.co = Vector((c.x * hx, c.y * hy, c.z * hz))
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(temp, matrix=m, verts=temp.verts)
    _recalc(temp)
    for f in temp.faces:
        f.smooth = True
    _assign_uv(temp, _mi(mb, mat), uv, swatch, None, (0, 0, -1), 1.0, fab)
    _merge(mb["bm"], temp)
    temp.free()


def p_cyl(mb, p0, p1, r0, r1=None, segs=12, mat="bunk_steel", uv="plain", swatch=None, smooth=True,
          fab=None):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-6:
        return
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    rot = z_axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    temp = bmesh.new()
    bmesh.ops.create_cone(temp, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1,
                          depth=length)
    bmesh.ops.transform(temp, matrix=Matrix.Translation(mid) @ rot, verts=temp.verts)
    _recalc(temp)
    for f in temp.faces:
        f.smooth = smooth and abs(f.normal.dot(z_axis)) < 0.85
    _assign_uv(temp, _mi(mb, mat), uv, swatch, None, (0, 0, -1), 1.0, fab)
    _merge(mb["bm"], temp)
    temp.free()


def p_torus(mb, center, major_r, minor_r, mat, major_segs=12, minor_segs=6, rot=None, uv="plain", swatch=None):
    temp = bmesh.new()
    rings = []
    for i in range(major_segs):
        th = 2.0 * math.pi * i / major_segs
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(minor_segs):
            ph = 2.0 * math.pi * j / minor_segs
            cp, sp = math.cos(ph), math.sin(ph)
            r = major_r + minor_r * cp
            ring.append(temp.verts.new((r * ct, r * st, minor_r * sp)))
        rings.append(ring)
    for i in range(major_segs):
        r0, r1 = rings[i], rings[(i + 1) % major_segs]
        for j in range(minor_segs):
            jn = (j + 1) % minor_segs
            f = temp.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = True
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(temp, matrix=m, verts=temp.verts)
    _recalc(temp)
    _assign_uv(temp, _mi(mb, mat), uv, swatch, None, (0, 0, -1), 1.0, None)
    _merge(mb["bm"], temp)
    temp.free()


def p_quad(mb, pts, mat="net_white"):
    temp = bmesh.new()
    vs = [temp.verts.new(Vector(p)) for p in pts]
    f = temp.faces.new(vs)
    f.material_index = _mi(mb, mat)
    f.smooth = False
    uv_layer = temp.loops.layers.uv.verify()
    for i, loop in enumerate(f.loops):
        loop[uv_layer].uv = (float(i % 2), float(i // 2))
    f.normal_update()
    _merge(mb["bm"], temp)
    temp.free()


def p_sheet(mb, fn, nu, nv, mat="net_white"):
    """Open single-sided grid sheet from parametric fn(u, v), u,v in [0,1] (for gauze/cloth)."""
    temp = bmesh.new()
    uvl = temp.loops.layers.uv.verify()
    grid = [[None] * (nu + 1) for _ in range(nv + 1)]
    for j in range(nv + 1):
        for i in range(nu + 1):
            grid[j][i] = temp.verts.new(Vector(fn(i / float(nu), j / float(nv))))
    for j in range(nv):
        for i in range(nu):
            f = temp.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
            f.smooth = True
            uvs = ((i / nu, j / nv), (i / nu, (j + 1) / nv), ((i + 1) / nu, (j + 1) / nv), ((i + 1) / nu, j / nv))
            for loop, uvxy in zip(f.loops, uvs):
                loop[uvl].uv = uvxy
    temp.normal_update()
    _merge(mb["bm"], temp)
    temp.free()


def finalize(mb, name, coll, location=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), props=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mb["bm"].to_mesh(mesh)
    mb["bm"].free()
    mesh.update()
    for key in mb["mats"]:
        mesh.materials.append(MATERIALS[key])
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rot, "XYZ")
    if props:
        for k, v in props.items():
            obj[k] = v
    return obj


# ---------------------------------------------------------------------------
# Materials (exactly 18)
# ---------------------------------------------------------------------------
MATERIALS = {}


def _mat(name, color, rough=0.6, metal=0.0, alpha=1.0, coat=0.0, tex=None, emit=None, emit_strength=0.0,
         blended=False, tex_alpha=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    if tex is not None:
        img = bpy.data.images.load(os.path.join(TEXT_DIR, tex), check_existing=True)
        timg = nt.nodes.new("ShaderNodeTexImage")
        timg.image = img
        timg.location = (-260, 60)
        nt.links.new(timg.outputs["Color"], bsdf.inputs["Base Color"])
        if tex_alpha:
            nt.links.new(timg.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if alpha < 1.0 or blended or tex_alpha:
        mat.use_backface_culling = False
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass
    MATERIALS[name] = mat
    return mat


def build_materials():
    needed = ("dorm2_signs.png", "dorm2_swatches.png", "dorm2_floor_tile.png", "dorm2_wallpaper.png",
              "dorm2_fabrics.png")
    if any(not os.path.isfile(os.path.join(TEXT_DIR, fn)) for fn in needed):
        py = shutil.which("python") or shutil.which("py")
        if not py:
            raise RuntimeError("Missing textures and no system Python/PIL found; run dorm2_make_textures.py first")
        subprocess.run([py, os.path.join(OUT_DIR, "dorm2_make_textures.py")], check=True)

    _mat("wall_paint", (0.80, 0.79, 0.75), rough=0.88)
    _mat("floor_tile", (0.82, 0.78, 0.70), rough=0.12, coat=0.35, tex="dorm2_floor_tile.png")
    _mat("wood", (0.30, 0.19, 0.12), rough=0.45, coat=0.12)
    _mat("bunk_steel", (0.74, 0.77, 0.75), rough=0.38, metal=0.25, coat=0.25)
    _mat("locker_steel", (0.72, 0.64, 0.42), rough=0.40, metal=0.20, coat=0.18)
    _mat("swatch", (0.75, 0.75, 0.75), rough=0.62, tex="dorm2_swatches.png")
    _mat("net_white", (0.92, 0.94, 0.95), rough=0.85, alpha=0.30, blended=True)
    _mat("glass", (0.72, 0.86, 0.90), rough=0.05, alpha=0.16, coat=0.4, blended=True)
    _mat("ceramic_white", (0.84, 0.82, 0.76), rough=0.20, coat=0.25)
    _mat("mirror_metal", (0.82, 0.84, 0.86), rough=0.07, metal=1.0)
    _mat("signs", (0.9, 0.88, 0.82), rough=0.72, tex="dorm2_signs.png")
    _mat("emit_tube", (0.90, 0.95, 1.0), rough=0.3, emit=(0.80, 0.91, 1.0), emit_strength=8.0)
    _mat("emit_flashlight", (1.0, 0.84, 0.55), rough=0.25, emit=(1.0, 0.76, 0.38), emit_strength=5.0)
    _mat("fabric", (0.8, 0.8, 0.8), rough=0.84, tex="dorm2_fabrics.png")
    _mat("wallpaper", (0.85, 0.85, 0.8), rough=0.86, tex="dorm2_wallpaper.png")
    _mat("decal", (0.04, 0.04, 0.05), rough=0.80, tex="dorm2_signs.png", tex_alpha=True)
    _mat("plinth", (0.70, 0.70, 0.67), rough=0.45, coat=0.15)
    _mat("bath_tile", (0.74, 0.80, 0.76), rough=0.25, coat=0.2)
    assert len(MATERIALS) == 18


# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------
COLLS = {}
MAIN_EXPORT_COLLS = ("Room", "Doors", "Furniture", "Bedding", "Props", "Exterior")
WALL_SKIN_STRIPES = ("WallStripe_Panels", "WallHandwrite")
WALL_SKIN_DECAL = ("WallDecals",)


def make_collections():
    for name in ("Room", "Doors", "Furniture", "Bedding", "Props", "Exterior", "Collision", "LOD_Distant"):
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
        COLLS[name] = col


# ---------------------------------------------------------------------------
# Room shell, walls, skirting, switchable wall skins, bath block
# ---------------------------------------------------------------------------
def build_room_shell():
    room = COLLS["Room"]

    # Floors (top z = 0)
    mb = _new_mb()
    p_box(mb, (0.0, 3.5, -0.03), (3.6, 7.0, 0.06), "floor_tile", uv="floor", uv_scale=1.0 / 1.44)
    finalize(mb, "Floor_Main", room, location=(0, 0, 0))

    mb = _new_mb()
    p_box(mb, (0.625, 8.05, -0.03), (2.35, 1.7, 0.06), "floor_tile", uv="floor", uv_scale=1.0 / 1.44)
    finalize(mb, "Floor_Balcony", room)

    mb = _new_mb()
    p_box(mb, (-1.175, 8.05, -0.03), (1.25, 1.7, 0.06), "floor_tile", uv="floor", uv_scale=1.0 / 0.8)
    finalize(mb, "Floor_Bath", room)

    mb = _new_mb()
    p_box(mb, (0.0, 7.10, 0.008), (0.84, 0.26, 0.03), "ceramic_white")
    finalize(mb, "Threshold_Balcony", room)

    # Walls (white) + grey-white skirting
    mb = _new_mb()
    W = 3.3
    p_box(mb, (-1.225, -0.10, W / 2), (1.55, 0.20, W), "wall_paint")
    p_box(mb, (1.225, -0.10, W / 2), (1.55, 0.20, W), "wall_paint")
    p_box(mb, (0.0, -0.10, (2.12 + W) / 2), (0.90, 0.20, W - 2.12), "wall_paint")
    p_box(mb, (-1.90, 3.5, W / 2), (0.20, 7.0, W), "wall_paint")
    p_box(mb, (1.90, 3.5, W / 2), (0.20, 7.0, W), "wall_paint")
    p_box(mb, (-1.225, 7.10, W / 2), (1.55, 0.20, W), "wall_paint")
    p_box(mb, (0.0, 7.10, (2.15 + W) / 2), (0.90, 0.20, W - 2.15), "wall_paint")
    p_box(mb, (0.65, 7.10, W / 2), (0.40, 0.20, W), "wall_paint")
    p_box(mb, (1.25, 7.10, 0.525), (0.80, 0.20, 1.05), "wall_paint")
    p_box(mb, (1.25, 7.10, (2.15 + W) / 2), (0.80, 0.20, W - 2.15), "wall_paint")
    p_box(mb, (1.825, 7.10, W / 2), (0.35, 0.20, W), "wall_paint")

    # skirting boards: 80 mm high, 14 mm thick, segments butt at corners
    szc, sh, st = 0.04, 0.08, 0.014
    # front wall
    p_box(mb, (-1.1375, st / 2, szc), (1.325, st, sh), "plinth")
    p_box(mb, (1.1375, st / 2, szc), (1.325, st, sh), "plinth")
    # side walls (between front & rear skirting)
    p_box(mb, (-1.80 + st / 2, 3.50, szc), (st, 6.972, sh), "plinth")
    p_box(mb, (1.80 - st / 2, 3.50, szc), (st, 6.972, sh), "plinth")
    # rear wall left / right of balcony door
    p_box(mb, (-1.1375, 7.0 - st / 2, szc), (1.325, st, sh), "plinth")
    p_box(mb, (1.1375, 7.0 - st / 2, szc), (1.325, st, sh), "plinth")
    finalize(mb, "Walls_Main", room, location=(0, 0, 0))

    # Ceiling: separate object with origin at its bottom-centre
    mb = _new_mb()
    p_box(mb, (0.0, 0.0, 0.04), (4.0, 7.4, 0.08), "wall_paint")
    finalize(mb, "Ceiling", room, location=(0.0, 3.5, 3.3))

    # ---- Wall skin B: striped wallpaper panels, z 0.06..2.60, 8 mm thick (switchable) ----
    mb = _new_mb()
    pscale = 1.0 / 0.60
    zc, zh = 1.33, 2.54
    # left wall x in [-1.8,-1.792], y [0.008,6.992]
    p_box(mb, (-1.796, 3.50, zc), (0.008, 6.984, zh), "wallpaper", uv="wallpaper", uv_scale=pscale)
    # right wall x in [1.792,1.8]
    p_box(mb, (1.796, 3.50, zc), (0.008, 6.984, zh), "wallpaper", uv="wallpaper", uv_scale=pscale)
    # front wall y in [0,0.008]: left & right of door, above door
    p_box(mb, (-1.1325, 0.004, zc), (1.335, 0.008, zh), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (1.1325, 0.004, zc), (1.335, 0.008, zh), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (0.0, 0.004, 2.37), (0.93, 0.008, 0.46), "wallpaper", uv="wallpaper", uv_scale=pscale)
    # rear wall y in [6.992,7.0]
    p_box(mb, (-1.1325, 6.996, zc), (1.335, 0.008, zh), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (1.1325, 6.996, 0.5525), (1.335, 0.008, 0.985), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (1.1325, 6.996, 2.3825), (1.335, 0.008, 0.435), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (0.66, 6.996, 1.605), (0.39, 0.008, 1.12), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (1.7275, 6.996, 1.605), (0.145, 0.008, 1.12), "wallpaper", uv="wallpaper", uv_scale=pscale)
    p_box(mb, (0.0, 6.996, 2.3925), (0.93, 0.008, 0.415), "wallpaper", uv="wallpaper", uv_scale=pscale)
    obj = finalize(mb, "WallStripe_Panels", room, location=(0, 0, 0), props={"wall_skin": "stripes"})
    obj.hide_render = True
    obj.hide_viewport = True

    # handwriting on the striped wallpaper (left wall, only with stripes)
    mb = _new_mb()
    p_box(mb, (-1.7915, 4.25, 1.88), (0.003, 0.62, 0.194), "decal", uv="sign", sign="handwrite", sign_dir=(1, 0, 0))
    obj = finalize(mb, "WallHandwrite", room, location=(0, 0, 0), props={"wall_skin": "stripes"})
    obj.hide_render = True
    obj.hide_viewport = True

    # ---- Wall skin A: silhouette / sticker decals on the white walls (switchable) ----
    mb = _new_mb()
    # on right wall (faces -X); they sit inside the stripe panel thickness so stripes hide them
    p_box(mb, (1.798, 1.45, 2.16), (0.002, 1.45, 0.566), "decal", uv="sign", sign="sil_people", sign_dir=(-1, 0, 0))
    p_box(mb, (1.798, 2.32, 2.20), (0.002, 0.15, 0.58), "decal", uv="sign", sign="sil_world", sign_dir=(-1, 0, 0))
    p_box(mb, (1.798, 3.05, 2.22), (0.002, 0.72, 0.55), "decal", uv="sign", sign="stickers", sign_dir=(-1, 0, 0))
    # a small sticker sheet on the front wall left of the door (faces +Y)
    p_box(mb, (-1.35, 0.002, 2.08), (0.40, 0.002, 0.306), "decal", uv="sign", sign="stickers", sign_dir=(0, 1, 0))
    # small stickers on left wall near the bunks' head gap (faces +X)
    p_box(mb, (-1.798, 3.78, 2.18), (0.002, 0.44, 0.336), "decal", uv="sign", sign="stickers", sign_dir=(1, 0, 0))
    finalize(mb, "WallDecals", room, location=(0, 0, 0), props={"wall_skin": "decal"})

    # Balcony / bathroom structural shell
    mb = _new_mb()
    p_box(mb, (-1.90, 8.125, 1.3), (0.20, 1.85, 2.6), "wall_paint")
    p_box(mb, (-1.175, 8.975, 1.3), (1.25, 0.15, 2.6), "wall_paint")
    p_box(mb, (-1.275, 8.125, 2.66), (1.45, 1.85, 0.12), "wall_paint")
    p_box(mb, (-0.635, 7.25, 1.3), (0.17, 0.10, 2.6), "wall_paint")
    p_box(mb, (-0.635, 8.05, 1.3), (0.17, 0.22, 2.6), "wall_paint")
    p_box(mb, (-0.635, 8.85, 1.3), (0.17, 0.10, 2.6), "wall_paint")
    p_box(mb, (-0.635, 7.62, 2.30), (0.17, 0.64, 0.60), "wall_paint")
    p_box(mb, (-0.635, 8.48, 2.30), (0.17, 0.64, 0.60), "wall_paint")
    p_box(mb, (-1.26, 8.04, 1.3), (1.08, 0.12, 2.6), "wall_paint")
    p_box(mb, (0.625, 8.975, 0.575), (2.35, 0.15, 1.15), "wall_paint")
    p_box(mb, (0.61, 8.975, 1.17), (2.34, 0.19, 0.04), "ceramic_white")
    p_box(mb, (1.89, 8.125, 0.575), (0.18, 1.85, 1.15), "wall_paint")
    p_box(mb, (1.89, 8.135, 1.17), (0.22, 1.85, 0.04), "ceramic_white")
    tz0, tz1 = 0.02, 2.0
    tzc, tzh = (tz0 + tz1) / 2, tz1 - tz0
    tt = 0.014
    p_box(mb, (-1.26, 7.197 + tt / 2, tzc), (1.08, tt, tzh), "ceramic_white")
    p_box(mb, (-1.80 + tt / 2, 7.589, tzc), (tt, 0.756, tzh), "ceramic_white")
    p_box(mb, (-1.26, 7.967 + tt / 2, tzc), (1.068, tt, tzh), "ceramic_white")
    p_box(mb, (-1.26, 8.890 + tt / 2, tzc), (1.068, tt, tzh), "bath_tile")
    p_box(mb, (-1.80 + tt / 2, 8.501, tzc), (tt, 0.778, tzh), "bath_tile")
    p_box(mb, (-1.26, 8.098 + tt / 2, tzc), (1.068, tt, tzh), "bath_tile")
    finalize(mb, "Balcony_Bath_Shell", room, location=(0, 0, 0))

    # Front door frame
    mb = _new_mb()
    jz0, jz1 = 0.010, 2.095
    p_box(mb, (-0.45, -0.095, (jz0 + jz1) / 2), (0.05, 0.26, jz1 - jz0), "wood")
    p_box(mb, (0.45, -0.095, (jz0 + jz1) / 2), (0.05, 0.26, jz1 - jz0), "wood")
    p_box(mb, (0.0, -0.095, 2.12), (1.0, 0.26, 0.05), "wood")
    finalize(mb, "FrontDoor_Frame", room, location=(0, 0, 0))

    # Balcony door frame
    mb = _new_mb()
    bz0, bz1 = 0.010, 2.152
    p_box(mb, (-0.45, 7.10, (bz0 + bz1) / 2), (0.05, 0.26, bz1 - bz0), "wood")
    p_box(mb, (0.45, 7.10, (bz0 + bz1) / 2), (0.05, 0.26, bz1 - bz0), "wood")
    p_box(mb, (0.0, 7.10, 2.177), (1.0, 0.26, 0.05), "wood")
    finalize(mb, "BalconyDoor_Frame", room, location=(0, 0, 0))

    # Rear window frame + glass + inner sill (origin = window centre)
    mb = _new_mb()
    p_box(mb, (-0.40, 0.0, 0.0), (0.05, 0.25, 1.15), "locker_steel")
    p_box(mb, (0.40, 0.0, 0.0), (0.05, 0.25, 1.15), "locker_steel")
    p_box(mb, (0.0, 0.0, 0.55), (0.75, 0.25, 0.05), "locker_steel")
    p_box(mb, (0.0, 0.0, -0.55), (0.75, 0.25, 0.05), "locker_steel")
    p_box(mb, (0.0, -0.025, 0.0), (0.032, 0.06, 1.05), "locker_steel")
    p_box(mb, (0.0, -0.02, 0.0), (0.77, 0.008, 1.07), "glass")
    p_box(mb, (0.0, -0.145, -0.5695), (0.94, 0.11, 0.045), "ceramic_white")
    finalize(mb, "RearWindow_Frame", room, location=(1.25, 7.10, 1.60))

    # Bath door frames
    mb = _new_mb()
    for y0, y1 in ((7.30, 7.94), (8.16, 8.80)):
        zc_j, hj = 1.003, 1.984
        for yy in (y0, y1):
            p_box(mb, (-0.555, yy, zc_j), (0.06, 0.035, hj), "wood")
        p_box(mb, (-0.555, (y0 + y1) / 2, 2.012), (0.06, y1 - y0 + 0.035, 0.034), "wood")
    finalize(mb, "BathDoor_Frames", room, location=(0, 0, 0))


# ---------------------------------------------------------------------------
# Doors (origins exactly on vertical hinge axes) -- layout kept from round 1
# ---------------------------------------------------------------------------
def build_doors():
    doors = COLLS["Doors"]

    # Front door: hinge at (-0.45, 0.015, 0), local +X along leaf
    mb = _new_mb()
    L = 0.86
    Hd = 2.065
    zb = 0.02
    zt = zb + Hd
    yth = 0.044
    wx0, wx1, wz0, wz1 = 0.26, 0.62, 1.26, 1.72
    p_box(mb, ((0.015 + wx0) / 2, 0, (zb + zt) / 2), (wx0 - 0.015, yth, Hd), "wood")
    p_box(mb, ((wx1 + L) / 2, 0, (zb + zt) / 2), (L - wx1, yth, Hd), "wood")
    p_box(mb, ((wx0 + wx1) / 2, 0, (zb + wz0) / 2), (wx1 - wx0, yth, wz0 - zb), "wood")
    p_box(mb, ((wx0 + wx1) / 2, 0, (wz1 + zt) / 2), (wx1 - wx0, yth, zt - wz1), "wood")
    fx, fz = 0.035, 0.035
    vc = (wz0 + wz1) / 2
    vh = wz1 - wz0 + 0.07
    p_box(mb, (wx0 - 0.006, 0, vc), (fx, 0.064, vh), "wood")
    p_box(mb, (wx1 + 0.006, 0, vc), (fx, 0.064, vh), "wood")
    hw = wx1 - wx0 - 0.023
    p_box(mb, ((wx0 + wx1) / 2, 0, wz0 - 0.006), (hw, 0.064, fz), "wood")
    p_box(mb, ((wx0 + wx1) / 2, 0, wz1 + 0.006), (hw, 0.064, fz), "wood")
    p_box(mb, ((wx0 + wx1) / 2, 0, (wz0 + wz1) / 2), (wx1 - wx0 + 0.04, 0.010, wz1 - wz0 + 0.04), "glass")
    p_box(mb, (0.44, yth / 2 + 0.003, 0.14), (0.78, 0.007, 0.16), "mirror_metal")
    p_cyl(mb, (0.80, yth / 2 - 0.002, 1.02), (0.80, yth / 2 + 0.022, 1.02), 0.026, 0.026, 10, "mirror_metal")
    p_box(mb, (0.755, yth / 2 + 0.034, 1.02), (0.13, 0.022, 0.022), "mirror_metal")
    p_cyl(mb, (0.80, -yth / 2 + 0.002, 1.02), (0.80, -yth / 2 - 0.018, 1.02), 0.024, 0.024, 10, "mirror_metal")
    for hz in (0.38, 1.04, 1.72):
        p_cyl(mb, (0.002, -0.029, hz - 0.045), (0.002, -0.029, hz + 0.045), 0.0105, 0.0105, 8, "mirror_metal")
    finalize(mb, "Door_Front", doors, location=(-0.45, 0.015, 0.0),
             rot=(0, 0, math.radians(74.0)), props={"pivot": "hinge_z"})

    # Balcony door: hinge at (0.45, 7.08, 0), local -X along leaf
    mb = _new_mb()
    Lx = 0.84
    zb, zt = 0.02, 2.12
    yth = 0.044
    wxL, wxR, wzB, wzT = -0.745, -0.125, 0.94, 1.90
    p_box(mb, (-Lx / 2 - 0.0075, 0, (wzT + zt) / 2), (Lx - 0.015, yth, zt - wzT), "wood")
    p_box(mb, (-Lx / 2 - 0.0075, 0, (zb + wzB) / 2), (Lx - 0.015, yth, wzB - zb), "wood")
    p_box(mb, ((-Lx + wxL) / 2, 0, (wzB + wzT) / 2), (wxL + Lx, yth, wzT - wzB), "wood")
    p_box(mb, ((-0.015 + wxR) / 2, 0, (wzB + wzT) / 2), (-0.015 - wxR, yth, wzT - wzB), "wood")
    vc = (wzB + wzT) / 2
    vh = wzT - wzB + 0.07
    p_box(mb, (wxL - 0.006, 0, vc), (0.035, 0.064, vh), "wood")
    p_box(mb, (wxR + 0.006, 0, vc), (0.035, 0.064, vh), "wood")
    hw = wxR - wxL - 0.023
    p_box(mb, ((wxL + wxR) / 2, 0, wzB - 0.006), (hw, 0.064, 0.035), "wood")
    p_box(mb, ((wxL + wxR) / 2, 0, wzT + 0.006), (hw, 0.064, 0.035), "wood")
    p_box(mb, ((wxL + wxR) / 2, 0, (wzB + wzT) / 2), (wxR - wxL + 0.04, 0.010, wzT - wzB + 0.04), "glass")
    p_box(mb, (-Lx / 2 - 0.005, yth / 2 + 0.002, 0.49), (Lx - 0.16, 0.008, 0.64), "wood")
    p_box(mb, (-Lx / 2 - 0.005, -yth / 2 - 0.002, 0.49), (Lx - 0.16, 0.008, 0.64), "wood")
    for sy in (-1.0, 1.0):
        p_cyl(mb, (-0.09, sy * (yth / 2 - 0.002), 1.02), (-0.09, sy * (yth / 2 + 0.022), 1.02), 0.025, 0.025, 10, "mirror_metal")
        p_box(mb, (-0.045, sy * (yth / 2 + 0.034), 1.02), (0.12, 0.022, 0.022), "mirror_metal")
    for hz in (0.35, 1.05, 1.82):
        p_cyl(mb, (0.002, -0.029, hz - 0.045), (0.002, -0.029, hz + 0.045), 0.0105, 0.0105, 8, "mirror_metal")
    finalize(mb, "Door_Balcony", doors, location=(0.45, 7.08, 0.0),
             rot=(0, 0, math.radians(82.0)), props={"pivot": "hinge_z"})

    # Bath doors: hinge at (-0.635, y_hinge, 0), local +Y along leaf
    for name, y_hinge, ang in (("Door_Bath_WC", 7.31, 55.0), ("Door_Bath_Shower", 8.17, 28.0)):
        mb = _new_mb()
        Wd, Hd = 0.61, 1.96
        zb = 0.03
        p_box(mb, (0.0, Wd / 2, zb + Hd / 2), (0.036, Wd, Hd), "wood", bevel=0.006)
        for sx in (-1.0, 1.0):
            p_box(mb, (sx * 0.020, Wd / 2, 1.30), (0.006, Wd - 0.16, 0.62), "wood")
            p_box(mb, (sx * 0.020, Wd / 2, 0.52), (0.006, Wd - 0.16, 0.56), "wood")
        for sx in (-1.0, 1.0):
            p_cyl(mb, (sx * 0.014, Wd - 0.07, 1.02), (sx * 0.040, Wd - 0.07, 1.02), 0.022, 0.022, 10, "mirror_metal")
            p_box(mb, (sx * 0.052, Wd - 0.105, 1.02), (0.020, 0.11, 0.020), "mirror_metal")
        for hz in (0.32, 1.02, 1.74):
            p_cyl(mb, (0.0, 0.004, hz - 0.04), (0.0, 0.004, hz + 0.04), 0.009, 0.009, 8, "mirror_metal")
        finalize(mb, name, doors, location=(-0.635, y_hinge, 0.0),
                 rot=(0, 0, math.radians(-ang)), props={"pivot": "hinge_z"})


# ---------------------------------------------------------------------------
# Bunk beds, bedding, soft quilts, plush toys, mosquito nets
# ---------------------------------------------------------------------------
BED_CENTER_X = 1.33
BED_SPECS = {
    "LF": dict(cx=-BED_CENTER_X, cy=2.16, side=+1, head=+1),
    "LR": dict(cx=-BED_CENTER_X, cy=4.26, side=+1, head=-1),
    "RF": dict(cx=BED_CENTER_X, cy=2.16, side=-1, head=+1),
    "RR": dict(cx=BED_CENTER_X, cy=4.26, side=-1, head=-1),
}
POST_X, POST_Y = 0.42, 1.00
POST_SIZE = 0.05
POST_H = 2.10
Z_BEAM_LOWER, Z_BEAM_UPPER = 0.307, 1.475     # beam centre z (height 0.08)
Z_BOARD_TOP_LOWER = 0.352
Z_MAT_TOP_LOWER = 0.472
Z_BOARD_TOP_UPPER = 1.535
Z_MAT_TOP_UPPER = 1.655
GUARD_TOP_Z = 1.93
CANOPY_TOP_Z = 3.08
CANOPY_BUNKS = {"LF", "LR", "RR"}        # upper bunks that carry a thin-tube canopy frame

# Bedding: mat base vs sheet base (4 each), spread or not, stack of folded quilts, pillow, plush
BEDDING_STYLE = {
    "LF_Lower": dict(mat=False, base="f:sheet_blue", spread=("f:floral", "s:4"),
                     stack=["f:cartoon_blue", "f:plaid_rb"], pillow=("flat", "s:2"), plush=None),
    "LF_Upper": dict(mat=True, base=None, spread=None,
                     stack=["f:plaid_rb", "f:gingham_green"], pillow=("flat", "s:11"), plush="bear"),
    "LR_Lower": dict(mat=True, base=None, spread=("f:plaid_rb", "s:4"),
                     stack=["f:cartoon_pink", "f:gingham_green"], pillow=("flat", "s:6"), plush="bunny"),
    "LR_Upper": dict(mat=False, base="f:sheet_blue", spread=None,
                     stack=["f:cartoon_pink", "f:plaid_rb"], pillow=("flat", "s:4"), plush=None),
    "RF_Lower": dict(mat=False, base="f:sheet_blue", spread=("f:plaid_rb", "s:4"),
                     stack=["f:cartoon_pink", "f:cartoon_blue"], pillow=("flat", "s:2"), plush="bunny_pink"),
    "RF_Upper": dict(mat=True, base=None, spread=None,
                     stack=["f:floral", "f:cartoon_blue"], pillow=("flat", "s:7"), plush="duck"),
    "RR_Lower": dict(mat=False, base="f:sheet_blue", spread=None,
                     stack=["f:floral", "f:plaid_rb"], pillow=("flat", "s:4"), plush=None),
    "RR_Upper": dict(mat=True, base=None, spread=None,
                     stack=["f:cartoon_blue", "f:plaid_rb"], pillow=("flat", "s:6"), plush="bear_lav"),
}
NET_DOWN_VISIBLE = {"RF_Lower", "RR_Lower"}


def _spec_kw(spec):
    """'f:floral' -> fabric region; 's:4' -> swatch cell."""
    kind, val = spec.split(":", 1)
    if kind == "f":
        return dict(mat="fabric", uv="fabric", fab=val)
    return dict(mat="swatch", uv="swatch", swatch=int(val))


def net_hook(bid, level):
    sp = BED_SPECS[bid]
    cx, cy, side, head = sp["cx"], sp["cy"], sp["side"], sp["head"]
    if level == "Lower":
        return Vector((cx + side * 0.455, cy + head * 1.045, 1.38))
    if bid in CANOPY_BUNKS:
        return Vector((cx + side * POST_X, cy + head * POST_Y, CANOPY_TOP_Z))
    return Vector((cx + side * POST_X, cy + head * POST_Y, 2.11))


def _make_plush(mb, kind):
    """Small rounded plush toy, origin at bottom centre; own generic animal design."""
    if kind == "bunny_pink":
        body_s, head_s, acc_s, ear_s = "s:6", "s:6", "s:4", "s:6"
    elif kind == "bunny":
        body_s, head_s, acc_s, ear_s = "s:6", "s:6", "s:4", "s:6"
    elif kind == "duck":
        body_s, head_s, acc_s, ear_s = "s:5", "s:5", "s:12", "s:5"
    elif kind == "bear_lav":
        body_s, head_s, acc_s, ear_s = "s:11", "s:11", "s:4", "s:11"
    else:
        body_s, head_s, acc_s, ear_s = "s:4", "s:4", "s:8", "s:4"
    bs, hs, acs, es = _spec_kw(body_s), _spec_kw(head_s), _spec_kw(acc_s), _spec_kw(ear_s)

    def soft(center, size, kw, rot=None, cuts=1, power=2.6, seed=0.0, wr=0.04):
        p_soft(mb, center, size, cuts=cuts, power=power, rot=rot, wrinkle=wr, wrinkle_seed=seed, **kw)

    # body (sitting)
    soft((0, 0, 0.085), (0.155, 0.135, 0.17), bs, seed=1.0)
    # belly patch
    soft((0, -0.055, 0.075), (0.095, 0.040, 0.105), acs, seed=2.0, wr=0.02)
    # head
    soft((0, -0.012, 0.205), (0.145, 0.13, 0.13), hs, seed=3.0)
    # snout / belly
    soft((0, -0.070, 0.188), (0.060, 0.040, 0.050), acs, seed=4.0, wr=0.02)
    # ears
    if "bunny" in kind:
        for sx in (-1, 1):
            soft((sx * 0.045, -0.008, 0.315), (0.046, 0.036, 0.155), es, rot=(0.10, sx * 0.16, 0), seed=5.0 + sx, wr=0.03)
    elif kind == "duck":
        pass
    else:
        for sx in (-1, 1):
            soft((sx * 0.072, -0.005, 0.268), (0.062, 0.036, 0.062), es, seed=5.0 + sx, wr=0.03)
    # arms / wings
    for sx in (-1, 1):
        soft((sx * 0.092, -0.030, 0.105), (0.050, 0.060, 0.090), bs, rot=(0, sx * -0.35, 0), seed=6.0 + sx, wr=0.04)
    # feet
    for sx in (-1, 1):
        soft((sx * 0.062, -0.078, 0.024), (0.070, 0.095, 0.048), hs if "duck" not in kind else acs, seed=7.0 + sx, wr=0.03)
    # eyes
    for sx in (-1, 1):
        p_box(mb, (sx * 0.040, -0.074, 0.222), (0.018, 0.010, 0.020), "swatch", swatch=15, uv="swatch")
    if kind == "duck":
        p_box(mb, (0.0, -0.105, 0.185), (0.050, 0.055, 0.022), "swatch", swatch=12, uv="swatch", bevel=0.006)
    if kind == "bunny_pink":
        # small bow on chest
        p_box(mb, (-0.025, -0.072, 0.120), (0.040, 0.016, 0.030), "swatch", swatch=2, uv="swatch", rot=(0, 0.3, 0))
        p_box(mb, (0.025, -0.072, 0.120), (0.040, 0.016, 0.030), "swatch", swatch=2, uv="swatch", rot=(0, -0.3, 0))


def build_bunks():
    furn = COLLS["Furniture"]
    bed = COLLS["Bedding"]
    props = COLLS["Props"]
    for bi, (bid, sp) in enumerate(BED_SPECS.items()):
        cx, cy, side, head = sp["cx"], sp["cy"], sp["side"], sp["head"]
        # ---------------- Bunk frame (local origin at bed centre floor) ----------------
        mb = _new_mb()
        # 4 square posts with flat caps
        for sx in (-1, 1):
            for sy in (-1, 1):
                px, py = sx * POST_X, sy * POST_Y
                p_box(mb, (px, py, POST_H / 2), (POST_SIZE, POST_SIZE, POST_H), "bunk_steel")
                p_box(mb, (px, py, POST_H + 0.004), (0.062, 0.062, 0.010), "bunk_steel")
        # big side beams (80 mm high) and end beams (70 mm high), butting between posts
        for sx in (-1, 1):
            for rz in (Z_BEAM_LOWER, Z_BEAM_UPPER):
                p_box(mb, (sx * POST_X, 0.0, rz), (0.030, 2 * POST_Y - POST_SIZE, 0.080), "bunk_steel")
        for sy in (-1, 1):
            for rz in (Z_BEAM_LOWER, Z_BEAM_UPPER):
                p_box(mb, (0.0, sy * POST_Y, rz), (2 * (POST_X - POST_SIZE / 2), 0.030, 0.070), "bunk_steel")
        # wooden bed boards between the beams
        p_box(mb, (0.0, 0.0, (0.330 + Z_BOARD_TOP_LOWER) / 2), (0.81, 1.97, Z_BOARD_TOP_LOWER - 0.330), "wood")
        p_box(mb, (0.0, 0.0, (1.515 + Z_BOARD_TOP_UPPER) / 2), (0.81, 1.97, Z_BOARD_TOP_UPPER - 1.515), "wood")

        # bolt dots + name tags on the aisle-side big beams
        bx = side * (POST_X + 0.015)
        for li, (rz, tag) in enumerate(((Z_BEAM_LOWER, f"nametag{(bi * 2) % 8}"), (Z_BEAM_UPPER, f"nametag{(bi * 2 + 1) % 8}"))):
            for k in range(6):
                yy = -0.78 + k * 0.20
                p_box(mb, (bx + side * 0.001, yy, rz), (0.002, 0.016, 0.016), "swatch", swatch=15, uv="swatch")
            p_box(mb, (bx + side * 0.001, 0.58, rz), (0.002, 0.13, 0.034), "signs", uv="sign", sign=tag,
                  sign_dir=(side, 0, 0))

        # straight ladder on the aisle-side long edge near the foot end, 4 flat treads
        ly = -head * 0.80
        lx = side * 0.45
        for sy in (-1, 1):
            p_box(mb, (lx, ly + sy * 0.15, 0.759), (0.030, 0.034, 1.518), "bunk_steel")
            # hook over the upper side beam
            p_box(mb, (side * 0.435, ly + sy * 0.15, 1.523), (0.095, 0.032, 0.020), "bunk_steel")
        for rz in (0.36, 0.73, 1.10, 1.47):
            p_box(mb, (lx, ly, rz), (0.085, 0.266, 0.022), "bunk_steel")

        # upper guardrail on the aisle side: round tube, large radius bends, 4 balusters, covers one section
        gx = side * POST_X
        ya, yb = sorted((-head * 0.50, head * 0.78))
        rb = 0.07
        R_t = 0.012
        p_cyl(mb, (gx, ya, 1.500), (gx, ya, 1.860), R_t, R_t, 8, "bunk_steel")
        p_cyl(mb, (gx, yb, 1.500), (gx, yb, 1.860), R_t, R_t, 8, "bunk_steel")
        p_cyl(mb, (gx, ya + rb, GUARD_TOP_Z), (gx, yb - rb, GUARD_TOP_Z), R_t, R_t, 8, "bunk_steel")
        for cyb, ths in ((ya + rb, (math.pi, math.pi / 2)), (yb - rb, (math.pi / 2, 0.0))):
            for k in range(3):
                t0 = ths[0] + (ths[1] - ths[0]) * k / 3.0
                t1 = ths[0] + (ths[1] - ths[0]) * (k + 1) / 3.0
                q0 = (gx, cyb + rb * math.cos(t0), 1.86 + rb * math.sin(t0))
                q1 = (gx, cyb + rb * math.cos(t1), 1.86 + rb * math.sin(t1))
                p_cyl(mb, q0, q1, R_t, R_t, 8, "bunk_steel")
        for k in range(1, 5):
            gy = ya + (yb - ya) * k / 5.0
            p_cyl(mb, (gx, gy, 1.505), (gx, gy, GUARD_TOP_Z), 0.009, 0.009, 8, "bunk_steel")

        # head & foot end guards on the upper bunk: top tube + 4 thin vertical rods each
        for sy in (-1, 1):
            ey = sy * POST_Y
            p_cyl(mb, (-0.435, ey, GUARD_TOP_Z), (0.435, ey, GUARD_TOP_Z), 0.012, 0.012, 8, "bunk_steel")
            for gx2 in (-0.27, -0.09, 0.09, 0.27):
                p_cyl(mb, (gx2, ey, 1.505), (gx2, ey, GUARD_TOP_Z), 0.009, 0.009, 8, "bunk_steel")

        # thin-tube canopy frame on some upper bunks (for mosquito nets), reaching near the ceiling
        if bid in CANOPY_BUNKS:
            hy = head * POST_Y
            for sx in (-1, 1):
                p_cyl(mb, (sx * POST_X, hy, 2.090), (sx * POST_X, hy, CANOPY_TOP_Z), 0.011, 0.011, 8, "bunk_steel")
                p_cyl(mb, (sx * POST_X, hy, CANOPY_TOP_Z), (sx * POST_X, hy - head * 0.98, CANOPY_TOP_Z), 0.011, 0.011, 8, "bunk_steel")
            p_cyl(mb, (-POST_X, hy, CANOPY_TOP_Z), (POST_X, hy, CANOPY_TOP_Z), 0.011, 0.011, 8, "bunk_steel")
            p_cyl(mb, (-POST_X, hy, 2.60), (POST_X, hy, 2.60), 0.011, 0.011, 8, "bunk_steel")

        finalize(mb, f"Bunk_{bid}", furn, location=(cx, cy, 0.0), props={"bunk": bid, "side": side})

        # ---------------- Mattress, sheet/mat, quilt, pillow, nets ----------------
        for level, zb_mat, ztop in (("Lower", Z_BOARD_TOP_LOWER, Z_MAT_TOP_LOWER),
                                    ("Upper", Z_BOARD_TOP_UPPER, Z_MAT_TOP_UPPER)):
            key = f"{bid}_{level}"
            style = BEDDING_STYLE[key]
            h = head
            seed = sum(ord(c) for c in key) * 0.37
            rngj = random.Random(sum(ord(c) for c in key))
            jx, jy, jr = rngj.uniform(-0.04, 0.04), rngj.uniform(-0.03, 0.03), rngj.uniform(-0.07, 0.07)
            zsurf = ztop + 0.012

            mb = _new_mb()
            p_box(mb, (0.0, 0.0, zb_mat + 0.06), (0.80, 1.92, 0.12), "swatch", swatch=3, bevel=0.018, uv="swatch")
            finalize(mb, f"Mattress_{key}", bed, location=(cx, cy, 0.0), props={"bed": key})

            # base layer: bamboo mat or patterned sheet, soft thin slab
            mb = _new_mb()
            base_spec = "f:mat" if style["mat"] else style["base"]
            bkw = _spec_kw(base_spec)
            p_soft(mb, (0.0, 0.0, ztop + 0.006), (0.80, 1.94, 0.016), cuts=2, power=8.0,
                   wrinkle=0.010, wrinkle_seed=seed, **bkw)
            finalize(mb, f"Sheet_{key}", bed, location=(cx, cy, 0.0), props={"bed": key})

            # pillow (soft)
            ptype, pspec = style["pillow"]
            pk = _spec_kw(pspec)
            mb = _new_mb()
            p_soft(mb, (jx, h * 0.80, zsurf + 0.050), (0.52, 0.33, 0.12), cuts=2, power=2.7,
                   rot=(0, 0, h * 0.03 + jr * 0.5), wrinkle=0.07, wrinkle_seed=seed + 1.0, **pk)
            finalize(mb, f"Pillow_{key}", bed, location=(cx, cy, 0.0), props={"bed": key})

            # quilt object: optional spread + turned-down band, plus folded stack at the head
            mb = _new_mb()
            if style["spread"] is not None:
                sp_spec, band_spec = style["spread"]
                sk, bk = _spec_kw(sp_spec), _spec_kw(band_spec)
                p_soft(mb, (jx * 0.5, -h * 0.30, zsurf + 0.040), (0.78, 1.10, 0.085), cuts=2, power=4.2,
                       rot=(0, 0, jr * 0.25), wrinkle=0.060, wrinkle_seed=seed + 2.0, **sk)
                p_soft(mb, (jx * 0.6, h * 0.165, zsurf + 0.050), (0.77, 0.26, 0.10), cuts=2, power=3.6,
                       rot=(0, 0, -jr * 0.3), wrinkle=0.060, wrinkle_seed=seed + 3.0, **bk)
            # folded stack at head (two different playful fabrics)
            s1 = _spec_kw(style["stack"][0])
            s2 = _spec_kw(style["stack"][1])
            p_soft(mb, (0.0, h * 0.58, zsurf + 0.070), (0.60, 0.40, 0.15), cuts=2, power=4.6,
                   rot=(0, 0, jr * 0.5), wrinkle=0.060, wrinkle_seed=seed + 4.0, **s1)
            p_soft(mb, (jx * 0.6 + 0.008, h * 0.59, zsurf + 0.176), (0.55, 0.36, 0.085), cuts=2, power=4.2,
                   rot=(0, 0, -jr * 0.6), wrinkle=0.065, wrinkle_seed=seed + 5.0, **s2)
            finalize(mb, f"Quilt_{key}", bed, location=(cx, cy, 0.0), props={"bed": key})

            # plush toy sitting on the folded stack
            if style["plush"]:
                mb = _new_mb()
                _make_plush(mb, style["plush"])
                finalize(mb, f"Prop_Plush_{key}", props,
                         location=(cx + 0.02, cy + h * 0.585, zsurf + 0.210), rot=(0, 0, jr * 0.8))

            # ---------------- Mosquito nets: paired Down / Up objects at the same pivot ----------------
            hw = net_hook(bid, level)
            hx, hy, hz = hw.x, hw.y, hw.z
            ztop_net = 1.36 if level == "Lower" else 2.08
            zb_net = zsurf + 0.012

            # ---- Down: semi-transparent gauze box with pleated side walls & sagging roof ----
            mb = _new_mb()
            X0, X1 = cx - 0.445 - hx, cx + 0.445 - hx
            Y0, Y1 = cy - 1.04 - hy, cy + 1.04 - hy
            Zb, Zt = zb_net - hz, ztop_net - hz
            nx, ny = max(X1 - X0, 1e-3), max(Y1 - Y0, 1e-3)

            def roof_fn(u, v):
                x = X0 + nx * u
                y = Y0 + ny * v
                z = Zt - 0.004 - 0.016 * math.sin(math.pi * u) * math.sin(math.pi * v)
                return (x, y, z)

            p_sheet(mb, roof_fn, 4, 4)

            def side_x(xc, outward, phase):
                def fn(u, v):
                    y = Y0 + ny * u
                    wob = (0.010 * v + 0.034 * v * math.sin(math.pi * 2 * 3 * u + phase)
                           + 0.012 * v * v * math.sin(math.pi * 2 * 5 * u + 1.3 * phase))
                    return (xc + outward * wob, y, Zt + (Zb - Zt) * v)
                return fn

            def side_y(yc, outward, phase):
                def fn(u, v):
                    x = X0 + nx * u
                    wob = (0.010 * v + 0.034 * v * math.sin(math.pi * 2 * 3 * u + phase)
                           + 0.012 * v * v * math.sin(math.pi * 2 * 5 * u + 1.3 * phase))
                    return (x, yc + outward * wob, Zt + (Zb - Zt) * v)
                return fn

            p_sheet(mb, side_x(X0, -1.0, 0.0), 8, 2)
            p_sheet(mb, side_x(X1, 1.0, 1.4), 8, 2)
            p_sheet(mb, side_y(Y0, -1.0, 2.6), 8, 2)
            p_sheet(mb, side_y(Y1, 1.0, 4.1), 8, 2)
            # top frame rods (light steel) ride on the roof perimeter
            rw = 0.016
            p_box(mb, ((X0 + X1) / 2, Y0, Zt + 0.006), (nx + 2 * rw, rw, rw), "bunk_steel")
            p_box(mb, ((X0 + X1) / 2, Y1, Zt + 0.006), (nx + 2 * rw, rw, rw), "bunk_steel")
            p_box(mb, (X0, (Y0 + Y1) / 2, Zt + 0.006), (rw, ny, rw), "bunk_steel")
            p_box(mb, (X1, (Y0 + Y1) / 2, Zt + 0.006), (rw, ny, rw), "bunk_steel")
            # tie ring at pivot + cord to the roof corner nearest the hook
            p_box(mb, (0.0, 0.0, 0.006), (0.030, 0.030, 0.030), "bunk_steel")
            p_cyl(mb, (side * 0.025, head * 0.04, Zt + 0.008), (0.0, 0.0, 0.006), 0.006, 0.006, 6, "bunk_steel")
            vis_down = key in NET_DOWN_VISIBLE
            obj = finalize(mb, f"Net_Down_{key}", bed, location=hw, props={"bed": key, "state": "down", "pivot": "hook"})
            obj.hide_render = not vis_down
            obj.hide_viewport = not vis_down

            # ---- Up: loose gauze draped over the canopy bar / post, or hung as one wavy panel ----
            mb = _new_mb()
            if level == "Upper" and bid in CANOPY_BUNKS:
                # draped loosely over the canopy top bar (bar runs along Y from the pivot toward bed centre)
                drop, span = 0.46, 0.56

                def drape(u, v, e):
                    s = 0.015 + span * u
                    yv = -head * s
                    ph = s * 9.0 + (0.0 if e > 0 else 1.7)
                    rv = v ** 1.35
                    xo = 0.018 + 0.058 * rv * (0.62 + 0.38 * math.sin(ph)) + 0.014 * v * math.sin(ph * 2.1 + v * 3.0)
                    zz = 0.011 - v * (drop + 0.07 * math.sin(ph * 1.3 + e))
                    return (e * xo, yv, zz)

                for e in (1.0, -1.0):
                    p_sheet(mb, lambda u, v, e=e: drape(u, v, e), 6, 3)
                # strip lying on the bar, joining both flanks
                def top_strip(u, v):
                    return (-0.020 + 0.040 * u, -head * (0.015 + span * u), 0.014 - 0.004 * math.sin(math.pi * u))
                p_sheet(mb, top_strip, 6, 1)
                p_box(mb, (0.0, 0.0, 0.004), (0.028, 0.028, 0.028), "bunk_steel")
            elif level == "Upper":
                # no canopy: gauze draped over the post top cap near the head corner
                drop, span = 0.42, 0.34

                def drape_post(u, v, e):
                    s = 0.02 + span * u
                    yv = -head * s
                    rv = v ** 1.25
                    xo = 0.030 + 0.042 * rv * (0.60 + 0.40 * math.sin(s * 12.0 + e * 1.2 + 0.5)) + 0.010 * rv * math.sin(s * 25.0 + v * 4.0)
                    zz = 0.006 - v * (drop + 0.06 * math.sin(s * 11.0 + e))
                    return (e * xo, yv, zz)

                for e in (1.0, -1.0):
                    p_sheet(mb, lambda u, v, e=e: drape_post(u, v, e), 5, 3)

                def cap_strip(u, v):
                    return (-0.033 + 0.066 * u, -head * (0.02 + span * v), 0.006 - 0.003 * math.sin(math.pi * v))
                p_sheet(mb, cap_strip, 3, 5)
                p_box(mb, (0.0, 0.0, 0.004), (0.030, 0.030, 0.030), "bunk_steel")
            else:
                # lower bunks: gathered gauze hanging down as one wavy panel from the hook
                drop = 0.50

                def hang(u, v):
                    yy = (u - 0.5) * (0.036 + 0.21 * v)
                    xo = side * (0.012 + 0.062 * v * (0.55 + 0.45 * math.sin((u - 0.5) * 9.0 + v * 4.0)))
                    zz = -0.012 - v * (drop + 0.045 * math.sin(u * 7.0 + 1.0))
                    return (xo, yy, zz)

                p_sheet(mb, hang, 5, 4)
                p_box(mb, (0.0, 0.0, 0.004), (0.026, 0.026, 0.026), "bunk_steel")
            obj = finalize(mb, f"Net_Up_{key}", bed, location=hw, props={"bed": key, "state": "up", "pivot": "hook"})
            obj.hide_render = vis_down
            obj.hide_viewport = vis_down


# ---------------------------------------------------------------------------
# Beige metal lockers: 4 double-door units stacked 2 high, 8 doors, 4 padlocks
# ---------------------------------------------------------------------------
def build_lockers():
    furn = COLLS["Furniture"]
    # solid beige shell with seam strips (footprint x[1.368,1.788], y[0.12,1.02], z[0,1.82])
    mb = _new_mb()
    p_box(mb, (1.578, 0.57, 0.91), (0.420, 0.90, 1.82), "locker_steel", bevel=0.008)
    # horizontal seam between stacked units and vertical seam between columns
    p_box(mb, (1.3665, 0.57, 0.907), (0.003, 0.90, 0.014), "swatch", swatch=15, uv="swatch")
    p_box(mb, (1.3665, 0.57, 0.450), (0.003, 0.012, 0.900), "swatch", swatch=15, uv="swatch")
    p_box(mb, (1.3665, 0.57, 1.364), (0.003, 0.012, 0.904), "swatch", swatch=15, uv="swatch")
    finalize(mb, "Locker_Body", furn, location=(0, 0, 0), props={"locker": True})

    # 4 units: u = col*2 + row  (col 0/1 along +Y, row 0 lower / 1 upper)
    unit_y0 = (0.130, 0.580)
    unit_z0 = (0.048, 0.940)
    door_angles = [0.0, 5.0, 0.0, 8.0, 0.0, 0.0, 3.0, 0.0]   # per door index 01..08
    for u in range(4):
        col, row = u // 2, u % 2
        y0, z0 = unit_y0[col], unit_z0[row]
        zc = z0 + 0.415
        # door A (label + padlock) hinged at y0+0.008, door B hinged at y0+0.222
        for part, hinge_y, is_a in ((0, y0 + 0.008, True), (1, y0 + 0.222, False)):
            idx = u * 2 + part
            mb = _new_mb()
            p_box(mb, (-0.008, 0.103, 0.0), (0.016, 0.206, 0.830), "locker_steel", bevel=0.004)
            # vertical recessed bar slot (dark) near the centre seam, upper-middle
            yh = 0.176 if is_a else 0.030
            p_box(mb, (-0.0172, yh, 0.090), (0.0025, 0.014, 0.080), "swatch", swatch=15, uv="swatch")
            # vent slits near the top
            for vz in (-0.320, -0.345, -0.370):
                p_box(mb, (-0.0172, 0.103, vz), (0.0025, 0.088, 0.006), "swatch", swatch=15, uv="swatch")
            if is_a:
                # red school name + 4-digit number on the upper-left of the left door
                p_box(mb, (-0.0178, 0.064, 0.338), (0.0025, 0.130, 0.066), "signs", uv="sign", sign=f"lk{u}",
                      sign_dir=(-1, 0, 0))
                # hasp plate on the free edge, brass padlock hanging at the centre seam, steel shackle
                p_box(mb, (-0.0175, 0.196, -0.060), (0.003, 0.030, 0.070), "mirror_metal")
                p_box(mb, (-0.032, 0.210, -0.125), (0.028, 0.050, 0.060), "swatch", swatch=5, uv="swatch", bevel=0.004)
                for sy in (-0.014, 0.014):
                    p_box(mb, (-0.032, 0.210 + sy, -0.080), (0.008, 0.008, 0.040), "mirror_metal")
                p_box(mb, (-0.032, 0.210, -0.058), (0.010, 0.034, 0.008), "mirror_metal")
            finalize(mb, f"Locker_Door_{idx + 1:02d}", furn, location=(1.360, hinge_y, zc),
                     rot=(0, 0, math.radians(door_angles[idx])), props={"pivot": "hinge_z", "locker_no": idx + 1})


# ---------------------------------------------------------------------------
# Balcony washstand / bathroom fixtures (kept from round 1, mats updated)
# ---------------------------------------------------------------------------
def build_washstand():
    furn = COLLS["Furniture"]
    mb = _new_mb()
    p_box(mb, (0.335, 8.67, 0.385), (0.05, 0.42, 0.77), "bath_tile")
    p_box(mb, (1.585, 8.67, 0.385), (0.05, 0.42, 0.77), "bath_tile")
    p_box(mb, (0.96, 8.67, 0.315), (1.20, 0.40, 0.03), "wood")
    p_box(mb, (0.96, 8.67, 0.795), (1.32, 0.46, 0.05), "ceramic_white", bevel=0.010)
    p_box(mb, (0.96, 8.88, 1.46), (1.32, 0.04, 1.28), "bath_tile")
    p_box(mb, (0.99, 8.84, 1.65), (0.86, 0.040, 0.74), "wood")
    p_box(mb, (0.99, 8.818, 1.65), (0.80, 0.012, 0.68), "mirror_metal")
    bx0, bx1, by0, by1 = 0.67, 1.23, 8.48, 8.80
    bz0, bz1 = 0.82, 0.955
    p_box(mb, ((bx0 + bx1) / 2, by0 + 0.0175, (bz0 + bz1) / 2), (bx1 - bx0, 0.035, bz1 - bz0), "ceramic_white")
    p_box(mb, ((bx0 + bx1) / 2, by1 - 0.0175, (bz0 + bz1) / 2), (bx1 - bx0, 0.035, bz1 - bz0), "ceramic_white")
    p_box(mb, (bx0 + 0.0175, (by0 + by1) / 2, (bz0 + bz1) / 2), (0.035, by1 - by0 - 0.07, bz1 - bz0), "ceramic_white")
    p_box(mb, (bx1 - 0.0175, (by0 + by1) / 2, (bz0 + bz1) / 2), (0.035, by1 - by0 - 0.07, bz1 - bz0), "ceramic_white")
    p_box(mb, ((bx0 + bx1) / 2, (by0 + by1) / 2, bz0 + 0.015), (bx1 - bx0 - 0.07, by1 - by0 - 0.07, 0.030), "ceramic_white")
    p_cyl(mb, (0.95, 8.64, 0.848), (0.95, 8.64, 0.853), 0.025, 0.025, 12, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (0.95, 8.84, 0.82), (0.95, 8.84, 1.075), 0.016, 0.016, 10, "mirror_metal")
    p_cyl(mb, (0.95, 8.84, 1.065), (0.95, 8.695, 1.025), 0.014, 0.014, 10, "mirror_metal")
    for hx in (0.865, 1.035):
        p_cyl(mb, (hx, 8.84, 0.82), (hx, 8.84, 0.865), 0.020, 0.020, 10, "mirror_metal")
        p_box(mb, (hx, 8.84, 0.875), (0.065, 0.016, 0.016), "mirror_metal")
    finalize(mb, "Washstand", furn, location=(0, 0, 0), props={"fixture": "washstand"})


def build_bath_fixtures():
    furn = COLLS["Furniture"]
    # Toilet, local origin at bowl floor centre, facing +X
    mb = _new_mb()
    p_cyl(mb, (0, 0, 0.0), (0, 0, 0.36), 0.15, 0.17, 12, "ceramic_white")
    p_cyl(mb, (0, 0, 0.35), (0, 0, 0.47), 0.195, 0.205, 12, "ceramic_white")
    p_box(mb, (0.02, 0, 0.492), (0.40, 0.36, 0.050), "ceramic_white", bevel=0.022)
    p_box(mb, (-0.235, 0, 0.68), (0.16, 0.42, 0.40), "ceramic_white", bevel=0.020)
    p_box(mb, (-0.235, 0, 0.90), (0.175, 0.44, 0.04), "ceramic_white")
    p_cyl(mb, (-0.235, 0.05, 0.92), (-0.235, 0.05, 0.935), 0.024, 0.024, 10, "mirror_metal")
    finalize(mb, "Toilet", furn, location=(-1.47, 7.56, 0.0), props={"fixture": "toilet"})

    # Shower set on back wall of shower room
    mb = _new_mb()
    p_cyl(mb, (-1.15, 8.875, 1.05), (-1.15, 8.875, 2.10), 0.012, 0.012, 8, "mirror_metal")
    p_cyl(mb, (-1.15, 8.875, 2.10), (-1.15, 8.67, 2.10), 0.012, 0.012, 8, "mirror_metal")
    p_cyl(mb, (-1.15, 8.695, 2.10), (-1.15, 8.635, 2.045), 0.050, 0.088, 12, "mirror_metal")
    p_cyl(mb, (-1.28, 8.86, 1.05), (-1.02, 8.86, 1.05), 0.022, 0.022, 10, "mirror_metal")
    for kx in (-1.245, -1.055):
        p_cyl(mb, (kx, 8.86, 1.05), (kx, 8.86, 1.105), 0.018, 0.018, 8, "mirror_metal")
    p_cyl(mb, (-1.25, 8.52, 0.0), (-1.25, 8.52, 0.008), 0.055, 0.055, 12, "swatch", swatch=15, uv="swatch")
    p_box(mb, (-1.665, 8.755, 1.295), (0.25, 0.29, 0.03), "swatch", swatch=4, uv="swatch")
    finalize(mb, "Shower_Unit", furn, location=(0, 0, 0), props={"fixture": "shower"})

    mb = _new_mb()
    p_cyl(mb, (-0.045, 0.0, 0.0), (-0.045, 0.0, 0.16), 0.036, 0.032, 10, "swatch", swatch=13, uv="swatch")
    p_cyl(mb, (-0.045, 0.0, 0.16), (-0.045, 0.0, 0.19), 0.020, 0.020, 8, "swatch", swatch=4, uv="swatch")
    p_cyl(mb, (0.045, 0.01, 0.0), (0.045, 0.01, 0.12), 0.030, 0.028, 10, "swatch", swatch=6, uv="swatch")
    p_cyl(mb, (0.045, 0.01, 0.12), (0.045, 0.01, 0.145), 0.016, 0.016, 8, "swatch", swatch=4, uv="swatch")
    finalize(mb, "Prop_Shampoo", COLLS["Props"], location=(-1.66, 8.74, 1.31))


# ---------------------------------------------------------------------------
# Other furniture: AC + conduit, tube lights, sockets (central fan, no table or stools)
# ---------------------------------------------------------------------------
def build_furniture():
    furn = COLLS["Furniture"]

    # ---- Wall AC unit near the door (right wall above lockers) + white conduit run ----
    mb = _new_mb()
    ax, ay, az = 1.70, 0.56, 2.72
    p_box(mb, (ax, ay, az), (0.20, 0.86, 0.28), "ceramic_white", bevel=0.025)
    p_box(mb, (1.5985, ay, az - 0.095), (0.003, 0.74, 0.034), "swatch", swatch=15, uv="swatch")
    p_box(mb, (1.596, ay, az + 0.070), (0.010, 0.78, 0.045), "ceramic_white", rot=(0, -0.35, 0))
    p_box(mb, (1.5985, ay + 0.30, az + 0.098), (0.003, 0.075, 0.020), "swatch", swatch=14, uv="swatch")
    # exposed white conduit: AC top -> ceiling -> front wall -> down near the door light switch
    pc = "ceramic_white"
    pr = 0.012
    p_cyl(mb, (1.70, 0.16, 2.86), (1.70, 0.16, 3.238), pr, pr, 8, pc)
    p_cyl(mb, (1.70, 0.16, 3.238), (1.70, 0.022, 3.238), pr, pr, 8, pc)
    p_cyl(mb, (1.70, 0.022, 3.238), (0.56, 0.022, 3.238), pr, pr, 8, pc)
    p_cyl(mb, (0.56, 0.022, 3.238), (0.56, 0.022, 2.24), pr, pr, 8, pc)
    p_box(mb, (0.56, 0.016, 2.215), (0.075, 0.032, 0.090), pc, bevel=0.006)
    p_box(mb, (0.56, 0.033, 2.215), (0.022, 0.006, 0.040), "swatch", swatch=14, uv="swatch")
    finalize(mb, "AC_Unit", furn, location=(0, 0, 0), props={"furniture": "ac"})

    # ---- Central fan (origin at ceiling mount) ----
    for name, fy, off in (("Fan_Center", 3.50, 0.48),):
        mb = _new_mb()
        p_cyl(mb, (0, 0, 0.0), (0, 0, -0.055), 0.075, 0.075, 12, "locker_steel")
        p_cyl(mb, (0, 0, -0.045), (0, 0, -0.395), 0.018, 0.018, 10, "locker_steel")
        p_cyl(mb, (0, 0, -0.485), (0, 0, -0.375), 0.130, 0.118, 14, "locker_steel")
        p_cyl(mb, (0, 0, -0.525), (0, 0, -0.475), 0.078, 0.078, 12, "bunk_steel")
        for k in range(3):
            ang = off + k * 2.0 * math.pi / 3.0
            p_box(mb, (0.39 * math.cos(ang), 0.39 * math.sin(ang), -0.475), (0.60, 0.125, 0.014),
                  "bunk_steel", rot=(0.18, 0.0, ang))
        finalize(mb, name, furn, location=(0.0, fy, 3.30), props={"furniture": "ceiling_fan"})

    # ---- Two ceiling tube lights (emissive tubes use dedicated material) ----
    for name, ly in (("Light_Tube_Front", 1.95), ("Light_Tube_Back", 5.05)):
        mb = _new_mb()
        p_box(mb, (0, 0, -0.0205), (0.14, 1.24, 0.045), "ceramic_white")
        for sy in (-1, 1):
            p_box(mb, (0, sy * 0.60, -0.052), (0.15, 0.03, 0.05), "locker_steel")
        for tx in (-0.038, 0.038):
            p_cyl(mb, (tx, -0.58, -0.068), (tx, 0.58, -0.068), 0.015, 0.015, 10, "emit_tube")
        finalize(mb, name, furn, location=(0.0, ly, 3.30), props={"fixture": "tube_light"})

    # ---- Wall sockets (two double sockets with switches) ----
    for name, wx, face, sy, sz in (("Socket_Left", -1.78, 1, 4.02, 1.20), ("Socket_Right", 1.78, -1, 1.09, 1.50)):
        mb = _new_mb()
        p_box(mb, (wx + face * 0.006, sy, sz), (0.012, 0.10, 0.085), "ceramic_white", bevel=0.004)
        for dy in (-0.028, 0.0, 0.028):
            p_box(mb, (wx + face * 0.0135, sy + dy, sz - 0.008), (0.003, 0.012, 0.012), "swatch", swatch=15, uv="swatch")
        p_box(mb, (wx + face * 0.0135, sy, sz + 0.027), (0.003, 0.030, 0.012), "swatch", swatch=14, uv="swatch")
        finalize(mb, name, furn, location=(0, 0, 0), props={"fixture": "socket"})


# ---------------------------------------------------------------------------
# Signs & paper items
# ---------------------------------------------------------------------------
def build_signs():
    props = COLLS["Props"]

    # Duty roster on left wall near door (faces +X), sits on the wall skin plane
    mb = _new_mb()
    p_box(mb, (-1.789, 0.34, 1.55), (0.006, 0.56, 0.372), "signs", uv="sign", sign="duty", sign_dir=(1, 0, 0))
    p_box(mb, (-1.781, 0.34, 1.742), (0.010, 0.018, 0.018), "mirror_metal")
    finalize(mb, "Sign_Duty", props, location=(0, 0, 0))

    # Inspection clipboard on front wall, right of door (faces +Y)
    mb = _new_mb()
    p_box(mb, (0.98, 0.012, 1.50), (0.46, 0.008, 0.38), "wood")
    p_box(mb, (0.98, 0.019, 1.50), (0.42, 0.006, 0.32), "signs", uv="sign", sign="inspect", sign_dir=(0, 1, 0))
    p_box(mb, (0.98, 0.027, 1.685), (0.11, 0.012, 0.032), "mirror_metal")
    finalize(mb, "Sign_Inspect", props, location=(0, 0, 0))

    # Schedule sheet on front wall left of door (faces +Y)
    mb = _new_mb()
    p_box(mb, (-0.95, 0.012, 1.56), (0.42, 0.008, 0.222), "signs", uv="sign", sign="schedule", sign_dir=(0, 1, 0))
    finalize(mb, "Sign_Schedule", props, location=(0, 0, 0))

    # Plates for WC / shower on balcony-facing wall (face +X)
    mb = _new_mb()
    p_box(mb, (-0.544, 7.62, 2.22), (0.012, 0.34, 0.292), "signs", uv="sign", sign="wc_plate", sign_dir=(1, 0, 0))
    p_box(mb, (-0.544, 8.48, 2.22), (0.012, 0.34, 0.292), "signs", uv="sign", sign="shower_plate", sign_dir=(1, 0, 0))
    finalize(mb, "Sign_Plates_Bath", props, location=(0, 0, 0))

    # Water-saving sticker on backsplash (faces -Y)
    mb = _new_mb()
    p_box(mb, (1.520, 8.856, 1.72), (0.20, 0.008, 0.172), "signs", uv="sign", sign="water_tip", sign_dir=(0, -1, 0))
    finalize(mb, "Sign_Water", props, location=(0, 0, 0))

    # Quiet-down plate on pillar between balcony door and rear window (faces -Y)
    mb = _new_mb()
    p_box(mb, (0.67, 6.994, 1.56), (0.22, 0.012, 0.19), "signs", uv="sign", sign="quiet_plate", sign_dir=(0, -1, 0))
    finalize(mb, "Sign_Quiet", props, location=(0, 0, 0))


# ---------------------------------------------------------------------------
# Small props (each independent object, <= 500 tris)
# ---------------------------------------------------------------------------
PAPER_KW = dict(mat="signs", uv="sign", sign="paper", sign_dir=(0, 0, 1))


def _add_book(mb, cx, cy, z0, w, d, h, cover_sw, rot_z):
    p_box(mb, (cx, cy, z0 + 0.0035), (w, d, 0.007), "swatch", swatch=cover_sw, rot=(0, 0, rot_z), uv="swatch")
    p_box(mb, (cx, cy, z0 + 0.006 + (h - 0.012) / 2), (w - 0.014, d - 0.012, h - 0.012), rot=(0, 0, rot_z), **PAPER_KW)
    p_box(mb, (cx, cy, z0 + h - 0.003), (w, d, 0.007), "swatch", swatch=cover_sw, rot=(0, 0, rot_z), uv="swatch")


def _add_slipper_pair(mb, sole_sw, strap_sw=4):
    for dx in (-0.068, 0.068):
        p_box(mb, (dx, 0.01, 0.011), (0.095, 0.25, 0.022), "swatch", swatch=sole_sw, bevel=0.008, uv="swatch")
        p_box(mb, (dx - 0.026, 0.068, 0.034), (0.018, 0.085, 0.024), "swatch", swatch=strap_sw, rot=(0, 0, 0.26), uv="swatch")
        p_box(mb, (dx + 0.026, 0.068, 0.034), (0.018, 0.085, 0.024), "swatch", swatch=strap_sw, rot=(0, 0, -0.26), uv="swatch")


def build_hanger(name, loc, rot_z, style="uniform"):
    mb = _new_mb()
    # wall hook stem (local +Y = out from wall) + loop + hanger frame
    p_cyl(mb, (0, 0, 0.02), (0, 0.105, 0.02), 0.012, 0.010, 8, "mirror_metal")
    p_torus(mb, (0, 0.085, 0.012), 0.030, 0.006, "mirror_metal", 10, 5, rot=(0, math.pi / 2, 0))
    p_cyl(mb, (0, 0.095, -0.005), (0, 0.095, -0.10), 0.009, 0.009, 6, "wood")
    p_box(mb, (0, 0.095, -0.24), (0.43, 0.018, 0.020), "wood")
    for sx in (-1, 1):
        ang = math.radians(33.7) * sx
        p_box(mb, (sx * 0.1125, 0.095, -0.17), (0.256, 0.014, 0.018), "wood", rot=(0, ang, 0))
    if style == "uniform":
        # school uniform: soft white short-sleeve shirt, navy collar, red/blue chest stripes, soft drape
        p_soft(mb, (0, 0.095, -0.47), (0.40, 0.078, 0.50), "swatch", cuts=2, power=2.7, swatch=4, uv="swatch",
               wrinkle=0.075, wrinkle_seed=1.3)
        for sx in (-1, 1):
            p_soft(mb, (sx * 0.236, 0.095, -0.345), (0.15, 0.062, 0.20), "swatch", cuts=1, power=2.6, swatch=4, uv="swatch",
                   rot=(0, math.radians(24.0) * sx, 0), wrinkle=0.06, wrinkle_seed=2.1 + sx)
        # navy collar band + two collar leaves
        p_box(mb, (0, 0.097, -0.230), (0.155, 0.060, 0.045), "swatch", swatch=1, uv="swatch", bevel=0.010)
        for sx in (-1, 1):
            p_box(mb, (sx * 0.048, 0.139, -0.286), (0.062, 0.012, 0.090), "swatch", swatch=1, uv="swatch",
                  rot=(0.24, 0, sx * -0.30))
        # red / blue chest stripes (proud of the soft white front)
        for sz, sw in ((-0.360, 8), (-0.389, 8), (-0.418, 13)):
            p_box(mb, (0, 0.134, sz), (0.30, 0.008, 0.020), "swatch", swatch=sw, uv="swatch")
    else:
        # navy zip jacket, soft body & sleeves, open collar
        p_soft(mb, (0, 0.095, -0.482), (0.41, 0.082, 0.51), "swatch", cuts=2, power=2.8, swatch=1, uv="swatch",
               wrinkle=0.075, wrinkle_seed=3.4)
        for sx in (-1, 1):
            p_soft(mb, (sx * 0.243, 0.095, -0.345), (0.16, 0.066, 0.26), "swatch", cuts=1, power=2.7, swatch=1, uv="swatch",
                   rot=(0, math.radians(18.0) * sx, 0), wrinkle=0.06, wrinkle_seed=4.2 + sx)
        p_box(mb, (0, 0.139, -0.475), (0.022, 0.008, 0.46), "swatch", swatch=15, uv="swatch")
        p_box(mb, (0, 0.097, -0.232), (0.15, 0.062, 0.040), "swatch", swatch=8, uv="swatch", bevel=0.010)
    finalize(mb, name, COLLS["Props"], location=loc, rot=(0, 0, rot_z), props={"furniture": "hanger_clothes"})


def _add_storage_box(mb, center, size, sw):
    sx, sy, sz = size
    p_box(mb, (center[0], center[1], center[2]), size, "swatch", swatch=sw, bevel=0.018, uv="swatch")
    p_box(mb, (center[0], center[1], center[2] + sz / 2 + 0.012), (sx + 0.02, sy + 0.02, 0.034), "swatch", swatch=4,
          bevel=0.012, uv="swatch")


def _add_shoe_pair(mb, upper_sw):
    for dx in (-0.068, 0.068):
        p_box(mb, (dx, 0.0, 0.011), (0.100, 0.255, 0.022), "swatch", swatch=4, bevel=0.008, uv="swatch")
        p_soft(mb, (dx, 0.012, 0.056), (0.096, 0.245, 0.074), "swatch", cuts=1, power=3.0, swatch=upper_sw, uv="swatch",
               wrinkle=0.03, wrinkle_seed=dx * 30)
        p_box(mb, (dx, -0.045, 0.090), (0.092, 0.060, 0.010), "swatch", swatch=15, uv="swatch")


def build_props():
    props = COLLS["Props"]
    bed = COLLS["Bedding"]
    furn = COLLS["Furniture"]

    # ---- Flashlight (local +X = beam direction), resting on RR lower bunk ----
    FL_LOC = Vector((1.12, 4.72, 0.536))
    FL_YAW = math.radians(-112.0)
    mb = _new_mb()
    p_cyl(mb, (-0.095, 0, 0), (0.020, 0, 0), 0.032, 0.032, 12, "swatch", swatch=12, uv="swatch")
    p_cyl(mb, (-0.078, 0, 0), (-0.060, 0, 0), 0.035, 0.035, 12, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (-0.042, 0, 0), (-0.024, 0, 0), 0.035, 0.035, 12, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (0.020, 0, 0), (0.085, 0, 0), 0.032, 0.050, 12, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (0.085, 0, 0), (0.095, 0, 0), 0.052, 0.052, 12, "mirror_metal")
    p_cyl(mb, (0.091, 0, 0), (0.097, 0, 0), 0.044, 0.044, 12, "emit_flashlight")
    p_cyl(mb, (-0.100, 0, 0), (-0.092, 0, 0), 0.030, 0.030, 12, "swatch", swatch=15, uv="swatch")
    p_box(mb, (-0.045, 0, -0.041), (0.050, 0.050, 0.018), "swatch", swatch=15, uv="swatch")
    finalize(mb, "Prop_Flashlight", props, location=FL_LOC, rot=(0, 0.10, FL_YAW))

    # ---- Electric kettle: stainless body + charcoal base/handle (no dotted cloth) ----
    mb = _new_mb()
    p_cyl(mb, (0, 0, 0.0), (0, 0, 0.028), 0.088, 0.088, 12, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (0, 0, 0.025), (0, 0, 0.205), 0.078, 0.068, 16, "mirror_metal")
    p_cyl(mb, (0, 0, 0.200), (0, 0, 0.222), 0.062, 0.058, 12, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (0, 0, 0.222), (0, 0, 0.248), 0.016, 0.016, 8, "swatch", swatch=12, uv="swatch")
    p_cyl(mb, (0.058, 0, 0.155), (0.125, 0, 0.215), 0.024, 0.016, 10, "mirror_metal")
    p_torus(mb, (-0.070, 0, 0.135), 0.055, 0.011, "swatch", 10, 5, rot=(math.pi / 2, 0, 0), uv="swatch", swatch=15)
    finalize(mb, "Prop_Kettle", props, location=(0.49, 8.68, 0.82))

    # ---- Lunchbox on washstand right side ----
    mb = _new_mb()
    p_box(mb, (0, 0, 0.030), (0.20, 0.14, 0.060), "swatch", swatch=13, bevel=0.018, uv="swatch")
    p_box(mb, (0, 0, 0.073), (0.205, 0.145, 0.022), "swatch", swatch=4, bevel=0.008, uv="swatch")
    for sx in (-1, 1):
        p_box(mb, (sx * 0.102, 0, 0.055), (0.008, 0.035, 0.050), "mirror_metal")
    p_box(mb, (0, 0, 0.105), (0.078, 0.014, 0.012), "swatch", swatch=5, uv="swatch")
    for sx in (-1, 1):
        p_box(mb, (sx * 0.045, 0, 0.093), (0.012, 0.014, 0.024), "swatch", swatch=5, uv="swatch")
    finalize(mb, "Prop_Lunchbox", props, location=(1.43, 8.68, 0.82))

    # ---- Book stack on top of the lockers (paper pages, not cloth) ----
    mb = _new_mb()
    _add_book(mb, 0.0, 0.0, 0.0, 0.19, 0.26, 0.042, 13, 0.10)
    _add_book(mb, 0.004, -0.004, 0.042, 0.18, 0.245, 0.036, 8, -0.12)
    _add_book(mb, -0.004, 0.003, 0.078, 0.17, 0.23, 0.032, 11, 0.06)
    finalize(mb, "Prop_BookStack", props, location=(1.60, 0.78, 1.82))

    # ---- Open book on RF lower bunk (on the spread quilt) ----
    mb = _new_mb()
    for sx in (-1, 1):
        p_box(mb, (sx * 0.093, 0, 0.003), (0.174, 0.25, 0.006), "swatch", swatch=1, uv="swatch")
        p_box(mb, (sx * 0.093, 0, 0.0125), (0.160, 0.235, 0.013), rot=None, **PAPER_KW)
    p_box(mb, (0, 0, 0.006), (0.012, 0.25, 0.012), "swatch", swatch=1, uv="swatch")
    finalize(mb, "Prop_BookOpen", props, location=(1.28, 1.62, 0.568), rot=(0, 0, 0.22))

    # ---- Textbooks on RR lower bunk (foot area) ----
    mb = _new_mb()
    _add_book(mb, 0.0, 0.0, 0.0, 0.18, 0.24, 0.038, 13, 0.10)
    _add_book(mb, 0.008, -0.006, 0.038, 0.17, 0.225, 0.034, 8, -0.08)
    finalize(mb, "Prop_Textbooks", props, location=(1.20, 4.98, 0.484))

    # ---- Snack bags on beds ----
    mb = _new_mb()
    p_box(mb, (0, 0, 0.042), (0.18, 0.25, 0.080), "swatch", swatch=8, bevel=0.030, uv="swatch")
    for sy in (-1, 1):
        p_box(mb, (0, sy * 0.128, 0.036), (0.19, 0.022, 0.012), "swatch", swatch=4, uv="swatch")
    p_box(mb, (0, 0.01, 0.084), (0.07, 0.09, 0.004), "swatch", swatch=5, uv="swatch")
    finalize(mb, "Prop_SnackBag_A", props, location=(1.48, 1.61, 1.666), rot=(0, 0, 0.35))

    mb = _new_mb()
    p_box(mb, (0, 0, 0.040), (0.16, 0.22, 0.075), "swatch", swatch=5, bevel=0.028, uv="swatch")
    for sy in (-1, 1):
        p_box(mb, (0, sy * 0.112, 0.034), (0.17, 0.022, 0.012), "swatch", swatch=12, uv="swatch")
    p_box(mb, (0, -0.01, 0.079), (0.06, 0.08, 0.004), "swatch", swatch=4, uv="swatch")
    finalize(mb, "Prop_SnackBag_B", props, location=(-1.20, 4.72, 0.567), rot=(0, 0, 0.50))

    # ---- Slippers (two pairs in the aisle near the beds) ----
    mb = _new_mb()
    _add_slipper_pair(mb, 13, 4)
    finalize(mb, "Prop_Slippers_A", props, location=(-0.95, 2.35, 0.0), rot=(0, 0, 0.20))
    mb = _new_mb()
    _add_slipper_pair(mb, 6, 4)
    finalize(mb, "Prop_Slippers_B", props, location=(0.72, 1.72, 0.0), rot=(0, 0, -0.25))

    # ---- Shoes under two lower bunks ----
    mb = _new_mb()
    _add_shoe_pair(mb, 13)
    finalize(mb, "Prop_Shoes_A", props, location=(-1.43, 5.02, 0.0), rot=(0, 0, 0.10))
    mb = _new_mb()
    _add_shoe_pair(mb, 15)
    finalize(mb, "Prop_Shoes_B", props, location=(1.43, 5.02, 0.0), rot=(0, 0, -0.12))

    # ---- Towel over a rung of the RF ladder (own terry fabric, not the old dotted swatch) ----
    mb = _new_mb()
    tk = _spec_kw("f:towel")
    p_soft(mb, (0.0, 0.0, 1.127), (0.126, 0.080, 0.030), cuts=1, power=3.2, wrinkle=0.05, wrinkle_seed=1.0, **tk)
    p_soft(mb, (-0.054, 0.0, 0.952), (0.022, 0.28, 0.35), cuts=1, power=3.2, wrinkle=0.07, wrinkle_seed=2.0, **tk)
    p_soft(mb, (0.054, 0.0, 1.005), (0.022, 0.28, 0.24), cuts=1, power=3.2, wrinkle=0.07, wrinkle_seed=3.0, **tk)
    finalize(mb, "Prop_Towel_Ladder", props, location=(0.88, 1.36, 0.0))

    # ---- Clothes on wall hangers: soft school uniform + navy jacket ----
    build_hanger("Prop_Hanger_Uniform", (-1.80, 0.88, 2.02), -math.pi / 2, style="uniform")
    build_hanger("Prop_Hanger_Jacket", (1.80, 6.20, 1.88), math.pi / 2, style="jacket")

    # ---- Cups on locker top ----
    for name, loc, sw in (("Prop_Cup_A", (1.57, 0.225, 1.82), 4), ("Prop_Cup_B", (1.61, 0.345, 1.82), 13)):
        mb = _new_mb()
        p_cyl(mb, (0, 0, 0.0), (0, 0, 0.088), 0.038, 0.042, 10, "swatch", swatch=sw, uv="swatch")
        p_torus(mb, (0, 0, 0.090), 0.040, 0.005, "mirror_metal", 8, 4)
        p_cyl(mb, (0, 0, 0.088), (0, 0, 0.0905), 0.034, 0.034, 10, "swatch", swatch=15, uv="swatch")
        p_torus(mb, (0.050, 0, 0.050), 0.028, 0.007, "swatch", 8, 4, rot=(math.pi / 2, 0, 0), uv="swatch", swatch=sw)
        finalize(mb, name, props, location=loc)

    # ---- Toothbrush cup + soap bottle on locker top ----
    mb = _new_mb()
    p_cyl(mb, (0, 0, 0.0), (0, 0, 0.11), 0.034, 0.038, 10, "swatch", swatch=14, uv="swatch")
    for dx, sw, lean in ((-0.012, 12, 0.15), (0.012, 13, -0.12)):
        p_cyl(mb, (dx, 0, 0.088), (dx + lean * 0.18, 0.012, 0.30), 0.006, 0.006, 6, "swatch", swatch=sw, uv="swatch")
        p_box(mb, (dx + lean * 0.195, 0.014, 0.312), (0.016, 0.012, 0.038), "swatch", swatch=4, uv="swatch")
    p_cyl(mb, (0.115, 0.02, 0.0), (0.115, 0.02, 0.13), 0.030, 0.028, 10, "swatch", swatch=6, uv="swatch")
    p_cyl(mb, (0.115, 0.02, 0.13), (0.115, 0.02, 0.175), 0.010, 0.010, 8, "mirror_metal")
    p_box(mb, (0.127, 0.02, 0.172), (0.040, 0.014, 0.012), "mirror_metal")
    finalize(mb, "Prop_Toiletry_Cup", props, location=(1.57, 0.50, 1.82))

    # ---- Balcony bucket & basin ----
    mb = _new_mb()
    p_cyl(mb, (0, 0, 0.0), (0, 0, 0.30), 0.115, 0.155, 14, "swatch", swatch=13, uv="swatch")
    p_cyl(mb, (0, 0, 0.285), (0, 0, 0.315), 0.162, 0.162, 14, "swatch", swatch=13, uv="swatch")
    p_cyl(mb, (0, 0, 0.300), (0, 0, 0.306), 0.142, 0.142, 14, "swatch", swatch=15, uv="swatch")
    p_cyl(mb, (-0.150, 0, 0.300), (-0.130, 0, 0.430), 0.0065, 0.0065, 6, "mirror_metal")
    p_cyl(mb, (0.130, 0, 0.430), (-0.130, 0, 0.430), 0.008, 0.008, 6, "mirror_metal")
    p_cyl(mb, (0.150, 0, 0.300), (0.130, 0, 0.430), 0.0065, 0.0065, 6, "mirror_metal")
    finalize(mb, "Prop_Bucket", props, location=(0.12, 8.60, 0.0))

    mb = _new_mb()
    p_cyl(mb, (0, 0, 0.0), (0, 0, 0.108), 0.130, 0.180, 14, "swatch", swatch=14, uv="swatch")
    p_cyl(mb, (0, 0, 0.100), (0, 0, 0.125), 0.188, 0.188, 14, "swatch", swatch=14, uv="swatch")
    p_cyl(mb, (0, 0, 0.112), (0, 0, 0.120), 0.160, 0.160, 14, "swatch", swatch=4, uv="swatch")
    finalize(mb, "Prop_Basin", props, location=(0.66, 8.66, 0.33))

    # ---- Folded clothes stacks on two upper bunks ----
    mb = _new_mb()
    p_box(mb, (0.0, 0.0, 0.025), (0.28, 0.22, 0.050), "swatch", swatch=2, rot=(0, 0, 0.08), bevel=0.014, uv="swatch")
    p_box(mb, (0.0, 0.004, 0.070), (0.26, 0.20, 0.040), "swatch", swatch=11, rot=(0, 0, -0.10), bevel=0.012, uv="swatch")
    finalize(mb, "Clothes_Folded_LR_Upper", bed, location=(-1.29, 4.88, 1.667))

    mb = _new_mb()
    p_box(mb, (0.0, 0.0, 0.025), (0.28, 0.22, 0.050), "swatch", swatch=12, rot=(0, 0, -0.07), bevel=0.014, uv="swatch")
    p_box(mb, (0.005, 0.0, 0.070), (0.26, 0.20, 0.040), "swatch", swatch=4, rot=(0, 0, 0.09), bevel=0.012, uv="swatch")
    finalize(mb, "Clothes_Folded_RR_Upper", bed, location=(1.38, 4.80, 1.667))

    # ---- Plastic storage boxes under the four lower bunks (blue / red / purple / orange) ----
    box_defs = []
    for bid, locs in (("LF", [(-0.12, -0.38), (-0.12, 0.22)]),
                      ("LR", [(-0.12, -0.38), (-0.12, 0.22)]),
                      ("RF", [(-0.12, -0.38), (-0.12, 0.22)]),
                      ("RR", [(-0.12, -0.38), (-0.12, 0.22)])):
        sp = BED_SPECS[bid]
        for (lx, ly) in locs:
            box_defs.append((sp["cx"] + lx, sp["cy"] + ly))
    cols = [13, 8, 11, 5, 13, 11, 5, 12]
    for i, ((bx, by), sw) in enumerate(zip(box_defs, cols)):
        mb = _new_mb()
        _add_storage_box(mb, (0.0, 0.0, 0.092), (0.34, 0.48, 0.184), sw)
        finalize(mb, f"Prop_StorageBox_{i + 1}", props, location=(bx, by, 0.0))

    # ---- Two standing suitcases at wall corners ----
    for name, loc, body_sw, rz in (("Prop_Suitcase_A", (-1.57, 0.32, 0.0), 10, 0.05),
                                   ("Prop_Suitcase_B", (-1.56, 6.66, 0.0), 13, 0.08)):
        mb = _new_mb()
        p_soft(mb, (0, 0, 0.355), (0.26, 0.44, 0.60), "swatch", cuts=2, power=5.0, swatch=body_sw, uv="swatch",
               wrinkle=0.035, wrinkle_seed=1.0)
        # front pocket seam strip + trims
        p_box(mb, (-0.131, 0.0, 0.33), (0.008, 0.32, 0.34), "swatch", swatch=15, uv="swatch", bevel=0.004)
        # wheels
        for wy in (-0.17, 0.17):
            p_cyl(mb, (-0.075, wy, 0.035), (0.075, wy, 0.035), 0.035, 0.035, 8, "swatch", swatch=15, uv="swatch")
        # telescopic handle + grip
        for hx in (-0.05, 0.05):
            p_cyl(mb, (hx, 0.16, 0.64), (hx, 0.16, 0.80), 0.008, 0.008, 6, "mirror_metal")
        p_box(mb, (0.0, 0.16, 0.805), (0.13, 0.022, 0.022), "swatch", swatch=15, uv="swatch")
        # side carry handle
        p_box(mb, (0.0, 0.225, 0.40), (0.12, 0.016, 0.022), "swatch", swatch=15, uv="swatch")
        finalize(mb, name, props, location=loc, rot=(0, 0, rz))


# ---------------------------------------------------------------------------
# Exterior seen through the front door: ground, step, opposite building, trees
# ---------------------------------------------------------------------------
def build_exterior():
    ext = COLLS["Exterior"]
    # exterior ground slab (top z = -0.004), touching the room floor at y = 0
    mb = _new_mb()
    p_box(mb, (0.0, -9.0, -0.054), (32.0, 18.0, 0.10), "swatch", swatch=10, uv="swatch")
    finalize(mb, "Ext_Ground", ext, location=(0, 0, 0), props={"exterior": True})

    # small entrance step under the front door
    mb = _new_mb()
    p_box(mb, (0.0, -0.56, -0.012), (1.40, 1.10, 0.060), "plinth")
    finalize(mb, "Ext_Step", ext, location=(0, 0, 0), props={"exterior": True})

    # opposite building (simple block with rows of dark windows)
    mb = _new_mb()
    bx, by, bz = -1.0, -11.0, 5.48
    p_box(mb, (bx, by, bz), (18.0, 4.0, 11.0), "wall_paint")
    # floor bands
    for fz in (2.9, 5.2, 7.5, 9.8):
        p_box(mb, (bx, -8.975, fz), (18.02, 0.06, 0.16), "plinth")
    for ci in range(6):
        xx = -8.6 + ci * 3.0
        for ri, wz in enumerate((1.8, 4.1, 6.4, 8.7)):
            p_box(mb, (xx, -8.965, wz), (1.10, 0.05, 1.30), "swatch", swatch=1, uv="swatch")
    finalize(mb, "Ext_Building", ext, location=(0, 0, 0), props={"exterior": True})

    # trees
    tree_defs = [(-5.2, -6.4, 3.8), (2.8, -5.6, 4.2), (-8.0, -6.8, 4.6), (6.2, -6.2, 4.0)]
    for i, (tx, ty, th) in enumerate(tree_defs):
        mb = _new_mb()
        p_cyl(mb, (tx, ty, -0.03), (tx + 0.06, ty, th * 0.62), 0.16, 0.11, 8, "wood")
        p_soft(mb, (tx, ty, th * 0.72), (th * 0.52, th * 0.50, th * 0.44), "swatch", cuts=1, power=1.8,
               swatch=7, uv="swatch", wrinkle=0.10, wrinkle_seed=i * 1.7)
        p_soft(mb, (tx + 0.28 * th, ty + 0.12, th * 0.92), (th * 0.36, th * 0.34, th * 0.32), "swatch", cuts=1, power=1.8,
               swatch=7, uv="swatch", wrinkle=0.10, wrinkle_seed=i * 2.3 + 0.7)
        finalize(mb, f"Ext_Tree_{i + 1}", ext, location=(0, 0, 0), props={"exterior": True})


# ---------------------------------------------------------------------------
# Collision proxies (simple boxes in dedicated collection, names col_*)
# ---------------------------------------------------------------------------
def build_colliders():
    col = COLLS["Collision"]
    boxes = {
        "col_floor_main": ((-1.8, 0.0, -0.06), (1.8, 7.0, 0.0)),
        "col_floor_balcony": ((-0.55, 7.2, -0.06), (1.8, 8.9, 0.0)),
        "col_wall_front_L": ((-2.0, -0.2, 0.0), (-0.45, 0.0, 3.3)),
        "col_wall_front_R": ((0.45, -0.2, 0.0), (2.0, 0.0, 3.3)),
        "col_wall_front_header": ((-0.45, -0.2, 2.12), (0.45, 0.0, 3.3)),
        "col_wall_left": ((-2.0, 0.0, 0.0), (-1.8, 7.0, 3.3)),
        "col_wall_right": ((1.8, 0.0, 0.0), (2.0, 7.0, 3.3)),
        "col_wall_rear_L": ((-2.0, 7.0, 0.0), (-0.45, 7.2, 3.3)),
        "col_wall_rear_above_door": ((-0.45, 7.0, 2.15), (0.45, 7.2, 3.3)),
        "col_wall_rear_mid": ((0.45, 7.0, 0.0), (0.85, 7.2, 3.3)),
        "col_wall_rear_below_win": ((0.85, 7.0, 0.0), (1.65, 7.2, 1.05)),
        "col_wall_rear_above_win": ((0.85, 7.0, 2.15), (1.65, 7.2, 3.3)),
        "col_wall_rear_R": ((1.65, 7.0, 0.0), (2.0, 7.2, 3.3)),
        "col_ceiling": ((-2.0, -0.2, 3.3), (2.0, 7.2, 3.38)),
        "col_bunk_LF": ((-1.78, 1.12, 0.0), (-0.83, 3.20, 2.16)),
        "col_bunk_LR": ((-1.78, 3.22, 0.0), (-0.83, 5.30, 2.16)),
        "col_bunk_RF": ((0.83, 1.12, 0.0), (1.78, 3.20, 2.16)),
        "col_bunk_RR": ((0.83, 3.22, 0.0), (1.78, 5.30, 2.16)),
        "col_locker": ((1.33, 0.10, 0.0), (1.80, 1.04, 1.84)),
        "col_balcony_parapet_back": ((-0.55, 8.9, 0.0), (1.8, 9.05, 1.19)),
        "col_balcony_parapet_right": ((1.8, 7.2, 0.0), (1.98, 9.05, 1.19)),
        "col_bath_block": ((-2.0, 7.2, 0.0), (-0.55, 9.05, 2.72)),
        "col_washstand": ((0.30, 8.44, 0.0), (1.62, 8.90, 0.96)),
        "col_threshold": ((-0.43, 6.97, 0.0), (0.43, 7.23, 0.03)),
    }
    for name, (a, b) in boxes.items():
        mb = _new_mb()
        c = [(a[i] + b[i]) * 0.5 for i in range(3)]
        s = [b[i] - a[i] for i in range(3)]
        p_box(mb, c, s, "plinth")
        obj = finalize(mb, name, col, location=(0, 0, 0), props={"collider": True})
        obj.display_type = "WIRE"
        obj.hide_render = True
    col.hide_render = True
    col.hide_viewport = True


# ---------------------------------------------------------------------------
# Distant LOD for looking in from outside the window (<= 800 tris, single mesh)
# ---------------------------------------------------------------------------
def build_lod():
    col = COLLS["LOD_Distant"]
    mb = _new_mb()
    p_box(mb, (0.0, 3.5, -0.04), (3.6, 7.0, 0.08), "floor_tile", uv="floor", uv_scale=1.0 / 3.0)
    p_box(mb, (-1.9, 3.5, 1.65), (0.2, 7.2, 3.3), "wall_paint")
    p_box(mb, (1.9, 3.5, 1.65), (0.2, 7.2, 3.3), "wall_paint")
    p_box(mb, (0.0, -0.1, 1.65), (4.0, 0.2, 3.3), "wall_paint")
    p_box(mb, (-1.225, 7.1, 1.65), (1.55, 0.2, 3.3), "wall_paint")
    p_box(mb, (1.825, 7.1, 1.65), (0.35, 0.2, 3.3), "wall_paint")
    p_box(mb, (0.60, 7.1, 2.725), (2.10, 0.2, 1.15), "wall_paint")
    p_box(mb, (0.0, 3.5, 3.36), (4.0, 7.4, 0.08), "wall_paint")
    p_box(mb, (0.625, 8.05, -0.04), (2.35, 1.7, 0.08), "wall_paint")
    # striped side walls hint (wallpaper is the photo-23 look)
    p_box(mb, (-1.797, 3.5, 1.33), (0.006, 6.9, 2.5), "wallpaper", uv="wallpaper", uv_scale=1.0 / 1.2)
    p_box(mb, (1.797, 3.5, 1.33), (0.006, 6.9, 2.5), "wallpaper", uv="wallpaper", uv_scale=1.0 / 1.2)
    bunk_cols = {"LF": "f:floral", "LR": "f:plaid_rb", "RF": "f:cartoon_pink", "RR": "f:cartoon_blue"}
    for bid, sp in BED_SPECS.items():
        cx, cy = sp["cx"], sp["cy"]
        kw = _spec_kw(bunk_cols[bid])
        p_box(mb, (cx, cy, 0.42), (0.82, 1.98, 0.22), "swatch", swatch=3, uv="swatch")
        p_box(mb, (cx, cy, 1.59), (0.82, 1.98, 0.22), **kw)
        for sx in (-1, 1):
            p_box(mb, (cx + sx * 0.42, cy, 1.10), (0.06, 0.06, 2.20), "bunk_steel")
    # lockers
    p_box(mb, (1.578, 0.57, 0.91), (0.42, 0.90, 1.82), "locker_steel")
    # two tube light bars
    for ly in (1.95, 5.05):
        p_box(mb, (0.0, ly, 3.24), (0.14, 1.10, 0.06), "emit_tube")
    finalize(mb, "LOD_WindowView", col, location=(0, 0, 0), props={"lod": True})
    col.hide_render = True
    col.hide_viewport = True


# ---------------------------------------------------------------------------
# Save / export
# ---------------------------------------------------------------------------
def _apply_wall_skin(stripes_on, set_render=True, set_viewport=True):
    for n in WALL_SKIN_STRIPES:
        o = bpy.data.objects[n]
        if set_render:
            o.hide_render = not stripes_on
        if set_viewport:
            o.hide_viewport = not stripes_on
    for n in WALL_SKIN_DECAL:
        o = bpy.data.objects[n]
        if set_render:
            o.hide_render = stripes_on
        if set_viewport:
            o.hide_viewport = stripes_on


def save_and_export():
    # make sure image files are packed in the blend
    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file:
            try:
                img.pack()
            except Exception:
                pass
    blend_path = os.path.join(OUT_DIR, "dorm2.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("[SAVED]", blend_path)

    def select_collections(names, unhide=False):
        bpy.ops.object.select_all(action="DESELECT")
        sel = []
        for cn in names:
            c = COLLS[cn]
            if unhide:
                c.hide_viewport = False
                c.hide_render = False
            for o in c.objects:
                if o.name.startswith(("Net_", "Wall")) and o.hide_render:
                    continue
                if o.type == "MESH":
                    if unhide:
                        o.hide_viewport = False
                        o.hide_render = False
                    try:
                        o.select_set(True)
                        sel.append(o)
                    except Exception:
                        pass
        if sel:
            bpy.context.view_layer.objects.active = sel[0]
        return sel

    # Main GLB uses only the visible state of each mosquito net and wall finish.
    select_collections(MAIN_EXPORT_COLLS, unhide=True)
    glb_path = os.path.join(OUT_DIR, "dorm2.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", use_selection=True, export_apply=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_yup=True, export_cameras=False, export_lights=False,
    )
    print("[EXPORTED]", glb_path, os.path.getsize(glb_path), "bytes")

    # LOD GLB
    select_collections(("LOD_Distant",), unhide=True)
    p = os.path.join(OUT_DIR, "dorm2_lod.glb")
    bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", use_selection=True, export_apply=True,
                              export_texcoords=True, export_normals=True, export_materials="EXPORT",
                              export_yup=True, export_cameras=False, export_lights=False)
    print("[EXPORTED]", p, os.path.getsize(p), "bytes")

    # Collision GLB
    select_collections(("Collision",), unhide=True)
    p = os.path.join(OUT_DIR, "dorm2_colliders.glb")
    bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", use_selection=True, export_apply=True,
                              export_texcoords=True, export_normals=True, export_materials="EXPORT",
                              export_yup=True, export_cameras=False, export_lights=False)
    print("[EXPORTED]", p, os.path.getsize(p), "bytes")

    # restore hidden collections, net states and default wall skin (white walls + decals)
    COLLS["Collision"].hide_viewport = True
    COLLS["Collision"].hide_render = True
    COLLS["LOD_Distant"].hide_viewport = True
    COLLS["LOD_Distant"].hide_render = True
    _apply_wall_skin(False)
    for bid in BED_SPECS:
        for level in ("Lower", "Upper"):
            key = f"{bid}_{level}"
            vis_down = key in NET_DOWN_VISIBLE
            bpy.data.objects[f"Net_Down_{key}"].hide_render = not vis_down
            bpy.data.objects[f"Net_Down_{key}"].hide_viewport = not vis_down
            bpy.data.objects[f"Net_Up_{key}"].hide_render = vis_down
            bpy.data.objects[f"Net_Up_{key}"].hide_viewport = vis_down
    bpy.ops.object.select_all(action="DESELECT")


# ---------------------------------------------------------------------------
# Render rig (in-memory only; not saved to dorm2.blend)
# ---------------------------------------------------------------------------
RIG = {}


def _set_bsdf_emission(mat_key, strength):
    mat = MATERIALS[mat_key]
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Emission Strength"].default_value = strength
            break


def _point_light_data(name, loc, target, energy, color, size_deg=None, blend=0.4, radius=0.05, spot=False):
    ld = bpy.data.lights.new(name, "SPOT" if spot else "POINT")
    ld.energy = energy
    ld.color = color
    if spot:
        ld.spot_size = math.radians(size_deg or 45.0)
        ld.spot_blend = blend
        ld.shadow_soft_size = radius
    else:
        ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    if target is not None:
        d = (Vector(target) - Vector(loc)).normalized()
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def build_render_rig():
    scene = bpy.context.scene
    rig_col = bpy.data.collections.new("Render_Rig")
    scene.collection.children.link(rig_col)

    # World: plain pale sky colour (no horizon line)
    world = bpy.data.worlds.new("RenderWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55
    bg.inputs["Color"].default_value = (0.78, 0.86, 0.96, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    RIG["world_bg"] = bg

    # Sun
    sd = bpy.data.lights.new("LGT_Sun", "SUN")
    sd.energy = 3.8
    sd.angle = math.radians(1.8)
    sd.color = (1.0, 0.90, 0.76)
    so = bpy.data.objects.new("LGT_Sun", sd)
    rig_col.objects.link(so)
    sun_src = Vector((4.2, 13.2, 10.6))
    sun_tgt = Vector((-0.4, 3.4, 0.2))
    so.rotation_euler = (sun_tgt - sun_src).normalized().to_track_quat("-Z", "Y").to_euler()
    so.location = sun_src
    RIG["sun"] = so

    # Interior soft area fills (pointing down)
    areas = []
    for i, (yy, pwr) in enumerate(((2.15, 65.0), (4.85, 65.0))):
        ad = bpy.data.lights.new(f"LGT_Area_{i}", "AREA")
        ad.shape = "RECTANGLE"
        ad.size = 2.4
        ad.size_y = 2.4
        ad.energy = pwr
        ad.color = (1.0, 0.96, 0.90)
        ao = bpy.data.objects.new(f"LGT_Area_{i}", ad)
        rig_col.objects.link(ao)
        ao.location = Vector((0.0, yy, 3.10))
        ao.rotation_euler = (0.0, 0.0, 0.0)
        areas.append(ao)
    RIG["areas"] = areas

    # Flashlight spot along the flashlight's local +X
    fl = bpy.data.objects["Prop_Flashlight"]
    fl_mw = Matrix.Translation(fl.location) @ fl.rotation_euler.to_matrix().to_4x4()
    lens_w = fl_mw @ Vector((0.100, 0.0, 0.0))
    dir_w = (fl_mw.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    tgt = lens_w + dir_w * 2.6
    spot = _point_light_data("LGT_Spot_Flash", lens_w + dir_w * 0.02, tgt, 0.0, (1.0, 0.74, 0.42),
                             size_deg=50.0, blend=0.45, radius=0.035, spot=True)
    rig_col.objects.link(spot)
    spot.data.use_shadow = True
    RIG["spot"] = spot
    point = _point_light_data("LGT_Point_Flash", lens_w + dir_w * 0.08, None, 0.0, (1.0, 0.72, 0.40), radius=0.05)
    rig_col.objects.link(point)
    RIG["point"] = point
    RIG["flash_lens_w"] = lens_w
    RIG["flash_dir_w"] = dir_w

    # Render-only ground plane (only visible far from Ext_Ground)
    bm = bmesh.new()
    s = 70.0
    vs = [bm.verts.new((-s, -s, 0)), bm.verts.new((s, -s, 0)), bm.verts.new((s, s, 0)), bm.verts.new((-s, s, 0))]
    bm.faces.new(vs)
    mesh = bpy.data.meshes.new("Rig_Ground_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    go = bpy.data.objects.new("Rig_Ground", mesh)
    rig_col.objects.link(go)
    go.location = (0.0, 4.0, -0.02)
    gm = bpy.data.materials.new("Rig_Ground_Mat")
    gm.use_nodes = True
    gb = gm.node_tree.nodes.get("Principled BSDF")
    gb.inputs["Base Color"].default_value = (0.42, 0.44, 0.40, 1.0)
    gb.inputs["Roughness"].default_value = 0.9
    go.data.materials.append(gm)
    RIG["ground"] = go

    # Cameras
    def cam(name, loc, target, lens=24.0, ortho=False, ortho_scale=10.0, rot=None):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.03
        cd.clip_end = 200.0
        if ortho:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho_scale
        co = bpy.data.objects.new(name, cd)
        rig_col.objects.link(co)
        co.location = Vector(loc)
        if rot is not None:
            co.rotation_euler = Euler(rot, "XYZ")
        else:
            co.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
        return co

    RIG["cam_photo23"] = cam("Cam_Photo23", (0.12, 0.42, 1.55), (-0.72, 3.85, 1.32), lens=17.0)
    RIG["cam_photo24"] = cam("Cam_Photo24", (-0.82, 0.40, 1.52), (1.55, 2.15, 1.30), lens=18.5)
    RIG["cam_door"] = cam("Cam_DoorPano", (0.05, 0.28, 1.58), (0.0, 4.2, 1.97), lens=15.5)
    RIG["cam_night"] = cam("Cam_Night", (-0.30, 1.55, 1.45), (0.95, 4.55, 0.82), lens=24.0)
    RIG["cam_top"] = cam("Cam_Top", (0.0, 4.52, 20.0), None, ortho=True, ortho_scale=10.6, rot=(0.0, 0.0, math.radians(90.0)))
    RIG["rig_col"] = rig_col


def setup_render_engine():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs=bpy.context.preferences.addons['cycles'].preferences
    scene.cycles.device='CPU'
    scene.cycles.samples = 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 4.0
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.use_persistent_data = True
    scene.render.resolution_x = 800 if QUICK else 1600
    scene.render.resolution_y = 450 if QUICK else 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.40


def _configure_lights(mode):
    scene = bpy.context.scene
    bg = RIG["world_bg"]
    sun = RIG["sun"]
    areas = RIG["areas"]
    spot = RIG["spot"]
    point = RIG["point"]
    if mode == "day":
        bg.inputs["Strength"].default_value = 0.60
        bg.inputs["Color"].default_value = (0.80, 0.87, 0.96, 1.0)
        sun.hide_render = False
        sun.data.energy = 3.8
        for a in areas:
            a.hide_render = False
            a.data.energy = 66.0
        spot.hide_render = True
        point.hide_render = True
        point.data.energy = 0.0
        _set_bsdf_emission("emit_tube", 3.2)
        _set_bsdf_emission("emit_flashlight", 1.2)
        scene.view_settings.exposure = 0.42
    elif mode == "night":
        bg.inputs["Strength"].default_value = 0.030
        bg.inputs["Color"].default_value = (0.035, 0.045, 0.085, 1.0)
        sun.hide_render = True
        for a in areas:
            a.hide_render = True
        spot.hide_render = False
        spot.data.energy = 900.0
        spot.data.spot_size = math.radians(54.0)
        point.hide_render = False
        point.data.energy = 6.0
        _set_bsdf_emission("emit_tube", 0.015)
        _set_bsdf_emission("emit_flashlight", 24.0)
        scene.view_settings.exposure = 1.15
    elif mode == "top":
        bg.inputs["Strength"].default_value = 0.75
        bg.inputs["Color"].default_value = (0.80, 0.87, 0.95, 1.0)
        sun.hide_render = False
        sun.data.energy = 3.2
        for a in areas:
            a.hide_render = True
        spot.hide_render = True
        point.hide_render = True
        _set_bsdf_emission("emit_tube", 1.2)
        _set_bsdf_emission("emit_flashlight", 0.2)
        scene.view_settings.exposure = 0.32


def render_all():
    setup_render_engine()
    build_render_rig()
    out_dir = PREVIEW_DIR if QUICK else OUT_DIR
    prefix = "q_" if QUICK else ""
    scene = bpy.context.scene

    def do_shot(fname, cam, mode, skin):
        _apply_wall_skin(skin == "stripes")
        _configure_lights(mode)
        scene.camera = cam
        scene.cycles.samples = (14 if QUICK else 28) if mode != "night" else (22 if QUICK else 48)
        scene.render.filepath = os.path.join(out_dir, prefix + fname)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[RENDERED] {fname} in {time.time() - t0:.1f}s -> {scene.render.filepath}")

    # 1. Photo 23 angle: striped-wallpaper room, bunks along the left wall, balcony light at far right
    do_shot("dorm2_render_photo23.png", RIG["cam_photo23"], "day", "stripes")
    # 2. Photo 24 angle: white wall with silhouette decals, bunks + beige lockers on the right wall
    do_shot("dorm2_render_photo24.png", RIG["cam_photo24"], "day", "white")
    # 3. Entrance panorama from the doorway (striped variant)
    do_shot("dorm2_render_door_pano.png", RIG["cam_door"], "day", "stripes")
    # 4. Night, flashlight only (white wall variant)
    do_shot("dorm2_render_night_flashlight.png", RIG["cam_night"], "night", "white")
    # 5. Top-down cutaway: ceiling + ceiling-hung fixtures hidden (striped variant)
    hide_names = ("Fan_Center", "Ceiling", "Light_Tube_Front", "Light_Tube_Back")
    for n in hide_names:
        bpy.data.objects[n].hide_render = True
    do_shot("dorm2_render_top_cutaway.png", RIG["cam_top"], "top", "stripes")
    for n in hide_names:
        bpy.data.objects[n].hide_render = False
    _apply_wall_skin(False)


def print_stats():
    total = 0
    print("=== OBJECT TRIANGLE COUNTS ===")
    for cn in MAIN_EXPORT_COLLS:
        c = COLLS[cn]
        sub = 0
        for o in c.objects:
            if o.type != "MESH":
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            n = len(bm.faces)
            bm.free()
            sub += n
            total += n
        print(f"  {cn}: {sub}")
    for cn in ("Collision", "LOD_Distant"):
        c = COLLS[cn]
        sub = 0
        for o in c.objects:
            if o.type != "MESH":
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            sub += len(bm.faces)
            bm.free()
        print(f"  {cn}: {sub}")
    print(f"  MAIN TOTAL: {total} tris (limit 32000)")
    print(f"  Materials: {len(bpy.data.materials)}, Textures: {len([i for i in bpy.data.images if i.source == 'FILE'])}")


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    build_materials()
    make_collections()
    build_room_shell()
    build_doors()
    build_bunks()
    build_lockers()
    build_washstand()
    build_bath_fixtures()
    build_furniture()
    build_signs()
    build_props()
    build_exterior()
    build_colliders()
    build_lod()
    print("[BUILT] %.1fs" % (time.time() - t0))
    print_stats()
    save_and_export()
    if DO_RENDER:
        render_all()
    print("[DONE] %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
