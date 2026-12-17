"""
Procedural Botanical Texture Atlas Painter (Pure NumPy, zero external downloads).
Generates 3 base atlases (<= 2048x2048) for Maoming No.1 High School Campus Plants:
  1. tex_foliage_atlas.png      (2048x2048 RGBA, 4x4 grid of 512x512 lush botanical tiles, alpha-bled)
  2. tex_bark_surface_atlas.png (2048x2048 RGB,  4x4 grid of 512x512 bark/soil/stone/core tiles)
  3. tex_bark_surface_bump.png  (1024x1024 Grayscale Non-Color, matching 4x4 height/bump map)

Note: The 4th texture (tex_impostor_atlas.png, 2048x2048 RGBA) is baked directly from the built
3D big trees inside build_plants.py so LOD2 ultra-far cards match the real 3D silhouettes.

Tile coordinates use (col, row) where col in 0..3 (left->right), row in 0..3 (bottom->top in UV space!).
"""

import math
import os
import numpy as np


# =============================================================================
# UV ATLAS TILE MAP (col 0..3 left->right, row 0..3 bottom->top in Blender UV!)
# =============================================================================

FOLIAGE_TILES = {
    "broadleaf_deep":      (0, 0),
    "broadleaf_mid":       (1, 0),
    "shrub_yellowgreen":   (2, 0),
    "shrub_darkgreen":     (3, 0),
    "palm_frond":          (0, 1),
    "phoenix_foliage":     (1, 1),
    "phoenix_flower":      (2, 1),
    "purple_flower":       (3, 1),
    "sapling_leaf":        (0, 2),
    "groundcover":         (1, 2),
    "flowerbed":           (2, 2),
    "lakeside_reeds":      (3, 2),
    "lily_pad_a":          (0, 3),
    "lily_pad_b":          (1, 3),
    "lily_flower":         (2, 3),
    "broadleaf_shadow":    (3, 3),
}

SURFACE_TILES = {
    "palm_bark":           (0, 0),
    "palm_crownshaft":     (1, 0),
    "broadleaf_bark":      (2, 0),
    "bark_whitewash":      (3, 0),
    "wood_stake":          (0, 1),
    "red_soil":            (1, 1),
    "lake_rock":           (2, 1),
    "core_darkgreen":      (3, 1),
    "core_yellowgreen":    (0, 2),
    "lashing_tie":         (1, 2),
    "ground_mulch":        (2, 2),
    "flower_mulch":        (3, 2),
    "bark_dark_twig":      (0, 3),
    "lake_rock_moss":      (1, 3),
    "palm_bark_white":     (2, 3),
    "core_flowerbed":      (3, 3),
}


def tile_uv_bounds(col: int, row: int, grid: int = 4, pad: float = 0.004):
    """Return (u0, v0, u1, v1) in Blender UV coordinates (v=0 bottom, v=1 top)."""
    step = 1.0 / float(grid)
    u0 = col * step + pad
    u1 = (col + 1) * step - pad
    v0 = row * step + pad
    v1 = (row + 1) * step - pad
    return u0, v0, u1, v1


# =============================================================================
# LOW-LEVEL NUMPY NOISE & DRAWING PRIMITIVES
# =============================================================================

def value_noise_2d(h: int, w: int, grid: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    g = rng.random((grid, grid), dtype=np.float32)
    ys = np.linspace(0.0, grid, h, endpoint=False)
    xs = np.linspace(0.0, grid, w, endpoint=False)
    yi = np.floor(ys).astype(np.int32)
    xi = np.floor(xs).astype(np.int32)
    yf = (ys - yi).astype(np.float32)[:, None]
    xf = (xs - xi).astype(np.float32)[None, :]
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    y0 = yi[:, None] % grid
    y1 = (yi[:, None] + 1) % grid
    x0 = xi[None, :] % grid
    x1 = (xi[None, :] + 1) % grid
    v00 = g[y0, x0]
    v10 = g[y0, x1]
    v01 = g[y1, x0]
    v11 = g[y1, x1]
    return (v00 * (1.0 - xf) + v10 * xf) * (1.0 - yf) + (v01 * (1.0 - xf) + v11 * xf) * yf


def fbm_2d(h: int, w: int, octaves, seed: int) -> np.ndarray:
    out = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for i, (grid, amp) in enumerate(octaves):
        out += amp * value_noise_2d(h, w, grid, seed + i * 97)
        wsum += amp
    return out / max(wsum, 1e-6)


def _blend_over(dst: np.ndarray, src_rgb: np.ndarray, src_a: np.ndarray, y0: int, y1: int, x0: int, x1: int):
    """Alpha-composite src onto dst[y0:y1, x0:x1] in-place (premultiplied-safe)."""
    sub = dst[y0:y1, x0:x1]
    sa = np.clip(src_a, 0.0, 1.0)[..., None]
    da = sub[..., 3:4]
    out_a = sa + da * (1.0 - sa)
    safe_a = np.maximum(out_a, 1e-6)
    out_rgb = (src_rgb * sa + sub[..., :3] * da * (1.0 - sa)) / safe_a
    sub[..., :3] = out_rgb
    sub[..., 3:4] = out_a


def draw_leaf(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    length: float,
    width: float,
    angle: float,
    col_base: tuple,
    col_tip: tuple,
    vein_boost: float = 0.09,
    bend: float = 0.08,
    sharpness: float = 1.15,
):
    """Draw a botanical pointed ovate/lanceolate leaf with curved midrib, veins, and subtle edge shading."""
    H, W, _ = canvas.shape
    rad = int(math.hypot(length, width) * 0.72) + 4
    x0 = max(0, int(cx) - rad)
    x1 = min(W, int(cx) + rad + 1)
    y0 = max(0, int(cy) - rad)
    y1 = min(H, int(cy) + rad + 1)
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = xx - cx
    dy = yy - cy
    ca = math.cos(angle)
    sa = math.sin(angle)
    # Local coords: u along leaf length [-0.5*L, +0.5*L], v across width
    u = (dx * ca + dy * sa) / max(length * 0.5, 1.0)
    v = (-dx * sa + dy * ca) / max(width * 0.5, 1.0)
    # Natural gentle curvature along midrib
    v = v - bend * (u * u - 0.25)

    # Pointed botanical leaf profile: wider slightly below center, tapering to sharp tip at u=+1
    t = np.clip((u + 1.0) * 0.5, 0.0, 1.0)
    profile = np.sin(np.pi * np.power(t, 0.82)) * np.power(np.clip(1.0 - 0.18 * t, 0.0, 1.0), 0.35)
    profile = np.power(np.clip(profile, 0.0, 1.0), 1.0 / sharpness)

    inside_u = (u >= -1.02) & (u <= 1.02)
    dist = np.abs(v) - profile
    aa = 2.4 / max(width * 0.5, 2.0)
    mask = np.clip((aa - dist) / (2.0 * aa), 0.0, 1.0)
    mask = mask * mask * (3.0 - 2.0 * mask)
    # Taper ends smoothly
    end_mask = np.clip((1.0 - np.abs(u)) / 0.05, 0.0, 1.0)
    alpha = np.where(inside_u, mask * end_mask, 0.0)
    if np.max(alpha) < 0.01:
        return

    # Shading: longitudinal base->tip gradient + subtle midrib & lateral venation + fold shading
    c0 = np.array(col_base, dtype=np.float32)
    c1 = np.array(col_tip, dtype=np.float32)
    grad = np.clip(t, 0.0, 1.0)[..., None]
    rgb = c0 * (1.0 - grad) + c1 * grad

    # Left-right subtle leaf fold lighting (catches sunlight on one half of blade)
    fold = 1.0 + 0.09 * np.tanh(v * 2.2) - 0.10 * np.clip(np.abs(v) / np.maximum(profile, 0.15), 0.0, 1.0) ** 2
    # Central midrib
    midrib = np.exp(-((v * 9.0) ** 2)) * (1.0 - 0.5 * t) * vein_boost
    # Chevron lateral veins
    lat_phase = (t * 7.5 - np.abs(v) * 1.8) * np.pi * 2.0
    lat_vein = (0.5 + 0.5 * np.cos(lat_phase)) ** 6 * (1.0 - np.abs(v)) * (vein_boost * 0.45)

    rgb = rgb * fold[..., None] + (midrib + lat_vein)[..., None] * np.array([0.85, 1.0, 0.55], dtype=np.float32)
    rgb = np.clip(rgb, 0.0, 1.0)
    _blend_over(canvas, rgb, alpha, y0, y1, x0, x1)


def draw_twig(canvas: np.ndarray, p0, p1, r0: float, r1: float, col: tuple):
    """Draw a tapered woody stem/twig segment."""
    H, W, _ = canvas.shape
    x0_p, y0_p = p0
    x1_p, y1_p = p1
    pad = int(max(r0, r1)) + 4
    bx0 = max(0, int(min(x0_p, x1_p)) - pad)
    bx1 = min(W, int(max(x0_p, x1_p)) + pad + 1)
    by0 = max(0, int(min(y0_p, y1_p)) - pad)
    by1 = min(H, int(max(y0_p, y1_p)) + pad + 1)
    if bx1 <= bx0 or by1 <= by0:
        return
    yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
    vx = x1_p - x0_p
    vy = y1_p - y0_p
    l2 = max(vx * vx + vy * vy, 1e-4)
    t = np.clip(((xx - x0_p) * vx + (yy - y0_p) * vy) / l2, 0.0, 1.0)
    px = x0_p + t * vx
    py = y0_p + t * vy
    d = np.hypot(xx - px, yy - py)
    r = r0 * (1.0 - t) + r1 * t
    alpha = np.clip((r + 1.0 - d) / 2.0, 0.0, 1.0)
    shade = 0.85 + 0.25 * np.clip(1.0 - d / np.maximum(r, 1.0), 0.0, 1.0)
    rgb = np.array(col, dtype=np.float32)[None, None, :] * shade[..., None]
    _blend_over(canvas, np.clip(rgb, 0.0, 1.0), alpha, by0, by1, bx0, bx1)


def draw_flower_5petal(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
    rot: float,
    col_outer: tuple,
    col_inner: tuple,
    col_center: tuple,
    petals: int = 5,
    elong: float = 0.48,
):
    """Draw a crisp 5-petal botanical blossom with shaded throat and stamen center."""
    H, W, _ = canvas.shape
    rad = int(radius * 1.25) + 4
    x0 = max(0, int(cx) - rad)
    x1 = min(W, int(cx) + rad + 1)
    y0 = max(0, int(cy) - rad)
    y1 = min(H, int(cy) + rad + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - cx) / max(radius, 1.0)
    dy = (yy - cy) / max(radius, 1.0)
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx) - rot

    # Smooth organic 5-lobe petal envelope
    lobe = np.power(0.5 + 0.5 * np.cos(petals * ang), 0.65)
    rmax = elong + (1.0 - elong) * lobe
    aa = 1.6 / max(radius, 2.0)
    alpha = np.clip((rmax + aa - r) / (2.0 * aa), 0.0, 1.0)
    if np.max(alpha) < 0.01:
        return

    t = np.clip(r / np.maximum(rmax, 0.1), 0.0, 1.0)
    c_in = np.array(col_inner, dtype=np.float32)
    c_out = np.array(col_outer, dtype=np.float32)
    c_ctr = np.array(col_center, dtype=np.float32)

    # Petal crease shading between lobes
    crease = 0.86 + 0.18 * lobe
    rgb = (c_in * (1.0 - t[..., None]) + c_out * t[..., None]) * crease[..., None]

    # Golden/bright stamen center dot
    ctr_mask = np.clip((0.26 - r) / 0.10, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - ctr_mask) + c_ctr * ctr_mask
    _blend_over(canvas, np.clip(rgb, 0.0, 1.0), alpha, y0, y1, x0, x1)


def dilate_alpha_rgb(rgba: np.ndarray, iterations: int = 12) -> np.ndarray:
    """
    Bleed opaque RGB colors outward into transparent pixels so bilinear filtering and
    mipmaps never produce dark/white halos on alpha-cutout foliage.
    """
    out = rgba.copy()
    rgb = out[..., :3]
    valid = out[..., 3] > 0.15
    for _ in range(iterations):
        # 8-neighbor average of valid pixels
        acc = np.zeros_like(rgb)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                sh_v = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
                sh_c = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
                acc += sh_c * sh_v[..., None]
                cnt += sh_v.astype(np.float32)
        fill = (~valid) & (cnt > 0.5)
        if not np.any(fill):
            break
        rgb[fill] = acc[fill] / cnt[fill, None]
        valid = valid | fill
    out[..., :3] = rgb
    return out


# =============================================================================
# 16 FOLIAGE TILE PAINTERS (512x512 each, high fill density, natural silhouette)
# =============================================================================

def paint_broadleaf_cluster(
    size: int,
    seed: int,
    pal_dark,
    pal_mid,
    pal_hi,
    n_leaves: int = 125,
    leaf_len_range=(68, 118),
    leaf_w_ratio=(0.44, 0.56),
    spread: float = 0.36,
    twig_col=(0.15, 0.12, 0.08),
    add_small_flowers=None,
) -> np.ndarray:
    """
    Lush dense branch cluster of overlapping pointed ovate leaves.
    Layered back-to-front (shadow -> mid -> sunlit highlight) with fine woody twigs.
    Fills ~76-84% of tile while preserving natural jagged leaf silhouette around perimeter!
    """
    rng = np.random.default_rng(seed)
    c = np.zeros((size, size, 4), dtype=np.float32)
    cx0, cy0 = size * 0.5, size * 0.5

    # Draw subtle branching woody twigs radiating from lower-center
    n_twigs = 7
    for i in range(n_twigs):
        ang = rng.uniform(0.0, math.tau)
        r_end = size * rng.uniform(0.24, 0.39)
        p0 = (cx0 + rng.uniform(-16, 16), cy0 + rng.uniform(-16, 16))
        p1 = (cx0 + math.cos(ang) * r_end, cy0 + math.sin(ang) * r_end)
        draw_twig(c, p0, p1, 3.8, 1.4, twig_col)

    # 3 depth layers for lush volumetric shading: shadow core -> body -> outer sunlit tips
    layers = [
        (int(n_leaves * 0.34), pal_dark, 0.00, spread * 0.82, 1.05),
        (int(n_leaves * 0.38), pal_mid,  0.10, spread * 1.02, 0.96),
        (int(n_leaves * 0.28), pal_hi,   0.18, spread * 1.06, 0.88),
    ]
    for count, pal, r_min, r_max, scale_mul in layers:
        for _ in range(count):
            ang = rng.uniform(0.0, math.tau)
            # Biased radial distribution: dense core + organic lobed perimeter
            lobe_mod = 1.0 + 0.14 * math.sin(ang * 5.0 + seed) + 0.09 * math.cos(ang * 3.0 - seed)
            rr = size * (r_min + (r_max - r_min) * (rng.random() ** 0.62)) * lobe_mod
            x = cx0 + math.cos(ang) * rr
            y = cy0 + math.sin(ang) * rr
            # Keep leaves cleanly inside tile with 10px margin so zero clipping!
            l_len = rng.uniform(*leaf_len_range) * scale_mul
            l_w = l_len * rng.uniform(*leaf_w_ratio)
            margin = l_len * 0.52 + 8.0
            x = float(np.clip(x, margin, size - margin))
            y = float(np.clip(y, margin, size - margin))

            leaf_ang = ang + rng.uniform(-0.85, 0.85)
            jitter = rng.uniform(0.88, 1.12, size=3)
            c_base = tuple(np.clip(np.array(pal[0]) * jitter, 0.0, 1.0))
            c_tip = tuple(np.clip(np.array(pal[1]) * jitter, 0.0, 1.0))
            draw_leaf(
                c, x, y, l_len, l_w, leaf_ang,
                c_base, c_tip,
                vein_boost=0.075,
                bend=rng.uniform(-0.14, 0.14),
            )

    if add_small_flowers is not None:
        fl_count, fl_rad, fl_outer, fl_inner, fl_ctr = add_small_flowers
        for _ in range(fl_count):
            ang = rng.uniform(0.0, math.tau)
            rr = size * rng.uniform(0.04, spread * 0.95)
            x = float(np.clip(cx0 + math.cos(ang) * rr, fl_rad[1] + 10, size - fl_rad[1] - 10))
            y = float(np.clip(cy0 + math.sin(ang) * rr, fl_rad[1] + 10, size - fl_rad[1] - 10))
            r_f = rng.uniform(*fl_rad)
            draw_flower_5petal(
                c, x, y, r_f, rng.uniform(0, math.tau),
                fl_outer, fl_inner, fl_ctr,
                petals=5, elong=0.45,
            )

    return c


def paint_palm_frond(size: int = 512, seed: int = 77) -> np.ndarray:
    """
    Dense feathery Royal Palm pinnate frond (bottom-to-top along Y, base at y=0, tip at y=size).
    High coverage across width so bent 3D frond ribbons look silky, full, and glossy!
    """
    rng = np.random.default_rng(seed)
    c = np.zeros((size, size, 4), dtype=np.float32)
    cx = size * 0.5

    # Central green-yellow rachis stem running from bottom (y=6) to top (y=size-14)
    draw_twig(c, (cx, 4), (cx, size - 16), 9.5, 2.2, (0.28, 0.42, 0.14))

    # 62 pairs of dense arching pinnate leaflets (two subtle layers for fullness, rooted directly on rachis!)
    n_pairs = 64
    for layer in range(2):
        for i in range(n_pairs):
            t = (i + 0.5 * layer) / float(n_pairs)  # 0 at base, 1 at tip
            y_pos = 16.0 + t * (size - 34.0)
            # Envelope: full across middle, tapering cleanly to tip
            env = math.sin(math.pi * (0.10 + 0.88 * t)) ** 0.62
            leaflet_len = size * (0.16 + 0.34 * env) * rng.uniform(0.92, 1.06)
            leaflet_w = size * (0.032 + 0.016 * env) * rng.uniform(0.90, 1.12)

            for side in (-1.0, 1.0):
                # Leaflets attach cleanly right at central rachis (no empty center slit!)
                base_ang = (math.pi * 0.5) - side * (1.16 - 0.56 * t) + rng.uniform(-0.07, 0.07)
                lx = cx + side * (leaflet_len * 0.34)
                ly = y_pos + math.sin(base_ang) * (leaflet_len * 0.32)
                # Layer 0 = deep olive-green shadowed leaflets; Layer 1 = muted sunlit subtropical palm green
                if layer == 0:
                    cb = (0.095, 0.145, 0.052)
                    ct = (0.155, 0.220, 0.078)
                else:
                    cb = (0.135, 0.198, 0.070)
                    ct = (0.225, 0.305, 0.108)
                j = rng.uniform(0.88, 1.12, size=3)
                draw_leaf(
                    c, lx, ly, leaflet_len, leaflet_w, base_ang,
                    tuple(np.clip(np.array(cb) * j, 0.0, 1.0)),
                    tuple(np.clip(np.array(ct) * j, 0.0, 1.0)),
                    vein_boost=0.07,
                    bend=side * rng.uniform(0.08, 0.18),
                    sharpness=1.35,
                )
    # Re-stroke natural olive-green central rachis stem
    draw_twig(c, (cx, 6), (cx, size - 14), 8.5, 2.2, (0.26, 0.35, 0.12))
    return c


def paint_phoenix_tile(size: int = 512, seed: int = 88, with_flowers: bool = False) -> np.ndarray:
    """
    Flamboyant / Phoenix tree (凤凰木式) feathery bipinnate foliage,
    optionally crowned with lush fiery orange-red 5-petal blossom clusters.
    """
    rng = np.random.default_rng(seed)
    c = np.zeros((size, size, 4), dtype=np.float32)
    cx0, cy0 = size * 0.5, size * 0.5

    # Draw 22 radiating bipinnate fern-like frond sprays (rooted right at center so zero center hole!)
    n_fronds = 22
    for f in range(n_fronds):
        ang = (f / float(n_fronds)) * math.tau + rng.uniform(-0.18, 0.18)
        r_start = size * rng.uniform(0.00, 0.04)
        r_len = size * rng.uniform(0.32, 0.43)
        sx = cx0 + math.cos(ang) * r_start
        sy = cy0 + math.sin(ang) * r_start
        ex = cx0 + math.cos(ang) * (r_start + r_len)
        ey = cy0 + math.sin(ang) * (r_start + r_len)
        draw_twig(c, (sx, sy), (ex, ey), 2.6, 1.0, (0.18, 0.25, 0.09))

        # Tiny feathery leaflets along each frond
        n_pin = 15
        for k in range(n_pin):
            t = (k + 0.35) / float(n_pin)
            px = sx + (ex - sx) * t
            py = sy + (ey - sy) * t
            env = math.sin(math.pi * (0.12 + 0.84 * t))
            plen = 34.0 * (0.58 + 0.65 * env)
            pw = 14.0 * (0.65 + 0.45 * env)
            for side in (-1.0, 1.0):
                pa = ang + side * (1.05 - 0.35 * t)
                lx = float(np.clip(px + math.cos(pa) * plen * 0.42, 20, size - 20))
                ly = float(np.clip(py + math.sin(pa) * plen * 0.42, 20, size - 20))
                j = rng.uniform(0.86, 1.14, size=3)
                if f % 3 == 0:
                    cb, ct = (0.105, 0.160, 0.055), (0.170, 0.242, 0.082)
                else:
                    cb, ct = (0.145, 0.218, 0.072), (0.235, 0.318, 0.108)
                draw_leaf(
                    c, lx, ly, plen, pw, pa,
                    tuple(np.clip(np.array(cb) * j, 0, 1)),
                    tuple(np.clip(np.array(ct) * j, 0, 1)),
                    vein_boost=0.05, bend=0.05,
                )

    if with_flowers:
        # Rich billowing clusters of fiery vermilion / orange-red flamboyant blossoms!
        for _ in range(44):
            ang = rng.uniform(0.0, math.tau)
            rr = size * (rng.random() ** 0.58) * 0.38
            fx = float(np.clip(cx0 + math.cos(ang) * rr, 36, size - 36))
            fy = float(np.clip(cy0 + math.sin(ang) * rr, 36, size - 36))
            rad = rng.uniform(22.0, 38.0)
            tone = rng.uniform(0.0, 1.0)
            if tone < 0.35:
                c_out, c_in = (0.86, 0.16, 0.04), (0.98, 0.38, 0.08)
            elif tone < 0.75:
                c_out, c_in = (0.94, 0.24, 0.05), (1.00, 0.52, 0.12)
            else:
                c_out, c_in = (0.76, 0.12, 0.03), (0.95, 0.30, 0.06)
            draw_flower_5petal(
                c, fx, fy, rad, rng.uniform(0, math.tau),
                c_out, c_in, (0.98, 0.82, 0.22),
                petals=5, elong=0.40,
            )
    return c


def paint_purple_flowering_tile(size: int = 512, seed: int = 99) -> np.ndarray:
    """
    Pink-purple / lavender-magenta campus flowering small tree (like 09_钟塔楼_街景.jpg).
    Fresh green foliage densely laden with soft rose-pink & purple-magenta 5-petal blossoms.
    """
    c = paint_broadleaf_cluster(
        size=size,
        seed=seed,
        pal_dark=((0.115, 0.170, 0.062), (0.175, 0.245, 0.088)),
        pal_mid=((0.170, 0.240, 0.085), (0.255, 0.340, 0.120)),
        pal_hi=((0.235, 0.315, 0.112), (0.325, 0.415, 0.150)),
        n_leaves=105,
        leaf_len_range=(60, 98),
        spread=0.36,
    )
    rng = np.random.default_rng(seed + 501)
    cx0, cy0 = size * 0.5, size * 0.5
    # Abundant clusters of lavender-purple & rosy-pink blossoms
    for _ in range(42):
        ang = rng.uniform(0.0, math.tau)
        rr = size * (rng.random() ** 0.55) * 0.39
        fx = float(np.clip(cx0 + math.cos(ang) * rr, 36, size - 36))
        fy = float(np.clip(cy0 + math.sin(ang) * rr, 36, size - 36))
        rad = rng.uniform(22.0, 39.0)
        tone = rng.uniform(0.0, 1.0)
        if tone < 0.45:
            # Vibrant lilac-purple / bauhinia magenta
            c_out, c_in = (0.64, 0.24, 0.68), (0.86, 0.54, 0.88)
        elif tone < 0.80:
            # Soft rosy pink-purple (matching 09_钟塔楼_街景.jpg)
            c_out, c_in = (0.78, 0.34, 0.64), (0.94, 0.68, 0.84)
        else:
            # Deeper violet-plum shadow bloom
            c_out, c_in = (0.48, 0.16, 0.56), (0.74, 0.40, 0.78)
        draw_flower_5petal(
            c, fx, fy, rad, rng.uniform(0, math.tau),
            c_out, c_in, (0.98, 0.90, 0.55),
            petals=5, elong=0.42,
        )
    return c


def paint_lakeside_reeds(size: int = 512, seed: int = 123) -> np.ndarray:
    """
    Xuehai lakeside water grass / reed tussock (anchored at bottom edge y=0, fanning up to y=size-12).
    Lush olive-green arching blades + characteristic reddish-bronze young tips seen in 13_学海栈道.jpeg!
    """
    rng = np.random.default_rng(seed)
    c = np.zeros((size, size, 4), dtype=np.float32)

    # 68 slender arching grass/reed blades rooted near bottom center
    for i in range(68):
        bx = size * (0.5 + rng.uniform(-0.26, 0.26))
        by = rng.uniform(0.0, 18.0)
        h_blade = size * rng.uniform(0.56, 0.94)
        lean = (bx - size * 0.5) * rng.uniform(0.85, 1.75) + rng.uniform(-55, 55)
        w_base = rng.uniform(11.0, 21.0)

        # Render curved blade via 8 tapered overlapping segments for graceful arc
        is_redtip = (i % 6 == 0)
        is_dark = (i % 3 == 0)
        if is_redtip:
            col_b = np.array([0.14, 0.24, 0.08], dtype=np.float32)
            col_t = np.array([0.48, 0.18, 0.10], dtype=np.float32)
        elif is_dark:
            col_b = np.array([0.07, 0.17, 0.05], dtype=np.float32)
            col_t = np.array([0.18, 0.34, 0.09], dtype=np.float32)
        else:
            col_b = np.array([0.11, 0.24, 0.07], dtype=np.float32)
            col_t = np.array([0.30, 0.47, 0.14], dtype=np.float32)

        segs = 8
        pts = []
        for s in range(segs + 1):
            t = s / float(segs)
            px = bx + lean * (t ** 1.45)
            py = by + h_blade * t - 0.10 * abs(lean) * (t ** 2.2)
            pts.append((px, py))
        for s in range(segs):
            t0 = s / float(segs)
            t1 = (s + 1) / float(segs)
            r0 = w_base * 0.5 * (1.0 - 0.85 * t0)
            r1 = w_base * 0.5 * (1.0 - 0.85 * t1)
            cm = col_b * (1.0 - t1) + col_t * t1
            draw_twig(c, pts[s], pts[s + 1], r0, max(r1, 0.9), tuple(cm))

    # Add 5 delicate warm-tan feathery reed seed plumes near top
    for _ in range(5):
        px = size * rng.uniform(0.28, 0.72)
        py = size * rng.uniform(0.68, 0.88)
        ang = math.pi * 0.5 + rng.uniform(-0.35, 0.35)
        draw_twig(c, (px - math.cos(ang) * 90, py - math.sin(ang) * 90), (px, py), 2.5, 1.5, (0.22, 0.30, 0.12))
        for k in range(10):
            t = k / 9.0
            sx = px + math.cos(ang) * (t * 48.0 - 16.0) + rng.uniform(-5, 5)
            sy = py + math.sin(ang) * (t * 48.0 - 16.0) + rng.uniform(-5, 5)
            draw_leaf(c, sx, sy, 22.0, 8.0, ang + rng.uniform(-0.6, 0.6), (0.48, 0.40, 0.24), (0.68, 0.60, 0.42), vein_boost=0.02)

    return c


def paint_water_lily_pad(size: int = 512, seed: int = 200, bronze_tint: bool = False) -> np.ndarray:
    """
    True botanical floating water lily pad (睡莲叶): round slightly wavy circular leaf
    with crisp V-shaped sinus notch to center, radiating branching veins, glossy green/bronze tone.
    """
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cx, cy = size * 0.5, size * 0.5
    dx = (xx - cx) / (size * 0.46)
    dy = (yy - cy) / (size * 0.46)
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)  # -pi..pi, notch centered at ang = -pi/2 (bottom)

    # Gentle organic rim undulation
    rim = 0.96 + 0.025 * np.sin(ang * 7.0 + seed) + 0.015 * np.cos(ang * 11.0 - seed)
    circle_a = np.clip((rim + 0.015 - r) / 0.030, 0.0, 1.0)

    # True botanical V-notch (sinus) opening cleanly to the outer edge at bottom (-pi/2)
    d_ang = np.abs(np.arctan2(np.sin(ang + math.pi * 0.5), np.cos(ang + math.pi * 0.5)))
    notch_half = 0.24 + 0.06 * r  # V-wedge widening slightly toward edge
    # Rounded inner apex at r ~ 0.06
    in_notch = (d_ang < notch_half) & (r > 0.05)
    notch_dist = (d_ang - notch_half) * np.maximum(r, 0.12)
    notch_a = np.clip((notch_dist + 0.018) / 0.032, 0.0, 1.0)
    # Smoothly keep center attachment point solid
    center_keep = np.clip((0.085 - r) / 0.04, 0.0, 1.0)
    alpha = circle_a * np.maximum(notch_a, center_keep)

    # Surface color: rich glossy lily pad green + radial veins + subtle mottled spots
    n_mottle = fbm_2d(size, size, [(6, 0.5), (16, 0.35), (40, 0.15)], seed)
    if bronze_tint:
        c_ctr = np.array([0.12, 0.28, 0.08], dtype=np.float32)
        c_mid = np.array([0.16, 0.31, 0.09], dtype=np.float32)
        c_edge = np.array([0.28, 0.18, 0.11], dtype=np.float32)
    else:
        c_ctr = np.array([0.08, 0.24, 0.07], dtype=np.float32)
        c_mid = np.array([0.12, 0.32, 0.09], dtype=np.float32)
        c_edge = np.array([0.15, 0.26, 0.07], dtype=np.float32)

    t_r = np.clip(r, 0.0, 1.0)
    rgb = c_ctr * (1.0 - t_r[..., None]) + c_mid * t_r[..., None]
    edge_blend = np.clip((t_r - 0.72) / 0.26, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - edge_blend) + c_edge * edge_blend
    rgb *= (0.86 + 0.28 * n_mottle[..., None])

    # 18 crisp radiating primary veins + bifurcating outer veins
    v1 = np.power(0.5 + 0.5 * np.cos(18.0 * ang + 0.12 * np.sin(r * 8.0)), 14.0) * (1.0 - 0.35 * t_r)
    v2 = np.power(0.5 + 0.5 * np.cos(36.0 * ang), 18.0) * np.clip((t_r - 0.35) / 0.5, 0.0, 1.0) * 0.65
    veins = np.clip(v1 + v2, 0.0, 1.0) * (1.0 - center_keep * 0.5)
    rgb += veins[..., None] * np.array([0.12, 0.18, 0.07], dtype=np.float32)

    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0.0, 1.0)
    rgba[..., 3] = np.clip(alpha, 0.0, 1.0)
    return rgba


def paint_water_lily_flower(size: int = 512, seed: int = 210) -> np.ndarray:
    """
    Sculpted water lily blossom top-down rosette (for 3D cupped water lily flowers):
    Multi-layered pointed pale pink-white lotus petals opening around a bright golden stamen crown!
    """
    c = np.zeros((size, size, 4), dtype=np.float32)
    cx, cy = size * 0.5, size * 0.5

    # Outer ring: 10 pointed soft rose-pink petals
    for k in range(10):
        ang = (k / 10.0) * math.tau + 0.15
        px = cx + math.cos(ang) * (size * 0.24)
        py = cy + math.sin(ang) * (size * 0.24)
        draw_leaf(c, px, py, size * 0.44, size * 0.15, ang, (0.94, 0.78, 0.84), (0.88, 0.42, 0.58), vein_boost=0.05, bend=0.0, sharpness=1.35)

    # Middle ring: 10 luminous blush-white petals offset by half step
    for k in range(10):
        ang = ((k + 0.5) / 10.0) * math.tau + 0.15
        px = cx + math.cos(ang) * (size * 0.19)
        py = cy + math.sin(ang) * (size * 0.19)
        draw_leaf(c, px, py, size * 0.36, size * 0.13, ang, (0.99, 0.94, 0.94), (0.93, 0.56, 0.68), vein_boost=0.04, bend=0.0, sharpness=1.35)

    # Inner ring: 8 creamy-white petals
    for k in range(8):
        ang = (k / 8.0) * math.tau + 0.3
        px = cx + math.cos(ang) * (size * 0.12)
        py = cy + math.sin(ang) * (size * 0.12)
        draw_leaf(c, px, py, size * 0.24, size * 0.095, ang, (1.0, 0.96, 0.78), (0.98, 0.78, 0.84), vein_boost=0.03, bend=0.0, sharpness=1.3)

    # Bright golden-yellow stamen center
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.hypot(xx - cx, yy - cy) / (size * 0.115)
    ang = np.arctan2(yy - cy, xx - cx)
    stamen_a = np.clip((1.05 + 0.14 * np.cos(18.0 * ang) - r) / 0.14, 0.0, 1.0)
    stamen_rgb = np.zeros((size, size, 3), dtype=np.float32)
    stamen_rgb[..., 0] = 0.98
    stamen_rgb[..., 1] = 0.76 + 0.14 * np.clip(r, 0, 1)
    stamen_rgb[..., 2] = 0.12 + 0.10 * np.clip(1.0 - r, 0, 1)
    _blend_over(c, stamen_rgb, stamen_a, 0, size, 0, size)
    return c


# =============================================================================
# 16 OPAQUE SURFACE & BUMP TILE PAINTERS (bark, whitewash, stakes, red soil, rock, cores)
# =============================================================================

def paint_surface_and_bump_atlases(size_rgb: int = 2048, size_bump: int = 1024):
    """Build 4x4 opaque surface albedo atlas + matching 4x4 grayscale height/bump atlas."""
    atlas_rgb = np.zeros((size_rgb, size_rgb, 4), dtype=np.float32)
    atlas_rgb[..., 3] = 1.0
    atlas_bump = np.full((size_bump, size_bump, 4), 0.5, dtype=np.float32)
    atlas_bump[..., 3] = 1.0

    tr = size_rgb // 4
    tb = size_bump // 4

    def place_tile(name: str, rgb_tile: np.ndarray, bump_tile: np.ndarray):
        col, row = SURFACE_TILES[name]
        # Note: row=0 is bottom in UV space, which corresponds to bottom of array AFTER flipud ->
        # Actually save_rgba_png does np.flipud(arr), so row=0 in UV = BOTTOM of image = LAST rows in top-down array!
        # Let's place directly in UV-aligned bottom-to-top array (y=0 bottom, y=H-1 top), then flipud once when saving!
        y0r, y1r = row * tr, (row + 1) * tr
        x0r, x1r = col * tr, (col + 1) * tr
        atlas_rgb[y0r:y1r, x0r:x1r, :3] = np.clip(rgb_tile, 0.0, 1.0)

        # Downsample bump tile cleanly by 2x if needed
        if bump_tile.shape[0] == tr and tb * 2 == tr:
            b_small = 0.25 * (
                bump_tile[0::2, 0::2] + bump_tile[1::2, 0::2] +
                bump_tile[0::2, 1::2] + bump_tile[1::2, 1::2]
            )
        else:
            b_small = bump_tile[:tb, :tb]
        y0b, y1b = row * tb, (row + 1) * tb
        x0b, x1b = col * tb, (col + 1) * tb
        atlas_bump[y0b:y1b, x0b:x1b, 0] = np.clip(b_small, 0.0, 1.0)
        atlas_bump[y0b:y1b, x0b:x1b, 1] = np.clip(b_small, 0.0, 1.0)
        atlas_bump[y0b:y1b, x0b:x1b, 2] = np.clip(b_small, 0.0, 1.0)

    yy, xx = np.mgrid[0:tr, 0:tr].astype(np.float32) / float(tr)

    # 1. palm_bark: Smooth light ash-grey Royal Palm trunk with horizontal leaf-scar rings
    n_fine = fbm_2d(tr, tr, [(8, 0.45), (24, 0.35), (64, 0.20)], 301)
    wobble = 0.018 * np.sin(xx * math.tau * 2.0 + n_fine * 2.5)
    rings = np.power(0.5 + 0.5 * np.sin((yy + wobble) * math.tau * 18.0), 4.0)
    base_val = 0.61 + 0.09 * n_fine - 0.11 * rings
    rgb = np.stack([base_val * 1.01, base_val * 0.99, base_val * 0.94], axis=-1)
    bump = 0.60 - 0.32 * rings + 0.12 * n_fine
    place_tile("palm_bark", rgb, bump)

    # 2. palm_bark_white: Whitewashed lower palm trunk (z=0..1.2m) matching 10_教学楼山墙
    n_w = fbm_2d(tr, tr, [(8, 0.5), (32, 0.3), (96, 0.2)], 302)
    lime = 0.84 + 0.07 * n_w - 0.05 * rings
    # Subtle earthy splash near bottom edge (yy < 0.12)
    dirt = np.clip((0.12 - yy) / 0.12, 0.0, 1.0) * (0.4 + 0.6 * n_w)
    rgb = np.stack([
        lime * (1.0 - 0.30 * dirt) + 0.36 * 0.30 * dirt,
        lime * 0.99 * (1.0 - 0.35 * dirt) + 0.24 * 0.35 * dirt,
        lime * 0.96 * (1.0 - 0.42 * dirt) + 0.16 * 0.42 * dirt,
    ], axis=-1)
    place_tile("palm_bark_white", rgb, 0.55 - 0.20 * rings + 0.10 * n_w)

    # 3. palm_crownshaft: Fresh smooth fibrous green palm crownshaft
    v_fib = value_noise_2d(tr, tr, 64, 303) * 0.4 + value_noise_2d(tr, tr, 16, 304) * 0.6
    streak = np.sin(xx * math.tau * 28.0 + v_fib * 4.0) * 0.04
    rgb = np.stack([
        0.16 + 0.07 * v_fib + streak * 0.5,
        0.34 + 0.11 * v_fib + streak,
        0.10 + 0.04 * v_fib,
    ], axis=-1)
    place_tile("palm_crownshaft", rgb, 0.50 + 0.18 * v_fib + streak * 2.0)

    # 4. broadleaf_bark: Furrowed grey-brown subtropical bark (banyan/camphor look)
    n_v = value_noise_2d(tr, tr, 12, 305)
    n_f = fbm_2d(tr, tr, [(16, 0.4), (48, 0.35), (128, 0.25)], 306)
    furrow = np.sin((xx * 22.0 + n_v * 3.2) * math.tau)
    ridge = np.clip(0.5 + 0.5 * furrow, 0.0, 1.0)
    lichen = np.clip((n_v - 0.68) * 3.5, 0.0, 1.0) * 0.45
    r_b = 0.22 + 0.11 * ridge + 0.07 * n_f - 0.05 * lichen
    g_b = 0.19 + 0.09 * ridge + 0.06 * n_f + 0.04 * lichen
    b_b = 0.15 + 0.07 * ridge + 0.05 * n_f - 0.02 * lichen
    place_tile("broadleaf_bark", np.stack([r_b, g_b, b_b], axis=-1), 0.25 + 0.55 * ridge + 0.18 * n_f)

    # 5. bark_whitewash: Whitewashed lower broadleaf trunk (chalky lime over furrowed bark)
    lime_v = 0.81 + 0.08 * ridge + 0.06 * n_f
    rgb = np.stack([lime_v * 1.00, lime_v * 0.99, lime_v * 0.96], axis=-1)
    place_tile("bark_whitewash", rgb, 0.35 + 0.45 * ridge + 0.15 * n_f)

    # 6. wood_stake: Warm debarked eucalyptus/pine timber stake for sapling tripod
    n_s = fbm_2d(tr, tr, [(8, 0.5), (32, 0.3), (96, 0.2)], 308)
    grain = 0.5 + 0.5 * np.sin((xx * 18.0 + n_s * 2.5) * math.tau)
    rgb = np.stack([
        0.44 + 0.12 * grain + 0.06 * n_s,
        0.34 + 0.09 * grain + 0.05 * n_s,
        0.21 + 0.06 * grain + 0.04 * n_s,
    ], axis=-1)
    place_tile("wood_stake", rgb, 0.35 + 0.40 * grain + 0.20 * n_s)

    # 7. red_soil: Maoming laterite reddish-brown tree-pit soil (warm terracotta-ochre crumbs)
    n_soil = fbm_2d(tr, tr, [(8, 0.35), (24, 0.30), (64, 0.22), (160, 0.13)], 310)
    rng_p = np.random.default_rng(311)
    peb = rng_p.random((tr, tr), dtype=np.float32)
    dark_crumb = (peb < 0.08).astype(np.float32) * 0.14
    light_grit = (peb > 0.95).astype(np.float32) * 0.12
    rgb = np.stack([
        0.40 + 0.18 * n_soil - dark_crumb + light_grit,
        0.20 + 0.10 * n_soil - dark_crumb * 0.8 + light_grit * 0.8,
        0.11 + 0.06 * n_soil - dark_crumb * 0.6 + light_grit * 0.7,
    ], axis=-1)
    place_tile("red_soil", rgb, 0.25 + 0.55 * n_soil + light_grit - dark_crumb)

    # 8. lake_rock: Warm weathered ochre-grey subtropical granite boulder (deeper natural stone contrast)
    n_rk = fbm_2d(tr, tr, [(6, 0.38), (18, 0.30), (54, 0.20), (144, 0.12)], 315)
    strata = 0.5 + 0.5 * np.sin((yy * 7.0 + n_rk * 2.8) * math.tau)
    fleck = np.random.default_rng(316).random((tr, tr), dtype=np.float32)
    dk = (fleck < 0.08).astype(np.float32) * 0.16
    lt = (fleck > 0.93).astype(np.float32) * 0.09
    moss = np.clip((0.26 - yy) / 0.26, 0.0, 1.0) * np.clip((n_rk - 0.32) * 2.2, 0.0, 1.0)
    r_r = (0.31 + 0.18 * n_rk + 0.06 * strata - dk + lt) * (1.0 - 0.55 * moss) + 0.11 * moss
    g_r = (0.28 + 0.15 * n_rk + 0.05 * strata - dk + lt) * (1.0 - 0.42 * moss) + 0.16 * moss
    b_r = (0.22 + 0.12 * n_rk + 0.04 * strata - dk + lt) * (1.0 - 0.60 * moss) + 0.07 * moss
    place_tile("lake_rock", np.stack([r_r, g_r, b_r], axis=-1), 0.18 + 0.62 * n_rk + 0.16 * strata - dk)

    # 9. lake_rock_moss: Cooler weathered grey-brown granite with shoreline moss
    r_r2 = (0.27 + 0.16 * n_rk - dk + lt) * (1.0 - 0.55 * moss) + 0.10 * moss
    g_r2 = (0.26 + 0.15 * n_rk - dk + lt) * (1.0 - 0.40 * moss) + 0.15 * moss
    b_r2 = (0.23 + 0.13 * n_rk - dk + lt) * (1.0 - 0.58 * moss) + 0.08 * moss
    place_tile("lake_rock_moss", np.stack([r_r2, g_r2, b_r2], axis=-1), 0.20 + 0.60 * n_rk - dk)

    # 10. core_darkgreen: Deep shadowed olive-forest hedge/shrub core texture
    n_dg = fbm_2d(tr, tr, [(12, 0.35), (32, 0.35), (84, 0.30)], 320)
    rgb = np.stack([0.075 + 0.05 * n_dg, 0.110 + 0.065 * n_dg, 0.040 + 0.025 * n_dg], axis=-1)
    place_tile("core_darkgreen", rgb, 0.25 + 0.55 * n_dg)

    # 11. core_yellowgreen: Warm olive-chartreuse shadowed core for golden-leaf shrubs/hedges
    n_yg = fbm_2d(tr, tr, [(12, 0.35), (32, 0.35), (84, 0.30)], 321)
    rgb = np.stack([0.26 + 0.16 * n_yg, 0.34 + 0.18 * n_yg, 0.06 + 0.05 * n_yg], axis=-1)
    place_tile("core_yellowgreen", rgb, 0.25 + 0.55 * n_yg)

    # 12. lashing_tie: Cloth/hemp lashing collar tying tripod poles to sapling trunk
    weave = 0.5 + 0.5 * np.sin(xx * math.tau * 40.0) * np.cos(yy * math.tau * 20.0)
    rgb = np.stack([0.62 + 0.08 * weave, 0.58 + 0.08 * weave, 0.50 + 0.07 * weave], axis=-1)
    place_tile("lashing_tie", rgb, 0.35 + 0.35 * weave)

    # 13. ground_mulch: Rich dark soil + green moss groundcover base
    n_gm = fbm_2d(tr, tr, [(10, 0.4), (32, 0.35), (96, 0.25)], 323)
    rgb = np.stack([0.08 + 0.08 * n_gm, 0.16 + 0.13 * n_gm, 0.05 + 0.04 * n_gm], axis=-1)
    place_tile("ground_mulch", rgb, 0.25 + 0.50 * n_gm)

    # 14. flower_mulch: Dark bronze-green ornamental flowerbed underlayer
    n_fm = fbm_2d(tr, tr, [(10, 0.4), (32, 0.35), (96, 0.25)], 324)
    rgb = np.stack([0.14 + 0.09 * n_fm, 0.13 + 0.09 * n_fm, 0.06 + 0.04 * n_fm], axis=-1)
    place_tile("flower_mulch", rgb, 0.25 + 0.50 * n_fm)

    # 15. bark_dark_twig: Darker wet/shadowed branch bark
    rgb = np.stack([0.16 + 0.07 * ridge, 0.13 + 0.06 * ridge, 0.10 + 0.05 * ridge], axis=-1)
    place_tile("bark_dark_twig", rgb, 0.30 + 0.45 * ridge)

    # 16. core_flowerbed: Mixed dark foliage & subtle red flowerbed core
    rgb = np.stack([0.22 + 0.14 * n_fm, 0.16 + 0.10 * n_dg, 0.08 + 0.05 * n_fm], axis=-1)
    place_tile("core_flowerbed", rgb, 0.28 + 0.50 * n_fm)

    return atlas_rgb, atlas_bump


def paint_foliage_atlas(size: int = 2048) -> np.ndarray:
    """Assemble the 2048x2048 RGBA 4x4 foliage atlas in UV-aligned (bottom-to-top) coordinates."""
    atlas = np.zeros((size, size, 4), dtype=np.float32)
    t = size // 4  # 512x512 per tile

    tiles = {
        # Fine-tuned directly against 2020 official aerial frame 220 (标准色.json: #2a381c~#303b1d, Lab 22.4/-9.0/11.8)
        # Deep, rich, subdued dark olive-forest canopies — noticeably darker & calmer than #778148 campus lawn!
        "broadleaf_deep": paint_broadleaf_cluster(
            t, 101,
            pal_dark=((0.062, 0.094, 0.038), (0.092, 0.134, 0.052)),
            pal_mid=((0.102, 0.148, 0.056), (0.148, 0.202, 0.076)),
            pal_hi=((0.145, 0.198, 0.075), (0.195, 0.254, 0.096)),
            n_leaves=142, leaf_len_range=(68, 114), spread=0.37,
        ),
        "broadleaf_mid": paint_broadleaf_cluster(
            t, 102,
            pal_dark=((0.078, 0.116, 0.045), (0.116, 0.164, 0.062)),
            pal_mid=((0.126, 0.178, 0.068), (0.178, 0.236, 0.088)),
            pal_hi=((0.172, 0.230, 0.086), (0.228, 0.292, 0.110)),
            n_leaves=138, leaf_len_range=(66, 110), spread=0.37,
        ),
        # Yellow-green spherical shrub & golden hedge calibrated to fence_ref.jpg & 12_书山亭子.jpeg
        "shrub_yellowgreen": paint_broadleaf_cluster(
            t, 103,
            pal_dark=((0.220, 0.300, 0.062), (0.315, 0.405, 0.082)),
            pal_mid=((0.360, 0.468, 0.092), (0.478, 0.578, 0.120)),
            pal_hi=((0.488, 0.598, 0.126), (0.615, 0.700, 0.165)),
            n_leaves=148, leaf_len_range=(56, 94), spread=0.38,
        ),
        "shrub_darkgreen": paint_broadleaf_cluster(
            t, 104,
            pal_dark=((0.068, 0.108, 0.040), (0.106, 0.156, 0.056)),
            pal_mid=((0.118, 0.175, 0.062), (0.174, 0.240, 0.084)),
            pal_hi=((0.172, 0.238, 0.084), (0.232, 0.305, 0.108)),
            n_leaves=152, leaf_len_range=(52, 88), spread=0.39,
            # Subtle occasional tiny red hibiscus-like accent buds seen in 12 & 20
            add_small_flowers=(4, (10.0, 14.0), (0.76, 0.15, 0.11), (0.90, 0.28, 0.16), (0.92, 0.76, 0.22)),
        ),
        "palm_frond": paint_palm_frond(t, 105),
        "phoenix_foliage": paint_phoenix_tile(t, 106, with_flowers=False),
        "phoenix_flower": paint_phoenix_tile(t, 107, with_flowers=True),
        "purple_flower": paint_purple_flowering_tile(t, 108),
        "sapling_leaf": paint_broadleaf_cluster(
            t, 109,
            pal_dark=((0.095, 0.142, 0.052), (0.142, 0.200, 0.070)),
            pal_mid=((0.152, 0.215, 0.075), (0.215, 0.288, 0.100)),
            pal_hi=((0.208, 0.280, 0.098), (0.280, 0.358, 0.128)),
            n_leaves=128, leaf_len_range=(56, 94), spread=0.36,
        ),
        "groundcover": paint_broadleaf_cluster(
            t, 110,
            pal_dark=((0.095, 0.145, 0.052), (0.142, 0.204, 0.072)),
            pal_mid=((0.152, 0.222, 0.076), (0.218, 0.294, 0.102)),
            pal_hi=((0.210, 0.285, 0.098), (0.282, 0.358, 0.128)),
            n_leaves=145, leaf_len_range=(54, 88), spread=0.39,
        ),
        "flowerbed": paint_broadleaf_cluster(
            t, 111,
            pal_dark=((0.105, 0.142, 0.052), (0.162, 0.205, 0.076)),
            pal_mid=((0.165, 0.232, 0.078), (0.238, 0.308, 0.106)),
            pal_hi=((0.290, 0.155, 0.135), (0.415, 0.208, 0.185)),
            n_leaves=130, leaf_len_range=(50, 82), spread=0.38,
            add_small_flowers=(34, (16.0, 26.0), (0.84, 0.18, 0.24), (0.96, 0.42, 0.48), (0.96, 0.82, 0.24)),
        ),
        "lakeside_reeds": paint_lakeside_reeds(t, 112),
        "lily_pad_a": paint_water_lily_pad(t, 113, bronze_tint=False),
        "lily_pad_b": paint_water_lily_pad(t, 114, bronze_tint=True),
        "lily_flower": paint_water_lily_flower(t, 115),
        "broadleaf_shadow": paint_broadleaf_cluster(
            t, 116,
            pal_dark=((0.042, 0.066, 0.028), (0.068, 0.098, 0.038)),
            pal_mid=((0.072, 0.106, 0.042), (0.108, 0.150, 0.056)),
            pal_hi=((0.102, 0.142, 0.054), (0.142, 0.192, 0.072)),
            n_leaves=148, leaf_len_range=(70, 116), spread=0.38,
        ),
    }

    for name, tile_arr in tiles.items():
        col, row = FOLIAGE_TILES[name]
        # Dilate RGB inside each tile separately so colors NEVER bleed across neighboring tiles!
        bled = dilate_alpha_rgb(tile_arr, iterations=14)
        y0, y1 = row * t, (row + 1) * t
        x0, x1 = col * t, (col + 1) * t
        atlas[y0:y1, x0:x1] = bled

    return atlas


def generate_all_base_textures(tex_dir: str, save_rgba_fn):
    """Generate and save the 3 base atlases via Blender's save helper."""
    os.makedirs(tex_dir, exist_ok=True)
    foliage_arr = paint_foliage_atlas(2048)
    # Note: our arrays are already bottom-to-top (UV v=0 at index 0), so save_rgba_fn should NOT flipud!
    img_foliage = save_rgba_fn(foliage_arr, os.path.join(tex_dir, "tex_foliage_atlas.png"), already_bottom_up=True)

    surf_rgb, surf_bump = paint_surface_and_bump_atlases(2048, 1024)
    img_surface = save_rgba_fn(surf_rgb, os.path.join(tex_dir, "tex_bark_surface_atlas.png"), already_bottom_up=True)
    img_bump = save_rgba_fn(surf_bump, os.path.join(tex_dir, "tex_bark_surface_bump.png"), already_bottom_up=True)
    img_bump.colorspace_settings.name = "Non-Color"
    return img_foliage, img_surface, img_bump
