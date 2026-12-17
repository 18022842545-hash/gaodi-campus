"""
check_canteen2.py — 抱朴园一楼弧形圆厅饭堂自检与故意改坏验证脚本（Blender 5.3）

用法：
  blender --background --factory-startup -t 2 canteen2.blend --python check_canteen2.py
  blender --background --factory-startup -t 2 canteen2.blend --python check_canteen2.py -- --mutate=N

正常模式：全部通过 exit 0，任一失败 exit 1。
--mutate=N (N=1..10)：在内存中故意制造第 N 类缺陷，对应检查项确实报错才 exit 0（证明检查不是摆设）。
"""
import glob
import json
import math
import os
import struct
import sys
from collections import deque

import bpy
import bmesh
import numpy as np
from mathutils import Vector

try:
    from PIL import Image
except ImportError:
    for _c in glob.glob(os.path.expanduser("~/AppData/Roaming/Python/Python3*/site-packages")):
        if _c not in sys.path:
            sys.path.append(_c)
    from PIL import Image

DIR = os.path.dirname(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(DIR, "textures")

# v18 圆厅精确外轮廓（相对原点 345.10, 84.63）
ARC_OUTER = [
    (-8.15,  15.79), (-15.07, 11.28), (-18.03,  7.00), (-19.51,  1.12),
    (-19.10, -4.23), (-16.82, -10.11), (-13.19, -14.39), (-9.29, -16.66),
    ( 5.51, -16.65),
]
HALL_POLY = ARC_OUTER + [(5.51, 15.79)]

HERO_FOOD_PROPS = [
    "Prop_Dish_ChickenLeg",
    "Prop_Dish_TomatoEgg",
    "Prop_Dish_WaterSpinach",
    "Prop_Dish_SteamedEgg",
    "Prop_Dish_BraisedTofu",
    "Prop_Dish_Rice",
    "Prop_Dish_Soup",
    "Prop_Lunchbox_Empty",
    "Prop_Lunchbox_Full",
    "Prop_Lunchbox_Lid",
]

REQUIRED_TEXTS = [
    "白饭", "炒空心菜", "蒸蛋", "番茄炒蛋", "卤鸡腿", "红烧豆腐",
    "窗口 1", "窗口 2", "窗口 3", "窗口 4",
    "免费例汤", "洗手池", "洗碗槽", "残食回收", "明厨亮灶",
    "珍惜粮食", "光盘行动", "校园饭卡",
    "一楼窗口菜品价目牌", "饭堂卫生值日表",
    "抱朴园饭堂", "后厨实时画面",
]

FORBIDDEN_WORDS = [
    "康师傅", "统一", "可口可乐", "百事", "麦当劳", "肯德基", "蒙牛", "伊利", "农夫山泉",
    "王老吉", "娃哈哈", "海天", "老干妈", "星巴克", "瑞幸", "喜茶", "蜜雪冰城",
    "张三", "李四", "王五", "赵六", "小明", "小红", "清华大学", "北京大学", "茂名市第一中学",
]


class Checker:
    def __init__(self):
        self.passes = 0
        self.fails = []

    def check(self, ok, code, detail=""):
        print("[%s] %s: %s" % ("PASS" if ok else "FAIL", code, detail))
        if ok:
            self.passes += 1
        else:
            self.fails.append((code, detail))

    def failed_with(self, prefix):
        return any(c.startswith(prefix) for c, _ in self.fails)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def tri_count(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    n = len(bm.faces)
    bm.free()
    return n


def world_bbox(obj):
    mw = obj.matrix_world
    vs = [mw @ v.co for v in obj.data.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def local_bbox(me):
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def mat_names(me):
    return [m.name if m else "" for m in me.materials]


def islands_by_mat(me, allowed_mats):
    bm = bmesh.new()
    bm.from_mesh(me)
    mnames = mat_names(me)
    fset = {f for f in bm.faces if 0 <= f.material_index < len(mnames) and mnames[f.material_index] in allowed_mats}
    seen = set(); out = []
    for f in fset:
        if f in seen:
            continue
        q = deque([f]); seen.add(f); comp = []
        while q:
            cur = q.popleft(); comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf in fset and nf not in seen:
                        seen.add(nf); q.append(nf)
        vs = {v for cf in comp for v in cf.verts}
        pts = [v.co.copy() for v in vs]
        out.append({
            "bbox": (min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts),
                     max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)),
            "faces": len(comp),
        })
    bm.free()
    return out


def rect_gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return dx, dy


def pt_in_poly(x, y, poly):
    inside = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1):
            inside = not inside
    return inside


def dist_pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


# ---------------------------------------------------------------------------
# A. Deliverables & Budgets
# ---------------------------------------------------------------------------

def check_deliverables_and_budgets(chk):
    print("---- A. 交付文件与硬预算 ----")
    blend_ok = os.path.isfile(bpy.data.filepath) and os.path.basename(bpy.data.filepath) == "canteen2.blend"
    chk.check(blend_ok, "A.BlendFile", "file=%s" % bpy.data.filepath)

    glb_path = os.path.join(DIR, "canteen2.glb")
    glb_ok = False; glb_info = "missing"
    if os.path.isfile(glb_path) and os.path.getsize(glb_path) > 10000:
        with open(glb_path, "rb") as f:
            hdr = f.read(20)
            magic, ver, total_len, chunk_len, chunk_type = struct.unpack("<4sIIII", hdr)
            if magic == b"glTF" and ver == 2 and chunk_type == 0x4E4F534A:
                js = json.loads(f.read(chunk_len).decode("utf-8"))
                n_meshes = len(js.get("meshes", []))
                n_mats = len(js.get("materials", []))
                glb_ok = (n_meshes >= 20 and n_mats <= 18)
                glb_info = "size=%dB meshes=%d mats=%d" % (total_len, n_meshes, n_mats)
    chk.check(glb_ok, "A.GLBFile", glb_info)

    # 材质数 <= 18
    mats = list(bpy.data.materials)
    chk.check(len(mats) <= 18, "A.Materials", "count=%d (limit <= 18)" % len(mats))

    # 贴图数 <= 5，最大 2048，且本地 PNG 存在并已打包
    imgs = [im for im in bpy.data.images if im.name != "Render Result" and im.name != "Viewer Node"]
    max_dim = max((max(im.size[0], im.size[1]) for im in imgs), default=0)
    all_packed = all(im.packed_file is not None for im in imgs)
    disk_tex = ["tex_floor_tile.png", "tex_table_steel.png", "tex_food_atlas.png", "tex_text_atlas.png", "tex_tv_cctv.png"]
    disk_ok = all(os.path.isfile(os.path.join(TEX_DIR, n)) for n in disk_tex)
    chk.check(len(imgs) <= 5 and max_dim <= 2048 and all_packed and disk_ok, "A.Textures",
              "images=%d (<=5) max_dim=%d (<=2048) packed=%s disk=%s" % (len(imgs), max_dim, all_packed, disk_ok))

    # 整厅三角面 <= 45000
    hall = [o for o in bpy.data.collections["Hall"].objects if o.type == "MESH"]
    cache = {}
    for o in hall:
        if o.data.name not in cache:
            cache[o.data.name] = tri_count(o.data)
    hall_tris = sum(cache[o.data.name] for o in hall)
    hall_no_ceil = sum(cache[o.data.name] for o in hall if o.name != "Hall_Ceiling")
    chk.check(hall_tris <= 45000, "A.HallTriBudget",
              "hall_tris=%d (no_ceil=%d, limit <= 45000)" % (hall_tris, hall_no_ceil))

    # 单份菜与饭盒 <= 900（含 饭盒+蓝盖 组合 <= 900）
    small = {o.name: o for o in bpy.data.collections["SmallProps"].objects if o.type == "MESH"}
    over_food = []
    food_tris = {}
    for nm in HERO_FOOD_PROPS:
        if nm not in small:
            over_food.append((nm, "MISSING"))
            continue
        t = tri_count(small[nm].data)
        food_tris[nm] = t
        if t > 900:
            over_food.append((nm, t))
    combo = food_tris.get("Prop_Lunchbox_Full", 999) + food_tris.get("Prop_Lunchbox_Lid", 999)
    if combo > 900:
        over_food.append(("Lunchbox_Full+Lid", combo))
    chk.check(len(over_food) == 0, "A.FoodTriBudget",
              "max_dish=%d lunchbox+lid=%d over=%s" % (max(food_tris.values(), default=0), combo, over_food))

    # 全部模块与菜品远景版 <= 1/4
    bad_far = []
    for cname in ("Modules", "SmallProps"):
        objs = {o.name: o for o in bpy.data.collections[cname].objects if o.type == "MESH"}
        for nm, ob in sorted(objs.items()):
            if nm.endswith("_far"):
                continue
            fob = objs.get(nm + "_far")
            tm = tri_count(ob.data)
            if fob is None:
                bad_far.append((nm, "NO_FAR"))
                continue
            tf = tri_count(fob.data)
            if tf > tm // 4 or tf <= 0:
                bad_far.append((nm, "%d>%d" % (tf, tm // 4)))
    chk.check(len(bad_far) == 0, "A.FarLOD", "violations=%s" % bad_far[:6])


# ---------------------------------------------------------------------------
# B. Architecture & v18 Alignment
# ---------------------------------------------------------------------------

def check_architecture(chk):
    print("---- B. 弧形圆厅与 v18 套合 ----")
    fl = bpy.data.objects.get("Hall_Floor")
    sh = bpy.data.objects.get("Hall_Shell")
    cl = bpy.data.objects.get("Hall_Ceiling")
    if not (fl and sh and cl):
        chk.check(False, "B.CoreShell", "missing Hall_Floor/Hall_Shell/Hall_Ceiling")
        return

    fbb = world_bbox(fl)
    # 地面顶面 z=0，覆盖圆厅西至 -19.51、东至 +5.51、南至 -16.66、北至 +15.79
    origin_ok = (abs(fbb[5]) < 1e-3 and abs(fbb[0] - (-19.51)) < 0.05 and abs(fbb[3] - 5.51) < 0.05
                 and abs(fbb[1] - (-16.66)) < 0.05 and abs(fbb[4] - 15.79) < 0.05)
    chk.check(origin_ok, "B.OriginAndV18Fit",
              "floor bbox x[%.2f,%.2f] y[%.2f,%.2f] z_top=%.4f (expect v18 [-19.51,5.51]x[-16.66,15.79])"
              % (fbb[0], fbb[3], fbb[1], fbb[4], fbb[5]))

    # 净高检查（4.10..4.65m，低于 v18 4.86m 二楼板底且显著高于旧版 3.40m）
    # 取顶板底面高度（排除梁底 3.92，看天花主面顶高减去板厚或直接看 Shell 顶高）
    sbb = world_bbox(sh)
    ceil_h = sbb[5]
    chk.check(4.10 <= ceil_h <= 4.65, "B.CeilingHeight", "clear_height=%.2fm (v18 1F slab=4.86m)" % ceil_h)

    # 落地窗玻璃总面积（外圈弧面连续落地玻璃）
    mnames = mat_names(sh.data)
    gi = mnames.index("Mat_Glass") if "Mat_Glass" in mnames else -1
    glass_area = sum(p.area for p in sh.data.polygons if p.material_index == gi) * 0.5  # 薄盒双面取半
    chk.check(glass_area >= 120.0, "B.CurtainWallGlass", "outer_glass_area=%.1f m2 (>=120)" % glass_area)

    # 南入口对齐 v18 portal (x in [-3.44, +5.28], 净门洞 [-1.15, +3.05] >= 3.5m)
    # 检查南立面 y ≈ -16.5 在 x in [-1.0, +2.9], z in [0.2, 2.4] 无闭合固定玻璃/墙挡住入口中心
    mw = sh.matrix_world
    blocked = 0
    for p in sh.data.polygons:
        c = mw @ p.center
        if -16.70 < c.y < -16.30 and -0.85 < c.x < 2.75 and 0.25 < c.z < 2.40:
            blocked += 1
    chk.check(blocked == 0, "B.EntranceMatch", "south_portal_center_blocked_faces=%d (aligned to v18 x[-3.44,5.28])" % blocked)


# ---------------------------------------------------------------------------
# C. Ergonomics, Aisles & 0.9m Character Navigation
# ---------------------------------------------------------------------------

def check_ergonomics_and_nav(chk):
    print("---- C. 过道、坐姿与 0.9m 宽角色通行 ----")
    bpy.context.view_layer.update()
    hall = [o for o in bpy.data.collections["Hall"].objects if o.type == "MESH"]
    by = {o.name: (o, world_bbox(o)) for o in hall}

    tables = [(k, v[1], (v[1][0], v[1][1], v[1][3], v[1][4])) for k, v in sorted(by.items()) if k.startswith("Hall_Table_")]
    cols = [(k, v[1], (v[1][0], v[1][1], v[1][3], v[1][4])) for k, v in sorted(by.items()) if k.startswith("Hall_Col_")]
    rails = [(k, v[1], (v[1][0], v[1][1], v[1][3], v[1][4])) for k, v in sorted(by.items()) if k.startswith("Hall_Rail_")]
    wins = [(k, v[1], (v[1][0], v[1][1], v[1][3], v[1][4])) for k, v in sorted(by.items()) if k.startswith("Hall_Win_")]
    misc = [(k, v[1], (v[1][0], v[1][1], v[1][3], v[1][4])) for k, v in sorted(by.items())
            if k.startswith(("Hall_SoupTable", "Hall_HandWash", "Hall_DishWash", "Hall_DishReturn", "Hall_Rail_", "Hall_NoticeBoard"))]
    furn = tables + cols + misc

    # 1) 零重叠
    overlaps = []
    for i in range(len(furn)):
        for j in range(i + 1, len(furn)):
            a = furn[i][2]; b = furn[j][2]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 1e-3 and oy > 1e-3:
                overlaps.append((furn[i][0], furn[j][0]))
    chk.check(len(overlaps) == 0, "C.NoOverlap", "overlapping_pairs=%s" % overlaps[:4])

    # 2) 餐桌间过道 >= 1.10m + 排队通道 >= 1.10m + 靠窗通道 >= 1.10m
    min_tgap = 99.0; min_tpair = None
    for i in range(len(tables)):
        for j in range(i + 1, len(tables)):
            a = tables[i][2]; b = tables[j][2]
            dx, dy = rect_gap(a, b)
            x_ov = min(a[2], b[2]) - max(a[0], b[0]) > 1e-3
            y_ov = min(a[3], b[3]) - max(a[1], b[1]) > 1e-3
            if x_ov and not y_ov and dy < min_tgap:
                min_tgap = dy; min_tpair = (tables[i][0], tables[j][0])
            if y_ov and not x_ov and dx < min_tgap:
                min_tgap = dx; min_tpair = (tables[i][0], tables[j][0])

    # 窗口台沿 -> 栏杆排队通道 & 末列桌 -> 栏杆通道
    win_min_x = min(w[2][0] for w in wins)
    rail_max_x = max(r[2][2] for r in rails)
    rail_min_x = min(r[2][0] for r in rails)
    tbl_max_x = max(t[2][2] for t in tables)
    queue_lane = win_min_x - rail_max_x
    back_walk = rail_min_x - tbl_max_x

    # 餐桌到弧形外墙最小净距
    min_wall_gap = 99.0
    for nm, bb, r in tables:
        for cx, cy in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])):
            d = min(dist_pt_seg(cx, cy, *HALL_POLY[i], *HALL_POLY[(i + 1) % len(HALL_POLY)]) for i in range(len(HALL_POLY))) - 0.16
            min_wall_gap = min(min_wall_gap, d)

    aisle_ok = (min_tgap >= 1.10 - 1e-3 and queue_lane >= 1.10 - 1e-3 and back_walk >= 1.10 - 1e-3 and min_wall_gap >= 1.10 - 1e-3)
    chk.check(aisle_ok, "C.Aisles",
              "table_gap=%.3fm (%s) queue_lane=%.3fm back_walk=%.3fm wall_gap=%.3fm (all >=1.10m)"
              % (min_tgap, min_tpair, queue_lane, back_walk, min_wall_gap))

    # 3) 柱周净宽 >= 1.10m
    min_col_gap = 99.0; col_info = None
    for cname, _, cr in cols:
        for oname, _, r in tables + misc:
            dx, dy = rect_gap(cr, r)
            x_ov = min(cr[2], r[2]) - max(cr[0], r[0]) > 1e-3
            y_ov = min(cr[3], r[3]) - max(cr[1], r[1]) > 1e-3
            g = dy if (x_ov and not y_ov) else (dx if (y_ov and not x_ov) else math.hypot(dx, dy))
            if g < min_col_gap:
                min_col_gap = g; col_info = (cname, oname)
    chk.check(min_col_gap >= 1.10 - 1e-3, "C.ColumnClearance",
              "min_col_gap=%.3fm (%s, >=1.10m)" % (min_col_gap, col_info))

    # 4) 0.9m 宽角色坐姿人体工学检查（Mod_Table_6P）
    tbl_proto = bpy.data.objects["Mod_Table_6P"]
    seats = islands_by_mat(tbl_proto.data, {"Mat_Plastic_Aged"})
    tops = islands_by_mat(tbl_proto.data, {"Mat_Steel_Table"})
    seat_ok = False; seat_msg = "missing seats/top"
    if len(seats) == 6 and len(tops) >= 1:
        top_bb = tops[0]["bbox"]
        seat_z_max = max(s["bbox"][5] for s in seats)
        knee_clear = top_bb[2] - seat_z_max
        # 桌沿到座前沿水平间隙
        gaps = [min(abs(s["bbox"][1] - top_bb[4]), abs(top_bb[1] - s["bbox"][4])) for s in seats]
        min_sgap = min(gaps)
        # 同侧三座中心间距
        pos_y = sorted((0.5 * (s["bbox"][0] + s["bbox"][3])) for s in seats if s["bbox"][1] > 0)
        pitch = min(b - a for a, b in zip(pos_y[:-1], pos_y[1:])) if len(pos_y) == 3 else 0.0
        seat_ok = (0.42 <= seat_z_max <= 0.50 and knee_clear >= 0.22 and min_sgap >= 0.16 and pitch >= 0.75)
        seat_msg = "seats=6 z=%.3fm knee=%.3fm edge_gap=%.3fm pitch=%.3fm" % (seat_z_max, knee_clear, min_sgap, pitch)
    chk.check(seat_ok, "C.TableSeating", seat_msg)

    # 5) 0.90m 直径角色 2D 栅格 BFS 全厅可达性实测（从南主入口出发，半径 r=0.45m 膨胀障碍物）
    res = 0.12
    x0, x1, y0, y1 = -19.6, 5.6, -16.7, 15.8
    nx = int((x1 - x0) / res) + 1
    ny = int((y1 - y0) / res) + 1
    rad = 0.45  # 0.90m 宽角色半径
    free = np.zeros((ny, nx), dtype=bool)
    # 有效室内边界（x <= 3.16 为就餐与队列区，南端入口区 y < -10.2 延伸到 x=5.35）
    for iy in range(ny):
        wy = y0 + iy * res
        for ix in range(nx):
            wx = x0 + ix * res
            if not pt_in_poly(wx, wy, HALL_POLY):
                continue
            # 距外墙 >= 0.16 + rad
            dwall = min(dist_pt_seg(wx, wy, *HALL_POLY[k], *HALL_POLY[(k + 1) % len(HALL_POLY)]) for k in range(len(HALL_POLY)))
            if dwall < 0.16 + rad:
                continue
            # 不进入打饭隔墙/后厨（y >= -10.2 时 x <= 3.15 - rad）
            if wy > -10.2 - rad and wx > 3.16 - rad:
                continue
            free[iy, ix] = True

    # 减去所有碰撞代理与家具（含可能由 mutate 加入的临时阻挡物）
    obstacles = list(furn)
    for o in hall:
        if o.name.startswith("Mut_Blocker"):
            bb = world_bbox(o)
            obstacles.append((o.name, bb, (bb[0], bb[1], bb[3], bb[4])))
    for _, _, r in obstacles:
        ix0 = max(0, int((r[0] - rad - x0) / res))
        ix1 = min(nx - 1, int((r[2] + rad - x0) / res))
        iy0 = max(0, int((r[1] - rad - y0) / res))
        iy1 = min(ny - 1, int((r[3] + rad - y0) / res))
        free[iy0:iy1 + 1, ix0:ix1 + 1] = False

    def to_cell(wx, wy):
        return int(round((wx - x0) / res)), int(round((wy - y0) / res))

    sx, sy = to_cell(0.95, -15.4)
    vis = np.zeros_like(free)
    if 0 <= sx < nx and 0 <= sy < ny and free[sy, sx]:
        q = deque([(sx, sy)])
        vis[sy, sx] = True
        while q:
            cx, cy = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ux, uy = cx + dx, cy + dy
                if 0 <= ux < nx and 0 <= uy < ny and free[uy, ux] and not vis[uy, ux]:
                    vis[uy, ux] = True
                    q.append((ux, uy))

    # 关键可达目标点：4 个打饭窗口队列前、汤台前、洗手池前、洗碗槽前、回收台前、靠窗区、每张餐桌南北过道
    targets = [
        ("Win1_Queue", (2.40, -3.6)), ("Win2_Queue", (2.40, -1.2)),
        ("Win3_Queue", (2.40,  1.2)), ("Win4_Queue", (2.40,  3.6)),
        ("SoupTable",  (1.80, -7.2)), ("HandWash",   (3.80, -12.2)),
        ("DishWash",   (-3.2, 14.0)), ("DishReturn", (1.60,  8.4)),
        ("WestWindow", (-17.5, -1.5)),
    ]
    for nm, _, r in tables:
        targets.append((nm, (0.5 * (r[0] + r[2]), r[1] - 0.60)))
    unreach = []
    for tname, (tx, ty) in targets:
        cx, cy = to_cell(tx, ty)
        # 在半径 0.25m 内只要有可达格即可
        hit = False
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                ux, uy = cx + dx, cy + dy
                if 0 <= ux < nx and 0 <= uy < ny and vis[uy, ux]:
                    hit = True
                    break
            if hit:
                break
        if not hit:
            unreach.append(tname)
    chk.check(len(unreach) == 0, "C.NavGrid09m",
              "0.9m_char_reachable=%d/%d unreachable=%s" % (len(targets) - len(unreach), len(targets), unreach[:5]))


# ---------------------------------------------------------------------------
# D. Hero Food (Zero Float!), Blue Lid, Serving Window Lamps & Trays
# ---------------------------------------------------------------------------

def check_food_and_fixtures(chk):
    print("---- D. 饭菜零悬空、蓝盖饭盒与窗口灯罩/方盘 ----")
    small = {o.name: o for o in bpy.data.collections["SmallProps"].objects if o.type == "MESH"}

    # 1) 每道菜所有食物分块严格落地/贴底层（绝无悬空彩球）
    floats = []
    for nm in ("Prop_Dish_ChickenLeg", "Prop_Dish_TomatoEgg", "Prop_Dish_WaterSpinach",
               "Prop_Dish_SteamedEgg", "Prop_Dish_BraisedTofu", "Prop_Dish_Rice", "Prop_Dish_Soup"):
        ob = small[nm]
        cer = islands_by_mat(ob.data, {"Mat_Ceramic"})
        food = islands_by_mat(ob.data, {"Mat_Food_Glossy", "Mat_Food_Matte"})
        if not cer or not food:
            floats.append((nm, "MISSING_GEOM"))
            continue
        # 按 z_min 升序检查每一块是否与盘底或下方食物块接触（允许误差 0.006m）
        base_z_top = cer[0]["bbox"][5]
        plate_well_z = 0.022 if "Bowl" not in nm else 0.050
        food.sort(key=lambda it: it["bbox"][2])
        supported = []
        for idx, it in enumerate(food):
            z0 = it["bbox"][2]
            if z0 <= plate_well_z + 0.010:
                supported.append(it)
                continue
            # 必须水平投影重叠且 z0 <= 下方某支撑块的 z1 + 0.005
            ok_sup = False
            for s in supported:
                ox = min(it["bbox"][3], s["bbox"][3]) - max(it["bbox"][0], s["bbox"][0])
                oy = min(it["bbox"][4], s["bbox"][4]) - max(it["bbox"][1], s["bbox"][1])
                if ox > -0.015 and oy > -0.015 and z0 <= s["bbox"][5] + 0.006:
                    ok_sup = True
                    break
            if not ok_sup:
                floats.append((nm, idx, round(z0, 4)))
            else:
                supported.append(it)
    chk.check(len(floats) == 0, "D.FoodNoFloat", "floating_food_islands=%s" % floats[:5])

    # 2) 不锈钢饭盒 + 独立蓝色塑料盖
    box_ob = small.get("Prop_Lunchbox_Full")
    lid_ob = small.get("Prop_Lunchbox_Lid")
    lid_ok = False; lid_info = "missing"
    if box_ob and lid_ob and box_ob != lid_ob:
        has_blue = len(islands_by_mat(lid_ob.data, {"Mat_LidBlue"})) >= 1
        has_steel = len(islands_by_mat(box_ob.data, {"Mat_Steel_Clean"})) >= 1
        dist_xy = math.hypot(lid_ob.location.x - box_ob.location.x, lid_ob.location.y - box_ob.location.y)
        lid_ok = has_blue and has_steel and dist_xy < 0.02 and 0.04 <= lid_ob.location.z <= 0.075
        lid_info = "separate_obj=True blue=%s steel=%s seated_z=%.3f" % (has_blue, has_steel, lid_ob.location.z)
    chk.check(lid_ok, "D.LunchboxBlueLid", lid_info)

    # 3) 打饭窗口：有厚度金属灯罩 + 实体吊杆 + 内嵌发光体 + 菜盆起伏 >= 0.045m + 打菜勺
    win = bpy.data.objects["Mod_Window_2.4m_W2"]
    me = win.data
    shades = [it for it in islands_by_mat(me, {"Mat_FrameDark"}) if it["bbox"][2] < 1.55 and it["bbox"][5] > 1.45]
    bulbs = islands_by_mat(me, {"Mat_Emit_Heat"})
    rods = [it for it in islands_by_mat(me, {"Mat_Steel_Clean"}) if (it["bbox"][5] - it["bbox"][2]) > 0.85 and it["bbox"][1] > 0.50]
    foods = islands_by_mat(me, {"Mat_Food_Glossy", "Mat_Food_Matte"})
    food_z0 = min((it["bbox"][2] for it in foods), default=0.0)
    food_z1 = max((it["bbox"][5] for it in foods), default=0.0)
    relief = food_z1 - food_z0
    win_ok = (len(shades) >= 3 and len(bulbs) >= 3 and len(rods) >= 3 and relief >= 0.045)
    chk.check(win_ok, "D.WindowLampAndTrays",
              "metal_shades=%d heat_bulbs=%d rods=%d tray_food_relief=%.3fm" % (len(shades), len(bulbs), len(rods), relief))


# ---------------------------------------------------------------------------
# E. Text Atlas & No Fabrication
# ---------------------------------------------------------------------------

def check_text_and_signage(chk):
    print("---- E. 中文标识清晰度与无编造核查 ----")
    man_path = os.path.join(DIR, "text_atlas_manifest.json")
    if not os.path.isfile(man_path):
        chk.check(False, "E.TextAtlas", "missing text_atlas_manifest.json")
        return
    man = json.load(open(man_path, encoding="utf-8"))
    all_texts = [ln["text"] for ln in man.get("atlas_lines", []) + man.get("tv_lines", [])]
    joined = "\n".join(all_texts)

    missing_txt = [t for t in REQUIRED_TEXTS if t not in joined]
    # 从 blend 内已加载的 tex_text_atlas.png 检查每个区域像素确有文字对比（能检测被涂掉的 mutation）
    img = bpy.data.images.get("tex_text_atlas.png")
    blank_regs = []
    if img is not None:
        w, h = img.size
        arr = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        arr = arr.reshape(h, w, 4)[::-1, :, :3]
        for rk, (x0, y0, x1, y1) in man["regions"].items():
            patch = arr[y0 + 14:y1 - 14, x0 + 14:x1 - 14, :]
            if patch.size == 0:
                continue
            std = float(np.std(patch))
            if std < 0.03:
                blank_regs.append((rk, round(std, 4)))
    chk.check(len(missing_txt) == 0 and len(blank_regs) == 0, "E.TextAtlas",
              "lines=%d missing=%s blank_regions=%s" % (len(all_texts), missing_txt[:4], blank_regs[:4]))

    bad_words = [w for w in FORBIDDEN_WORDS if w in joined]
    chk.check(len(bad_words) == 0, "E.NoFabrication", "forbidden_hits=%s" % bad_words)


# ---------------------------------------------------------------------------
# F. Topology & Collision Boxes
# ---------------------------------------------------------------------------

def check_topology_and_collision(chk):
    print("---- F. 拓扑法线与简单碰撞体 ----")
    bad_topo = []
    for cname in ("Modules", "SmallProps"):
        for o in bpy.data.collections[cname].objects:
            if o.type != "MESH" or o.name.endswith("_far"):
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            degen = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
            # 闭合体体积检查
            visited = set(); inv = 0
            for f in bm.faces:
                if f in visited:
                    continue
                q = deque([f]); visited.add(f); comp = []
                while q:
                    cur = q.popleft(); comp.append(cur)
                    for e in cur.edges:
                        for nf in e.link_faces:
                            if nf not in visited:
                                visited.add(nf); q.append(nf)
                # 只对闭合流形壳检查有向体积
                if all(len(e.link_faces) == 2 for cf in comp for e in cf.edges):
                    vs = {v for cf in comp for v in cf.verts}
                    org = sum((v.co for v in vs), Vector((0, 0, 0))) / max(len(vs), 1)
                    vol = 0.0
                    for cf in comp:
                        v0 = cf.verts[0].co - org
                        for k in range(1, len(cf.verts) - 1):
                            vol += v0.dot((cf.verts[k].co - org).cross(cf.verts[k + 1].co - org)) / 6.0
                    if vol <= 1e-11:
                        inv += 1
            bm.free()
            if degen > 0 or inv > 0:
                bad_topo.append((o.name, degen, inv))
    chk.check(len(bad_topo) == 0, "F.Topology", "bad_meshes=%s" % bad_topo[:5])

    coll = bpy.data.collections.get("Collision")
    if coll is None:
        chk.check(False, "F.CollisionBoxes", "missing Collision collection")
        return
    boxes = {o.name: o for o in coll.objects if o.type == "MESH"}
    hall = {o.name: o for o in bpy.data.collections["Hall"].objects if o.type == "MESH"}
    prefix = ("Hall_Table_", "Hall_Col_", "Hall_SoupTable", "Hall_HandWash", "Hall_DishWash",
              "Hall_DishReturn", "Hall_Rail_", "Hall_NoticeBoard")
    need = sorted(k for k in hall if k.startswith(prefix))
    missing = [n for n in need if ("col_" + n[5:]) not in boxes]
    bad_box = []
    for n in need:
        cob = boxes.get("col_" + n[5:])
        if cob is None:
            continue
        if len(cob.data.vertices) != 8 or tri_count(cob.data) != 12 or not cob.hide_render:
            bad_box.append(cob.name)
            continue
        bb = world_bbox(hall[n]); cb = world_bbox(cob)
        if any(abs(bb[i] - cb[i]) > 5e-3 for i in range(6)):
            bad_box.append(cob.name + "(fit)")
    ok = (len(missing) == 0 and len(bad_box) == 0 and bool(coll.hide_render) and len(need) >= 35)
    chk.check(ok, "F.CollisionBoxes",
              "col_boxes=%d need=%d missing=%s bad=%s hide_render=%s"
              % (len(boxes), len(need), missing[:4], bad_box[:4], coll.hide_render))


def run_all():
    chk = Checker()
    print("=" * 76)
    print("CANTEEN2 CHECK | blend=%s" % bpy.data.filepath)
    print("=" * 76)
    check_deliverables_and_budgets(chk)
    check_architecture(chk)
    check_ergonomics_and_nav(chk)
    check_food_and_fixtures(chk)
    check_text_and_signage(chk)
    check_topology_and_collision(chk)
    print("=" * 76)
    if chk.fails:
        print("OVERALL: FAIL (%d passed, %d failed)" % (chk.passes, len(chk.fails)))
        for c, d in chk.fails:
            print("  -> [%s] %s" % (c, d))
        return chk, False
    print("OVERALL: PASS (%d checks passed, 0 failed)" % chk.passes)
    return chk, True


# ---------------------------------------------------------------------------
# 故意改坏测试（--mutate=1..10）
# ---------------------------------------------------------------------------

def _mut_mesh(name, fn):
    ob = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    fn(bm)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def apply_mutation(case):
    if case == 1:  # 把一张餐桌横移 0.9m -> 过道 < 1.1m
        bpy.data.objects["Hall_Table_R3_C2"].location.x += 0.90
        return "C.Aisles"
    if case == 2:  # 细分餐桌网格 -> 整厅超 45000 三角面
        def f(bm):
            bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
        _mut_mesh("Mod_Table_6P", f)
        return "A.HallTriBudget"
    if case == 3:  # 细分鸡腿 -> 单份菜超 900 三角面
        def f(bm):
            bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
        _mut_mesh("Prop_Dish_ChickenLeg", f)
        return "A.FoodTriBudget"
    if case == 4:  # 番茄炒蛋远景版替换成主网格 -> 超 1/4
        bpy.data.objects["Prop_Dish_TomatoEgg_far"].data = bpy.data.objects["Prop_Dish_TomatoEgg"].data
        return "A.FarLOD"
    if case == 5:  # 把番茄炒蛋里最高的一块菜向上抬高 3cm -> 制造悬空
        def f(bm):
            bm.faces.ensure_lookup_table()
            top_f = max(bm.faces, key=lambda fc: fc.calc_center_median().z)
            q = deque([top_f]); seen = {top_f}; verts = set()
            while q:
                cur = q.popleft()
                for v in cur.verts:
                    verts.add(v)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf not in seen:
                            seen.add(nf); q.append(nf)
            for v in verts:
                v.co.z += 0.035
        _mut_mesh("Prop_Dish_TomatoEgg", f)
        return "D.FoodNoFloat"
    if case == 6:  # 多加 3 个材质 -> 超 18
        for i in range(3):
            bpy.data.materials.new("Mat_MutExtra_%d" % i)
        return "A.Materials"
    if case == 7:  # 多加 1 张贴图 -> 超 5
        bpy.data.images.new("tex_mut_extra.png", 64, 64)
        return "A.Textures"
    if case == 8:  # 删掉一个碰撞代理方块
        c = bpy.data.collections["Collision"]
        bpy.data.objects.remove(c.objects[0])
        return "F.CollisionBoxes"
    if case == 9:  # 涂掉价目牌文字区域
        man = json.load(open(os.path.join(DIR, "text_atlas_manifest.json"), encoding="utf-8"))
        x0, y0, x1, y1 = man["regions"]["board_price"]
        img = bpy.data.images["tex_text_atlas.png"]
        w, h = img.size
        arr = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        arr = arr.reshape(h, w, 4)
        arr[h - y1 + 10:h - y0 - 10, x0 + 10:x1 - 10, :3] = 0.85
        img.pixels.foreach_set(arr.ravel())
        img.update()
        return "E.TextAtlas"
    if case == 10:  # 横断入口大厅摆设宽障，彻底堵住 0.9m 角色从南主入口进入就餐区
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(22.0, 0.8, 2.0), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(-4.5, -13.6, 1.0), verts=bm.verts)
        me = bpy.data.meshes.new("Mut_Blocker_Mesh")
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("Mut_Blocker", me)
        bpy.data.collections["Hall"].objects.link(ob)
        return "C.NavGrid09m"
    raise ValueError("unknown mutation %s" % case)


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []
    mut = None
    for a in args:
        if a.startswith("--mutate="):
            mut = int(a.split("=", 1)[1])
    if mut is not None:
        expect = apply_mutation(mut)
        chk, passed = run_all()
        detected = chk.failed_with(expect)
        print("MUTATION %d -> expect fail '%s': %s" % (mut, expect, "DETECTED" if detected else "NOT DETECTED"))
        sys.exit(0 if (detected and not passed) else 1)
    chk, passed = run_all()
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
