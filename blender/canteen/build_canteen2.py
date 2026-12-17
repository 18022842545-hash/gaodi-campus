"""
build_canteen2.py — 抱朴园一楼圆厅饭堂内景（贴合 v18 外壳，Blender 5.3 Python）

产出（全部位于本目录 blender/canteen）：
  textures/tex_floor_tile.png   1024x1024 防滑地砖（含拖痕、微污与砖缝）
  textures/tex_table_steel.png  1024x1024 拉丝不锈钢桌面（含细划痕与水渍）
  textures/tex_food_atlas.png   2048x2048 实感饭菜纹理图集（鸡皮/番茄蛋/空心菜/蒸蛋/红烧豆腐/米粒/例汤）
  textures/tex_text_atlas.png   2048x2048 中文标识图集（菜名/窗口/设施/宣传栏/横幅/价目牌/值日表/饭卡）
  textures/tex_tv_cctv.png      1024x576  明厨亮灶后厨直播图
  text_atlas_manifest.json      文字核对清单
  canteen2.blend / canteen2.glb
  render_eye_window.png         1600x900 人眼高度大厅（朝窗）
  render_eye_counter.png        1600x900 人眼高度大厅（朝打饭口）
  render_window_closeup.png     1600x900 打饭窗口近景
  render_food_grid.png          1600x900 每道菜与饭盒特写 4x2 拼图
  render_topdown_roofoff.png    1600x900 拆顶俯视

坐标系与套合：
  Z 向上，单位米，+Y 朝北，+X 朝东；原点 (0,0,0) = v18 抱朴园圆厅中心地面 (345.10, 84.63, 0.0)。
  直接平移 (+345.10, +84.63, 0.0) 即可与 work/v18/canteen18.py 外壳精确套合。
  一楼外壳层高 4.28 * 1.136 = 4.862 m，室内净高取 4.30 m（顶板梁底 3.92 m）。
"""
import glob
import json
import math
import os
import random
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:
    for _c in glob.glob(os.path.expanduser("~/AppData/Roaming/Python/Python3*/site-packages")):
        if _c not in sys.path:
            sys.path.append(_c)
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_FILES = {
    "msyhbd": "C:/Windows/Fonts/msyhbd.ttc",
    "msyh": "C:/Windows/Fonts/msyh.ttc",
}
ATLAS_W = 2048
ATLAS_H = 2048
FOOD_W = 2048
FOOD_H = 2048

# =============================================================================
# 0. v18 抱朴园圆厅精确外轮廓与尺寸常量
# =============================================================================
# 来源于 work/ref/footprints.json ways[7]['xy'] v5..v13，平移 (-345.10, -84.63)
V18_ORIGIN = (345.10, 84.63, 0.0)
ARC_OUTER = [
    (-8.15,  15.79),  # v5  西北交界
    (-15.07, 11.28),  # v6
    (-18.03,  7.00),  # v7
    (-19.51,  1.12),  # v8  正西顶点
    (-19.10, -4.23),  # v9
    (-16.82, -10.11), # v10
    (-13.19, -14.39), # v11
    (-9.29, -16.66),  # v12 西南转角
    ( 5.51, -16.65),  # v13 东南入口端（接东侧附楼）
]
HALL_POLY = ARC_OUTER + [(5.51, 15.79)]

# 净高与外窗标高（依据 canteen18.py 4.28*1.136=4.862m 推算室内净高 4.30m）
H_CEIL = 4.30
H_BEAM_BOT = 3.92
H_TRANSOM = 3.46
WALL_INSET = 0.16  # 内幕墙略缩进于 v18 外壳内侧，避免套合穿插

# 南向主入口（与 canteen18.py seg12 portal: u=m+2.811, width=8.72 精确对齐）
# seg12: (-9.29,-16.66) -> (5.51,-16.65), portal x in [-3.44, +5.28], center x=+0.92
PORTAL_X0 = -3.44
PORTAL_X1 = 5.28
DOOR_X0 = -1.15
DOOR_X1 = 3.05

# 东侧打饭隔墙位置（厨房服务带 x in [3.40, 5.51]）
SERVE_X = 3.40
SERVE_Y0 = -4.80
SERVE_Y1 = 4.80

# 餐桌与内柱坐标（保证所有通道与柱周净宽 >= 1.25m，远超 1.1m 要求，适合 0.9m 宽角色通行与就座）
TABLE_XS = [-15.5, -10.1, -6.5, -1.1]
TABLE_YS = [-10.5, -7.2, -3.9, 0.7, 4.0, 7.3, 10.6]
INTERIOR_COLS = [
    (-12.80, -8.85), (-12.80, -1.60), (-12.80, 5.65),
    (-3.80,  -8.85), (-3.80,  -1.60), (-3.80,  5.65),
]


def lin(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def scale_col(c, f):
    return tuple(min(1.0, max(0.0, x * f)) for x in c)


# 略旧、自然褪色一点的饭堂椅面与塑料色板（避免过饱和新玩具感）
P_TEAL = lin("3e7e77")
P_ORANGE = lin("c67746")
P_YELLOW = lin("c9ab55")
P_BLUE = lin("4a749e")
P_RED = lin("a94d44")
P_GREEN = lin("558559")
P_GREEN_DARK = lin("2d5944")
P_BELT = lin("a8322c")
P_BLUEBLADE = lin("6e9ab3")
P_BOARDDARK = lin("2b4d3e")
P_CHOP = lin("6a3a22")
P_BASIN = lin("48545e")
P_BIN = lin("3e7d53")
P_SCREEN = lin("6ac7b8")
P_KEYPAD = lin("34404a")
P_SPEAKER = lin("2a2f34")
P_LED = lin("38c870")
P_SOAP = lin("cfa949")
P_CONDUIT = lin("cfc9bc")
P_MAT_RED = lin("8a2b25")

# 菜品颜色（搭配 tex_food_atlas 使用，浓郁真实饭堂菜色，拒绝漂白粉彩）
F_WHITE = (1.0, 1.0, 1.0)
F_RICE = lin("efeae0")
F_RICE2 = lin("dfd7c4")
F_STEM = lin("639432")
F_LEAF = lin("204f1a")
F_LEAF2 = lin("306623")
F_GARLIC = lin("ebdfba")
F_EGG = lin("ffea78")
F_EGG2 = lin("f7d452")
F_CUSTARD = lin("ebd078")
F_TOMATO = lin("c22412")
F_TOMATO_PULP = lin("e34222")
F_SAUCE_TOM = lin("d44018")
F_CHICK_SKIN = lin("cf762b")
F_CHICK_DARK = lin("8c3e12")
F_CHICK_MEAT = lin("d6b28c")
F_BONE = lin("f0e6ce")
F_TOFU_CRUST = lin("bd722a")
F_TOFU_SIDE = lin("e3be7d")
F_GRAVY = lin("5c2a0c")
F_SCALLION = lin("3a8526")
F_CHILI = lin("cf2919")
F_SOUP = lin("d4ab55")
F_SEAWEED = lin("101c12")
F_SCRAP = lin("6b502a")
F_SCRAP2 = lin("3d5922")

DISH_KEYS = [
    "dish_baifan", "dish_kongxincai", "dish_zhengdan",
    "dish_fanqiechaodan", "dish_jitui", "dish_doufu",
]
DISH_TEXT = {
    "dish_baifan": "白饭",
    "dish_kongxincai": "炒空心菜",
    "dish_zhengdan": "蒸蛋",
    "dish_fanqiechaodan": "番茄炒蛋",
    "dish_jitui": "卤鸡腿",
    "dish_doufu": "红烧豆腐",
}
WINDOW_DISHES = {
    1: ["dish_baifan", "dish_kongxincai", "dish_zhengdan"],
    2: ["dish_baifan", "dish_fanqiechaodan", "dish_jitui"],
    3: ["dish_baifan", "dish_doufu", "dish_kongxincai"],
    4: ["dish_baifan", "dish_jitui", "dish_fanqiechaodan"],
}
WIN_KEYS = {1: "win_1", 2: "win_2", 3: "win_3", 4: "win_4"}

# =============================================================================
# 1. TEXTURES (5 张，最大 2048，全部程序化绘制)
# =============================================================================

_font_cache = {}


def get_font(key, size):
    k = (key, size)
    if k not in _font_cache:
        _font_cache[k] = ImageFont.truetype(FONT_FILES[key], size)
    return _font_cache[k]


def tile_noise(n, grid, rng):
    g = rng.random((grid, grid)).astype(np.float32)
    ys = np.linspace(0, grid, n, endpoint=False)
    xs = ys.copy()
    yi = np.floor(ys).astype(int)
    yf = (ys - yi).astype(np.float32)
    yf = yf * yf * (3.0 - 2.0 * yf)
    xi = np.floor(xs).astype(int)
    xf = (xs - xi).astype(np.float32)
    xf = xf * xf * (3.0 - 2.0 * xf)
    y0 = yi % grid
    y1 = (yi + 1) % grid
    x0 = xi % grid
    x1 = (xi + 1) % grid
    a = g[np.ix_(y0, x0)] * (1.0 - xf)[None, :] + g[np.ix_(y0, x1)] * xf[None, :]
    b = g[np.ix_(y1, x0)] * (1.0 - xf)[None, :] + g[np.ix_(y1, x1)] * xf[None, :]
    return a * (1.0 - yf)[:, None] + b * yf[:, None]


def make_floor_texture(path, n=1024):
    """Tex 1 (1024x1024): 2x2 块 600mm 地砖，含微水磨石颗粒、灰缝与轻微拖地弧形拖痕（同时驱动粗度微反光）。"""
    rng = np.random.default_rng(20261218)
    half = n // 2
    tile_a = np.array([0.825, 0.808, 0.762], np.float32)
    tile_b = np.array([0.790, 0.774, 0.728], np.float32)
    img = np.zeros((n, n, 3), np.float32)
    for ty in range(2):
        for tx in range(2):
            img[ty * half:(ty + 1) * half, tx * half:(tx + 1) * half] = tile_a if (tx + ty) % 2 == 0 else tile_b

    # 大中小尺度轻微色差
    mott = (
        0.042 * (tile_noise(n, 8, rng) - 0.5)
        + 0.028 * (tile_noise(n, 24, rng) - 0.5)
        + 0.018 * (tile_noise(n, 64, rng) - 0.5)
    )
    img += mott[..., None]

    # 水磨石小颗粒
    chip_cols = [(0.66, 0.64, 0.59), (0.90, 0.89, 0.85), (0.75, 0.70, 0.61), (0.58, 0.57, 0.54)]
    yy, xx = np.mgrid[-4:5, -4:5]
    for _ in range(3200):
        cx = rng.integers(0, n)
        cy = rng.integers(0, n)
        r = rng.uniform(1.0, 3.0)
        col = chip_cols[rng.integers(0, len(chip_cols))]
        alpha = rng.uniform(0.15, 0.42)
        m = (xx * xx + yy * yy) <= r * r
        ys = (cy + yy[m]) % n
        xs = (cx + xx[m]) % n
        img[ys, xs] = img[ys, xs] * (1.0 - alpha) + np.array(col, np.float32) * alpha

    # 轻微拖地弧形水拖痕（平铺连续的正弦波带 + 高频拉丝，亮度略提/略压形成光泽变化）
    gy, gx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = gx / n * 2.0 * math.pi
    v = gy / n * 2.0 * math.pi
    mop_wave = np.sin(2.0 * u + 0.8 * np.sin(v)) * np.cos(v - 0.5 * np.sin(2.0 * u))
    mop_fine = np.sin(14.0 * u + 4.0 * np.sin(v)) * 0.5 + 0.5
    mop_streak = np.clip((mop_wave * 0.5 + 0.5) * mop_fine, 0.0, 1.0)
    # 轻微偏亮/湿润拖痕（不过度脏乱）
    img = img * (0.975 + 0.048 * mop_streak[..., None])

    # 砖缝（清晰但不死黑）
    grout = np.array([0.48, 0.465, 0.435], np.float32)
    gline = [0, 1, 2, n - 2, n - 1, half - 2, half - 1, half, half + 1, half + 2]
    for idx in gline:
        img[idx, :, :] = img[idx, :, :] * 0.22 + grout * 0.78
        img[:, idx, :] = img[:, idx, :] * 0.22 + grout * 0.78
    # 缝边微暗（日常拖地水渍积灰）
    for d, fac in ((3, 0.935), (4, 0.955), (5, 0.975)):
        for idx in (d, half - d, half + d, n - d):
            img[idx, :, :] *= fac
            img[:, idx, :] *= fac

    arr = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(path)
    return path


def make_table_steel_texture(path, n=1024):
    """Tex 2 (1024x1024): 拉丝不锈钢桌面贴图，含横向细拉丝、若干使用划痕与 4 处淡茶/水渍圈。"""
    rng = np.random.default_rng(20261219)
    # 基础拉丝金属灰（略带暖反射基调）
    base = np.full((n, n, 3), [0.76, 0.775, 0.785], np.float32)
    # 横向细腻拉丝纹
    row_var = rng.normal(0.0, 0.022, (n, 1, 1)).astype(np.float32)
    fine_x = (tile_noise(n, 16, rng) - 0.5) * 0.032
    fine_y = (tile_noise(n, 64, rng) - 0.5) * 0.024
    # 沿 X 拉伸拉丝
    streak = tile_noise(n, 8, rng) * 0.5 + tile_noise(n, 32, rng) * 0.5
    base += row_var + (fine_x + fine_y)[..., None] + (streak - 0.5)[..., None] * 0.035

    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")

    # 使用细划痕（细微、克制，不显破烂）
    for _ in range(95):
        x0 = rng.integers(0, n)
        y0 = rng.integers(0, n)
        ang = rng.uniform(-0.55, 0.55) if rng.random() < 0.7 else rng.uniform(-math.pi, math.pi)
        length = rng.uniform(22, 130)
        x1 = x0 + math.cos(ang) * length
        y1 = y0 + math.sin(ang) * length
        bright = rng.random() < 0.55
        col = (232, 236, 240, int(rng.uniform(28, 65))) if bright else (120, 126, 132, int(rng.uniform(24, 52)))
        d.line([(x0, y0), (x1, y1)], fill=col, width=1)

    # 几处轻微水渍/碗底水圈（适度，不脏乱）
    stains = [
        (240, 310, 54, 48, (150, 145, 132, 34)),
        (690, 260, 42, 42, (162, 155, 140, 28)),
        (520, 680, 66, 56, (148, 144, 134, 30)),
        (810, 740, 36, 34, (158, 150, 138, 26)),
    ]
    for cx, cy, rx, ry, col in stains:
        # 淡中心晕
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(col[0], col[1], col[2], col[3] // 2))
        # 较清晰外缘水环
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=col, width=3)
        d.ellipse([cx - rx + 4, cy - ry + 4, cx + rx - 4, cy + ry - 4],
                  outline=(215, 220, 222, 22), width=2)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(path)
    return path


# 饭菜纹理图集 2048x2048，分 4x2 格（每格 512x1024 -> 改为 4x2 均匀 512x512 上下两排，留余量）
# 实际布局：4 列 x 2 行，每格 512x512 放在 y=0..1024；y=1024..2048 放更大精细格
FOOD_REGIONS = {
    "chicken":  (0,    0,    1024, 1024),  # 油亮卤鸡皮（焦糖色+毛孔+油光）
    "rice":     (1024, 0,    2048, 1024),  # 晶莹颗粒白米饭
    "spinach":  (0,    1024, 512,  1536),  # 炒空心菜油绿叶脉
    "tomato":   (512,  1024, 1024, 1536),  # 番茄炒蛋浓汁与番茄肉
    "egg":      (1024, 1024, 1536, 1536),  # 炒蛋褶皱金黄纹理
    "custard":  (1536, 1024, 2048, 1536),  # 滑嫩蒸蛋与酱油香油纹
    "tofu":     (0,    1536, 1024, 2048),  # 红烧豆腐金黄焦壳与卤汁
    "soup":     (1024, 1536, 2048, 2048),  # 紫菜蛋花例汤汤面
}


def food_uv_rect(key):
    x0, y0, x1, y1 = FOOD_REGIONS[key]
    pad = 8.0
    return ((x0 + pad) / FOOD_W, 1.0 - (y1 - pad) / FOOD_H,
            (x1 - pad) / FOOD_W, 1.0 - (y0 + pad) / FOOD_H)


def make_food_atlas(path):
    """Tex 3 (2048x2048): 高精饭菜实感纹理图集。"""
    rng = np.random.default_rng(20261220)
    atlas = Image.new("RGB", (FOOD_W, FOOD_H), "#8a6a4a")

    def paste_np(key, arr_float):
        x0, y0, x1, y1 = FOOD_REGIONS[key]
        arr_u8 = (np.clip(arr_float, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
        im = Image.fromarray(arr_u8, "RGB").resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR)
        atlas.paste(im, (x0, y0))

    # 1) 卤鸡腿表皮（1024x1024）：深琥珀焦糖底色 + 浓郁老抽卤色斑 + 鸡皮毛孔纹理
    n = 512
    n1 = tile_noise(n, 6, rng)
    n2 = tile_noise(n, 20, rng)
    chick = np.zeros((n, n, 3), np.float32)
    base_c = np.array([0.48, 0.18, 0.055], np.float32)
    dark_c = np.array([0.22, 0.075, 0.022], np.float32)
    gold_c = np.array([0.70, 0.36, 0.10], np.float32)
    w_dark = np.clip((n1 - 0.32) * 1.5, 0.0, 1.0)[..., None]
    w_gold = np.clip((n2 - 0.52) * 1.6, 0.0, 1.0)[..., None]
    chick = base_c * (1.0 - w_dark) + dark_c * w_dark
    chick = chick * (1.0 - 0.50 * w_gold) + gold_c * (0.50 * w_gold)
    im_ch = Image.fromarray((np.clip(chick, 0, 1) * 255).astype(np.uint8), "RGB")
    dc = ImageDraw.Draw(im_ch, "RGBA")
    for _ in range(1600):
        px = int(rng.integers(0, n))
        py = int(rng.integers(0, n))
        r = int(rng.integers(1, 3))
        dc.ellipse([px - r, py - r, px + r, py + r], fill=(42, 14, 4, 85))
        dc.ellipse([px - r + 1, py - r + 1, px + r + 1, py + r + 1], fill=(205, 125, 48, 42))
    im_ch = im_ch.filter(ImageFilter.GaussianBlur(radius=0.5))
    x0, y0, x1, y1 = FOOD_REGIONS["chicken"]
    atlas.paste(im_ch.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    # 2) 白米饭（柔和暖灰米缝 + 饱满洁白米粒，配合球面 UV 与 Bump 颗颗分明且不发灰！）
    im_r = Image.new("RGB", (512, 512), "#cbc4b4")
    dr = ImageDraw.Draw(im_r, "RGBA")
    for _ in range(5200):
        cx = rng.uniform(0, 512)
        cy = rng.uniform(0, 512)
        ang = rng.uniform(0, math.pi)
        gl = rng.uniform(8.0, 12.5)
        gw = rng.uniform(4.0, 5.8)
        pts = []
        ca, sa = math.cos(ang), math.sin(ang)
        for k in range(8):
            th = 2.0 * math.pi * k / 8.0
            lx, ly = gl * 0.5 * math.cos(th), gw * 0.5 * math.sin(th)
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
        shade = int(rng.integers(236, 255))
        warm = int(rng.integers(1, 8))
        dr.polygon(pts, fill=(shade, shade - warm // 2, max(218, shade - warm - 6), 252),
                   outline=(168, 162, 148, 200))
        dr.ellipse([cx - 1.8, cy - 1.4, cx + 1.8, cy + 1.4], fill=(255, 255, 252, 210))
    x0, y0, x1, y1 = FOOD_REGIONS["rice"]
    atlas.paste(im_r.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    # 3) 炒空心菜叶脉纹理（油亮深绿+浅绿主脉）
    n = 256
    sp = np.zeros((n, n, 3), np.float32)
    ns1 = tile_noise(n, 8, rng)
    ns2 = tile_noise(n, 32, rng)
    sp[..., 0] = 0.09 + 0.11 * ns1 + 0.05 * ns2
    sp[..., 1] = 0.28 + 0.22 * ns1 + 0.08 * ns2
    sp[..., 2] = 0.06 + 0.06 * ns1
    im_sp = Image.fromarray((np.clip(sp, 0, 1) * 255).astype(np.uint8), "RGB")
    dsp = ImageDraw.Draw(im_sp, "RGBA")
    for x in range(16, 256, 32):
        dsp.line([(x, 0), (x, 256)], fill=(115, 168, 58, 115), width=2)
        for y in range(0, 256, 20):
            dsp.line([(x, y), (x + 14, y + 10)], fill=(95, 145, 50, 80), width=1)
            dsp.line([(x, y), (x - 14, y + 10)], fill=(95, 145, 50, 80), width=1)
    x0, y0, x1, y1 = FOOD_REGIONS["spinach"]
    atlas.paste(im_sp.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    # 4) 番茄与番茄汁（浓郁鲜红番茄肉 + 金黄籽瓤 + 亮红油汁）
    n = 256
    nt1 = tile_noise(n, 10, rng)
    nt2 = tile_noise(n, 28, rng)
    tom = np.zeros((n, n, 3), np.float32)
    tom[..., 0] = 0.68 + 0.22 * nt1
    tom[..., 1] = 0.11 + 0.12 * nt2
    tom[..., 2] = 0.05 + 0.05 * nt2
    im_tm = Image.fromarray((np.clip(tom, 0, 1) * 255).astype(np.uint8), "RGB")
    dtm = ImageDraw.Draw(im_tm, "RGBA")
    for _ in range(160):
        sx = int(rng.integers(0, n))
        sy = int(rng.integers(0, n))
        dtm.ellipse([sx - 3, sy - 2, sx + 3, sy + 2], fill=(235, 175, 78, 145))
    for _ in range(90):
        sx = int(rng.integers(0, n))
        sy = int(rng.integers(0, n))
        r = int(rng.integers(6, 18))
        dtm.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(195, 42, 16, 65))
    x0, y0, x1, y1 = FOOD_REGIONS["tomato"]
    atlas.paste(im_tm.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    # 5) 炒蛋块（明快金黄嫩炒蛋色）
    n = 256
    ne1 = tile_noise(n, 10, rng)
    ne2 = tile_noise(n, 36, rng)
    egg = np.zeros((n, n, 3), np.float32)
    egg[..., 0] = 0.94 + 0.06 * ne1 - 0.06 * np.clip(ne2 - 0.72, 0, 1)
    egg[..., 1] = 0.78 + 0.14 * ne1 - 0.16 * np.clip(ne2 - 0.72, 0, 1)
    egg[..., 2] = 0.24 + 0.12 * ne1 - 0.10 * np.clip(ne2 - 0.72, 0, 1)
    paste_np("egg", egg)

    # 6) 蒸蛋表面（浓郁鹅黄蛋羹 + 柔和晕开的琥珀生抽香油 + 细刀纹 + 细腻葱末）
    im_cu = Image.new("RGB", (512, 512), "#e0b34c")
    dcu = ImageDraw.Draw(im_cu, "RGBA")
    # 中心柔和渐变生抽晕染（多层羽化，不再像硬边八角贴片）
    for r, a in ((210, 22), (175, 36), (140, 52), (108, 70), (76, 86), (44, 96)):
        dcu.ellipse([256 - r, 256 - r, 256 + r, 256 + r], fill=(108, 46, 10, a))
    # 刀划菱格纹（生抽渗入刀缝更深）
    for i in range(-512, 1024, 72):
        dcu.line([(i, 0), (i + 512, 512)], fill=(92, 40, 10, 125), width=4)
        dcu.line([(i, 512), (i + 512, 0)], fill=(92, 40, 10, 125), width=4)
    for _ in range(34):
        ang = rng.uniform(0, 2.0 * math.pi)
        rad = rng.uniform(14, 155)
        cx = 256 + rad * math.cos(ang)
        cy = 256 + rad * math.sin(ang)
        dcu.ellipse([cx - 7, cy - 4, cx + 7, cy + 4], fill=(42, 118, 30, 235), outline=(26, 76, 18, 220))
    im_cu = im_cu.filter(ImageFilter.GaussianBlur(radius=1.2))
    x0, y0, x1, y1 = FOOD_REGIONS["custard"]
    atlas.paste(im_cu.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    # 7) 红烧豆腐（浓郁焦金煎皮 + 浓酱边 + 细腻豆腐气孔）
    n = 256
    nf1 = tile_noise(n, 10, rng)
    nf2 = tile_noise(n, 48, rng)
    tofu = np.zeros((n, n, 3), np.float32)
    tofu[..., 0] = 0.62 + 0.18 * nf1 - 0.16 * np.clip(nf2 - 0.62, 0, 1)
    tofu[..., 1] = 0.35 + 0.16 * nf1 - 0.18 * np.clip(nf2 - 0.62, 0, 1)
    tofu[..., 2] = 0.12 + 0.08 * nf1 - 0.08 * np.clip(nf2 - 0.62, 0, 1)
    im_tf = Image.fromarray((np.clip(tofu, 0, 1) * 255).astype(np.uint8), "RGB")
    dtf = ImageDraw.Draw(im_tf, "RGBA")
    dtf.rectangle([0, 0, 255, 255], outline=(68, 28, 8, 210), width=18)
    for _ in range(440):
        px = int(rng.integers(8, 248))
        py = int(rng.integers(8, 248))
        dtf.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(82, 38, 10, 95))
    x0, y0, x1, y1 = FOOD_REGIONS["tofu"]
    atlas.paste(im_tf.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    # 8) 紫菜蛋花例汤汤面（清澈金黄高汤 + 深墨绿紫菜丝 + 鲜黄蛋花丝 + 油星 + 葱花）
    im_su = Image.new("RGB", (512, 512), "#c9a452")
    dsu = ImageDraw.Draw(im_su, "RGBA")
    for r, col in ((250, (218, 184, 102, 130)), (195, (194, 154, 72, 115)), (125, (166, 124, 48, 105))):
        dsu.ellipse([256 - r, 256 - r, 256 + r, 256 + r], fill=col)
    for _ in range(36):
        ang = rng.uniform(0, 2.0 * math.pi)
        rad = rng.uniform(16, 190)
        cx, cy = 256 + rad * math.cos(ang), 256 + rad * math.sin(ang)
        pts = []
        for k in range(6):
            th = k * math.pi / 3.0 + rng.uniform(-0.35, 0.35)
            rr = rng.uniform(16, 38)
            pts.append((cx + rr * math.cos(th), cy + rr * 0.5 * math.sin(th)))
        dsu.polygon(pts, fill=(14, 24, 16, 225))
    for _ in range(48):
        ang = rng.uniform(0, 2.0 * math.pi)
        rad = rng.uniform(10, 198)
        cx, cy = 256 + rad * math.cos(ang), 256 + rad * math.sin(ang)
        a2 = rng.uniform(0, math.pi)
        dx, dy = math.cos(a2) * 30, math.sin(a2) * 30
        dsu.line([(cx - dx, cy - dy), (cx + dx * 0.2, cy - dy * 0.5), (cx + dx, cy + dy)],
                 fill=(242, 198, 66, 220), width=int(rng.integers(5, 11)))
    for _ in range(26):
        ang = rng.uniform(0, 2.0 * math.pi)
        rad = rng.uniform(12, 170)
        cx, cy = 256 + rad * math.cos(ang), 256 + rad * math.sin(ang)
        dsu.ellipse([cx - 6, cy - 4, cx + 6, cy + 4], fill=(46, 128, 34, 235))
    for _ in range(55):
        ang = rng.uniform(0, 2.0 * math.pi)
        rad = rng.uniform(15, 205)
        cx, cy = 256 + rad * math.cos(ang), 256 + rad * math.sin(ang)
        r = rng.uniform(2.5, 6.5)
        dsu.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(245, 212, 118, 165), width=2)
    im_su = im_su.filter(ImageFilter.GaussianBlur(radius=0.5))
    x0, y0, x1, y1 = FOOD_REGIONS["soup"]
    atlas.paste(im_su.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR), (x0, y0))

    atlas.save(path)
    return path


def make_tv_texture(path, lines_out):
    """Tex 4 (1024x576): 后厨实时直播电视画面（明厨亮灶）。"""
    W, H = 1024, 576
    img = Image.new("RGB", (W, H), "#879298")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 392], fill="#8f9ca2")
    for x in range(0, W, 64):
        d.line([(x, 0), (x, 392)], fill="#7b888e", width=2)
    for y in range(0, 392, 64):
        d.line([(0, y), (W, y)], fill="#7b888e", width=2)
    d.rectangle([0, 392, W, H], fill="#596368")
    d.line([(0, 392), (W, 392)], fill="#3e474c", width=4)
    # 排烟罩
    d.polygon([(250, 62), (774, 62), (852, 176), (172, 176)], fill="#b2bcc1", outline="#6a757b")
    d.rectangle([172, 176, 852, 196], fill="#939ea4")
    for x in (190, 300, 512, 724, 834):
        d.ellipse([x - 9, 180, x + 9, 196], fill="#dde4e8")
    # 不锈钢灶台
    d.rectangle([120, 300, 904, 372], fill="#c3cccf", outline="#778288", width=3)
    for x in (140, 884):
        d.rectangle([x - 8, 372, x + 8, 440], fill="#97a1a6")
    d.rounded_rectangle([262, 258, 372, 330], radius=14, fill="#a4aeb3", outline="#606a70", width=3)
    d.ellipse([258, 246, 376, 276], fill="#cad2d6", outline="#606a70", width=3)
    d.rounded_rectangle([672, 268, 760, 330], radius=12, fill="#a4aeb3", outline="#606a70", width=3)
    d.ellipse([668, 258, 764, 284], fill="#cad2d6", outline="#606a70", width=3)
    d.ellipse([474, 292, 590, 342], fill="#49545a", outline="#2b3337", width=3)
    for fx, fcol in ((505, "#ffb347"), (532, "#ff8a2a"), (558, "#ffd166")):
        d.polygon([(fx - 11, 340), (fx, 312), (fx + 11, 340)], fill=fcol)

    steam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(steam)
    for (sx, sy, rx, ry) in ((315, 205, 46, 30), (300, 168, 34, 24), (338, 142, 24, 18),
                             (716, 222, 38, 24), (700, 190, 26, 18), (532, 252, 30, 20)):
        sd.ellipse([sx - rx, sy - ry, sx + rx, sy + ry], fill=(245, 248, 250, 82))
    img = Image.alpha_composite(img.convert("RGBA"), steam).convert("RGB")
    d = ImageDraw.Draw(img)

    def cook(cx, arm_right=True):
        d.rounded_rectangle([cx - 52, 214, cx + 52, 318], radius=16, fill="#f1f3f3", outline="#bcc5c9", width=3)
        d.ellipse([cx - 24, 166, cx + 24, 216], fill="#e6c1a4", outline="#b08a6e", width=2)
        d.rounded_rectangle([cx - 22, 190, cx + 22, 212], radius=8, fill="#9fd3e6", outline="#6fa5bb", width=2)
        d.rounded_rectangle([cx - 28, 128, cx + 28, 162], radius=8, fill="#ffffff", outline="#b8c1c5", width=3)
        d.rounded_rectangle([cx - 22, 156, cx + 22, 170], radius=4, fill="#dfe6e9", outline="#b8c1c5", width=2)
        if arm_right:
            d.line([(cx + 44, 240), (cx + 86, 280), (cx + 96, 318)], fill="#f1f3f3", width=20)
            d.line([(cx + 96, 300), (cx + 112, 348)], fill="#7c878d", width=8)
        else:
            d.line([(cx - 44, 240), (cx - 78, 282), (cx - 70, 318)], fill="#f1f3f3", width=20)

    cook(380, True)
    cook(656, False)

    arr = np.asarray(img).astype(np.float32) / 255.0
    arr[..., 0] *= 0.94
    arr[..., 2] *= 1.02
    arr[::3, :, :] *= 0.90
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vx = (xx / (W - 1) - 0.5) * 2.0
    vy = (yy / (H - 1) - 0.5) * 2.0
    arr *= np.clip(1.0 - 0.28 * (vx * vx + vy * vy), 0.55, 1.0)[..., None]
    rng = np.random.default_rng(77)
    arr += (rng.random((H, W, 1)).astype(np.float32) - 0.5) * 0.032
    out = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)
    out[0:58, :, :] = (0x14, 0x1d, 0x22)
    out[462:576, :, :] = (0x14, 0x1d, 0x22)
    im2 = Image.fromarray(out, "RGB")
    d = ImageDraw.Draw(im2)
    d.ellipse([16, 21, 32, 37], fill="#e6403a")
    overlay = [
        ("tv_top", "后厨实时画面", "msyhbd", 30, 46, 29, "lm", "#f5f8fa"),
        ("tv_top", "明厨亮灶 · 直播中", "msyhbd", 26, 1008, 29, "rm", "#f5d67a"),
        ("tv_bottom", "抱朴园饭堂后厨", "msyhbd", 26, 20, 515, "lm", "#f5f8fa"),
        ("tv_bottom", "后厨操作实时直播", "msyh", 24, 512, 515, "mm", "#9fe3d6"),
        ("tv_bottom", "12:05:36", "msyh", 24, 1004, 515, "rm", "#f5f8fa"),
    ]
    for region, text, fk, size, x, y, anchor, fill in overlay:
        d.text((x, y), text, font=get_font(fk, size), fill=fill, anchor=anchor)
        lines_out.append({"region": region, "text": text, "font": fk, "size": size,
                          "x": x, "y": y, "anchor": anchor, "fill": fill, "bg": "#141d22"})
    im2.save(path)
    return path


def make_text_atlas(path):
    """Tex 5 (2048x2048): 全部中文标识图集（含新增价目牌与卫生值日表，不编造真实机构与人名）。"""
    W = H = ATLAS_W
    atlas = Image.new("RGB", (W, H), "#d8d2c4")
    d = ImageDraw.Draw(atlas)
    regions = {}
    lines = []

    def reg(key, x0, y0, w, h):
        regions[key] = [x0, y0, x0 + w, y0 + h]

    def txt(region, text, fk, size, x, y, fill, bg, anchor="mm"):
        d.text((x, y), text, font=get_font(fk, size), fill=fill, anchor=anchor)
        lines.append({"region": region, "text": text, "font": fk, "size": size, "x": x, "y": y,
                      "anchor": anchor, "fill": fill, "bg": bg})

    # --- A. 菜名牌 6 块 (320x128, y 0..128) ---
    for i, dk in enumerate(DISH_KEYS):
        x0 = i * 320
        y0 = 0
        reg(dk, x0, y0, 320, 128)
        d.rounded_rectangle([x0 + 5, y0 + 5, x0 + 315, y0 + 123], radius=16, fill="#96241a", outline="#eccb78", width=5)
        sz = 68 if len(DISH_TEXT[dk]) <= 3 else 58
        txt(dk, DISH_TEXT[dk], "msyhbd", sz, x0 + 160, y0 + 64, "#fff6df", "#96241a")

    # --- B. 设施搪瓷牌 5 块 (320x128, y 136..264) ---
    sign_defs = [
        ("sign_soup", "免费例汤"), ("sign_handwash", "洗手池"), ("sign_dishwash", "洗碗槽"),
        ("sign_dishreturn", "残食回收"), ("sign_mingchu", "明厨亮灶"),
    ]
    for i, (key, text) in enumerate(sign_defs):
        x0 = i * 320
        y0 = 136
        reg(key, x0, y0, 320, 128)
        d.rounded_rectangle([x0 + 5, y0 + 5, x0 + 315, y0 + 123], radius=14, fill="#1d5943", outline="#ede4cf", width=5)
        size = 76 if len(text) <= 3 else 60
        txt(key, text, "msyhbd", size, x0 + 160, y0 + 64, "#fffdf5", "#1d5943")

    # --- C. 窗口号牌 4 块 (320x116, y 272..388) ---
    for i in range(4):
        key = WIN_KEYS[i + 1]
        text = "窗口 %d" % (i + 1)
        x0 = i * 320
        y0 = 272
        reg(key, x0, y0, 320, 116)
        d.rounded_rectangle([x0 + 5, y0 + 5, x0 + 315, y0 + 111], radius=14, fill="#73281d", outline="#eccb78", width=5)
        txt(key, text, "msyhbd", 60, x0 + 160, y0 + 58, "#fff6df", "#73281d")

    # --- D. 校园饭卡 (440x260, x 1300..1740, y 272..532) ---
    cx0, cy0, cw, ch = 1300, 272, 440, 260
    reg("card_student", cx0, cy0, cw, ch)
    card = Image.new("RGB", (cw, ch), "#1e8075")
    cd = ImageDraw.Draw(card)
    cd.ellipse([300, 140, 520, 360], fill="#27998b")
    cd.ellipse([-80, -140, 150, 90], fill="#197368")
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=26, fill=255)
    atlas.paste(card, (cx0, cy0), mask)
    d.rounded_rectangle([cx0 + 330, cy0 + 40, cx0 + 396, cy0 + 96], radius=10, fill="#e5c368", outline="#b58f3d", width=3)
    d.line([(cx0 + 330, cy0 + 68), (cx0 + 396, cy0 + 68)], fill="#b58f3d", width=2)
    d.line([(cx0 + 363, cy0 + 40), (cx0 + 363, cy0 + 96)], fill="#b58f3d", width=2)
    txt("card_student", "校园饭卡", "msyhbd", 56, cx0 + 28, cy0 + 76, "#ffffff", "#1e8075", "lm")
    txt("card_student", "抱朴园饭堂", "msyh", 26, cx0 + 30, cy0 + 148, "#e8fff9", "#1e8075", "lm")
    txt("card_student", "NO. 0000", "msyhbd", 28, cx0 + 30, cy0 + 202, "#ffffff", "#1e8075", "lm")

    # --- E. 宣传栏海报 4 张 (448x640, y 560..1200) ---
    py0, pw, ph = 560, 448, 640
    px = [0, 460, 920, 1380]
    body = "#faf6ec"

    def poster_frame(x0, y0, w, h, theme):
        d.rectangle([x0, y0, x0 + w, y0 + h], fill=body)
        d.rounded_rectangle([x0 + 6, y0 + 6, x0 + w - 6, y0 + h - 6], radius=16, outline=theme, width=5)
        d.rectangle([x0 + 10, y0 + 10, x0 + w - 10, y0 + 112], fill=theme)

    # 海报 1 健康教育
    key = "poster_health"; x0 = px[0]; theme = "#2d7858"
    reg(key, x0, py0, pw, ph); poster_frame(x0, py0, pw, ph, theme)
    txt(key, "健康教育宣传栏", "msyhbd", 38, x0 + 224, py0 + 60, "#ffffff", theme)
    txt(key, "健康生活 · 从小事做起", "msyhbd", 24, x0 + 224, py0 + 150, theme, body)
    d.line([(x0 + 30, py0 + 178), (x0 + 418, py0 + 178)], fill="#c5d7cc", width=3)
    for i, s in enumerate(["勤洗手 · 常通风", "不喝生水 · 留意保质期", "平衡膳食 · 适量运动",
                           "规律作息 · 充足睡眠", "身体不适及时报告"]):
        yy = py0 + 228 + i * 64
        d.rounded_rectangle([x0 + 32, yy - 8, x0 + 46, yy + 6], radius=3, fill=theme)
        txt(key, s, "msyh" if i != 0 else "msyhbd", 25, x0 + 62, yy, "#33352f", body, "lm")
    txt(key, "校园健康宣传 · 一楼", "msyh", 20, x0 + 224, py0 + 590, "#6b7a72", body)

    # 海报 2 自制点心
    key = "poster_snack"; x0 = px[1]; theme = "#ba531f"
    reg(key, x0, py0, pw, ph); poster_frame(x0, py0, pw, ph, theme)
    txt(key, "自制点心展示栏", "msyhbd", 38, x0 + 224, py0 + 60, "#ffffff", theme)
    txt(key, "手工制作 · 每日新鲜供应", "msyhbd", 23, x0 + 224, py0 + 148, theme, body)
    for i, s in enumerate(["糯米鸡", "马拉糕", "豆沙包", "蛋挞", "葱油饼", "南瓜饼"]):
        col = i % 2; row = i // 2
        ccx = x0 + (124 if col == 0 else 324); ccy = py0 + 220 + row * 74
        d.rounded_rectangle([ccx - 90, ccy - 25, ccx + 90, ccy + 25], radius=24, fill="#fff2de", outline=theme, width=3)
        txt(key, s, "msyhbd", 27, ccx, ccy, "#783812", "#fff2de")
    txt(key, "每周轮换 · 按需选取", "msyhbd", 24, x0 + 224, py0 + 468, theme, body)
    d.line([(x0 + 60, py0 + 500), (x0 + 388, py0 + 500)], fill="#e6c8b0", width=2)
    txt(key, "文明取餐 · 请勿浪费", "msyh", 21, x0 + 224, py0 + 536, "#5c5148", body)
    txt(key, "抱朴园饭堂 · 一楼", "msyh", 21, x0 + 224, py0 + 590, "#966646", body)

    # 海报 3 明厨亮灶
    key = "poster_mingchu"; x0 = px[2]; theme = "#1f5a85"
    reg(key, x0, py0, pw, ph); poster_frame(x0, py0, pw, ph, theme)
    txt(key, "明厨亮灶", "msyhbd", 40, x0 + 224, py0 + 60, "#ffffff", theme)
    txt(key, "后厨操作 · 实时公开", "msyhbd", 25, x0 + 224, py0 + 150, theme, body)
    d.line([(x0 + 30, py0 + 178), (x0 + 418, py0 + 178)], fill="#c3d6e3", width=3)
    for i, s in enumerate(["后厨加工全程可视化", "大厅电视同步播放画面", "洗切炒烹分区规范操作", "欢迎师生共同监督"]):
        yy = py0 + 228 + i * 56
        d.rounded_rectangle([x0 + 32, yy - 8, x0 + 46, yy + 6], radius=3, fill=theme)
        txt(key, s, "msyh", 25, x0 + 62, yy, "#2f3a42", body, "lm")
    d.rounded_rectangle([x0 + 54, py0 + 466, x0 + 394, py0 + 564], radius=16, fill="#e8f1f7", outline=theme, width=3)
    txt(key, "看得见的后厨", "msyhbd", 26, x0 + 224, py0 + 498, theme, "#e8f1f7")
    txt(key, "吃得更放心", "msyhbd", 26, x0 + 224, py0 + 536, theme, "#e8f1f7")
    txt(key, "共同守护饮食安全", "msyh", 21, x0 + 224, py0 + 595, "#4f6a7d", body)

    # 海报 4 今日家常菜
    key = "poster_menu"; x0 = px[3]; theme = "#75291d"
    reg(key, x0, py0, pw, ph); poster_frame(x0, py0, pw, ph, theme)
    txt(key, "今日家常菜", "msyhbd", 40, x0 + 224, py0 + 60, "#ffffff", theme)
    txt(key, "荤素搭配 · 营养均衡", "msyhbd", 25, x0 + 224, py0 + 150, theme, body)
    for i, dk in enumerate(DISH_KEYS):
        col = i % 2; row = i // 2
        ccx = x0 + (124 if col == 0 else 324); ccy = py0 + 214 + row * 68
        d.rounded_rectangle([ccx - 92, ccy - 24, ccx + 92, ccy + 24], radius=24, fill="#f7ece1", outline=theme, width=3)
        txt(key, DISH_TEXT[dk], "msyhbd", 26, ccx, ccy, "#5a2a18", "#f7ece1")
    d.line([(x0 + 40, py0 + 422), (x0 + 408, py0 + 422)], fill="#e2c6b4", width=2)
    txt(key, "例汤：紫菜蛋花汤（免费）", "msyhbd", 23, x0 + 224, py0 + 458, "#2e6b4a", body)
    txt(key, "自带不锈钢饭盒 · 文明排队", "msyh", 22, x0 + 224, py0 + 502, "#4a3b34", body)
    txt(key, "抱朴园饭堂 · 一楼大厅", "msyhbd", 25, x0 + 224, py0 + 566, theme, body)

    # --- F. 新增：价目牌 (640x520, x 0..640, y 1220..1740) ---
    kx, ky, kw, kh = 0, 1220, 640, 520
    key = "board_price"
    reg(key, kx, ky, kw, kh)
    d.rectangle([kx, ky, kx + kw, ky + kh], fill="#fcfaf2")
    d.rectangle([kx + 8, ky + 8, kx + kw - 8, ky + kh - 8], outline="#85261c", width=6)
    d.rectangle([kx + 12, ky + 12, kx + kw - 12, ky + 96], fill="#85261c")
    txt(key, "一楼窗口菜品价目牌", "msyhbd", 42, kx + kw // 2, ky + 54, "#fff4d6", "#85261c")
    price_rows = [
        ("白饭", "1.0 元 / 份", "炒空心菜", "2.5 元 / 份"),
        ("蒸蛋", "3.0 元 / 份", "红烧豆腐", "3.0 元 / 份"),
        ("番茄炒蛋", "4.0 元 / 份", "卤鸡腿", "5.5 元 / 份"),
        ("每日例汤", "免费供应", "加饭", "0.5 元 / 勺"),
    ]
    for r, (n1, p1, n2, p2) in enumerate(price_rows):
        ry = ky + 148 + r * 78
        if r % 2 == 0:
            d.rectangle([kx + 24, ry - 28, kx + kw - 24, ry + 34], fill="#f3eee2")
        bg_r = "#f3eee2" if r % 2 == 0 else "#fcfaf2"
        txt(key, n1, "msyhbd", 30, kx + 42, ry + 2, "#2f2a24", bg_r, "lm")
        txt(key, p1, "msyhbd", 28, kx + 306, ry + 2, "#96281c", bg_r, "rm")
        d.line([(kx + 320, ry - 24), (kx + 320, ry + 30)], fill="#d4cbb8", width=2)
        txt(key, n2, "msyhbd", 30, kx + 338, ry + 2, "#2f2a24", bg_r, "lm")
        txt(key, p2, "msyhbd", 28, kx + 602, ry + 2, "#96281c", bg_r, "rm")
    d.line([(kx + 28, ky + 448), (kx + kw - 28, ky + 448)], fill="#c8b89e", width=2)
    txt(key, "明码标价 · 刷卡结算 · 按需打菜请勿浪费", "msyh", 23, kx + kw // 2, ky + 480, "#5e5044", "#fcfaf2")

    # --- G. 新增：卫生值日表 (640x520, x 660..1300, y 1220..1740)（不编造真实人名与真实机构）---
    dx, dy, dw, dh = 660, 1220, 640, 520
    key = "board_duty"
    reg(key, dx, dy, dw, dh)
    d.rectangle([dx, dy, dx + dw, dy + dh], fill="#f9fbf8")
    d.rectangle([dx + 8, dy + 8, dx + dw - 8, dy + dh - 8], outline="#215e46", width=6)
    d.rectangle([dx + 12, dy + 12, dx + dw - 12, dy + 96], fill="#215e46")
    txt(key, "饭堂卫生值日表", "msyhbd", 42, dx + dw // 2, dy + 54, "#ffffff", "#215e46")
    duty_rows = [
        ("周一", "第一值日组", "桌面擦拭 · 窗台保洁"),
        ("周二", "第二值日组", "过道清扫 · 汤台整理"),
        ("周三", "第三值日组", "餐桌归位 · 残食台检查"),
        ("周四", "第四值日组", "地面防滑 · 洗手池保洁"),
        ("周五", "第五值日组", "全域大扫 · 窗框擦拭"),
    ]
    for r, (day, grp, task) in enumerate(duty_rows):
        ry = dy + 142 + r * 62
        bg_r = "#edf4ef" if r % 2 == 0 else "#f9fbf8"
        if r % 2 == 0:
            d.rectangle([dx + 24, ry - 24, dx + dw - 24, ry + 26], fill=bg_r)
        txt(key, day, "msyhbd", 28, dx + 46, ry, "#1e5942", bg_r, "lm")
        txt(key, grp, "msyhbd", 26, dx + 148, ry, "#2e3632", bg_r, "lm")
        txt(key, task, "msyh", 24, dx + 312, ry, "#47544c", bg_r, "lm")
    d.line([(dx + 28, dy + 448), (dx + dw - 28, dy + 448)], fill="#b9cfc3", width=2)
    txt(key, "就餐后自觉清理残食 · 保持饭堂整洁", "msyh", 23, dx + dw // 2, dy + 480, "#2f5745", "#f9fbf8")

    # --- H. 宣传栏顶部横匾 (1800x120, y 1756..1876) ---
    hx0, hy0, hw, hh = 0, 1756, 1800, 120
    reg("notice_header", hx0, hy0, hw, hh)
    d.rectangle([hx0, hy0, hx0 + hw, hy0 + hh], fill="#75281c")
    d.rectangle([hx0 + 16, hy0 + 6, hx0 + hw - 16, hy0 + 10], fill="#eccb78")
    d.rectangle([hx0 + 16, hy0 + hh - 10, hx0 + hw - 16, hy0 + hh - 6], fill="#eccb78")
    txt("notice_header", "抱朴园饭堂 · 一楼大厅", "msyhbd", 72, hx0 + 900, hy0 + 60, "#f5d67a", "#75281c")

    # --- I. 横幅 (1600x156, y 1884..2040) ---
    bx0, by0, bw, bh = 0, 1884, 1600, 156
    reg("banner", bx0, by0, bw, bh)
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=10, fill="#a6241d")
    d.rounded_rectangle([bx0 + 12, by0 + 12, bx0 + bw - 12, by0 + bh - 12], radius=8, outline="#eccb78", width=4)
    txt("banner", "珍惜粮食   光盘行动", "msyhbd", 86, bx0 + 800, by0 + 78, "#fff3d6", "#a6241d")

    atlas.save(path)
    return regions, lines


def uv_rect(regions, key):
    x0, y0, x1, y1 = regions[key]
    return (x0 / ATLAS_W, 1.0 - y1 / ATLAS_H, x1 / ATLAS_W, 1.0 - y0 / ATLAS_H)


# =============================================================================
# 2. MATERIALS (17 个 <= 18，贴图 5 张 <= 5)
# =============================================================================

MAT_ORDER = [
    "Mat_FloorTile",    # 0  地砖（反光+拖痕粗度）
    "Mat_WallPaint",    # 1  内墙漆
    "Mat_WallTile",     # 2  墙裙瓷砖
    "Mat_Steel_Table",  # 3  拉丝不锈钢桌面（划痕+水渍）
    "Mat_Steel_Clean",  # 4  洁净不锈钢（餐盆/勺/饭盒/栏杆）
    "Mat_FrameDark",    # 5  深色铝窗框与灯罩外壳
    "Mat_RubberDark",   # 6  深色踢脚/边框/底座
    "Mat_Plastic_Aged", # 7  略旧饭堂彩塑（椅面/扇叶/回收桶，顶点色）
    "Mat_LidBlue",      # 8  饭盒蓝色塑料盖
    "Mat_Ceramic",      # 9  白瓷餐具
    "Mat_Food_Glossy",  # 10 油亮食物（鸡皮/菜汁/空心菜/红烧豆腐/汤）
    "Mat_Food_Matte",   # 11 柔光食物（白饭/蛋块/蒸蛋/骨节）
    "Mat_Glass",        # 12 透明落地窗与窗口玻璃（透光不挡日光影）
    "Mat_Emit_Tube",    # 13 辅助灯管
    "Mat_Emit_Heat",    # 14 保温灯内发光体
    "Mat_Emit_TV",      # 15 明厨亮灶电视屏
    "Mat_Text",         # 16 中文标识图集
    "Mat_ExtNature",    # 17 窗外哑光草地与自然树影（仅 RenderRig，不导出 GLB）
]
(M_FLOOR, M_WALL, M_WALLTILE, M_STEEL_TBL, M_STEEL, M_FRAME, M_DARK, M_PLASTIC,
 M_LID_BLUE, M_CERAMIC, M_FOOD_G, M_FOOD_M, M_GLASS, M_TUBE, M_HEAT, M_TV, M_TEXT, M_EXT) = range(len(MAT_ORDER))
MATS = []


def _new_principled(name, base, metallic=0.0, roughness=0.5, ior=1.45, alpha=1.0, coat=0.0,
                    coat_rough=0.1, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (460, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 0)
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emission is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _load_image(path, colorspace="sRGB"):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = colorspace
    img.pack()
    img.name = os.path.basename(path)
    return img


def build_materials(textures):
    global MATS
    MATS = []
    img_floor = _load_image(textures["floor"])
    img_steel = _load_image(textures["steel"])
    img_food = _load_image(textures["food"])
    img_atlas = _load_image(textures["atlas"])
    img_tv = _load_image(textures["tv"])

    # 0. 地砖：用贴图明暗驱动粗度（砖缝粗糙 0.85，砖面微反光 0.24，拖痕处更润亮 0.14）
    m, nt, bsdf = _new_principled("Mat_FloorTile", (0.76, 0.74, 0.69), roughness=0.26, coat=0.35, coat_rough=0.18)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_floor; tex.location = (-460, 80)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-160, -140)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.88, 0.88, 0.88, 1.0)  # 砖缝粗哑
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.14, 0.14, 0.14, 1.0)  # 拖痕与干净砖面微反光
    e_mid = ramp.color_ramp.elements.new(0.62)
    e_mid.color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(tex.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])

    # 1. 内墙哑光乳胶漆（微暖灰白，不刺眼）
    _new_principled("Mat_WallPaint", (0.74, 0.725, 0.68), roughness=0.88)

    # 2. 墙裙瓷砖（复用 img_floor，略亮洁净）
    m, nt, bsdf = _new_principled("Mat_WallTile", (0.80, 0.79, 0.75), roughness=0.25, coat=0.25)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_floor; tex.location = (-320, 0)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # 3. 桌面拉丝不锈钢（带划痕与轻微水渍，同时映射粗度变化让水渍/划痕在光下可见）
    m, nt, bsdf = _new_principled("Mat_Steel_Table", (0.68, 0.70, 0.72), metallic=0.88, roughness=0.32, coat=0.10)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_steel; tex.location = (-460, 60)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-160, -140)
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (0.56, 0.56, 0.56, 1.0)  # 水渍略发雾
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)  # 拉丝亮面
    nt.links.new(tex.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])

    # 4. 洁净不锈钢（饭盒、汤桶、菜盆、打菜勺、立柱边框）
    _new_principled("Mat_Steel_Clean", (0.62, 0.64, 0.67), metallic=0.96, roughness=0.28)

    # 5. 深灰铝窗框 & 窗口保温灯罩金属外壳
    _new_principled("Mat_FrameDark", (0.065, 0.075, 0.085), metallic=0.65, roughness=0.36)

    # 6. 深色橡胶/塑料（踢脚、电视框、刷卡机壳、栏杆座）
    _new_principled("Mat_RubberDark", (0.032, 0.035, 0.040), roughness=0.68)

    # 7. 略旧彩色塑料（座椅/扇叶/回收桶，顶点色驱动）
    m, nt, bsdf = _new_principled("Mat_Plastic_Aged", (0.75, 0.75, 0.75), roughness=0.44, coat=0.10, coat_rough=0.25)
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; vc.location = (-280, 0)
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])

    # 8. 不锈钢饭盒蓝色塑料盖（校园标志性天蓝/湖蓝食品级 PP 塑胶）
    _new_principled("Mat_LidBlue", lin("2b78c2"), roughness=0.32, coat=0.22, coat_rough=0.15)

    # 9. 白瓷餐具
    _new_principled("Mat_Ceramic", (0.90, 0.89, 0.86), roughness=0.13, coat=0.35, coat_rough=0.08)

    # 10. 油亮菜肴（食物贴图 x 顶点色微调 + 微凹凸油润光泽，避免镜面惨白反光）
    m, nt, bsdf = _new_principled("Mat_Food_Glossy", (0.8, 0.8, 0.8), roughness=0.28, coat=0.68, coat_rough=0.16)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_food; tex.location = (-520, 120)
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; vc.location = (-520, -120)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.location = (-200, 40)
    mix.inputs["Factor"].default_value = 0.90
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    nt.links.new(vc.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-180, -220)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 11. 柔光菜肴（白饭/蛋块/蒸蛋/骨节，带明显米粒/蛋块微凹凸感！）
    m, nt, bsdf = _new_principled("Mat_Food_Matte", (0.8, 0.8, 0.8), roughness=0.46, coat=0.18, coat_rough=0.25)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_food; tex.location = (-520, 120)
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; vc.location = (-520, -120)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.location = (-200, 40)
    mix.inputs["Factor"].default_value = 0.88
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    nt.links.new(vc.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-180, -220)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 12. 真实透光建筑玻璃（Shadow Ray 100% 透光让窗框和家具投出清晰日光影；视角有轻微青灰反光）
    m = bpy.data.materials.new("Mat_Glass")
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
    lp = nt.nodes.new("ShaderNodeLightPath"); lp.location = (-100, 260)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (-80, -40)
    transp.inputs["Color"].default_value = (0.94, 0.98, 0.99, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy"); glossy.location = (-80, -220)
    glossy.inputs["Color"].default_value = (0.80, 0.90, 0.95, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.location = (-320, -140)
    lw.inputs["Blend"].default_value = 0.14
    mix_vis = nt.nodes.new("ShaderNodeMixShader"); mix_vis.location = (180, -80)
    nt.links.new(lw.outputs["Fresnel"], mix_vis.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_vis.inputs[2])
    # Shadow ray / diffuse ray 直接透明，让阳光与天光无损照进室内
    math_or = nt.nodes.new("ShaderNodeMath"); math_or.operation = "MAXIMUM"; math_or.location = (160, 220)
    nt.links.new(lp.outputs["Is Shadow Ray"], math_or.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], math_or.inputs[1])
    mix_final = nt.nodes.new("ShaderNodeMixShader"); mix_final.location = (400, 60)
    nt.links.new(math_or.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])
    m.use_backface_culling = False
    if hasattr(m, "surface_render_method"):
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass

    # 13. 辅助 LED 灯管（白天弱辅光，不抢自然日光）
    _new_principled("Mat_Emit_Tube", (0.96, 0.97, 0.95), roughness=0.35,
                    emission=(0.95, 0.97, 1.0), emission_strength=4.5)

    # 14. 窗口保温灯内部暖光灯泡（藏在厚实金属灯罩内腔）
    _new_principled("Mat_Emit_Heat", (1.0, 0.72, 0.35), roughness=0.3,
                    emission=(1.0, 0.64, 0.22), emission_strength=14.0)

    # 15. 电视屏幕（明厨亮灶直播）
    m, nt, bsdf = _new_principled("Mat_Emit_TV", (0.5, 0.55, 0.6), roughness=0.14,
                                  emission=(1.0, 1.0, 1.0), emission_strength=1.9)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_tv; tex.location = (-300, 0)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])

    # 16. 中文标识图集
    m, nt, bsdf = _new_principled("Mat_Text", (0.9, 0.9, 0.9), roughness=0.45)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img_atlas; tex.location = (-300, 0)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # 17. 窗外哑光草地与树影（完全哑光 0.95 零反光，顶点色驱动）
    m, nt, bsdf = _new_principled("Mat_ExtNature", (0.4, 0.5, 0.3), roughness=0.96, coat=0.0)
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; vc.location = (-260, 0)
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])

    for name in MAT_ORDER:
        MATS.append(bpy.data.materials[name])
    assert len(bpy.data.materials) == len(MAT_ORDER) == 18


# =============================================================================
# 3. BMESH HELPERS
# =============================================================================

REGIONS = {}
UVRS = {}
FOOD_UVRS = {k: food_uv_rect(k) for k in FOOD_REGIONS}


def new_bm():
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bm.loops.layers.color.new("Col")
    return bm


def merge(dst, src):
    duv = dst.loops.layers.uv["UVMap"]; dcol = dst.loops.layers.color["Col"]
    suv = src.loops.layers.uv["UVMap"]; scol = src.loops.layers.color["Col"]
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            nf = dst.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            continue
        nf.material_index = f.material_index
        nf.smooth = f.smooth
        for sl, dl in zip(f.loops, nf.loops):
            dl[duv].uv = sl[suv].uv
            dl[dcol] = sl[scol]
    src.free()


def _box_uv(t, scale):
    uv = t.loops.layers.uv["UVMap"]
    for f in t.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for l in f.loops:
            c = l.vert.co
            if az >= ax and az >= ay:
                l[uv].uv = (c.x * scale, c.y * scale)
            elif ax >= ay:
                l[uv].uv = (c.y * scale, c.z * scale)
            else:
                l[uv].uv = (c.x * scale, c.z * scale)


def _food_uv(t, food_key, uv_span=0.14):
    """把网格顶点映射到指定食物图集子区域（带平铺防越界钳制）。"""
    u0, v0, u1, v1 = FOOD_UVRS[food_key]
    du, dv = u1 - u0, v1 - v0
    uv = t.loops.layers.uv["UVMap"]
    xs = [v.co.x for v in t.verts]
    ys = [v.co.y for v in t.verts]
    zs = [v.co.z for v in t.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    for f in t.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) >= 0.45:
                rx = (c.x - cx) / uv_span + 0.5
                ry = (c.y - cy) / uv_span + 0.5
            elif abs(n.x) >= abs(n.y):
                rx = (c.y - cy) / uv_span + 0.5
                ry = (c.z - cz) / uv_span + 0.5
            else:
                rx = (c.x - cx) / uv_span + 0.5
                ry = (c.z - cz) / uv_span + 0.5
            rx = min(0.98, max(0.02, rx))
            ry = min(0.98, max(0.02, ry))
            l[uv].uv = (u0 + rx * du, v0 + ry * dv)


def _paint(t, color):
    col = t.loops.layers.color["Col"]
    for f in t.faces:
        for l in f.loops:
            l[col] = (color[0], color[1], color[2], 1.0)


def add_box(bm, center, size, mat, color=None, rot=None, bevel=0.0, uv_scale=1.0, smooth=False, food_key=None):
    t = new_bm()
    bmesh.ops.create_cube(t, size=1.0)
    bmesh.ops.transform(t, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)), verts=t.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(t, geom=list(t.edges), offset=bevel, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=m, verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    if food_key is not None:
        _food_uv(t, food_key, uv_span=max(size[0], size[1], 0.05))
    else:
        _box_uv(t, uv_scale)
    _paint(t, color if color is not None else (1.0, 1.0, 1.0))
    for f in t.faces:
        f.material_index = mat
        f.smooth = smooth
    merge(bm, t)


def add_cyl(bm, p0, p1, r0, r1=None, segs=10, mat=0, color=None, smooth=True, caps=True, food_key=None):
    if r1 is None:
        r1 = r0
    v0 = Vector(p0); v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-6:
        return
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    rot = z_axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    t = new_bm()
    bmesh.ops.create_cone(t, cap_ends=caps, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length)
    bmesh.ops.transform(t, matrix=Matrix.Translation(mid) @ rot, verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    if food_key is not None:
        _food_uv(t, food_key, uv_span=max(length, r0 * 2.0, 0.04))
    else:
        uv = t.loops.layers.uv["UVMap"]
        for f in t.faces:
            for l in f.loops:
                l[uv].uv = (l.vert.co.x, l.vert.co.z)
    _paint(t, color if color is not None else (1.0, 1.0, 1.0))
    for f in t.faces:
        f.material_index = mat
        f.smooth = smooth and (abs(f.normal.dot(z_axis)) < 0.85)
    merge(bm, t)


def add_lathe(bm, cx, cy, profile, segs, mat, color=None, smooth=True, sy=1.0, food_key=None, rot_euler=None, offset_z=0.0):
    """旋转体；支持封闭轮廓或开放回转体。"""
    t = new_bm()
    rings = []
    for (r, z) in profile:
        if r < 1e-7:
            rings.append(("p", t.verts.new((0.0, 0.0, z))))
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(t.verts.new((r * math.cos(a), sy * r * math.sin(a), z)))
            rings.append(("r", ring))
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        if a[0] == "r" and b[0] == "r":
            for i in range(segs):
                j = (i + 1) % segs
                t.faces.new((a[1][i], a[1][j], b[1][j], b[1][i]))
        elif a[0] == "p" and b[0] == "r":
            for i in range(segs):
                j = (i + 1) % segs
                t.faces.new((a[1], b[1][j], b[1][i]))
        elif a[0] == "r" and b[0] == "p":
            for i in range(segs):
                j = (i + 1) % segs
                t.faces.new((a[1][i], a[1][j], b[1]))
    m = Matrix.Translation((cx, cy, offset_z))
    if rot_euler is not None:
        m = m @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=m, verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    if food_key is not None:
        maxr = max(r for r, _ in profile)
        _food_uv(t, food_key, uv_span=max(maxr * 2.1, 0.05))
    else:
        uv = t.loops.layers.uv["UVMap"]
        for f in t.faces:
            for l in f.loops:
                l[uv].uv = (l.vert.co.x, l.vert.co.z)
    _paint(t, color if color is not None else (1.0, 1.0, 1.0))
    for f in t.faces:
        f.material_index = mat
        f.smooth = smooth
    merge(bm, t)


def add_deformed_chunk(bm, center, size, mat, base_col, food_key, subdiv=1, rot=None,
                       crinkle=0.18, flatten_z=1.0, seed=1, jitter=0.10):
    """有机捏合块（非规则彩球）：对顶点施加可控压扁与折叠变形，用于炒蛋块、菜堆等。"""
    t = new_bm()
    try:
        bmesh.ops.create_icosphere(t, subdivisions=subdiv, radius=0.5)
    except TypeError:
        bmesh.ops.create_icosphere(t, subdivisions=subdiv, diameter=0.5)
    rng = random.Random(seed)
    for v in t.verts:
        x, y, z = v.co
        # 折叠褶皱 + 不对称挤压
        fold = 1.0 + crinkle * (math.sin(x * 7.0 + seed) * math.cos(y * 6.0 - seed) + 0.5 * (rng.random() - 0.5))
        v.co.x = x * size[0] * fold
        v.co.y = y * size[1] * (1.0 + crinkle * 0.7 * (rng.random() - 0.5))
        v.co.z = z * size[2] * flatten_z * (1.0 + crinkle * 0.5 * (rng.random() - 0.5))
        if v.co.z < -size[2] * 0.35:
            v.co.z = -size[2] * 0.35  # 底部略平，稳贴盘面
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=m, verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    _food_uv(t, food_key, uv_span=max(size[0], size[1], 0.04))
    col = t.loops.layers.color["Col"]
    for f in t.faces:
        f.material_index = mat
        f.smooth = True
        cf = scale_col(base_col, 1.0 + jitter * (rng.random() - 0.5))
        for l in f.loops:
            l[col] = (cf[0], cf[1], cf[2], 1.0)
    merge(bm, t)


def add_wedge_prism(bm, center, radius, arc_deg, thickness, mat, col_skin, col_pulp, food_key, rot=None):
    """番茄月牙瓣块（外弧带深红果皮，内切面橙红果肉，绝不是圆球）。"""
    t = new_bm()
    segs = 3
    a0 = math.radians(-arc_deg * 0.5)
    a1 = math.radians(arc_deg * 0.5)
    # 顶/底轮廓：圆心内角略钝 + 外弧 4 点
    top_pts = [Vector((-radius * 0.25, 0.0, thickness * 0.42))]
    bot_pts = [Vector((-radius * 0.20, 0.0, -thickness * 0.42))]
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs
        top_pts.append(Vector((radius * math.cos(a) * 0.92, radius * math.sin(a) * 0.92, thickness * 0.48)))
        bot_pts.append(Vector((radius * math.cos(a), radius * math.sin(a), -thickness * 0.48)))
    tv = [t.verts.new(p) for p in top_pts]
    bv = [t.verts.new(p) for p in bot_pts]
    n = len(tv)
    t.faces.new(tv)
    t.faces.new(list(reversed(bv)))
    for i in range(n):
        j = (i + 1) % n
        t.faces.new([bv[i], bv[j], tv[j], tv[i]])
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=m, verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    _food_uv(t, food_key, uv_span=radius * 2.2)
    col = t.loops.layers.color["Col"]
    for idx, f in enumerate(t.faces):
        f.material_index = mat
        f.smooth = True
        # 外弧侧面用深红果皮，切面用亮橙红果肉
        c = col_skin if idx >= 3 and idx <= 5 else col_pulp
        for l in f.loops:
            l[col] = (c[0], c[1], c[2], 1.0)
    merge(bm, t)


def add_textured_box(bm, center, size, axis, region_key, mat_side, mat_face=M_TEXT, side_color=None):
    cx, cy, cz = center; sx, sy, sz = size
    t = new_bm()
    bmesh.ops.create_cube(t, size=1.0)
    bmesh.ops.transform(t, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    u0, v0, u1, v1 = UVRS[region_key]
    uv = t.loops.layers.uv["UVMap"]; col = t.loops.layers.color["Col"]
    for f in t.faces:
        n = f.normal
        hit = (axis == "-Y" and n.y < -0.9) or (axis == "+Z" and n.z > 0.9) or (axis == "-X" and n.x < -0.9)
        if hit:
            f.material_index = mat_face
            for l in f.loops:
                c = l.vert.co
                if axis == "-Y":
                    u = (c.x - (cx - sx * 0.5)) / sx
                    v = (c.z - (cz - sz * 0.5)) / sz
                elif axis == "-X":
                    u = ((cy + sy * 0.5) - c.y) / sy
                    v = (c.z - (cz - sz * 0.5)) / sz
                else:
                    u = (c.x - (cx - sx * 0.5)) / sx
                    v = (c.y - (cy - sy * 0.5)) / sy
                l[uv].uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))
        else:
            f.material_index = mat_side
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                c = l.vert.co
                if az >= ax and az >= ay:
                    l[uv].uv = (c.x, c.y)
                elif ax >= ay:
                    l[uv].uv = (c.y, c.z)
                else:
                    l[uv].uv = (c.x, c.z)
        cc = side_color if side_color is not None else (1.0, 1.0, 1.0)
        for l in f.loops:
            l[col] = (cc[0], cc[1], cc[2], 1.0)
    merge(bm, t)


def add_sheet(bm, pts, mat, uvs=None, region_key=None, color=None):
    t = new_bm()
    vs = [t.verts.new(p) for p in pts]
    f = t.faces.new(vs)
    f.material_index = mat
    f.smooth = False
    uv = t.loops.layers.uv["UVMap"]; col = t.loops.layers.color["Col"]
    if region_key is not None:
        u0, v0, u1, v1 = UVRS[region_key]
        quv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        quv = uvs if uvs is not None else [(0, 0), (1, 0), (1, 1), (0, 1)]
    cc = color if color is not None else (1.0, 1.0, 1.0)
    for l, q in zip(f.loops, quv):
        l[uv].uv = q
        l[col] = (cc[0], cc[1], cc[2], 1.0)
    merge(bm, t)


def add_tapered_bar(bm, origin, length, w0, w1, h, mat, color, rot_z=0.0):
    t = new_bm()
    ox, oy, oz = origin
    halfh = h * 0.5
    v = []
    for (x, w) in ((0.0, w0), (length, w1)):
        for (sy, sz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(t.verts.new((x, sy * w * 0.5, sz * halfh)))
    for fi in [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
        t.faces.new([v[i] for i in fi])
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    m = Matrix.Translation((ox, oy, oz + halfh)) @ Euler((0, 0, rot_z), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=m, verts=t.verts)
    _box_uv(t, 1.0)
    _paint(t, color)
    for f in t.faces:
        f.material_index = mat
    merge(bm, t)


def add_wall_seg_world(bm, p0, p1, z0, z1, thick, mat, uv_scale=1.0, color=None):
    """沿两点 p0->p1 建实体墙板，中心在连线上。"""
    x0, y0 = p0; x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-4:
        return
    ang = math.atan2(dy, dx)
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    add_box(bm, (cx, cy, 0.5 * (z0 + z1)), (L, thick, z1 - z0), mat,
            color=color, rot=(0.0, 0.0, ang), uv_scale=uv_scale)


# =============================================================================
# 4. CURVED HALL SHELL BUILDERS (贴合 v18 外壳)
# =============================================================================

def offset_arc_inward(pts, inset):
    """把逆时针外墙折线向圆厅内侧缩进 inset 米。"""
    res = []
    n = len(pts)
    for i in range(n):
        x, y = pts[i]
        # 计算相邻边内法线平均
        norms = []
        if i > 0:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
            L = math.hypot(dx, dy)
            norms.append((-dy / L, dx / L))  # 顺着 v5->v13(逆时针) 向左即向圆厅内
        if i < n - 1:
            dx, dy = pts[i + 1][0] - x, pts[i + 1][1] - y
            L = math.hypot(dx, dy)
            norms.append((-dy / L, dx / L))
        nx = sum(v[0] for v in norms) / len(norms)
        ny = sum(v[1] for v in norms) / len(norms)
        nl = math.hypot(nx, ny)
        res.append((x + inset * nx / nl, y + inset * ny / nl))
    return res


def build_curved_floor():
    """圆厅整块地砖楼板（顶面严格在 z=0.0，世界米制 UV 1/1.2 对应 600mm 地砖）。"""
    bm = new_bm()
    poly = HALL_POLY
    # 顶面与底面多边形用三角化（兼容凹/凸多边形）
    from mathutils.geometry import tessellate_polygon
    top_loop = [Vector((x, y, 0.0)) for x, y in poly]
    tris = tessellate_polygon([top_loop])
    vtop = [bm.verts.new((x, y, 0.0)) for x, y in poly]
    vbot = [bm.verts.new((x, y, -0.08)) for x, y in poly]
    uv = bm.loops.layers.uv["UVMap"]; col = bm.loops.layers.color["Col"]
    for a, b, c in tris:
        f = bm.faces.new((vtop[a], vtop[b], vtop[c]))
        f.material_index = M_FLOOR
        fb = bm.faces.new((vbot[c], vbot[b], vbot[a]))
        fb.material_index = M_DARK
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        fs = bm.faces.new((vbot[i], vbot[j], vtop[j], vtop[i]))
        fs.material_index = M_DARK
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / 1.2, l.vert.co.y / 1.2)
            l[col] = (1.0, 1.0, 1.0, 1.0)
    return bm


def build_curved_ceiling():
    """圆厅天花板与顶面结构梁（拆顶俯视时整体隐藏）。"""
    bm = new_bm()
    from mathutils.geometry import tessellate_polygon
    poly = HALL_POLY
    loop = [Vector((x, y, H_CEIL)) for x, y in poly]
    tris = tessellate_polygon([loop])
    # 薄顶板（z = H_CEIL .. H_CEIL + 0.14）保证法线朝内且挡住直射顶光
    vbot = [bm.verts.new((x, y, H_CEIL)) for x, y in poly]
    vtop = [bm.verts.new((x, y, H_CEIL + 0.14)) for x, y in poly]
    for a, b, c in tris:
        f1 = bm.faces.new((vbot[c], vbot[b], vbot[a]))
        f1.material_index = M_WALL
        f2 = bm.faces.new((vtop[a], vtop[b], vtop[c]))
        f2.material_index = M_WALL
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        fs = bm.faces.new((vbot[i], vbot[j], vtop[j], vtop[i]))
        fs.material_index = M_WALL
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _box_uv(bm, 0.5)
    _paint(bm, (1.0, 1.0, 1.0))

    # 顶面结构横梁与纵梁（连接内柱，增加高挑空间的真实建筑体量）
    for cx in (-12.80, -3.80):
        add_box(bm, (cx, -0.5, 0.5 * (H_BEAM_BOT + H_CEIL)), (0.36, 26.0, H_CEIL - H_BEAM_BOT), M_WALL)
    for cy in (-8.85, -1.60, 5.65):
        x_left = -16.8 if cy == -1.60 else -14.2
        add_box(bm, (0.5 * (x_left + 5.3), cy, 0.5 * (H_BEAM_BOT + H_CEIL)),
                (5.3 - x_left, 0.36, H_CEIL - H_BEAM_BOT), M_WALL)
    return bm


def build_curtain_wall_and_shell():
    """外圈弧形深框落地玻璃幕墙（v5..v12）+ 南侧入口门洞（v12..v13 精确对齐 v18 portal）+ 北/东实体墙。"""
    bm = new_bm()
    inner_arc = offset_arc_inward(ARC_OUTER, WALL_INSET)

    # 1) 弧形落地玻璃幕墙段 seg 0..6 (对应 v5->v6 .. v11->v12)
    for i in range(7):
        p = inner_arc[i]; q = inner_arc[i + 1]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        ux, uy = dx / L, dy / L
        # 底部低矮窗台砖墩 (z=0..0.16) + 顶部深框横梁 (z=4.14..4.30) + 银灰中横梃 (z=H_TRANSOM)
        add_wall_seg_world(bm, p, q, 0.0, 0.16, 0.14, M_DARK)
        add_wall_seg_world(bm, p, q, 4.14, H_CEIL, 0.14, M_FRAME)
        add_wall_seg_world(bm, p, q, H_TRANSOM - 0.045, H_TRANSOM + 0.045, 0.11, M_FRAME)
        add_wall_seg_world(bm, p, q, 1.05, 1.11, 0.09, M_FRAME)  # 防撞中腰横杆（实拍可见）
        # 连续落地玻璃（单层薄体，不挡阳光阴影）
        add_wall_seg_world(bm, p, q, 0.16, 4.14, 0.016, M_GLASS)
        # 竖向深框立挺（按 canteen18.py 约 1.25m 一格）
        n_bays = max(3, int(round(L / 1.25)))
        for k in range(1, n_bays):
            t = k / n_bays
            mx, my = p[0] + ux * L * t, p[1] + uy * L * t
            add_box(bm, (mx, my, 2.15), (0.085, 0.125, 4.02), M_FRAME, rot=(0.0, 0.0, ang))

    # 2) 外圈弧面结构转角柱（匹配 06_抱朴园_弧面.jpeg 中幕墙转折处的浅灰结构柱）
    for idx in range(1, 8):
        px, py = inner_arc[idx]
        # 略向内偏移 0.12m 避免遮穿玻璃
        nx, ny = -px, -py
        nl = math.hypot(nx, ny)
        cx, cy = px + 0.12 * nx / nl, py + 0.12 * ny / nl
        add_box(bm, (cx, cy, H_CEIL * 0.5), (0.38, 0.38, H_CEIL), M_WALL)
        add_box(bm, (cx, cy, 0.055), (0.42, 0.42, 0.11), M_DARK)

    # 3) 南侧入口立面（seg 7: v12 -> v13, y ≈ -16.49 内表面）
    y_s = inner_arc[7][1]
    x_left = inner_arc[7][0]
    x_right = inner_arc[8][0]

    # 3a) 入口左侧连续深框落地窗 (x_left .. PORTAL_X0 = -3.44)
    p_sl = (x_left, y_s); q_sl = (PORTAL_X0, y_s)
    L_sl = PORTAL_X0 - x_left
    add_wall_seg_world(bm, p_sl, q_sl, 0.0, 0.16, 0.14, M_DARK)
    add_wall_seg_world(bm, p_sl, q_sl, 4.14, H_CEIL, 0.14, M_FRAME)
    add_wall_seg_world(bm, p_sl, q_sl, H_TRANSOM - 0.045, H_TRANSOM + 0.045, 0.11, M_FRAME)
    add_wall_seg_world(bm, p_sl, q_sl, 1.05, 1.11, 0.09, M_FRAME)
    add_wall_seg_world(bm, p_sl, q_sl, 0.16, 4.14, 0.016, M_GLASS)
    n_sl = max(4, int(round(L_sl / 1.25)))
    for k in range(1, n_sl):
        mx = x_left + L_sl * k / n_sl
        add_box(bm, (mx, y_s, 2.15), (0.085, 0.125, 4.02), M_FRAME)

    # 3b) 入口门洞大框 (PORTAL_X0=-3.44 .. PORTAL_X1=+5.28，与 v18 portal 完全对齐)
    # 左侧结构方柱（匹配 canteen18.py line 47）
    add_box(bm, (PORTAL_X0, y_s + 0.12, H_CEIL * 0.5), (0.38, 0.42, H_CEIL), M_WALL)
    add_box(bm, (PORTAL_X0, y_s + 0.12, 0.055), (0.42, 0.46, 0.11), M_DARK)
    # 门洞顶部深色横梁与高窗 (z=2.65..4.30)
    add_box(bm, (0.5 * (PORTAL_X0 + PORTAL_X1), y_s, 2.72), (PORTAL_X1 - PORTAL_X0, 0.16, 0.14), M_FRAME)
    add_box(bm, (0.5 * (PORTAL_X0 + PORTAL_X1), y_s, 4.18), (PORTAL_X1 - PORTAL_X0, 0.16, 0.24), M_FRAME)
    add_box(bm, (0.5 * (PORTAL_X0 + PORTAL_X1), y_s, 3.43), (PORTAL_X1 - PORTAL_X0, 0.016, 1.30), M_GLASS)
    for mx in (-2.30, DOOR_X0, 0.95, DOOR_X1, 4.15):
        add_box(bm, (mx, y_s, 3.43), (0.075, 0.12, 1.32), M_FRAME)
    # 两侧固定亮窗 (PORTAL_X0..DOOR_X0 与 DOOR_X1..PORTAL_X1)
    for (ax0, ax1) in ((PORTAL_X0 + 0.19, DOOR_X0), (DOOR_X1, PORTAL_X1)):
        cx = 0.5 * (ax0 + ax1); w = ax1 - ax0
        add_box(bm, (cx, y_s, 0.08), (w, 0.14, 0.16), M_DARK)
        add_box(bm, (cx, y_s, 1.40), (w, 0.016, 2.50), M_GLASS)
        add_box(bm, (ax0, y_s, 1.35), (0.09, 0.14, 2.70), M_FRAME)
        add_box(bm, (ax1, y_s, 1.35), (0.09, 0.14, 2.70), M_FRAME)
    # 敞开的双扇玻璃大门（向外/向内微开，留出 4.0m 宽畅通入口，带不锈钢拉手与地面红色防滑迎宾垫，参考 05 实拍）
    for side, hinge_x, ang in ((-1, DOOR_X0 + 0.05, math.radians(78)), (1, DOOR_X1 - 0.05, math.radians(-78))):
        dw = 1.05
        # 门扇绕合页旋转进入室内两侧
        cx = hinge_x + (-side) * (dw * 0.5) * math.cos(abs(ang))
        cy = y_s + (dw * 0.5) * math.sin(abs(ang))
        rot_z = ang if side == -1 else (math.pi + ang)
        # 玻璃门扇 + 上下框 + 不锈钢长把手
        add_box(bm, (cx, cy, 1.32), (dw, 0.035, 2.56), M_GLASS, rot=(0, 0, rot_z))
        add_box(bm, (cx, cy, 0.08), (dw, 0.05, 0.14), M_FRAME, rot=(0, 0, rot_z))
        add_box(bm, (cx, cy, 2.56), (dw, 0.05, 0.10), M_FRAME, rot=(0, 0, rot_z))
        add_cyl(bm, (cx, cy + 0.06, 0.90), (cx, cy + 0.06, 1.48), 0.016, segs=8, mat=M_STEEL)
    # 入口红地垫（实拍 05_抱朴园_正面近景 可见）
    add_box(bm, (0.95, y_s + 0.85, 0.006), (3.80, 1.35, 0.012), M_PLASTIC, color=P_MAT_RED)

    # 4) 北侧实体内墙 (v5 (-8.15, 15.79) -> NE (+5.51, 15.79))
    y_n = 15.69
    add_box(bm, (0.5 * (-8.15 + 5.51), y_n + 0.10, H_CEIL * 0.5), (13.66, 0.20, H_CEIL), M_WALL)
    add_box(bm, (0.5 * (-8.15 + 5.51), y_n - 0.008, 0.64), (13.50, 0.016, 1.06), M_WALLTILE, uv_scale=1.0 / 1.2)
    add_box(bm, (0.5 * (-8.15 + 5.51), y_n - 0.012, 1.19), (13.50, 0.018, 0.045), M_PLASTIC, color=P_GREEN_DARK)
    add_box(bm, (0.5 * (-8.15 + 5.51), y_n - 0.012, 0.055), (13.50, 0.018, 0.11), M_DARK)

    # 5) 东侧后厨外封墙 (x = 5.41, y in [-16.65, +15.79])（在打饭窗口后方构成真实厨房后墙）
    add_box(bm, (5.45, -0.43, H_CEIL * 0.5), (0.16, 32.44, H_CEIL), M_WALL)
    add_box(bm, (5.36, -0.43, 0.64), (0.016, 32.20, 1.06), M_WALLTILE, uv_scale=1.0 / 1.2)
    add_box(bm, (5.355, -0.43, 0.055), (0.018, 32.20, 0.11), M_DARK)

    # 6) 东侧打饭服务隔墙 (x = SERVE_X = 3.40)：
    #    南段 y in [-10.0, -4.80]（南侧留出入口洗手池区 y in [-16.5, -10.0] 靠 x=5.36 东墙）
    #    中段 y in [-4.80, +4.80] 为 4 个 2.4m 打饭窗口
    #    北段 y in [+4.80, +11.60]（留出 y in [+11.60, +14.0] 后厨送餐/回收通道门洞）
    #    最北端柱墙 y in [+14.0, +15.69]
    for (ya, yb) in ((-10.20, SERVE_Y0), (SERVE_Y1, 11.40), (13.80, 15.69)):
        cy = 0.5 * (ya + yb); ly = yb - ya
        add_box(bm, (SERVE_X + 0.10, cy, H_CEIL * 0.5), (0.20, ly, H_CEIL), M_WALL)
        add_box(bm, (SERVE_X - 0.008, cy, 0.64), (0.016, ly - 0.02, 1.06), M_WALLTILE, uv_scale=1.0 / 1.2)
        add_box(bm, (SERVE_X - 0.012, cy, 1.19), (0.018, ly - 0.02, 0.045), M_PLASTIC, color=P_GREEN_DARK)
        add_box(bm, (SERVE_X - 0.012, cy, 0.055), (0.018, ly - 0.02, 0.11), M_DARK)
    # 隔墙南端封口墙 (y = -10.20, x = 3.40..5.37) + 后厨门洞上方过梁 (y=11.4..13.8, z=2.55..H_CEIL)
    add_box(bm, (4.42, -10.10, H_CEIL * 0.5), (1.96, 0.20, H_CEIL), M_WALL)
    add_box(bm, (4.42, -10.21, 0.64), (1.92, 0.016, 1.06), M_WALLTILE, uv_scale=1.0 / 1.2)
    add_box(bm, (SERVE_X + 0.10, 12.60, 0.5 * (2.55 + H_CEIL)), (0.20, 2.40, H_CEIL - 2.55), M_WALL)
    # 4 个窗口上方的通高过墙 (y in [-4.80, +4.80], z = 3.40 .. H_CEIL)
    add_box(bm, (SERVE_X + 0.10, 0.0, 0.5 * (3.40 + H_CEIL)), (0.20, 9.60, H_CEIL - 3.40), M_WALL)

    return bm


# =============================================================================
# 5. REUSABLE MODULES (+ _far LOD <= 1/4)
# =============================================================================

def build_col(far=False):
    """室内结构方柱 0.50 x 0.50 x H_CEIL。"""
    bm = new_bm()
    add_box(bm, (0.0, 0.0, H_CEIL * 0.5), (0.50, 0.50, H_CEIL), M_WALL)
    if not far:
        add_box(bm, (0.0, 0.0, 0.64), (0.526, 0.526, 1.06), M_WALLTILE, uv_scale=1.0 / 1.2)
        add_box(bm, (0.0, 0.0, 1.19), (0.542, 0.542, 0.045), M_PLASTIC, color=P_GREEN_DARK)
        add_box(bm, (0.0, 0.0, 0.055), (0.542, 0.542, 0.11), M_DARK)
    return bm


def _add_serving_tray_food(bm, xc, yc, z_base, dk, seed_base):
    """打饭窗口大号不锈钢方盘内的起伏菜肴 + 搭在盘沿的大打菜勺。"""
    # 1) 不锈钢深方盘（带卷边翻沿与深盘壁，绝不是平面色块）
    add_box(bm, (xc, yc, z_base + 0.008), (0.58, 0.34, 0.016), M_STEEL)          # 盘底
    add_box(bm, (xc, yc - 0.165, z_base + 0.036), (0.59, 0.014, 0.068), M_STEEL) # 前壁
    add_box(bm, (xc, yc + 0.165, z_base + 0.036), (0.59, 0.014, 0.068), M_STEEL) # 后壁
    add_box(bm, (xc - 0.29, yc, z_base + 0.036), (0.014, 0.316, 0.068), M_STEEL) # 左壁
    add_box(bm, (xc + 0.29, yc, z_base + 0.036), (0.014, 0.316, 0.068), M_STEEL) # 右壁
    # 卷边翻沿
    add_box(bm, (xc, yc - 0.178, z_base + 0.072), (0.624, 0.024, 0.009), M_STEEL)
    add_box(bm, (xc, yc + 0.178, z_base + 0.072), (0.624, 0.024, 0.009), M_STEEL)
    add_box(bm, (xc - 0.304, yc, z_base + 0.072), (0.024, 0.332, 0.009), M_STEEL)
    add_box(bm, (xc + 0.304, yc, z_base + 0.072), (0.024, 0.332, 0.009), M_STEEL)

    # 2) 按菜品定制的起伏菜堆（高低落差 >= 0.05m，真实有块面）
    if dk == "dish_baifan":
        add_box(bm, (xc, yc, z_base + 0.038), (0.55, 0.30, 0.046), M_FOOD_M, color=F_RICE, food_key="rice")
        for k, (ox, oy, sz) in enumerate(((-0.15, 0.02, 0.065), (0.02, -0.02, 0.078), (0.16, 0.03, 0.058), (-0.04, 0.06, 0.056))):
            add_deformed_chunk(bm, (xc + ox, yc + oy, z_base + 0.065), (0.20, 0.16, sz), M_FOOD_M,
                               F_RICE if k % 2 == 0 else F_RICE2, "rice", subdiv=1, crinkle=0.14, seed=seed_base + k)
    elif dk == "dish_kongxincai":
        add_box(bm, (xc, yc, z_base + 0.034), (0.55, 0.30, 0.038), M_FOOD_G, color=F_LEAF, food_key="spinach")
        for k, (ox, oy, rz) in enumerate(((-0.16, -0.03, 0.3), (-0.04, 0.04, -0.4), (0.09, -0.02, 0.6),
                                          (0.18, 0.03, -0.2), (0.0, -0.05, 0.9))):
            add_deformed_chunk(bm, (xc + ox, yc + oy, z_base + 0.066 + (k % 2) * 0.012),
                               (0.18, 0.13, 0.055), M_FOOD_G, F_LEAF2 if k % 2 == 0 else F_LEAF,
                               "spinach", subdiv=1, rot=(0.1, 0.15, rz), crinkle=0.28, seed=seed_base + k)
            # 露出几根嫩绿菜梗
            add_cyl(bm, (xc + ox - 0.05, yc + oy - 0.02, z_base + 0.072),
                    (xc + ox + 0.05, yc + oy + 0.03, z_base + 0.092), 0.007, 0.006, segs=5,
                    mat=M_FOOD_G, color=F_STEM, food_key="spinach")
    elif dk == "dish_zhengdan":
        add_box(bm, (xc, yc, z_base + 0.046), (0.55, 0.30, 0.058), M_FOOD_M, color=F_CUSTARD, food_key="custard")
        # 表面勺挖起伏与酱油亮泽
        add_deformed_chunk(bm, (xc - 0.11, yc + 0.01, z_base + 0.072), (0.26, 0.20, 0.028), M_FOOD_G,
                           F_CUSTARD, "custard", subdiv=1, crinkle=0.10, seed=seed_base + 1)
        add_deformed_chunk(bm, (xc + 0.14, yc - 0.01, z_base + 0.070), (0.22, 0.18, 0.026), M_FOOD_G,
                           F_CUSTARD, "custard", subdiv=1, crinkle=0.10, seed=seed_base + 2)
    elif dk == "dish_fanqiechaodan":
        # 底部红橙汤汁层 + 交错起伏的番茄瓣与炒蛋块
        add_box(bm, (xc, yc, z_base + 0.034), (0.55, 0.30, 0.038), M_FOOD_G, color=F_SAUCE_TOM, food_key="tomato")
        pts = [(-0.18, -0.04), (-0.08, 0.04), (0.02, -0.03), (0.12, 0.04), (0.19, -0.03), (-0.02, 0.05)]
        for k, (ox, oy) in enumerate(pts):
            if k % 2 == 0:
                add_deformed_chunk(bm, (xc + ox, yc + oy, z_base + 0.068 + (k % 3) * 0.006),
                                   (0.11, 0.09, 0.046), M_FOOD_M, F_EGG, "egg",
                                   subdiv=1, rot=(0.1 * k, 0.2, k * 0.7), crinkle=0.24, seed=seed_base + k)
            else:
                add_wedge_prism(bm, (xc + ox, yc + oy, z_base + 0.066), 0.056, 78, 0.038,
                                M_FOOD_G, F_TOMATO, F_TOMATO_PULP, "tomato",
                                rot=(0.15, -0.1, k * 1.1))
    elif dk == "dish_jitui":
        # 底部浓卤汁 + 5 只交错码放的油亮鸡腿（含骨节）
        add_box(bm, (xc, yc, z_base + 0.030), (0.55, 0.30, 0.028), M_FOOD_G, color=F_GRAVY, food_key="chicken")
        for k, (ox, oy, rz) in enumerate(((-0.17, -0.02, 0.25), (-0.07, 0.03, -0.18), (0.03, -0.03, 0.30),
                                          (0.13, 0.02, -0.25), (0.02, 0.04, 0.05))):
            dz = 0.066 if k < 4 else 0.094
            add_deformed_chunk(bm, (xc + ox, yc + oy, z_base + dz), (0.135, 0.072, 0.056),
                               M_FOOD_G, F_CHICK_SKIN, "chicken", subdiv=1,
                               rot=(0.0, -0.18, rz), crinkle=0.12, seed=seed_base + k)
            # 露出骨头与骨节
            bx0 = xc + ox + 0.055 * math.cos(rz); by0 = yc + oy + 0.055 * math.sin(rz)
            bx1 = xc + ox + 0.105 * math.cos(rz); by1 = yc + oy + 0.105 * math.sin(rz)
            add_cyl(bm, (bx0, by0, z_base + dz + 0.006), (bx1, by1, z_base + dz + 0.022),
                    0.009, 0.011, segs=5, mat=M_FOOD_M, color=F_BONE, food_key="rice")
    else:  # dish_doufu 红烧豆腐
        add_box(bm, (xc, yc, z_base + 0.032), (0.55, 0.30, 0.034), M_FOOD_G, color=F_GRAVY, food_key="tofu")
        for k, (ox, oy, rz, dz) in enumerate(((-0.18, -0.05, 0.2, 0.062), (-0.08, 0.04, -0.3, 0.068),
                                              (0.02, -0.04, 0.4, 0.065), (0.12, 0.03, -0.2, 0.064),
                                              (0.20, -0.03, 0.5, 0.060), (-0.02, 0.03, 0.15, 0.088))):
            add_box(bm, (xc + ox, yc + oy, z_base + dz), (0.076, 0.066, 0.036), M_FOOD_G,
                    color=F_TOFU_CRUST, rot=(0.08 * (k % 2), -0.06, rz), food_key="tofu")

    # 3) 大号不锈钢打菜勺（勺斗浸在菜里，长勺柄斜搭在盘后沿）
    add_cyl(bm, (xc + 0.12, yc - 0.02, z_base + 0.082), (xc + 0.22, yc + 0.18, z_base + 0.22),
            0.008, 0.007, segs=6, mat=M_STEEL)  # 勺柄
    add_cyl(bm, (xc + 0.10, yc - 0.04, z_base + 0.072), (xc + 0.12, yc - 0.02, z_base + 0.095),
            0.042, 0.046, segs=8, mat=M_STEEL)  # 勺斗


def _add_heat_lamp(bm, xc, yc, z_beam, z_shade_bot):
    """有厚度、有实体吊杆和内嵌发光灯泡的饭堂保温灯罩（绝不是悬空亮片）。"""
    # 顶部安装法兰盘
    add_cyl(bm, (xc, yc, z_beam + 0.02), (xc, yc, z_beam - 0.04), 0.048, 0.042, segs=8, mat=M_FRAME)
    # 粗实金属吊杆（直径 22mm，从檐口横臂/吊梁贯通到灯颈）
    add_cyl(bm, (xc, yc, z_beam), (xc, yc, z_shade_bot + 0.16), 0.012, 0.012, segs=8, mat=M_STEEL)
    # 散热灯颈杯（深色金属）
    add_cyl(bm, (xc, yc, z_shade_bot + 0.19), (xc, yc, z_shade_bot + 0.12), 0.032, 0.046, segs=10, mat=M_FRAME)
    # 有厚度的双壁金属钟形灯罩（外层深灰搪瓷金属 + 底部卷边厚度 8mm + 内壁反射腔）
    shade_prof = [
        (0.042, z_shade_bot + 0.130),
        (0.105, z_shade_bot + 0.075),
        (0.155, z_shade_bot + 0.008),
        (0.158, z_shade_bot),           # 下沿厚卷边
        (0.146, z_shade_bot),
        (0.142, z_shade_bot + 0.012),
        (0.094, z_shade_bot + 0.072),
        (0.034, z_shade_bot + 0.124),
        (0.0,   z_shade_bot + 0.124),
    ]
    add_lathe(bm, xc, yc, shade_prof, 12, M_FRAME, smooth=True)
    # 藏在灯罩内腔里的暖橙色保温灯泡（从下方斜视可见温暖发光）
    bulb_prof = [
        (0.0,   z_shade_bot + 0.118),
        (0.030, z_shade_bot + 0.102),
        (0.044, z_shade_bot + 0.068),
        (0.034, z_shade_bot + 0.040),
        (0.0,   z_shade_bot + 0.032),
    ]
    add_lathe(bm, xc, yc, bulb_prof, 10, M_HEAT, smooth=True)


def build_window(win_idx, far=False):
    """打饭窗口 2.4m 宽；原点在左下角，学生侧 -Y，厨房侧 +Y 到 0.98。"""
    bm = new_bm()
    dishes = WINDOW_DISHES[win_idx]
    wkey = WIN_KEYS[win_idx]
    xcs = (0.48, 1.20, 1.92)

    if far:
        add_box(bm, (1.2, 0.10, 0.475), (2.4, 0.20, 0.95), M_WALL)
        add_box(bm, (1.2, 0.10, 3.07), (2.4, 0.20, 0.66), M_WALL)
        add_box(bm, (1.2, -0.04, 0.965), (2.4, 0.42, 0.05), M_STEEL_TBL)
        add_box(bm, (1.2, 0.04, 1.88), (2.4, 0.014, 1.00), M_GLASS)
        add_box(bm, (1.2, 0.03, 2.55), (2.4, 0.18, 0.38), M_STEEL)
        add_box(bm, (1.2, 0.68, 0.82), (2.24, 0.62, 0.04), M_STEEL)
        add_box(bm, (1.2, 0.68, 0.44), (2.20, 0.56, 0.72), M_STEEL)
        for i, dk in enumerate(dishes):
            xc = xcs[i]
            add_box(bm, (xc, 0.68, 0.88), (0.58, 0.32, 0.06), M_FOOD_G, color=F_WHITE, food_key="chicken" if dk == "dish_jitui" else "rice")
            add_cyl(bm, (xc, 0.68, 1.48), (xc, 0.68, 1.32), 0.045, 0.15, segs=6, mat=M_FRAME)
            add_textured_box(bm, (0.44 + i * 0.76, -0.065, 2.55), (0.62, 0.022, 0.23), "-Y", dk, M_STEEL)
        return bm

    # 墙体与拉丝不锈钢台面
    add_box(bm, (1.2, 0.10, 0.475), (2.4, 0.20, 0.95), M_WALL)
    add_box(bm, (1.2, -0.005, 0.515), (2.38, 0.018, 0.85), M_WALLTILE, uv_scale=1.0 / 1.2)
    add_box(bm, (1.2, -0.009, 0.055), (2.388, 0.022, 0.11), M_DARK)
    add_box(bm, (1.2, -0.04, 0.965), (2.392, 0.42, 0.05), M_STEEL_TBL, uv_scale=0.6)
    add_box(bm, (1.2, -0.255, 0.965), (2.388, 0.024, 0.062), M_STEEL)
    for (xc, w) in ((0.42, 0.64), (1.20, 0.68), (1.98, 0.64)):
        add_box(bm, (xc, -0.023, 0.52), (w, 0.026, 0.68), M_STEEL)

    # 不锈钢立柱、清晰透光玻璃隔断、横梁与菜名/窗口号牌
    for (xc, w) in ((0.045, 0.08), (0.80, 0.08), (1.60, 0.08), (2.355, 0.08)):
        add_box(bm, (xc, 0.04, 1.86), (w, 0.12, 1.77), M_STEEL)
    for (x0, x1) in ((0.085, 0.760), (0.840, 1.560), (1.640, 2.315)):
        add_box(bm, ((x0 + x1) * 0.5, 0.04, 1.90), (x1 - x0, 0.014, 0.96), M_GLASS)  # z=1.42..2.38
    add_box(bm, (1.2, 0.04, 1.40), (2.392, 0.10, 0.04), M_STEEL)
    add_box(bm, (1.2, 0.03, 2.55), (2.394, 0.18, 0.38), M_STEEL)
    add_box(bm, (1.2, 0.10, 3.07), (2.4, 0.20, 0.66), M_WALL)
    add_textured_box(bm, (1.2, -0.008, 2.975), (0.54, 0.022, 0.20), "-Y", wkey, M_WALL)
    for i, dk in enumerate(dishes):
        add_textured_box(bm, (0.44 + i * 0.76, -0.068, 2.55), (0.64, 0.022, 0.24), "-Y", dk, M_STEEL)

    # 刷卡机（右侧立柱上）
    add_box(bm, (2.30, -0.06, 1.21), (0.18, 0.11, 0.22), M_DARK)
    add_box(bm, (2.30, -0.118, 1.275), (0.125, 0.012, 0.062), M_PLASTIC, color=P_SCREEN)
    add_box(bm, (2.30, -0.118, 1.190), (0.125, 0.010, 0.078), M_PLASTIC, color=P_KEYPAD)

    # 厨房侧保温台、大号不锈钢方盘菜肴（带起伏与打菜勺）以及有厚度有吊杆的保温灯罩
    add_box(bm, (1.2, 0.68, 0.48), (2.22, 0.58, 0.64), M_STEEL)
    for (lx, ly) in ((0.16, 0.44), (2.24, 0.44), (0.16, 0.90), (2.24, 0.90)):
        add_box(bm, (lx, ly, 0.09), (0.06, 0.06, 0.18), M_STEEL)
    add_box(bm, (1.2, 0.68, 0.82), (2.26, 0.62, 0.04), M_STEEL)
    # 悬臂吊灯横梁（从窗口顶部横梁伸入厨房侧）
    add_box(bm, (1.2, 0.68, 2.56), (2.24, 0.06, 0.06), M_FRAME)
    for lx in (0.16, 2.24):
        add_box(bm, (lx, 0.38, 2.56), (0.06, 0.64, 0.06), M_FRAME)

    for i, dk in enumerate(dishes):
        xc = xcs[i]
        _add_serving_tray_food(bm, xc, 0.68, 0.84, dk, seed_base=win_idx * 41 + i * 13)
        _add_heat_lamp(bm, xc, 0.68, 2.54, 1.38)
    return bm


def build_table(far=False):
    """六人连体餐桌 2.34 x 1.86 x 0.77（适配 0.9m 宽角色坐入：座距 0.80m，桌沿到座前沿 0.19m，桌面带划痕水渍贴图）。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.7475), (2.34, 0.76, 0.045), M_STEEL_TBL, uv_scale=0.55)
        add_box(bm, (0.0, -0.75, 0.455), (2.06, 0.36, 0.05), M_PLASTIC, color=P_TEAL)
        add_box(bm, (0.0, 0.75, 0.455), (2.06, 0.36, 0.05), M_PLASTIC, color=P_TEAL)
        add_box(bm, (0.0, 0.0, 0.36), (0.07, 0.07, 0.72), M_STEEL)
        add_box(bm, (0.0, 0.0, 0.31), (0.07, 1.54, 0.07), M_STEEL)
        return bm

    # 桌面使用 Mat_Steel_Table（拉丝不锈钢 + 划痕与轻微水渍）
    add_box(bm, (0.0, 0.0, 0.7475), (2.34, 0.76, 0.045), M_STEEL_TBL, bevel=0.018, uv_scale=0.55)
    for sy in (-0.30, 0.30):
        add_box(bm, (0.0, sy, 0.70), (2.02, 0.05, 0.06), M_STEEL)
    for lx in (-0.76, 0.0, 0.76):
        add_box(bm, (lx, 0.0, 0.70), (0.06, 0.64, 0.05), M_STEEL)
        add_box(bm, (lx, 0.0, 0.36), (0.068, 0.068, 0.72), M_STEEL)
        add_box(bm, (lx, 0.0, 0.31), (0.060, 1.52, 0.068), M_STEEL)
        for sy in (-0.73, 0.73):
            add_box(bm, (lx, sy, 0.375), (0.088, 0.135, 0.13), M_STEEL)
    # 略旧的饭堂配色塑料座面（z = 0.43..0.485，y 中心 ±0.75，桌沿 ±0.38 -> 间隙 0.19m）
    seat_cols = {
        (-1, -1): P_TEAL, (-1, 0): P_ORANGE, (-1, 1): P_YELLOW,
        ( 1, -1): P_BLUE, ( 1, 0): P_GREEN,  ( 1, 1): P_RED,
    }
    for sy in (-1, 1):
        for kx in (-1, 0, 1):
            add_box(bm, (kx * 0.80, sy * 0.75, 0.4575), (0.52, 0.36, 0.055), M_PLASTIC,
                    color=seat_cols[(sy, kx)], bevel=0.018)
    return bm


BOWL_PROFILE = [
    (0.0, 0.0), (0.040, 0.0), (0.064, 0.016), (0.086, 0.048), (0.092, 0.064),
    (0.085, 0.064), (0.058, 0.022), (0.036, 0.010), (0.0, 0.010),
]
PLATE_PROFILE = [
    (0.0, 0.0), (0.076, 0.0), (0.118, 0.012), (0.134, 0.026),
    (0.128, 0.030), (0.106, 0.020), (0.072, 0.011), (0.0, 0.011),
]
DEEP_PLATE_PROFILE = [
    (0.0, 0.0), (0.072, 0.0), (0.106, 0.018), (0.118, 0.042),
    (0.112, 0.044), (0.096, 0.022), (0.068, 0.010), (0.0, 0.010),
]


def build_soup_table(far=False):
    """免费汤台 1.50 x 0.75；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.86), (1.50, 0.75, 0.05), M_STEEL)
        add_box(bm, (0.0, 0.0, 0.46), (1.36, 0.60, 0.80), M_STEEL)
        add_cyl(bm, (-0.25, 0.0, 0.89), (-0.25, 0.0, 1.34), 0.21, segs=8, mat=M_STEEL)
        add_cyl(bm, (0.42, 0.0, 0.90), (0.42, 0.0, 1.02), 0.085, segs=6, mat=M_CERAMIC)
        return bm
    add_box(bm, (0.0, 0.0, 0.88), (1.50, 0.75, 0.04), M_STEEL_TBL, uv_scale=0.6)
    add_box(bm, (0.0, 0.0, 0.4675), (1.36, 0.60, 0.815), M_STEEL)
    add_box(bm, (0.0, 0.0, 0.04), (1.30, 0.54, 0.08), M_DARK)
    add_cyl(bm, (-0.25, 0.0, 0.89), (-0.25, 0.0, 1.33), 0.21, segs=14, mat=M_STEEL)
    add_cyl(bm, (-0.25, 0.0, 1.32), (-0.25, 0.0, 1.36), 0.225, segs=14, mat=M_STEEL)
    add_cyl(bm, (-0.25, 0.0, 1.35), (-0.25, 0.0, 1.405), 0.032, segs=8, mat=M_STEEL)
    add_cyl(bm, (-0.02, -0.19, 1.30), (0.10, -0.33, 1.46), 0.013, segs=6, mat=M_STEEL)
    for k in range(2):
        add_lathe(bm, 0.42, 0.0, [(r, z + 0.90 + k * 0.024) for r, z in BOWL_PROFILE], 10, M_CERAMIC)
    add_textured_box(bm, (0.30, -0.307, 0.58), (0.54, 0.02, 0.22), "-Y", "sign_soup", M_STEEL)
    return bm


def build_handwash(far=False):
    """洗手池 1.80 x 0.55；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.825), (1.80, 0.55, 0.05), M_STEEL)
        add_box(bm, (0.0, 0.02, 0.46), (1.76, 0.48, 0.72), M_STEEL)
        add_box(bm, (0.0, 0.26, 1.00), (1.76, 0.03, 0.32), M_STEEL)
        return bm
    add_box(bm, (0.0, 0.02, 0.46), (1.76, 0.48, 0.72), M_STEEL)
    add_box(bm, (0.0, 0.04, 0.07), (1.66, 0.38, 0.14), M_DARK)
    add_box(bm, (0.0, 0.0, 0.825), (1.80, 0.55, 0.05), M_STEEL)
    add_box(bm, (0.0, 0.03, 0.852), (1.50, 0.30, 0.012), M_PLASTIC, color=P_BASIN)
    for fx in (-0.55, 0.0, 0.55):
        add_cyl(bm, (fx, 0.17, 0.845), (fx, 0.17, 1.10), 0.016, segs=8, mat=M_STEEL)
        add_cyl(bm, (fx, 0.17, 1.09), (fx, 0.01, 1.09), 0.014, segs=8, mat=M_STEEL)
        add_box(bm, (fx, 0.195, 1.03), (0.06, 0.05, 0.025), M_STEEL)
    for sx in (-0.25, 0.25):
        add_box(bm, (sx, 0.215, 0.928), (0.10, 0.085, 0.16), M_PLASTIC, color=P_SOAP)
    add_box(bm, (0.0, 0.258, 0.995), (1.76, 0.03, 0.31), M_STEEL)
    add_box(bm, (0.0, 0.2725, 1.55), (1.20, 0.025, 0.70), M_STEEL)
    add_textured_box(bm, (0.0, 0.237, 1.0), (0.52, 0.02, 0.215), "-Y", "sign_handwash", M_STEEL)
    return bm


def build_dishwash(far=False):
    """洗碗槽 1.80 x 0.60；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.86), (1.80, 0.60, 0.04), M_STEEL)
        add_box(bm, (0.0, 0.0, 0.48), (1.76, 0.54, 0.72), M_STEEL)
        add_box(bm, (0.0, 0.26, 1.005), (1.76, 0.03, 0.29), M_STEEL)
        return bm
    add_box(bm, (0.0, 0.0, 0.48), (1.76, 0.54, 0.72), M_STEEL)
    add_box(bm, (0.0, 0.0, 0.07), (1.66, 0.44, 0.14), M_DARK)
    add_box(bm, (0.0, 0.0, 0.86), (1.80, 0.60, 0.04), M_STEEL)
    for bx in (-0.42, 0.42):
        add_box(bm, (bx, 0.02, 0.882), (0.62, 0.38, 0.012), M_PLASTIC, color=P_BASIN)
    for fx in (-0.42, 0.42):
        add_cyl(bm, (fx, 0.215, 0.875), (fx, 0.215, 1.15), 0.018, segs=8, mat=M_STEEL)
        add_cyl(bm, (fx, 0.215, 1.15), (fx, 0.21, 1.27), 0.014, segs=8, mat=M_STEEL)
        add_cyl(bm, (fx, 0.21, 1.27), (fx, 0.06, 1.21), 0.014, segs=8, mat=M_STEEL)
    add_box(bm, (0.80, 0.20, 0.96), (0.08, 0.06, 0.16), M_PLASTIC, color=P_SOAP)
    add_box(bm, (0.0, 0.26, 1.005), (1.76, 0.03, 0.29), M_STEEL)
    add_textured_box(bm, (0.0, 0.237, 1.02), (0.52, 0.02, 0.215), "-Y", "sign_dishwash", M_STEEL)
    return bm


def build_dishreturn(far=False):
    """残食回收台 1.60 x 0.70；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.825), (1.60, 0.70, 0.05), M_STEEL)
        add_box(bm, (0.0, 0.03, 0.46), (1.56, 0.56, 0.68), M_STEEL)
        add_box(bm, (0.0, -0.06, 0.96), (0.96, 0.46, 0.22), M_PLASTIC, color=P_BIN)
        return bm
    add_box(bm, (0.0, 0.03, 0.46), (1.56, 0.56, 0.68), M_STEEL)
    add_box(bm, (0.0, 0.03, 0.07), (1.46, 0.46, 0.14), M_DARK)
    add_box(bm, (0.0, 0.0, 0.825), (1.60, 0.70, 0.05), M_STEEL_TBL, uv_scale=0.6)
    add_box(bm, (0.0, -0.06, 0.858), (0.93, 0.43, 0.020), M_PLASTIC, color=P_BIN)
    add_box(bm, (0.0, -0.275, 0.965), (0.96, 0.03, 0.22), M_PLASTIC, color=P_BIN)
    add_box(bm, (0.0, 0.155, 0.965), (0.96, 0.03, 0.22), M_PLASTIC, color=P_BIN)
    add_box(bm, (-0.465, -0.06, 0.9675), (0.03, 0.40, 0.225), M_PLASTIC, color=P_BIN)
    add_box(bm, (0.465, -0.06, 0.9675), (0.03, 0.40, 0.225), M_PLASTIC, color=P_BIN)
    add_deformed_chunk(bm, (0.02, -0.06, 0.95), (0.58, 0.26, 0.10), M_FOOD_M, F_SCRAP, "rice", subdiv=1, seed=11)
    add_deformed_chunk(bm, (-0.16, -0.04, 0.98), (0.28, 0.18, 0.08), M_FOOD_G, F_SCRAP2, "spinach", subdiv=1, seed=12)
    add_box(bm, (-0.64, -0.16, 0.875), (0.24, 0.20, 0.016), M_STEEL, rot=(math.radians(14), 0, math.radians(8)))
    add_box(bm, (0.635, -0.20, 0.862), (0.28, 0.21, 0.03), M_STEEL)
    add_box(bm, (0.0, 0.32, 1.05), (1.54, 0.04, 0.46), M_STEEL)
    add_textured_box(bm, (0.0, 0.293, 1.07), (0.52, 0.02, 0.215), "-Y", "sign_dishreturn", M_STEEL)
    return bm


def build_tv(far=False):
    """壁挂电视 1.46 x 0.86；正面朝 -Y。"""
    bm = new_bm()
    add_box(bm, (0.0, -0.02, 0.0), (1.46, 0.06, 0.86), M_DARK)
    if far:
        pts = [(-0.67, -0.056, -0.377), (0.67, -0.056, -0.377), (0.67, -0.056, 0.377), (-0.67, -0.056, 0.377)]
        add_sheet(bm, pts, M_TV, region_key="tv_full")
        return bm
    add_textured_box(bm, (0.0, -0.056, 0.0), (1.34, 0.012, 0.75375), "-Y", "tv_full", M_DARK, mat_face=M_TV)
    add_box(bm, (0.0, -0.055, -0.40), (0.30, 0.012, 0.024), M_PLASTIC, color=P_SPEAKER)
    add_box(bm, (0.60, -0.055, -0.401), (0.024, 0.012, 0.012), M_PLASTIC, color=P_LED)
    add_textured_box(bm, (0.0, -0.008, -0.56), (0.54, 0.024, 0.11), "-Y", "sign_mingchu", M_DARK)
    add_box(bm, (0.45, -0.0075, -0.59), (0.06, 0.025, 0.32), M_PLASTIC, color=P_CONDUIT)
    return bm


def build_fan(far=False):
    """三叶吊扇（适配 4.30m 高净高，吊杆长 0.72m，扇叶距地约 3.50m）。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, -0.36), (0.05, 0.05, 0.72), M_STEEL)
        add_box(bm, (0.0, 0.0, -0.78), (0.20, 0.20, 0.14), M_STEEL)
        add_box(bm, (0.0, 0.0, -0.765), (1.42, 0.13, 0.02), M_PLASTIC, color=P_BLUEBLADE)
        return bm
    add_cyl(bm, (0.0, 0.0, 0.005), (0.0, 0.0, -0.07), 0.09, segs=10, mat=M_STEEL)
    add_cyl(bm, (0.0, 0.0, 0.0), (0.0, 0.0, -0.72), 0.018, segs=8, mat=M_STEEL)
    add_cyl(bm, (0.0, 0.0, -0.68), (0.0, 0.0, -0.84), 0.105, segs=12, mat=M_STEEL)
    add_cyl(bm, (0.0, 0.0, -0.83), (0.0, 0.0, -0.87), 0.06, segs=8, mat=M_STEEL)
    for k in range(3):
        th = math.radians(k * 120.0 + 25.0)
        cx, cy = math.cos(th), math.sin(th)
        add_box(bm, (0.17 * cx, 0.17 * cy, -0.765), (0.26, 0.035, 0.012), M_STEEL, rot=(0, 0, th))
        add_box(bm, (0.45 * cx, 0.45 * cy, -0.765), (0.54, 0.13, 0.012), M_PLASTIC,
                color=P_BLUEBLADE, rot=(math.radians(11.0), 0.0, th))
    return bm


def build_tube(far=False):
    """LED 辅助灯管 1.26 x 0.13（带双吊杆贴顶安装）。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, -0.06), (1.22, 0.10, 0.05), M_TUBE)
        return bm
    add_box(bm, (0.0, 0.0, -0.0225), (1.26, 0.13, 0.045), M_CERAMIC)
    add_box(bm, (0.0, 0.0, -0.065), (1.20, 0.095, 0.050), M_TUBE)
    for sx in (-0.45, 0.45):
        add_box(bm, (sx, 0.0, -0.004), (0.04, 0.15, 0.028), M_STEEL)
    return bm


def build_rail(far=False):
    """排队栏杆 1.80 x 0.32 x 0.99。"""
    bm = new_bm()
    if far:
        for px in (0.16, 1.64):
            add_box(bm, (px, 0.16, 0.495), (0.06, 0.06, 0.99), M_STEEL)
        add_box(bm, (0.9, 0.16, 0.835), (1.40, 0.014, 0.07), M_PLASTIC, color=P_BELT)
        return bm
    for px in (0.16, 1.64):
        add_cyl(bm, (px, 0.16, 0.0), (px, 0.16, 0.04), 0.16, segs=10, mat=M_DARK)
        add_cyl(bm, (px, 0.16, 0.02), (px, 0.16, 0.95), 0.030, segs=8, mat=M_STEEL)
        add_cyl(bm, (px, 0.16, 0.93), (px, 0.16, 0.99), 0.038, segs=8, mat=M_STEEL)
        add_box(bm, (0.165 if px < 1.0 else 1.635, 0.16, 0.845), (0.075, 0.05, 0.11), M_DARK)
    add_box(bm, (0.9, 0.16, 0.835), (1.44, 0.012, 0.07), M_PLASTIC, color=P_BELT)
    return bm


def build_board(far=False):
    """门口宣传栏 3.0 x 0.12 x 2.55；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_box(bm, (1.5, 0.06, 1.165), (3.0, 0.10, 2.33), M_PLASTIC, color=P_BOARDDARK)
        add_textured_box(bm, (1.5, 0.0175, 2.44), (2.75, 0.035, 0.22), "-Y", "notice_header", M_PLASTIC, side_color=P_BOARDDARK)
        return bm
    add_box(bm, (1.5, 0.06, 1.64), (3.0, 0.10, 1.38), M_PLASTIC, color=P_BOARDDARK)
    for lx in (0.28, 2.72):
        add_box(bm, (lx, 0.06, 0.513), (0.09, 0.088, 1.014), M_STEEL)
        add_box(bm, (lx, 0.06, 0.015), (0.16, 0.12, 0.03), M_STEEL)
    add_textured_box(bm, (1.5, 0.0175, 2.435), (2.75, 0.035, 0.23), "-Y", "notice_header", M_PLASTIC, side_color=P_BOARDDARK)
    for i, pk in enumerate(("poster_health", "poster_snack", "poster_mingchu", "poster_menu")):
        add_textured_box(bm, (0.42 + i * 0.72, -0.003, 1.55), (0.66, 0.02, 0.98), "-Y", pk, M_CERAMIC)
    return bm


def build_wall_board(region_key, far=False):
    """墙挂框牌（价目牌 / 卫生值日表），1.18 x 0.96；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_sheet(bm, [(-0.58, -0.02, -0.47), (0.58, -0.02, -0.47),
                       (0.58, -0.02, 0.47), (-0.58, -0.02, 0.47)], M_TEXT, region_key=region_key)
        return bm
    add_box(bm, (0.0, -0.014, 0.0), (1.24, 0.028, 1.02), M_FRAME)
    add_textured_box(bm, (0.0, -0.028, 0.0), (1.16, 0.014, 0.94), "-Y", region_key, M_STEEL)
    return bm


def build_banner(far=False):
    """墙挂横幅 2.8 x 0.34；正面朝 -Y。"""
    bm = new_bm()
    if far:
        add_sheet(bm, [(-1.4, -0.01, -0.17), (1.4, -0.01, -0.17), (1.4, -0.01, 0.17), (-1.4, -0.01, 0.17)],
                  M_TEXT, region_key="banner")
        return bm
    add_textured_box(bm, (0.0, -0.008, 0.0), (2.8, 0.02, 0.34), "-Y", "banner", M_PLASTIC, side_color=P_BELT)
    return bm


# =============================================================================
# 6. HERO CLOSE-UP FOOD & LUNCHBOX PROPS (单份 <= 900 tris，且各有 <= 1/4 远景版)
# =============================================================================

def build_dish_chicken_leg(far=False):
    """特写卤鸡腿：油亮带皮连续雕塑腿肉 + 缩回皮口 + 露骨与双髁骨节 + 浓卤汁 + 葱花。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.022), 0.10, 0.125, segs=8, mat=M_CERAMIC)
        add_cyl(bm, (-0.07, 0, 0.05), (0.06, 0, 0.055), 0.044, 0.018, segs=6, mat=M_FOOD_G, color=F_CHICK_SKIN, food_key="chicken")
        add_cyl(bm, (0.06, 0, 0.055), (0.12, 0, 0.068), 0.011, 0.015, segs=5, mat=M_FOOD_M, color=F_BONE, food_key="rice")
        return bm

    add_lathe(bm, 0.0, 0.0, PLATE_PROFILE, 20, M_CERAMIC)
    # 盘底柔和圆润油亮浅卤汁（22 边圆润轮廓，绝不显生硬多边形）
    add_cyl(bm, (0.0, 0.0, 0.011), (0.0, 0.0, 0.0145), 0.072, 0.070, segs=22,
            mat=M_FOOD_G, color=F_GRAVY, food_key="chicken")

    # 连续雕塑鸡腿主体（饱满油亮大腿肉 -> 焦香皮口，略向 -X 居中让整根鸡腿+双骨节完整在盘中展示）
    t = new_bm()
    stations = [
        (-0.098, 0.000, 0.000, 1.00),
        (-0.092, 0.025, 0.004, 1.06),
        (-0.074, 0.043, 0.008, 1.14),
        (-0.048, 0.050, 0.011, 1.16),
        (-0.020, 0.045, 0.008, 1.12),
        ( 0.008, 0.035, 0.004, 1.05),
        ( 0.032, 0.024, 0.001, 1.00),
        ( 0.050, 0.017, 0.000, 0.96),
        ( 0.056, 0.015, 0.000, 0.95),
        ( 0.052, 0.010, 0.000, 1.00),
    ]
    segs = 14
    rings = []
    for idx, (lx, rad, z_bulge, y_sc) in enumerate(stations):
        if rad < 1e-6:
            rings.append(("p", t.verts.new((lx, 0.0, z_bulge))))
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                wob = 1.0 + 0.045 * math.sin(a * 3.0 + idx * 0.7)
                ly = rad * y_sc * math.cos(a) * wob
                lz = rad * 0.88 * math.sin(a) * wob + z_bulge
                if lz < -rad * 0.72:
                    lz = -rad * 0.72
                ring.append(t.verts.new((lx, ly, lz)))
            rings.append(("r", ring))
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        if a[0] == "r" and b[0] == "r":
            for i in range(segs):
                j = (i + 1) % segs
                t.faces.new((a[1][i], a[1][j], b[1][j], b[1][i]))
        elif a[0] == "p" and b[0] == "r":
            for i in range(segs):
                j = (i + 1) % segs
                t.faces.new((a[1], b[1][j], b[1][i]))
    m_leg = Matrix.Translation((-0.022, 0.0, 0.052)) @ Euler((0.0, math.radians(-10.0), math.radians(10.0)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=m_leg, verts=t.verts)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    _food_uv(t, "chicken", uv_span=0.16)
    col = t.loops.layers.color["Col"]
    for f in t.faces:
        f.material_index = M_FOOD_G
        f.smooth = True
        c_loc = f.calc_center_median()
        if c_loc.x > 0.026:
            cf = F_CHICK_DARK
        elif f.normal.z > 0.35:
            cf = scale_col(F_CHICK_SKIN, 1.15)
        else:
            cf = F_CHICK_SKIN
        for l in f.loops:
            l[col] = (cf[0], cf[1], cf[2], 1.0)
    merge(bm, t)

    # 露出骨柄 + 鲜明双髁骨节（骨杆两头粗中间细，末端两颗饱满关节髁！）
    p_bone0 = m_leg @ Vector((0.048, 0.0, 0.0))
    p_bone1 = m_leg @ Vector((0.108, 0.0, 0.002))
    add_cyl(bm, p_bone0, p_bone1, 0.010, 0.013, segs=8, mat=M_FOOD_M, color=F_BONE, food_key="rice")
    # 肉皮交界微红褐筋膜环
    add_cyl(bm, m_leg @ Vector((0.046, 0.0, 0.0)), m_leg @ Vector((0.058, 0.0, 0.0)),
            0.0145, 0.011, segs=8, mat=M_FOOD_G, color=F_CHICK_DARK, food_key="chicken")
    k1 = m_leg @ Vector((0.116,  0.011,  0.004))
    k2 = m_leg @ Vector((0.116, -0.011, -0.002))
    k3 = m_leg @ Vector((0.108,  0.000,  0.002))
    add_deformed_chunk(bm, k1, (0.024, 0.021, 0.022), M_FOOD_M, F_BONE, "rice", subdiv=1, crinkle=0.05, seed=151)
    add_deformed_chunk(bm, k2, (0.024, 0.021, 0.022), M_FOOD_M, F_BONE, "rice", subdiv=1, crinkle=0.05, seed=152)
    add_deformed_chunk(bm, k3, (0.020, 0.022, 0.019), M_FOOD_M, F_CHICK_MEAT, "rice", subdiv=1, crinkle=0.05, seed=153)

    # 贴在鸡皮表面的几粒葱花与白芝麻点缀
    for idx, (lx, ly, lz) in enumerate(((-0.044, 0.014, 0.046), (-0.018, -0.016, 0.041), (-0.066, -0.008, 0.042))):
        pt = m_leg @ Vector((lx, ly, lz))
        add_box(bm, pt, (0.010, 0.008, 0.0035), M_FOOD_G, color=F_SCALLION,
                rot=(0.1 * idx, 0.15, 0.6 * idx), food_key="spinach")
    return bm


def build_dish_tomato_egg(far=False):
    """特写番茄炒蛋：圆润红橙浓汤汁底 + 饱满密集的折叠金黄炒蛋块与深红番茄瓣交错紧贴（零悬空！）。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.022), 0.10, 0.125, segs=8, mat=M_CERAMIC)
        add_cyl(bm, (0, 0, 0.016), (0, 0, 0.042), 0.092, 0.070, segs=8, mat=M_FOOD_G, color=F_SAUCE_TOM, food_key="tomato")
        add_box(bm, (-0.02, 0.01, 0.046), (0.06, 0.05, 0.026), M_FOOD_M, color=F_EGG, food_key="egg")
        return bm

    add_lathe(bm, 0.0, 0.0, PLATE_PROFILE, 16, M_CERAMIC)
    # 1) 盘底圆润红橙番茄蛋汤汁（22 边平滑圆沿，铺满盘心，z = 0.011 .. 0.022）
    add_cyl(bm, (0.0, 0.0, 0.011), (0.0, 0.0, 0.022), 0.094, 0.098, segs=22,
            mat=M_FOOD_G, color=F_SAUCE_TOM, food_key="tomato")

    # 2) 密集堆叠的蓬松折叠金黄炒蛋块（8 块大瓣，紧实盖住汤底）
    egg_specs = [
        (-0.052,  0.036, 0.027, (0.064, 0.048, 0.026), ( 0.10,  0.14,  0.40)),
        ( 0.046,  0.038, 0.028, (0.062, 0.046, 0.028), (-0.12,  0.10, -0.55)),
        (-0.054, -0.030, 0.027, (0.060, 0.048, 0.026), ( 0.08, -0.15,  1.10)),
        ( 0.046, -0.038, 0.028, (0.064, 0.046, 0.026), (-0.08,  0.12,  2.10)),
        (-0.006,  0.002, 0.032, (0.070, 0.052, 0.028), ( 0.14, -0.08,  0.20)),
        (-0.026, -0.044, 0.028, (0.054, 0.040, 0.025), ( 0.12,  0.08, -0.90)),
        ( 0.020,  0.020, 0.046, (0.056, 0.042, 0.025), (-0.18,  0.16,  1.45)),
        (-0.018, -0.014, 0.045, (0.054, 0.040, 0.024), ( 0.15, -0.12,  0.65)),
    ]
    for i, (x, y, z, sz, rot) in enumerate(egg_specs):
        add_deformed_chunk(bm, (x, y, z), sz, M_FOOD_M, F_EGG if i % 2 == 0 else F_EGG2,
                           "egg", subdiv=1, rot=rot, crinkle=0.25, flatten_z=0.76, seed=130 + i)

    # 3) 8 块深红鲜亮番茄月牙瓣（与蛋块交错嵌合，饱满有层次，零悬空）
    tom_specs = [
        (-0.006,  0.054, 0.027, 0.037, 78, 0.023, ( 0.15,  0.12, -1.2)),
        ( 0.062,  0.002, 0.027, 0.036, 76, 0.023, (-0.12,  0.18,  2.6)),
        (-0.066,  0.004, 0.026, 0.036, 74, 0.023, ( 0.18, -0.10,  0.4)),
        ( 0.006, -0.054, 0.027, 0.037, 78, 0.023, (-0.14, -0.12,  1.5)),
        ( 0.032,  0.052, 0.027, 0.032, 72, 0.021, ( 0.10, -0.14, -2.1)),
        (-0.046,  0.052, 0.027, 0.032, 72, 0.021, (-0.12,  0.12,  0.8)),
        (-0.024,  0.018, 0.044, 0.035, 74, 0.022, ( 0.22, -0.14, -0.5)),
        ( 0.026, -0.018, 0.043, 0.034, 72, 0.021, (-0.16,  0.20,  2.1)),
    ]
    for i, (x, y, z, r, arc, th, rot) in enumerate(tom_specs):
        add_wedge_prism(bm, (x, y, z), r, arc, th, M_FOOD_G, F_TOMATO, F_TOMATO_PULP, "tomato", rot=rot)

    # 4) 表面几粒翠绿葱花
    for i, (x, y, z) in enumerate(((-0.022, 0.018, 0.055), (0.020, 0.022, 0.057),
                                   (0.026, -0.016, 0.052), (-0.018, -0.014, 0.055))):
        add_box(bm, (x, y, z), (0.010, 0.008, 0.004), M_FOOD_G, color=F_SCALLION,
                rot=(0.1, 0.1, 0.8 * i), food_key="spinach")
    return bm


def build_dish_water_spinach(far=False):
    """特写炒空心菜：盘底清炒油汁 + 交错翠绿空心菜梗 + 油亮深绿尖叶 + 圆润蒜片。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.022), 0.10, 0.125, segs=8, mat=M_CERAMIC)
        add_deformed_chunk(bm, (0, 0, 0.038), (0.16, 0.14, 0.055), M_FOOD_G, F_LEAF, "spinach", subdiv=1, seed=201)
        return bm

    add_lathe(bm, 0.0, 0.0, PLATE_PROFILE, 16, M_CERAMIC)
    # 盘底油亮深绿蒜油（尺寸略收在菜堆下方，20 边圆润）
    add_cyl(bm, (0.0, 0.0, 0.011), (0.0, 0.0, 0.015), 0.074, 0.072, segs=20,
            mat=M_FOOD_G, color=scale_col(F_LEAF, 0.85), food_key="spinach")

    # 1) 交错堆叠的空心菜脆梗（12 根细长翠绿嫩梗）
    stems = [
        ((-0.078, -0.025, 0.019), ( 0.048,  0.036, 0.028)),
        ((-0.058,  0.046, 0.020), ( 0.070, -0.018, 0.026)),
        ((-0.070,  0.010, 0.024), ( 0.054,  0.004, 0.034)),
        ((-0.025, -0.064, 0.019), ( 0.038,  0.058, 0.032)),
        (( 0.060,  0.044, 0.022), (-0.044, -0.050, 0.035)),
        ((-0.050, -0.036, 0.030), ( 0.050,  0.020, 0.044)),
        ((-0.054,  0.028, 0.032), ( 0.042, -0.038, 0.046)),
        ((-0.018, -0.046, 0.034), ( 0.026,  0.048, 0.052)),
        ((-0.044, -0.005, 0.042), ( 0.046,  0.018, 0.054)),
        (( 0.038, -0.028, 0.038), (-0.038,  0.034, 0.055)),
        ((-0.062,  0.002, 0.028), ( 0.022,  0.056, 0.040)),
        (( 0.064, -0.012, 0.026), (-0.022, -0.054, 0.041)),
    ]
    for p0, p1 in stems:
        add_cyl(bm, p0, p1, 0.0055, 0.0046, segs=5, mat=M_FOOD_G, color=F_STEM, food_key="spinach")

    # 2) 油亮深绿尖形菜叶
    def add_leaf(center, length, width, rot, col):
        t = new_bm()
        hl = length * 0.5; hw = width * 0.5; th = 0.0036
        pts_top = [(-hl, 0.0, 0.0), (-hl * 0.25, -hw, th), (-hl * 0.25, hw, th),
                   ( hl * 0.35, -hw * 0.72, th * 1.4), ( hl * 0.35, hw * 0.72, th * 1.4), (hl, 0.0, -0.004)]
        pts_bot = [(x, y, z - th) for (x, y, z) in pts_top]
        vt = [t.verts.new(p) for p in pts_top]
        vb = [t.verts.new(p) for p in pts_bot]
        t.faces.new([vt[0], vt[1], vt[2]])
        t.faces.new([vt[1], vt[3], vt[4], vt[2]])
        t.faces.new([vt[3], vt[5], vt[4]])
        t.faces.new([vb[0], vb[2], vb[1]])
        t.faces.new([vb[1], vb[2], vb[4], vb[3]])
        t.faces.new([vb[3], vb[4], vb[5]])
        ring_idx = [0, 1, 3, 5, 4, 2]
        for i in range(len(ring_idx)):
            a = ring_idx[i]; b = ring_idx[(i + 1) % len(ring_idx)]
            t.faces.new([vb[a], vb[b], vt[b], vt[a]])
        m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(t, matrix=m, verts=t.verts)
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        _food_uv(t, "spinach", uv_span=length)
        _paint(t, col)
        for f in t.faces:
            f.material_index = M_FOOD_G
            f.smooth = True
        merge(bm, t)

    leaf_specs = [
        ((-0.048,  0.022, 0.032), 0.072, 0.032, ( 0.22,  0.18,  0.4), F_LEAF),
        (( 0.042,  0.028, 0.032), 0.070, 0.030, (-0.18,  0.22,  2.3), F_LEAF2),
        ((-0.040, -0.038, 0.030), 0.068, 0.032, ( 0.20, -0.18, -0.7), F_LEAF),
        (( 0.046, -0.030, 0.031), 0.072, 0.030, (-0.22, -0.16,  3.8), F_LEAF2),
        (( 0.002,  0.052, 0.033), 0.066, 0.028, ( 0.28,  0.08,  1.4), F_LEAF),
        (( 0.000, -0.052, 0.031), 0.066, 0.028, (-0.24,  0.10, -1.6), F_LEAF2),
        ((-0.024,  0.004, 0.048), 0.074, 0.034, ( 0.14,  0.25,  0.9), F_LEAF2),
        (( 0.024, -0.008, 0.047), 0.070, 0.032, (-0.15, -0.22,  2.8), F_LEAF),
        ((-0.002,  0.018, 0.058), 0.068, 0.030, ( 0.18, -0.14, -0.3), F_LEAF2),
        (( 0.010, -0.012, 0.057), 0.062, 0.028, (-0.12,  0.18,  1.9), F_LEAF),
    ]
    for pos, l, w, rot, col in leaf_specs:
        add_leaf(pos, l, w, rot, col)

    # 3) 4 片扁椭圆拍蒜片（圆柱薄片而非小方盒）
    for i, (gx, gy, gz) in enumerate(((-0.018, 0.020, 0.058), (0.022, 0.004, 0.053),
                                      (-0.032, -0.018, 0.044), (0.012, -0.026, 0.048))):
        add_cyl(bm, (gx, gy, gz - 0.0015), (gx, gy, gz + 0.0018), 0.008, 0.0075, segs=7,
                mat=M_FOOD_G, color=F_GARLIC, food_key="rice")
    return bm


def build_dish_steamed_egg(far=False):
    """特写蒸蛋：圆润深瓷碟内丝滑金黄蛋羹 + 柔和生抽香油刀纹面 + 细腻翠绿葱花圈（无硬边灰片）。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.038), 0.075, 0.112, segs=8, mat=M_CERAMIC)
        add_cyl(bm, (0, 0, 0.014), (0, 0, 0.038), 0.090, 0.100, segs=8, mat=M_FOOD_M, color=F_CUSTARD, food_key="custard")
        return bm

    add_lathe(bm, 0.0, 0.0, DEEP_PLATE_PROFILE, 22, M_CERAMIC)
    # 丝滑水蒸蛋主体（直接用油润 M_FOOD_G 呈现嫩滑布丁香油面，中心微凹柔和过渡，无突兀硬边灰圆片）
    egg_prof = [
        (0.0,   0.011),
        (0.068, 0.011),
        (0.098, 0.025),
        (0.105, 0.038),
        (0.096, 0.0415),
        (0.068, 0.0410),
        (0.036, 0.0392),
        (0.0,   0.0382),
    ]
    add_lathe(bm, 0.0, 0.0, egg_prof, 22, M_FOOD_G, color=F_WHITE, smooth=True, food_key="custard")
    # 细小翠绿葱花碎（紧贴中心凹面 z=0.039..0.042）
    for i, (cx, cy) in enumerate(((-0.020, 0.016), (0.022, 0.012), (-0.010, -0.020),
                                  (0.015, -0.016), (0.002, 0.004), (-0.032, -0.003), (0.004, 0.026))):
        add_cyl(bm, (cx, cy, 0.0388), (cx, cy, 0.0412), 0.0048, 0.0044, segs=6,
                mat=M_FOOD_G, color=F_SCALLION, food_key="spinach")
    return bm


def build_dish_braised_tofu(far=False):
    """特写红烧豆腐：圆润深琥珀浓卤汁 + 7 块焦金厚切倒角豆腐错落叠放 + 葱花红椒。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.022), 0.10, 0.125, segs=8, mat=M_CERAMIC)
        add_box(bm, (0, 0, 0.035), (0.13, 0.11, 0.036), M_FOOD_G, color=F_TOFU_CRUST, food_key="tofu")
        return bm

    add_lathe(bm, 0.0, 0.0, PLATE_PROFILE, 16, M_CERAMIC)
    # 浓亮深酱红烧芡汁底（22 边圆润）
    add_cyl(bm, (0.0, 0.0, 0.011), (0.0, 0.0, 0.020), 0.092, 0.095, segs=22,
            mat=M_FOOD_G, color=F_GRAVY, food_key="tofu")
    # 7 块焦黄浓酱厚豆腐
    slabs = [
        ((-0.050, -0.028, 0.026), (0.052, 0.044, 0.022), ( 0.05,  0.04,  0.25), F_TOFU_CRUST),
        (( 0.008, -0.044, 0.026), (0.054, 0.042, 0.022), (-0.04,  0.06, -0.20), F_TOFU_SIDE),
        (( 0.054, -0.002, 0.026), (0.050, 0.044, 0.022), ( 0.06, -0.05,  0.42), F_TOFU_CRUST),
        ((-0.030,  0.040, 0.026), (0.054, 0.044, 0.022), (-0.05, -0.04, -0.32), F_TOFU_SIDE),
        (( 0.028,  0.042, 0.026), (0.050, 0.042, 0.022), ( 0.04,  0.06,  0.65), F_TOFU_CRUST),
        ((-0.016,  0.002, 0.044), (0.054, 0.044, 0.022), ( 0.14, -0.10,  0.18), F_TOFU_CRUST),
        (( 0.028, -0.006, 0.043), (0.050, 0.042, 0.022), (-0.12,  0.14, -0.45), F_TOFU_SIDE),
    ]
    for pos, sz, rot, col in slabs:
        add_box(bm, pos, sz, M_FOOD_G, color=col, rot=rot, bevel=0.0045, smooth=True, food_key="tofu")
    for i, (cx, cy, cz) in enumerate(((-0.018, 0.004, 0.056), (0.024, -0.008, 0.055),
                                      (-0.048, -0.026, 0.038), (0.030, 0.040, 0.038))):
        add_box(bm, (cx, cy, cz), (0.010, 0.008, 0.004), M_FOOD_G, color=F_SCALLION,
                rot=(0.1, 0.08, i * 0.7), food_key="spinach")
    for cx, cy, cz in ((-0.004, -0.004, 0.056), (0.034, 0.004, 0.054)):
        add_box(bm, (cx, cy, cz), (0.009, 0.007, 0.004), M_FOOD_G, color=F_CHILI,
                rot=(0.05, 0.12, 0.5), food_key="tomato")
    return bm


def build_dish_rice(far=False):
    """特写白饭：白瓷碗内带清晰米粒纹理与蓬松勺印的立体米饭堆。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.062), 0.046, 0.090, segs=8, mat=M_CERAMIC)
        add_cyl(bm, (0, 0, 0.055), (0, 0, 0.095), 0.084, 0.045, segs=8, mat=M_FOOD_M, color=F_RICE, food_key="rice")
        return bm

    add_lathe(bm, 0.0, 0.0, BOWL_PROFILE, 16, M_CERAMIC)
    # 有机微起伏米饭穹顶（subdiv=2，精细顶点扰动+米粒贴图）
    t = new_bm()
    try:
        bmesh.ops.create_icosphere(t, subdivisions=2, radius=0.5)
    except TypeError:
        bmesh.ops.create_icosphere(t, subdivisions=2, diameter=0.5)
    rng = random.Random(171)
    for v in t.verts:
        x, y, z = v.co
        r_xy = math.hypot(x, y)
        # 碗内收窄，碗口以上蓬松隆起，带轻微饭勺压痕与自然米团凸起
        bump = 1.0 + 0.055 * math.sin(x * 16.0) * math.cos(y * 15.0) + 0.035 * (rng.random() - 0.5)
        if z < 0.0:
            v.co.x = x * 0.155
            v.co.y = y * 0.155
            v.co.z = 0.056 + z * 0.068
        else:
            v.co.x = x * 0.168 * bump
            v.co.y = y * 0.168 * bump
            v.co.z = 0.056 + z * 0.098 * bump
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    # 球面等距展开 UV（消除米堆侧缘拉伸条纹，每一面都均匀呈现饱满米粒！）
    u0, v0, u1, v1 = FOOD_UVRS["rice"]
    du, dv = u1 - u0, v1 - v0
    uv_l = t.loops.layers.uv["UVMap"]
    for f in t.faces:
        for l in f.loops:
            c = l.vert.co
            dx, dy, dz = c.x, c.y, max(0.0, c.z - 0.040)
            r = max(1e-4, math.hypot(dx, dy))
            # 方位角+极距平滑投影
            ang = math.atan2(dy, dx)
            polar = math.atan2(r, dz + 0.045) / (math.pi * 0.5)
            rx = 0.5 + 0.44 * polar * math.cos(ang)
            ry = 0.5 + 0.44 * polar * math.sin(ang)
            l[uv_l].uv = (u0 + min(0.98, max(0.02, rx)) * du, v0 + min(0.98, max(0.02, ry)) * dv)
    _paint(t, F_WHITE)
    for f in t.faces:
        f.material_index = M_FOOD_M
        f.smooth = True
    merge(bm, t)
    return bm


def build_dish_soup(far=False):
    """特写例汤（紫菜蛋花汤）：白瓷汤碗 + 浓郁金黄琥珀汤 + 墨黑紫菜丝 + 金黄蛋花絮 + 搭在碗沿的小白瓷勺。"""
    bm = new_bm()
    if far:
        add_cyl(bm, (0, 0, 0.0), (0, 0, 0.062), 0.046, 0.090, segs=8, mat=M_CERAMIC)
        add_cyl(bm, (0, 0, 0.044), (0, 0, 0.049), 0.076, 0.076, segs=8, mat=M_FOOD_G, color=F_SOUP, food_key="soup")
        return bm

    add_lathe(bm, 0.0, 0.0, BOWL_PROFILE, 20, M_CERAMIC)
    # 浓郁金黄琥珀汤体（z = 0.049，20 边圆润）
    add_cyl(bm, (0.0, 0.0, 0.014), (0.0, 0.0, 0.049), 0.042, 0.079, segs=20,
            mat=M_FOOD_G, color=F_SOUP, food_key="soup")
    # 立体微浮的深墨绿/紫黑色紫菜片（绝不发嫩绿）
    for i, (sx, sy, rz) in enumerate(((-0.026, 0.016, 0.4), (0.018, -0.022, 1.8), (-0.010, -0.032, -0.6), (0.024, 0.018, 2.5))):
        add_deformed_chunk(bm, (sx, sy, 0.0492), (0.038, 0.018, 0.005), M_FOOD_G, F_SEAWEED,
                           "spinach", subdiv=1, rot=(0.06, 0.05, rz), crinkle=0.32, flatten_z=0.45, seed=401 + i)
    # 立体浮起的鲜黄蛋花絮
    for i, (ex, ey, rz) in enumerate(((0.008, 0.026, 0.9), (-0.030, -0.008, -0.5), (0.004, -0.002, 2.2), (0.034, -0.004, 0.2))):
        add_deformed_chunk(bm, (ex, ey, 0.0498), (0.032, 0.016, 0.005), M_FOOD_M, F_EGG,
                           "egg", subdiv=1, rot=(0.05, 0.06, rz), crinkle=0.28, flatten_z=0.5, seed=410 + i)
    # 翠绿葱花点缀
    for i, (cx, cy) in enumerate(((-0.012, 0.026), (0.014, -0.008), (-0.020, -0.020), (0.002, 0.014))):
        add_cyl(bm, (cx, cy, 0.0485), (cx, cy, 0.0512), 0.0048, 0.0044, segs=6,
                mat=M_FOOD_G, color=F_SCALLION, food_key="spinach")
    # 斜搭在碗沿的一把带圆勺头的白瓷汤勺（瞬间拉满例汤辨识度！）
    add_box(bm, (0.062, 0.024, 0.066), (0.072, 0.014, 0.005), M_CERAMIC,
            rot=(0.0, math.radians(-26.0), math.radians(22.0)), bevel=0.002)
    add_cyl(bm, (0.026, 0.010, 0.046), (0.029, 0.011, 0.052), 0.018, 0.021, segs=10, mat=M_CERAMIC)
    return bm


def build_lunchbox_base(filled=True, far=False):
    """不锈钢三分格饭盒本体（校园统一款），原点在底面中心 z=0；搭配可独立打开的蓝色塑料盖 Prop_Lunchbox_Lid。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.028), (0.23, 0.17, 0.056), M_STEEL)
        if filled:
            add_box(bm, (-0.04, 0.0, 0.054), (0.11, 0.14, 0.020), M_FOOD_M, color=F_RICE, food_key="rice")
            add_box(bm, (0.06, 0.04, 0.054), (0.07, 0.06, 0.018), M_FOOD_G, color=F_LEAF, food_key="spinach")
        return bm

    # 不锈钢盒身（22.6 x 16.8 x 5.4cm，带倒角底、四壁、三分格隔板、卷沿与两端扣耳槽）
    add_box(bm, (0.0, 0.0, 0.005), (0.214, 0.156, 0.010), M_STEEL)
    add_box(bm, (0.0, -0.080, 0.029), (0.224, 0.008, 0.048), M_STEEL)
    add_box(bm, (0.0,  0.080, 0.029), (0.224, 0.008, 0.048), M_STEEL)
    add_box(bm, (-0.110, 0.0, 0.029), (0.008, 0.152, 0.048), M_STEEL)
    add_box(bm, ( 0.110, 0.0, 0.029), (0.008, 0.152, 0.048), M_STEEL)
    # 内部分格（左大格放白饭，右上格放炒空心菜，右下格放卤鸡腿）
    add_box(bm, (0.018, 0.0, 0.027), (0.007, 0.150, 0.042), M_STEEL)
    add_box(bm, (0.063, 0.0, 0.027), (0.086, 0.007, 0.040), M_STEEL)
    # 卷边口沿 (z = 0.052..0.057)
    for sy in (-0.084, 0.084):
        add_box(bm, (0.0, sy, 0.055), (0.238, 0.016, 0.007), M_STEEL)
    for sx in (-0.115, 0.115):
        add_box(bm, (sx, 0.0, 0.055), (0.016, 0.156, 0.007), M_STEEL)

    if filled:
        # 左侧白饭
        add_deformed_chunk(bm, (-0.048, 0.0, 0.036), (0.112, 0.136, 0.044), M_FOOD_M, F_WHITE, "rice",
                           subdiv=2, crinkle=0.10, seed=311)
        # 右上炒空心菜
        add_deformed_chunk(bm, (0.064, 0.040, 0.036), (0.072, 0.062, 0.034), M_FOOD_G, F_LEAF2, "spinach",
                           subdiv=1, crinkle=0.22, seed=312)
        add_cyl(bm, (0.042, 0.028, 0.046), (0.084, 0.050, 0.052), 0.0045, 0.004, segs=5,
                mat=M_FOOD_G, color=F_STEM, food_key="spinach")
        # 右下小鸡腿
        add_deformed_chunk(bm, (0.068, -0.040, 0.036), (0.068, 0.046, 0.036), M_FOOD_G, F_CHICK_SKIN, "chicken",
                           subdiv=1, rot=(0.0, -0.15, 0.25), crinkle=0.12, seed=313)
        add_cyl(bm, (0.042, -0.044, 0.038), (0.026, -0.048, 0.048), 0.0055, 0.007, segs=5,
                mat=M_FOOD_M, color=F_BONE, food_key="rice")
    return bm


def build_lunchbox_lid(far=False):
    """独立可开合的蓝色塑料盖（配四边卡扣耳 + 顶部加强筋 + 透气阀，原点在盖底沿 z=0）。"""
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.010), (0.244, 0.182, 0.020), M_LID_BLUE)
        return bm

    # 顶面主盖板（带倒角边缘与内凹密封槽）
    add_box(bm, (0.0, 0.0, 0.015), (0.242, 0.180, 0.011), M_LID_BLUE, bevel=0.004, smooth=True)
    # 四边下垂密封裙边 (z = 0.0..0.014)
    for sy in (-0.088, 0.088):
        add_box(bm, (0.0, sy, 0.007), (0.244, 0.008, 0.014), M_LID_BLUE)
    for sx in (-0.119, 0.119):
        add_box(bm, (sx, 0.0, 0.007), (0.008, 0.172, 0.014), M_LID_BLUE)
    # 顶面环形凸棱与透气小塞（极高辨识度的学校饭盒盖细节）
    for sy in (-0.062, 0.062):
        add_box(bm, (0.0, sy, 0.0215), (0.194, 0.007, 0.004), M_LID_BLUE)
    for sx in (-0.095, 0.095):
        add_box(bm, (sx, 0.0, 0.0215), (0.007, 0.120, 0.004), M_LID_BLUE)
    add_cyl(bm, (0.068, 0.036, 0.020), (0.068, 0.036, 0.026), 0.011, 0.010, segs=8, mat=M_LID_BLUE)
    # 四边翻折卡扣耳（左右各一，前后各一，微外张）
    for sx in (-1, 1):
        add_box(bm, (sx * 0.128, 0.0, -0.006), (0.007, 0.072, 0.026), M_LID_BLUE,
                rot=(0.0, sx * math.radians(-10.0), 0.0), bevel=0.002)
    for sy in (-1, 1):
        add_box(bm, (0.0, sy * 0.096, -0.006), (0.092, 0.007, 0.026), M_LID_BLUE,
                rot=(sy * math.radians(10.0), 0.0, 0.0), bevel=0.002)
    return bm


def build_spoon(far=False):
    bm = new_bm()
    if far:
        add_box(bm, (0.0, 0.0, 0.008), (0.15, 0.036, 0.012), M_CERAMIC)
        return bm
    sp = [(0.0, 0.0), (0.018, 0.0), (0.028, 0.006), (0.032, 0.022), (0.027, 0.024), (0.019, 0.010), (0.0, 0.008)]
    add_lathe(bm, 0.045, 0.0, sp, 10, M_CERAMIC, sy=1.35)
    add_box(bm, (-0.012, 0.0, 0.007), (0.13, 0.022, 0.008), M_CERAMIC)
    return bm


def build_chopsticks(far=False):
    bm = new_bm()
    if far:
        add_sheet(bm, [(-0.12, -0.012, 0.004), (0.12, -0.012, 0.004),
                       (0.12, 0.012, 0.004), (-0.12, 0.012, 0.004)], M_PLASTIC, color=P_CHOP)
        return bm
    add_tapered_bar(bm, (-0.12, 0.009, 0.0), 0.24, 0.008, 0.004, 0.006, M_PLASTIC, P_CHOP, rot_z=0.0)
    add_tapered_bar(bm, (-0.12, -0.011, 0.0), 0.24, 0.008, 0.004, 0.006, M_PLASTIC, P_CHOP, rot_z=-0.035)
    return bm


def build_card(far=False):
    bm = new_bm()
    if far:
        add_sheet(bm, [(-0.044, 0, 0), (0.044, 0, 0), (0.044, 0, 0.056), (-0.044, 0, 0.056)], M_TEXT, region_key="card_student")
        return bm
    add_textured_box(bm, (0.0, 0.0, 0.028), (0.088, 0.004, 0.056), "-Y", "card_student", M_PLASTIC, side_color=P_TEAL)
    return bm


# =============================================================================
# 7. SCENE ASSEMBLY & COLLISION PROXIES
# =============================================================================

def get_coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def finish_object(name, bm, coll, location=(0.0, 0.0, 0.0)):
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    for m in MATS:
        me.materials.append(m)
    me.update()
    try:
        if len(me.color_attributes):
            me.color_attributes.active_color_index = 0
            me.color_attributes.render_color_index = 0
    except Exception:
        pass
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    obj.location = Vector(location)
    return obj


def tri_count_mesh(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    n = len(bm.faces)
    bm.free()
    return n


def place_inst(proto, name, loc, rot_z_deg=0.0, coll=None):
    ob = bpy.data.objects.new(name, proto.data)
    (coll or get_coll("Hall")).objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return ob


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


def dist_to_poly(x, y, poly):
    return min(dist_pt_seg(x, y, *poly[i], *poly[(i + 1) % len(poly)]) for i in range(len(poly)))


def build_scene():
    for c in ("Modules", "Hall", "SmallProps", "RenderRig", "Collision"):
        get_coll(c)
    c_mod = get_coll("Modules")
    c_hall = get_coll("Hall")
    c_small = get_coll("SmallProps")

    protos = {}

    def proto(name, bm, z_show=0.0):
        ob = finish_object(name, bm, c_mod, (0.0, 0.0, z_show))
        protos[name] = ob
        return ob

    # ---- 模块原型与远景 LOD (每个远景 <= 主件 1/4) ----
    proto("Mod_Col_0.5", build_col(False))
    proto("Mod_Col_0.5_far", build_col(True))
    for w in (1, 2, 3, 4):
        nm = "Mod_Window_2.4m" if w == 1 else "Mod_Window_2.4m_W%d" % w
        proto(nm, build_window(w, False))
        proto(nm + "_far", build_window(w, True))
    proto("Mod_Table_6P", build_table(False))
    proto("Mod_Table_6P_far", build_table(True))
    proto("Mod_SoupTable", build_soup_table(False))
    proto("Mod_SoupTable_far", build_soup_table(True))
    proto("Mod_HandWash", build_handwash(False))
    proto("Mod_HandWash_far", build_handwash(True))
    proto("Mod_DishWash", build_dishwash(False))
    proto("Mod_DishWash_far", build_dishwash(True))
    proto("Mod_DishReturn", build_dishreturn(False))
    proto("Mod_DishReturn_far", build_dishreturn(True))
    proto("Mod_TV_Wall", build_tv(False), 2.2)
    proto("Mod_TV_Wall_far", build_tv(True), 2.2)
    proto("Mod_Fan_Ceiling", build_fan(False), 3.0)
    proto("Mod_Fan_Ceiling_far", build_fan(True), 3.0)
    proto("Mod_Light_Tube", build_tube(False), 3.2)
    proto("Mod_Light_Tube_far", build_tube(True), 3.2)
    proto("Mod_QueueRail_1p8", build_rail(False))
    proto("Mod_QueueRail_1p8_far", build_rail(True))
    proto("Mod_NoticeBoard", build_board(False))
    proto("Mod_NoticeBoard_far", build_board(True))
    proto("Mod_PriceBoard", build_wall_board("board_price", False), 1.6)
    proto("Mod_PriceBoard_far", build_wall_board("board_price", True), 1.6)
    proto("Mod_DutyBoard", build_wall_board("board_duty", False), 1.6)
    proto("Mod_DutyBoard_far", build_wall_board("board_duty", True), 1.6)
    proto("Mod_Banner", build_banner(False), 2.6)
    proto("Mod_Banner_far", build_banner(True), 2.6)

    # ---- 特写饭菜与饭盒原型 (+ _far 远景版，单份 <= 900 tris，远景 <= 1/4) ----
    food_defs = [
        ("Prop_Dish_ChickenLeg",    build_dish_chicken_leg),
        ("Prop_Dish_TomatoEgg",     build_dish_tomato_egg),
        ("Prop_Dish_WaterSpinach",  build_dish_water_spinach),
        ("Prop_Dish_SteamedEgg",    build_dish_steamed_egg),
        ("Prop_Dish_BraisedTofu",   build_dish_braised_tofu),
        ("Prop_Dish_Rice",          build_dish_rice),
        ("Prop_Dish_Soup",          build_dish_soup),
        ("Prop_Lunchbox_Empty",     lambda far=False: build_lunchbox_base(False, far)),
        ("Prop_Lunchbox_Full",      lambda far=False: build_lunchbox_base(True, far)),
        ("Prop_Lunchbox_Lid",       build_lunchbox_lid),
        ("Prop_Spoon",              build_spoon),
        ("Prop_Chopsticks",         build_chopsticks),
        ("Prop_Card_Student",       build_card),
    ]
    small_objs = {}
    for nm, fn in food_defs:
        small_objs[nm] = finish_object(nm, fn(False), c_small, (0.0, -34.0, 0.0))
        small_objs[nm + "_far"] = finish_object(nm + "_far", fn(True), c_small, (0.0, -38.0, 0.0))

    # 把蓝色盖子父级关联到满装饭盒上（盖子本地原点在底沿，z=0.056 即扣合状态，可独立旋转/抬起打开）
    lid_obj = small_objs["Prop_Lunchbox_Lid"]
    full_box = small_objs["Prop_Lunchbox_Full"]

    # ---- 弧形圆厅主体建筑（贴合 v18 外壳） ----
    finish_object("Hall_Floor", build_curved_floor(), c_hall)
    finish_object("Hall_Shell", build_curtain_wall_and_shell(), c_hall)
    ceil = finish_object("Hall_Ceiling", build_curved_ceiling(), c_hall)

    # ---- 东侧 4 个打饭窗口 (x = SERVE_X = 3.40, 朝向 -X，即本地 -Y 旋转 -90° 朝 -X? 检查：
    #      本地 +X 沿窗口宽，本地 -Y 朝学生侧。绕 Z 旋转 -90°：本地 +X -> -Y，本地 -Y -> -X！
    #      旋转 +90°：本地 +X -> +Y，本地 -Y -> +X。
    #      所以要让本地 -Y（学生侧）朝 -X（西面大厅），应绕 Z 旋转 -90°！(x' = y, y' = -x)
    #      因此窗口原点放 (SERVE_X, y_top, 0)，窗口沿 -Y 延伸 2.4m！
    win_y_tops = {1: -2.40, 2: 0.00, 3: 2.40, 4: 4.80}
    for w in (1, 2, 3, 4):
        nm = "Mod_Window_2.4m" if w == 1 else "Mod_Window_2.4m_W%d" % w
        place_inst(protos[nm], "Hall_Win_%d" % w, (SERVE_X, win_y_tops[w], 0.0), -90.0, c_hall)

    # 排队栏杆 5 段（窗口西侧 x = 1.55，留出 1.45m 宽取餐队列通道与 1.32m 宽后过道）
    # 本地 +X 延伸 1.8m，y=0.16。绕 Z 旋转 +90°：本地 +X -> +Y，本地 +Y -> -X -> 放置 (1.71, -4.5 + k*1.8)
    for k in range(5):
        place_inst(protos["Mod_QueueRail_1p8"], "Hall_Rail_%d" % (k + 1),
                   (1.71, -4.50 + k * 1.80, 0.0), 90.0, c_hall)

    # 免费汤台（窗口南侧 x=2.92, y=-7.20，正面朝西 -X -> 绕 Z 旋转 -90°）
    place_inst(protos["Mod_SoupTable"], "Hall_SoupTable", (2.92, -7.20, 0.0), -90.0, c_hall)

    # 残食回收台 x2（窗口北侧 x=2.95, y=+7.40 和 +9.35，正面朝西 -X -> -90°）
    place_inst(protos["Mod_DishReturn"], "Hall_DishReturn_1", (2.95, 7.40, 0.0), -90.0, c_hall)
    place_inst(protos["Mod_DishReturn"], "Hall_DishReturn_2", (2.95, 9.35, 0.0), -90.0, c_hall)

    # 洗手池（入口东南侧实体墙靠东墙 x=5.06, y=-12.20，正面朝西 -X -> -90°）
    place_inst(protos["Mod_HandWash"], "Hall_HandWash", (5.06, -12.20, 0.0), -90.0, c_hall)

    # 洗碗槽 x2（北侧实体墙 y=15.35, x=-4.40 和 -2.10，正面朝南 -Y -> 0°）
    place_inst(protos["Mod_DishWash"], "Hall_DishWash_1", (-4.40, 15.35, 0.0), 0.0, c_hall)
    place_inst(protos["Mod_DishWash"], "Hall_DishWash_2", (-2.10, 15.35, 0.0), 0.0, c_hall)

    # 门口宣传栏（南入口西侧门厅，避开门洞 [-1.15, +3.05]，朝向南 -Y）
    place_inst(protos["Mod_NoticeBoard"], "Hall_NoticeBoard", (-7.60, -14.60, 0.0), 0.0, c_hall)

    # 新增：墙面价目牌（紧邻 1 号窗口南侧墙，正面朝西 -X -> -90°）与卫生值日表（4 号窗口北侧墙，朝西 -X -> -90°）
    place_inst(protos["Mod_PriceBoard"], "Hall_PriceBoard", (SERVE_X, -5.65, 1.72), -90.0, c_hall)
    place_inst(protos["Mod_DutyBoard"], "Hall_DutyBoard", (SERVE_X, 5.75, 1.72), -90.0, c_hall)

    # 明厨亮灶电视 x3（东侧打饭墙高处 x2 + 北侧墙 x1）
    place_inst(protos["Mod_TV_Wall"], "Hall_TV_E1", (SERVE_X, -7.80, 2.85), -90.0, c_hall)
    place_inst(protos["Mod_TV_Wall"], "Hall_TV_E2", (SERVE_X,  8.30, 2.85), -90.0, c_hall)
    place_inst(protos["Mod_TV_Wall"], "Hall_TV_N1", (-3.25, 15.69, 2.85),   0.0, c_hall)

    # 横幅 x3（东侧打饭墙高处 x2 + 北侧墙 x1）
    place_inst(protos["Mod_Banner"], "Hall_Banner_E1", (SERVE_X, -7.50, 3.72), -90.0, c_hall)
    place_inst(protos["Mod_Banner"], "Hall_Banner_E2", (SERVE_X,  8.10, 3.72), -90.0, c_hall)
    place_inst(protos["Mod_Banner"], "Hall_Banner_N1", ( 0.80, 15.69, 3.55),   0.0, c_hall)

    # 室内结构方柱 6 根
    for i, (cx, cy) in enumerate(INTERIOR_COLS):
        place_inst(protos["Mod_Col_0.5"], "Hall_Col_%d" % (i + 1), (cx, cy, 0.0), 0.0, c_hall)

    # 22 组六人连体餐桌（严格落在圆厅内，距外窗/墙/柱/栏杆均 >= 1.25m）
    table_proto = protos["Mod_Table_6P"]
    table_locs = []
    for r, ty in enumerate(TABLE_YS):
        for c, tx in enumerate(TABLE_XS):
            if r == 0 and c == 3:
                continue  # 入口大堂净空
            if r == 6 and c == 3:
                continue  # 北侧回收/洗碗通畅
            corners = [(tx - 1.17, ty - 0.93), (tx + 1.17, ty - 0.93),
                       (tx + 1.17, ty + 0.93), (tx - 1.17, ty + 0.93)]
            if all(pt_in_poly(x, y, HALL_POLY) and dist_to_poly(x, y, HALL_POLY) >= 1.35 for x, y in corners):
                place_inst(table_proto, "Hall_Table_R%d_C%d" % (r + 1, c + 1), (tx, ty, 0.0), 0.0, c_hall)
                table_locs.append((tx, ty))

    # 吊扇 8 台（高净高吊装于 z = H_CEIL = 4.30）
    fan_xy = [
        (-13.8, -4.8), (-13.8,  2.8),
        (-8.3,  -8.0), (-8.3,  -1.6), (-8.3,  5.6),
        (-1.2,  -5.5), (-1.2,   1.5), (-1.2,  8.0),
    ]
    for i, (fx, fy) in enumerate(fan_xy):
        place_inst(protos["Mod_Fan_Ceiling"], "Hall_Fan_%d" % (i + 1), (fx, fy, H_CEIL), 0.0, c_hall)

    # 辅助 LED 灯管 16 支（安装于天花板底面，沿餐桌列排布）
    light_xy = [
        (-15.2, -3.5), (-15.2,  3.5),
        (-10.1, -9.0), (-10.1, -2.5), (-10.1,  3.8), (-10.1,  9.5),
        (-6.5,  -9.0), (-6.5,  -2.5), (-6.5,   3.8), (-6.5,   9.5),
        (-1.1,  -7.0), (-1.1,  -1.5), (-1.1,   3.8), (-1.1,   9.0),
        ( 2.2,  -2.4), ( 2.2,   2.4),
    ]
    for i, (lx, ly) in enumerate(light_xy):
        rot = 90.0 if lx > 1.0 else 0.0
        place_inst(protos["Mod_Light_Tube"], "Hall_Light_%d" % (i + 1), (lx, ly, H_CEIL), rot, c_hall)

    # 在 3 张前景近窗/中央餐桌上自然摆上几套校园蓝盖不锈钢饭盒+例汤+筷子，增强真实生活感（均使用共享原型）
    z_top = 0.77
    table_props = [
        # 窗边前景桌 (-10.1, -3.9)：打开蓝盖的不锈钢饭盒 + 例汤 + 筷子 + 饭卡
        ("Prop_Lunchbox_Full", "Hall_Meal_Box1",   (-10.45, -3.72, z_top),  12.0),
        ("Prop_Lunchbox_Lid",  "Hall_Meal_Lid1",   (-10.14, -3.70, z_top + 0.008), -22.0),
        ("Prop_Dish_Soup",     "Hall_Meal_Soup1",  (-10.72, -3.86, z_top),   0.0),
        ("Prop_Chopsticks",    "Hall_Meal_Chop1",  (-10.42, -3.96, z_top),   5.0),
        ("Prop_Card_Student",  "Hall_Meal_Card1",  (-10.02, -4.02, z_top),  25.0),
        # 中央前景桌 (-6.5, -3.9)：扣合蓝盖饭盒 + 卤鸡腿碟 + 白饭
        ("Prop_Lunchbox_Full", "Hall_Meal_Box2",   (-6.80, -3.76, z_top),  -8.0),
        ("Prop_Lunchbox_Lid",  "Hall_Meal_Lid2",   (-6.80, -3.76, z_top + 0.056), -8.0),
        ("Prop_Dish_ChickenLeg", "Hall_Meal_Leg2", (-6.22, -3.88, z_top),  20.0),
        ("Prop_Dish_Rice",     "Hall_Meal_Rice2",  (-6.50, -4.02, z_top),   0.0),
        # 靠中桌 (-6.5, 0.7)：番茄炒蛋 + 炒空心菜 + 饭盒
        ("Prop_Dish_TomatoEgg",    "Hall_Meal_Tom3", (-6.76, 0.56, z_top),  10.0),
        ("Prop_Dish_WaterSpinach", "Hall_Meal_Veg3", (-6.42, 0.60, z_top), -15.0),
        ("Prop_Lunchbox_Full",     "Hall_Meal_Box3", (-6.12, 0.76, z_top),   6.0),
        ("Prop_Lunchbox_Lid",      "Hall_Meal_Lid3", (-5.84, 0.74, z_top + 0.008), 32.0),
    ]
    for pkey, oname, loc, rz in table_props:
        place_inst(small_objs[pkey], oname, loc, rz, c_hall)

    # ---- 简单碰撞代理方块（col_*，8 顶点 12 三角，覆盖家具与立柱世界包围盒，隐藏渲染、不导出 GLB） ----
    c_coll = get_coll("Collision")
    c_coll.hide_render = True
    bpy.context.view_layer.update()
    col_prefix = ("Hall_Table_", "Hall_Col_", "Hall_SoupTable", "Hall_HandWash", "Hall_DishWash",
                  "Hall_DishReturn", "Hall_Rail_", "Hall_NoticeBoard")
    for ob in sorted(c_hall.objects, key=lambda o: o.name):
        if ob.type != "MESH" or not ob.name.startswith(col_prefix):
            continue
        pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        x0 = min(p.x for p in pts); x1 = max(p.x for p in pts)
        y0 = min(p.y for p in pts); y1 = max(p.y for p in pts)
        z0 = min(p.z for p in pts); z1 = max(p.z for p in pts)
        bm = new_bm()
        add_box(bm, (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)), (x1 - x0, y1 - y0, z1 - z0), M_DARK)
        cob = finish_object("col_" + ob.name[len("Hall_"):], bm, c_coll)
        cob.display_type = "WIRE"
        cob.hide_render = True

    # ---- 原型与远景展区摆放（远离大厅，放在 y=-46 / -53 / -34 / -38） ----
    cursor = -20.0
    for name, ob in protos.items():
        if name.endswith("_far"):
            continue
        xs = [v.co.x for v in ob.data.vertices]
        w = max(xs) - min(xs)
        ob.location.x = cursor - min(xs)
        ob.location.y = -46.0
        cursor += w + 1.5
    cursor = -20.0
    for name, ob in protos.items():
        if not name.endswith("_far"):
            continue
        xs = [v.co.x for v in ob.data.vertices]
        w = max(xs) - min(xs)
        ob.location.x = cursor - min(xs)
        ob.location.y = -53.0
        cursor += w + 1.3

    # 小物展区排布（主件在 y=-34，远景版在 y=-38；每个占 0.90m 间隔，方便特写相机逐格拍摄）
    food_order = [nm for nm, _ in food_defs]
    for i, nm in enumerate(food_order):
        small_objs[nm].location = Vector((-5.4 + i * 0.90, -34.0, 0.0))
        small_objs[nm + "_far"].location = Vector((-5.4 + i * 0.90, -38.0, 0.0))
    # 盖子默认扣合在满装饭盒上（用于 blend 校验：既独立对象又完美套合）
    lid_obj.location = Vector((full_box.location.x, full_box.location.y, 0.056))

    return protos, small_objs, ceil


# =============================================================================
# 8. DAYLIGHT LIGHTING, CAMERAS & RENDERS
# =============================================================================

def setup_daylight_world():
    """真实白天自然天光（Nishita Sky，晴朗午后西南天光，从弧形落地窗透入明亮天光与暖阳）。"""
    sc = bpy.context.scene
    w = bpy.data.worlds.get("Canteen_DayWorld")
    if w is None:
        w = bpy.data.worlds.new("Canteen_DayWorld")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (420, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (180, 0)
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.location = (-160, 0)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False  # 用独立 Sun 灯精确控角与软硬落影
    sky.sun_elevation = math.radians(31.0)
    sky.sun_rotation = math.radians(52.0)  # 西南方向日光
    if hasattr(sky, "air_density"):
        sky.air_density = 1.15
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.15
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = w


def setup_flat_world(color=(0.18, 0.19, 0.21), strength=0.8):
    sc = bpy.context.scene
    w = bpy.data.worlds.get("Canteen_FlatWorld")
    if w is None:
        w = bpy.data.worlds.new("Canteen_FlatWorld")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = w


def add_area_light(name, loc, rot, energy, size, size_y=None, color=(1.0, 0.97, 0.92), spread=math.pi):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size_y if size_y is not None else size
    if hasattr(ld, "spread"):
        ld.spread = spread
    ob = bpy.data.objects.new(name, ld)
    get_coll("RenderRig").objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return ob


def add_sun_light(name, elev_deg, azim_deg, energy, angle_deg=1.6, color=(1.0, 0.94, 0.84)):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, ld)
    get_coll("RenderRig").objects.link(ob)
    ob.location = Vector((-15.0, -15.0, 18.0))
    # 阳光沿本地 -Z 射出：来自西南方 (dx>0, dy>0, dz<0)
    dir_vec = Vector((math.cos(math.radians(elev_deg)) * math.cos(math.radians(azim_deg)),
                      math.cos(math.radians(elev_deg)) * math.sin(math.radians(azim_deg)),
                      -math.sin(math.radians(elev_deg))))
    ob.rotation_euler = dir_vec.to_track_quat("-Z", "Y").to_euler()
    return ob


def add_spot_light(name, loc, target, energy, color=(1.0, 0.70, 0.34), spot_deg=78.0, radius=0.05):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = energy
    ld.color = color
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = 0.55
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    get_coll("RenderRig").objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def make_camera(name, loc, target, lens=35.0, ortho_scale=None, rot_euler=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 250.0
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    ob = bpy.data.objects.new(name, cd)
    get_coll("RenderRig").objects.link(ob)
    ob.location = Vector(loc)
    if rot_euler is not None:
        ob.rotation_euler = rot_euler
    else:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def build_rig():
    rig = get_coll("RenderRig")

    # 1) 主光：西南向晴朗日光斜射入弧形落地窗（强对比、锐利窗框与餐桌椅落影！）
    # 方位角 +22°（从西偏南 22° 射向东偏北），仰角 23° -> 阳光深入落地窗约 9~10 米，照亮近窗桌椅并投出清晰斜影
    add_sun_light("Sun_Daylight", elev_deg=23.0, azim_deg=22.0, energy=9.5, angle_deg=1.0, color=(1.0, 0.91, 0.76))

    # 2) 室内辅助灯管（克制能量，仅在偏暗的东侧深区提供柔和补光，严格保持“近窗亮、里面暗”）
    tube_fill = [
        (-1.1, -4.5, 4.10, 48.0), (-1.1,  3.5, 4.10, 48.0),
        ( 2.1, -2.4, 4.05, 65.0), ( 2.1,  2.4, 4.05, 65.0),
    ]
    for idx, (lx, ly, lz, en) in enumerate(tube_fill):
        add_area_light("TubeAssist_%d" % (idx + 1), (lx, ly, lz), (0.0, 0.0, 0.0),
                       en, 1.25, 0.14, color=(0.94, 0.97, 1.0), spread=math.radians(100.0))

    # 3) 窗口保温灯暖光条（4 个窗口各 1 条高效暖光，位于金属灯罩下沿内侧，向下照亮不锈钢方盘饭菜）
    for w_idx, y_mid in ((1, -3.60), (2, -1.20), (3, 1.20), (4, 3.60)):
        add_area_light("HeatStrip_W%d" % w_idx, (SERVE_X + 0.68, y_mid, 1.37), (0.0, 0.0, 0.0),
                       55.0, 0.30, 2.10, color=(1.0, 0.72, 0.36), spread=math.radians(88.0))
    # 后厨服务走道顶部柔光灯（防止 4 号窗后厨一片漆黑，真实呈现明厨亮灶景深）
    for idx, ky in enumerate((-3.2, 0.0, 3.2)):
        add_area_light("KitchenFill_%d" % (idx + 1), (SERVE_X + 1.25, ky, 3.85), (0.0, 0.0, 0.0),
                       70.0, 1.10, 2.20, color=(0.98, 0.96, 0.90), spread=math.radians(110.0))

    # 4) 窗外清爽哑光校园草地与入口铺装（仅在 RenderRig，不导出 GLB；窗外留出大片明亮蓝天天光与简洁绿地，无违和低模树块）
    bm_ext = new_bm()
    add_box(bm_ext, (-55.0, -5.0, -0.25), (160.0, 200.0, 0.14), M_EXT, color=lin("627a48"))
    add_box(bm_ext, (-10.0, -28.0, -0.14), (44.0, 18.0, 0.10), M_EXT, color=lin("b4aea0"))
    ext_obj = finish_object("RenderRig_ExtGround", bm_ext, rig)

    # 5) 5 台主相机
    cams = {}
    # 人眼高度大厅（朝窗）：避开中心方柱，从东中部望向西南弧形落地窗、阳光斜影与前景餐桌
    cams["eye_window"] = make_camera("Cam_EyeWindow", (-4.8, -5.1, 1.62), (-16.2, -1.2, 1.32), lens=24.0)
    # 人眼高度大厅（朝打饭口）：站在近窗亮区，望向东侧打饭窗口、汤台、价目牌、值日表与明厨电视
    cams["eye_counter"] = make_camera("Cam_EyeCounter", (-13.6, -5.0, 1.62), (3.4, -0.6, 1.42), lens=23.0)
    # 打饭窗口近景：略高视点看清大号不锈钢方盘里的起伏菜肴、打菜勺、厚灯罩吊杆、刷卡机与值日表
    cams["window"] = make_camera("Cam_WindowCloseup", (0.72, -2.10, 1.66), (4.05, 0.85, 1.24), lens=27.0)
    # 拆顶俯视：完整收全圆厅（北端洗碗槽 -> 南端主入口门洞，零裁切！）
    cams["top"] = make_camera("Cam_TopDown", (-6.8, -0.4, 42.0), None, ortho_scale=60.0, rot_euler=(0.0, 0.0, 0.0))
    return cams, ext_obj


def setup_cycles(samples=24, res=(1600, 900)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.065
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.sample_clamp_indirect = 6.0
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_persistent_data = True
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0


def render_food_grid(small_objs, out_path, samples=32):
    """渲染 8 格 (4x2) 饭菜与蓝盖饭盒微距特写拼图 (1600x900)，暖侧光控曝光还原真实油润食欲色泽。"""
    sc = bpy.context.scene
    rig = get_coll("RenderRig")
    setup_cycles(samples=samples, res=(400, 450))
    setup_flat_world((0.12, 0.125, 0.14), 0.32)
    sc.view_settings.exposure = -0.35

    temp_objs = []
    studio_y = -34.0
    tb = new_bm()
    add_box(tb, (0.0, studio_y, -0.04), (16.0, 2.4, 0.08), M_STEEL_TBL, uv_scale=0.55)
    stage = finish_object("Temp_FoodStage", tb, rig)
    tb = new_bm()
    add_box(tb, (0.0, studio_y + 0.9, 0.60), (16.0, 0.06, 1.40), M_WALL)
    back = finish_object("Temp_FoodBack", tb, rig)
    temp_objs += [stage, back]

    cam = make_camera("Temp_FoodCam", (0.0, studio_y - 0.5, 0.3), (0.0, studio_y, 0.04), lens=60.0)
    temp_objs.append(cam)
    sc.camera = cam

    # 8 格清单：(label, target_obj_name, open_lid_mode, cam_offset, target_z, lens)
    # 特别确保 Tile 1 完整收入鸡腿+双髁骨节，Tile 8 完整收入不锈钢饭盒+打开的蓝色塑料盖！
    tiles = [
        ("卤鸡腿（带皮油亮·双骨节）",   "Prop_Dish_ChickenLeg",   False, (0.01, -0.41, 0.25), 0.040, 56.0),
        ("番茄炒蛋（混炒浓汁·零悬空）", "Prop_Dish_TomatoEgg",    False, (0.00, -0.35, 0.25), 0.030, 58.0),
        ("炒空心菜（脆梗尖叶·蒜片）",   "Prop_Dish_WaterSpinach", False, (0.00, -0.35, 0.25), 0.032, 58.0),
        ("水蒸蛋（嫩滑蛋羹·酱油葱花）", "Prop_Dish_SteamedEgg",   False, (0.00, -0.32, 0.25), 0.026, 60.0),
        ("红烧豆腐（金黄厚块·浓卤汁）", "Prop_Dish_BraisedTofu",  False, (0.00, -0.35, 0.25), 0.030, 58.0),
        ("白饭（颗粒米饭·瓷碗）",       "Prop_Dish_Rice",         False, (0.00, -0.31, 0.22), 0.052, 60.0),
        ("每日例汤（紫菜蛋花汤）",      "Prop_Dish_Soup",         False, (0.01, -0.32, 0.24), 0.042, 58.0),
        ("不锈钢饭盒（蓝色塑料盖可开）", "Prop_Lunchbox_Full",     True,  (0.02, -0.54, 0.35), 0.036, 52.0),
    ]

    lid = small_objs["Prop_Lunchbox_Lid"]
    orig_lid_loc = lid.location.copy()
    orig_lid_rot = lid.rotation_euler.copy()

    # 克制柔和的美食摄影双灯（避免惨白过曝，凸显油润质感与米粒颗粒阴影！）
    key = add_area_light("Temp_FoodKey", (0, 0, 1), (0, 0, 0), 15.0, 0.42, 0.30, color=(1.0, 0.94, 0.84))
    rim = add_area_light("Temp_FoodRim", (0, 0, 1), (0, 0, 0), 8.5, 0.38, 0.24, color=(0.86, 0.92, 1.0))
    temp_objs += [key, rim]

    grid = Image.new("RGB", (1600, 900), "#1c1f22")
    tile_tmp = os.path.join(OUT_DIR, "_tmp_food_tile.png")
    for idx, (label, obj_name, open_lid, coff, tz, lens) in enumerate(tiles):
        ob = small_objs[obj_name]
        cx, cy, cz = ob.location.x, ob.location.y, ob.location.z
        if open_lid:
            lid.location = Vector((cx + 0.160, cy + 0.055, cz + 0.058))
            lid.rotation_euler = (math.radians(24.0), math.radians(-35.0), math.radians(-16.0))
            cx_cam = cx + 0.072
        else:
            lid.location = orig_lid_loc
            lid.rotation_euler = orig_lid_rot
            cx_cam = cx

        cam.data.lens = lens
        cam.location = Vector((cx_cam + coff[0], cy + coff[1], cz + coff[2]))
        cam.rotation_euler = (Vector((cx_cam, cy, cz + tz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        key.location = Vector((cx_cam - 0.40, cy - 0.26, cz + 0.44))
        key.rotation_euler = (Vector((cx_cam, cy, cz + 0.04)) - key.location).to_track_quat("-Z", "Y").to_euler()
        rim.location = Vector((cx_cam + 0.42, cy + 0.28, cz + 0.34))
        rim.rotation_euler = (Vector((cx_cam, cy, cz + 0.04)) - rim.location).to_track_quat("-Z", "Y").to_euler()

        sc.render.filepath = tile_tmp
        bpy.ops.render.render(write_still=True)
        im = Image.open(tile_tmp).convert("RGB")
        dr = ImageDraw.Draw(im, "RGBA")
        dr.rectangle([0, 408, 400, 450], fill=(20, 24, 28, 215))
        dr.text((200, 429), label, font=get_font("msyhbd", 20), fill="#f5f2ea", anchor="mm")
        col_i = idx % 4
        row_i = idx // 4
        grid.paste(im, (col_i * 400, row_i * 450))

    dg = ImageDraw.Draw(grid)
    for x in (400, 800, 1200):
        dg.line([(x, 0), (x, 900)], fill="#32383e", width=2)
    dg.line([(0, 450), (1600, 450)], fill="#32383e", width=2)
    grid.save(out_path)
    if os.path.isfile(tile_tmp):
        os.remove(tile_tmp)

    lid.location = orig_lid_loc
    lid.rotation_euler = orig_lid_rot
    for ob in temp_objs:
        bpy.data.objects.remove(ob, do_unlink=True)
    setup_daylight_world()


SHOT_FILES = {
    "eye_window":  "render_eye_window.png",
    "eye_counter": "render_eye_counter.png",
    "window":      "render_window_closeup.png",
    "food":        "render_food_grid.png",
    "top":         "render_topdown_roofoff.png",
}


def render_shots(cams, ext_obj, small_objs, ceiling, shots, samples=24):
    sc = bpy.context.scene
    for shot in shots:
        t0 = time.time()
        path = os.path.join(OUT_DIR, SHOT_FILES[shot])
        if shot == "food":
            render_food_grid(small_objs, path, samples=max(samples, 28))
            print("[RENDERED] %s (%.1fs)" % (path, time.time() - t0))
            continue
        setup_cycles(samples=samples, res=(1600, 900))
        sc.camera = cams[shot]
        if shot == "top":
            ceiling.hide_render = True
            ext_obj.hide_render = True
            setup_flat_world((0.28, 0.30, 0.32), 1.10)
            sc.view_settings.exposure = 0.05
        elif shot == "window":
            ceiling.hide_render = False
            ext_obj.hide_render = False
            setup_daylight_world()
            sc.view_settings.exposure = 0.20
        else:
            ceiling.hide_render = False
            ext_obj.hide_render = False
            setup_daylight_world()
            sc.view_settings.exposure = 0.0
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("[RENDERED] %s (%.1fs)" % (path, time.time() - t0))
    ceiling.hide_render = False
    ext_obj.hide_render = False
    setup_daylight_world()


def export_glb(path):
    """导出 Hall + SmallProps + Modules 网格到 GLB（不含 RenderRig 与 Collision）。"""
    colls = [get_coll("Modules"), get_coll("Hall"), get_coll("SmallProps")]
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    for c in colls:
        for ob in c.objects:
            if ob.type == "MESH":
                ob.select_set(True)
    kwargs = dict(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True,
        export_apply=False, export_materials="EXPORT", export_texcoords=True, export_normals=True,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True)


# =============================================================================
# 9. MAIN
# =============================================================================

def parse_args():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []
    opts = {"no_render": "--no-render" in args, "shots": None, "samples": 36}
    for a in args:
        if a.startswith("--shots="):
            opts["shots"] = [s.strip() for s in a.split("=", 1)[1].split(",") if s.strip()]
        if a.startswith("--samples="):
            opts["samples"] = int(a.split("=", 1)[1])
    return opts


def main():
    t_start = time.time()
    opts = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"

    # 1) 生成 5 张程序化贴图
    floor_path = os.path.join(TEX_DIR, "tex_floor_tile.png")
    steel_path = os.path.join(TEX_DIR, "tex_table_steel.png")
    food_path = os.path.join(TEX_DIR, "tex_food_atlas.png")
    atlas_path = os.path.join(TEX_DIR, "tex_text_atlas.png")
    tv_path = os.path.join(TEX_DIR, "tex_tv_cctv.png")

    make_floor_texture(floor_path)
    make_table_steel_texture(steel_path)
    make_food_atlas(food_path)
    regions, atlas_lines = make_text_atlas(atlas_path)
    tv_lines = []
    make_tv_texture(tv_path, tv_lines)

    REGIONS.clear(); REGIONS.update(regions)
    UVRS.clear(); UVRS.update({k: uv_rect(REGIONS, k) for k in REGIONS})
    UVRS["tv_full"] = (0.0, 0.0, 1.0, 1.0)
    manifest = {
        "atlas": "textures/tex_text_atlas.png",
        "atlas_size": [ATLAS_W, ATLAS_H],
        "fonts": FONT_FILES,
        "tv_texture": "textures/tex_tv_cctv.png",
        "tv_size": [1024, 576],
        "regions": {k: REGIONS[k] for k in REGIONS},
        "atlas_lines": atlas_lines,
        "tv_lines": tv_lines,
    }
    with open(os.path.join(OUT_DIR, "text_atlas_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    # 2) 材质
    build_materials({
        "floor": floor_path, "steel": steel_path, "food": food_path,
        "atlas": atlas_path, "tv": tv_path,
    })

    # 3) 建厅与模块
    protos, small_objs, ceiling = build_scene()

    # ---- 三角面预算打印 ----
    print("=== MODULE TRI COUNTS ===")
    for name, ob in sorted(protos.items()):
        if name.endswith("_far"):
            continue
        t = tri_count_mesh(ob.data)
        far = protos.get(name + "_far")
        tf = tri_count_mesh(far.data) if far else -1
        print("  %-24s main=%5d  far=%4d  (limit %d)" % (name, t, tf, t // 4))

    print("=== FOOD & PROP TRI COUNTS (limit <= 900, far <= 1/4) ===")
    for name in sorted(k for k in small_objs if not k.endswith("_far")):
        t = tri_count_mesh(small_objs[name].data)
        tf = tri_count_mesh(small_objs[name + "_far"].data)
        print("  %-24s main=%5d  far=%4d  (limit %d)" % (name, t, tf, t // 4))

    hall = [o for o in get_coll("Hall").objects if o.type == "MESH"]
    per_mesh = {o.data.name: tri_count_mesh(o.data) for o in hall}
    hall_tris = sum(per_mesh[o.data.name] for o in hall)
    print("=== HALL === objects=%d  tris_total=%d  (budget <= 45000)" % (len(hall), hall_tris))
    print("=== BUDGET === materials=%d (<=18)  images=%d (<=5)" % (len(bpy.data.materials), len(bpy.data.images)))

    # 4) 灯光与相机
    cams, ext_obj = build_rig()
    bpy.context.scene.camera = cams["eye_window"]
    setup_daylight_world()

    # 5) 保存 blend 与导出 glb
    blend_path = os.path.join(OUT_DIR, "canteen2.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("[SAVED]", blend_path)
    glb_path = os.path.join(OUT_DIR, "canteen2.glb")
    bpy.context.view_layer.update()
    export_glb(glb_path)
    print("[EXPORTED] %s (%d bytes)" % (glb_path, os.path.getsize(glb_path)))

    # 6) 渲染 5 张 1600x900
    if not opts["no_render"]:
        shots = opts["shots"] or ["eye_window", "eye_counter", "window", "food", "top"]
        render_shots(cams, ext_obj, small_objs, ceiling, shots, samples=opts["samples"])
    print("[DONE] %.1fs" % (time.time() - t_start))


if __name__ == "__main__":
    main()
