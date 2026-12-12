# -*- coding: utf-8 -*-
"""Cyberpunk / neon rebrand icons for Slexion Browser.

Generates a full-bleed neon circle mark (supersampled 8x) plus variants and
writes them directly into the Chromium source tree, replacing the Chromium
artwork in place (same filenames, same formats, same icon sizes).
"""

from _paths import SRC, BRANDWORK as WORK
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 8                 # supersample factor for the 256 master
MASTER = 256 * SS

CYAN    = (0, 240, 255)
MAGENTA = (255, 46, 151)
VIOLET  = (157, 78, 221)
INK     = (18, 22, 40)
INK_OUT = (5, 6, 12)
PAPER   = (242, 245, 251)
GLYPH_W = (236, 246, 255)

# ---------------------------------------------------------------- helpers ---

def radial_bg(size, inner, outer):
    g = Image.radial_gradient("L").resize((size, size))
    a = Image.new("RGB", (size, size), inner)
    b = Image.new("RGB", (size, size), outer)
    return Image.composite(b, a, g).convert("RGBA")

def circle_mask(size):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    pad = size * 0.004
    d.ellipse([pad, pad, size - pad, size - pad], fill=255)
    return m

def clip_circle(layer, size):
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(layer, (0, 0), circle_mask(size))
    return out

def add_glow(base, layer, radius, passes=2):
    base = base.copy()
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(passes):
        base.alpha_composite(g)
    base.alpha_composite(layer)
    return base

def arc_caps(d, cx, cy, r, angles, width, color):
    for a in angles:
        x = cx + r * math.cos(math.radians(a))
        y = cy + r * math.sin(math.radians(a))
        d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2],
                  fill=color + (255,))

def ring_segments(size, r=0.845, w=0.085, segs=None, alpha=255):
    """Neon arc segments; r/w are fractions of the radius/size."""
    R = size / 2
    rr = r * size / 2
    width = max(2, int(w * size))
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    segs = segs or [(150, 255, CYAN), (270, 375, MAGENTA), (30, 135, VIOLET)]
    bbox = [R - rr, R - rr, R + rr, R + rr]
    for a0, a1, c in segs:
        col = c + (alpha,)
        d.arc(bbox, a0, a1, fill=col, width=width)
        arc_caps(d, R, R, rr, (a0, a1), width, c)
    return layer

def s_glyph(size, height=0.34, top=CYAN, bot=MAGENTA):
    """Neon 'S' monogram: real letterform (Arial Bold) used as a mask,
    filled with a vertical cyan->magenta gradient."""
    R = size / 2
    try:
        fpx = int(height * size / 0.716)
        f = ImageFont.truetype(r"C:/Windows/Fonts/arialbd.ttf", fpx)
    except OSError:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    tb = probe.textbbox((0, 0), "S", font=f)
    w, h = tb[2] - tb[0], tb[3] - tb[1]
    pad = fpx // 4
    mask = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(mask).text((pad - tb[0], pad - tb[1]), "S", font=f, fill=255)
    gtop = Image.new("RGBA", mask.size, top + (255,))
    gbot = Image.new("RGBA", mask.size, bot + (255,))
    gmask = Image.linear_gradient("L").resize(mask.size)  # 0 top -> 255 bottom
    glyph = Image.composite(gbot, gtop, gmask)
    glyph.putalpha(mask)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    layer.alpha_composite(glyph, (int(R - mask.width / 2), int(R - mask.height / 2)))
    return layer

def faint_grid(size, color=CYAN, alpha=20):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = size / 8
    w = max(1, size // 1024)
    for i in range(1, 8):
        q = i * step
        d.line([q, 0, q, size], fill=color + (alpha,), width=w)
        d.line([0, q, size, q], fill=color + (alpha,), width=w)
    return layer

def disc(size, r_frac_of_size, fill):
    R = size / 2
    rr = r_frac_of_size * size
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([R - rr, R - rr, R + rr, R + rr], fill=fill + (255,))
    return layer

def center_halo(size, r_frac_of_size, color, alpha=90):
    R = size / 2
    rr = r_frac_of_size * size
    g = Image.radial_gradient("L").resize((size, size))
    a = g.point(lambda v: max(0, int((150 - v) / 150 * alpha)))
    halo = Image.new("RGBA", (size, size), color + (0,))
    halo.putalpha(a)
    clip = Image.new("L", (size, size), 0)
    ImageDraw.Draw(clip).ellipse([R - rr, R - rr, R + rr, R + rr], fill=255)
    halo.putalpha(Image.composite(a, Image.new("L", (size, size), 0), clip))
    return halo

# ------------------------------------------------------------------ marks ---

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def gradient_ring(size, r=0.845, w=0.065):
    """Continuous cyan->violet->magenta neon ring (no seams, no caps)."""
    R = size / 2
    rr = r * size / 2
    wd = max(2, int(w * size))
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bbox = [R - rr, R - rr, R + rr, R + rr]
    stops = [(0.0, CYAN), (0.25, VIOLET), (0.5, MAGENTA),
             (0.75, VIOLET), (1.0, CYAN)]  # cyclic -> no seam at 0/360
    step = 3
    for a in range(0, 360, step):
        t = a / 360
        for k in range(len(stops) - 1):
            if stops[k][0] <= t <= stops[k + 1][0]:
                span = stops[k + 1][0] - stops[k][0]
                c = lerp(stops[k][1], stops[k + 1][1],
                         (t - stops[k][0]) / span if span else 0)
                break
        else:
            c = CYAN
        d.arc(bbox, a, a + step + 1, fill=c + (255,), width=wd)
    return layer

def solid_ring(size, r=0.63, w=0.036, color=GLYPH_W, alpha=225):
    R = size / 2
    rr = r * size / 2
    wd = max(2, int(w * size))
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([R - rr, R - rr, R + rr, R + rr],
                                  outline=color + (alpha,), width=wd)
    return layer

def base_mark(size, detail=True, small=False):
    """Full-bleed neon circle mark (same footprint as the Chromium icon)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bg = radial_bg(size, INK, INK_OUT)
    img.paste(bg, (0, 0), circle_mask(size))
    if detail:
        img.alpha_composite(clip_circle(faint_grid(size), size))
        glow_c = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(glow_c)
        d.ellipse([-0.25 * size, 0.55 * size, 0.35 * size, 1.15 * size],
                  fill=CYAN + (36,))
        d.ellipse([0.65 * size, -0.15 * size, 1.25 * size, 0.45 * size],
                  fill=MAGENTA + (30,))
        img.alpha_composite(clip_circle(
            glow_c.filter(ImageFilter.GaussianBlur(size * 0.05)), size))
    if small:
        ring = gradient_ring(size, r=0.845, w=0.105)
        img = add_glow(img, ring, size * 0.018, passes=1)
        s = s_glyph(size, height=0.38)
        img = add_glow(img, s, size * 0.014, passes=1)
        return img
    ring = gradient_ring(size, r=0.845, w=0.060)
    img = add_glow(img, ring, size * 0.016, passes=2)
    wr = solid_ring(size, r=0.630, w=0.036)
    img = add_glow(img, wr, size * 0.008, passes=1)
    img.alpha_composite(disc(size, 0.2725, (8, 10, 20)))
    img.alpha_composite(center_halo(size, 0.2725, CYAN, alpha=70))
    s = s_glyph(size)
    img = add_glow(img, s, size * 0.010, passes=1)
    return img

def down(img, px):
    return img.resize((px, px), Image.LANCZOS)

def save_ico(img256, path, sizes, small256=None):
    if small256 is not None:
        append = [small256.resize(s, Image.LANCZOS) for s in sizes if s != (256, 256)]
        img256.save(path, format="ICO", sizes=sizes, append_images=append)
    else:
        img256.save(path, format="ICO", sizes=sizes)
    print("wrote", path, sizes)

def save_png_sq(master, path, px):
    down(master, px).save(path)
    print("wrote", path, px)

def save_png_raw(img, path):
    img.save(path)
    print("wrote", path, img.size)

# --------------------------------------------------------------- variants ---

def doc_mark(size, pdf=False):
    """White page + neon mini mark (+ PDF badge)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    x0, y0, x1, y1 = 0.20 * size, 0.08 * size, 0.80 * size, 0.92 * size
    fold = 0.16 * size
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(x0, y0), (x1 - fold, y0), (x1, y0 + fold),
               (x1, y1), (x0, y1)], fill=PAPER + (255,))
    d.polygon([(x1 - fold, y0), (x1 - fold, y0 + fold), (x1, y0 + fold)],
              fill=(196, 206, 226, 255))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(size * 0.015)))
    img.alpha_composite(layer)
    segs = gradient_ring(size, r=0.27, w=0.05)
    img = add_glow(img, segs, size * 0.010, passes=1)
    img.alpha_composite(disc(size, 0.085, (8, 10, 20)))
    s = s_glyph(size, height=0.14)
    img = add_glow(img, s, size * 0.008, passes=1)
    if pdf:
        bl = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(bl)
        bx0, by0, bx1, by1 = 0.47 * size, 0.62 * size, 0.88 * size, 0.80 * size
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=0.03 * size,
                            fill=MAGENTA + (255,))
        img = add_glow(img, bl, size * 0.012, passes=1)
        fpx = int(0.115 * size)
        try:
            f = ImageFont.truetype(r"C:/Windows/Fonts/arialbd.ttf", fpx)
        except OSError:
            f = ImageFont.load_default()
        d = ImageDraw.Draw(img)
        tb = d.textbbox((0, 0), "PDF", font=f)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        d.text(((bx0 + bx1) / 2 - tw / 2 - tb[0],
                (by0 + by1) / 2 - th / 2 - tb[1]), "PDF",
               font=f, fill=(255, 255, 255, 255))
    return img

def incognito_mark(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bg = radial_bg(size, (10, 8, 22), (4, 4, 9))
    img.paste(bg, (0, 0), circle_mask(size))
    hint = ring_segments(size, r=0.90, w=0.020,
                         segs=[(0, 360, VIOLET)], alpha=150)
    img = add_glow(img, hint, size * 0.02, passes=2)
    glyph = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(glyph)
    R = size / 2
    d.polygon([(R - 0.17 * size, R - 0.10 * size),
               (R - 0.115 * size, R - 0.29 * size),
               (R + 0.115 * size, R - 0.29 * size),
               (R + 0.17 * size, R - 0.10 * size)], fill=GLYPH_W + (255,))
    d.ellipse([R - 0.31 * size, R - 0.135 * size,
               R + 0.31 * size, R - 0.055 * size], fill=GLYPH_W + (255,))
    for cx in (R - 0.155 * size, R + 0.155 * size):
        r = 0.115 * size
        d.rounded_rectangle([cx - r, R + 0.055 * size, cx + r, R + 0.055 * size + 2 * r],
                            radius=0.045 * size, outline=GLYPH_W + (255,),
                            width=max(2, int(0.05 * size)))
    d.line([R - 0.04 * size, R + 0.13 * size,
            R + 0.04 * size, R + 0.13 * size],
           fill=GLYPH_W + (255,), width=max(2, int(0.045 * size)))
    img = add_glow(img, glyph, size * 0.012, passes=1)
    img = add_glow(img, glyph, size * 0.028, passes=1)
    return img

def app_list_mark(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    panel = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)
    d.rounded_rectangle([0.06 * size, 0.06 * size, 0.94 * size, 0.94 * size],
                        radius=0.16 * size, fill=PAPER + (255,))
    img.alpha_composite(panel.filter(ImageFilter.GaussianBlur(size * 0.012)))
    img.alpha_composite(panel)
    dots = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(dots)
    side = 0.145 * size
    gap = 0.055 * size
    start = size / 2 - (3 * side + 2 * gap) / 2
    cols = [CYAN, VIOLET, MAGENTA]
    for r_ in range(3):
        for c_ in range(3):
            x0 = start + c_ * (side + gap)
            y0 = start + r_ * (side + gap)
            d.rounded_rectangle([x0, y0, x0 + side, y0 + side],
                                radius=side * 0.22, fill=cols[c_] + (255,))
    img = add_glow(img, dots, size * 0.012, passes=1)
    return img

def isolated_mark(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bg = radial_bg(size, (10, 8, 22), (4, 4, 9))
    img.paste(bg, (0, 0), circle_mask(size))
    glyph = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(glyph)
    R = size / 2
    u = size / 256
    d.rectangle([R - 62 * u, R - 66 * u, R - 2 * u, R + 56 * u],
                fill=GLYPH_W + (255,))
    d.rectangle([R + 6 * u, R - 18 * u, R + 62 * u, R + 56 * u],
                fill=GLYPH_W + (255,))
    for wy in range(5):
        for wx in range(2):
            x0 = R - 52 * u + wx * 24 * u
            y0 = R - 54 * u + wy * 22 * u
            d.rectangle([x0, y0, x0 + 13 * u, y0 + 12 * u], fill=(10, 12, 24, 255))
    for wy in range(3):
        d.rectangle([R + 15 * u, R - 8 * u + wy * 22 * u,
                     R + 30 * u, R + 4 * u + wy * 22 * u], fill=(10, 12, 24, 255))
    img = add_glow(img, glyph, size * 0.012, passes=1)
    img = add_glow(img, glyph, size * 0.026, passes=1)
    return img

def omnibox_mark(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    lens = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(lens)
    R = size / 2
    u = size / 256
    d.ellipse([R - 88 * u, R - 88 * u, R + 40 * u, R + 40 * u],
              outline=MAGENTA + (255,), width=int(26 * u))
    img = add_glow(img, lens, size * 0.012, passes=1)
    img = add_glow(img, lens, size * 0.028, passes=1)
    handle = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(handle)
    d.line([R + 44 * u, R + 44 * u, R + 96 * u, R + 96 * u],
           fill=CYAN + (255,), width=int(28 * u))
    d.ellipse([R + 96 * u - 14 * u, R + 96 * u - 14 * u,
               R + 96 * u + 14 * u, R + 96 * u + 14 * u], fill=CYAN + (255,))
    img = add_glow(img, handle, size * 0.012, passes=1)
    return img

def mono_mark(size):
    """White monochrome ring + S (product_logo_22_mono)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ring = ring_segments(size, r=0.845, w=0.10,
                         segs=[(150, 255, GLYPH_W), (270, 375, GLYPH_W),
                               (30, 135, GLYPH_W)])
    img.alpha_composite(ring)
    s = s_glyph(size, height=0.36, top=GLYPH_W, bot=GLYPH_W)
    img.alpha_composite(s)
    return img

def name_lockup(height, white=False):
    """mark + 'Slexion Browser' wordmark, `height` px tall."""
    fpx = int(height * 0.62 * 2)
    try:
        f = ImageFont.truetype(r"C:/Windows/Fonts/arialbd.ttf", fpx)
    except OSError:
        f = ImageFont.load_default()
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tb = probe.textbbox((0, 0), "Slexion Browser", font=f)
    tw = tb[2] - tb[0]
    m = height * 2
    W = m + int(tw * 1.04) + m // 2
    img = Image.new("RGBA", (W, height * 2), (0, 0, 0, 0))
    img.alpha_composite(down(base_mark(MASTER, detail=False), height * 2), (0, 0))
    d = ImageDraw.Draw(img)
    tcol = (255, 255, 255, 255) if white else (84, 92, 110, 255)
    th = tb[3] - tb[1]
    d.text((m + m // 4, height - th / 2 - tb[1] + 1), "Slexion Browser",
           font=f, fill=tcol)
    return img.resize((W // 2, height), Image.LANCZOS)

def save_xpm(img, path):
    """32-color-quantized XPM with '.' as transparent."""
    img = down(img, 32).convert("RGB").quantize(colors=63, method=2)
    pal = img.getpalette()
    mask = img.point(lambda v: 0 if v == 255 else 255, mode="L")  # n/a
    idx = img.load()
    # treat darkest-quantized low-alpha as opaque (xpm has no alpha in 32px use)
    CH = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+@"
    colors = {}
    for y in range(32):
        for x in range(32):
            colors.setdefault(idx[x, y], len(colors))
    with open(path, "w") as f:
        f.write('/* XPM */\nstatic char *product_logo_32[] = {\n')
        f.write('"32 32 %d 1",\n' % len(colors))
        for i in sorted(colors):
            r, g, b = pal[3 * i:3 * i + 3]
            f.write('"%s c #%02X%02X%02X",\n' % (CH[i % len(CH)], r, g, b))
        for y in range(32):
            f.write('"%s",\n' % "".join(CH[idx[x, y] % len(CH)] for x in range(32)))
        f.write('};\n')
    print("wrote", path)

# ------------------------------------------------------------------ main ----

def main():
    master = base_mark(MASTER)
    small = base_mark(MASTER, detail=False, small=True)
    m256 = down(master, 256)

    def logo(px):
        return down(small if px <= 48 else master, px)

    sizes = [(16, 16), (32, 32), (48, 48), (256, 256)]
    w = SRC + "/chrome/app/theme/chromium/win"
    save_ico(m256, w + "/chromium.ico", sizes, small256=down(small, 256))
    save_ico(down(doc_mark(MASTER), 256), w + "/chromium_doc.ico", sizes)
    save_ico(down(doc_mark(MASTER, pdf=True), 256), w + "/chromium_pdf.ico", sizes)
    save_ico(down(incognito_mark(MASTER), 256), w + "/incognito.ico", sizes)
    save_ico(down(app_list_mark(MASTER), 256), w + "/app_list.ico", sizes)
    save_ico(down(isolated_mark(MASTER), 256), w + "/isolated.ico", sizes)
    save_ico(down(omnibox_mark(MASTER), 256), w + "/omnibox_everywhere.ico", sizes)

    c = SRC + "/chrome/app/theme/chromium"
    for px in (16, 24, 48, 64, 128, 256):
        logo(px).save(f"{c}/product_logo_{px}.png")
        print("wrote", f"{c}/product_logo_{px}.png", px)
    save_png_sq(mono_mark(MASTER), f"{c}/product_logo_22_mono.png", 22)

    for pct in ("default_100_percent", "default_200_percent"):
        p = f"{SRC}/chrome/app/theme/{pct}/chromium"
        big = "200" in pct
        for px in (16, 32):
            logo(px * (2 if big else 1)).save(f"{p}/product_logo_{px}.png")
            print("wrote", f"{p}/product_logo_{px}.png", px)
        h = 44 if big else 22
        save_png_raw(name_lockup(h), f"{p}/product_logo_name_22.png")
        save_png_raw(name_lockup(h, white=True), f"{p}/product_logo_name_22_white.png")
        if not big:
            for px in (16, 32):
                logo(px).save(f"{p}/linux/product_logo_{px}.png")
                print("wrote", f"{p}/linux/product_logo_{px}.png", px)
            logo(16).save(f"{p}/favicon_password_manager.png")
            print("wrote", f"{p}/favicon_password_manager.png", 16)
        else:
            logo(32).save(f"{p}/favicon_password_manager.png")
            print("wrote", f"{p}/favicon_password_manager.png", 32)

    l = f"{c}/linux"
    for px in (24, 48, 64, 128, 256):
        logo(px).save(f"{l}/product_logo_{px}.png")
        print("wrote", f"{l}/product_logo_{px}.png", px)
    save_xpm(master, f"{l}/product_logo_32.xpm")

    save_png_sq(master, f"{c}/win/tiles/Logo.png", 600)
    save_png_sq(master, f"{c}/win/tiles/SmallLogo.png", 176)

    # contact sheet preview
    names = [("main", m256),
             ("doc", down(doc_mark(MASTER), 256)),
             ("pdf", down(doc_mark(MASTER, pdf=True), 256)),
             ("incog", down(incognito_mark(MASTER), 256)),
             ("apps", down(app_list_mark(MASTER), 256)),
             ("isol", down(isolated_mark(MASTER), 256)),
             ("omni", down(omnibox_mark(MASTER), 256))]
    sheet = Image.new("RGBA", (len(names) * 260, 330), (34, 36, 44, 255))
    for i, (n, im) in enumerate(names):
        sheet.alpha_composite(im, (i * 260 + 2, 30))
    for j, px in enumerate((48, 32, 16)):
        sheet.alpha_composite(down(master, px), (30 + j * 60, 300 - px))
    sheet.alpha_composite(mono_mark(MASTER).resize((22, 22), Image.LANCZOS), (220, 278))
    sheet.save(WORK + "/preview_new.png")
    print("preview saved")

if __name__ == "__main__":
    main()
