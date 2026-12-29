#!/usr/bin/env python3
"""Procedural 3D launcher icon / splash generator for MAHDI AI ALMAS.
Uses PIL + numpy only (no external artwork)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
FONT_BOLD = os.path.join(RES, "font/jetbrains_mono_bold.ttf")
OUT = os.path.join(ROOT, "output")
os.makedirs(OUT, exist_ok=True)


def lerp_color(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient_map(stops, t):
    """stops: list of (pos, (r,g,b)); t array 0..1 -> (..., 3) uint8"""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), dtype=np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (t >= p0) & (t <= p1)
        if not m.any():
            continue
        local = np.clip((t - p0) / max(1e-6, p1 - p0), 0, 1)
        for k in range(3):
            out[..., k] = np.where(m, c0[k] + (c1[k] - c0[k]) * local, out[..., k])
    return np.clip(out, 0, 255).astype(np.uint8)


def radial_background(size):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x = (xx / (size - 1)) * 2 - 1
    y = (yy / (size - 1)) * 2 - 1
    # cosmic navy / obsidian radial glow, slightly above center
    r = np.sqrt((x * 0.95) ** 2 + ((y + 0.12) * 1.02) ** 2)
    stops = [
        (0.0, (38, 74, 148)),
        (0.18, (27, 48, 116)),
        (0.40, (15, 26, 68)),
        (0.66, (8, 12, 34)),
        (0.86, (4, 6, 18)),
        (1.0, (1, 2, 8)),
    ]
    img = gradient_map(stops, r).astype(np.float32)
    # subtle nebula / aurora bands in violet & cyan
    neb = (np.sin(x * 3.4 + y * 2.1) * 0.5 + 0.5) * (np.cos(y * 4.2 - x * 1.7) * 0.5 + 0.5)
    neb = np.clip(neb * 0.32, 0, 1) * np.clip(1.25 - r, 0, 1)
    img[..., 0] += neb * 70
    img[..., 1] += neb * 24
    img[..., 2] += neb * 110
    # vignette
    vig = np.clip(1.08 - r * 0.55, 0.35, 1.12)
    img *= vig[..., None]
    # fine grain
    rng = np.random.default_rng(42)
    img += rng.normal(0, 1.8, img.shape[:2] + (1,))
    arr = np.clip(img, 0, 255).astype(np.uint8)
    alpha = np.full((size, size, 1), 255, dtype=np.uint8)
    im = Image.fromarray(np.concatenate([arr, alpha], axis=2), "RGBA")
    # stars / sparkles
    d = ImageDraw.Draw(im, "RGBA")
    rnd = random.Random(7)
    for _ in range(140):
        px = rnd.uniform(0.03, 0.97) * size
        py = rnd.uniform(0.03, 0.97) * size
        rad = rnd.uniform(0.0007, 0.0024) * size
        a = int(rnd.uniform(70, 200))
        col = rnd.choice([(255, 255, 255), (180, 235, 255), (255, 226, 170), (200, 180, 255)])
        d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col + (a,))
    return im


def make_ring(size, scale=1.0):
    """Orbital ring with cyan/gold gradient and glow."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x = (xx / (size - 1)) * 2 - 1
    y = (yy / (size - 1)) * 2 - 1
    ang = math.radians(-20)
    xr = x * math.cos(ang) - y * math.sin(ang)
    yr = x * math.sin(ang) + y * math.cos(ang)
    rx, ry = 0.44 * scale, 0.165 * scale
    d = np.sqrt((xr / rx) ** 2 + (yr / ry) ** 2)
    band = np.exp(-((d - 1.0) / 0.022) ** 2)
    glow = np.exp(-((d - 1.0) / 0.09) ** 2) * 0.38
    theta = np.arctan2(yr / ry, xr / rx)
    t = (theta + math.pi) / (2 * math.pi)
    # cyan -> white -> gold -> violet circular gradient
    cols = np.stack([
        120 + 135 * np.cos(t * 2 * math.pi - 0.5),
        200 + 55 * np.sin(t * 2 * math.pi + 0.4),
        235 + 20 * np.cos(t * 2 * math.pi + 0.9),
    ], axis=-1)
    cols = np.clip(cols, 0, 255)
    # front arc brighter than back
    depth = np.clip(0.55 - yr * 1.1, 0.25, 1.0)
    alpha = np.clip((band * 0.95 + glow) * depth, 0, 1) * 255
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = cols.astype(np.uint8)
    rgba[..., 3] = alpha.astype(np.uint8)
    ring = Image.fromarray(rgba, "RGBA")
    # outer soft bloom
    bloom = ring.filter(ImageFilter.GaussianBlur(size * 0.012))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(bloom)
    out.alpha_composite(ring)
    return out


def m_points(size, scale=1.0):
    cx, cy = size * 0.5, size * 0.505
    s = size * scale
    pts = [
        (-0.275, -0.305), (-0.165, -0.305), (0.0, -0.085), (0.165, -0.305), (0.275, -0.305),
        (0.275, 0.305), (0.155, 0.305), (0.155, -0.075), (0.0, 0.155), (-0.155, -0.075),
        (-0.155, 0.305), (-0.275, 0.305),
    ]
    return [(cx + px * s, cy + py * s) for px, py in pts]


def make_mark(size, scale=1.0):
    """Extruded metallic/gemstone M with emerald/cyan/violet/gold gradient, bevel and specular."""
    ss = size
    cx, cy = ss * 0.5, ss * 0.505
    s = ss * scale
    pts = m_points(ss, scale)

    # ---- rear glow behind M
    glow_mask = Image.new("L", (ss, ss), 0)
    gd = ImageDraw.Draw(glow_mask)
    gd.polygon(pts, fill=255)
    glow_col = Image.new("RGBA", (ss, ss), (45, 220, 210, 0))
    glow_col.putalpha(glow_mask.filter(ImageFilter.GaussianBlur(ss * 0.055)).point(lambda v: int(v * 0.75)))
    glow_col2 = Image.new("RGBA", (ss, ss), (140, 90, 255, 0))
    glow_col2.putalpha(glow_mask.filter(ImageFilter.GaussianBlur(ss * 0.1)).point(lambda v: int(v * 0.5)))

    # ---- extrusion (down-right) with stepped shading
    ext = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    ed = ImageDraw.Draw(ext, "RGBA")
    depth = max(12, int(ss * 0.030))
    total_dx, total_dy = ss * 0.010, ss * 0.015
    for i in range(depth, 0, -1):
        f = i / depth
        col = (
            int(18 + 30 * (1 - f)),
            int(28 + 52 * (1 - f)),
            int(58 + 92 * (1 - f)),
            int(248 * (0.6 + 0.4 * (1 - f))),
        )
        shifted = [(x + total_dx * f, y + total_dy * f) for x, y in pts]
        ed.polygon(shifted, fill=col)
    # soften/round extrusion edge
    ext = ext.filter(ImageFilter.GaussianBlur(ss * 0.0025))

    # ---- ambient occlusion under mark
    ao_mask = Image.new("L", (ss, ss), 0)
    ad = ImageDraw.Draw(ao_mask)
    ad.polygon([(x + ss * 0.010, y + ss * 0.014) for x, y in pts], fill=255)
    ao_img = Image.new("RGBA", (ss, ss), (0, 0, 8, 0))
    ao_img.putalpha(ao_mask.filter(ImageFilter.GaussianBlur(ss * 0.035)).point(lambda v: int(v * 0.72)))

    # ---- face mask
    face_mask = Image.new("L", (ss, ss), 0)
    fd = ImageDraw.Draw(face_mask)
    fd.polygon(pts, fill=255)
    m = np.array(face_mask, dtype=np.float32) / 255.0

    yy, xx = np.mgrid[0:ss, 0:ss].astype(np.float32)
    xn = (xx / ss - 0.5) / max(0.001, scale)
    yn = (yy / ss - 0.5) / max(0.001, scale)
    # diagonal gradient emerald -> cyan -> violet -> gold
    t = np.clip((xn + yn) * 1.28 + 0.46, 0, 1)
    stops = [
        (0.0, (28, 168, 112)),
        (0.22, (46, 226, 176)),
        (0.45, (64, 214, 255)),
        (0.70, (132, 104, 255)),
        (0.87, (244, 178, 96)),
        (1.0, (255, 226, 140)),
    ]
    g = gradient_map(stops, t).astype(np.float32)
    # faceted gemstone shading: diagonal facets
    facet = 0.86 + 0.14 * np.sin((xn * 9.5 + yn * 5.2) * math.pi) * np.cos((xn * 5.0 - yn * 8.0) * math.pi)
    g *= facet[..., None]
    # vertical brushed-metal sheen
    sheen = 0.92 + 0.10 * np.sin((xn * 40 + yn * 8) * math.pi) * (0.3 + 0.7 * (1 - np.clip(yn + 0.25, 0, 1)))
    g *= sheen[..., None]
    # top-left light gradient
    light = np.clip(0.72 + 0.45 * (-xn * 0.6 - yn * 0.8 + 0.35), 0.45, 1.28)
    g *= light[..., None]
    g = np.clip(g, 0, 255)
    face_arr = np.zeros((ss, ss, 4), dtype=np.uint8)
    face_arr[..., :3] = g.astype(np.uint8)
    face_arr[..., 3] = (m * 255).astype(np.uint8)
    face = Image.fromarray(face_arr, "RGBA")

    # ---- bevel: inner highlight (top-left) & inner shadow (bottom-right)
    d = ImageDraw.Draw(face, "RGBA")
    lw = max(2, int(ss * 0.006))
    # top-left highlight edge
    hi = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    off = max(1, int(ss * 0.008))
    inner = [(x + off, y + off) for x, y in pts]
    hd.line(pts + [pts[0]], fill=(255, 255, 255, 180), width=lw)
    # keep highlight only inside face
    hi.putalpha(Image.composite(hi.getchannel("A"), Image.new("L", (ss, ss), 0), face_mask))
    face = Image.alpha_composite(face, hi.filter(ImageFilter.GaussianBlur(ss * 0.0018)))

    # inner bottom-right shadow
    sh = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.line([(x - off, y - off) for x, y in pts] + [(pts[0][0] - off, pts[0][1] - off)], fill=(4, 6, 24, 170), width=lw * 2)
    sh.putalpha(Image.composite(sh.getchannel("A"), Image.new("L", (ss, ss), 0), face_mask))
    face = Image.alpha_composite(face, sh.filter(ImageFilter.GaussianBlur(ss * 0.005)))

    # ---- specular streak across top-left
    spec = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    spd = ImageDraw.Draw(spec)
    p1 = (cx - 0.245 * s, cy - 0.20 * s)
    p2 = (cx - 0.175 * s, cy - 0.295 * s)
    p3 = (cx - 0.125 * s, cy - 0.275 * s)
    p4 = (cx - 0.195 * s, cy - 0.175 * s)
    spd.polygon([p1, p2, p3, p4], fill=(255, 255, 255, 90))
    spec.putalpha(Image.composite(spec.getchannel("A"), Image.new("L", (ss, ss), 0), face_mask))
    spec = spec.filter(ImageFilter.GaussianBlur(ss * 0.006))

    # ---- gem accent line down the middle
    accent = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    acd = ImageDraw.Draw(accent)
    acd.line([(cx, cy - 0.065 * s), (cx, cy + 0.135 * s)], fill=(230, 255, 255, 120), width=max(1, int(ss * 0.003)))
    accent.putalpha(Image.composite(accent.getchannel("A"), Image.new("L", (ss, ss), 0), face_mask))
    accent = accent.filter(ImageFilter.GaussianBlur(ss * 0.004))

    out = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    out.alpha_composite(glow_col2)
    out.alpha_composite(glow_col)
    out.alpha_composite(ao_img)
    out.alpha_composite(ext)
    out.alpha_composite(face)
    out.alpha_composite(spec)
    out.alpha_composite(accent)
    return out


def make_sparkles(size, scale=1.0):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    cx, cy = size / 2, size / 2
    stars = [
        (cx + 0.33 * size * scale, cy - 0.31 * size * scale, 0.032 * size * scale, (255, 245, 210)),
        (cx - 0.36 * size * scale, cy + 0.22 * size * scale, 0.022 * size * scale, (165, 240, 255)),
        (cx + 0.20 * size * scale, cy + 0.38 * size * scale, 0.017 * size * scale, (225, 200, 255)),
        (cx + 0.39 * size * scale, cy + 0.10 * size * scale, 0.012 * size * scale, (255, 225, 160)),
    ]
    for x, y, r, col in stars:
        pts = []
        for i in range(8):
            ang = i * math.pi / 4
            rr = r if i % 2 == 0 else r * 0.28
            pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
        d.polygon(pts, fill=col + (240,))
    glow = layer.filter(ImageFilter.GaussianBlur(size * 0.010))
    from PIL import ImageEnhance
    glow.putalpha(glow.getchannel("A").point(lambda v: int(v * 0.55)))
    layer = Image.alpha_composite(glow, layer)
    return layer


def rounded_mask(size, radius_ratio=0.225, circle=False):
    ss = 4
    m = Image.new("L", (size * ss, size * ss), 0)
    d = ImageDraw.Draw(m)
    if circle:
        d.ellipse([0, 0, size * ss - 1, size * ss - 1], fill=255)
    else:
        r = int(size * ss * radius_ratio)
        d.rounded_rectangle([0, 0, size * ss - 1, size * ss - 1], radius=r, fill=255)
    return m.resize((size, size), Image.LANCZOS)


def rim_layer(size, radius_ratio=0.225, circle=False):
    """Golden/cyan rim glow + inner border for legacy icon."""
    ss = 2
    sz = size * ss
    base = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(base, "RGBA")
    # outer gold + cyan dual stroke
    w = max(4, int(sz * 0.012))
    if circle:
        for i in range(w):
            t = i / max(1, w - 1)
            col = lerp_color((60, 225, 255), (255, 205, 105), t)
            d.ellipse([i, i, sz - 1 - i, sz - 1 - i], outline=col + (210,), width=1)
    else:
        r = int(sz * radius_ratio)
        d.rounded_rectangle([0, 0, sz - 1, sz - 1], radius=r, outline=(88, 225, 255, 190), width=w)
        inset = w
        d.rounded_rectangle([inset, inset, sz - 1 - inset, sz - 1 - inset],
                            radius=max(1, r - inset), outline=(255, 208, 110, 140), width=max(2, w // 2))
    rim = base.resize((size, size), Image.LANCZOS)
    glow = rim.filter(ImageFilter.GaussianBlur(size * 0.018))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(rim)
    return out


def render_legacy(size, circle=False):
    bg = radial_background(size)
    ring = make_ring(size, scale=1.0)
    mark = make_mark(size, scale=1.0)
    spark = make_sparkles(size, scale=1.0)
    comp = bg.copy()
    comp.alpha_composite(ring)
    comp.alpha_composite(mark)
    comp.alpha_composite(spark)
    rim = rim_layer(size, circle=circle)
    comp.alpha_composite(rim)
    mask = rounded_mask(size, circle=circle)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(comp, (0, 0), mask)
    return out


def render_adaptive_fg(size):
    # Adaptive layers have 18dp padding on each side; content must stay inside the 66dp safe zone.
    ring = make_ring(size, scale=0.78)
    mark = make_mark(size, scale=0.78)
    # make_mark's own scale multiplies geometry around center; 0.86 puts M width ~0.47 of canvas
    spark = make_sparkles(size, scale=0.8)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(ring)
    out.alpha_composite(mark)
    out.alpha_composite(spark)
    return out


def render_adaptive_bg(size):
    bg = radial_background(size)
    # soft glow behind the mark to give depth within the masked shape
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.sqrt((xx / size - 0.5) ** 2 + (yy / size - 0.5) ** 2)
    glow = np.exp(-(r / 0.30) ** 2)
    arr = np.array(bg, dtype=np.float32)
    arr[..., 0] += glow * 34
    arr[..., 1] += glow * 50
    arr[..., 2] += glow * 90
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def render_monochrome(size):
    """White M on transparent background for Android 13 themed icons."""
    mask = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(mask)
    d.polygon(m_points(size, 0.82), fill=255)
    out = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    out.putalpha(mask)
    return out


def render_wordmark(w=1200, h=360):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    f1 = ImageFont.truetype(FONT_BOLD, 132)
    f2 = ImageFont.truetype(FONT_BOLD, 64)
    # measure split lines
    t1 = "MAHDI"
    t2 = "AI ALMAS"
    # gradient text helper
    def text_layer(text, font, spacing):
        widths = [font.getlength(ch) for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        lh = font.getbbox("M")[3] + 20
        lw = int(total) + 40
        mask = Image.new("L", (lw, lh), 0)
        d = ImageDraw.Draw(mask)
        x = 20
        for ch, cw in zip(text, widths):
            d.text((x, 0), ch, font=font, fill=255)
            x += cw + spacing
        return mask
    m1 = text_layer(t1, f1, 16)
    m2 = text_layer(t2, f2, 22)
    # gradient fill for line 1: emerald->cyan->violet->gold
    def grad_fill(mask, stops):
        ww, hh = mask.size
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        t = (xx / max(1, ww - 1)) * 0.75 + (yy / max(1, hh - 1)) * 0.25
        g = gradient_map(stops, t)
        rgba = np.dstack([g, np.array(mask, dtype=np.uint8)])
        return Image.fromarray(rgba, "RGBA")
    stops = [(0.0, (40, 230, 160)), (0.35, (70, 220, 255)), (0.68, (155, 110, 255)), (1.0, (255, 205, 100))]
    l1 = grad_fill(m1, stops)
    l2 = grad_fill(m2, [(0.0, (255, 225, 150)), (0.5, (255, 255, 255)), (1.0, (120, 230, 255))])
    total_h = l1.height + 30 + l2.height
    y1 = (h - total_h) // 2
    # crisp gradient letters with a faint drop shadow (no bloated glow)
    for layer, y, col in [(l1, y1, (0, 12, 30)), (l2, y1 + l1.height + 30, (0, 12, 30))]:
        shadow = Image.new("RGBA", layer.size, col + (0,))
        shadow.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.45)))
        x = (w - layer.width) // 2
        img.alpha_composite(shadow, (x, y + 5))
        img.alpha_composite(layer, (x, y))
    return img


def save(im, rel_path, size=None):
    path = os.path.join(RES, rel_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if size is not None and im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    im.save(path, "PNG", optimize=True)
    print("wrote", rel_path, im.size)


def main():
    master = render_legacy(1024)
    master.save(os.path.join(OUT, "mahdi-icon-master-1024.png"), "PNG", optimize=True)
    master.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "mahdi-icon-playstore-512.png"), "PNG", optimize=True)
    print("wrote master + play store 512")

    sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    square = {k: render_legacy(v, circle=False) for k, v in sizes.items()}
    round_ = {k: render_legacy(v, circle=True) for k, v in sizes.items()}
    # rerender at 512 then downsample for consistent quality
    sq_src = render_legacy(512)
    rd_src = render_legacy(512, circle=True)
    for k, v in sizes.items():
        save(sq_src, f"mipmap-{k}/ic_launcher.png", v)
        save(rd_src, f"mipmap-{k}/ic_launcher_round.png", v)

    # adaptive icon layers (432 px = 108dp @ xxxhdpi)
    save(render_adaptive_bg(432), "drawable-nodpi/ic_launcher_background.png")
    save(render_adaptive_fg(432), "drawable-nodpi/ic_launcher_foreground.png")
    save(render_monochrome(432), "drawable-nodpi/ic_launcher_monochrome.png")
    # legacy drawable copies for pre-26 AppIconImage reference if needed
    save(sq_src, "drawable-nodpi/ic_launcher_legacy.png", 512)

    # splash assets
    save(master, "drawable-nodpi/splash_icon.png", 512)
    wm = render_wordmark()
    path = os.path.join(RES, "drawable-nodpi/splash_wordmark.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wm.save(path, "PNG", optimize=True)
    print("wrote drawable-nodpi/splash_wordmark.png", wm.size)


if __name__ == "__main__":
    main()
