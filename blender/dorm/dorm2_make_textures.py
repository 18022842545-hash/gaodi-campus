"""Generate the 5 procedural textures for dorm_room round 2 (PIL + numpy).

Outputs (in ./dorm2_textures):
  dorm2_signs.png      2048x2048 RGBA  forms, plates, locker red labels, name tags,
                                       paper, black silhouette decals, stickers, handwriting
  dorm2_swatches.png    512x512  RGB   4x4 plain/plastic palette
  dorm2_floor_tile.png 1024x1024 RGB   light-beige polished 2x2 large tiles
  dorm2_wallpaper.png   512x512  RGB   vertical striped wallpaper (tileable)
  dorm2_fabrics.png    2048x2048 RGB   4x2 fabric swatch board (512x1024 each)
Run with system Python:  python dorm2_make_textures.py
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dorm2_textures")
os.makedirs(OUT, exist_ok=True)

FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_KAI = "C:/Windows/Fonts/simkai.ttf"
FONT_SCRIPT_B = "C:/Windows/Fonts/segoescb.ttf"
FONT_ARIAL_B = "C:/Windows/Fonts/arialbd.ttf"

# atlas regions (px, x0,y0,x1,y1) -- keep in sync with dorm2_build.py SIGN_RECTS_PX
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

LOCKER_NOS = ["5127", "5131", "5140", "5146"]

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


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        try:
            return ImageFont.truetype(FONT_BOLD, size)
        except Exception:
            return ImageFont.load_default()


def center_text(d, box, text, fnt, fill):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((x0 + x1 - tw) / 2 - bb[0], (y0 + y1 - th) / 2 - bb[1]), text, font=fnt, fill=fill)


def paper_bg(w, h, base=(242, 236, 220), seed=0):
    rng = np.random.default_rng(seed)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[..., 0], arr[..., 1], arr[..., 2] = base
    arr += rng.normal(0, 3.0, (h, w, 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


# ---------------------------------------------------------------------------
def make_signs():
    W = H = 2048
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # ---------------- Duty roster (0,0)-(512,340) ----------------
    ox, oy = 0, 0
    img.paste(paper_bg(512, 340, (244, 238, 222), 11), (ox, oy))
    d = ImageDraw.Draw(img)
    d.rectangle([ox + 10, oy + 10, ox + 502, oy + 54], fill=(36, 96, 94, 255))
    center_text(d, (ox + 10, oy + 8, ox + 502, oy + 56), "宿舍值日表", font(FONT_BOLD, 30), (250, 246, 232, 255))
    cols = [46, 120, 98, 112, 104]
    x0 = ox + 16
    y = oy + 62
    headers = ["星期", "扫地 / 拖地", "倒垃圾", "擦桌摆物", "检查"]
    rows = [
        ("周一", "1 号床", "5 号床", "3 号床", "值日组长"),
        ("周二", "2 号床", "6 号床", "4 号床", "值日组长"),
        ("周三", "3 号床", "7 号床", "1 号床", "值日组长"),
        ("周四", "4 号床", "8 号床", "2 号床", "值日组长"),
        ("周五", "5 号床", "1 号床", "6 号床", "值日组长"),
        ("周六", "6 号床", "2 号床", "7 号床", "值日组长"),
        ("周日", "7 号床", "3 号床", "8 号床", "值日组长"),
    ]
    f_h = font(FONT_BOLD, 15)
    f_b = font(FONT_KAI, 18)
    hh = 27
    cx = x0
    for c, t in zip(cols, headers):
        d.rectangle([cx, y, cx + c, y + hh], fill=(222, 230, 220, 255), outline=(70, 80, 76, 255), width=1)
        center_text(d, (cx, y, cx + c, y + hh), t, f_h, (30, 45, 45, 255))
        cx += c
    y += hh
    rh = 29
    for ri, row in enumerate(rows):
        cx = x0
        bg = (250, 247, 238, 255) if ri % 2 == 0 else (238, 236, 224, 255)
        for ci, (c, t) in enumerate(zip(cols, row)):
            d.rectangle([cx, y, cx + c, y + rh], fill=bg, outline=(95, 100, 92, 255), width=1)
            f = f_h if ci == 0 else f_b
            fill = (40, 75, 85, 255) if ci == 0 else (55, 48, 40, 255)
            center_text(d, (cx, y, cx + c, y + rh), t, f, fill)
            cx += c
        y += rh
    foot = "每日午检、晚检  ·  垃圾不过夜  ·  桌面保持整洁"
    center_text(d, (ox + 10, oy + 300, ox + 502, oy + 330), foot, font(FONT_REG, 15), (96, 76, 56, 255))
    d.rectangle([ox + 6, oy + 6, ox + 505, oy + 333], outline=(170, 150, 120, 255), width=2)

    # ---------------- Inspection log (512,0)-(1024,340) ----------------
    ox, oy = 512, 0
    img.paste(paper_bg(512, 340, (243, 240, 228), 12), (ox, oy))
    d = ImageDraw.Draw(img)
    d.rectangle([ox + 10, oy + 10, ox + 502, oy + 54], fill=(44, 72, 122, 255))
    center_text(d, (ox + 10, oy + 8, ox + 502, oy + 56), "查寝登记表", font(FONT_BOLD, 30), (250, 247, 235, 255))
    d.text((ox + 18, oy + 58), "宿舍：8 号间   应到 8 人", font=font(FONT_REG, 15), fill=(70, 64, 54, 255))
    d.text((ox + 320, oy + 58), "检查时间：22:30", font=font(FONT_REG, 15), fill=(70, 64, 54, 255))
    cols = [66, 46, 46, 56, 86, 84, 96]
    headers = ["日期", "应到", "实到", "卫生", "纪律", "签字", "备注"]
    x0, y = ox + 16, oy + 82
    f_h = font(FONT_BOLD, 14)
    f_b = font(FONT_KAI, 18)
    hh, rh = 27, 34
    cx = x0
    for c, t in zip(cols, headers):
        d.rectangle([cx, y, cx + c, y + hh], fill=(222, 228, 238, 255), outline=(70, 76, 88, 255), width=1)
        center_text(d, (cx, y, cx + c, y + hh), t, f_h, (32, 42, 58, 255))
        cx += c
    y += hh
    rows = [
        ("周一", "8", "8", "优", "正常", "值班人", "熄灯安静"),
        ("周二", "8", "8", "优", "正常", "值班人", ""),
        ("周三", "8", "7", "良", "晚归 1 人", "值班人", "已登记"),
        ("周四", "8", "8", "优", "正常", "值班人", "门窗关好"),
        ("周五", "8", "", "", "", "", ""),
    ]
    for ri, row in enumerate(rows):
        cx = x0
        bg = (252, 249, 240, 255) if ri % 2 == 0 else (238, 236, 225, 255)
        for ci, (c, t) in enumerate(zip(cols, row)):
            d.rectangle([cx, y, cx + c, y + rh], fill=bg, outline=(100, 102, 96, 255), width=1)
            f = f_h if ci == 0 else f_b
            center_text(d, (cx, y, cx + c, y + rh), t, f, (52, 48, 44, 255))
            cx += c
        y += rh
    foot = "提醒：按时归宿  ·  人走断电  ·  严禁留宿外来人员"
    center_text(d, (ox + 10, oy + 308, ox + 502, oy + 334), foot, font(FONT_REG, 14), (110, 70, 50, 255))
    d.rectangle([ox + 6, oy + 6, ox + 505, oy + 333], outline=(168, 156, 132, 255), width=2)

    # ---------------- Safety notice (0,340)-(512,564) ----------------
    ox, oy = 0, 340
    img.paste(paper_bg(512, 224, (246, 240, 222), 13), (ox, oy))
    d = ImageDraw.Draw(img)
    d.rectangle([ox + 8, oy + 8, ox + 504, oy + 47], fill=(196, 132, 34, 255))
    center_text(d, (ox + 8, oy + 6, ox + 504, oy + 50), "宿舍安全提示", font(FONT_BOLD, 27), (255, 252, 240, 255))
    lines = [
        ("1", "人走断电，严禁使用大功率电器"),
        ("2", "不私拉乱接电线，不卧床吸烟"),
        ("3", "离开宿舍随手关窗、锁门"),
        ("4", "按时归宿，22:30 准时熄灯"),
    ]
    for i, (n, t) in enumerate(lines):
        yy = oy + 62 + i * 36
        d.ellipse([ox + 20, yy + 2, ox + 46, yy + 28], fill=(46, 112, 96, 255))
        center_text(d, (ox + 20, yy + 1, ox + 46, yy + 29), n, font(FONT_BOLD, 17), (255, 255, 250, 255))
        d.text((ox + 60, yy + 4), t, font=font(FONT_REG, 21), fill=(52, 48, 42, 255))
    d.rectangle([ox + 6, oy + 6, ox + 505, oy + 217], outline=(160, 136, 96, 255), width=2)

    # ---------------- Door plates (0,564)-(1024,784) ----------------
    plates = [
        ("卫生间", "TOILET", (46, 98, 158)),
        ("淋浴间", "SHOWER", (32, 122, 126)),
        ("节约用水", "随手关好水龙头", (58, 118, 176)),
        ("轻声关门", "熄灯后请保持安静", (170, 72, 62)),
    ]
    for i, (title, sub, bg) in enumerate(plates):
        ox, oy = i * 256, 564
        d.rectangle([ox, oy, ox + 256, oy + 220], fill=(232, 228, 216, 255))
        d.rounded_rectangle([ox + 10, oy + 10, ox + 246, oy + 210], radius=16, fill=bg + (255,), outline=(245, 242, 230, 255), width=5)
        d.rounded_rectangle([ox + 20, oy + 20, ox + 236, oy + 200], radius=10, outline=(250, 246, 234, 255), width=2)
        center_text(d, (ox + 16, oy + 48, ox + 240, oy + 132), title, font(FONT_BOLD, 48), (252, 250, 240, 255))
        center_text(d, (ox + 16, oy + 132, ox + 240, oy + 166), sub, font(FONT_REG, 17), (238, 240, 232, 255))

    # ---------------- Schedule (512,784)-(896,984) ----------------
    ox, oy = 512, 784
    img.paste(paper_bg(384, 200, (242, 240, 226), 14), (ox, oy))
    d = ImageDraw.Draw(img)
    d.rectangle([ox + 8, oy + 8, ox + 376, oy + 44], fill=(54, 104, 84, 255))
    center_text(d, (ox + 8, oy + 6, ox + 376, oy + 46), "作息时间表", font(FONT_BOLD, 26), (250, 248, 236, 255))
    items = [("6:30", "起床"), ("7:00", "早读"), ("12:10", "午休"), ("14:20", "上课"), ("18:40", "晚自习"), ("22:30", "熄灯")]
    for i, (t, act) in enumerate(items):
        col, row = i % 2, i // 2
        xx = ox + 14 + col * 182
        yy = oy + 56 + row * 44
        d.rounded_rectangle([xx, yy, xx + 172, yy + 36], radius=5, fill=(236, 232, 214, 255), outline=(146, 154, 132, 255), width=1)
        d.text((xx + 10, yy + 4), t, font=font(FONT_BOLD, 20), fill=(46, 78, 72, 255))
        d.text((xx + 88, yy + 6), act, font=font(FONT_REG, 19), fill=(62, 54, 44, 255))
    d.rectangle([ox + 4, oy + 4, ox + 379, oy + 195], outline=(166, 152, 124, 255), width=2)

    # ---------------- Locker red labels lk0..lk3 (1024,0..1024), 512x256 each ----------------
    beige = (214, 201, 160)
    red = (178, 42, 34)
    for k, no in enumerate(LOCKER_NOS):
        ox, oy = 1024, k * 256
        rng = np.random.default_rng(300 + k)
        arr = np.zeros((256, 512, 3), dtype=np.float32)
        arr[..., :] = beige
        arr += rng.normal(0, 2.2, (256, 512, 1))
        img.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA"), (ox, oy))
        d = ImageDraw.Draw(img)
        f1 = font(FONT_BOLD, 96)
        f2 = font(FONT_BOLD, 84)
        bb = d.textbbox((0, 0), "茂名一中", font=f1)
        tw = bb[2] - bb[0]
        d.text((ox + (512 - tw) / 2 - bb[0], oy + 18), "茂名一中", font=f1, fill=red + (255,))
        bb = d.textbbox((0, 0), no, font=f2)
        tw = bb[2] - bb[0]
        d.text((ox + (512 - tw) / 2 - bb[0], oy + 138), no, font=f2, fill=red + (255,))

    # ---------------- Name tags nametag0..7 (1536,0..256), 256x64 each ----------------
    for k in range(8):
        ox, oy = 1536 + (k % 2) * 256, (k // 2) * 64
        rng = random.Random(700 + k)
        d.rectangle([ox, oy, ox + 255, oy + 63], fill=(236, 234, 224, 255))
        d.rectangle([ox + 2, oy + 2, ox + 253, oy + 61], outline=(170, 168, 158, 255), width=2)
        for li in range(2):
            yy = oy + 20 + li * 22
            xx = ox + 14 + rng.randint(0, 8)
            while xx < ox + 222:
                seg = rng.randint(8, 22)
                pts = [(xx + tt * 2, yy + rng.uniform(-6, 6)) for tt in range(seg // 2 + 1)]
                if rng.random() < 0.82:
                    d.line(pts, fill=(54, 66, 92, 255), width=2 if rng.random() < 0.7 else 3)
                xx += seg + rng.randint(4, 10)
        if k % 3 == 1:
            d.ellipse([ox + 205, oy + 8, ox + 225, oy + 28], outline=(180, 60, 52, 255), width=2)

    # ---------------- Paper with text lines (1536,256)-(2048,520) ----------------
    ox, oy = 1536, 256
    img.paste(paper_bg(512, 264, (242, 234, 214), 21), (ox, oy))
    d = ImageDraw.Draw(img)
    rng = random.Random(55)
    for li in range(15):
        yy = oy + 16 + li * 16
        x1 = ox + 478 if li not in (7, 14) else ox + 300
        xx = ox + 22
        while xx < x1 - 6:
            seg = rng.randint(10, 34)
            xx2 = min(xx + seg, x1)
            d.line([(xx, yy + rng.uniform(-1, 1)), (xx2, yy + rng.uniform(-1, 1))], fill=(96, 90, 82, 255), width=2)
            xx = xx2 + rng.randint(4, 8)
    for i in range(18):
        d.line([(ox + i, oy), (ox + i, oy + 263)], fill=(120, 104, 84, int(70 * (1 - i / 18))), width=1)

    # ---------------- Handwriting "keep moving" (1536,560)-(2048,720) transparent ----------------
    hw = Image.new("RGBA", (512, 160), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hw)
    fsz = 78
    while fsz > 30:
        fnt = font(FONT_SCRIPT_B, fsz)
        bb = hd.textbbox((0, 0), "keep moving", font=fnt)
        if bb[2] - bb[0] <= 430:
            break
        fsz -= 4
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx0, ty0 = (512 - tw) / 2 - bb[0], (160 - th) / 2 - bb[1] - 4
    hd.text((tx0, ty0), "keep moving", font=fnt, fill=(22, 22, 24, 238))
    hd.line([(4, 44), (14, 74), (4, 104)], fill=(22, 22, 24, 235), width=5)
    hd.line([(506, 34), (496, 66), (506, 98)], fill=(22, 22, 24, 235), width=5)
    hd.line([(80, 140), (150, 134), (220, 144), (300, 135), (380, 142)], fill=(22, 22, 24, 200), width=4)
    hw = hw.rotate(-4, resample=Image.BICUBIC, expand=True)
    temp = Image.new("RGBA", (512, 160), (0, 0, 0, 0))
    temp.paste(hw, ((512 - hw.width) // 2, (160 - hw.height) // 2), hw)
    img.paste(temp, (1536, 560), temp)

    # ---------------- Blank paper patch (1792,880)-(2040,1016) ----------------
    d.rectangle([1792, 880, 2040, 1016], fill=(228, 220, 200, 255))

    # ================= Alpha decals =================
    BLACK = (12, 12, 14, 255)

    # ---- sil_people (0,1024)-(1024,1424): own simple human silhouettes ----
    sil = Image.new("RGBA", (1024, 400), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sil)
    base_y = 372
    sd.rectangle([8, base_y, 1016, base_y + 12], fill=BLACK)
    sd.rectangle([40, base_y - 5, 230, base_y], fill=BLACK)
    sd.rectangle([700, base_y - 4, 940, base_y], fill=BLACK)
    ax = 132
    sd.ellipse([ax - 21, 105, ax + 21, 151], fill=BLACK)
    sd.pieslice([ax - 25, 106, ax + 25, 140], 180, 360, fill=BLACK)
    sd.rectangle([ax + 8, 114, ax + 42, 122], fill=BLACK)
    sd.polygon([(ax - 24, 154), (ax + 20, 154), (ax + 34, 268), (ax + 26, 300), (ax - 28, 300), (ax - 30, 250)], fill=BLACK)
    sd.rounded_rectangle([ax - 62, 168, ax - 20, 262], radius=12, fill=BLACK)
    sd.line([(ax - 20, 176), (ax + 6, 190)], fill=BLACK, width=9)
    sd.rounded_rectangle([ax - 26, 292, ax + 2, 366], radius=6, fill=BLACK)
    sd.rounded_rectangle([ax + 4, 292, ax + 30, 366], radius=6, fill=BLACK)
    sd.rounded_rectangle([ax - 38, 358, ax + 2, 374], radius=7, fill=BLACK)
    sd.rounded_rectangle([ax + 4, 358, ax + 44, 374], radius=7, fill=BLACK)
    bx = 238
    sd.ellipse([bx - 16, 205, bx + 16, 239], fill=BLACK)
    sd.rounded_rectangle([bx - 18, 240, bx + 18, 316], radius=10, fill=BLACK)
    sd.line([(bx - 14, 250), (ax + 28, 290)], fill=BLACK, width=8)
    sd.polygon([(bx - 17, 312), (bx - 2, 312), (bx - 4, 364), (bx - 15, 364)], fill=BLACK)
    sd.polygon([(bx + 2, 312), (bx + 17, 312), (bx + 16, 364), (bx + 5, 364)], fill=BLACK)
    sd.rounded_rectangle([bx - 22, 358, bx, 372], radius=6, fill=BLACK)
    sd.rounded_rectangle([bx + 2, 358, bx + 24, 372], radius=6, fill=BLACK)
    tx = 396
    for x2 in (348, 396, 446):
        sd.line([(tx, 220), (x2, base_y)], fill=BLACK, width=9)
    sd.rounded_rectangle([tx - 30, 186, tx + 28, 226], radius=7, fill=BLACK)
    sd.ellipse([tx + 13, 191, tx + 43, 221], fill=BLACK)
    sd.rectangle([tx - 14, 172, tx + 6, 188], fill=BLACK)
    sd.line([(tx - 4, 222), (tx - 30, 278)], fill=BLACK, width=6)
    cxx = 592
    sd.ellipse([cxx - 23, 95, cxx + 23, 141], fill=BLACK)
    sd.polygon([(cxx - 34, 114), (cxx - 22, 86), (cxx + 24, 86), (cxx + 36, 114)], fill=BLACK)
    sd.polygon([(cxx - 46, 148), (cxx + 30, 146), (cxx + 46, 264), (cxx + 36, 300), (cxx - 40, 300), (cxx - 50, 240)], fill=BLACK)
    sd.rounded_rectangle([cxx + 20, 158, cxx + 86, 274], radius=16, fill=BLACK)
    sd.rounded_rectangle([cxx + 28, 280, cxx + 78, 312], radius=8, fill=BLACK)
    sd.line([(cxx + 12, 152), (cxx + 46, 190)], fill=BLACK, width=9)
    sd.rounded_rectangle([cxx - 34, 296, cxx - 2, 364], radius=8, fill=BLACK)
    sd.rounded_rectangle([cxx + 4, 296, cxx + 38, 364], radius=8, fill=BLACK)
    sd.rounded_rectangle([cxx - 44, 356, cxx, 374], radius=8, fill=BLACK)
    sd.rounded_rectangle([cxx + 4, 356, cxx + 48, 374], radius=8, fill=BLACK)
    dx = 822
    sd.ellipse([dx - 19, 87, dx + 19, 129], fill=BLACK)
    sd.rounded_rectangle([dx - 42, 88, dx + 42, 98], radius=5, fill=BLACK)
    sd.pieslice([dx - 22, 74, dx + 22, 112], 180, 360, fill=BLACK)
    sd.polygon([(dx - 22, 126), (dx + 20, 126), (dx + 34, 214), (dx + 52, 318), (dx + 30, 330), (dx - 34, 322), (dx - 30, 214)], fill=BLACK)
    sd.line([(dx + 20, 142), (dx + 56, 176), (dx + 78, 150)], fill=BLACK, width=10)
    sd.line([(dx + 82, 118), (dx + 96, base_y)], fill=BLACK, width=7)
    sd.rounded_rectangle([dx - 20, 320, dx - 2, 366], radius=5, fill=BLACK)
    sd.rounded_rectangle([dx + 8, 320, dx + 26, 366], radius=5, fill=BLACK)
    sd.rounded_rectangle([dx - 30, 360, dx + 2, 374], radius=6, fill=BLACK)
    sd.rounded_rectangle([dx + 6, 360, dx + 38, 374], radius=6, fill=BLACK)
    sd.rounded_rectangle([dx - 52, 190, dx - 26, 260], radius=9, fill=BLACK)
    sd.line([(dx - 24, 132), (dx - 40, 196)], fill=BLACK, width=5)
    for bxr, byr, sc in ((676, 84, 12), (712, 66, 9), (948, 132, 10), (470, 96, 8)):
        sd.arc([bxr - sc * 2, byr - sc, bxr, byr + sc], 200, 340, fill=BLACK, width=4)
        sd.arc([bxr, byr - sc, bxr + sc * 2, byr + sc], 200, 340, fill=BLACK, width=4)
    img.paste(sil, (0, 1024), sil)

    # ---- sil_world (1024,1024)-(1184,1644): vertical "WORLD IS BIG" ----
    fsz = 96
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    while fsz > 30:
        fw = font(FONT_ARIAL_B, fsz)
        bb = probe.textbbox((0, 0), "WORLD IS BIG", font=fw)
        if bb[2] - bb[0] <= 590:
            break
        fsz -= 4
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    wtxt = Image.new("RGBA", (tw + 16, 160), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wtxt)
    wd.text(((tw + 16 - tw) / 2 - bb[0], (160 - th) / 2 - bb[1]), "WORLD IS BIG", font=fw, fill=BLACK)
    wtxt = wtxt.rotate(-90, expand=True)   # (160, tw+16)
    sc = min(620.0 / wtxt.height, 156.0 / wtxt.width)
    wtxt = wtxt.resize((max(1, int(wtxt.width * sc)), max(1, int(wtxt.height * sc))), Image.LANCZOS)
    tmpw = Image.new("RGBA", (160, 620), (0, 0, 0, 0))
    tmpw.paste(wtxt, ((160 - wtxt.width) // 2, (620 - wtxt.height) // 2), wtxt)
    img.paste(tmpw, (1024, 1024), tmpw)

    # ---- stickers (1184,1024)-(1728,1440): 544x416 scattered pastel stickers ----
    st = Image.new("RGBA", (544, 416), (0, 0, 0, 0))
    sdd = ImageDraw.Draw(st)
    rng = random.Random(4242)
    cols = [(250, 254, 120), (120, 180, 232), (130, 202, 172), (182, 160, 224), (232, 110, 104), (246, 168, 186)]
    for r in range(3):
        for c in range(5):
            if r == 2 and c in (0, 4) and rng.random() < 0.7:
                continue
            cx = 62 + c * 106 + rng.randint(-14, 14) + (26 if r == 1 else 0)
            cy = 78 + r * 126 + rng.randint(-14, 14)
            sz = rng.randint(19, 27)
            col = rng.choice(cols)
            tile = Image.new("RGBA", (sz * 2 + 14, sz * 2 + 14), (0, 0, 0, 0))
            td = ImageDraw.Draw(tile)
            c0 = tile.width // 2
            if rng.random() < 0.6:
                td.rounded_rectangle([c0 - sz, c0 - sz, c0 + sz, c0 + sz], radius=8, fill=(250, 248, 242, 255), outline=(214, 210, 200, 255), width=2)
                inner = sz - 7
            else:
                td.ellipse([c0 - sz, c0 - sz, c0 + sz, c0 + sz], fill=(250, 248, 242, 255), outline=(214, 210, 200, 255), width=2)
                inner = sz - 6
            td.ellipse([c0 - inner, c0 - inner, c0 + inner, c0 + inner], fill=col + (255,))
            r2 = inner * 0.55
            mot = rng.choice(["star", "heart", "smile", "dots"])
            if mot == "star":
                pts = []
                for k in range(10):
                    rr2 = r2 if k % 2 == 0 else r2 * 0.45
                    aa = -math.pi / 2 + k * math.pi / 5
                    pts.append((c0 + rr2 * math.cos(aa), c0 + rr2 * math.sin(aa)))
                td.polygon(pts, fill=(252, 246, 228, 255))
            elif mot == "heart":
                td.ellipse([c0 - r2 * 0.9, c0 - r2 * 0.6, c0 - r2 * 0.05, c0 + r2 * 0.35], fill=(252, 240, 240, 255))
                td.ellipse([c0 + r2 * 0.05, c0 - r2 * 0.6, c0 + r2 * 0.9, c0 + r2 * 0.35], fill=(252, 240, 240, 255))
                td.polygon([(c0 - r2 * 0.88, c0 + 2), (c0 + r2 * 0.88, c0 + 2), (c0, c0 + r2 * 1.05)], fill=(252, 240, 240, 255))
            elif mot == "smile":
                td.ellipse([c0 - r2 * 0.42, c0 - r2 * 0.35, c0 - r2 * 0.2, c0 - r2 * 0.13], fill=(40, 40, 48, 255))
                td.ellipse([c0 + r2 * 0.2, c0 - r2 * 0.35, c0 + r2 * 0.42, c0 - r2 * 0.13], fill=(40, 40, 48, 255))
                td.arc([c0 - r2 * 0.55, c0 - r2 * 0.3, c0 + r2 * 0.55, c0 + r2 * 0.55], 20, 160, fill=(40, 40, 48, 255), width=4)
            else:
                for k in range(3):
                    aa = k * 2.094 + 0.4
                    td.ellipse([c0 + r2 * 0.7 * math.cos(aa) - 6, c0 + r2 * 0.7 * math.sin(aa) - 6,
                                c0 + r2 * 0.7 * math.cos(aa) + 6, c0 + r2 * 0.7 * math.sin(aa) + 6], fill=(252, 246, 228, 255))
            tile = tile.rotate(rng.randint(-18, 18), resample=Image.BICUBIC, expand=True)
            st.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)
    img.paste(st, (1184, 1024), st)

    img.save(os.path.join(OUT, "dorm2_signs.png"))


# ---------------------------------------------------------------------------
def make_swatches():
    size = 128
    S = size * 4
    rng = np.random.default_rng(1234)
    img = np.zeros((S, S, 3), dtype=np.float32)
    specs = [
        ((108, 154, 196), "hstripe", (222, 236, 244)),   # 0 blue stripe
        ((38, 54, 90), "solid", None),                   # 1 navy
        ((112, 176, 212), "solid", None),                # 2 sky blue
        ((118, 140, 128), "melange", None),              # 3 grey-green
        ((242, 236, 220), "solid", None),                # 4 plain cream-white
        ((200, 162, 62), "solid", None),                 # 5 brass yellow
        ((226, 150, 166), "solid", None),                # 6 dusty pink
        ((104, 144, 102), "solid", None),                # 7 leaf green
        ((200, 74, 62), "solid", None),                  # 8 coral red
        ((44, 138, 132), "solid", None),                 # 9 teal
        ((142, 146, 152), "melange", None),              # 10 heather grey
        ((156, 146, 190), "solid", None),                # 11 lavender
        ((214, 82, 52), "solid", None),                  # 12 plastic red-orange
        ((44, 104, 178), "solid", None),                 # 13 plastic cobalt
        ((92, 166, 138), "solid", None),                 # 14 plastic mint
        ((52, 54, 60), "solid", None),                   # 15 charcoal
    ]
    for idx, (base, pat, acc) in enumerate(specs):
        r, c = idx // 4, idx % 4
        y0, x0 = r * size, c * size
        cell = np.zeros((size, size, 3), dtype=np.float32)
        cell[..., :] = base
        yy, xx = np.mgrid[0:size, 0:size]
        if pat == "hstripe":
            m = ((yy // 14) % 2 == 0) & (yy % 14 < 5)
            cell[m] = acc
        elif pat == "melange":
            cell += rng.normal(0, 12, (size, size, 1))
        cell += rng.normal(0, 3.0, (size, size, 1))
        img[y0:y0 + size, x0:x0 + size] = cell
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, "dorm2_swatches.png"))


# ---------------------------------------------------------------------------
def make_floor():
    S = 1024
    rng = np.random.default_rng(2026)
    base = np.zeros((S, S, 3), dtype=np.float32)
    base[..., 0], base[..., 1], base[..., 2] = 212, 201, 181
    for ty in range(2):
        for tx in range(2):
            base[ty * 512:(ty + 1) * 512, tx * 512:(tx + 1) * 512] += rng.normal(0, 3.0)
    low = rng.normal(0, 1.0, (7, 7)).astype(np.float32)
    low_img = Image.fromarray(np.uint8(np.clip(low * 40 + 128, 0, 255)), "L").resize((S, S), Image.BICUBIC)
    drift = (np.asarray(low_img, dtype=np.float32) - 128.0)
    base[..., 0] += drift * 0.10
    base[..., 1] += drift * 0.09
    base[..., 2] += drift * 0.07
    yy, xx = np.mgrid[0:S, 0:S]
    vein = np.sin((xx * 0.008 + yy * 0.011) + 1.6 * np.sin(yy * 0.004)) * 0.5 + 0.5
    vein = np.clip((vein - 0.82) / 0.18, 0, 1)
    base += vein[..., None] * np.array([5.0, 4.0, 2.5], dtype=np.float32)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    grout = (168, 162, 150, 235)
    for p in (0, 512):
        d.rectangle([max(p - 2, 0), 0, p + 2, S - 1 if p == 0 else p + 2], fill=grout)
        d.rectangle([0, max(p - 2, 0), S - 1 if p == 0 else p + 2, p + 2], fill=grout)
    d.rectangle([S - 3, 0, S - 1, S - 1], fill=grout)
    d.rectangle([0, S - 3, S - 1, S - 1], fill=grout)
    for p in (0, 512):
        for off in range(3, 9):
            a = int(26 * (9 - off) / 6)
            for xx0 in (min(p + off, S - 1), max(p - off, 0)):
                d.line([(xx0, 0), (xx0, S)], fill=(120, 112, 98, a), width=1)
            for yy0 in (min(p + off, S - 1), max(p - off, 0)):
                d.line([(0, yy0), (S, yy0)], fill=(120, 112, 98, a), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    img.save(os.path.join(OUT, "dorm2_floor_tile.png"))


# ---------------------------------------------------------------------------
def make_wallpaper():
    W = H = 512
    cols = [
        (236, 221, 168),   # cream yellow
        (180, 193, 170),   # grey-green
        (241, 232, 184),   # pale yellow
        (225, 206, 158),   # tan beige
        (171, 187, 170),   # sage grey
        (239, 230, 188),   # pale yellow
    ]
    sw = [86, 86, 85, 86, 85, 84]
    arr = np.zeros((H, W, 3), dtype=np.float32)
    x = 0
    rng = np.random.default_rng(77)
    for c, w in zip(cols, sw):
        arr[:, x:x + w, :] = c
        x += w
    arr += rng.normal(0, 3.2, (H, W, 1)).astype(np.float32)
    arr += rng.normal(0, 2.4, (H, 1, 1)).astype(np.float32)
    x = 0
    for w in sw:
        for k in range(2):
            arr[:, (x + k) % W, :] -= 14
        x += w
    yy, xx = np.mgrid[0:H, 0:W]
    arr += (np.sin(xx * 2 * math.pi / W + 0.6) * 3.0)[..., None]
    for yj in (0, 256):
        arr[yj, :, :] -= 6
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.25))
    img.save(os.path.join(OUT, "dorm2_wallpaper.png"))


# ---------------------------------------------------------------------------
def _noise(arr, rng, amt=4.0):
    arr += rng.normal(0, amt, arr.shape[:2] + (1,)).astype(np.float32)


def _finish(arr, rng, weave=2.2):
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
    wv = (np.sin(xx * 2.2) + np.sin(yy * 2.2)) * weave
    arr += wv[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def make_fabrics():
    board = Image.new("RGB", (2048, 2048), (120, 120, 120))
    rng = np.random.default_rng(909)
    cw, ch = 512, 1024

    def cell(im, name):
        x0, y0, x1, y1 = FAB_RECTS_PX[name]
        board.paste(im.convert("RGB"), (x0, y0))

    # ---------------- floral: deep red with big blossoms ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (118, 26, 33)
    _noise(arr, rng, 7.0)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    rr = random.Random(5)
    for (lx, ly, ang, ln, wd, col) in (
        (90, 140, 35, 120, 44, (48, 86, 66)), (420, 200, -40, 130, 46, (40, 78, 62)),
        (260, 420, 15, 140, 48, (52, 92, 70)), (120, 640, -25, 120, 42, (40, 76, 60)),
        (410, 760, 50, 130, 44, (48, 84, 64)), (230, 960, -15, 120, 42, (42, 80, 62)),
        (40, 880, 60, 100, 38, (46, 84, 62)), (470, 480, 80, 100, 36, (40, 76, 58)),
    ):
        leaf = Image.new("RGBA", (ln * 2, wd * 2), (0, 0, 0, 0))
        ld = ImageDraw.Draw(leaf)
        ld.ellipse([ln * 0.15, wd * 0.25, ln * 1.85, wd * 1.75], fill=col + (235,))
        ld.line([(ln * 0.3, wd), (ln * 1.7, wd)], fill=(30, 62, 48, 220), width=4)
        leaf = leaf.rotate(ang, resample=Image.BICUBIC, expand=True)
        im.paste(leaf, (lx - leaf.width // 2, ly - leaf.height // 2), leaf)
    d = ImageDraw.Draw(im, "RGBA")

    def flower(cx, cy, R, pcol, pcol2, ccol):
        for layer, (rad, col, n) in enumerate(((R, pcol, 8), (R * 0.62, pcol2, 7), (R * 0.3, ccol, 6))):
            for k in range(n):
                aa = 2 * math.pi * k / n + layer * 0.35
                pr = rad * 0.52
                px, py = cx + math.cos(aa) * rad * 0.52, cy + math.sin(aa) * rad * 0.52
                d.ellipse([px - pr, py - pr * 0.82, px + pr, py + pr * 0.82], fill=col + (245,),
                          outline=(max(col[0] - 40, 0), max(col[1] - 30, 0), max(col[2] - 30, 0), 180), width=2)
            d.ellipse([cx - R * 0.20, cy - R * 0.20, cx + R * 0.20, cy + R * 0.20], fill=(70, 16, 22, 255))
        for k in range(7):
            aa = 2 * math.pi * k / 7
            d.ellipse([cx + math.cos(aa) * R * 0.11 - 5, cy + math.sin(aa) * R * 0.11 - 5,
                       cx + math.cos(aa) * R * 0.11 + 5, cy + math.sin(aa) * R * 0.11 + 5], fill=(238, 204, 128, 255))

    for cx, cy, R, c1, c2, c3 in [
        (150, 170, 104, (236, 160, 168), (246, 214, 206), (206, 92, 110)),
        (390, 300, 86, (244, 220, 196), (232, 176, 168), (198, 84, 96)),
        (180, 520, 112, (240, 186, 178), (248, 224, 210), (210, 100, 112)),
        (430, 590, 70, (244, 212, 190), (224, 150, 158), (190, 76, 92)),
        (90, 790, 80, (242, 214, 196), (230, 164, 168), (202, 88, 100)),
        (330, 860, 98, (236, 158, 166), (248, 222, 206), (208, 96, 108)),
        (180, 1000, 72, (246, 222, 204), (226, 156, 164), (196, 82, 98)),
    ]:
        flower(cx, cy, R, c1, c2, c3)
    for _ in range(70):
        bx, by = rr.randrange(cw), rr.randrange(ch)
        rad = rr.choice([5, 6, 8, 10])
        d.ellipse([bx - rad, by - rad, bx + rad, by + rad], fill=rr.choice([(246, 226, 214), (232, 170, 176), (64, 104, 78)]))
    arr = np.asarray(im, dtype=np.float32)
    _noise(arr, rng, 4.0)
    cell(_finish(arr, rng, 2.6), "floral")

    # ---------------- plaid_rb: red / blue / cream large check ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (242, 238, 228)
    yy, xx = np.mgrid[0:ch, 0:cw]
    P = 256
    red = np.array([198, 52, 52], dtype=np.float32)
    blue = np.array([42, 66, 126], dtype=np.float32)
    yel = np.array([236, 190, 84], dtype=np.float32)

    def band(v):
        m = v % P
        return ((m >= 20) & (m < 96)), ((m >= 118) & (m < 156)), (((m >= 176) & (m < 184)) | ((m >= 236) & (m < 240)))

    ym_r, ym_b, ym_y = band(yy)
    xm_r, xm_b, xm_y = band(xx)
    arr[ym_r | xm_r] = arr[ym_r | xm_r] * 0.25 + red * 0.75
    arr[ym_r & xm_r] = arr[ym_r & xm_r] * 0.15 + np.array([150, 34, 40], dtype=np.float32) * 0.85
    arr[ym_b | xm_b] = arr[ym_b | xm_b] * 0.25 + blue * 0.75
    arr[ym_b & xm_b] = arr[ym_b & xm_b] * 0.15 + np.array([28, 44, 96], dtype=np.float32) * 0.85
    both = (ym_r & xm_b) | (ym_b & xm_r)
    arr[both] = arr[both] * 0.2 + np.array([58, 34, 86], dtype=np.float32) * 0.8
    arr[ym_y | xm_y] = arr[ym_y | xm_y] * 0.4 + yel * 0.6
    _noise(arr, rng, 4.0)
    cell(_finish(arr, rng, 3.0), "plaid_rb")

    # ---------------- cartoon_blue: sky blue / clouds / stars / simple bear faces ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (150, 198, 232)
    _noise(arr, rng, 4.0)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    rr = random.Random(17)
    for gy in range(0, ch, 64):
        for gx in range(0, cw, 64):
            px, py = gx + (32 if (gy // 64) % 2 else 0), gy + 32
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(210, 230, 246, 190))

    def cloud(cx, cy, s, col=(246, 250, 252)):
        d.ellipse([cx - s, cy - s * 0.55, cx + s, cy + s * 0.55], fill=col + (255,))
        d.ellipse([cx - s * 0.55, cy - s * 0.95, cx + s * 0.15, cy + s * 0.35], fill=col + (255,))
        d.ellipse([cx + s * 0.05, cy - s * 0.8, cx + s * 0.7, cy + s * 0.4], fill=col + (255,))

    def star(cx, cy, R, col=(248, 212, 104)):
        pts = []
        for k in range(10):
            rr2 = R if k % 2 == 0 else R * 0.45
            aa = -math.pi / 2 + k * math.pi / 5
            pts.append((cx + rr2 * math.cos(aa), cy + rr2 * math.sin(aa)))
        d.polygon(pts, fill=col + (255,))
        d.ellipse([cx - R * 0.16, cy - R * 0.16, cx + R * 0.16, cy + R * 0.16], fill=(255, 244, 200, 255))

    def bear(cx, cy, R, col=(250, 238, 220), ear=(236, 206, 176)):
        for sx in (-1, 1):
            d.ellipse([cx + sx * R * 0.72 - R * 0.36, cy - R * 0.98 - R * 0.36, cx + sx * R * 0.72 + R * 0.36, cy - R * 0.98 + R * 0.36], fill=col + (255,))
            d.ellipse([cx + sx * R * 0.72 - R * 0.18, cy - R * 0.98 - R * 0.18, cx + sx * R * 0.72 + R * 0.18, cy - R * 0.98 + R * 0.18], fill=ear + (255,))
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=col + (255,))
        d.ellipse([cx - R * 0.42, cy - R * 0.05, cx + R * 0.42, cy + R * 0.52], fill=(252, 246, 232, 255))
        for sx in (-1, 1):
            d.ellipse([cx + sx * R * 0.36 - R * 0.08, cy - R * 0.2 - R * 0.1, cx + sx * R * 0.36 + R * 0.08, cy - R * 0.2 + R * 0.1], fill=(56, 50, 52, 255))
            d.ellipse([cx + sx * R * 0.58 - R * 0.14, cy + R * 0.14 - R * 0.08, cx + sx * R * 0.58 + R * 0.14, cy + R * 0.14 + R * 0.08], fill=(246, 186, 186, 210))
        d.ellipse([cx - R * 0.1, cy + R * 0.02, cx + R * 0.1, cy + R * 0.16], fill=(86, 62, 58, 255))
        d.arc([cx - R * 0.2, cy + R * 0.08, cx, cy + R * 0.3], 10, 170, fill=(86, 62, 58, 255), width=3)
        d.arc([cx, cy + R * 0.08, cx + R * 0.2, cy + R * 0.3], 10, 170, fill=(86, 62, 58, 255), width=3)

    cloud(100, 110, 62)
    cloud(360, 90, 46)
    cloud(300, 420, 56)
    cloud(120, 760, 50, (236, 244, 250))
    cloud(420, 940, 44, (232, 242, 250))
    star(430, 250, 28)
    star(70, 300, 20)
    star(260, 610, 26)
    star(450, 660, 18)
    star(170, 920, 24)
    bear(160, 300, 62)
    bear(380, 560, 54, col=(252, 236, 222))
    bear(140, 630, 50, col=(240, 230, 250))
    bear(310, 830, 66)
    bear(420, 420, 40, col=(250, 244, 226))
    for _ in range(26):
        px, py = rr.randrange(cw), rr.randrange(ch)
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(250, 250, 250, 220))
    arr = np.asarray(im, dtype=np.float32)
    _noise(arr, rng, 3.0)
    cell(_finish(arr, rng, 1.8), "cartoon_blue")

    # ---------------- cartoon_pink: pink / bunnies / hearts / stars ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (244, 194, 206)
    _noise(arr, rng, 4.0)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    rr = random.Random(29)
    for gy in range(0, ch, 72):
        for gx in range(0, cw, 72):
            px, py = gx + (36 if (gy // 72) % 2 else 0), gy + 36
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(252, 228, 234, 200))

    def bunny(cx, cy, R, col=(252, 248, 246), earcol=(246, 214, 222)):
        for sx in (-1, 1):
            ex = cx + sx * R * 0.36
            d.ellipse([ex - R * 0.22, cy - R * 1.75, ex + R * 0.22, cy - R * 0.25], fill=col + (255,))
            d.ellipse([ex - R * 0.1, cy - R * 1.6, ex + R * 0.1, cy - R * 0.4], fill=earcol + (255,))
        d.ellipse([cx - R, cy - R * 0.78, cx + R, cy + R * 0.9], fill=col + (255,))
        for sx in (-1, 1):
            d.ellipse([cx + sx * R * 0.36 - R * 0.09, cy - R * 0.12 - R * 0.1, cx + sx * R * 0.36 + R * 0.09, cy - R * 0.12 + R * 0.1], fill=(62, 52, 60, 255))
            d.ellipse([cx + sx * R * 0.6 - R * 0.15, cy + R * 0.22 - R * 0.09, cx + sx * R * 0.6 + R * 0.15, cy + R * 0.22 + R * 0.09], fill=(246, 170, 190, 230))
        d.ellipse([cx - R * 0.09, cy + R * 0.12, cx + R * 0.09, cy + R * 0.24], fill=(226, 138, 158, 255))
        d.arc([cx - R * 0.2, cy + R * 0.18, cx, cy + R * 0.38], 10, 170, fill=(150, 96, 110, 255), width=3)
        d.arc([cx, cy + R * 0.18, cx + R * 0.2, cy + R * 0.38], 10, 170, fill=(150, 96, 110, 255), width=3)

    def heart(cx, cy, R, col=(232, 92, 120)):
        d.ellipse([cx - R, cy - R * 0.62, cx, cy + R * 0.34], fill=col + (255,))
        d.ellipse([cx, cy - R * 0.62, cx + R, cy + R * 0.34], fill=col + (255,))
        d.polygon([(cx - R * 0.94, cy + R * 0.08), (cx + R * 0.94, cy + R * 0.08), (cx, cy + R * 1.1)], fill=col + (255,))
        d.ellipse([cx - R * 0.56, cy - R * 0.44, cx - R * 0.28, cy - R * 0.22], fill=(255, 214, 222, 220))

    def flowerp(cx, cy, R, col=(252, 248, 240), cc=(248, 208, 108)):
        for k in range(6):
            aa = k * math.pi / 3
            px, py = cx + math.cos(aa) * R * 0.55, cy + math.sin(aa) * R * 0.55
            d.ellipse([px - R * 0.42, py - R * 0.42, px + R * 0.42, py + R * 0.42], fill=col + (255,))
        d.ellipse([cx - R * 0.3, cy - R * 0.3, cx + R * 0.3, cy + R * 0.3], fill=cc + (255,))

    heart(420, 110, 26)
    heart(70, 640, 20, (240, 132, 150))
    heart(440, 760, 24)
    heart(90, 960, 18)
    star(60, 110, 22, (250, 224, 130))
    star(360, 300, 20, (250, 224, 130))
    star(230, 960, 22, (250, 226, 140))
    flowerp(400, 480, 28)
    flowerp(70, 400, 20, (252, 236, 240))
    flowerp(180, 860, 24)
    bunny(250, 170, 58)
    bunny(140, 520, 62, col=(250, 244, 250))
    bunny(340, 660, 54)
    bunny(110, 800, 44, col=(252, 244, 238))
    bunny(390, 880, 50, col=(250, 244, 250))
    for _ in range(30):
        px, py = rr.randrange(cw), rr.randrange(ch)
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(254, 250, 250, 230))
    arr = np.asarray(im, dtype=np.float32)
    _noise(arr, rng, 3.0)
    cell(_finish(arr, rng, 1.8), "cartoon_pink")

    # ---------------- mat: woven bamboo summer mat ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:ch, 0:cw]
    slat_h = 16
    slat = yy // slat_h
    t = (yy % slat_h) / float(slat_h)
    base_r = np.where(slat % 2 == 0, 212.0, 198.0)
    base_g = np.where(slat % 2 == 0, 182.0, 166.0)
    base_b = np.where(slat % 2 == 0, 126.0, 112.0)
    shade = 0.82 + 0.26 * np.sin(t * math.pi)
    arr[..., 0] = base_r * shade
    arr[..., 1] = base_g * shade
    arr[..., 2] = base_b * shade
    gap = (yy % slat_h) < 2
    arr[gap] *= 0.42
    thr = np.zeros_like(xx, dtype=bool)
    for k in range(-1, 6):
        off = (slat % 2) * 16
        thr |= ((xx + off) % 32) < 3
    thr &= ~gap
    arr[thr] = arr[thr] * 0.72 + np.array([150, 118, 72], dtype=np.float32) * 0.28
    arr[..., 0] += np.sin(xx * 0.9 + slat * 1.3) * 4.0
    arr[..., 1] += np.sin(xx * 0.9 + slat * 1.3 + 0.6) * 3.5
    _noise(arr, rng, 3.0)
    cell(_finish(arr, rng, 1.2), "mat")

    # ---------------- sheet_blue: pale blue with small navy sprigs ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (222, 232, 240)
    _noise(arr, rng, 3.0)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    rr = random.Random(61)
    for gy in range(0, ch, 128):
        for gx in range(0, cw, 128):
            cx, cy = gx + 64 + (40 if (gy // 128) % 2 else -20), gy + 64
            col = rr.choice([(70, 96, 150), (92, 124, 172), (56, 84, 138)])
            for k in range(5):
                aa = k * 2 * math.pi / 5 + rr.uniform(0, 0.5)
                px, py = cx + math.cos(aa) * 12, cy + math.sin(aa) * 12
                d.ellipse([px - 8, py - 6, px + 8, py + 6], fill=col + (235,))
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(244, 226, 168, 255))
            d.line([(cx + 14, cy + 14), (cx + 30, cy + 34)], fill=(96, 136, 114, 255), width=3)
            d.ellipse([cx + 28, cy + 30, cx + 40, cy + 42], fill=(104, 148, 122, 230))
    arr = np.asarray(im, dtype=np.float32)
    _noise(arr, rng, 2.5)
    cell(_finish(arr, rng, 1.6), "sheet_blue")

    # ---------------- towel: teal terry with white / yellow stripes ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (58, 146, 138)
    yy, xx = np.mgrid[0:ch, 0:cw]
    arr[..., 0] += np.sin(xx * 1.9) * 5 + np.sin(yy * 1.9) * 5
    arr[..., 1] += np.sin(xx * 1.9 + 1.0) * 5 + np.sin(yy * 1.9 + 1.0) * 5
    wcol = np.array([242, 240, 232], dtype=np.float32)
    ycol = np.array([242, 206, 96], dtype=np.float32)
    for (y0, y1, col) in ((40, 64, ycol), (70, 160, wcol), (166, 182, ycol), (860, 878, ycol), (886, 968, wcol), (974, 994, ycol)):
        arr[y0:y1] = arr[y0:y1] * 0.12 + col * 0.88
    _noise(arr, rng, 9.0)
    cell(_finish(arr, rng, 5.0), "towel")

    # ---------------- gingham_green ----------------
    arr = np.zeros((ch, cw, 3), dtype=np.float32)
    arr[..., :] = (230, 238, 220)
    yy, xx = np.mgrid[0:ch, 0:cw]
    P = 64
    mx = (xx % P) < P // 2
    my = (yy % P) < P // 2
    g1 = np.array([178, 206, 172], dtype=np.float32)
    g2 = np.array([126, 168, 126], dtype=np.float32)
    arr[mx ^ my] = arr[mx ^ my] * 0.35 + g1 * 0.65
    arr[mx & my] = arr[mx & my] * 0.25 + g2 * 0.75
    _noise(arr, rng, 4.0)
    cell(_finish(arr, rng, 2.8), "gingham_green")

    board.save(os.path.join(OUT, "dorm2_fabrics.png"))


if __name__ == "__main__":
    make_signs()
    make_swatches()
    make_floor()
    make_wallpaper()
    make_fabrics()
    print("Textures written to", OUT)
    for fn in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, fn)
        im = Image.open(p)
        print(" ", fn, im.size, im.mode, os.path.getsize(p), "bytes")
