# -*- coding: utf-8 -*-
"""Generates the SwiftHUD logo / icon / banner into ../assets  (needs: pip install pillow)"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)
FONTS_B = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
FONTS_R = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]

CYAN, VIOLET, PINK = (34, 211, 238), (139, 92, 246), (244, 114, 182)

def font(paths, size):
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def ramp(t):
    return mix(CYAN, VIOLET, t * 2) if t < .5 else mix(VIOLET, PINK, (t - .5) * 2)

def gradient(size, c1, c2, diagonal=True):
    """fast two-colour gradient (no per-pixel python loop)"""
    w, h = size
    g = Image.linear_gradient("L").resize((max(w, h) * 2, max(w, h) * 2))
    if diagonal:
        g = g.rotate(-45, resample=Image.BICUBIC)
    g = g.crop(((g.width - w) // 2, (g.height - h) // 2, (g.width + w) // 2, (g.height + h) // 2))
    return Image.composite(Image.new("RGB", size, c2), Image.new("RGB", size, c1), g)

def make_logo(size=1024):
    S = size * 2                                    # supersample, then shrink = smooth edges
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = gradient((S, S), (8, 12, 28), (30, 16, 66)).convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * .225), fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, S - 9, S - 9), radius=int(S * .225) - 6, outline=(255, 255, 255, 34), width=8)

    cx, cy, R, W = S // 2, int(S * .53), int(S * .335), int(S * .075)
    a0, a1, n = 135, 405, 160
    box = (cx - R, cy - R, cx + R, cy + R)
    track = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(track).arc(box, a0, a1, fill=(255, 255, 255, 22), width=W)
    img.alpha_composite(track)

    # gauge filled to ~78 % with a gradient
    fill_to = a0 + (a1 - a0) * .78
    arc = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arc)
    for i in range(n):
        t = i / (n - 1)
        s = a0 + (fill_to - a0) * i / n
        e = a0 + (fill_to - a0) * (i + 1) / n + 1.0
        ad.arc(box, s, e, fill=ramp(t) + (255,), width=W)
    for ang, col in ((a0, ramp(0)), (fill_to, ramp(1))):          # round caps
        x, y = cx + (R - W / 2) * math.cos(math.radians(ang)), cy + (R - W / 2) * math.sin(math.radians(ang))
        ad.ellipse((x - W / 2, y - W / 2, x + W / 2, y + W / 2), fill=col + (255,))
    img.alpha_composite(arc.filter(ImageFilter.GaussianBlur(S * .022)))
    img.alpha_composite(arc)

    # ticks
    d = ImageDraw.Draw(img)
    for i in range(0, 14):
        ang = math.radians(a0 + (a1 - a0) * i / 13)
        big = i % 3 == 0
        r1, r2 = R - W - S * .035, R - W - S * (.075 if big else .055)
        d.line((cx + r1 * math.cos(ang), cy + r1 * math.sin(ang), cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)),
               fill=(160, 170, 195, 200 if big else 110), width=int(S * (.009 if big else .006)))

    # lightning bolt with vertical gradient
    u = S / 100.0
    bolt = [(57, 22), (33, 57), (47, 57), (40, 84), (68, 46), (53, 46), (62, 22)]
    pts = [(cx + (x - 50) * u * .95, cy + (y - 53) * u * .95) for x, y in bolt]
    bm = Image.new("L", (S, S), 0)
    ImageDraw.Draw(bm).polygon(pts, fill=255)
    glow = Image.new("RGBA", (S, S), CYAN + (0,))
    glow.putalpha(bm.filter(ImageFilter.GaussianBlur(S * .035)).point(lambda v: int(v * .9)))
    img.alpha_composite(glow)
    fillimg = gradient((S, S), (255, 255, 255), (170, 235, 255), diagonal=False).convert("RGBA")
    img.paste(fillimg, (0, 0), bm)
    return img.resize((size, size), Image.LANCZOS)

def make_banner(logo, W=1280, H=640):
    img = gradient((W, H), (9, 13, 24), (28, 18, 62)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 40): d.line((x, 0, x, H), fill=(255, 255, 255, 6))
    for y in range(0, H, 40): d.line((0, y, W, y), fill=(255, 255, 255, 6))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((20, 60, 520, 560), fill=VIOLET + (70,))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(90)))
    lg = logo.resize((236, 236), Image.LANCZOS)
    img.alpha_composite(lg, (76, 120))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((350, 128), "SwiftHUD", font=font(FONTS_B, 98), fill=(255, 255, 255))
    d.text((354, 246), "PC Swift & Gaming HUD", font=font(FONTS_R, 38), fill=CYAN)
    bx, tags = 354, ("Health Score", "Live Dashboard", "Deep Clean", "Disk Analyzer", "Game Mover")
    for tag in tags:
        f = font(FONTS_R, 21)
        w = int(d.textlength(tag, font=f)) + 34
        d.rounded_rectangle((bx, 322, bx + w, 364), radius=21, fill=(255, 255, 255, 18), outline=(255, 255, 255, 46))
        d.text((bx + 17, 331), tag, font=f, fill=(215, 222, 235))
        bx += w + 12
        if bx > 1000:
            break
    d.text((354, 404), "by Solstice Developer  |  MIT License  |  Windows 10 / 11", font=font(FONTS_R, 23), fill=(139, 148, 170))
    # mini HUD mock
    hx, hy, hw, hh = 900, 44, 330, 262
    d.rounded_rectangle((hx, hy, hx + hw, hy + hh), radius=24, fill=(10, 14, 26, 240), outline=(255, 255, 255, 40), width=2)
    d.text((hx + 24, hy + 18), "HEALTH  92", font=font(FONTS_B, 20), fill=(74, 222, 128))
    d.text((hx + hw - 112, hy + 20), "LIVE", font=font(FONTS_B, 15), fill=(244, 114, 182))
    rows = [("CPU", 42, CYAN), ("GPU", 67, VIOLET), ("RAM", 58, PINK)]
    for i, (n, v, c) in enumerate(rows):
        y = hy + 66 + i * 46
        d.text((hx + 24, y), n, font=font(FONTS_B, 20), fill=(215, 222, 235))
        d.rounded_rectangle((hx + 90, y + 7, hx + 258, y + 21), radius=7, fill=(255, 255, 255, 24))
        d.rounded_rectangle((hx + 90, y + 7, hx + 90 + int(168 * v / 100), y + 21), radius=7, fill=c + (255,))
        d.text((hx + 272, y), f"{v}%", font=font(FONTS_R, 19), fill=(215, 222, 235))
    d.text((hx + 24, hy + 214), "54°C    ↓ 2.1 MB/s    ↑ 0.3 MB/s", font=font(FONTS_R, 17), fill=(139, 148, 170))
    return img.convert("RGB")

if __name__ == "__main__":
    big = make_logo(1024)
    logo = big.resize((512, 512), Image.LANCZOS)
    logo.save(OUT / "logo.png")
    big.resize((128, 128), Image.LANCZOS).save(OUT / "logo_small.png")
    big.save(OUT / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    make_banner(logo).save(OUT / "banner.png")
    print("assets written to", OUT)
