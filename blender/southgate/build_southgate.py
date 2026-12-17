"""
South Gate Street Food Assets Generator (Blender 5.3 Python)
Builds two Guangdong county-town school-gate food venues + 10 interactive minigame items + 2 LODs:
  1. Shop_CornerStore      ("大哥小卖部", ~5.0m x 4.0m x 3.4m, counter top 0.95m, <= 14000 tris)
  2. Shop_CornerStore_LOD  (far-distance LOD, <= 2800 tris)
  3. Cart_PancakeStall     ("香酥手抓饼" stainless pushcart, griddle ~0.96m, <= 7000 tris incl. items)
  4. Cart_PancakeStall_LOD (far-distance LOD, <= 1400 tris)
  5. 10 standalone interactive minigame objects (each <= 400 tris, convenient rotation pivot):
     - Item_Dough_Raw        (生面饼)
     - Item_Dough_HalfCooked (半熟饼)
     - Item_Pancake_Cooked   (熟饼)
     - Item_Pancake_Bagged   (折好装袋的饼)
     - Item_Egg_Whole        (鸡蛋)
     - Item_Egg_Fried        (摊开的蛋)
     - Item_Ham_Sausage      (火腿肠)
     - Item_Spatula          (铲子)
     - Item_Sauce_Brush      (酱刷)
     - Item_Paper_Bag        (纸袋)

Coordinate convention:
  - Z-up, units in meters
  - Hero venues & LODs: origin at grounded center (z=0), front facing -Y
  - Standalone items: origin at convenient rotation/gameplay pivot

Textures (<= 3 images, max 2048x2048) & Materials (<= 14 Principled BSDF):
  - textures/atlas_signage_props.png  (2048x2048)
  - textures/atlas_arch_surfaces.png  (2048x2048)
  - textures/atlas_wear_roughness.png (2048x2048, Non-Color)

System Chinese fonts used (C:/Windows/Fonts):
  - simhei.ttf  (SimHei / 黑体)
  - simkai.ttf  (KaiTi / 楷体)
  - STHUPO.TTF  (STHupo / 华文琥珀)
  - msyhbd.ttc  (Microsoft YaHei Bold / 微软雅黑粗体)
"""

import math
import os
import subprocess
import sys
import numpy as np

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

TEX_SIGNAGE = os.path.join(TEX_DIR, "atlas_signage_props.png")
TEX_ARCH = os.path.join(TEX_DIR, "atlas_arch_surfaces.png")
TEX_WEAR = os.path.join(TEX_DIR, "atlas_wear_roughness.png")

FONT_SIMHEI = r"C:\Windows\Fonts\simhei.ttf"
FONT_SIMKAI = r"C:\Windows\Fonts\simkai.ttf"
FONT_STHUPO = r"C:\Windows\Fonts\STHUPO.TTF"
FONT_MSYHBD = r"C:\Windows\Fonts\msyhbd.ttc"

# Atlas UV regions in pixel coordinates (x0, y0, x1, y1) inside 2048x2048
UV_SIGN = {
    "shop_sign":       (4, 4, 2044, 356),
    "shop_price":      (4, 372, 636, 1076),
    "cart_banner":     (652, 372, 2044, 696),
    "cart_price":      (652, 712, 1356, 1076),
    "paper_bag":       (1372, 712, 1736, 1136),
    "qr_sign":         (1752, 712, 2044, 1136),
    "snack_0":         (8, 1096, 248, 1308),
    "snack_1":         (264, 1096, 504, 1308),
    "snack_2":         (520, 1096, 760, 1308),
    "snack_3":         (776, 1096, 1016, 1308),
    "snack_4":         (8, 1320, 248, 1528),
    "snack_5":         (264, 1320, 504, 1528),
    "snack_6":         (520, 1320, 760, 1528),
    "snack_7":         (776, 1320, 1016, 1528),
    "cardboard":       (8, 1544, 504, 1784),
    "freezer_decal":   (520, 1544, 1016, 1784),
    "plastic_red":     (8, 1800, 172, 2040),
    "plastic_blue":    (180, 1800, 344, 2040),
    "plastic_green":   (352, 1800, 508, 2040),
    "plastic_yellow":  (520, 1800, 680, 2040),
    "plastic_cream":   (688, 1800, 848, 2040),
    "gas_steel":       (856, 1800, 1016, 2040),
    "dough_raw":       (1032, 1156, 1356, 1480),
    "dough_half":      (1372, 1156, 1696, 1480),
    "pancake_cooked":  (1712, 1156, 2036, 1480),
    "egg_fried":       (1032, 1496, 1356, 1820),
    "griddle_iron":    (1372, 1496, 1696, 1820),
    "ham_sausage":     (1712, 1496, 2036, 1712),
    "egg_shell":       (1712, 1728, 1872, 1880),
    "sauce_brown":     (1880, 1728, 2036, 1880),
    "sauce_red":       (1712, 1888, 1872, 2040),
    "brush_bristle":   (1880, 1888, 2036, 2040),
    "drink_green":     (1032, 1836, 1196, 2040),
    "drink_orange":    (1204, 1836, 1368, 2040),
    "drink_water":     (1376, 1836, 1540, 2040),
    "drink_milk":      (1548, 1836, 1704, 2040),
}

UV_ARCH = {
    "ext_tile":        (4, 4, 1020, 1020),
    "int_wall":        (1028, 4, 2044, 508),
    "terrazzo":        (1028, 516, 2044, 1020),
    "shutter":         (4, 1028, 1020, 1532),
    "shop_awning":     (4, 1540, 508, 2044),
    "cart_canopy":     (516, 1540, 1020, 2044),
    "stainless":       (1028, 1028, 2044, 1532),
    "wood_trim":       (1028, 1540, 1532, 2044),
    "concrete":        (1540, 1540, 2044, 2044),
}


def px_to_uv(rect, size=2048.0):
    x0, y0, x1, y1 = rect
    return (x0 / size, 1.0 - y1 / size, x1 / size, 1.0 - y0 / size)


# =============================================================================
# 1. TEXTURE GENERATION (PIL + NumPy with real Windows Chinese fonts)
# =============================================================================

def _value_noise(h, w, grid_y, grid_x, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((grid_y, grid_x), dtype=np.float32)
    ys = np.linspace(0, grid_y, h, endpoint=False)
    xs = np.linspace(0, grid_x, w, endpoint=False)
    yi = np.floor(ys).astype(np.int32)
    xi = np.floor(xs).astype(np.int32)
    yf = (ys - yi).astype(np.float32)[:, None]
    xf = (xs - xi).astype(np.float32)[None, :]
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    y0 = yi[:, None] % grid_y
    y1 = (yi[:, None] + 1) % grid_y
    x0 = xi[None, :] % grid_x
    x1 = (xi[None, :] + 1) % grid_x
    v00 = g[y0, x0]
    v10 = g[y0, x1]
    v01 = g[y1, x0]
    v11 = g[y1, x1]
    return (v00 * (1 - xf) + v10 * xf) * (1 - yf) + (v01 * (1 - xf) + v11 * xf) * yf


def _fbm(h, w, base_g, seed):
    n1 = _value_noise(h, w, base_g, base_g, seed)
    n2 = _value_noise(h, w, base_g * 2, base_g * 2, seed + 17)
    n3 = _value_noise(h, w, base_g * 4, base_g * 4, seed + 39)
    n4 = _value_noise(h, w, base_g * 8, base_g * 8, seed + 73)
    return 0.45 * n1 + 0.30 * n2 + 0.16 * n3 + 0.09 * n4


def generate_all_textures():
    from PIL import Image, ImageDraw, ImageFont

    S = 2048

    def load_font(path, size):
        return ImageFont.truetype(path, size)

    # -------------------------------------------------------------------------
    # A. ATLAS 1: SIGNAGE, PRICE BOARDS, SNACKS, FOOD, PACKAGING
    # -------------------------------------------------------------------------
    img1 = Image.new("RGB", (S, S), (128, 120, 112))
    draw = ImageDraw.Draw(img1)

    # --- 1) SHOP MAIN SIGNBOARD ("大哥小卖部") (0, 0, 2048, 360) ---
    draw.rectangle([0, 0, 2048, 360], fill=(162, 26, 22))
    for sx in (512, 1024, 1536):
        draw.line([(sx, 0), (sx, 360)], fill=(118, 18, 16), width=4)
    draw.rectangle([18, 16, 2030, 344], outline=(238, 198, 66), width=8)
    draw.rectangle([34, 30, 2014, 330], outline=(218, 164, 48), width=3)

    f_shop_big = load_font(FONT_SIMHEI, 178)
    f_shop_sub = load_font(FONT_SIMHEI, 54)
    f_shop_tag = load_font(FONT_SIMHEI, 44)

    title = "大哥小卖部"
    tb = draw.textbbox((0, 0), title, font=f_shop_big)
    tw = tb[2] - tb[0]
    tx = (1760 - tw) // 2 + 40
    ty = 34
    draw.text((tx + 6, ty + 6), title, font=f_shop_big, fill=(58, 10, 8))
    draw.text((tx, ty), title, font=f_shop_big, fill=(252, 246, 224))

    sub = "冷饮 · 零食 · 文具 · 日用百货"
    sb = draw.textbbox((0, 0), sub, font=f_shop_sub)
    sw = sb[2] - sb[0]
    draw.text(((1760 - sw) // 2 + 40 + 2, 242 + 2), sub, font=f_shop_sub, fill=(66, 14, 10))
    draw.text(((1760 - sw) // 2 + 40, 242), sub, font=f_shop_sub, fill=(246, 214, 88))

    # Right side vertical yellow badge "学生特惠"
    draw.rounded_rectangle([1790, 56, 1966, 304], radius=14, fill=(236, 194, 52), outline=(120, 20, 14), width=4)
    for i, ch in enumerate("学生特惠"):
        cb = draw.textbbox((0, 0), ch, font=f_shop_tag)
        cw = cb[2] - cb[0]
        draw.text((1878 - cw // 2, 68 + i * 56), ch, font=f_shop_tag, fill=(148, 22, 18))

    # Corner rust bolts placed safely in outer frame corners (zero overlap with text)
    for bx, by in [(48, 44), (2000, 44), (48, 316), (2000, 316)]:
        draw.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=(92, 54, 32), outline=(60, 34, 20), width=2)

    # --- 2) SHOP HANDWRITTEN PRICE BOARD (0, 368, 640, 1080) ---
    draw.rectangle([0, 368, 640, 1080], fill=(232, 228, 216))
    draw.rectangle([8, 376, 632, 1072], outline=(42, 86, 138), width=14)
    draw.rectangle([22, 390, 618, 474], fill=(184, 44, 38))
    f_phead = load_font(FONT_SIMHEI, 54)
    hb = draw.textbbox((0, 0), "今日价目表", font=f_phead)
    draw.text((320 - (hb[2] - hb[0]) // 2, 404), "今日价目表", font=f_phead, fill=(252, 246, 232))

    f_kai = load_font(FONT_SIMKAI, 44)
    f_kai_sm = load_font(FONT_SIMKAI, 34)
    shop_items = [
        ("山泉水", "2元"),
        ("冰绿茶", "3元"),
        ("橘子汽水", "3.5元"),
        ("老冰棍", "1元"),
        ("脆皮甜筒", "4元"),
        ("辣条", "1元"),
        ("干脆面", "1.5元"),
        ("袋装薯片", "5元"),
        ("作业本", "2元"),
    ]
    for idx, (item_name, price) in enumerate(shop_items):
        yy = 492 + idx * 54
        if idx % 2 == 1:
            draw.rectangle([30, yy - 4, 610, yy + 46], fill=(224, 221, 210))
        ink = (26, 36, 58) if idx % 3 != 0 else (34, 34, 38)
        draw.text((48, yy), item_name, font=f_kai, fill=ink)
        draw.text((285, yy + 4), "····", font=f_kai_sm, fill=(132, 134, 128))
        pb = draw.textbbox((0, 0), price, font=f_kai)
        draw.text((590 - (pb[2] - pb[0]), yy), price, font=f_kai, fill=(176, 36, 32))

    draw.line([(36, 992), (604, 992)], fill=(150, 146, 136), width=3)
    foot = "欢迎同学  扫码现结"
    fb = draw.textbbox((0, 0), foot, font=f_kai_sm)
    draw.text((320 - (fb[2] - fb[0]) // 2, 1008), foot, font=f_kai_sm, fill=(44, 72, 112))
    draw.polygon([(14, 412), (76, 376), (96, 396), (34, 434)], fill=(214, 192, 118))
    draw.polygon([(564, 376), (626, 412), (606, 434), (544, 396)], fill=(214, 192, 118))

    # --- 3) PANCAKE CART BANNER ("香酥手抓饼") (648, 368, 2048, 700) ---
    draw.rectangle([648, 368, 2048, 700], fill=(186, 32, 24))
    draw.rectangle([656, 376, 2040, 404], fill=(238, 186, 38))
    draw.rectangle([656, 666, 2040, 692], fill=(238, 186, 38))
    draw.rectangle([662, 382, 2034, 686], outline=(248, 224, 112), width=4)

    f_cart_big = load_font(FONT_STHUPO, 152)
    f_cart_sub = load_font(FONT_MSYHBD, 46)
    ctitle = "香酥手抓饼"
    cb = draw.textbbox((0, 0), ctitle, font=f_cart_big)
    cw = cb[2] - cb[0]
    cx = 648 + (1400 - cw) // 2
    for ox, oy in [(-4, -4), (4, -4), (-4, 4), (4, 4), (0, 6)]:
        draw.text((cx + ox, 418 + oy), ctitle, font=f_cart_big, fill=(72, 12, 8))
    draw.text((cx, 418), ctitle, font=f_cart_big, fill=(254, 222, 68))

    csub = "现烙现卖 · 外酥里嫩 · 加蛋加肠"
    csb = draw.textbbox((0, 0), csub, font=f_cart_sub)
    draw.text((648 + (1400 - (csb[2] - csb[0])) // 2 + 2, 594 + 2), csub, font=f_cart_sub, fill=(68, 12, 8))
    draw.text((648 + (1400 - (csb[2] - csb[0])) // 2, 594), csub, font=f_cart_sub, fill=(252, 246, 230))

    # --- 4) PANCAKE CART PRICE BOARD (648, 708, 1360, 1080) ---
    # Cleanly ends at y=1080, completely above snack row (y=1092)!
    draw.rectangle([648, 708, 1360, 1080], fill=(242, 206, 74))
    draw.rectangle([656, 716, 1352, 1072], outline=(176, 30, 22), width=9)
    draw.rectangle([665, 725, 1343, 785], fill=(176, 30, 22))
    f_cp_h = load_font(FONT_MSYHBD, 38)
    f_cp_i = load_font(FONT_MSYHBD, 34)
    f_cp_s = load_font(FONT_SIMHEI, 26)
    cph = "手抓饼价目表"
    cphb = draw.textbbox((0, 0), cph, font=f_cp_h)
    draw.text((1004 - (cphb[2] - cphb[0]) // 2, 730), cph, font=f_cp_h, fill=(255, 246, 212))

    cart_prices = [
        ("原味手抓饼", "4元"),
        ("加鸡蛋", "5元"),
        ("加火腿肠", "6元"),
        ("加蛋加肠", "7元"),
        ("加生菜", "免费"),
    ]
    for i, (nm, pr) in enumerate(cart_prices):
        yy = 794 + i * 44
        if i % 2 == 1:
            draw.rectangle([672, yy - 1, 1336, yy + 40], fill=(234, 194, 62))
        draw.text((696, yy), nm, font=f_cp_i, fill=(42, 20, 14))
        pb = draw.textbbox((0, 0), pr, font=f_cp_i)
        draw.text((1310 - (pb[2] - pb[0]), yy), pr, font=f_cp_i, fill=(176, 24, 18))

    draw.rectangle([672, 1020, 1336, 1062], fill=(168, 36, 24))
    sauce_txt = "酱料: 甜面酱 / 番茄酱 / 香辣酱"
    stb = draw.textbbox((0, 0), sauce_txt, font=f_cp_s)
    draw.text((1004 - (stb[2] - stb[0]) // 2, 1028), sauce_txt, font=f_cp_s, fill=(252, 238, 186))

    # --- 5) GREASEPROOF PAPER BAG (1368, 708, 1740, 1140) ---
    draw.rectangle([1368, 708, 1740, 1140], fill=(224, 206, 176))
    draw.ellipse([1420, 920, 1590, 1090], fill=(210, 188, 150))
    draw.ellipse([1560, 860, 1690, 990], fill=(214, 194, 158))
    draw.rectangle([1386, 738, 1722, 1108], outline=(182, 46, 34), width=5)
    draw.rectangle([1396, 748, 1712, 1098], outline=(182, 46, 34), width=2)
    f_bag_b = load_font(FONT_SIMHEI, 52)
    f_bag_s = load_font(FONT_SIMHEI, 28)
    bt1 = "热乎手抓饼"
    bb1 = draw.textbbox((0, 0), bt1, font=f_bag_b)
    draw.text((1554 - (bb1[2] - bb1[0]) // 2, 818), bt1, font=f_bag_b, fill=(176, 38, 28))
    draw.line([(1426, 892), (1682, 892)], fill=(176, 38, 28), width=3)
    bt2 = "趁热吃 · 小心烫口"
    bb2 = draw.textbbox((0, 0), bt2, font=f_bag_s)
    draw.text((1554 - (bb2[2] - bb2[0]) // 2, 916), bt2, font=f_bag_s, fill=(156, 42, 32))
    bt3 = "现烙现卖"
    bb3 = draw.textbbox((0, 0), bt3, font=f_bag_s)
    draw.text((1554 - (bb3[2] - bb3[0]) // 2, 968), bt3, font=f_bag_s, fill=(142, 54, 42))

    # --- 6) COUNTER QR PAYMENT STANDEE (1748, 708, 2048, 1140) ---
    draw.rectangle([1748, 708, 2048, 1140], fill=(242, 240, 232))
    draw.rectangle([1756, 716, 2040, 804], fill=(42, 124, 92))
    f_qr_h = load_font(FONT_MSYHBD, 40)
    f_qr_s = load_font(FONT_SIMHEI, 28)
    qht = "扫码付款"
    qhb = draw.textbbox((0, 0), qht, font=f_qr_h)
    draw.text((1898 - (qhb[2] - qhb[0]) // 2, 734), qht, font=f_qr_h, fill=(252, 252, 248))
    rng_qr = np.random.default_rng(2026)
    cell = 12
    qx0, qy0 = 1808, 836
    for gy in range(15):
        for gx in range(15):
            is_finder = (gx < 4 and gy < 4) or (gx >= 11 and gy < 4) or (gx < 4 and gy >= 11)
            on = is_finder or (rng_qr.random() > 0.48)
            if is_finder and (1 <= gx <= 2 or 12 <= gx <= 13) and (1 <= gy <= 2 or 12 <= gy <= 13):
                on = False
            if on:
                draw.rectangle([qx0 + gx * cell, qy0 + gy * cell, qx0 + (gx + 1) * cell - 2, qy0 + (gy + 1) * cell - 2], fill=(28, 30, 34))
    qft = "请核对金额"
    qfb = draw.textbbox((0, 0), qft, font=f_qr_s)
    draw.text((1898 - (qfb[2] - qfb[0]) // 2, 1054), qft, font=f_qr_s, fill=(56, 62, 68))

    # --- 7) 8 FICTIONAL SNACK PACKETS & BOXES (0..1024, 1088..1536) ---
    snack_specs = [
        ("香脆面", (214, 62, 42), (248, 224, 92), "干脆香酥"),
        ("甜辣条", (196, 46, 34), (252, 238, 200), "童年味道"),
        ("原味薯片", (224, 168, 42), (146, 28, 22), "轻焙香脆"),
        ("五香豆干", (142, 74, 34), (246, 224, 164), "卤香劲道"),
        ("奶味雪糕", (64, 142, 198), (250, 248, 240), "浓醇奶香"),
        ("老冰棍", (52, 152, 118), (250, 248, 226), "清甜解暑"),
        ("话梅糖", (154, 62, 118), (248, 232, 186), "酸甜生津"),
        ("作业本", (58, 108, 166), (248, 246, 238), "横线方格"),
    ]
    f_sn_b = load_font(FONT_SIMHEI, 44)
    f_sn_s = load_font(FONT_SIMHEI, 24)
    for idx, (sname, bgc, fgc, stag) in enumerate(snack_specs):
        col = idx % 4
        row = idx // 4
        sx0 = col * 256 + 4
        sy0 = 1092 + row * 224
        sx1 = sx0 + 248
        sy1 = sy0 + 216
        draw.rectangle([sx0, sy0, sx1, sy1], fill=bgc)
        draw.rectangle([sx0, sy0, sx1, sy0 + 18], fill=tuple(max(0, c - 36) for c in bgc))
        draw.rectangle([sx0, sy1 - 18, sx1, sy1], fill=tuple(max(0, c - 36) for c in bgc))
        draw.rounded_rectangle([sx0 + 14, sy0 + 30, sx1 - 14, sy1 - 30], radius=10, outline=fgc, width=3)
        nb = draw.textbbox((0, 0), sname, font=f_sn_b)
        draw.text((sx0 + 124 - (nb[2] - nb[0]) // 2, sy0 + 54), sname, font=f_sn_b, fill=fgc)
        tb = draw.textbbox((0, 0), stag, font=f_sn_s)
        draw.text((sx0 + 124 - (tb[2] - tb[0]) // 2, sy0 + 124), stag, font=f_sn_s, fill=(248, 246, 236))

    # --- 8) CARDBOARD CARTON & FREEZER DECAL (0..1024, 1536..1792) ---
    draw.rectangle([0, 1536, 512, 1792], fill=(166, 132, 92))
    draw.rectangle([0, 1648, 512, 1682], fill=(196, 176, 132))
    draw.rectangle([22, 1554, 490, 1774], outline=(88, 64, 42), width=4)
    f_box = load_font(FONT_SIMHEI, 42)
    f_box_s = load_font(FONT_SIMHEI, 26)
    draw.text((54, 1574), "百货零食箱", font=f_box, fill=(58, 42, 28))
    draw.text((54, 1712), "防潮 · 轻拿轻放", font=f_box_s, fill=(68, 48, 32))

    draw.rectangle([512, 1536, 1024, 1792], fill=(42, 132, 186))
    draw.rectangle([524, 1548, 1012, 1780], outline=(244, 246, 250), width=6)
    draw.rectangle([530, 1686, 1006, 1774], fill=(224, 62, 52))
    f_frz = load_font(FONT_STHUPO, 62)
    f_frz_s = load_font(FONT_SIMHEI, 36)
    ft1 = "冰镇雪糕"
    fb1 = draw.textbbox((0, 0), ft1, font=f_frz)
    draw.text((768 - (fb1[2] - fb1[0]) // 2, 1584), ft1, font=f_frz, fill=(252, 250, 236))
    ft2 = "清凉解暑 · 随拿随结"
    fb2 = draw.textbbox((0, 0), ft2, font=f_frz_s)
    draw.text((768 - (fb2[2] - fb2[0]) // 2, 1708), ft2, font=f_frz_s, fill=(254, 240, 168))

    # --- 9) WEATHERED PLASTIC & GAS TANK SWATCHES (0..1024, 1792..2048) ---
    swatches = [
        ((0, 1792, 176, 2048), (182, 42, 36)),
        ((176, 1792, 348, 2048), (38, 86, 154)),
        ((348, 1792, 512, 2048), (46, 128, 78)),
        ((512, 1792, 684, 2048), (218, 166, 44)),
        ((684, 1792, 852, 2048), (216, 208, 190)),
        ((852, 1792, 1024, 2048), (88, 118, 134)),
    ]
    for rect, col in swatches:
        draw.rectangle(rect, fill=col)

    # --- 10) DRINK BOTTLE LABELS (1024..1710, 1828..2048) ---
    drinks = [
        ((1024, 1828, 1200, 2048), (74, 154, 72), "冰绿茶"),
        ((1200, 1828, 1372, 2048), (226, 118, 32), "橘子水"),
        ((1372, 1828, 1544, 2048), (46, 128, 188), "山泉饮"),
        ((1544, 1828, 1708, 2048), (192, 146, 86), "奶茶饮"),
    ]
    f_dr = load_font(FONT_SIMHEI, 36)
    for (dx0, dy0, dx1, dy1), bgc, dname in drinks:
        draw.rectangle([dx0, dy0, dx1, dy1], fill=bgc)
        draw.rectangle([dx0 + 8, dy0 + 30, dx1 - 8, dy1 - 30], fill=(246, 244, 236))
        db = draw.textbbox((0, 0), dname, font=f_dr)
        draw.text(((dx0 + dx1) // 2 - (db[2] - db[0]) // 2, (dy0 + dy1) // 2 - 22), dname, font=f_dr, fill=bgc)

    arr1 = np.asarray(img1, dtype=np.float32) / 255.0

    # Outdoor grime, rain streaks & micro-patina
    rain_s = _value_noise(360, 2048, 8, 96, seed=11)
    grime_s = _fbm(360, 2048, 8, seed=12)
    y_grad = np.linspace(1.0, 0.0, 360, dtype=np.float32)[:, None]
    streak = (rain_s ** 2.2) * (y_grad ** 1.6) * 0.24
    fade = 0.08 * grime_s
    arr1[0:360, :, :] = np.clip(arr1[0:360, :, :] * (1.0 - streak[..., None]) + fade[..., None] * 0.35, 0.0, 1.0)

    grime_b = _fbm(772, 2048, 12, seed=13)
    arr1[368:1140, :, :] = np.clip(arr1[368:1140, :, :] * (0.93 + 0.09 * grime_b[..., None]), 0.0, 1.0)

    wear_sw = _fbm(256, 1024, 16, seed=14)
    arr1[1792:2048, 0:1024, :] = np.clip(arr1[1792:2048, 0:1024, :] * (0.86 + 0.20 * wear_sw[..., None]), 0.0, 1.0)

    # --- 11) PROCEDURAL FOOD & CAST-IRON TEXTURES ---
    def fill_radial_patch(x0, y0, size, fn):
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        u = (xx / (size - 1)) * 2.0 - 1.0
        v = (yy / (size - 1)) * 2.0 - 1.0
        r = np.sqrt(u * u + v * v)
        ang = np.arctan2(v, u)
        patch = fn(u, v, r, ang, size)
        arr1[y0:y0 + size, x0:x0 + size, :] = np.clip(patch, 0.0, 1.0)

    def make_raw_dough(u, v, r, ang, sz):
        n = _fbm(sz, sz, 10, seed=201)
        spiral = 0.5 + 0.5 * np.sin(r * 18.0 + ang * 2.0 + n * 4.2)
        p = np.zeros((sz, sz, 3), dtype=np.float32)
        p[..., 0] = 0.90 - 0.05 * spiral + 0.04 * n
        p[..., 1] = 0.85 - 0.06 * spiral + 0.03 * n
        p[..., 2] = 0.72 - 0.07 * spiral + 0.02 * n
        sc = _value_noise(sz, sz, 36, 36, seed=202)
        sc_mask = ((sc > 0.86) & (r < 0.85)).astype(np.float32)
        p[..., 0] = p[..., 0] * (1 - sc_mask) + 0.22 * sc_mask
        p[..., 1] = p[..., 1] * (1 - sc_mask) + 0.52 * sc_mask
        p[..., 2] = p[..., 2] * (1 - sc_mask) + 0.18 * sc_mask
        return p

    def make_half_dough(u, v, r, ang, sz):
        n = _fbm(sz, sz, 10, seed=211)
        n2 = _fbm(sz, sz, 22, seed=212)
        spiral = 0.5 + 0.5 * np.sin(r * 16.0 + ang * 2.0 + n * 5.0)
        blister = np.clip((n2 - 0.50) * 3.0, 0.0, 1.0)
        p = np.zeros((sz, sz, 3), dtype=np.float32)
        p[..., 0] = 0.88 - 0.10 * blister - 0.04 * spiral
        p[..., 1] = 0.75 - 0.20 * blister - 0.05 * spiral
        p[..., 2] = 0.48 - 0.24 * blister - 0.04 * spiral
        sc = _value_noise(sz, sz, 36, 36, seed=213)
        sc_mask = ((sc > 0.88) & (r < 0.85)).astype(np.float32)
        p[..., 0] = p[..., 0] * (1 - sc_mask) + 0.20 * sc_mask
        p[..., 1] = p[..., 1] * (1 - sc_mask) + 0.40 * sc_mask
        p[..., 2] = p[..., 2] * (1 - sc_mask) + 0.14 * sc_mask
        return p

    def make_cooked_pancake(u, v, r, ang, sz):
        n = _fbm(sz, sz, 8, seed=221)
        n2 = _fbm(sz, sz, 20, seed=222)
        n3 = _fbm(sz, sz, 40, seed=225)
        # Organic warped flaky blisters instead of a bull's-eye spiral
        warp_r = r + 0.28 * (n - 0.5)
        flaky = 0.5 + 0.5 * np.sin(warp_r * 16.0 + n2 * 7.5)
        char = np.clip((n2 * 0.55 + n3 * 0.35 + flaky * 0.25 - 0.52) * 2.8, 0.0, 1.0)
        p = np.zeros((sz, sz, 3), dtype=np.float32)
        p[..., 0] = 0.84 - 0.36 * char + 0.05 * flaky
        p[..., 1] = 0.58 - 0.37 * char + 0.04 * flaky
        p[..., 2] = 0.22 - 0.16 * char + 0.02 * flaky
        sc = _value_noise(sz, sz, 38, 38, seed=223)
        sc_mask = ((sc > 0.89) & (r < 0.85)).astype(np.float32)
        p[..., 0] = p[..., 0] * (1 - sc_mask) + 0.14 * sc_mask
        p[..., 1] = p[..., 1] * (1 - sc_mask) + 0.24 * sc_mask
        p[..., 2] = p[..., 2] * (1 - sc_mask) + 0.08 * sc_mask
        return p

    def make_fried_egg(u, v, r, ang, sz):
        n = _fbm(sz, sz, 12, seed=231)
        ry = np.sqrt((u - 0.10) ** 2 + (v + 0.08) ** 2)
        yolk = np.clip((0.36 - ry) / 0.05, 0.0, 1.0)
        crisp = np.clip((r - 0.72 + 0.10 * n) / 0.18, 0.0, 1.0)
        p = np.zeros((sz, sz, 3), dtype=np.float32)
        wr = 0.94 - 0.18 * crisp - 0.04 * n
        wg = 0.91 - 0.34 * crisp - 0.04 * n
        wb = 0.82 - 0.54 * crisp - 0.05 * n
        y_hi = np.clip(1.0 - (ry / 0.34) ** 2, 0.0, 1.0)
        yr = 0.96 - 0.05 * (1 - y_hi)
        yg = 0.60 + 0.18 * y_hi
        yb = 0.08 + 0.06 * y_hi
        p[..., 0] = wr * (1 - yolk) + yr * yolk
        p[..., 1] = wg * (1 - yolk) + yg * yolk
        p[..., 2] = wb * (1 - yolk) + yb * yolk
        return p

    def make_griddle_iron(u, v, r, ang, sz):
        n = _fbm(sz, sz, 14, seed=241)
        ring = 0.5 + 0.5 * np.sin(r * 28.0 + n * 2.4)
        oil_center = np.clip(1.0 - r * 0.9, 0.0, 1.0)
        edge_burn = np.clip((r - 0.70) / 0.25, 0.0, 1.0)
        p = np.zeros((sz, sz, 3), dtype=np.float32)
        base = 0.105 + 0.045 * n + 0.015 * ring - 0.035 * edge_burn
        p[..., 0] = base + 0.034 * oil_center
        p[..., 1] = base + 0.020 * oil_center
        p[..., 2] = base * 0.92
        return p

    fill_radial_patch(1024, 1148, 340, make_raw_dough)
    fill_radial_patch(1364, 1148, 340, make_half_dough)
    fill_radial_patch(1704, 1148, 340, make_cooked_pancake)
    fill_radial_patch(1024, 1488, 340, make_fried_egg)
    fill_radial_patch(1364, 1488, 340, make_griddle_iron)

    # Grilled ham sausage
    sh, sw = 232, 344
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    u = xx / sw
    v = yy / sh
    n_s = _fbm(sh, sw, 14, seed=251)
    diag = (u * 5.5 + v * 1.4)
    cut_d = np.abs(diag - np.round(diag))
    cut = np.clip((0.09 - cut_d) / 0.04, 0.0, 1.0) * np.clip((0.68 - np.abs(v - 0.5) * 2.0) / 0.15, 0.0, 1.0)
    char_edge = np.clip((0.15 - cut_d) / 0.05, 0.0, 1.0) * (1 - cut) * 0.45
    saus = np.zeros((sh, sw, 3), dtype=np.float32)
    saus[..., 0] = 0.72 + 0.07 * n_s - 0.34 * char_edge + 0.14 * cut
    saus[..., 1] = 0.30 + 0.05 * n_s - 0.18 * char_edge + 0.20 * cut
    saus[..., 2] = 0.26 + 0.04 * n_s - 0.15 * char_edge + 0.18 * cut
    arr1[1488:1720, 1704:2048, :] = np.clip(saus, 0.0, 1.0)

    def fill_noise_block(x0, y0, x1, y1, rgb, var, seed):
        bh, bw = y1 - y0, x1 - x0
        n = _fbm(bh, bw, 12, seed)
        blk = np.zeros((bh, bw, 3), dtype=np.float32)
        for c in range(3):
            blk[..., c] = rgb[c] + (n - 0.5) * var
        arr1[y0:y1, x0:x1, :] = np.clip(blk, 0.0, 1.0)

    fill_noise_block(1704, 1720, 1876, 1884, (0.80, 0.64, 0.49), 0.08, 261)
    fill_noise_block(1876, 1720, 2048, 1884, (0.28, 0.12, 0.06), 0.07, 262)
    fill_noise_block(1704, 1884, 1876, 2048, (0.76, 0.14, 0.10), 0.08, 263)

    bh, bw = 164, 172
    by, _ = np.mgrid[0:bh, 0:bw].astype(np.float32)
    strands = _value_noise(bh, bw, 4, 64, seed=264)
    tip_stain = np.clip((by / bh - 0.45) / 0.55, 0.0, 1.0)
    br = np.zeros((bh, bw, 3), dtype=np.float32)
    br[..., 0] = (0.76 - 0.46 * tip_stain) * (0.85 + 0.25 * strands)
    br[..., 1] = (0.64 - 0.48 * tip_stain) * (0.85 + 0.25 * strands)
    br[..., 2] = (0.42 - 0.34 * tip_stain) * (0.85 + 0.25 * strands)
    arr1[1884:2048, 1876:2048, :] = np.clip(br, 0.0, 1.0)

    Image.fromarray((np.clip(arr1, 0.0, 1.0) * 255).astype(np.uint8), "RGB").save(TEX_SIGNAGE)

    # -------------------------------------------------------------------------
    # B. ATLAS 2 & 3: ARCHITECTURAL SURFACES + MATCHED WEAR/ROUGHNESS/BUMP
    # -------------------------------------------------------------------------
    arch = np.zeros((S, S, 3), dtype=np.float32)
    wear = np.full((S, S), 0.65, dtype=np.float32)

    # Q1: Guangdong exterior small ceramic strip tiles (classic 45x95mm mosaic strip tiles)
    q = 1024
    yy, xx = np.mgrid[0:q, 0:q].astype(np.float32)
    rows, cols = 34, 14
    ty = (yy / q) * rows
    ri = np.floor(ty).astype(np.int32)
    tx = (xx / q) * cols + (ri % 2) * 0.5
    ci = np.floor(tx).astype(np.int32)
    fy = ty - np.floor(ty)
    fx = tx - np.floor(tx)

    grout = ((fy < 0.09) | (fy > 0.91) | (fx < 0.045) | (fx > 0.955)).astype(np.float32)
    rng_t = np.random.default_rng(301)
    tile_var = rng_t.uniform(-0.055, 0.055, size=(rows + 2, cols + 2)).astype(np.float32)
    tv = tile_var[ri % rows, ci % cols]
    grime_q1 = _fbm(q, q, 10, seed=302)
    rain_q1 = _value_noise(q, q, 6, 56, seed=303)
    v_top = np.linspace(1.0, 0.0, q, dtype=np.float32)[:, None]
    v_bot = np.linspace(0.0, 1.0, q, dtype=np.float32)[:, None]
    rain_stain = (rain_q1 ** 1.9) * (v_top ** 1.3) * 0.28
    damp_base = (v_bot ** 2.2) * (0.20 + 0.18 * grime_q1)

    tile_r = 0.72 + tv - 0.08 * grime_q1 - rain_stain - damp_base * 1.10
    tile_g = 0.70 + tv - 0.08 * grime_q1 - rain_stain - damp_base * 0.88
    tile_b = 0.65 + tv - 0.09 * grime_q1 - rain_stain - damp_base * 1.22
    gr_val = 0.30 + 0.08 * grime_q1
    arch[0:q, 0:q, 0] = np.clip(tile_r * (1 - grout) + gr_val * grout, 0.0, 1.0)
    arch[0:q, 0:q, 1] = np.clip(tile_g * (1 - grout) + gr_val * 0.98 * grout, 0.0, 1.0)
    arch[0:q, 0:q, 2] = np.clip(tile_b * (1 - grout) + gr_val * 0.93 * grout, 0.0, 1.0)
    wear[0:q, 0:q] = np.clip((0.30 + 0.20 * grime_q1 + 0.30 * rain_stain + 0.28 * damp_base) * (1 - grout) + 0.92 * grout, 0.20, 0.98)

    # Q2 Top: Interior shop wall (aged off-white plaster + mint wainscot)
    h2, w2 = 512, 1024
    n_w = _fbm(h2, w2, 12, seed=311)
    y_norm = np.linspace(0.0, 1.0, h2, dtype=np.float32)[:, None]
    wain = (y_norm > 0.58).astype(np.float32)
    stripe = ((y_norm > 0.57) & (y_norm <= 0.59)).astype(np.float32)
    pr = 0.80 - 0.09 * n_w
    pg = 0.78 - 0.08 * n_w
    pb = 0.71 - 0.09 * n_w
    wr = 0.50 - 0.06 * n_w
    wg = 0.63 - 0.06 * n_w
    wb = 0.58 - 0.06 * n_w
    arch[0:h2, 1024:2048, 0] = (pr * (1 - wain) + wr * wain) * (1 - stripe) + 0.34 * stripe
    arch[0:h2, 1024:2048, 1] = (pg * (1 - wain) + wg * wain) * (1 - stripe) + 0.44 * stripe
    arch[0:h2, 1024:2048, 2] = (pb * (1 - wain) + wb * wain) * (1 - stripe) + 0.42 * stripe
    wear[0:h2, 1024:2048] = 0.86 * (1 - wain) + 0.56 * wain + 0.08 * (n_w - 0.5)

    # Q2 Bottom: Worn speckled terrazzo floor
    n_t = _fbm(h2, w2, 10, seed=321)
    rng_f = np.random.default_rng(322)
    speck = rng_f.random((h2, w2), dtype=np.float32)
    dark_sp = (speck < 0.055).astype(np.float32)
    light_sp = (speck > 0.945).astype(np.float32)
    yy2, xx2 = np.mgrid[0:h2, 0:w2].astype(np.float32)
    joint = ((yy2 % 128 < 3) | (xx2 % 128 < 3)).astype(np.float32)
    base_tz = 0.52 + 0.10 * n_t - 0.22 * dark_sp + 0.16 * light_sp
    arch[512:1024, 1024:2048, 0] = base_tz * (1 - joint) + 0.32 * joint
    arch[512:1024, 1024:2048, 1] = (base_tz * 0.99) * (1 - joint) + 0.31 * joint
    arch[512:1024, 1024:2048, 2] = (base_tz * 0.95) * (1 - joint) + 0.29 * joint
    wear[512:1024, 1024:2048] = np.clip(0.46 + 0.24 * n_t + 0.30 * joint, 0.25, 0.95)

    # Q3 Top: Corrugated galvanized roller shutter slats
    n_sh = _fbm(h2, w2, 14, seed=331)
    slat_y = (yy2 / h2) * 18.0
    sf = slat_y - np.floor(slat_y)
    curve = np.sin(sf * math.pi)
    groove = (sf < 0.12).astype(np.float32)
    rust = np.clip((_fbm(h2, w2, 24, seed=332) - 0.70) * 4.0, 0.0, 1.0)
    sh_val = (0.48 + 0.16 * curve - 0.10 * n_sh) * (1 - groove) + 0.16 * groove
    arch[1024:1536, 0:1024, 0] = sh_val * (1 - rust * 0.55) + 0.42 * rust * 0.55
    arch[1024:1536, 0:1024, 1] = sh_val * (1 - rust * 0.65) + 0.24 * rust * 0.65
    arch[1024:1536, 0:1024, 2] = (sh_val * 1.03) * (1 - rust * 0.72) + 0.14 * rust * 0.72
    wear[1024:1536, 0:1024] = np.clip(0.44 + 0.24 * n_sh + 0.32 * groove + 0.26 * rust, 0.25, 0.95)

    # Q3 Bottom-Left: Shop old faded blue-white striped awning (weathered, sun-bleached & rain-stained)
    qs = 512
    ay, ax = np.mgrid[0:qs, 0:qs].astype(np.float32)
    n_aw = _fbm(qs, qs, 12, seed=341)
    n_mil = _fbm(qs, qs, 24, seed=343)
    stripe_b = ((np.floor(ax / 64.0) % 2) == 0).astype(np.float32)
    rib_shadow = ((ax % 128.0) < 4.0).astype(np.float32) * 0.14
    bottom_dirt = np.clip((ay / qs - 0.58) / 0.42, 0.0, 1.0) * (0.26 + 0.20 * n_aw)
    mildew = np.clip((n_mil - 0.62) * 3.0, 0.0, 1.0) * (ay / qs) * 0.18
    weave = 0.03 * np.sin(ax * 1.4) * np.sin(ay * 1.4)
    ar = (0.16 * stripe_b + 0.77 * (1 - stripe_b)) + weave - rib_shadow - bottom_dirt * 0.92 - mildew - 0.07 * n_aw
    ag = (0.34 * stripe_b + 0.74 * (1 - stripe_b)) + weave - rib_shadow - bottom_dirt * 0.85 - mildew * 0.85 - 0.06 * n_aw
    ab = (0.54 * stripe_b + 0.65 * (1 - stripe_b)) + weave - rib_shadow - bottom_dirt * 0.95 - mildew * 1.05 - 0.06 * n_aw
    arch[1536:2048, 0:512, 0] = np.clip(ar, 0.0, 1.0)
    arch[1536:2048, 0:512, 1] = np.clip(ag, 0.0, 1.0)
    arch[1536:2048, 0:512, 2] = np.clip(ab, 0.0, 1.0)
    wear[1536:2048, 0:512] = np.clip(0.76 + 0.14 * n_aw + 0.12 * bottom_dirt, 0.58, 0.96)

    # Q3 Bottom-Right: Cart red-yellow striped canopy tarp
    n_ca = _fbm(qs, qs, 12, seed=345)
    stripe_ry = ((np.floor(ax / 64.0) % 2) == 0).astype(np.float32)
    seam = ((ax % 64.0) < 2.5).astype(np.float32) * 0.18
    edge_grime = np.clip((ay / qs - 0.68) / 0.32, 0.0, 1.0) * (0.22 + 0.16 * n_ca)
    cr = (0.72 * stripe_ry + 0.86 * (1 - stripe_ry)) - seam - edge_grime - 0.06 * n_ca
    cg = (0.15 * stripe_ry + 0.66 * (1 - stripe_ry)) - seam - edge_grime - 0.06 * n_ca
    cb = (0.12 * stripe_ry + 0.13 * (1 - stripe_ry)) - seam - edge_grime * 0.6 - 0.04 * n_ca
    arch[1536:2048, 512:1024, 0] = np.clip(cr, 0.0, 1.0)
    arch[1536:2048, 512:1024, 1] = np.clip(cg, 0.0, 1.0)
    arch[1536:2048, 512:1024, 2] = np.clip(cb, 0.0, 1.0)
    wear[1536:2048, 512:1024] = np.clip(0.70 + 0.16 * n_ca + 0.10 * edge_grime, 0.52, 0.94)

    # Q4 Top: Clean brushed & lightly scuffed commercial stainless steel
    brush_fine = _value_noise(h2, w2, 256, 6, seed=351)
    brush_mid = _value_noise(h2, w2, 64, 4, seed=354)
    smudge = _fbm(h2, w2, 10, seed=352)
    v_wear = np.linspace(0.0, 1.0, h2, dtype=np.float32)[:, None] * 0.06
    st_base = 0.70 + 0.06 * brush_fine + 0.05 * brush_mid - 0.08 * smudge - v_wear
    arch[1024:1536, 1024:2048, 0] = np.clip(st_base * 1.00, 0.0, 1.0)
    arch[1024:1536, 1024:2048, 1] = np.clip(st_base * 0.99, 0.0, 1.0)
    arch[1024:1536, 1024:2048, 2] = np.clip(st_base * 0.97, 0.0, 1.0)
    wear[1024:1536, 1024:2048] = np.clip(0.28 + 0.18 * smudge - 0.07 * (brush_fine - 0.5), 0.16, 0.55)

    # Q4 Bottom-Left: Worn wood laminate / scuffed counter board with fine vertical plank lines
    grain = _value_noise(qs, qs, 18, 128, seed=361)
    n_wd = _fbm(qs, qs, 12, seed=362)
    plank_seam = ((ax % 64.0) < 2.0).astype(np.float32) * 0.12
    scuff_bot = np.clip((ay / qs - 0.72) / 0.28, 0.0, 1.0) * (0.16 + 0.10 * n_wd)
    wd = 0.56 + 0.10 * grain - 0.08 * n_wd - plank_seam - scuff_bot
    arch[1536:2048, 1024:1536, 0] = np.clip(wd * 1.04, 0.0, 1.0)
    arch[1536:2048, 1024:1536, 1] = np.clip(wd * 0.84, 0.0, 1.0)
    arch[1536:2048, 1024:1536, 2] = np.clip(wd * 0.60, 0.0, 1.0)
    wear[1536:2048, 1024:1536] = np.clip(0.62 + 0.20 * n_wd + 0.14 * scuff_bot - 0.06 * grain, 0.44, 0.92)

    # Q4 Bottom-Right: Aged concrete step / plinth
    n_c = _fbm(qs, qs, 14, seed=371)
    rng_c = np.random.default_rng(372)
    grit = rng_c.uniform(-0.04, 0.04, size=(qs, qs)).astype(np.float32)
    cv = 0.48 + 0.14 * n_c + grit
    arch[1536:2048, 1536:2048, 0] = np.clip(cv * 1.00, 0.0, 1.0)
    arch[1536:2048, 1536:2048, 1] = np.clip(cv * 0.99, 0.0, 1.0)
    arch[1536:2048, 1536:2048, 2] = np.clip(cv * 0.95, 0.0, 1.0)
    wear[1536:2048, 1536:2048] = np.clip(0.82 + 0.14 * (1 - n_c), 0.68, 0.98)

    Image.fromarray((np.clip(arch, 0.0, 1.0) * 255).astype(np.uint8), "RGB").save(TEX_ARCH)
    Image.fromarray((np.clip(wear, 0.0, 1.0) * 255).astype(np.uint8), "L").save(TEX_WEAR)
    print(f"[GENERATED] {TEX_SIGNAGE}, {TEX_ARCH}, {TEX_WEAR}")


def ensure_textures(force=False):
    if force or not (os.path.isfile(TEX_SIGNAGE) and os.path.isfile(TEX_ARCH) and os.path.isfile(TEX_WEAR)):
        try:
            generate_all_textures()
        except ImportError:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                ["python", os.path.abspath(__file__), "--gen-tex"],
                check=True,
                creationflags=flags,
                capture_output=True,
                text=True,
            )
            print(res.stdout.strip())


if __name__ == "__main__" and "--gen-tex" in sys.argv:
    generate_all_textures()
    sys.exit(0)


# =============================================================================
# 2. BLENDER IMPORTS & SCENE UTILITIES
# =============================================================================
import bpy
import bmesh
from collections import deque
from mathutils import Matrix, Vector, Euler


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_packed_image(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.load(path)
    img.name = name
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


# =============================================================================
# 3. MATERIALS (13 Principled BSDF materials <= 14 limit, 3 textures <= 3 limit)
# =============================================================================

MAT_NAMES = [
    "Mat_Arch_Exterior",       # 0
    "Mat_Signage_Print",       # 1
    "Mat_Stainless_Cart",      # 2
    "Mat_CastIron_Griddle",    # 3
    "Mat_Plastic_Colorful",    # 4
    "Mat_Wood_Cardboard",      # 5
    "Mat_Glass_Clear",         # 6
    "Mat_Umbrella_Canopy",     # 7
    "Mat_Food_Pancake",        # 8
    "Mat_Emit_ShopTube",       # 9  (separately emissive: shop fluorescent tubes)
    "Mat_Emit_FridgeLight",    # 10 (separately emissive: upright fridge & freezer glow)
    "Mat_Emit_CartLamp",       # 11 (separately emissive: cart hanging lamp bulb)
    "Mat_Rubber_Dark",         # 12
]


def build_materials() -> dict:
    img_sign = load_packed_image(TEX_SIGNAGE, "sRGB")
    img_arch = load_packed_image(TEX_ARCH, "sRGB")
    img_wear = load_packed_image(TEX_WEAR, "Non-Color")

    mats = {}

    def make_mat(name):
        mat = bpy.data.materials.new(name=name)
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat, nt, bsdf

    def add_img_node(nt, img, x=-420, y=200):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (x, y)
        return tex

    def link_wear_bump(nt, bsdf, img_w, bump_strength=0.14, rough_scale=1.0, rough_bias=0.0):
        tw = add_img_node(nt, img_w, x=-520, y=-140)
        if rough_scale != 1.0 or rough_bias != 0.0:
            mr = nt.nodes.new("ShaderNodeMath")
            mr.operation = "MULTIPLY_ADD"
            mr.inputs[1].default_value = rough_scale
            mr.inputs[2].default_value = rough_bias
            mr.use_clamp = True
            nt.links.new(tw.outputs["Color"], mr.inputs[0])
            nt.links.new(mr.outputs["Value"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(tw.outputs["Color"], bsdf.inputs["Roughness"])
        if bump_strength > 0.0:
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump_strength
            bmp.inputs["Distance"].default_value = 0.008
            nt.links.new(tw.outputs["Color"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    # 0. Mat_Arch_Exterior (ceramic tiles, terrazzo, interior wainscot, shutter, concrete)
    m, nt, bsdf = make_mat("Mat_Arch_Exterior")
    tc = add_img_node(nt, img_arch)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    link_wear_bump(nt, bsdf, img_wear, bump_strength=0.18)
    mats["Mat_Arch_Exterior"] = m

    # 1. Mat_Signage_Print (signboards, price lists, snack packets, paper bag, bottles)
    m, nt, bsdf = make_mat("Mat_Signage_Print")
    tc = add_img_node(nt, img_sign)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.48
    mats["Mat_Signage_Print"] = m

    # 2. Mat_Stainless_Cart (brushed & scuffed stainless steel pushcart, rails, spatula blade)
    m, nt, bsdf = make_mat("Mat_Stainless_Cart")
    tc = add_img_node(nt, img_arch)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.86
    link_wear_bump(nt, bsdf, img_wear, bump_strength=0.06, rough_scale=0.85, rough_bias=0.06)
    mats["Mat_Stainless_Cart"] = m

    # 3. Mat_CastIron_Griddle (seasoned oily dark cast-iron griddle & iron frames)
    m, nt, bsdf = make_mat("Mat_CastIron_Griddle")
    tc = add_img_node(nt, img_sign)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.58
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["Mat_CastIron_Griddle"] = m

    # 4. Mat_Plastic_Colorful (stools, crates, gas cylinder, sauce bottles, fan blades)
    m, nt, bsdf = make_mat("Mat_Plastic_Colorful")
    tc = add_img_node(nt, img_sign)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.44
    mats["Mat_Plastic_Colorful"] = m

    # 5. Mat_Wood_Cardboard (wood counter base, tool handles, low table trim)
    m, nt, bsdf = make_mat("Mat_Wood_Cardboard")
    tc = add_img_node(nt, img_arch)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    link_wear_bump(nt, bsdf, img_wear, bump_strength=0.12)
    mats["Mat_Wood_Cardboard"] = m

    # 6. Mat_Glass_Clear (crisp clear glass with specular sheen, zero milky double-wall fog!)
    m, nt, bsdf = make_mat("Mat_Glass_Clear")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.99, 0.97, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.50
    bsdf.inputs["Alpha"].default_value = 0.07
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
    mats["Mat_Glass_Clear"] = m

    # 7. Mat_Umbrella_Canopy (weathered shop blue-white awning & cart red-yellow canopy)
    m, nt, bsdf = make_mat("Mat_Umbrella_Canopy")
    tc = add_img_node(nt, img_arch)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    link_wear_bump(nt, bsdf, img_wear, bump_strength=0.14)
    mats["Mat_Umbrella_Canopy"] = m

    # 8. Mat_Food_Pancake (raw/half/cooked pancakes, fried egg, ham sausage, whole egg, bristles)
    m, nt, bsdf = make_mat("Mat_Food_Pancake")
    tc = add_img_node(nt, img_sign)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
    mats["Mat_Food_Pancake"] = m

    # 9. Mat_Emit_ShopTube (separately emissive fluorescent shop tubes)
    m, nt, bsdf = make_mat("Mat_Emit_ShopTube")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.20
    bsdf.inputs["Emission Color"].default_value = (0.92, 0.96, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 3.5
    mats["Mat_Emit_ShopTube"] = m

    # 10. Mat_Emit_FridgeLight (separately emissive fridge & freezer internal glow)
    m, nt, bsdf = make_mat("Mat_Emit_FridgeLight")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.96, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = (0.78, 0.94, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 3.0
    mats["Mat_Emit_FridgeLight"] = m

    # 11. Mat_Emit_CartLamp (separately emissive warm hanging bulb on pancake cart)
    m, nt, bsdf = make_mat("Mat_Emit_CartLamp")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.92, 0.72, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.80, 0.44, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.5
    mats["Mat_Emit_CartLamp"] = m

    # 12. Mat_Rubber_Dark (caster wheel tires, gas hose, dark iron hardware & trim)
    m, nt, bsdf = make_mat("Mat_Rubber_Dark")
    bsdf.inputs["Base Color"].default_value = (0.075, 0.075, 0.082, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.10
    mats["Mat_Rubber_Dark"] = m

    return mats


# =============================================================================
# 4. MANIFOLD SOLID MESH BUILDER WITH ORIENTED ATLAS UVs
# =============================================================================

class MeshBuilder:
    """Builds strictly manifold, outward-normal solid meshes with oriented UV rects."""

    def __init__(self, mats_dict: dict):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.mats_dict = mats_dict
        self.mat_list = []
        self.mat_index_map = {}

    def mat_idx(self, mat_name: str) -> int:
        if mat_name not in self.mat_index_map:
            self.mat_index_map[mat_name] = len(self.mat_list)
            self.mat_list.append(self.mats_dict[mat_name])
        return self.mat_index_map[mat_name]

    def _set_quad_uv(self, face, uv_rect, flip_u=False, flip_v=False):
        u0, v0, u1, v1 = uv_rect
        if flip_u:
            u0, u1 = u1, u0
        if flip_v:
            v0, v1 = v1, v0
        coords = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, uv in zip(face.loops, coords):
            loop[self.uv_layer].uv = uv

    def add_box(self, center, size, mat_name, uv_rect=(0.0, 0.0, 1.0, 1.0),
                rot_euler=(0.0, 0.0, 0.0), face_mats=None, face_uvs=None, smooth=False):
        """
        Adds a strictly closed manifold 6-face box.
        Face keys for face_mats/face_uvs: '-Y' (front), '+Y' (back), '-X' (left), '+X' (right), '+Z' (top), '-Z' (bottom).
        Front ('-Y') UV is oriented so viewer looking from -Y toward +Y reads left-to-right (-X -> +X), bottom-to-top (-Z -> +Z)!
        """
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        mat_rot = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        mat_xform = Matrix.Translation(Vector(center)) @ mat_rot

        local_pts = [
            Vector((-hx, -hy, -hz)),  # 0: L F B
            Vector((+hx, -hy, -hz)),  # 1: R F B
            Vector((+hx, +hy, -hz)),  # 2: R K B
            Vector((-hx, +hy, -hz)),  # 3: L K B
            Vector((-hx, -hy, +hz)),  # 4: L F T
            Vector((+hx, -hy, +hz)),  # 5: R F T
            Vector((+hx, +hy, +hz)),  # 6: R K T
            Vector((-hx, +hy, +hz)),  # 7: L K T
        ]
        vs = [self.bm.verts.new(mat_xform @ p) for p in local_pts]

        # Each tuple: (key, (v0_BL, v1_BR, v2_TR, v3_TL)) with strictly OUTWARD CCW winding!
        quads = [
            ("-Y", (vs[0], vs[1], vs[5], vs[4])),
            ("+Y", (vs[2], vs[3], vs[7], vs[6])),
            ("-X", (vs[3], vs[0], vs[4], vs[7])),
            ("+X", (vs[1], vs[2], vs[6], vs[5])),
            ("+Z", (vs[4], vs[5], vs[6], vs[7])),
            ("-Z", (vs[3], vs[2], vs[1], vs[0])),
        ]
        default_mi = self.mat_idx(mat_name)
        for key, verts in quads:
            f = self.bm.faces.new(verts)
            f.smooth = smooth
            fm = face_mats.get(key) if face_mats else None
            f.material_index = self.mat_idx(fm) if fm else default_mi
            fuv = face_uvs.get(key, uv_rect) if face_uvs else uv_rect
            self._set_quad_uv(f, fuv)
        return vs

    def add_cyl(self, p0, p1, r0, r1, segs, mat_name, uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=True):
        """Adds a closed manifold tapered cylinder from p0 to p1."""
        v0 = Vector(p0)
        v1 = Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-6:
            return
        z_dir = axis.normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
        x_dir = up_ref.cross(z_dir).normalized()
        y_dir = z_dir.cross(x_dir).normalized()

        ring0 = []
        ring1 = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            d = x_dir * ca + y_dir * sa
            ring0.append(self.bm.verts.new(v0 + d * r0))
            ring1.append(self.bm.verts.new(v1 + d * r1))

        mi = self.mat_idx(mat_name)
        u0, vv0, u1, vv1 = uv_rect
        for i in range(segs):
            ni = (i + 1) % segs
            f = self.bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
            f.material_index = mi
            f.smooth = smooth
            su0 = u0 + (u1 - u0) * (i / segs)
            su1 = u0 + (u1 - u0) * ((i + 1) / segs)
            self._set_quad_uv(f, (su0, vv0, su1, vv1))

        # Bottom cap (-z_dir) & top cap (+z_dir)
        fb = self.bm.faces.new(list(reversed(ring0)))
        fb.material_index = mi
        fb.smooth = False
        uc, vc = 0.5 * (u0 + u1), 0.5 * (vv0 + vv1)
        ur, vr = 0.45 * (u1 - u0), 0.45 * (vv1 - vv0)
        for i, lp in enumerate(fb.loops):
            ang = 2.0 * math.pi * i / segs
            lp[self.uv_layer].uv = (uc + ur * math.cos(ang), vc + vr * math.sin(ang))

        ft = self.bm.faces.new(ring1)
        ft.material_index = mi
        ft.smooth = False
        for i, lp in enumerate(ft.loops):
            ang = 2.0 * math.pi * i / segs
            lp[self.uv_layer].uv = (uc + ur * math.cos(ang), vc + vr * math.sin(ang))

    def add_lathe(self, center, profile_rz, segs, mat_name, uv_rect=(0.0, 0.0, 1.0, 1.0),
                  rot_euler=(0.0, 0.0, 0.0), smooth=True):
        """
        Closed solid of revolution from a list of (r, z) points (bottom to top, r >= 0).
        If first/last point has r == 0, forms a closed pole; if r > 0, caps with polygon!
        """
        mat_xform = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        mi = self.mat_idx(mat_name)
        u0, v0, u1, v1 = uv_rect
        n_prof = len(profile_rz)

        rings = []
        for idx, (r, z) in enumerate(profile_rz):
            if r <= 1e-6:
                rings.append([self.bm.verts.new(mat_xform @ Vector((0.0, 0.0, z)))])
            else:
                ring = []
                for i in range(segs):
                    ang = 2.0 * math.pi * i / segs
                    p = Vector((r * math.cos(ang), r * math.sin(ang), z))
                    ring.append(self.bm.verts.new(mat_xform @ p))
                rings.append(ring)

        for k in range(n_prof - 1):
            rA, rB = rings[k], rings[k + 1]
            tA = k / max(n_prof - 1, 1)
            tB = (k + 1) / max(n_prof - 1, 1)
            vvA = v0 + (v1 - v0) * tA
            vvB = v0 + (v1 - v0) * tB
            if len(rA) == 1 and len(rB) == segs:
                for i in range(segs):
                    ni = (i + 1) % segs
                    f = self.bm.faces.new((rA[0], rB[ni], rB[i]))
                    f.material_index = mi
                    f.smooth = smooth
                    su0 = u0 + (u1 - u0) * (i / segs)
                    su1 = u0 + (u1 - u0) * ((i + 1) / segs)
                    for lp, uv in zip(f.loops, [(0.5 * (su0 + su1), vvA), (su1, vvB), (su0, vvB)]):
                        lp[self.uv_layer].uv = uv
            elif len(rA) == segs and len(rB) == 1:
                for i in range(segs):
                    ni = (i + 1) % segs
                    f = self.bm.faces.new((rA[i], rA[ni], rB[0]))
                    f.material_index = mi
                    f.smooth = smooth
                    su0 = u0 + (u1 - u0) * (i / segs)
                    su1 = u0 + (u1 - u0) * ((i + 1) / segs)
                    for lp, uv in zip(f.loops, [(su0, vvA), (su1, vvA), (0.5 * (su0 + su1), vvB)]):
                        lp[self.uv_layer].uv = uv
            elif len(rA) == segs and len(rB) == segs:
                for i in range(segs):
                    ni = (i + 1) % segs
                    f = self.bm.faces.new((rA[i], rA[ni], rB[ni], rB[i]))
                    f.material_index = mi
                    f.smooth = smooth
                    su0 = u0 + (u1 - u0) * (i / segs)
                    su1 = u0 + (u1 - u0) * ((i + 1) / segs)
                    self._set_quad_uv(f, (su0, vvA, su1, vvB))

        # Cap open ends if r > 0
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ur, vr = 0.42 * (u1 - u0), 0.42 * (v1 - v0)
        if len(rings[0]) == segs:
            fb = self.bm.faces.new(list(reversed(rings[0])))
            fb.material_index = mi
            fb.smooth = False
            for i, lp in enumerate(fb.loops):
                ang = 2.0 * math.pi * i / segs
                lp[self.uv_layer].uv = (uc + ur * math.cos(ang), vc + vr * math.sin(ang))
        if len(rings[-1]) == segs:
            ft = self.bm.faces.new(rings[-1])
            ft.material_index = mi
            ft.smooth = False
            for i, lp in enumerate(ft.loops):
                ang = 2.0 * math.pi * i / segs
                lp[self.uv_layer].uv = (uc + ur * math.cos(ang), vc + vr * math.sin(ang))

    def add_organic_disc(self, center, rx, ry, h_edge, h_center, segs, mat_name, uv_rect,
                         wobble=0.0, ripple_z=0.0, seed=1, yolk_dome=None):
        """
        Creates a closed manifold organic flat/domed disc (pancakes, fried egg, griddle disc).
        Top & bottom use planar UV mapping cleanly centered inside uv_rect!
        yolk_dome: optional tuple (ox, oy, rad, height) to raise an offset dome on top (fried egg yolk!).
        """
        rng = np.random.default_rng(seed)
        mi = self.mat_idx(mat_name)
        cx, cy, cz = center
        u0, v0, u1, v1 = uv_rect
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ur, vr = 0.48 * (u1 - u0), 0.48 * (v1 - v0)

        # Radial wobble profile per angle
        phases = rng.uniform(0, 2 * math.pi, size=4)
        rad_scales = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            w = 1.0 + wobble * (
                0.55 * math.sin(ang * 2 + phases[0])
                + 0.30 * math.sin(ang * 3 + phases[1])
                + 0.15 * math.sin(ang * 5 + phases[2])
            )
            rad_scales.append(w)

        def top_z(nx, ny, r_norm):
            z = cz + h_edge + (h_center - h_edge) * max(0.0, 1.0 - r_norm * r_norm)
            if ripple_z > 0.0:
                z += ripple_z * math.sin(nx * 9.0 + phases[0]) * math.cos(ny * 9.0 + phases[1]) * r_norm
            if yolk_dome is not None:
                ox, oy, yrad, yh = yolk_dome
                d = math.hypot(nx - ox, ny - oy)
                if d < yrad:
                    t = 1.0 - (d / yrad) ** 2
                    z += yh * math.sqrt(max(t, 0.0))
            return z

        # Create bottom center, bottom outer ring, top outer ring, top mid ring, top center
        v_bot_c = self.bm.verts.new((cx, cy, cz))
        v_top_c = self.bm.verts.new((cx, cy, top_z(0.0, 0.0, 0.0)))

        bot_ring = []
        top_outer = []
        top_mid = []
        uv_outer = []
        uv_mid = []

        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            rs = rad_scales[i]
            nx = math.cos(ang) * rs
            ny = math.sin(ang) * rs
            px = cx + rx * nx
            py = cy + ry * ny
            bot_ring.append(self.bm.verts.new((px, py, cz)))
            top_outer.append(self.bm.verts.new((px, py, top_z(nx, ny, 1.0))))
            mx = cx + rx * 0.52 * nx
            my = cy + ry * 0.52 * ny
            top_mid.append(self.bm.verts.new((mx, my, top_z(nx * 0.52, ny * 0.52, 0.52))))
            # Clamp UV inside rect
            ux = max(-1.0, min(1.0, nx / (1.0 + wobble + 0.02)))
            uy = max(-1.0, min(1.0, ny / (1.0 + wobble + 0.02)))
            uv_outer.append((uc + ur * ux, vc - vr * uy))
            uv_mid.append((uc + ur * ux * 0.52, vc - vr * uy * 0.52))

        uv_c = (uc, vc)

        for i in range(segs):
            ni = (i + 1) % segs
            # Bottom triangle (downward normal)
            fb = self.bm.faces.new((v_bot_c, bot_ring[ni], bot_ring[i]))
            fb.material_index = mi
            fb.smooth = False
            for lp, uv in zip(fb.loops, [uv_c, uv_outer[ni], uv_outer[i]]):
                lp[self.uv_layer].uv = uv

            # Side wall quad
            fs = self.bm.faces.new((bot_ring[i], bot_ring[ni], top_outer[ni], top_outer[i]))
            fs.material_index = mi
            fs.smooth = True
            for lp, uv in zip(fs.loops, [uv_outer[i], uv_outer[ni], uv_outer[ni], uv_outer[i]]):
                lp[self.uv_layer].uv = uv

            # Top outer ring quad
            fto = self.bm.faces.new((top_outer[i], top_outer[ni], top_mid[ni], top_mid[i]))
            fto.material_index = mi
            fto.smooth = True
            for lp, uv in zip(fto.loops, [uv_outer[i], uv_outer[ni], uv_mid[ni], uv_mid[i]]):
                lp[self.uv_layer].uv = uv

            # Top inner fan triangle
            fti = self.bm.faces.new((top_mid[i], top_mid[ni], v_top_c))
            fti.material_index = mi
            fti.smooth = True
            for lp, uv in zip(fti.loops, [uv_mid[i], uv_mid[ni], uv_c]):
                lp[self.uv_layer].uv = uv

    def add_prism(self, pts_xy, z0, z1, mat_name, uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=False):
        """Extrudes a CCW 2D polygon in XY from z0 to z1 into a closed manifold prism."""
        n = len(pts_xy)
        bot = [self.bm.verts.new((x, y, z0)) for (x, y) in pts_xy]
        top = [self.bm.verts.new((x, y, z1)) for (x, y) in pts_xy]
        mi = self.mat_idx(mat_name)
        u0, v0, u1, v1 = uv_rect
        xs = [p[0] for p in pts_xy]
        ys = [p[1] for p in pts_xy]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        dx = max(maxx - minx, 1e-5)
        dy = max(maxy - miny, 1e-5)

        fb = self.bm.faces.new(list(reversed(bot)))
        fb.material_index = mi
        fb.smooth = False
        for lp in fb.loops:
            p = lp.vert.co
            lp[self.uv_layer].uv = (u0 + (u1 - u0) * (p.x - minx) / dx, v0 + (v1 - v0) * (p.y - miny) / dy)

        ft = self.bm.faces.new(top)
        ft.material_index = mi
        ft.smooth = False
        for lp in ft.loops:
            p = lp.vert.co
            lp[self.uv_layer].uv = (u0 + (u1 - u0) * (p.x - minx) / dx, v0 + (v1 - v0) * (p.y - miny) / dy)

        for i in range(n):
            ni = (i + 1) % n
            f = self.bm.faces.new((bot[i], bot[ni], top[ni], top[i]))
            f.material_index = mi
            f.smooth = smooth
            self._set_quad_uv(f, uv_rect)

    def ensure_outward_normals(self):
        """Checks every connected component's signed volume and flips any inverted component."""
        self.bm.faces.ensure_lookup_table()
        visited = set()
        for f in self.bm.faces:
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
            verts_c = set(v for cf in comp for v in cf.verts)
            orig = sum((v.co for v in verts_c), Vector((0, 0, 0))) / max(len(verts_c), 1)
            vol = 0.0
            for cf in comp:
                v0 = cf.verts[0].co - orig
                for k in range(1, len(cf.verts) - 1):
                    vol += v0.dot((cf.verts[k].co - orig).cross(cf.verts[k + 1].co - orig)) / 6.0
            if vol < 0.0:
                bmesh.ops.reverse_faces(self.bm, faces=comp)

    def finalize(self, name: str, collection, location=(0.0, 0.0, 0.0)):
        self.ensure_outward_normals()
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.mat_list:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.location = Vector(location)
        return obj


# =============================================================================
# 5. SHOP BUILDER ("大哥小卖部" — Guangdong County School-Gate Corner Store)
# =============================================================================

def build_shop_corner_store(mats: dict, collection, location=(0.0, 0.0, 0.0), lod=False):
    mb = MeshBuilder(mats)
    uvA = {k: px_to_uv(v) for k, v in UV_ARCH.items()}
    uvS = {k: px_to_uv(v) for k, v in UV_SIGN.items()}

    # -------------------------------------------------------------------------
    # A. MAIN ARCHITECTURAL SHELL (5.00m wide X, 4.00m deep Y, 3.40m tall Z)
    #    Origin = grounded center (0, 0, 0), Front facing -Y (front facade at y = -2.00)
    # -------------------------------------------------------------------------
    W, D, H = 5.00, 4.00, 3.40
    wall_t = 0.22
    pier_w = 0.62

    # Ground plinth / terrazzo interior floor slab (z = 0.00..0.05)
    mb.add_box((0.0, 0.0, 0.025), (W, D, 0.05), "Mat_Arch_Exterior", uv_rect=uvA["concrete"],
               face_uvs={"+Z": uvA["terrazzo"]})

    # Front left & right ceramic-tiled piers (y in [-2.00, -1.72], z in [0.05, 2.52])
    pier_h = 2.52
    pier_d = 0.28
    mb.add_box((-W / 2 + pier_w / 2, -D / 2 + pier_d / 2, 0.05 + (pier_h - 0.05) / 2),
               (pier_w, pier_d, pier_h - 0.05), "Mat_Arch_Exterior", uv_rect=uvA["ext_tile"])
    mb.add_box((W / 2 - pier_w / 2, -D / 2 + pier_d / 2, 0.05 + (pier_h - 0.05) / 2),
               (pier_w, pier_d, pier_h - 0.05), "Mat_Arch_Exterior", uv_rect=uvA["ext_tile"])

    # Side walls strictly BEHIND front piers (y in [-1.72, +2.00], z in [0.05, 3.28]) -> ZERO coplanar overlap!
    side_d = D - pier_d
    side_yc = (-D / 2 + pier_d + D / 2) * 0.5
    wall_h = 3.28 - 0.05
    mb.add_box((-W / 2 + wall_t / 2, side_yc, 0.05 + wall_h / 2), (wall_t, side_d, wall_h),
               "Mat_Arch_Exterior", uv_rect=uvA["ext_tile"],
               face_uvs={"+X": uvA["int_wall"]})
    mb.add_box((W / 2 - wall_t / 2, side_yc, 0.05 + wall_h / 2), (wall_t, side_d, wall_h),
               "Mat_Arch_Exterior", uv_rect=uvA["ext_tile"],
               face_uvs={"-X": uvA["int_wall"]})
    # Back wall strictly BETWEEN side walls (x in [-2.28, +2.28], y in [+1.78, +2.00], z in [0.05, 3.28])
    mb.add_box((0.0, D / 2 - wall_t / 2, 0.05 + wall_h / 2), (W - 2 * wall_t, wall_t, wall_h),
               "Mat_Arch_Exterior", uv_rect=uvA["ext_tile"],
               face_uvs={"-Y": uvA["int_wall"]})

    # Upper lintel fascia strictly ABOVE front piers (y in [-2.00, -1.72], z in [2.52, 3.28])
    mb.add_box((0.0, -D / 2 + pier_d / 2, (pier_h + 3.28) / 2), (W, pier_d, 3.28 - pier_h),
               "Mat_Arch_Exterior", uv_rect=uvA["ext_tile"])
    # Roof slab strictly ABOVE walls (z in [3.28, 3.40])
    mb.add_box((0.0, 0.0, 3.34), (W, D, 0.12), "Mat_Arch_Exterior", uv_rect=uvA["concrete"])

    # Concrete doorway threshold lip (worn bevel step along open front, strictly in front of y=-2.00)
    mb.add_box((0.0, -D / 2 - 0.08, 0.020), (3.76, 0.16, 0.040), "Mat_Arch_Exterior", uv_rect=uvA["concrete"])

    # -------------------------------------------------------------------------
    # B. SIGNBOARD ("大哥小卖部") + RAIN HOOD + RECESSED SIGN LIGHT BAR
    # -------------------------------------------------------------------------
    # Signboard offset 4mm forward of y=-2.00 so back never z-fights lintel
    mb.add_box((0.0, -D / 2 - 0.095, 2.95), (4.96, 0.18, 0.84), "Mat_Arch_Exterior",
               uv_rect=uvA["shutter"],
               face_mats={"-Y": "Mat_Signage_Print"},
               face_uvs={"-Y": uvS["shop_sign"]})
    # Overhanging galvanized rain-drip hood over signboard
    mb.add_box((0.0, -D / 2 - 0.14, 3.385), (5.00, 0.30, 0.026), "Mat_CastIron_Griddle", uv_rect=uvS["griddle_iron"])
    if not lod:
        # Slim under-hood LED signboard light strip (illuminates signboard cleanly with ZERO paddle shadow!)
        mb.add_box((0.0, -D / 2 - 0.24, 3.362), (4.40, 0.036, 0.018), "Mat_Emit_ShopTube")

        # Classic Guangdong street life: PVC rainwater drainpipe down outer right corner + wall junction box!
        mb.add_cyl((2.43, -D / 2 - 0.055, 0.005), (2.43, -D / 2 - 0.055, 3.37), 0.036, 0.036, 10, "Mat_Plastic_Colorful", uvS["plastic_cream"])
        for cz_p in (0.65, 1.55, 2.35):
            mb.add_box((2.43, -D / 2 - 0.048, cz_p), (0.090, 0.070, 0.024), "Mat_CastIron_Griddle", uv_rect=uvS["griddle_iron"])
        # Small weathered electrical meter/switch box + conduit on inner right pier
        mb.add_box((2.16, -D / 2 - 0.045, 1.72), (0.20, 0.08, 0.26), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
        mb.add_cyl((2.16, -D / 2 - 0.022, 1.85), (2.16, -D / 2 - 0.022, 2.50), 0.010, 0.010, 6, "Mat_Rubber_Dark")

    # -------------------------------------------------------------------------
    # C. ROLLED-UP SHUTTER ("卷闸门拉起") + GUIDE TRACKS
    # -------------------------------------------------------------------------
    mb.add_box((0.0, -D / 2 + 0.12, 2.41), (3.74, 0.22, 0.20), "Mat_Arch_Exterior", uv_rect=uvA["shutter"])
    mb.add_box((0.0, -D / 2 + 0.08, 2.285), (3.74, 0.048, 0.044), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    if not lod:
        for hx in (-1.05, 1.05):
            mb.add_box((hx, -D / 2 + 0.04, 2.240), (0.14, 0.022, 0.046), "Mat_CastIron_Griddle", uv_rect=uvS["griddle_iron"])
        for sx in (-1.855, 1.855):
            mb.add_box((sx, -D / 2 + 0.08, 1.24), (0.044, 0.056, 2.34), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])

    # -------------------------------------------------------------------------
    # D. OLD SAGGING SLOPED AWNING ("旧遮阳棚" — clearance >= 2.04m!)
    # -------------------------------------------------------------------------
    aw_tilt = math.radians(17.5)
    if not lod:
        # 3-segment subtly sagging cloth roof + visible dark iron ribs underneath!
        seg_specs = [
            (-D / 2 - 0.20, 2.38, 0.38, math.radians(14.0)),
            (-D / 2 - 0.55, 2.275, 0.38, math.radians(18.0)),
            (-D / 2 - 0.89, 2.155, 0.36, math.radians(22.0)),
        ]
        for ay_c, az_c, alen, atilt in seg_specs:
            mb.add_box((0.0, ay_c, az_c), (4.58, alen, 0.022), "Mat_Umbrella_Canopy",
                       uv_rect=uvA["shop_awning"], rot_euler=(atilt, 0.0, 0.0))
        for rx_aw in (-2.18, -0.74, 0.74, 2.18):
            mb.add_cyl((rx_aw, -D / 2 - 0.03, 2.40), (rx_aw, -D / 2 - 1.04, 2.09), 0.014, 0.014, 8, "Mat_CastIron_Griddle", uvS["griddle_iron"])
        for sx in (-2.18, 2.18):
            mb.add_cyl((sx, -D / 2 - 0.03, 1.96), (sx, -D / 2 - 0.65, 2.20), 0.013, 0.013, 8, "Mat_CastIron_Griddle", uvS["griddle_iron"])
        mb.add_cyl((-2.30, -D / 2 - 1.05, 2.09), (2.30, -D / 2 - 1.05, 2.09), 0.018, 0.018, 8, "Mat_Stainless_Cart", uvA["stainless"])
    else:
        mb.add_box((0.0, -D / 2 - 0.53, 2.26), (4.58, 1.08, 0.024), "Mat_Umbrella_Canopy",
                   uv_rect=uvA["shop_awning"], rot_euler=(aw_tilt, 0.0, 0.0))
        for sx in (-2.18, 2.18):
            mb.add_box((sx, -D / 2 - 0.53, 2.24), (0.030, 1.00, 0.030), "Mat_CastIron_Griddle", uv_rect=uvS["griddle_iron"], rot_euler=(aw_tilt, 0, 0))
    # Front scalloped valence flap (strictly separated in Y from roof front edge)
    mb.add_box((0.0, -D / 2 - 1.06, 2.035), (4.58, 0.016, 0.105), "Mat_Umbrella_Canopy", uv_rect=uvA["shop_awning"])

    # -------------------------------------------------------------------------
    # E. MAIN GLASS DISPLAY COUNTER ("玻璃柜台" — EXACT TOP HEIGHT Z = 0.950m!)
    #    ZERO coplanar overlaps between posts, rails, cabinet & glass!
    # -------------------------------------------------------------------------
    cx_c, cy_c = 0.25, -0.89
    cw_c, cd_c = 1.94, 0.58
    # Recessed dark kickplate (z = 0.05..0.12)
    mb.add_box((cx_c, cy_c, 0.085), (cw_c - 0.06, cd_c - 0.06, 0.07), "Mat_Rubber_Dark")
    # Lower cabinet base (z = 0.12..0.52) with 3-panel aluminum front mullion trims (zero blurry stretched look!)
    mb.add_box((cx_c, cy_c, 0.32), (cw_c, cd_c, 0.40), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"],
               face_mats={"-Y": "Mat_Wood_Cardboard"}, face_uvs={"-Y": uvA["wood_trim"]})
    if not lod:
        # 4 vertical aluminum trim battens on front lower wood face (offset 6mm proud of front face)
        for mx in (cx_c - cw_c / 2 + 0.02, cx_c - cw_c / 6, cx_c + cw_c / 6, cx_c + cw_c / 2 - 0.02):
            mb.add_box((mx, cy_c - cd_c / 2 - 0.008, 0.32), (0.028, 0.014, 0.39), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        mb.add_box((cx_c, cy_c - cd_c / 2 - 0.008, 0.515), (cw_c, 0.016, 0.026), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        mb.add_box((cx_c, cy_c - cd_c / 2 - 0.008, 0.132), (cw_c, 0.016, 0.024), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])

    # Aluminum showcase corner posts (z = 0.52..0.922, strictly BELOW top perimeter rail!)
    post_xs = [cx_c - cw_c / 2 + 0.016, cx_c, cx_c + cw_c / 2 - 0.016]
    post_ys = [cy_c - cd_c / 2 + 0.016, cy_c + cd_c / 2 - 0.016]
    for px in post_xs:
        for py in post_ys:
            mb.add_box((px, py, 0.721), (0.030, 0.030, 0.402), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Top aluminum perimeter frame (z = 0.922..0.946; side rails strictly between front/back rails!)
    for py in post_ys:
        mb.add_box((cx_c, py, 0.934), (cw_c, 0.032, 0.024), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    for px in (post_xs[0], post_xs[-1]):
        mb.add_box((px, cy_c, 0.934), (0.032, cd_c - 0.068, 0.024), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Top glass panel sitting cleanly ON top rail (z = 0.946..0.950 -> EXACT TOP Z = 0.950m!)
    mb.add_box((cx_c, cy_c, 0.948), (cw_c - 0.02, cd_c - 0.02, 0.004), "Mat_Glass_Clear")
    # Front & side glass panels strictly inside posts + interior middle glass shelf (z = 0.72)
    mb.add_box((cx_c, cy_c - cd_c / 2 + 0.012, 0.721), (cw_c - 0.07, 0.008, 0.39), "Mat_Glass_Clear")
    mb.add_box((cx_c - cw_c / 2 + 0.012, cy_c, 0.721), (0.008, cd_c - 0.07, 0.39), "Mat_Glass_Clear")
    mb.add_box((cx_c + cw_c / 2 - 0.012, cy_c, 0.721), (0.008, cd_c - 0.07, 0.39), "Mat_Glass_Clear")
    mb.add_box((cx_c, cy_c, 0.715), (cw_c - 0.08, cd_c - 0.08, 0.010), "Mat_Glass_Clear")

    if not lod:
        # Varied authentic merchandise inside glass counter (NOT identical uniform cubes!)
        snack_keys = [f"snack_{i}" for i in range(8)]
        # Bottom shelf (z = 0.52): flat stacked exercise books, tilted puffed snack packs, small candy tubs
        for i in range(8):
            sx = cx_c - 0.76 + i * 0.215
            sk = snack_keys[i % 8]
            if i in (0, 1):
                # Flat stacked notebooks
                mb.add_box((sx, cy_c - 0.06, 0.545), (0.16, 0.22, 0.048), "Mat_Signage_Print", uv_rect=uvS["snack_7"], rot_euler=(0, 0, 0.08 * i))
                mb.add_box((sx + 0.01, cy_c - 0.05, 0.593), (0.15, 0.21, 0.046), "Mat_Signage_Print", uv_rect=uvS["snack_7"], rot_euler=(0, 0, -0.06))
            elif i in (3, 6):
                # Cylindrical instant noodle cup
                mb.add_cyl((sx, cy_c - 0.05, 0.521), (sx, cy_c - 0.05, 0.655), 0.048, 0.058, 10, "Mat_Signage_Print", uvS[sk])
            else:
                # Thin tilted foil snack packet
                mb.add_box((sx, cy_c - 0.06, 0.595), (0.13, 0.055, 0.145), "Mat_Signage_Print", uv_rect=uvS[sk],
                           rot_euler=(-0.18, 0, (i % 3 - 1) * 0.12))
        # Middle glass shelf (z = 0.72): small candy boxes, spicy strips, lollipop jar, foil packs
        for i in range(9):
            sx = cx_c - 0.78 + i * 0.195
            sk = snack_keys[(i + 3) % 8]
            if i in (2, 5, 7):
                mb.add_cyl((sx, cy_c - 0.04, 0.721), (sx, cy_c - 0.04, 0.855), 0.044, 0.044, 10, "Mat_Signage_Print", uvS[sk])
            else:
                h_it = 0.09 + (i % 3) * 0.032
                mb.add_box((sx, cy_c - 0.05, 0.722 + h_it / 2), (0.125, 0.07 + (i % 2) * 0.05, h_it),
                           "Mat_Signage_Print", uv_rect=uvS[sk], rot_euler=(0, 0, ((i + 1) % 3 - 1) * 0.14))

        # Countertop props sitting flush at z = 0.950m:
        mb.add_box((cx_c + 0.66, cy_c - 0.12, 0.958), (0.13, 0.07, 0.016), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
        mb.add_box((cx_c + 0.66, cy_c - 0.12, 1.046), (0.125, 0.012, 0.165), "Mat_Plastic_Colorful",
                   uv_rect=uvS["plastic_cream"], rot_euler=(-0.18, 0, -0.15),
                   face_mats={"-Y": "Mat_Signage_Print"}, face_uvs={"-Y": uvS["qr_sign"]})
        mb.add_box((cx_c + 0.34, cy_c - 0.10, 0.962), (0.19, 0.14, 0.024), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_red"])
        mb.add_cyl((cx_c - 0.70, cy_c + 0.06, 0.951), (cx_c - 0.70, cy_c + 0.06, 1.16), 0.075, 0.075, 12, "Mat_Glass_Clear")
        mb.add_cyl((cx_c - 0.70, cy_c + 0.06, 0.965), (cx_c - 0.70, cy_c + 0.06, 1.11), 0.062, 0.062, 10, "Mat_Signage_Print", uvS["snack_6"])
        mb.add_cyl((cx_c - 0.70, cy_c + 0.06, 1.161), (cx_c - 0.70, cy_c + 0.06, 1.19), 0.078, 0.076, 12, "Mat_Plastic_Colorful", uvS["plastic_red"])
        mb.add_cyl((cx_c - 0.45, cy_c + 0.12, 0.951), (cx_c - 0.45, cy_c + 0.12, 1.055), 0.042, 0.045, 10, "Mat_Plastic_Colorful", uvS["plastic_blue"])
        for pi, (dx, dy, ang) in enumerate([(-0.01, 0.01, 0.18), (0.01, -0.01, -0.15), (0.0, 0.015, 0.08)]):
            mb.add_cyl((cx_c - 0.45 + dx, cy_c + 0.12 + dy, 0.98), (cx_c - 0.45 + dx + 0.02 * ang, cy_c + 0.12 + dy + 0.01, 1.13),
                       0.005, 0.005, 6, "Mat_Plastic_Colorful", uvS[["plastic_red", "plastic_yellow", "plastic_green"][pi]])

    # -------------------------------------------------------------------------
    # F. ICE-CREAM CHEST FREEZER ("冰淇淋卧柜") — ZERO coplanar overlaps!
    # -------------------------------------------------------------------------
    fx, fy = -1.31, -1.06
    fw, fd = 1.02, 0.64
    mb.add_box((fx, fy, 0.05 + 0.28), (fw, fd, 0.56), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"],
               face_mats={"-Y": "Mat_Signage_Print"}, face_uvs={"-Y": uvS["freezer_decal"]})
    # Upper rim walls strictly inset 2mm from lower body so no coplanar overlap!
    rim_t = 0.062
    mb.add_box((fx, fy - fd / 2 + rim_t / 2 + 0.002, 0.72), (fw - 0.004, rim_t, 0.22), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_blue"])
    mb.add_box((fx, fy + fd / 2 - rim_t / 2 - 0.002, 0.74), (fw - 0.004, rim_t, 0.26), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_blue"])
    mb.add_box((fx - fw / 2 + rim_t / 2 + 0.002, fy, 0.73), (rim_t, fd - 2 * rim_t - 0.008, 0.24), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_blue"])
    mb.add_box((fx + fw / 2 - rim_t / 2 - 0.002, fy, 0.73), (rim_t, fd - 2 * rim_t - 0.008, 0.24), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_blue"])
    mb.add_box((fx, fy + fd / 2 - 0.085, 0.79), (fw - 0.18, 0.025, 0.045), "Mat_Emit_FridgeLight")
    mb.add_box((fx - 0.22, fy, 0.835), (0.45, fd - 0.09, 0.012), "Mat_Glass_Clear", rot_euler=(0.06, 0, 0))
    mb.add_box((fx + 0.22, fy, 0.852), (0.45, fd - 0.09, 0.012), "Mat_Glass_Clear", rot_euler=(0.06, 0, 0))
    if not lod:
        for ix in range(4):
            for iy in range(2):
                px = fx - 0.32 + ix * 0.21
                py = fy - 0.11 + iy * 0.22
                sk = "snack_4" if (ix + iy) % 2 == 0 else "snack_5"
                mb.add_box((px, py, 0.67), (0.17, 0.16, 0.11), "Mat_Signage_Print", uv_rect=uvS[sk],
                           rot_euler=(0.08 * (iy - 0.5), 0, (ix % 3 - 1) * 0.12))

    # -------------------------------------------------------------------------
    # G. UPRIGHT BEVERAGE FRIDGE ("立式饮料冰柜") — ZERO coplanar overlaps + louver grille!
    # -------------------------------------------------------------------------
    rx, ry = 1.66, -0.82
    rw, rd = 0.68, 0.64
    # Bottom compressor base (z = 0.05..0.37)
    mb.add_box((rx, ry, 0.21), (rw, rd, 0.32), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
    if not lod:
        # Classic dark metal louver compressor grille on front bottom of fridge!
        mb.add_box((rx, ry - rd / 2 - 0.008, 0.20), (rw - 0.10, 0.014, 0.21), "Mat_Rubber_Dark")
        for lv in range(5):
            mb.add_box((rx, ry - rd / 2 - 0.016, 0.12 + lv * 0.04), (rw - 0.14, 0.008, 0.012), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Back, Left, Right insulated side walls strictly non-overlapping!
    wall_mid_z = 0.37 + 1.32 / 2
    mb.add_box((rx, ry + rd / 2 - 0.04, wall_mid_z), (rw - 0.164, 0.08, 1.32), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
    mb.add_box((rx - rw / 2 + 0.04, ry, wall_mid_z), (0.08, rd - 0.004, 1.32), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
    mb.add_box((rx + rw / 2 - 0.04, ry, wall_mid_z), (0.08, rd - 0.004, 1.32), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
    # Top backlit header lightbox (z = 1.69..1.97) with glowing front strip
    mb.add_box((rx, ry, 1.83), (rw, rd, 0.28), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_blue"],
               face_mats={"-Y": "Mat_Emit_FridgeLight"})
    # Interior glowing back light panel (`Mat_Emit_FridgeLight`)
    mb.add_box((rx, ry + rd / 2 - 0.095, 1.03), (rw - 0.18, 0.018, 1.24), "Mat_Emit_FridgeLight")
    # Glass door frame (strictly non-overlapping front rails!)
    fy_door = ry - rd / 2 + 0.022
    mb.add_box((rx - rw / 2 + 0.032, fy_door, 1.03), (0.048, 0.036, 1.22), "Mat_Rubber_Dark")
    mb.add_box((rx + rw / 2 - 0.032, fy_door, 1.03), (0.048, 0.036, 1.22), "Mat_Rubber_Dark")
    mb.add_box((rx, fy_door, 0.396), (rw - 0.02, 0.036, 0.048), "Mat_Rubber_Dark")
    mb.add_box((rx, fy_door, 1.664), (rw - 0.02, 0.036, 0.048), "Mat_Rubber_Dark")
    mb.add_box((rx, fy_door, 1.03), (rw - 0.12, 0.010, 1.21), "Mat_Glass_Clear")
    mb.add_box((rx - rw / 2 + 0.042, fy_door - 0.036, 1.06), (0.024, 0.036, 0.36), "Mat_Rubber_Dark")

    # 4 shelves stocked with mixed bottles & short soda cans
    drink_keys = ["drink_green", "drink_orange", "drink_water", "drink_milk"]
    for s_idx, sz in enumerate([0.42, 0.72, 1.02, 1.32]):
        mb.add_box((rx, ry + 0.02, sz), (rw - 0.18, rd - 0.18, 0.014), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        if not lod:
            dk = drink_keys[s_idx % 4]
            for bx_i in range(5):
                bx = rx - 0.21 + bx_i * 0.105
                for by_i in range(2):
                    by = ry - 0.12 + by_i * 0.15
                    if s_idx == 3:
                        # Short stubby soda cans on top shelf!
                        mb.add_cyl((bx, by, sz + 0.008), (bx, by, sz + 0.135), 0.032, 0.032, 8, "Mat_Signage_Print", uvS[dk])
                        mb.add_cyl((bx, by, sz + 0.136), (bx, by, sz + 0.145), 0.029, 0.029, 8, "Mat_Stainless_Cart", uvA["stainless"])
                    else:
                        mb.add_cyl((bx, by, sz + 0.008), (bx, by, sz + 0.182), 0.030, 0.028, 8, "Mat_Signage_Print", uvS[dk])
                        mb.add_cyl((bx, by, sz + 0.183), (bx, by, sz + 0.224), 0.024, 0.013, 8, "Mat_Glass_Clear")
                        mb.add_cyl((bx, by, sz + 0.225), (bx, by, sz + 0.242), 0.014, 0.014, 6, "Mat_Plastic_Colorful",
                                   uvS[["plastic_green", "plastic_yellow", "plastic_blue", "plastic_red"][s_idx % 4]])

    # -------------------------------------------------------------------------
    # H. BACK WALL SNACK SHELVING UNITS ("零食货架") — LIVED-IN VARIED STOCK!
    # -------------------------------------------------------------------------
    for r_idx, rack_x in enumerate((-1.05, 0.75)):
        ry_s = 1.48
        rw_s, rd_s, rh_s = 1.65, 0.44, 2.15
        for ux in (rack_x - rw_s / 2 + 0.02, rack_x + rw_s / 2 - 0.02):
            for uy in (ry_s - rd_s / 2 + 0.02, ry_s + rd_s / 2 - 0.02):
                mb.add_box((ux, uy, 0.05 + rh_s / 2), (0.034, 0.034, rh_s), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        for t_idx, tz in enumerate([0.22, 0.64, 1.06, 1.48, 1.90]):
            mb.add_box((rack_x, ry_s, tz), (rw_s - 0.075, rd_s - 0.01, 0.024), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
            if not lod:
                # Mix silhouettes per tier: big drink bottles, noodle tubs, tilted puffed chip bags, flat stacks, cardboard bulk!
                if t_idx == 4:
                    # Top shelf: bulky stacked cardboard cartons & big chip bags
                    mb.add_box((rack_x - 0.42, ry_s, tz + 0.19), (0.48, 0.36, 0.34), "Mat_Signage_Print", uv_rect=uvS["cardboard"], rot_euler=(0, 0, 0.06))
                    mb.add_box((rack_x + 0.18, ry_s - 0.02, tz + 0.16), (0.42, 0.34, 0.28), "Mat_Signage_Print", uv_rect=uvS["cardboard"], rot_euler=(0, 0, -0.09))
                    for bi in range(2):
                        mb.add_box((rack_x + 0.56 + bi * 0.14, ry_s - 0.04, tz + 0.15), (0.11, 0.08, 0.26),
                                   "Mat_Signage_Print", uv_rect=uvS["snack_2"], rot_euler=(-0.14, 0.08 * bi, 0.12))
                elif t_idx == 0:
                    # Bottom shelf: large family drink jugs & bulk boxes
                    for bi in range(4):
                        bx = rack_x - 0.58 + bi * 0.22
                        mb.add_cyl((bx, ry_s - 0.04, tz + 0.013), (bx, ry_s - 0.04, tz + 0.29), 0.055, 0.052, 8,
                                   "Mat_Signage_Print", uvS[drink_keys[(bi + r_idx) % 4]])
                        mb.add_cyl((bx, ry_s - 0.04, tz + 0.291), (bx, ry_s - 0.04, tz + 0.34), 0.036, 0.018, 8, "Mat_Glass_Clear")
                    mb.add_box((rack_x + 0.44, ry_s, tz + 0.16), (0.44, 0.34, 0.29), "Mat_Signage_Print", uv_rect=uvS["cardboard"], rot_euler=(0, 0, -0.05))
                elif (t_idx + r_idx) % 2 == 0:
                    # Cylindrical instant noodle buckets + slender tilted puffed snack packets!
                    for ii in range(7):
                        ix = rack_x - 0.66 + ii * 0.22 + ((ii + t_idx) % 3 - 1) * 0.018
                        sk = f"snack_{(ii + t_idx * 2 + r_idx) % 8}"
                        if ii in (1, 2, 5):
                            mb.add_cyl((ix, ry_s - 0.04, tz + 0.013), (ix, ry_s - 0.04, tz + 0.175), 0.056, 0.068, 10, "Mat_Signage_Print", uvS[sk])
                            if ii == 2:
                                # Stacked second noodle cup on top!
                                mb.add_cyl((ix + 0.008, ry_s - 0.035, tz + 0.176), (ix + 0.008, ry_s - 0.035, tz + 0.335), 0.056, 0.068, 10, "Mat_Signage_Print", uvS["snack_0"])
                        else:
                            # Thin leaned foil snack bag
                            mb.add_box((ix, ry_s - 0.03, tz + 0.145), (0.145, 0.065, 0.25),
                                       "Mat_Signage_Print", uv_rect=uvS[sk],
                                       rot_euler=(-0.16, ((ii % 3) - 1) * 0.08, ((ii + t_idx) % 5 - 2) * 0.09))
                else:
                    # Mixed horizontal stacked biscuit boxes, upright slim bags & candy jars
                    for ii in range(6):
                        ix = rack_x - 0.64 + ii * 0.255 + ((ii + t_idx) % 2) * 0.015
                        sk = f"snack_{(ii * 3 + t_idx + r_idx) % 8}"
                        if ii in (0, 3):
                            # Double horizontal stack
                            mb.add_box((ix, ry_s - 0.02, tz + 0.065), (0.20, 0.22, 0.10), "Mat_Signage_Print", uv_rect=uvS[sk], rot_euler=(0, 0, 0.05))
                            mb.add_box((ix - 0.01, ry_s - 0.02, tz + 0.168), (0.19, 0.21, 0.10), "Mat_Signage_Print", uv_rect=uvS[f"snack_{(ii + 1) % 8}"], rot_euler=(0, 0, -0.07))
                        elif ii == 4:
                            # Tall candy jar
                            mb.add_cyl((ix, ry_s - 0.04, tz + 0.013), (ix, ry_s - 0.04, tz + 0.25), 0.065, 0.065, 10, "Mat_Glass_Clear")
                            mb.add_cyl((ix, ry_s - 0.04, tz + 0.025), (ix, ry_s - 0.04, tz + 0.21), 0.052, 0.052, 8, "Mat_Signage_Print", uvS["snack_6"])
                        else:
                            h_it = 0.21 + (ii % 2) * 0.06
                            mb.add_box((ix, ry_s - 0.05, tz + 0.013 + h_it / 2), (0.14, 0.09, h_it),
                                       "Mat_Signage_Print", uv_rect=uvS[sk],
                                       rot_euler=(-0.08, 0, ((ii + t_idx) % 5 - 2) * 0.08))
            else:
                mb.add_box((rack_x, ry_s - 0.03, tz + 0.14), (rw_s - 0.14, rd_s - 0.12, 0.24),
                           "Mat_Signage_Print", uv_rect=uvS[f"snack_{t_idx % 8}"])

    # Cardboard stock boxes stacked on inner right floor behind fridge
    mb.add_box((1.95, 1.35, 0.05 + 0.22), (0.46, 0.40, 0.44), "Mat_Signage_Print", uv_rect=uvS["cardboard"], rot_euler=(0, 0, 0.08))
    mb.add_box((1.93, 1.33, 0.05 + 0.442 + 0.18), (0.42, 0.36, 0.36), "Mat_Signage_Print", uv_rect=uvS["cardboard"], rot_euler=(0, 0, -0.11))

    # -------------------------------------------------------------------------
    # I. HANGING SNACK STRIPS ("墙上挂的成串小零食")
    # -------------------------------------------------------------------------
    if not lod:
        # 3 vertical strips on left interior wall (x = -2.24) + 2 strips hanging near front left/right opening!
        wall_strips = [
            (-2.22, -0.45, 2.08, 0.0),
            (-2.22, 0.05, 2.06, 0.0),
            (-2.22, 0.55, 2.08, 0.0),
        ]
        for s_i, (sx, sy, sz_top, _) in enumerate(wall_strips):
            mb.add_box((sx, sy, sz_top - 0.44), (0.015, 0.025, 0.92), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
            for k in range(5):
                pz = sz_top - 0.10 - k * 0.175
                mb.add_box((sx + 0.032, sy, pz), (0.040, 0.13, 0.145), "Mat_Signage_Print",
                           uv_rect=uvS[f"snack_{(s_i * 3 + k) % 8}"], rot_euler=(0, 0.08, (k % 2 - 0.5) * 0.12))
        # 2 prominent hanging snack strips right inside the front entrance eaves (x = -1.72 & +1.18)
        for s_i, (sx, sy) in enumerate([(-1.72, -1.78), (1.16, -1.78)]):
            mb.add_box((sx, sy, 1.76), (0.022, 0.014, 0.98), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
            for k in range(5):
                pz = 2.15 - k * 0.18
                mb.add_box((sx, sy - 0.025, pz), (0.14, 0.038, 0.15), "Mat_Signage_Print",
                           uv_rect=uvS[f"snack_{(s_i * 2 + k + 1) % 8}"], rot_euler=(0.06, 0, (k % 3 - 1) * 0.14))

    # -------------------------------------------------------------------------
    # J. HANDWRITTEN PRICE BOARD ("手写价目牌") on front left pier facing -Y
    # -------------------------------------------------------------------------
    mb.add_box((-2.19, -D / 2 - 0.025, 1.48), (0.54, 0.026, 0.66), "Mat_Plastic_Colorful",
               uv_rect=uvS["plastic_blue"],
               face_mats={"-Y": "Mat_Signage_Print"},
               face_uvs={"-Y": uvS["shop_price"]})

    # -------------------------------------------------------------------------
    # K. PLASTIC STOOLS & LOW TABLE ("塑料凳、矮桌") — left front apron, clear of center path!
    # -------------------------------------------------------------------------
    def add_plastic_stool(sx, sy, sz, color_key, rot_z=0.0):
        if lod:
            mb.add_box((sx, sy, sz + 0.22), (0.31, 0.31, 0.44), "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
            return
        # Classic Guangdong square-ish tapered plastic stool with 4 flared legs + center hole seat
        mb.add_box((sx, sy, sz + 0.425), (0.29, 0.29, 0.030), "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
        # Center recessed finger-hole visual accent
        mb.add_box((sx, sy, sz + 0.436), (0.045, 0.045, 0.012), "Mat_Rubber_Dark", rot_euler=(0, 0, rot_z))
        cr, sr = math.cos(rot_z), math.sin(rot_z)
        for lx in (-0.115, 0.115):
            for ly in (-0.115, 0.115):
                top_p = (sx + lx * cr - ly * sr, sy + lx * sr + ly * cr, sz + 0.415)
                bot_p = (sx + lx * 1.24 * cr - ly * 1.24 * sr, sy + lx * 1.24 * sr + ly * 1.24 * cr, sz + 0.002)
                mb.add_cyl(bot_p, top_p, 0.018, 0.024, 8, "Mat_Plastic_Colorful", uvS[color_key])
        # Staggered horizontal stretcher bars (zero coplanar overlap!)
        mb.add_box((sx, sy, sz + 0.13), (0.25, 0.018, 0.020), "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
        mb.add_box((sx, sy, sz + 0.155), (0.018, 0.25, 0.020), "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))

    # Low folding/plastic square table on front-left (x = -1.92, y = -2.42, height 0.50m)
    tx, ty = -1.92, -2.42
    mb.add_box((tx, ty, 0.485), (0.56, 0.56, 0.030), "Mat_Wood_Cardboard", uv_rect=uvA["wood_trim"], rot_euler=(0, 0, 0.05))
    if not lod:
        for lx in (-0.23, 0.23):
            for ly in (-0.23, 0.23):
                mb.add_cyl((tx + lx, ty + ly, 0.001), (tx + lx * 0.92, ty + ly * 0.92, 0.475), 0.016, 0.016, 8, "Mat_Stainless_Cart", uvA["stainless"])
        # Casual lived-in props on low table: a half-drunk drink bottle & small tissue pack!
        mb.add_cyl((tx + 0.12, ty - 0.08, 0.501), (tx + 0.12, ty - 0.08, 0.64), 0.028, 0.026, 8, "Mat_Signage_Print", uvS["drink_green"])
        mb.add_cyl((tx + 0.12, ty - 0.08, 0.641), (tx + 0.12, ty - 0.08, 0.68), 0.020, 0.012, 8, "Mat_Glass_Clear")
        mb.add_box((tx - 0.10, ty + 0.06, 0.530), (0.14, 0.095, 0.056), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_blue"], rot_euler=(0, 0, 0.28))
    else:
        for lx in (-0.22, 0.22):
            for ly in (-0.22, 0.22):
                mb.add_box((tx + lx, ty + ly, 0.235), (0.03, 0.03, 0.47), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # 2 stools tucked casually around low table + 2 stacked stools resting cleanly outside left pier
    add_plastic_stool(-1.38, -2.52, 0.0, "plastic_red", rot_z=0.35)
    add_plastic_stool(-2.48, -2.62, 0.0, "plastic_blue", rot_z=-0.22)
    add_plastic_stool(-2.48, -2.18, 0.0, "plastic_red", rot_z=0.10)
    if not lod:
        add_plastic_stool(-2.48, -2.18, 0.08, "plastic_red", rot_z=0.16)  # nested stack of 2 stools!

    # -------------------------------------------------------------------------
    # L. SLATTED OPEN-LATTICE EMPTY BOTTLE CRATES ("一箱箱空瓶") — real visible bottles!
    # -------------------------------------------------------------------------
    def add_bottle_crate(bx, by, bz, color_key, rot_z=0.0, with_bottles=True):
        cw, cd, ch = 0.42, 0.32, 0.28
        if lod:
            mb.add_box((bx, by, bz + ch / 2), (cw, cd, ch), "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
            return
        cr, sr = math.cos(rot_z), math.sin(rot_z)

        def loc_off(ox, oy, oz):
            return (bx + ox * cr - oy * sr, by + ox * sr + oy * cr, bz + oz)

        # Solid floor tray (z = 0..0.035)
        mb.add_box(loc_off(0, 0, 0.0175), (cw, cd, 0.035), "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
        # 4 corner posts (z = 0.035..ch)
        pw = 0.036
        for sx_c in (-cw / 2 + pw / 2, cw / 2 - pw / 2):
            for sy_c in (-cd / 2 + pw / 2, cd / 2 - pw / 2):
                mb.add_box(loc_off(sx_c, sy_c, 0.035 + (ch - 0.035) / 2), (pw, pw, ch - 0.035),
                           "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
        # Open horizontal lattice rails (lower rim + mid slat + top rim -> real see-through gaps!)
        for rz_s, rh_s in [(0.075, 0.034), (0.165, 0.030), (ch - 0.022, 0.040)]:
            mb.add_box(loc_off(0, -cd / 2 + 0.012, rz_s), (cw - 2 * pw - 0.004, 0.022, rh_s),
                       "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
            mb.add_box(loc_off(0, cd / 2 - 0.012, rz_s), (cw - 2 * pw - 0.004, 0.022, rh_s),
                       "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
            mb.add_box(loc_off(-cw / 2 + 0.012, 0, rz_s), (0.022, cd - 2 * pw - 0.004, rh_s),
                       "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))
            mb.add_box(loc_off(cw / 2 - 0.012, 0, rz_s), (0.022, cd - 2 * pw - 0.004, rh_s),
                       "Mat_Plastic_Colorful", uv_rect=uvS[color_key], rot_euler=(0, 0, rot_z))

        if with_bottles:
            for ix in range(4):
                for iy in range(3):
                    ox = -0.135 + ix * 0.090
                    oy = -0.090 + iy * 0.090
                    bp = loc_off(ox, oy, 0.036)
                    tp_mid = loc_off(ox, oy, 0.21)
                    tp_top = loc_off(ox, oy, 0.305)
                    bmat = "Mat_Glass_Clear" if (ix + iy) % 2 == 0 else "Mat_Plastic_Colorful"
                    buv = uvS["plastic_green"]
                    mb.add_cyl(bp, tp_mid, 0.028, 0.026, 7, bmat, buv)
                    mb.add_cyl(tp_mid, tp_top, 0.025, 0.012, 7, bmat, buv)

    add_bottle_crate(2.14, -2.34, 0.0, "plastic_red", rot_z=0.06, with_bottles=False)
    add_bottle_crate(2.15, -2.33, 0.282, "plastic_blue", rot_z=-0.04, with_bottles=True)
    add_bottle_crate(1.66, -2.38, 0.0, "plastic_red", rot_z=-0.12, with_bottles=True)

    # -------------------------------------------------------------------------
    # M. PEDESTAL ELECTRIC FAN ("电风扇") — clearly visible behind left end of counter!
    # -------------------------------------------------------------------------
    if not lod:
        fan_x, fan_y = -1.55, 0.28
        # Weighted round base
        mb.add_cyl((fan_x, fan_y, 0.05), (fan_x, fan_y, 0.10), 0.19, 0.15, 12, "Mat_Plastic_Colorful", uvS["plastic_cream"])
        # Vertical chrome pole
        mb.add_cyl((fan_x, fan_y, 0.10), (fan_x, fan_y, 1.24), 0.018, 0.016, 8, "Mat_Stainless_Cart", uvA["stainless"])
        # Motor housing facing -Y (angled slightly toward counter!)
        mb.add_cyl((fan_x, fan_y + 0.08, 1.26), (fan_x + 0.04, fan_y - 0.09, 1.26), 0.065, 0.055, 10, "Mat_Plastic_Colorful", uvS["plastic_cream"])
        # Protective circular wire rim (12-segment octagon ring built from short cylinders)
        f_cx, f_cy, f_cz = fan_x + 0.06, fan_y - 0.11, 1.26
        f_rad = 0.21
        for i in range(12):
            a0 = 2.0 * math.pi * i / 12
            a1 = 2.0 * math.pi * (i + 1) / 12
            p0 = (f_cx + f_rad * math.cos(a0), f_cy, f_cz + f_rad * math.sin(a0))
            p1 = (f_cx + f_rad * math.cos(a1), f_cy, f_cz + f_rad * math.sin(a1))
            mb.add_cyl(p0, p1, 0.008, 0.008, 6, "Mat_Stainless_Cart", uvA["stainless"])
            if i % 3 == 0:
                mb.add_cyl((f_cx, f_cy - 0.03, f_cz), p0, 0.005, 0.005, 5, "Mat_Stainless_Cart", uvA["stainless"])
        # Center hub + 3 iconic blue plastic fan blades!
        mb.add_cyl((f_cx, f_cy + 0.01, f_cz), (f_cx, f_cy - 0.045, f_cz), 0.042, 0.032, 10, "Mat_Plastic_Colorful", uvS["plastic_blue"])
        for bi in range(3):
            ang = bi * 2.0 * math.pi / 3.0 + 0.4
            bx = f_cx + 0.10 * math.cos(ang)
            bz = f_cz + 0.10 * math.sin(ang)
            mb.add_box((bx, f_cy - 0.01, bz), (0.14, 0.012, 0.075), "Mat_Plastic_Colorful",
                       uv_rect=uvS["plastic_blue"], rot_euler=(0.25, -ang, 0.0))

    # -------------------------------------------------------------------------
    # N. FLUORESCENT LIGHT TUBES ("灯管" — separately emissive Mat_Emit_ShopTube!)
    # -------------------------------------------------------------------------
    def add_fluorescent_fixture(lx, ly, lz, length=1.22):
        if lod:
            mb.add_box((lx, ly, lz), (length, 0.04, 0.04), "Mat_Emit_ShopTube")
            return
        # White sheet-metal ballast batten + end sockets
        mb.add_box((lx, ly, lz + 0.032), (length + 0.04, 0.075, 0.036), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
        for ex in (-length / 2, length / 2):
            mb.add_box((lx + ex, ly, lz + 0.004), (0.025, 0.045, 0.045), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
        # Glowing glass T8 tube (`Mat_Emit_ShopTube`)
        mb.add_cyl((lx - length / 2 + 0.015, ly, lz), (lx + length / 2 - 0.015, ly, lz),
                   0.016, 0.016, 10, "Mat_Emit_ShopTube")

    # 2 interior ceiling tubes (clearly visible from outside!) + 1 exterior under-awning tube
    add_fluorescent_fixture(-0.95, -0.35, 3.05, length=1.25)
    add_fluorescent_fixture(0.95, -0.35, 3.05, length=1.25)
    add_fluorescent_fixture(0.0, 0.85, 3.05, length=1.25)
    add_fluorescent_fixture(0.0, -D / 2 - 0.28, 2.28, length=1.20)

    obj_name = "Shop_CornerStore_LOD" if lod else "Shop_CornerStore"
    return mb.finalize(obj_name, collection, location=location)


# =============================================================================
# 6. PANCAKE STALL CART BUILDER ("香酥手抓饼" Stainless Street Pushcart)
# =============================================================================

def build_pancake_cart(mats: dict, collection, location=(7.5, 0.0, 0.0), lod=False):
    mb = MeshBuilder(mats)
    uvA = {k: px_to_uv(v) for k, v in UV_ARCH.items()}
    uvS = {k: px_to_uv(v) for k, v in UV_SIGN.items()}

    # Cart body dimensions: X = 1.46m, Y = 0.72m, Deck Z = 0.92m (Griddle top Z = 0.960m!)
    # Origin = grounded center (0, 0, 0), front customer side faces -Y!
    CW, CD = 1.46, 0.72
    Z_BOT = 0.165
    Z_DECK = 0.920

    # -------------------------------------------------------------------------
    # A. 4 CASTER WHEELS (bottom tangent at EXACTLY z = 0.000m!)
    # -------------------------------------------------------------------------
    wheel_r = 0.072
    wheel_w = 0.036
    for wx in (-CW / 2 + 0.12, CW / 2 - 0.12):
        for wy in (-CD / 2 + 0.10, CD / 2 - 0.10):
            if lod:
                mb.add_box((wx, wy, wheel_r), (wheel_r * 2, wheel_w, wheel_r * 2), "Mat_Rubber_Dark")
                mb.add_box((wx, wy, (wheel_r + Z_BOT) / 2 + 0.01), (0.06, 0.055, Z_BOT - wheel_r + 0.01),
                           "Mat_CastIron_Griddle", uv_rect=uvS["griddle_iron"])
            else:
                # 16-sided tire hits z=0.0000m exact at bottom vertex!
                mb.add_cyl((wx, wy - wheel_w / 2, wheel_r), (wx, wy + wheel_w / 2, wheel_r),
                           wheel_r, wheel_r, 16, "Mat_Rubber_Dark")
                mb.add_cyl((wx, wy - wheel_w / 2 - 0.006, wheel_r), (wx, wy + wheel_w / 2 + 0.006, wheel_r),
                           0.032, 0.032, 8, "Mat_Stainless_Cart", uvA["stainless"])
                mb.add_box((wx, wy, (wheel_r + Z_BOT) / 2 + 0.01), (0.065, 0.058, Z_BOT - wheel_r + 0.01),
                           "Mat_CastIron_Griddle", uv_rect=uvS["griddle_iron"])

    # -------------------------------------------------------------------------
    # B. STAINLESS STEEL CART CABINET, LOWER SHELF, DECK & PUSH HANDLE
    # -------------------------------------------------------------------------
    # Bottom structural tray (z = Z_BOT .. Z_BOT + 0.035)
    mb.add_box((0.0, 0.0, Z_BOT + 0.0175), (CW, CD, 0.035), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Front (-Y), Left (-X), Right (+X) stainless panels — strictly non-overlapping corners!
    panel_h = Z_DECK - Z_BOT - 0.072
    panel_zc = Z_BOT + 0.036 + panel_h / 2
    mb.add_box((0.0, -CD / 2 + 0.018, panel_zc), (CW - 0.004, 0.034, panel_h), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    mb.add_box((-CW / 2 + 0.018, 0.018, panel_zc), (0.034, CD - 0.040, panel_h), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    mb.add_box((CW / 2 - 0.018, 0.018, panel_zc), (0.034, CD - 0.040, panel_h), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Internal vertical partition & middle storage shelf (strictly inset inside panels!)
    mb.add_box((-0.18, 0.02, panel_zc), (0.022, CD - 0.09, panel_h - 0.01), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    mb.add_box((0.26, 0.02, 0.54), (0.84, CD - 0.09, 0.022), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Worktable stainless top deck (top at EXACT Z_DECK = 0.920m, slightly overhanging)
    mb.add_box((0.0, 0.0, Z_DECK - 0.018), (CW + 0.04, CD + 0.04, 0.036), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    if not lod:
        # Left front gas-bay ventilation louver slots & welded corner bumper guards
        mb.add_box((-0.47, -CD / 2 - 0.006, 0.42), (0.28, 0.010, 0.20), "Mat_Rubber_Dark")
        for lv in range(4):
            mb.add_box((-0.47, -CD / 2 - 0.012, 0.35 + lv * 0.045), (0.25, 0.008, 0.014), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        # Small hanging red plastic trash/carry bag on push handle end for authentic street-food life!
        mb.add_box((CW / 2 + 0.14, 0.18, 0.72), (0.08, 0.18, 0.24), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_red"], rot_euler=(0.08, 0.06, 0.15))

    # Side push handle bar on +X end (tubular stainless U-handle)
    if not lod:
        for hy in (-0.22, 0.22):
            mb.add_cyl((CW / 2, hy, 0.88), (CW / 2 + 0.14, hy, 0.92), 0.014, 0.014, 8, "Mat_Stainless_Cart", uvA["stainless"])
        mb.add_cyl((CW / 2 + 0.14, -0.24, 0.92), (CW / 2 + 0.14, 0.24, 0.92), 0.015, 0.015, 8, "Mat_Stainless_Cart", uvA["stainless"])
    else:
        mb.add_box((CW / 2 + 0.12, 0.0, 0.91), (0.03, 0.46, 0.03), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])

    # -------------------------------------------------------------------------
    # C. FRONT PRICE BOARD ("手抓饼价目表") ON CART FRONT FASCIA (clean gap from gas knob & vent!)
    # -------------------------------------------------------------------------
    mb.add_box((0.18, -CD / 2 - 0.014, 0.50), (0.82, 0.022, 0.48), "Mat_Plastic_Colorful",
               uv_rect=uvS["plastic_red"],
               face_mats={"-Y": "Mat_Signage_Print"},
               face_uvs={"-Y": uvS["cart_price"]})

    # -------------------------------------------------------------------------
    # D. ROUND FLAT CAST-IRON GRIDDLE ("圆形平底铁板" — top at Z = 0.960m!)
    # -------------------------------------------------------------------------
    gx, gy = -0.32, -0.02
    g_rad = 0.232
    if lod:
        mb.add_cyl((gx, gy, Z_DECK), (gx, gy, 0.960), g_rad, g_rad, 10, "Mat_CastIron_Griddle", uvS["griddle_iron"])
    else:
        # Stainless circular burner shroud sitting on deck (z = 0.920..0.946)
        mb.add_cyl((gx, gy, Z_DECK), (gx, gy, 0.948), g_rad - 0.012, g_rad - 0.008, 22,
                   "Mat_Stainless_Cart", uvA["stainless"])
        # Cast-iron flat round griddle plate (z = 0.946..0.960)
        mb.add_organic_disc((gx, gy, 0.946), g_rad, g_rad, 0.014, 0.015, 24,
                            "Mat_CastIron_Griddle", uvS["griddle_iron"], wobble=0.0, seed=10)
        # Subtle raised perimeter lip around griddle (16 segments) + front gas control knob on cart apron!
        for i in range(16):
            a0 = 2.0 * math.pi * i / 16
            a1 = 2.0 * math.pi * (i + 1) / 16
            p0 = (gx + (g_rad - 0.005) * math.cos(a0), gy + (g_rad - 0.005) * math.sin(a0), 0.963)
            p1 = (gx + (g_rad - 0.005) * math.cos(a1), gy + (g_rad - 0.005) * math.sin(a1), 0.963)
            mb.add_cyl(p0, p1, 0.006, 0.006, 6, "Mat_CastIron_Griddle", uvS["griddle_iron"])
        # Front gas burner control dial cleanly positioned left of price board above gas-bay louver!
        mb.add_box((-0.47, -CD / 2 - 0.015, 0.72), (0.14, 0.025, 0.08), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        mb.add_cyl((-0.47, -CD / 2 - 0.025, 0.72), (-0.47, -CD / 2 - 0.055, 0.72), 0.024, 0.020, 10, "Mat_Plastic_Colorful", uvS["plastic_red"])

    # -------------------------------------------------------------------------
    # E. LPG GAS CYLINDER ("煤气罐") + REGULATOR + RUBBER HOSE
    # -------------------------------------------------------------------------
    tx, ty = -0.45, 0.04
    t_z0 = Z_BOT + 0.035
    if lod:
        mb.add_cyl((tx, ty, t_z0), (tx, ty, t_z0 + 0.56), 0.155, 0.155, 8, "Mat_Plastic_Colorful", uvS["gas_steel"])
    else:
        gas_prof = [
            (0.115, 0.00),
            (0.120, 0.04),
            (0.155, 0.06),
            (0.160, 0.12),
            (0.160, 0.40),
            (0.140, 0.47),
            (0.085, 0.51),
            (0.032, 0.525),
            (0.032, 0.565),
            (0.0, 0.57),
        ]
        mb.add_lathe((tx, ty, t_z0), gas_prof, 16, "Mat_Plastic_Colorful", uvS["gas_steel"])
        mb.add_cyl((tx, ty, t_z0 + 0.51), (tx, ty, t_z0 + 0.58), 0.082, 0.082, 12, "Mat_Plastic_Colorful", uvS["gas_steel"])
        mb.add_cyl((tx, ty, t_z0 + 0.57), (tx + 0.06, ty, t_z0 + 0.59), 0.026, 0.026, 8, "Mat_Stainless_Cart", uvA["stainless"])
        hose_pts = [
            (tx + 0.06, ty, t_z0 + 0.59),
            (tx + 0.13, ty + 0.06, t_z0 + 0.61),
            (tx + 0.18, ty + 0.04, t_z0 + 0.66),
            (gx, gy, Z_DECK - 0.03),
        ]
        for h0, h1 in zip(hose_pts[:-1], hose_pts[1:]):
            mb.add_cyl(h0, h1, 0.010, 0.010, 7, "Mat_Rubber_Dark")

    # -------------------------------------------------------------------------
    # F. GLASS WIND SHIELD / SNEEZE GUARD ("玻璃挡板", z = 0.92..1.32m)
    # -------------------------------------------------------------------------
    sh_h = 0.40
    sh_zc = Z_DECK + sh_h / 2
    # Front glass panel (along -Y edge) + left & right partial side return panels (strictly between corner poles!)
    mb.add_box((0.0, -CD / 2 + 0.015, sh_zc), (CW - 0.08, 0.010, sh_h - 0.02), "Mat_Glass_Clear")
    mb.add_box((-CW / 2 + 0.015, -0.04, sh_zc), (0.010, CD - 0.22, sh_h - 0.02), "Mat_Glass_Clear")
    mb.add_box((CW / 2 - 0.015, -0.04, sh_zc), (0.010, CD - 0.22, sh_h - 0.02), "Mat_Glass_Clear")
    # Stainless glass top rail & side clamp posts
    mb.add_box((0.0, -CD / 2 + 0.015, Z_DECK + sh_h), (CW + 0.02, 0.024, 0.022), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    mb.add_box((-CW / 2 + 0.015, -0.06, Z_DECK + sh_h), (0.024, CD - 0.14, 0.022), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    mb.add_box((CW / 2 - 0.015, -0.06, Z_DECK + sh_h), (0.024, CD - 0.14, 0.022), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])

    # -------------------------------------------------------------------------
    # G. RED-YELLOW STRIPED CANOPY ("红黄小棚") + UPPER BANNER ("香酥手抓饼") + HANGING LAMP
    #    Eaves at z = 2.04m (>= 1.75m Milk Frog!), peak at z = 2.38m
    # -------------------------------------------------------------------------
    Z_EAVE = 2.06
    Z_PEAK = 2.38
    # 4 sturdy corner steel uprights bolted directly onto cart corners (z = Z_DECK..Z_EAVE)
    for px in (-CW / 2 + 0.025, CW / 2 - 0.025):
        for py in (-CD / 2 + 0.025, CD / 2 - 0.025):
            if lod:
                mb.add_box((px, py, (Z_DECK + Z_EAVE) / 2), (0.032, 0.032, Z_EAVE - Z_DECK), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
            else:
                mb.add_cyl((px, py, Z_DECK), (px, py, Z_EAVE + 0.02), 0.016, 0.016, 8, "Mat_Stainless_Cart", uvA["stainless"])
    if not lod:
        # Perimeter eave steel frame & central ridge beam
        mb.add_cyl((-CW / 2 + 0.025, -CD / 2 + 0.025, Z_EAVE), (CW / 2 - 0.025, -CD / 2 + 0.025, Z_EAVE), 0.014, 0.014, 6, "Mat_Stainless_Cart", uvA["stainless"])
        mb.add_cyl((-CW / 2 + 0.025, CD / 2 - 0.025, Z_EAVE), (CW / 2 - 0.025, CD / 2 - 0.025, Z_EAVE), 0.014, 0.014, 6, "Mat_Stainless_Cart", uvA["stainless"])
        mb.add_cyl((-CW / 2 + 0.025, 0.0, Z_PEAK - 0.02), (CW / 2 - 0.025, 0.0, Z_PEAK - 0.02), 0.015, 0.015, 6, "Mat_Stainless_Cart", uvA["stainless"])
        for px in (-CW / 2 + 0.025, CW / 2 - 0.025):
            mb.add_cyl((px, -CD / 2 + 0.025, Z_EAVE), (px, 0.0, Z_PEAK - 0.02), 0.013, 0.013, 6, "Mat_Stainless_Cart", uvA["stainless"])
            mb.add_cyl((px, CD / 2 - 0.025, Z_EAVE), (px, 0.0, Z_PEAK - 0.02), 0.013, 0.013, 6, "Mat_Stainless_Cart", uvA["stainless"])

    # Pitched red-yellow striped canopy roof (front slope + back slope overhanging cart nicely: 1.88m x 1.32m)
    can_w = 1.88
    slope_len = 0.76
    pitch = math.atan2(Z_PEAK - Z_EAVE, 0.66)
    mb.add_box((0.0, -0.33, (Z_EAVE + Z_PEAK) / 2), (can_w, slope_len, 0.024), "Mat_Umbrella_Canopy",
               uv_rect=uvA["cart_canopy"], rot_euler=(pitch, 0.0, 0.0))
    mb.add_box((0.0, 0.33, (Z_EAVE + Z_PEAK) / 2), (can_w, slope_len, 0.024), "Mat_Umbrella_Canopy",
               uv_rect=uvA["cart_canopy"], rot_euler=(-pitch, 0.0, 0.0))
    # Canopy front/back/side valence drapes (strictly non-overlapping corners, z = 1.97..2.06)
    mb.add_box((0.0, -0.66, Z_EAVE - 0.045), (can_w, 0.016, 0.105), "Mat_Umbrella_Canopy", uv_rect=uvA["cart_canopy"])
    mb.add_box((0.0, 0.66, Z_EAVE - 0.045), (can_w, 0.016, 0.105), "Mat_Umbrella_Canopy", uv_rect=uvA["cart_canopy"])
    mb.add_box((-can_w / 2, 0.0, Z_EAVE - 0.045), (0.016, 1.30, 0.105), "Mat_Umbrella_Canopy", uv_rect=uvA["cart_canopy"])
    mb.add_box((can_w / 2, 0.0, Z_EAVE - 0.045), (0.016, 1.30, 0.105), "Mat_Umbrella_Canopy", uv_rect=uvA["cart_canopy"])

    # Front header signboard banner ("香酥手抓饼") mounted cleanly AT the front canopy eave (100% unobstructed!)
    mb.add_box((0.0, -0.686, 1.98), (1.72, 0.032, 0.38), "Mat_Plastic_Colorful",
               uv_rect=uvS["plastic_red"],
               face_mats={"-Y": "Mat_Signage_Print", "+Y": "Mat_Signage_Print"},
               face_uvs={"-Y": uvS["cart_banner"], "+Y": uvS["cart_banner"]})

    # Hanging warm street-food lamp ("一盏挂灯") centered over griddle!
    lx, ly = -0.22, -0.02
    if lod:
        mb.add_box((lx, ly, 2.08), (0.016, 0.016, 0.56), "Mat_Rubber_Dark")
        mb.add_cyl((lx, ly, 1.71), (lx, ly, 1.81), 0.11, 0.03, 6, "Mat_Plastic_Colorful", uvS["plastic_green"])
        mb.add_box((lx, ly, 1.69), (0.06, 0.06, 0.07), "Mat_Emit_CartLamp")
    else:
        mb.add_cyl((lx, ly, Z_PEAK - 0.02), (lx, ly, 1.80), 0.007, 0.007, 6, "Mat_Rubber_Dark")
        shade_prof = [
            (0.115, 0.00),
            (0.115, 0.012),
            (0.055, 0.075),
            (0.024, 0.095),
            (0.024, 0.13),
            (0.0, 0.135),
        ]
        mb.add_lathe((lx, ly, 1.71), shade_prof, 14, "Mat_Plastic_Colorful", uvS["plastic_green"])
        bulb_prof = [
            (0.0, 0.00),
            (0.024, 0.012),
            (0.034, 0.035),
            (0.030, 0.062),
            (0.016, 0.085),
            (0.0, 0.09),
        ]
        mb.add_lathe((lx, ly, 1.655), bulb_prof, 12, "Mat_Emit_CartLamp")

    # -------------------------------------------------------------------------
    # H. TABLETOP FIXED PROPS (Dough Box, Egg Tray, 3 Sauce Bottles, Oil Pot, Bag Rack)
    # -------------------------------------------------------------------------
    if not lod:
        # 1. Dough Box ("面饼盒") at right-rear (x=+0.50, y=+0.14, z=Z_DECK)
        dbx, dby = 0.50, 0.14
        mb.add_box((dbx, dby, Z_DECK + 0.008), (0.28, 0.26, 0.016), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
        # Semi-clear plastic box walls + slightly ajar lid
        mb.add_box((dbx, dby - 0.125, Z_DECK + 0.06), (0.28, 0.010, 0.105), "Mat_Glass_Clear")
        mb.add_box((dbx, dby + 0.125, Z_DECK + 0.06), (0.28, 0.010, 0.105), "Mat_Glass_Clear")
        mb.add_box((dbx - 0.135, dby, Z_DECK + 0.06), (0.010, 0.24, 0.105), "Mat_Glass_Clear")
        mb.add_box((dbx + 0.135, dby, Z_DECK + 0.06), (0.010, 0.24, 0.105), "Mat_Glass_Clear")
        # 4 stacked pale raw dough discs visible inside box
        for k in range(4):
            mb.add_organic_disc((dbx, dby, Z_DECK + 0.018 + k * 0.015), 0.105, 0.105, 0.010, 0.011, 12,
                                "Mat_Food_Pancake", uvS["dough_raw"], wobble=0.03, seed=50 + k)
        mb.add_box((dbx + 0.02, dby + 0.03, Z_DECK + 0.118), (0.29, 0.27, 0.012), "Mat_Glass_Clear", rot_euler=(0, 0, 0.14))

        # 2. Egg Tray ("鸡蛋托") at right-front (x=+0.52, y=-0.16, z=Z_DECK)
        etx, ety = 0.52, -0.16
        mb.add_box((etx, ety, Z_DECK + 0.014), (0.22, 0.16, 0.028), "Mat_Signage_Print", uv_rect=uvS["cardboard"])
        egg_prof = [(0.0, 0.0), (0.016, 0.008), (0.022, 0.024), (0.019, 0.042), (0.011, 0.054), (0.0, 0.058)]
        for ex_i in range(3):
            for ey_i in range(2):
                if ex_i == 2 and ey_i == 1:
                    continue  # 1 empty slot where standalone Item_Egg_Whole was picked up!
                mb.add_lathe((etx - 0.065 + ex_i * 0.065, ety - 0.038 + ey_i * 0.076, Z_DECK + 0.016),
                             egg_prof, 10, "Mat_Food_Pancake", uvS["egg_shell"])

        # 3. 3 Sauce Squeeze Bottles ("酱料瓶") + small stainless caddy + oil jar (x=+0.17, y=+0.20)
        scx, scy = 0.17, 0.20
        mb.add_box((scx, scy, Z_DECK + 0.022), (0.25, 0.11, 0.044), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        sauce_specs = [
            (-0.08, "sauce_brown", "plastic_yellow"),  # 甜面酱
            (0.00,  "sauce_red",   "plastic_red"),     # 番茄酱
            (0.08,  "plastic_yellow", "plastic_red"),  # 香辣/沙拉酱
        ]
        bottle_prof = [(0.0, 0.0), (0.028, 0.004), (0.029, 0.135), (0.022, 0.155), (0.016, 0.165), (0.0, 0.168)]
        nozzle_prof = [(0.0, 0.0), (0.017, 0.002), (0.015, 0.020), (0.004, 0.050), (0.0, 0.052)]
        for dx, body_k, cap_k in sauce_specs:
            mb.add_lathe((scx + dx, scy, Z_DECK + 0.032), bottle_prof, 10, "Mat_Plastic_Colorful", uvS[body_k])
            mb.add_lathe((scx + dx, scy, Z_DECK + 0.196), nozzle_prof, 8, "Mat_Plastic_Colorful", uvS[cap_k])
        # Small stainless oil pot right next to caddy
        mb.add_cyl((0.01, 0.22, Z_DECK), (0.01, 0.22, Z_DECK + 0.09), 0.048, 0.052, 12, "Mat_Stainless_Cart", uvA["stainless"])
        mb.add_cyl((0.01, 0.22, Z_DECK + 0.06), (0.01, 0.22, Z_DECK + 0.082), 0.044, 0.044, 10, "Mat_Plastic_Colorful", uvS["plastic_yellow"])

        # 4. Bag Holder Rack ("装袋架") at center-right front (x=+0.22, y=-0.20, z=Z_DECK)
        brx, bry = 0.22, -0.20
        mb.add_box((brx, bry, Z_DECK + 0.008), (0.18, 0.10, 0.016), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        mb.add_box((brx, bry + 0.042, Z_DECK + 0.10), (0.17, 0.012, 0.18), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        mb.add_box((brx - 0.084, bry, Z_DECK + 0.075), (0.010, 0.09, 0.13), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        mb.add_box((brx + 0.084, bry, Z_DECK + 0.075), (0.010, 0.09, 0.13), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
        # Stack of spare paper bags standing neatly in rack
        mb.add_box((brx, bry + 0.01, Z_DECK + 0.098), (0.145, 0.032, 0.162), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])

        # Spare cardboard carton & oil jug sitting on lower right shelf (z = 0.55)
        mb.add_box((0.40, 0.04, 0.552 + 0.13), (0.34, 0.28, 0.26), "Mat_Signage_Print", uv_rect=uvS["cardboard"], rot_euler=(0, 0, 0.08))
        mb.add_cyl((0.06, 0.04, 0.552), (0.06, 0.04, 0.80), 0.072, 0.068, 10, "Mat_Plastic_Colorful", uvS["plastic_yellow"])
        mb.add_cyl((0.06, 0.04, 0.80), (0.06, 0.04, 0.84), 0.022, 0.022, 8, "Mat_Plastic_Colorful", uvS["plastic_red"])
    else:
        # LOD simplified tabletop silhouettes
        mb.add_box((0.50, 0.14, Z_DECK + 0.06), (0.28, 0.26, 0.12), "Mat_Plastic_Colorful", uv_rect=uvS["plastic_cream"])
        mb.add_box((0.52, -0.16, Z_DECK + 0.03), (0.22, 0.16, 0.06), "Mat_Signage_Print", uv_rect=uvS["cardboard"])
        mb.add_box((0.17, 0.20, Z_DECK + 0.10), (0.25, 0.11, 0.20), "Mat_Plastic_Colorful", uv_rect=uvS["sauce_red"])
        mb.add_box((0.22, -0.20, Z_DECK + 0.09), (0.17, 0.08, 0.18), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])

    obj_name = "Cart_PancakeStall_LOD" if lod else "Cart_PancakeStall"
    return mb.finalize(obj_name, collection, location=location)


# =============================================================================
# 7. 10 STANDALONE INTERACTIVE MINIGAME ITEMS (Each <= 400 tris, gameplay pivot!)
# =============================================================================

def build_minigame_items(mats: dict, collection, cart_loc=(7.5, 0.0, 0.0)) -> dict:
    """
    Creates the 10 required standalone interactive objects:
      1. Item_Dough_Raw        (生面饼)       - pivot: bottom-center (0,0,0)
      2. Item_Dough_HalfCooked (半熟饼)       - pivot: bottom-center (0,0,0)
      3. Item_Pancake_Cooked   (熟饼)         - pivot: bottom-center (0,0,0)
      4. Item_Pancake_Bagged   (折好装袋的饼) - pivot: bottom-center (0,0,0)
      5. Item_Egg_Whole        (鸡蛋)         - pivot: bottom-center (0,0,0)
      6. Item_Egg_Fried        (摊开的蛋)     - pivot: bottom-center (0,0,0)
      7. Item_Ham_Sausage      (火腿肠)       - pivot: bottom-center (0,0,0)
      8. Item_Spatula          (铲子)         - pivot: handle grip center (blade extends along -Y)
      9. Item_Sauce_Brush      (酱刷)         - pivot: handle grip center (bristles extend along -Y)
     10. Item_Paper_Bag        (纸袋)         - pivot: bottom-center (0,0,0)

    Positioned naturally in-use on the pancake cart's griddle & worktable!
    """
    uvA = {k: px_to_uv(v) for k, v in UV_ARCH.items()}
    uvS = {k: px_to_uv(v) for k, v in UV_SIGN.items()}
    cx, cy, cz = cart_loc
    Z_DECK = cz + 0.920
    Z_GRIDDLE = cz + 0.961
    gx, gy = cx - 0.32, cy - 0.02

    items = {}

    # 1. Item_Dough_Raw (生面饼) — placed next to dough box ready to drop on griddle
    mb = MeshBuilder(mats)
    mb.add_organic_disc((0.0, 0.0, 0.0), 0.112, 0.110, 0.007, 0.009, 20,
                        "Mat_Food_Pancake", uvS["dough_raw"], wobble=0.04, ripple_z=0.001, seed=101)
    items["Item_Dough_Raw"] = mb.finalize("Item_Dough_Raw", collection, location=(cx + 0.25, cy + 0.01, Z_DECK))

    # 2. Item_Dough_HalfCooked (半熟饼) — sizzling right on the griddle!
    mb = MeshBuilder(mats)
    mb.add_organic_disc((0.0, 0.0, 0.0), 0.116, 0.115, 0.009, 0.015, 22,
                        "Mat_Food_Pancake", uvS["dough_half"], wobble=0.06, ripple_z=0.003, seed=102)
    items["Item_Dough_HalfCooked"] = mb.finalize("Item_Dough_HalfCooked", collection, location=(gx - 0.04, gy + 0.02, Z_GRIDDLE))

    # 3. Item_Pancake_Cooked (熟饼) — crispy golden flaky pancake resting cleanly clear of griddle rim!
    mb = MeshBuilder(mats)
    mb.add_organic_disc((0.0, 0.0, 0.0), 0.116, 0.112, 0.011, 0.019, 22,
                        "Mat_Food_Pancake", uvS["pancake_cooked"], wobble=0.08, ripple_z=0.005, seed=103)
    items["Item_Pancake_Cooked"] = mb.finalize("Item_Pancake_Cooked", collection, location=(cx + 0.05, cy - 0.18, Z_DECK))

    # 4. Item_Pancake_Bagged (折好装袋的饼) — folded crispy pancake + egg + sausage peeking out of printed bag!
    mb = MeshBuilder(mats)
    # Printed paper bag pouch body (z = 0.00..0.145)
    mb.add_box((0.0, 0.0, 0.072), (0.145, 0.034, 0.144), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])
    # Folded golden crispy pancake peeking out the top opening (z = 0.12..0.182)
    mb.add_box((0.0, 0.0, 0.154), (0.132, 0.028, 0.056), "Mat_Food_Pancake", uv_rect=uvS["pancake_cooked"], rot_euler=(0.05, 0.04, 0.0))
    # Peeking cooked egg edge & ham sausage tip inside the fold!
    mb.add_box((-0.022, -0.003, 0.172), (0.068, 0.014, 0.030), "Mat_Food_Pancake", uv_rect=uvS["egg_fried"], rot_euler=(0.08, -0.10, 0.0))
    mb.add_cyl((0.026, 0.002, 0.148), (0.042, 0.002, 0.192), 0.011, 0.010, 10, "Mat_Food_Pancake", uvS["ham_sausage"])
    items["Item_Pancake_Bagged"] = mb.finalize("Item_Pancake_Bagged", collection, location=(cx + 0.36, cy - 0.24, Z_DECK))

    # 5. Item_Egg_Whole (鸡蛋) — sitting right beside the egg tray
    mb = MeshBuilder(mats)
    egg_prof = [
        (0.0, 0.000),
        (0.014, 0.006),
        (0.021, 0.018),
        (0.022, 0.030),
        (0.019, 0.043),
        (0.012, 0.053),
        (0.005, 0.057),
        (0.0, 0.059),
    ]
    mb.add_lathe((0.0, 0.0, 0.0), egg_prof, 14, "Mat_Food_Pancake", uvS["egg_shell"])
    items["Item_Egg_Whole"] = mb.finalize("Item_Egg_Whole", collection, location=(cx + 0.37, cy - 0.08, Z_DECK))

    # 6. Item_Egg_Fried (摊开的蛋) — sizzling right on top of the half-cooked pancake / griddle!
    mb = MeshBuilder(mats)
    mb.add_organic_disc((0.0, 0.0, 0.0), 0.068, 0.058, 0.004, 0.006, 20,
                        "Mat_Food_Pancake", uvS["egg_fried"], wobble=0.14, ripple_z=0.001, seed=106,
                        yolk_dome=(0.10, -0.08, 0.36, 0.012))
    items["Item_Egg_Fried"] = mb.finalize("Item_Egg_Fried", collection, location=(gx + 0.10, gy - 0.08, Z_GRIDDLE))

    # 7. Item_Ham_Sausage (火腿肠) — scored grilled sausage sizzling beside egg on griddle!
    mb = MeshBuilder(mats)
    # Build along Z via lathe, then rotate 90 deg around Y so it lies horizontally along X with bottom at z = 0!
    r_s = 0.0125
    saus_prof = [
        (0.0, -0.072),
        (0.008, -0.068),
        (r_s, -0.058),
        (r_s, -0.028),
        (r_s * 0.96, 0.000),
        (r_s, 0.028),
        (r_s, 0.058),
        (0.008, 0.068),
        (0.0, 0.072),
    ]
    mb.add_lathe((0.0, 0.0, r_s), saus_prof, 14, "Mat_Food_Pancake", uvS["ham_sausage"], rot_euler=(math.pi / 2, math.pi / 2, 0.0))
    items["Item_Ham_Sausage"] = mb.finalize("Item_Ham_Sausage", collection, location=(gx + 0.08, gy + 0.10, Z_GRIDDLE))
    items["Item_Ham_Sausage"].rotation_euler = (0.0, 0.0, 0.35)

    # 8. Item_Spatula (铲子) — Pivot at HANDLE GRIP CENTER (0,0,0), wide steel blade extends along -Y!
    mb = MeshBuilder(mats)
    # Wooden riveted handle centered around (0, 0, 0): y in [-0.055, +0.065]
    mb.add_box((0.0, 0.005, 0.0), (0.026, 0.120, 0.018), "Mat_Wood_Cardboard", uv_rect=uvA["wood_trim"])
    # Stainless tang & rivets
    mb.add_box((0.0, -0.070, -0.004), (0.018, 0.036, 0.005), "Mat_Stainless_Cart", uv_rect=uvA["stainless"], rot_euler=(0.24, 0, 0))
    # Angled cranked neck down to flat griddle-scraping blade
    mb.add_box((0.0, -0.105, -0.016), (0.024, 0.044, 0.004), "Mat_Stainless_Cart", uv_rect=uvA["stainless"], rot_euler=(0.35, 0, 0))
    # Wide flat beveled stainless pancake turner blade (y in [-0.225, -0.122], z = -0.024)
    mb.add_box((0.0, -0.174, -0.024), (0.096, 0.106, 0.003), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Tapered front scraping lip
    mb.add_box((0.0, -0.230, -0.0245), (0.094, 0.012, 0.0018), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    items["Item_Spatula"] = mb.finalize("Item_Spatula", collection, location=(cx - 0.59, cy + 0.10, Z_DECK + 0.026))
    items["Item_Spatula"].rotation_euler = (0.0, 0.0, -0.35)

    # 9. Item_Sauce_Brush (酱刷) — Pivot at HANDLE GRIP CENTER (0,0,0), sauce-stained bristles extend along -Y!
    mb = MeshBuilder(mats)
    # Flat tapered wooden brush handle (y in [-0.04, +0.085])
    mb.add_box((0.0, 0.022, 0.0), (0.024, 0.125, 0.011), "Mat_Wood_Cardboard", uv_rect=uvA["wood_trim"])
    # Widened shoulder + stainless crimp ferrule (y in [-0.072, -0.040])
    mb.add_box((0.0, -0.056, 0.0), (0.044, 0.034, 0.012), "Mat_Stainless_Cart", uv_rect=uvA["stainless"])
    # Flared sauce-stained bristle tuft (y in [-0.128, -0.072])
    mb.add_box((0.0, -0.098, 0.0), (0.046, 0.054, 0.010), "Mat_Food_Pancake", uv_rect=uvS["brush_bristle"])
    mb.add_box((0.0, -0.130, 0.0), (0.044, 0.016, 0.006), "Mat_Food_Pancake", uv_rect=uvS["sauce_brown"])
    items["Item_Sauce_Brush"] = mb.finalize("Item_Sauce_Brush", collection, location=(cx - 0.04, cy + 0.12, Z_DECK + 0.008))
    items["Item_Sauce_Brush"].rotation_euler = (0.0, 0.0, 0.60)

    # 10. Item_Paper_Bag (纸袋) — Empty open-top printed paper bag (strictly solid manifold walls!)
    mb = MeshBuilder(mats)
    bw, bd, bh, bt = 0.145, 0.026, 0.162, 0.0025
    # Bottom fold + 4 thin closed walls creating real hollow open-top sleeve
    mb.add_box((0.0, 0.0, bt / 2), (bw, bd, bt), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])
    mb.add_box((0.0, -bd / 2 + bt / 2, bh / 2), (bw, bt, bh), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])
    mb.add_box((0.0, bd / 2 - bt / 2, bh / 2), (bw, bt, bh), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])
    mb.add_box((-bw / 2 + bt / 2, 0.0, bh / 2), (bt, bd - 2 * bt, bh), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])
    mb.add_box((bw / 2 - bt / 2, 0.0, bh / 2), (bt, bd - 2 * bt, bh), "Mat_Signage_Print", uv_rect=uvS["paper_bag"])
    items["Item_Paper_Bag"] = mb.finalize("Item_Paper_Bag", collection, location=(cx + 0.22, cy - 0.08, Z_DECK))
    items["Item_Paper_Bag"].rotation_euler = (0.0, 0.0, -0.22)

    return items


# =============================================================================
# 8. CYCLES RENDERING (7 REQUIRED 1600x900 SHOTS: DAY, NIGHT, CLOSEUPS, LINEUP)
# =============================================================================

def setup_cycles(samples=32):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 6
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"


def set_world_day():
    scene = bpy.context.scene
    scene.view_settings.exposure = -0.35
    world = bpy.data.worlds.get("World_Day") or bpy.data.worlds.new("World_Day")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_elevation = math.radians(34.0)
    sky.sun_rotation = math.radians(215.0)  # sunlight coming from front-left onto -Y facade!
    sky.air_density = 1.0
    sky.aerosol_density = 1.1
    sky.ozone_density = 1.0
    bg.inputs["Strength"].default_value = 0.082
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_world_night():
    scene = bpy.context.scene
    scene.view_settings.exposure = 0.35
    world = bpy.data.worlds.get("World_Night") or bpy.data.worlds.new("World_Night")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.016, 0.024, 0.048, 1.0)  # deep Guangdong dusk/night blue
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def set_emission(mats, shop_tube, fridge_light, cart_lamp):
    for name, val in [
        ("Mat_Emit_ShopTube", shop_tube),
        ("Mat_Emit_FridgeLight", fridge_light),
        ("Mat_Emit_CartLamp", cart_lamp),
    ]:
        bsdf = mats[name].node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Emission Strength"].default_value = val


def make_camera(name, loc, target, lens=38.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.03
    cd.clip_end = 200.0
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return co


def make_light(name, ltype, loc, energy, color, size=0.5, rot=(0, 0, 0), size_y=None):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.shape = "RECTANGLE" if size_y else "SQUARE"
        ld.size = size
        if size_y:
            ld.size_y = size_y
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = rot
    return lo


def add_env_box(name, loc, size, color, roughness=0.88):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    m = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(loc)
    mat = bpy.data.materials.new(name + "_Mat")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    o.data.materials.append(mat)
    return o


def render_to(cam, path):
    bpy.context.scene.camera = cam
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {path}")


def add_env_textured_box(name, loc, size, mat, uv_rect):
    mb = MeshBuilder({"M": mat})
    mb.add_box((0, 0, 0), size, "M", uv_rect=uv_rect)
    return mb.finalize(name, bpy.context.scene.collection, location=loc)


def render_all_views(mats, shop_obj, cart_obj, items_dict, lod_objs):
    # Hide LODs during hero renders
    for lo in lod_objs:
        lo.hide_render = True

    setup_cycles(samples=30)
    uvA = {k: px_to_uv(v) for k, v in UV_ARCH.items()}

    # Build realistic weathered Guangdong county street backdrop (render-only temporary objects!)
    temp_objs = []
    # Weathered concrete sidewalk tiles (z = -0.10..0.000) with subtle paving seams
    temp_objs.append(add_env_textured_box("Temp_Sidewalk", (3.8, -0.4, -0.05), (44.0, 9.2, 0.10), mats["Mat_Arch_Exterior"], uvA["concrete"]))
    # Concrete curbstone along street edge (y = -5.1) + dark worn asphalt Haixin Road + faded curb line
    temp_objs.append(add_env_box("Temp_Curb", (3.8, -5.10, -0.055), (44.0, 0.24, 0.13), (0.38, 0.36, 0.33), 0.90))
    temp_objs.append(add_env_box("Temp_Road", (3.8, -11.8, -0.12), (48.0, 13.2, 0.10), (0.12, 0.125, 0.132), 0.88))
    temp_objs.append(add_env_box("Temp_RoadLine", (3.8, -5.60, -0.068), (44.0, 0.12, 0.004), (0.68, 0.65, 0.56), 0.85))
    # Subtle adjacent Guangdong county shophouse walls flanking left & behind cart (grounded street feel!)
    temp_objs.append(add_env_textured_box("Temp_NeighborL", (-4.85, 0.25, 2.1), (4.68, 4.3, 4.2), mats["Mat_Arch_Exterior"], uvA["concrete"]))
    temp_objs.append(add_env_textured_box("Temp_NeighborR", (5.10, 2.15, 2.0), (5.18, 0.35, 4.0), mats["Mat_Arch_Exterior"], uvA["ext_tile"]))
    temp_objs.append(add_env_textured_box("Temp_SchoolWall", (9.2, 3.0, 1.45), (12.0, 0.30, 2.9), mats["Mat_Arch_Exterior"], uvA["concrete"]))

    # --- 1. SHOP DAY ---
    setup_cycles(samples=26)
    set_world_day()
    set_emission(mats, shop_tube=1.6, fridge_light=2.2, cart_lamp=0.4)
    day_fill = make_light("Temp_DayShopFill", "AREA", (0.0, 0.0, 2.85), energy=120.0, color=(0.94, 0.97, 1.0), size=2.4, size_y=1.6)
    cam_shop = make_camera("Cam_Shop", loc=(-2.35, -8.85, 1.85), target=(0.05, -0.75, 1.65), lens=32.0)
    render_to(cam_shop, os.path.join(OUT_DIR, "render_shop_day.png"))

    # --- 2. COUNTER CLOSE-UP (Daytime, Milk Frog eye-level ~1.35m!) ---
    cam_counter = make_camera("Cam_Counter", loc=(-0.78, -3.45, 1.38), target=(0.12, -0.55, 1.08), lens=35.0)
    render_to(cam_counter, os.path.join(OUT_DIR, "render_counter_closeup.png"))

    # --- 3. SHOP NIGHT (Balanced tubes + glowing cyan fridge showing drink bottles clearly!) ---
    bpy.data.objects.remove(day_fill, do_unlink=True)
    set_world_night()
    set_emission(mats, shop_tube=18.0, fridge_light=3.0, cart_lamp=24.0)
    night_lights = [
        make_light("NL_ShopInt1", "AREA", (-0.95, -0.30, 2.96), energy=190.0, color=(0.90, 0.95, 1.0), size=1.2, size_y=0.25),
        make_light("NL_ShopInt2", "AREA", (0.95, -0.30, 2.96), energy=190.0, color=(0.90, 0.95, 1.0), size=1.2, size_y=0.25),
        make_light("NL_ShopBack", "AREA", (0.0, 0.85, 2.96), energy=160.0, color=(0.92, 0.96, 1.0), size=1.4, size_y=0.25),
        make_light("NL_ShopExt", "AREA", (0.0, -2.30, 2.22), energy=175.0, color=(0.94, 0.96, 1.0), size=1.4, size_y=0.30),
        make_light("NL_SignBar", "AREA", (0.0, -2.36, 3.30), energy=175.0, color=(1.0, 0.95, 0.84), size=4.2, size_y=0.25, rot=(math.radians(52), 0, 0)),
        # Soft cool cyan top-down fridge interior light so bottles stay crisp & colorful!
        make_light("NL_Fridge", "AREA", (1.66, -0.82, 1.62), energy=26.0, color=(0.68, 0.92, 1.0), size=0.45, size_y=0.40),
        make_light("NL_Freezer", "AREA", (-1.31, -1.06, 0.92), energy=22.0, color=(0.74, 0.94, 1.0), size=0.80, size_y=0.45, rot=(math.radians(180), 0, 0)),
        make_light("NL_Street", "POINT", (-6.0, -7.5, 5.2), energy=900.0, color=(1.0, 0.78, 0.48), size=0.6),
    ]
    bpy.context.scene.cycles.samples = 34
    render_to(cam_shop, os.path.join(OUT_DIR, "render_shop_night.png"))
    for nl in night_lights:
        bpy.data.objects.remove(nl, do_unlink=True)

    # --- 4. CART DAY (Full canopy peak + banner "香酥手抓饼" + price board + 4 wheels clearly framed!) ---
    bpy.context.scene.cycles.samples = 26
    set_world_day()
    set_emission(mats, shop_tube=1.0, fridge_light=2.0, cart_lamp=1.2)
    cx, cy, cz = cart_obj.location
    cam_cart = make_camera("Cam_Cart", loc=(cx - 1.78, cy - 4.18, 1.50), target=(cx + 0.04, cy - 0.04, 1.15), lens=34.0)
    render_to(cam_cart, os.path.join(OUT_DIR, "render_cart_day.png"))

    # --- 5. GRIDDLE CLOSE-UP (Open operator 3/4 view looking right down at sizzling griddle & tools!) ---
    cam_grid = make_camera("Cam_Griddle", loc=(cx - 0.34, cy + 0.84, 1.58), target=(cx + 0.02, cy - 0.04, 0.97), lens=34.0)
    render_to(cam_grid, os.path.join(OUT_DIR, "render_griddle_closeup.png"))

    # --- 6. CART NIGHT (Rich atmospheric warm hanging bulb pool over sizzling griddle & banner!) ---
    set_world_night()
    set_emission(mats, shop_tube=14.0, fridge_light=3.0, cart_lamp=30.0)
    cart_night_lights = [
        make_light("NL_CartBulb", "POINT", (cx - 0.22, cy - 0.02, 1.62), energy=220.0, color=(1.0, 0.76, 0.38), size=0.05),
        # Soft warm street-glow front grazing onto "香酥手抓饼" banner & price board
        make_light("NL_CartFront", "AREA", (cx - 0.15, cy - 1.45, 2.05), energy=75.0, color=(1.0, 0.84, 0.56), size=1.5, size_y=0.6, rot=(math.radians(65), 0, 0)),
        make_light("NL_CartAmb", "POINT", (cx + 4.5, cy - 5.5, 5.2), energy=220.0, color=(0.55, 0.72, 1.0), size=0.8),
    ]
    bpy.context.scene.cycles.samples = 36
    render_to(cam_cart, os.path.join(OUT_DIR, "render_cart_night.png"))
    for nl in cart_night_lights:
        bpy.data.objects.remove(nl, do_unlink=True)

    # --- 7. 10 INGREDIENTS & TOOLS LINEUP (ALL 10 items cleanly inside frame on dark slate contrast board!) ---
    set_world_day()
    bpy.context.scene.view_settings.exposure = -0.25
    bpy.context.scene.cycles.samples = 30
    shop_obj.hide_render = True
    cart_obj.hide_render = True
    for o in temp_objs:
        o.hide_render = True

    board = add_env_box("Temp_LineupBoard", (0.0, 0.0, -0.025), (3.8, 2.0, 0.05), (0.14, 0.145, 0.155), 0.72)
    back_wall = add_env_box("Temp_LineupWall", (0.0, 0.90, 0.65), (4.0, 0.05, 1.5), (0.20, 0.21, 0.22), 0.88)

    order = [
        ("Item_Dough_Raw",        (-0.98, -0.02, 0.000), (0.0, 0.0, 0.0)),
        ("Item_Dough_HalfCooked", (-0.74, -0.02, 0.000), (0.0, 0.0, 0.2)),
        ("Item_Pancake_Cooked",   (-0.50, -0.02, 0.000), (0.0, 0.0, -0.15)),
        ("Item_Pancake_Bagged",   (-0.26, -0.02, 0.000), (0.0, 0.0, 0.06)),
        ("Item_Egg_Whole",        (-0.08, -0.04, 0.000), (0.0, 0.0, 0.0)),
        ("Item_Egg_Fried",        (0.09,  -0.02, 0.000), (0.0, 0.0, 0.0)),
        ("Item_Ham_Sausage",      (0.30,  -0.02, 0.000), (0.0, 0.0, 0.12)),
        ("Item_Spatula",          (0.54,   0.08, 0.026), (0.0, 0.0, 0.0)),
        ("Item_Sauce_Brush",      (0.75,   0.05, 0.008), (0.0, 0.0, 0.0)),
        ("Item_Paper_Bag",        (0.96,  -0.02, 0.000), (0.0, 0.0, -0.08)),
    ]
    saved = {}
    for k, loc, rot in order:
        ob = items_dict[k]
        saved[k] = (ob.location.copy(), ob.rotation_euler.copy())
        ob.location = Vector(loc)
        ob.rotation_euler = Euler(rot, "XYZ")

    cam_lineup = make_camera("Cam_Lineup", loc=(0.0, -2.02, 0.94), target=(0.0, -0.01, 0.05), lens=32.0)
    render_to(cam_lineup, os.path.join(OUT_DIR, "render_ingredients_lineup.png"))

    for k, (loc, rot) in saved.items():
        items_dict[k].location = loc
        items_dict[k].rotation_euler = rot
    bpy.data.objects.remove(board, do_unlink=True)
    bpy.data.objects.remove(back_wall, do_unlink=True)
    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)


# =============================================================================
# 9. MAIN ENTRYPOINT
# =============================================================================

def tri_count(obj) -> int:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    n = len(bm.faces)
    bm.free()
    return n


def main():
    do_render = "--no-render" not in sys.argv
    force_tex = "--regen-tex" in sys.argv

    ensure_textures(force=force_tex)
    clear_scene()
    mats = build_materials()

    scene_col = bpy.context.scene.collection
    col_shop = bpy.data.collections.new("Shop_CornerStore")
    col_cart = bpy.data.collections.new("Cart_PancakeStall")
    col_items = bpy.data.collections.new("Minigame_Items")
    col_lods = bpy.data.collections.new("Far_LODs")
    for c in (col_shop, col_cart, col_items, col_lods):
        scene_col.children.link(c)

    shop_obj = build_shop_corner_store(mats, col_shop, location=(0.0, 0.0, 0.0), lod=False)
    cart_obj = build_pancake_cart(mats, col_cart, location=(7.5, 0.0, 0.0), lod=False)
    items_dict = build_minigame_items(mats, col_items, cart_loc=(7.5, 0.0, 0.0))

    shop_lod = build_shop_corner_store(mats, col_lods, location=(0.0, 12.0, 0.0), lod=True)
    cart_lod = build_pancake_cart(mats, col_lods, location=(7.5, 12.0, 0.0), lod=True)

    print("=== SOUTHGATE TRIANGLE COUNTS ===")
    print(f"  {shop_obj.name:24s}: {tri_count(shop_obj):6d} tris (limit <= 14000)")
    print(f"  {shop_lod.name:24s}: {tri_count(shop_lod):6d} tris (limit <= 2800)")
    cart_tris = tri_count(cart_obj)
    items_sum = sum(tri_count(o) for o in items_dict.values())
    print(f"  {cart_obj.name:24s}: {cart_tris:6d} tris (+ items {items_sum} = {cart_tris + items_sum}, limit <= 7000)")
    print(f"  {cart_lod.name:24s}: {tri_count(cart_lod):6d} tris (limit <= 1400)")
    for k, o in items_dict.items():
        print(f"    {k:22s}: {tri_count(o):6d} tris (limit <= 400)")
    print(f"Total materials: {len(bpy.data.materials)} (limit <= 14)")
    print(f"Total images:    {len(bpy.data.images)} (limit <= 3)")

    # Pack all textures & save clean southgate.blend (ONLY deliverable assets, zero temp studio objects!)
    bpy.ops.file.pack_all()
    blend_path = os.path.join(OUT_DIR, "southgate.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] {blend_path}")

    # Export southgate.glb
    glb_path = os.path.join(OUT_DIR, "southgate.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    print(f"[EXPORTED] {glb_path}")

    if do_render:
        render_all_views(mats, shop_obj, cart_obj, items_dict, [shop_lod, cart_lod])


if __name__ == "__main__":
    main()
