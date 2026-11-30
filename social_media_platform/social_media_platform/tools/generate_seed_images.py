"""Generates the sample avatars, cover photos and post images used by `seed_data`.
Run:  python tools/generate_seed_images.py   (needs Pillow)"""
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

OUT = Path(__file__).resolve().parent.parent / "seed_assets"
SS = 2  # supersampling factor


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(w, h, top, bottom):
    g = Image.linear_gradient("L").resize((w, h))
    return ImageOps.colorize(g, black=top, white=bottom)


def finish(img, size, name, quality=82):
    img = img.resize(size, Image.LANCZOS)
    img.save(name, "JPEG", quality=quality, optimize=True)


def jagged(w, h, rng, base, amp, n):
    xs = [w * i / n for i in range(n + 1)]
    ys = [base - rng.uniform(0, amp) for _ in xs]
    pts = []
    for i in range(w + 1):
        k = min(int(i / (w / n)), n - 1)
        t = (i - xs[k]) / (xs[k + 1] - xs[k])
        pts.append((i, ys[k] + (ys[k + 1] - ys[k]) * t))
    return pts


def sine_ridge(w, base, amp, rng):
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    fr = [rng.uniform(0.6, 1.2), rng.uniform(1.5, 2.5), rng.uniform(3, 5)]
    am = [1, 0.45, 0.2]
    return [(x, base - amp * sum(a * math.sin(f * x / w * 6.283 + p) for a, f, p in zip(am, fr, ph)))
            for x in range(0, w + 1, 4)]


def fill_below(d, pts, w, h, color):
    d.polygon(pts + [(w, h), (0, h)], fill=color)


def stars(d, w, h, rng, n, limit=0.6):
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h * limit)
        r = rng.choice([1, 1, 1, 2, 3]) * SS / 2
        c = rng.randint(190, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, 255))


def mountains(w, h, rng, top, bottom, sun, near, sun_pos=(0.7, 0.45)):
    img = vgrad(w, h, top, bottom)
    sx, sy, sr = w * sun_pos[0], h * sun_pos[1], h * 0.11
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((sx - sr * 2.4, sy - sr * 2.4, sx + sr * 2.4, sy + sr * 2.4),
                                 fill=lerp(bottom, sun, .35))
    glow = glow.filter(ImageFilter.GaussianBlur(sr))
    img = ImageChops.screen(img, glow)
    d = ImageDraw.Draw(img)
    d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=sun)
    layers = 4
    for i in range(layers):
        t = i / (layers - 1)
        col = lerp(lerp(near, bottom, 0.65), near, t)
        fill_below(d, jagged(w, h, rng, h * (0.62 + 0.1 * i), h * (0.34 - 0.04 * i), rng.randint(7, 12)), w, h, col)
    return img


def city(w, h, rng, top, bottom, building, window, moon=True, night=True):
    img = vgrad(w, h, top, bottom)
    d = ImageDraw.Draw(img)
    if night:
        stars(d, w, h, rng, 90)
    if moon:
        mx, my, mr = w * rng.uniform(.15, .8), h * .2, h * .06
        d.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(255, 244, 214))
    u = w / 1200
    for layer in range(3):
        col = lerp(building, bottom, 0.55 - layer * 0.25)
        x = -int(rng.uniform(0, 60) * u)
        while x < w:
            bw = int(rng.randint(70, 150) * u)
            bh = int(rng.uniform(0.18 + (2 - layer) * .06, 0.42 + (2 - layer) * .06) * h)
            d.rectangle((x, h - bh, x + bw, h), fill=col)
            if layer == 2:
                step = int(20 * u)
                for wx in range(x + step // 2, x + bw - step // 2, step):
                    for wy in range(h - bh + step, h - step, int(step * 1.4)):
                        if rng.random() < 0.38:
                            d.rectangle((wx, wy, wx + int(7 * u), wy + int(10 * u)), fill=window)
            x += bw + int(rng.randint(0, 8) * u)
    return img


def waves(w, h, rng, top, bottom, deep, layers=6):
    img = vgrad(w, h, top, bottom)
    d = ImageDraw.Draw(img)
    for i in range(layers):
        t = i / (layers - 1)
        col = lerp(bottom, deep, t)
        fill_below(d, sine_ridge(w, h * (0.42 + 0.1 * i), h * 0.05, rng), w, h, col)
    return img


def hills(w, h, rng, top, bottom, cols, sun=None):
    img = vgrad(w, h, top, bottom)
    d = ImageDraw.Draw(img)
    if sun:
        r = h * .09
        sx, sy = w * rng.uniform(.25, .75), h * .33
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=sun)
    for i, c in enumerate(cols):
        fill_below(d, sine_ridge(w, h * (0.55 + 0.1 * i), h * 0.09, rng), w, h, c)
    return img


def bauhaus(w, h, rng, bg, pal, cols=3, rows=2):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    cw, ch = w / cols, h / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0, x1, y1 = c * cw, r * ch, (c + 1) * cw, (r + 1) * ch
            colors = rng.sample(pal, 2)
            d.rectangle((x0, y0, x1, y1), fill=colors[0])
            kind = rng.choice(["circle", "half", "quarter", "ring", "tri", "stripes"])
            m = min(cw, ch) * .12
            if kind == "circle":
                d.ellipse((x0 + m, y0 + m, x1 - m, y1 - m), fill=colors[1])
            elif kind == "half":
                d.pieslice((x0, y0 + ch * .1, x1, y1 + ch * .9), 180, 360, fill=colors[1])
            elif kind == "quarter":
                d.pieslice((x0 - cw, y0 - ch, x1, y1), 0, 90, fill=colors[1])
            elif kind == "ring":
                d.ellipse((x0 + m, y0 + m, x1 - m, y1 - m), outline=colors[1], width=int(min(cw, ch) * .12))
            elif kind == "tri":
                d.polygon([(x0 + m, y1 - m), (x1 - m, y1 - m), ((x0 + x1) / 2, y0 + m)], fill=colors[1])
            else:
                n = 5
                for i in range(n):
                    yy = y0 + ch * (i + .5) / n
                    d.rectangle((x0, yy - ch * .04, x1, yy + ch * .04), fill=colors[1])
    return img


def forest(w, h, rng, top, bottom, trees, ground, kind="pine"):
    img = vgrad(w, h, top, bottom)
    d = ImageDraw.Draw(img)
    u = w / 1200
    for layer in range(3):
        t = layer / 2
        base = h * (0.7 + 0.08 * layer)
        pine_col = lerp(lerp(trees[0], bottom, .6 - t * .6), trees[min(layer, len(trees) - 1)], t)
        x = -30
        while x < w + 30:
            th = rng.uniform(.28, .5 - .06 * layer) * h
            tw = th * .42
            cx = x + tw / 2
            if kind == "pine":
                c = pine_col
                for k in range(3):
                    yt = base - th + k * th * .25
                    d.polygon([(cx, yt), (cx - tw * (.4 + k * .15), yt + th * .42),
                               (cx + tw * (.4 + k * .15), yt + th * .42)], fill=c)
                d.rectangle((cx - 4 * u, base - th * .1, cx + 4 * u, base + 10), fill=c)
            else:
                c = lerp(rng.choice(trees), bottom, .35 - .15 * layer)
                r = tw * .55
                d.rectangle((cx - 5 * u, base - th * .5, cx + 5 * u, base), fill=lerp(ground, (0, 0, 0), .4))
                d.ellipse((cx - r, base - th * .5 - r * 1.5, cx + r, base - th * .5 + r * .5), fill=c)
            x += tw * rng.uniform(.55, .9)
        d.rectangle((0, base, w, h), fill=lerp(ground, bottom, .3 - t * .3))
    return img


def blobs(w, h, rng, bg, cols, n=7, star_count=0):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        r = rng.uniform(.18, .38) * w
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d.ellipse((x - r, y - r * .7, x + r, y + r * .7), fill=rng.choice(cols))
    img = img.filter(ImageFilter.GaussianBlur(w / 9))
    if star_count:
        stars(ImageDraw.Draw(img), w, h, rng, star_count, 1)
    return img


def space(w, h, rng, top, bottom, planet_a, planet_b, ring):
    img = vgrad(w, h, top, bottom)
    d = ImageDraw.Draw(img)
    stars(d, w, h, rng, 220, 1)
    cx, cy, r = w * rng.uniform(.55, .75), h * .52, h * .27
    bbox = (cx - r, cy - r, cx + r, cy + r)
    rb = (cx - r * 1.9, cy - r * .42, cx + r * 1.9, cy + r * .42)
    d.ellipse(rb, outline=ring, width=int(r * .09))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse(bbox, fill=255)
    img.paste(vgrad(w, h, planet_a, planet_b), (0, 0), mask)
    shift = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shift).ellipse((cx - r - r * .35, cy - r - r * .25, cx + r - r * .35, cy + r - r * .25), fill=255)
    shade = ImageChops.subtract(mask, shift).point(lambda v: int(v * .55))
    img.paste((10, 8, 30), (0, 0), shade)
    d = ImageDraw.Draw(img)
    d.arc(rb, 0, 180, fill=ring, width=int(r * .09))
    return img


def avatar(rng, i):
    N = 800
    pals = [("#6C7BFF", "#B6C0FF"), ("#FF8A6B", "#FFC9A8"), ("#2EC4B6", "#A8F0E4"), ("#F7B731", "#FFE8A3"),
            ("#C084FC", "#E9D5FF"), ("#F472B6", "#FBCFE8"), ("#34D399", "#BBF7D0"), ("#60A5FA", "#BFDBFE")]
    skins = ["#F1C9A5", "#E0AC7E", "#C68642", "#A5693B", "#8D5524", "#6F4018"]
    hairs = ["#1A1411", "#2B1B12", "#4A2C17", "#6B4423", "#0E0E10"]
    shirts = ["#1F2A44", "#F8FAFC", "#EF4444", "#0F766E", "#7C3AED", "#F59E0B", "#334155"]
    c1, c2 = pals[i % len(pals)]
    img = vgrad(N, N, rgb(c1), rgb(c2))
    d = ImageDraw.Draw(img)
    skin, hair, shirt = rgb(rng.choice(skins)), rgb(rng.choice(hairs)), rgb(rng.choice(shirts))
    style = ["short", "long", "bun", "short", "long"][i % 5]
    d.ellipse((N * .1, N * .68, N * .9, N * 1.4), fill=shirt)
    d.rectangle((N * .43, N * .5, N * .57, N * .74), fill=lerp(skin, (0, 0, 0), .12))
    if style == "long":
        d.rounded_rectangle((N * .27, N * .2, N * .73, N * .72), radius=int(N * .16), fill=hair)
    if style == "bun":
        d.ellipse((N * .43, N * .08, N * .57, N * .22), fill=hair)
    d.ellipse((N * .33, N * .2, N * .67, N * .6), fill=skin)
    d.pieslice((N * .31, N * .16, N * .69, N * .5), 180, 360, fill=hair)
    if style == "short":
        d.rectangle((N * .31, N * .33, N * .36, N * .38), fill=hair)
        d.rectangle((N * .64, N * .33, N * .69, N * .38), fill=hair)
    dark = (40, 30, 30)
    for ex in (.43, .57):
        d.ellipse((N * ex - N * .013, N * .4 - N * .013, N * ex + N * .013, N * .4 + N * .013), fill=dark)
    d.arc((N * .44, N * .44, N * .56, N * .53), 20, 160, fill=dark, width=int(N * .01))
    return img.resize((400, 400), Image.LANCZOS)


def main():
    rng = random.Random(2026)
    W, H = 1200 * SS, 750 * SS
    P = OUT / "posts"
    L = lambda cs: [rgb(c) for c in cs]
    posts = {
        "sunset_peaks": lambda: mountains(W, H, rng, rgb("#2b1055"), rgb("#ff9a5a"), rgb("#ffe3a3"), rgb("#24103a")),
        "misty_peaks": lambda: mountains(W, H, rng, rgb("#9fc5e8"), rgb("#f3f6fb"), rgb("#ffffff"), rgb("#1f3b57"), (.3, .4)),
        "alpine_dusk": lambda: mountains(W, H, rng, rgb("#1b2a49"), rgb("#e87a90"), rgb("#ffd6a5"), rgb("#0f1a2e"), (.5, .5)),
        "city_night": lambda: city(W, H, rng, rgb("#0b1030"), rgb("#2c3e8f"), rgb("#0a0d20"), rgb("#ffd479")),
        "city_dawn": lambda: city(W, H, rng, rgb("#5b4b8a"), rgb("#ffb3a7"), rgb("#2a2347"), rgb("#ffe7a8"), moon=False, night=False),
        "city_neon": lambda: city(W, H, rng, rgb("#12002b"), rgb("#8f2d8f"), rgb("#12062a"), rgb("#7df9ff")),
        "ocean_waves": lambda: waves(W, H, rng, rgb("#bde0fe"), rgb("#4aa3df"), rgb("#0b3d6b")),
        "ocean_teal": lambda: waves(W, H, rng, rgb("#fde68a"), rgb("#2dd4bf"), rgb("#0f4c5c"), 7),
        "bauhaus_one": lambda: bauhaus(W, H, rng, rgb("#f4efe6"), L(("#e63946", "#1d3557", "#f4a261", "#2a9d8f", "#f1faee"))),
        "bauhaus_two": lambda: bauhaus(W, H, rng, rgb("#ffffff"), L(("#264653", "#e9c46a", "#f4a261", "#e76f51", "#2a9d8f")), 4, 3),
        "bauhaus_three": lambda: bauhaus(W, H, rng, rgb("#ffffff"), L(("#3a0ca3", "#f72585", "#4cc9f0", "#7209b7", "#fcbf49")), 3, 2),
        "pine_forest": lambda: forest(W, H, rng, rgb("#cfe8e1"), rgb("#f6f3df"), L(("#1f5f4a", "#16463a", "#0e2f28")), rgb("#17372f")),
        "autumn_forest": lambda: forest(W, H, rng, rgb("#ffd7a8"), rgb("#fff1d6"), L(("#d1495b", "#edae49", "#e07a1f", "#a63d2f")), rgb("#5a3a22"), "round"),
        "desert_dunes": lambda: hills(W, H, rng, rgb("#ffcf9f"), rgb("#ffe8c7"), L(("#f4a261", "#e07b39", "#c1582b", "#8c3b1e")), rgb("#fff4d6")),
        "aurora_one": lambda: blobs(W, H, rng, rgb("#071a2f"), L(("#2dd4bf", "#38bdf8", "#6366f1", "#22c55e")), 8, 120),
        "aurora_two": lambda: blobs(W, H, rng, rgb("#1a0b2e"), L(("#f472b6", "#a78bfa", "#fb7185", "#60a5fa")), 8, 90),
        "space_planet": lambda: space(W, H, rng, rgb("#05061a"), rgb("#1b1450"), rgb("#ffb48a"), rgb("#c0456a"), rgb("#f4d6a0")),
        "space_nebula": lambda: space(W, H, rng, rgb("#0a0420"), rgb("#2c1260"), rgb("#8fe3ff"), rgb("#3f6fd1"), rgb("#d6c4ff")),
        "soft_hills": lambda: hills(W, H, rng, rgb("#e0f2fe"), rgb("#fef9c3"), L(("#a7d7a0", "#6fbf84", "#3f9d6b", "#256f55")), rgb("#fff7ae")),
        "hills_dawn": lambda: hills(W, H, rng, rgb("#7c6fd1"), rgb("#ffc2b4"), L(("#a98ad6", "#7d62b8", "#54408f", "#2e2263")), rgb("#fff0cc")),
    }
    for name, fn in posts.items():
        finish(fn(), (1200, 750), P / f"{name}.jpg")
    cw, ch = 1500 * SS, 500 * SS
    covers = [
        blobs(cw, ch, rng, rgb("#1e2a78"), L(("#3552f5", "#8b5cf6", "#22d3ee", "#f472b6")), 7),
        waves(cw, ch, rng, rgb("#fde68a"), rgb("#fb923c"), rgb("#7c2d12"), 5),
        hills(cw, ch, rng, rgb("#c7d2fe"), rgb("#fce7f3"), L(("#a5b4fc", "#818cf8", "#6366f1", "#4338ca")), rgb("#ffffff")),
        bauhaus(cw, ch, rng, rgb("#ffffff"), L(("#0f172a", "#f59e0b", "#ef4444", "#14b8a6", "#e2e8f0")), 6, 2),
        blobs(cw, ch, rng, rgb("#052e2b"), L(("#2dd4bf", "#34d399", "#38bdf8", "#a3e635")), 7, 100),
        mountains(cw, ch, rng, rgb("#2b1055"), rgb("#ff9a5a"), rgb("#ffe3a3"), rgb("#24103a")),
    ]
    for i, c in enumerate(covers, 1):
        finish(c, (1500, 500), OUT / "covers" / f"cover_{i:02d}.jpg")
    for i in range(12):
        avatar(random.Random(100 + i), i).save(OUT / "avatars" / f"avatar_{i + 1:02d}.jpg", "JPEG", quality=88)
    print("Seed images written to", OUT)


if __name__ == "__main__":
    main()
