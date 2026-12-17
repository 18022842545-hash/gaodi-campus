"""
Automated Geometry, LOD, Texture, Alpha-Cutout, Grounding & Outward-Normal Validator
for Maoming No.1 High School Campus Plants.

Run via Blender:
  blender --background --factory-startup -t 2 plants.blend --python check_plants.py
Optional self-verification that deliberate sabotage genuinely triggers failures:
  blender --background --factory-startup -t 2 plants.blend --python check_plants.py -- --sabotage-test

Exits with code 0 ONLY if every check passes; exits with code 1 on any failure.
"""

import json
import math
import os
import struct
import sys
from collections import deque
import bpy
import bmesh
from mathutils import Vector

TOL_Z0 = 0.010  # 1.0 cm grounding tolerance

FOLIAGE_MAT_NAMES = {
    "Mat_Plant_Foliage_Cutout",
    "Mat_Plant_Foliage_Glossy",
    "Mat_Plant_Impostor_Cutout",
}

# (asset_name, max_tris_lod0, normal_check_mode)
# normal_check_mode: "sphere" | "up_out" | "solid_only"
ASSETS_SPEC = [
    ("Plant_Palm_Tall",              2500, "sphere"),
    ("Plant_Palm_Mid",               2500, "sphere"),
    ("Plant_Broadleaf_Round",        2500, "sphere"),
    ("Plant_Broadleaf_Tall",         2500, "sphere"),
    ("Plant_Broadleaf_WhiteTrunk",   1500, "sphere"),
    ("Plant_Sapling_Staked",         1500, "sphere"),
    ("Plant_Flowering_Phoenix",      2500, "sphere"),
    ("Plant_Flowering_Purple",       1500, "sphere"),
    ("Plant_Shrub_YellowGreen_S",     500, "sphere"),
    ("Plant_Shrub_YellowGreen_L",     500, "sphere"),
    ("Plant_Shrub_DarkGreen_S",       500, "sphere"),
    ("Plant_Shrub_DarkGreen_L",       500, "sphere"),
    ("Plant_Hedge_DarkGreen_1m",      250, "up_out"),
    ("Plant_Hedge_DarkGreen_Corner",  250, "up_out"),
    ("Plant_Hedge_YellowGreen_1m",    250, "up_out"),
    ("Plant_Hedge_YellowGreen_Corner",250, "up_out"),
    ("Plant_Groundcover_1m",          250, "up_out"),
    ("Plant_Flowerbed_1m",            250, "up_out"),
    ("Plant_WaterLily_Leaves",        300, "up_out"),
    ("Plant_WaterLily_Flower",        300, "up_out"),
    ("Plant_Lakeside_Reeds",          500, "up_out"),
    ("Plant_LakeRock_A",              400, "solid_only"),
    ("Plant_LakeRock_B",              400, "solid_only"),
    ("Plant_LakeRock_C",              400, "solid_only"),
]

BIG_TREES_LOD2 = [
    "Plant_Palm_Tall",
    "Plant_Palm_Mid",
    "Plant_Broadleaf_Round",
    "Plant_Broadleaf_Tall",
    "Plant_Broadleaf_WhiteTrunk",
    "Plant_Flowering_Phoenix",
]


class Checker:
    def __init__(self, quiet: bool = False):
        self.passes = 0
        self.fails = []
        self.quiet = quiet

    def check(self, ok: bool, label: str, detail: str):
        status = "PASS" if ok else "FAIL"
        line = f"[{status}] {label}: {detail}"
        if not self.quiet or not ok:
            print(line)
        if ok:
            self.passes += 1
        else:
            self.fails.append(line)


def tri_count(obj) -> int:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    n = len(bm.faces)
    bm.free()
    return n


def check_glb_chunk(checker: Checker, glb_path: str):
    if not (os.path.isfile(glb_path) and os.path.getsize(glb_path) > 1024):
        checker.check(False, "GLB Deliverable", f"missing or tiny: {glb_path}")
        return
    size = os.path.getsize(glb_path)
    checker.check(True, "GLB Deliverable", f"path={glb_path}, size={size} bytes")

    with open(glb_path, "rb") as f:
        header = f.read(12)
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF":
            checker.check(False, "GLB Header", f"invalid magic={magic}")
            return
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        json_bytes = f.read(chunk_len)
        gltf = json.loads(json_bytes.decode("utf-8"))

    imgs = gltf.get("images", [])
    mats = gltf.get("materials", [])
    blend_mats = [m.get("name") for m in mats if m.get("alphaMode") == "BLEND"]
    mask_mats = [m.get("name") for m in mats if m.get("alphaMode") == "MASK"]

    checker.check(len(imgs) <= 4 and len(imgs) > 0, "GLB ImageCount", f"images={len(imgs)} (limit <= 4)")
    checker.check(len(mats) <= 6 and len(mats) > 0, "GLB MaterialCount", f"materials={len(mats)} (limit <= 6)")
    checker.check(
        len(blend_mats) == 0 and len(mask_mats) >= 2,
        "GLB AlphaCutout(MASK)",
        f"mask_mats={mask_mats}, blend_mats={blend_mats} (BLEND must be empty)",
    )


def check_material_cutout_node(mat) -> tuple:
    """Verify Principled BSDF exists and foliage alpha uses GREATER_THAN cutout (not direct raw alpha blend)."""
    if not mat.node_tree:
        return False, "no node_tree"
    bsdf = None
    for out in [n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL"]:
        surf = out.inputs.get("Surface")
        if surf and surf.is_linked and surf.links[0].from_node.type == "BSDF_PRINCIPLED":
            bsdf = surf.links[0].from_node
            break
    if bsdf is None:
        return False, "no Principled BSDF linked to Output"

    alpha_in = bsdf.inputs.get("Alpha")
    if mat.name in FOLIAGE_MAT_NAMES:
        if not (alpha_in and alpha_in.is_linked):
            return False, "foliage Alpha not linked"
        src = alpha_in.links[0].from_node
        if src.type != "MATH" or src.operation != "GREATER_THAN":
            return False, f"foliage Alpha linked to {src.type}/{getattr(src, 'operation', '')}, expected MATH/GREATER_THAN cutout"
    else:
        if alpha_in and alpha_in.is_linked:
            return False, "opaque material unexpectedly has linked Alpha"
    return True, "ok"


def check_clean_and_solid_normals(checker: Checker, obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    mats = obj.data.materials

    def face_is_sheet(f) -> bool:
        if 0 <= f.material_index < len(mats) and mats[f.material_index] is not None:
            return mats[f.material_index].name in FOLIAGE_MAT_NAMES
        return False

    degen = 0
    face_sigs = {}
    dup = 0
    for f in bm.faces:
        area = f.calc_area()
        if area < 1e-8:
            degen += 1
        c = f.calc_center_median()
        n = f.normal
        key_c = (round(c.x * 1000), round(c.y * 1000), round(c.z * 1000))
        if key_c in face_sigs:
            for prev_n, prev_area in face_sigs[key_c]:
                if abs(n.dot(prev_n)) > 0.999 and abs(area - prev_area) < max(area, prev_area) * 0.05 + 1e-6:
                    dup += 1
                    break
            face_sigs[key_c].append((n.copy(), area))
        else:
            face_sigs[key_c] = [(n.copy(), area)]

    checker.check(
        degen == 0 and dup == 0,
        f"{obj.name} CleanFaces",
        f"degenerate={degen}, duplicate_coplanar={dup}",
    )

    # Check signed volume of any closed solid connected components (trunks, stakes, rocks, hedge cores)
    solid_faces = [f for f in bm.faces if not face_is_sheet(f)]
    if solid_faces:
        visited = set()
        inverted = 0
        comps = 0
        for f in solid_faces:
            if f in visited:
                continue
            comp = []
            q = deque([f])
            visited.add(f)
            while q:
                cur = q.popleft()
                comp.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf not in visited and not face_is_sheet(nf):
                            visited.add(nf)
                            q.append(nf)
            comps += 1
            verts_c = set(v for cf in comp for v in cf.verts)
            origin = sum((v.co for v in verts_c), Vector((0, 0, 0))) / max(len(verts_c), 1)
            vol = 0.0
            for cf in comp:
                v0 = cf.verts[0].co - origin
                for k in range(1, len(cf.verts) - 1):
                    v1 = cf.verts[k].co - origin
                    v2 = cf.verts[k + 1].co - origin
                    vol += v0.dot(v1.cross(v2)) / 6.0
            if vol <= 1e-10:
                inverted += 1
        checker.check(
            inverted == 0,
            f"{obj.name} SolidOutwardNormals",
            f"solid_components={comps}, inverted_or_zero={inverted}",
        )

    bm.free()


def check_foliage_outward_normals(checker: Checker, obj, mode: str):
    """
    Verify foliage custom split normals actually point outward from the canopy center (or upward/outward).
    Fails immediately if custom normals are missing or flipped inward!
    """
    mesh = obj.data
    mats = mesh.materials
    f_mat_ids = {i for i, m in enumerate(mats) if m and m.name in FOLIAGE_MAT_NAMES}
    if not f_mat_ids:
        return

    if not mesh.has_custom_normals:
        checker.check(False, f"{obj.name} FoliageNormals", "has_custom_normals=False")
        return

    # Collect foliage vertices to estimate canopy center
    f_vids = set()
    for poly in mesh.polygons:
        if poly.material_index in f_mat_ids:
            f_vids.update(poly.vertices)
    pts = [mesh.vertices[vi].co for vi in f_vids]
    zs = [p.z for p in pts]
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    cz = 0.5 * (min(zs) + max(zs)) - 0.18 * (max(zs) - min(zs))
    center = Vector((cx, cy, cz))

    cnorms = mesh.corner_normals
    dots = []
    for poly in mesh.polygons:
        if poly.material_index not in f_mat_ids:
            continue
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            vco = mesh.vertices[vi].co
            n = Vector(cnorms[li].vector)
            if n.length < 1e-5:
                dots.append(-1.0)
                continue
            n.normalize()
            if mode == "sphere":
                expected = (vco - center)
                if expected.length < 1e-5:
                    expected = Vector((0.0, 0.0, 1.0))
                else:
                    expected.normalize()
                expected = (expected * 0.8 + Vector((0.0, 0.0, 1.0)) * 0.2).normalized()
            else:  # "up_out": hedges, groundcover, flowerbed, water lilies, reeds
                rad = Vector((vco.x - cx, vco.y - cy, 0.0))
                if rad.length > 1e-4:
                    rad.normalize()
                expected = (rad * 0.35 + Vector((0.0, 0.0, 1.0)) * 0.65).normalized()
            dots.append(n.dot(expected))

    mean_dot = sum(dots) / max(len(dots), 1)
    outward_ratio = sum(1 for d in dots if d > 0.20) / max(len(dots), 1)
    checker.check(
        mean_dot >= 0.65 and outward_ratio >= 0.80,
        f"{obj.name} FoliageOutwardNormals",
        f"mean_dot={mean_dot:.3f} (req >= 0.65), outward_pct={outward_ratio*100:.1f}% (req >= 80%)",
    )


def run_checks(quiet: bool = False, check_glb: bool = True) -> Checker:
    bpy.context.view_layer.update()
    checker = Checker(quiet=quiet)
    blend_dir = os.path.dirname(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else os.path.dirname(os.path.abspath(__file__))
    glb_path = os.path.join(blend_dir, "plants.glb")

    if not quiet:
        print("=" * 76)
        print(f"CAMPUS PLANTS CHECKER | File: {bpy.data.filepath}")
        print("=" * 76)

    # 1. GLB deliverable & JSON check
    if check_glb:
        check_glb_chunk(checker, glb_path)

    # 2. Texture count & max resolution (<= 4 textures, each <= 2048)
    imgs = [im for im in bpy.data.images if im.name != "Render Result"]
    oversized = [f"{im.name}({im.size[0]}x{im.size[1]})" for im in imgs if im.size[0] > 2048 or im.size[1] > 2048]
    checker.check(0 < len(imgs) <= 4, "Texture Count", f"count={len(imgs)} (limit <= 4), names={[i.name for i in imgs]}")
    checker.check(len(oversized) == 0, "Texture Resolution", f"oversized={oversized} (limit <= 2048)")

    # 3. Material count (<= 6), Principled BSDF, cutout-only alpha
    mats = list(bpy.data.materials)
    checker.check(0 < len(mats) <= 6, "Material Count", f"count={len(mats)} (limit <= 6), names={[m.name for m in mats]}")
    bad_mats = []
    default_named = []
    for m in mats:
        if m.name == "Material" or m.name.startswith("Material."):
            default_named.append(m.name)
        ok_m, reason = check_material_cutout_node(m)
        if not ok_m:
            bad_mats.append(f"{m.name}({reason})")
    checker.check(len(default_named) == 0, "Material Naming", f"default_named={default_named}")
    checker.check(len(bad_mats) == 0, "Material Cutout/BSDF", f"issues={bad_mats}")

    # 4. Per-asset LOD0, LOD1 (<= 25%), Grounding, Normals, Topology
    for name, tri_limit, norm_mode in ASSETS_SPEC:
        obj = bpy.data.objects.get(name)
        checker.check(obj is not None and obj.type == "MESH", f"{name} Exists", f"found={obj is not None}")
        if obj is None or obj.type != "MESH":
            continue

        t0 = tri_count(obj)
        checker.check(0 < t0 <= tri_limit, f"{name} TriCount", f"tris={t0} (limit <= {tri_limit})")

        # Grounding z=0
        l_min_z = min(v.co.z for v in obj.data.vertices)
        w_min_z = min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
        checker.check(
            abs(l_min_z) <= TOL_Z0 and abs(w_min_z) <= TOL_Z0 and abs(obj.location.z) <= 0.002,
            f"{name} GroundedZ0",
            f"local_min_z={l_min_z:.4f}m, world_min_z={w_min_z:.4f}m, origin_z={obj.location.z:.4f}m",
        )

        check_clean_and_solid_normals(checker, obj)
        if norm_mode != "solid_only":
            check_foliage_outward_normals(checker, obj, norm_mode)

        # LOD1 check (strictly <= 25% of LOD0!)
        lod1_name = name + "_LOD1"
        obj1 = bpy.data.objects.get(lod1_name)
        checker.check(obj1 is not None and obj1.type == "MESH", f"{lod1_name} Exists", f"found={obj1 is not None}")
        if obj1 and obj1.type == "MESH":
            t1 = tri_count(obj1)
            ratio = t1 / max(t0, 1)
            checker.check(
                0 < t1 and ratio <= 0.25001,
                f"{lod1_name} Ratio",
                f"tris={t1} vs LOD0={t0} ({ratio*100:.1f}%, limit <= 25.0%)",
            )
            l1_z = min(v.co.z for v in obj1.data.vertices)
            checker.check(abs(l1_z) <= TOL_Z0, f"{lod1_name} GroundedZ0", f"local_min_z={l1_z:.4f}m")

    # 5. LOD2 ultra-far cards for the 6 big trees (2-3 quad cards -> 4-6 tris)
    for name in BIG_TREES_LOD2:
        lod2_name = name + "_LOD2"
        obj2 = bpy.data.objects.get(lod2_name)
        checker.check(obj2 is not None and obj2.type == "MESH", f"{lod2_name} Exists", f"found={obj2 is not None}")
        if obj2 and obj2.type == "MESH":
            t2 = tri_count(obj2)
            checker.check(4 <= t2 <= 6, f"{lod2_name} UltraFarCards", f"tris={t2} (req 4..6 = 2..3 cards)")
            l2_z = min(v.co.z for v in obj2.data.vertices)
            checker.check(abs(l2_z) <= TOL_Z0, f"{lod2_name} GroundedZ0", f"local_min_z={l2_z:.4f}m")

    return checker


def run_sabotage_verification():
    """
    Deliberately break 6 independent constraints on fresh copies in-memory (without saving!)
    to prove check_plants.py genuinely catches every single failure mode.
    """
    filepath = bpy.data.filepath
    print("\n" + "=" * 76)
    print("SABOTAGE VERIFICATION (Proving checker catches deliberate faults)")
    print("=" * 76)

    cases = [
        "tri_overflow",
        "bad_ground_z",
        "extra_texture",
        "lod1_ratio_exceeded",
        "inverted_foliage_normals",
        "alpha_blend_instead_of_cutout",
    ]
    all_caught = True
    for case in cases:
        bpy.ops.wm.open_mainfile(filepath=filepath)
        if case == "tri_overflow":
            # Subdivide Plant_Hedge_DarkGreen_1m so tris >> 250
            obj = bpy.data.objects["Plant_Hedge_DarkGreen_1m"]
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
            bm.to_mesh(obj.data)
            bm.free()
        elif case == "bad_ground_z":
            obj = bpy.data.objects["Plant_Palm_Tall"]
            for v in obj.data.vertices:
                v.co.z += 0.25
        elif case == "extra_texture":
            bpy.data.images.new("Sabotage_Extra_5th_Tex", width=64, height=64)
        elif case == "lod1_ratio_exceeded":
            obj0 = bpy.data.objects["Plant_Shrub_DarkGreen_L"]
            obj1 = bpy.data.objects["Plant_Shrub_DarkGreen_L_LOD1"]
            obj1.data = obj0.data.copy()
        elif case == "inverted_foliage_normals":
            obj = bpy.data.objects["Plant_Broadleaf_Round"]
            inv = [tuple(-Vector(cn.vector)) for cn in obj.data.corner_normals]
            obj.data.normals_split_custom_set(inv)
        elif case == "alpha_blend_instead_of_cutout":
            mat = bpy.data.materials["Mat_Plant_Foliage_Cutout"]
            nt = mat.node_tree
            tex = [n for n in nt.nodes if n.type == "TEX_IMAGE"][0]
            bsdf = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

        res = run_checks(quiet=True, check_glb=False)
        caught = len(res.fails) > 0
        status = "CAUGHT" if caught else "MISSED"
        first_fail = res.fails[0] if res.fails else "NONE"
        print(f"  [{status}] Sabotage '{case}': {len(res.fails)} failure(s) -> {first_fail}")
        if not caught:
            all_caught = False

    print("=" * 76)
    print(f"SABOTAGE SELF-TEST: {'ALL 6 CAUGHT (PASS)' if all_caught else 'FAILED TO CATCH SOME!'}")
    sys.exit(0 if all_caught else 1)


if __name__ == "__main__":
    if "--sabotage-test" in sys.argv:
        run_sabotage_verification()
    else:
        res = run_checks(quiet=False, check_glb=True)
        print("=" * 76)
        if res.fails:
            print(f"OVERALL: FAIL ({res.passes} passed, {len(res.fails)} failed)")
            for fl in res.fails:
                print("  ->", fl)
            sys.exit(1)
        else:
            print(f"OVERALL: PASS ({res.passes} checks passed, 0 failed)")
            sys.exit(0)
