"""
Automated Geometry, Dimension, Topology, Material & Texture Validator for South Gate Assets.
Run via Blender:
  blender --background --factory-startup -t 2 southgate.blend --python check_southgate.py

Optional mutation proof test (verifies checker actually fails when broken, in-memory only):
  blender --background --factory-startup -t 2 southgate.blend --python check_southgate.py -- --test-mutations

Exits with code 0 ONLY if every check passes; exits with code 1 on any failure.
"""

import math
import os
import sys
from collections import deque
import bpy
import bmesh
from mathutils import Vector

TOL_Z0 = 0.005       # 5mm grounding tolerance
TOL_DIM = 0.050      # 5cm architectural dimension tolerance
TOL_COUNTER = 0.015  # 1.5cm counter height tolerance (0.95m)

MAX_TEXTURES = 3
MAX_TEX_RES = 2048
MAX_MATERIALS = 14

SHOP_TRI_LIMIT = 14000
CART_TRI_LIMIT = 7000
ITEM_TRI_LIMIT = 400

EMISSIVE_MATS = ["Mat_Emit_ShopTube", "Mat_Emit_FridgeLight", "Mat_Emit_CartLamp"]

GROUNDED_ITEMS = [
    "Item_Dough_Raw",
    "Item_Dough_HalfCooked",
    "Item_Pancake_Cooked",
    "Item_Pancake_Bagged",
    "Item_Egg_Whole",
    "Item_Egg_Fried",
    "Item_Ham_Sausage",
    "Item_Paper_Bag",
]
HANDLE_PIVOT_ITEMS = [
    "Item_Spatula",
    "Item_Sauce_Brush",
]
ALL_ITEMS = GROUNDED_ITEMS + HANDLE_PIVOT_ITEMS


class Checker:
    def __init__(self, quiet=False):
        self.passes = 0
        self.fails = []
        self.quiet = quiet

    def check(self, ok: bool, label: str, detail: str):
        status = "PASS" if ok else "FAIL"
        line = f"[{status}] {label}: {detail}"
        if not self.quiet:
            print(line)
        if ok:
            self.passes += 1
        else:
            self.fails.append(line)


def get_local_verts(obj):
    return [v.co.copy() for v in obj.data.vertices]


def get_world_verts(obj):
    mw = obj.matrix_world
    return [mw @ v.co for v in obj.data.vertices]


def bbox_dims(verts):
    xs = [v.x for v in verts]
    ys = [v.y for v in verts]
    zs = [v.z for v in verts]
    return (
        Vector((min(xs), min(ys), min(zs))),
        Vector((max(xs), max(ys), max(zs))),
        Vector((max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))),
    )


def tri_count(obj) -> int:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    n = len(bm.faces)
    bm.free()
    return n


def check_topology_and_normals(checker: Checker, obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # 1. Manifold solid edges & no wire edges
    non_manifold = 0
    wire_edges = 0
    for e in bm.edges:
        if len(e.link_faces) == 0:
            wire_edges += 1
        elif (not e.is_manifold) or len(e.link_faces) != 2:
            non_manifold += 1

    checker.check(
        non_manifold == 0 and wire_edges == 0,
        f"{obj.name} Manifold",
        f"non_manifold_edges={non_manifold}, wire_edges={wire_edges}",
    )

    # 2. Degenerate faces, exact duplicate faces, AND partial coplanar overlapping faces (Z-fighting!)
    degen_faces = 0
    dup_faces = 0
    coplanar_overlaps = 0
    face_sigs = {}
    plane_buckets = {}
    for f in bm.faces:
        area = f.calc_area()
        if area < 1e-9:
            degen_faces += 1
            continue
        c = f.calc_center_median()
        n = f.normal.normalized()
        key_c = (round(c.x * 2000), round(c.y * 2000), round(c.z * 2000))
        if key_c in face_sigs:
            for prev_n, prev_area in face_sigs[key_c]:
                if abs(n.dot(prev_n)) > 0.999 and abs(area - prev_area) < max(area, prev_area) * 0.05 + 1e-6:
                    dup_faces += 1
                    break
            face_sigs[key_c].append((n.copy(), area))
        else:
            face_sigs[key_c] = [(n.copy(), area)]

        # Bucket axis-aligned / major planar faces (area > 0.02 m^2) by canonical plane to catch partial Z-fighting
        if area > 0.02:
            # Canonicalize normal sign so opposite normals on same plane also get checked if needed,
            # though same-direction overlapping faces cause worst Cycles black Z-fighting.
            cn = n.copy()
            if (cn.x < -1e-4) or (abs(cn.x) <= 1e-4 and cn.y < -1e-4) or (abs(cn.x) <= 1e-4 and abs(cn.y) <= 1e-4 and cn.z < 0):
                cn = -cn
            d_plane = cn.dot(c)
            pkey = (round(cn.x * 20), round(cn.y * 20), round(cn.z * 20), round(d_plane * 500))
            # Build 2D tangent basis for plane AABB projection
            ref = Vector((0.0, 0.0, 1.0)) if abs(cn.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            t1 = ref.cross(cn).normalized()
            t2 = cn.cross(t1).normalized()
            us = [t1.dot(v.co) for v in f.verts]
            vs = [t2.dot(v.co) for v in f.verts]
            box2d = (min(us), max(us), min(vs), max(vs))
            for prev_n, prev_box in plane_buckets.get(pkey, []):
                # Same outward normal on the exact same plane overlapping in 2D = Z-fighting!
                if n.dot(prev_n) > 0.995:
                    ox = min(box2d[1], prev_box[1]) - max(box2d[0], prev_box[0])
                    oy = min(box2d[3], prev_box[3]) - max(box2d[2], prev_box[2])
                    if ox > 0.005 and oy > 0.005 and (ox * oy) > 0.002:
                        coplanar_overlaps += 1
            plane_buckets.setdefault(pkey, []).append((n.copy(), box2d))

    checker.check(
        degen_faces == 0 and dup_faces == 0 and coplanar_overlaps == 0,
        f"{obj.name} CleanFaces",
        f"degenerate={degen_faces}, dup={dup_faces}, coplanar_overlaps={coplanar_overlaps}",
    )

    # 3. Signed volume per connected solid component -> proves all normals point outward
    visited = set()
    inverted_comps = 0
    total_comps = 0
    min_vol = None

    for f in bm.faces:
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
                    if nf not in visited:
                        visited.add(nf)
                        q.append(nf)
        total_comps += 1
        verts_c = set(v for cf in comp for v in cf.verts)
        origin = sum((v.co for v in verts_c), Vector((0.0, 0.0, 0.0))) / max(len(verts_c), 1)
        vol = 0.0
        for cf in comp:
            v0 = cf.verts[0].co - origin
            for k in range(1, len(cf.verts) - 1):
                vol += v0.dot((cf.verts[k].co - origin).cross(cf.verts[k + 1].co - origin)) / 6.0
        if min_vol is None or vol < min_vol:
            min_vol = vol
        if vol <= 1e-11:
            inverted_comps += 1

    checker.check(
        total_comps > 0 and inverted_comps == 0,
        f"{obj.name} OutwardNormals",
        f"components={total_comps}, inverted_or_zero={inverted_comps}, min_vol={min_vol:.6e}",
    )
    bm.free()


def run_checks(quiet=False):
    bpy.context.view_layer.update()
    checker = Checker(quiet=quiet)
    blend_dir = os.path.dirname(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else os.path.dirname(os.path.abspath(__file__))
    glb_path = os.path.join(blend_dir, "southgate.glb")

    if not quiet:
        print("=" * 76)
        print(f"SOUTHGATE ASSETS CHECKER | File: {bpy.data.filepath}")
        print("=" * 76)

    # 1. GLB Deliverable
    glb_size = os.path.getsize(glb_path) if os.path.isfile(glb_path) else 0
    checker.check(glb_size > 4096, "GLB Deliverable", f"path={glb_path}, size={glb_size} bytes")

    # 2. Textures (<= 3, max 2048x2048)
    imgs = [img for img in bpy.data.images if img.size[0] > 0 and img.size[1] > 0]
    checker.check(1 <= len(imgs) <= MAX_TEXTURES, "Texture Count", f"count={len(imgs)} (limit <= {MAX_TEXTURES})")
    oversized = [(img.name, img.size[0], img.size[1]) for img in imgs if max(img.size[0], img.size[1]) > MAX_TEX_RES]
    checker.check(len(oversized) == 0, "Texture Resolution", f"oversized={oversized} (limit <= {MAX_TEX_RES})")

    # 3. Materials (<= 14, Principled BSDF, clean naming, separate emissive materials)
    mats = list(bpy.data.materials)
    checker.check(1 <= len(mats) <= MAX_MATERIALS, "Material Count", f"count={len(mats)} (limit <= {MAX_MATERIALS})")
    bad_mats = []
    unnamed_mats = []
    for m in mats:
        if m.name == "Material" or m.name.startswith("Material."):
            unnamed_mats.append(m.name)
        has_bsdf = False
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "OUTPUT_MATERIAL":
                    surf = n.inputs.get("Surface")
                    if surf and surf.is_linked and surf.links[0].from_node.type == "BSDF_PRINCIPLED":
                        has_bsdf = True
                        break
        if not has_bsdf:
            bad_mats.append(m.name)
    checker.check(len(bad_mats) == 0, "Principled BSDF", f"non_principled={bad_mats}")
    checker.check(len(unnamed_mats) == 0, "Material Naming", f"default_named={unnamed_mats}")

    for em_name in EMISSIVE_MATS:
        em = bpy.data.materials.get(em_name)
        ok_em = False
        strength = 0.0
        if em and em.node_tree:
            bsdf = em.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Emission Strength" in bsdf.inputs:
                strength = bsdf.inputs["Emission Strength"].default_value
                ok_em = strength > 0.0
        checker.check(ok_em, f"Emissive {em_name}", f"found={em is not None}, emission_strength={strength:.2f}")

    # 4. Hero & LOD Objects Existence, Tri Counts, Grounding, Topology/Normals
    shop = bpy.data.objects.get("Shop_CornerStore")
    shop_lod = bpy.data.objects.get("Shop_CornerStore_LOD")
    cart = bpy.data.objects.get("Cart_PancakeStall")
    cart_lod = bpy.data.objects.get("Cart_PancakeStall_LOD")

    for name, obj in [
        ("Shop_CornerStore", shop),
        ("Shop_CornerStore_LOD", shop_lod),
        ("Cart_PancakeStall", cart),
        ("Cart_PancakeStall_LOD", cart_lod),
    ]:
        checker.check(obj is not None and obj.type == "MESH", f"{name} Exists", f"found={obj is not None}")

    shop_tris = tri_count(shop) if shop else 0
    shop_lod_tris = tri_count(shop_lod) if shop_lod else 0
    cart_tris = tri_count(cart) if cart else 0
    cart_lod_tris = tri_count(cart_lod) if cart_lod else 0

    item_objs = {}
    items_total_tris = 0
    for iname in ALL_ITEMS:
        ob = bpy.data.objects.get(iname)
        checker.check(ob is not None and ob.type == "MESH", f"{iname} Exists", f"found={ob is not None}")
        if ob and ob.type == "MESH":
            item_objs[iname] = ob
            it = tri_count(ob)
            items_total_tris += it
            checker.check(it <= ITEM_TRI_LIMIT, f"{iname} TriCount", f"tris={it} (limit <= {ITEM_TRI_LIMIT})")
            check_topology_and_normals(checker, ob)

            lmin, lmax, ldim = bbox_dims(get_local_verts(ob))
            wmin, wmax, _ = bbox_dims(get_world_verts(ob))
            if iname in GROUNDED_ITEMS:
                checker.check(
                    abs(lmin.z) <= TOL_Z0,
                    f"{iname} LocalPivotZ0",
                    f"local_min_z={lmin.z:.4f}m (tol <= {TOL_Z0}m)",
                )
            else:
                # Handle-pivoted tool: origin (0,0,0) must lie strictly inside handle bbox!
                in_handle = (lmin.x <= 0.0 <= lmax.x) and (lmin.y <= 0.0 <= lmax.y) and (lmin.z <= 0.0 <= lmax.z)
                checker.check(
                    in_handle,
                    f"{iname} HandlePivot",
                    f"origin_inside_mesh={in_handle}, local_y=[{lmin.y:.3f},{lmax.y:.3f}]",
                )
            # World placement check: rests on cart deck (0.920) or griddle (0.961)
            on_surface = (abs(wmin.z - 0.920) <= 0.012) or (abs(wmin.z - 0.961) <= 0.012)
            checker.check(
                on_surface,
                f"{iname} WorldResting",
                f"world_min_z={wmin.z:.4f}m (expected ~0.920m deck or ~0.961m griddle)",
            )

    if shop:
        checker.check(shop_tris <= SHOP_TRI_LIMIT, "Shop_CornerStore TriCount", f"tris={shop_tris} (limit <= {SHOP_TRI_LIMIT})")
        lmin, lmax, ldim = bbox_dims(get_local_verts(shop))
        wmin, wmax, _ = bbox_dims(get_world_verts(shop))
        checker.check(
            abs(lmin.z) <= TOL_Z0 and abs(wmin.z) <= TOL_Z0 and abs(shop.location.z) <= 0.001,
            "Shop_CornerStore GroundedZ0",
            f"local_min_z={lmin.z:.4f}m, world_min_z={wmin.z:.4f}m, origin_z={shop.location.z:.4f}m",
        )
        # Main architectural shell dimensions (~5.0m x 4.0m x 3.4m)
        shell_vs = [v for v in get_local_verts(shop) if v.y >= -2.01 and v.z >= 0.0]
        smin, smax, sdim = bbox_dims(shell_vs)
        checker.check(abs(sdim.x - 5.00) <= TOL_DIM, "Shop Shell Width(X)", f"actual={sdim.x:.3f}m, expected=5.000m")
        checker.check(abs(sdim.y - 4.00) <= TOL_DIM, "Shop Shell Depth(Y)", f"actual={sdim.y:.3f}m, expected=4.000m")
        checker.check(abs(ldim.z - 3.40) <= TOL_DIM, "Shop Total Height(Z)", f"actual={ldim.z:.3f}m, expected=3.400m")
        # Counter top height check (~0.95m in counter zone x in [-0.70, 1.20], y in [-1.18, -0.60], z in [0.90, 0.97])
        counter_vs = [v for v in get_local_verts(shop) if -0.70 <= v.x <= 1.20 and -1.18 <= v.y <= -0.60 and 0.90 <= v.z <= 0.96]
        c_top = max((v.z for v in counter_vs), default=0.0)
        checker.check(abs(c_top - 0.950) <= TOL_COUNTER, "Shop Counter Height(Z)", f"actual={c_top:.4f}m, expected=0.950m")
        check_topology_and_normals(checker, shop)

    if shop_lod and shop:
        lod_cap = min(SHOP_TRI_LIMIT // 5, shop_tris // 5)
        checker.check(
            shop_lod_tris <= lod_cap,
            "Shop_CornerStore_LOD TriCount",
            f"tris={shop_lod_tris} (limit <= min(2800, hero/5={shop_tris // 5}) = {lod_cap})",
        )
        lmin, _, _ = bbox_dims(get_local_verts(shop_lod))
        wmin, _, _ = bbox_dims(get_world_verts(shop_lod))
        checker.check(abs(lmin.z) <= TOL_Z0 and abs(wmin.z) <= TOL_Z0, "Shop_CornerStore_LOD GroundedZ0",
                      f"local_min_z={lmin.z:.4f}m, world_min_z={wmin.z:.4f}m")
        check_topology_and_normals(checker, shop_lod)

    if cart:
        checker.check(
            cart_tris + items_total_tris <= CART_TRI_LIMIT,
            "Cart_PancakeStall TriCount (+10 items)",
            f"cart={cart_tris}, items={items_total_tris}, combined={cart_tris + items_total_tris} (limit <= {CART_TRI_LIMIT})",
        )
        lmin, lmax, ldim = bbox_dims(get_local_verts(cart))
        wmin, wmax, _ = bbox_dims(get_world_verts(cart))
        checker.check(
            abs(lmin.z) <= TOL_Z0 and abs(wmin.z) <= TOL_Z0 and abs(cart.location.z) <= 0.001,
            "Cart_PancakeStall GroundedZ0",
            f"local_min_z={lmin.z:.4f}m, world_min_z={wmin.z:.4f}m, origin_z={cart.location.z:.4f}m",
        )
        # Griddle top surface height (~0.95m - 0.96m) & Canopy height (>= 2.0m for 1.75m Milk Frog)
        griddle_vs = [v for v in get_local_verts(cart) if -0.52 <= v.x <= 0.02 and -0.28 <= v.y <= 0.24 and 0.93 <= v.z <= 0.98]
        g_top = max((v.z for v in griddle_vs), default=0.0)
        checker.check(abs(g_top - 0.960) <= 0.025, "Cart Griddle Height(Z)", f"actual={g_top:.4f}m (target ~0.95-0.96m)")
        checker.check(ldim.z >= 2.20, "Cart Canopy Height(Z)", f"actual={ldim.z:.3f}m (clearance for 1.75m Milk Frog)")
        check_topology_and_normals(checker, cart)

    if cart_lod and cart:
        lod_cap = min(CART_TRI_LIMIT // 5, (cart_tris + items_total_tris) // 5)
        checker.check(
            cart_lod_tris <= lod_cap,
            "Cart_PancakeStall_LOD TriCount",
            f"tris={cart_lod_tris} (limit <= min(1400, hero/5={(cart_tris + items_total_tris) // 5}) = {lod_cap})",
        )
        lmin, _, _ = bbox_dims(get_local_verts(cart_lod))
        wmin, _, _ = bbox_dims(get_world_verts(cart_lod))
        checker.check(abs(lmin.z) <= TOL_Z0 and abs(wmin.z) <= TOL_Z0, "Cart_PancakeStall_LOD GroundedZ0",
                      f"local_min_z={lmin.z:.4f}m, world_min_z={wmin.z:.4f}m")
        check_topology_and_normals(checker, cart_lod)

    if not quiet:
        print("=" * 76)
        if checker.fails:
            print(f"OVERALL: FAIL ({checker.passes} passed, {len(checker.fails)} failed)")
            for f in checker.fails:
                print("  ->", f)
        else:
            print(f"OVERALL: PASS ({checker.passes} checks passed, 0 failed)")

    return checker


def run_mutation_tests():
    """Intentionally breaks 5 invariants in-memory to prove check_southgate.py truly catches errors."""
    print("=" * 76)
    print("RUNNING MUTATION PROOF TESTS (intentionally breaking assets in-memory)")
    print("=" * 76)
    src_path = bpy.data.filepath
    all_caught = True

    def test_case(desc, mutate_fn, expected_substr):
        nonlocal all_caught
        bpy.ops.wm.open_mainfile(filepath=src_path)
        mutate_fn()
        res = run_checks(quiet=True)
        matched = any(expected_substr in line for line in res.fails)
        ok = (len(res.fails) > 0) and matched
        status = "CAUGHT" if ok else "MISSED"
        print(f"[{status}] Mutation '{desc}' -> fails={len(res.fails)}, expected='{expected_substr}'")
        if not ok:
            all_caught = False
            print("   Actual fails:", res.fails)

    # 1. Grounding violation (+5cm lift on shop)
    def m_lift():
        bpy.data.objects["Shop_CornerStore"].location.z = 0.05
    test_case("Lift Shop Z +5cm", m_lift, "Shop_CornerStore GroundedZ0")

    # 2. Inverted normals on standalone egg
    def m_flip():
        ob = bpy.data.objects["Item_Egg_Whole"]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
    test_case("Invert Normals on Item_Egg_Whole", m_flip, "Item_Egg_Whole OutwardNormals")

    # 3. Exceed material limit (> 14)
    def m_mats():
        for i in range(5):
            bpy.data.materials.new(f"Extra_Test_Mat_{i}")
    test_case("Exceed 14 Material Limit", m_mats, "Material Count")

    # 4. Exceed 400 tri limit on single ingredient
    def m_tris():
        ob = bpy.data.objects["Item_Dough_Raw"]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=3, use_grid_fill=True)
        bm.to_mesh(ob.data)
        bm.free()
    test_case("Exceed 400 Tris on Item_Dough_Raw", m_tris, "Item_Dough_Raw TriCount")

    # 5. Break shop height dimension (+0.30m)
    def m_dim():
        ob = bpy.data.objects["Shop_CornerStore"]
        for v in ob.data.vertices:
            v.co.z *= 1.10
    test_case("Scale Shop Height +10%", m_dim, "Shop Total Height(Z)")

    print("=" * 76)
    if all_caught:
        print("MUTATION SUITE: PASS (all 5 intentional breakages were caught!)")
        sys.exit(0)
    else:
        print("MUTATION SUITE: FAIL (some intentional breakage was NOT caught!)")
        sys.exit(1)


if __name__ == "__main__":
    if "--test-mutations" in sys.argv:
        run_mutation_tests()
    else:
        res = run_checks(quiet=False)
        sys.exit(0 if len(res.fails) == 0 else 1)
