# ==============================================
# tools/make_tower_art.py  塔の背景と 題名の絵を 作る（作業用）
#
#   このリポジトリの フォルダで 実行する（Pillow と numpy を 使う）：
#     python tools/make_tower_art.py
#   → assets/ の bg_title.png  bg_tower1〜3.png  bg_top.png  logo.png を 作り直す
#   自分で用意した絵に かえたいときは、同じ名前の画像を 上書きすれば よい（背景は 960×640）
# ==============================================
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
S = 2                       # 2倍の大きさで かいて、さいごに 縮める（線が なめらかになる）
W, H = 960 * S, 640 * S
FONT = "C:/Windows/Fonts/NotoSerifJP-VF.ttf"


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(colors, w=W, h=H):
    """上から下への 色の うつりかわり"""
    ys = np.linspace(0, len(colors) - 1, h)
    rows = np.stack([np.interp(ys, range(len(colors)), [c[i] for c in colors]) for i in range(3)], 1)
    return Image.fromarray(np.repeat(rows[:, None, :], w, 1).astype("uint8"))


def glow(img, x, y, r, color, power=1.0):
    """光を たす"""
    x, y, r = x * S, y * S, r * S
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    d = np.clip(1 - np.hypot(xx - x, yy - y) / r, 0, 1) ** 2 * power
    light = (d[..., None] * np.array(color)).clip(0, 255).astype("uint8")
    return ImageChops.add(img, Image.fromarray(light))


def noise(w, h, cell, seed):
    """もやもやした 模様（0〜1）"""
    rng = np.random.default_rng(seed)
    total = np.zeros((h, w))
    for k in range(4):
        c = max(2, cell >> k)
        small = Image.fromarray((rng.random((h // c + 3, w // c + 3)) * 255).astype("uint8"))
        total += np.asarray(small.resize((w, h), Image.BICUBIC)) / 255 / 2 ** k
    return total / 1.875


def sky(colors, stars, seed, nebula=None):
    img = gradient(colors)
    if nebula is not None:
        n = np.clip(noise(W, H, 420, seed) * 2.2 - 0.95, 0, 1)[..., None]
        img = Image.fromarray((np.asarray(img) * (1 - n * .6) + np.array(nebula) * n * .6).astype("uint8"))
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(stars):
        x, y = rnd.random() * W, rnd.random() ** 1.3 * H * .8
        r = rnd.choice([1, 1, 1.5, 2, 3])
        c = rnd.choice([(255, 255, 255), (255, 240, 200), (200, 220, 255)])
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix(c, colors[0], rnd.random() * .5))
        if r == 3:
            d.line((x - 9, y, x + 9, y), fill=c)
            d.line((x, y - 9, x, y + 9), fill=c)
    return img


def clouds(img, top, color, seed, thickness=1.0):
    """雲の海"""
    n = noise(W, H, 260, seed)
    yy = np.linspace(0, 640, H)[:, None]
    a = np.clip((n - .42) * 3 + (yy - top) / 90, 0, 1) * np.clip((yy - top + 50) / 60, 0, 1) * thickness
    shade = (.72 + n * .5)[..., None] * np.array(color)
    base = np.asarray(img)
    return Image.fromarray((base * (1 - a[..., None]) + shade * a[..., None]).clip(0, 255).astype("uint8"))


def ridge(d, base, height, color, seed, step=36):
    """山なみ"""
    rnd = random.Random(seed)
    points = [(0, H)]
    x = 0
    while x <= W + step * S:
        points.append((x, (base - rnd.random() * height) * S))
        x += step * S * (.6 + rnd.random())
    d.polygon(points + [(W, H)], fill=color)


def bricks(w, h, row, brick, color, seed, spread=.16):
    """石づみの かべ"""
    img = Image.new("RGB", (w, h), mix(color, (0, 0, 0), .55))
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for j in range(h // row + 1):
        x = -rnd.randint(0, brick)
        while x < w:
            bw = int(brick * (.7 + rnd.random() * .6))
            c = mix(color, rnd.choice([(255, 255, 255), (0, 0, 0)]), rnd.random() * spread)
            box = (x + 2, j * row + 2, x + bw - 2, (j + 1) * row - 2)
            d.rounded_rectangle(box, 5, fill=c)
            d.line((box[0] + 5, box[1] + 1, box[2] - 5, box[1] + 1), fill=mix(c, (255, 255, 255), .2), width=2)
            d.line((box[0] + 5, box[3] - 1, box[2] - 5, box[3] - 1), fill=mix(c, (0, 0, 0), .35), width=3)
            x += bw
    grain = (noise(w, h, 60, seed)[..., None] - .5) * 46
    return Image.fromarray((np.asarray(img) + grain).clip(0, 255).astype("uint8"))


def stone_floor(color, center_y, seed, line):
    """まるい 部屋の 石の床（おくゆきが あるように 輪と 放射の線を かく）"""
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    cx, cy = W // 2, center_y * S
    radii = [90, 190, 310, 450, 620, 820, 1060]
    for i in range(len(radii) - 1, -1, -1):
        r = radii[i] * S
        count = 8 + i * 5
        turn = rnd.random()
        for k in range(count):
            c = mix(color, rnd.choice([(255, 255, 255), (0, 0, 0)]), rnd.random() * .13)
            a, b = 360 * (k + turn) / count, 360 * (k + 1 + turn) / count
            d.pieslice((cx - r, cy - r * .3, cx + r, cy + r * .3), a, b, fill=c, outline=line, width=4)
    grain = (noise(W, H, 90, seed)[..., None] - .5) * 40
    return Image.fromarray((np.asarray(img) + grain).clip(0, 255).astype("uint8"))


def arch(x, y, w, h):
    """アーチの形（上が まるい まど）の ポリゴン"""
    r = w / 2
    points = [(x - r, y + h), (x - r, y + r)]
    points += [(x - r * math.cos(t * math.pi / 24), y + r - r * 1.15 * math.sin(t * math.pi / 24)) for t in range(25)]
    return [(px * S, py * S) for px, py in points + [(x + r, y + r), (x + r, y + h)]]


def vignette(img, power=.55):
    yy, xx = np.mgrid[-1:1:complex(H), -1:1:complex(W)]
    k = 1 - np.clip(np.hypot(xx * .85, yy * .8) - .45, 0, 1) * power
    return Image.fromarray((np.asarray(img) * k[..., None]).astype("uint8"))


def save(img, name):
    img.resize((960, 640), Image.LANCZOS).save(os.path.join(ASSETS, name), optimize=True)
    print(name)


def tower_room(name, wall, floor, view, torch, seed, moss):
    """塔の 中の 部屋。view … まどの外の けしき"""
    edge = 262        # かべと床の さかい（まん中の 高さ）
    room = stone_floor(floor, 400, seed, mix(floor, (0, 0, 0), .5))
    flat = np.asarray(bricks(W, H, 30 * S, 70 * S, wall, seed)).astype(float)
    xs = np.linspace(-1, 1, W)
    curve = np.sqrt(np.clip(1 - (xs * .92) ** 2, 0, 1))
    column = ((np.arcsin(xs * .92) / math.asin(.92) + 1) / 2 * (W - 1)).astype(int)   # まるい かべに 見せる
    flat = flat[:, column] * (.42 + .62 * curve)[None, :, None]
    yy = np.arange(H)[:, None]
    border = ((edge - 34 + 34 * curve) * S)[None, :]
    mask = Image.fromarray(((yy < border) * 255).astype("uint8"))
    room.paste(Image.fromarray(flat.clip(0, 255).astype("uint8")), (0, 0), mask)
    # かべの 下の かげ
    shadow = np.clip(1 - np.abs(yy - border) / (26 * S), 0, 1) * .6
    room = Image.fromarray((np.asarray(room) * (1 - shadow[..., None])).astype("uint8"))
    d = ImageDraw.Draw(room)
    stone = mix(wall, (255, 255, 255), .22)
    for x, w in ((150, 74), (480, 104), (810, 74)):
        h = 128 if w > 90 else 112
        y = 82 if w > 90 else 88
        d.polygon(arch(x, y - 13, w + 26, h + 24), fill=mix(stone, (0, 0, 0), .45))
        d.polygon(arch(x, y - 9, w + 18, h + 16), fill=stone)
        for t in range(1, 12):   # わくの 石の つぎめ
            a = t * math.pi / 12
            d.line([((x - k * math.cos(a)) * S, (y + w / 2 - k * 1.1 * math.sin(a)) * S) for k in (w / 2, w / 2 + 9)],
                   fill=mix(stone, (0, 0, 0), .5), width=3)
        hole = Image.new("L", (W, H), 0)
        ImageDraw.Draw(hole).polygon(arch(x, y, w, h), fill=255)
        room.paste(view, (0, 0), hole)
        d = ImageDraw.Draw(room)
        d.line((x * S, (y - 5) * S, x * S, (y + h) * S), fill=mix(wall, (0, 0, 0), .6), width=8)
        d.line(((x - w / 2) * S, (y + h * .55) * S, (x + w / 2) * S, (y + h * .55) * S), fill=mix(wall, (0, 0, 0), .6), width=8)
        d.rectangle(((x - w / 2 - 16) * S, (y + h) * S, (x + w / 2 + 16) * S, (y + h + 10) * S), fill=stone, outline=mix(stone, (0, 0, 0), .5), width=3)
    # かべに そって のぼる 階段
    steps = 15
    for i in range(steps):
        x = 560 + i * 27
        top = 250 - i * 13
        c = mix(stone, (0, 0, 0), .12 + .02 * i)
        d.rectangle((x * S, top * S, (x + 29) * S, (top + 9) * S), fill=mix(c, (255, 255, 255), .22), outline=mix(c, (0, 0, 0), .5), width=2)
        d.rectangle((x * S, (top + 9) * S, (x + 29) * S, (top + 27) * S), fill=mix(c, (0, 0, 0), .3), outline=mix(c, (0, 0, 0), .55), width=2)
    # こけ・つた
    if moss is not None:
        rnd = random.Random(seed + 5)
        for _ in range(26):
            x = rnd.choice([rnd.randint(0, 380), rnd.randint(600, 960)])
            y = rnd.randint(-10, 40)
            for k in range(rnd.randint(8, 26)):
                x += rnd.uniform(-3, 3)
                y += 5
                r = rnd.uniform(2, 5)
                d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=mix(moss, (0, 0, 0), rnd.random() * .5))
    # たいまつ
    for x in (298, 662):
        d.polygon([((x - 7) * S, 150 * S), ((x + 7) * S, 150 * S), ((x + 3) * S, 186 * S), ((x - 3) * S, 186 * S)], fill=(70, 48, 34))
        d.rectangle(((x - 9) * S, 146 * S, (x + 9) * S, 152 * S), fill=(120, 96, 60))
        for k, c in ((1, torch), (.62, mix(torch, (255, 255, 255), .45)), (.3, (255, 255, 240))):
            d.polygon([((x + dx * k) * S, (147 + dy * k) * S) for dx, dy in ((-9, 0), (-10, -12), (-4, -22), (0, -38), (5, -20), (10, -11), (8, 0))], fill=c)
    for x in (298, 662):
        room = glow(room, x, 130, 230, torch, .42)
    room = glow(room, 480, 150, 260, (90, 110, 160), .3)
    save(vignette(room), name)


def title():
    img = sky([(10, 12, 40), (30, 30, 84), (84, 60, 126), (196, 118, 128)], 420, 7, (110, 70, 170))
    img = glow(img, 480, 250, 420, (120, 110, 190), .55)
    d = ImageDraw.Draw(img)
    ridge(d, 520, 90, (64, 48, 100), 3)
    ridge(d, 565, 70, (42, 34, 76), 4)
    img = clouds(img, 560, (150, 120, 170), 11, .55)
    # 塔（上に いくほど 細い）
    wall = np.asarray(bricks(W, H, 17 * S, 34 * S, (124, 116, 158), 21)).astype(float)
    yy, xx = np.mgrid[0:H, 0:W]
    mask = np.zeros((H, W))
    shade = np.zeros((H, W))
    for top, bottom, half0, half1 in ((262, 385, 62, 72), (385, 505, 88, 100), (505, 640, 118, 136)):
        half = np.interp(yy[:, 0], [top * S, bottom * S], [half0 * S, half1 * S])[:, None]
        inside = (yy >= top * S) & (yy < bottom * S) & (np.abs(xx - W / 2) < half)
        u = np.clip((xx - W / 2) / half, -1, 1)
        light = (.35 + .75 * np.sqrt(1 - u ** 2) - .22 * u) * (.72 + .28 * np.clip((yy - top * S) / (40 * S), 0, 1))
        mask = np.where(inside, 1, mask)
        shade = np.where(inside, light, shade)
    img = Image.fromarray(np.where(mask[..., None] > 0, (wall * shade[..., None]).clip(0, 255), np.asarray(img)).astype("uint8"))
    d = ImageDraw.Draw(img)
    for y, half in ((262, 76), (385, 104), (505, 136)):   # 見はり台の でっぱり
        c = (150, 140, 186)
        d.rounded_rectangle(((480 - half) * S, (y - 6) * S, (480 + half) * S, (y + 9) * S), 6, fill=c, outline=(60, 52, 92), width=4)
        n = 9
        for k in range(n):
            x = 480 - half + k * (2 * half - 14) / (n - 1)
            d.rectangle((x * S, (y - 20) * S, (x + 14) * S, (y - 5) * S), fill=mix(c, (0, 0, 0), abs(k - 3) * .08), outline=(60, 52, 92), width=3)
    windows = [(480, 298, 24, 44), (398, 540, 22, 44), (562, 540, 22, 44), (420, 412, 18, 38), (540, 412, 18, 38)]
    for x, y, w, h in windows:
        d.polygon(arch(x, y - 4, w + 9, h + 8), fill=(66, 58, 98))
        d.polygon(arch(x, y, w, h), fill=(255, 214, 120))
        d.line((x * S, y * S, x * S, (y + h) * S), fill=(120, 80, 50), width=4)
    for x, y, w, h in windows:
        img = glow(img, x, y + h / 2, 60, (255, 180, 80), .42)
    img = clouds(img, 618, (120, 100, 150), 31, .9)
    img = glow(img, 480, 235, 190, (255, 220, 140), .55)
    save(vignette(img, .5), "bg_title.png")


def star():
    """星の まわりの 黒い ふちを けす"""
    a = np.asarray(Image.open(os.path.join(ASSETS, "star.png")).convert("RGBA")).astype(float)
    bright = np.clip((a[..., :3].max(2) - 95) / 70, 0, 1)
    a[..., 3] *= bright
    Image.fromarray(a.astype("uint8")).save(os.path.join(ASSETS, "star_light.png"), optimize=True)


def top_floor():
    star()
    img = sky([(6, 6, 26), (24, 16, 62), (70, 34, 104), (120, 62, 128)], 620, 17, (130, 50, 170))
    img = clouds(img, 205, (120, 90, 160), 19, .9)
    floor = stone_floor((92, 82, 122), 400, 9, (44, 36, 66))
    yy = np.arange(H)[:, None]
    border = ((228 + 34 * np.sqrt(np.clip(1 - np.linspace(-.92, .92, W) ** 2, 0, 1))) * S)[None, :]
    img.paste(floor, (0, 0), Image.fromarray(((yy >= border) * 255).astype("uint8")))
    d = ImageDraw.Draw(img)
    # ぐるりと かこむ 石の てすり
    c = (128, 116, 164)
    for k in range(20):
        x = k * 50 - 20
        u = max(-1, min(1, (x + 16 - 480) / 480 * .92))
        y = 228 + 34 * math.sqrt(max(0, 1 - u * u))
        shade = mix(c, (0, 0, 0), .12 + abs(u) * .4)
        d.rectangle((x * S, (y - 46) * S, (x + 33) * S, (y + 2) * S), fill=shade, outline=(40, 32, 62), width=4)
        d.rectangle(((x - 3) * S, (y - 50) * S, (x + 36) * S, (y - 41) * S), fill=mix(shade, (255, 255, 255), .2), outline=(40, 32, 62), width=3)
        d.rectangle(((x - 9) * S, (y - 20) * S, (x + 42) * S, (y + 4) * S), fill=mix(shade, (0, 0, 0), .15), outline=(40, 32, 62), width=3)
    # 左右の 柱
    pillar = bricks(60 * S, 300 * S, 27 * S, 44 * S, (120, 108, 156), 5)
    u = np.linspace(-1, 1, 60 * S)[None, :, None]
    pillar = Image.fromarray((np.asarray(pillar) * (.35 + .7 * np.sqrt(1 - u ** 2 * .95))).clip(0, 255).astype("uint8"))
    for x in (22, 878):
        img.paste(pillar, (x * S, 4 * S))
        d = ImageDraw.Draw(img)
        for y in (0, 290):
            d.rounded_rectangle(((x - 12) * S, y * S, (x + 72) * S, (y + 22) * S), 8, fill=(146, 132, 182), outline=(40, 32, 62), width=4)
    # 魔法陣
    ring = Image.new("RGB", (W, H))
    r = ImageDraw.Draw(ring)
    for k, w in ((300, 7), (276, 3), (170, 4)):
        r.ellipse(((480 - k) * S, (372 - k * .3) * S, (480 + k) * S, (372 + k * .3) * S), outline=(190, 90, 240), width=w)
    for k in range(5):
        p = [((480 + 276 * math.cos(math.tau * (k + j) / 5 - 1.57)) * S, (372 + 83 * math.sin(math.tau * (k + j) / 5 - 1.57)) * S) for j in (0, 2)]
        r.line(p, fill=(150, 70, 210), width=4)
    img = ImageChops.add(img, ring)
    img = ImageChops.add(img, ring.filter(ImageFilter.GaussianBlur(16)))
    img = glow(img, 480, 120, 230, (180, 110, 230), .6)
    img = glow(img, 480, 120, 90, (255, 220, 140), .8)
    star_picture = Image.open(os.path.join(ASSETS, "star_light.png"))
    picture = star_picture.resize((int(star_picture.width * 120 * S / star_picture.height), 120 * S), Image.LANCZOS)
    img.paste(picture, (W // 2 - picture.width // 2, 60 * S), picture)
    save(vignette(img, .5), "bg_top.png")


def serif(size):
    font = ImageFont.truetype(FONT, size)
    font.set_variation_by_axes([900])
    return font


def logo():
    w, h = 1280, 400
    out = Image.new("RGBA", (w, h))
    def words(s, size, cy, colors, edge):
        nonlocal out
        font = serif(size)
        mask = Image.new("L", (w, h))
        ImageDraw.Draw(mask).text((w // 2, cy), s, font=font, fill=255, anchor="mm")
        wide = mask.filter(ImageFilter.MaxFilter(edge * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2))
        soft = wide.filter(ImageFilter.GaussianBlur(14))
        for m, c in ((soft, (30, 14, 60)), (soft, (30, 14, 60)), (wide, (58, 30, 26))):
            layer = Image.new("RGBA", (w, h), c + (255,))
            layer.putalpha(m)
            out = Image.alpha_composite(out, layer)
        top, bottom = mask.getbbox()[1], mask.getbbox()[3]
        fill = Image.new("RGB", (w, h))
        fill.paste(gradient(colors, w, bottom - top), (0, top))
        # 左上が 明るい ふちどり
        up = ImageChops.subtract(mask, ImageChops.offset(mask, 3, 4))
        down = ImageChops.subtract(mask, ImageChops.offset(mask, -3, -4))
        fill.paste((255, 252, 224), (0, 0), up)
        fill.paste((140, 78, 20), (0, 0), down)
        fill = fill.convert("RGBA")
        fill.putalpha(mask)
        out = Image.alpha_composite(out, fill)
    words("オブジェクトの塔", 148, 165, [(255, 244, 178), (250, 200, 80), (206, 132, 34), (255, 220, 120)], 8)
    words("～ 星の欠片と闇の王 ～", 58, 318, [(255, 255, 255), (214, 206, 250)], 5)
    out.crop(out.getbbox()).save(os.path.join(ASSETS, "logo.png"), optimize=True)
    print("logo.png", out.getbbox())


def main():
    title()
    evening = sky([(70, 110, 190), (150, 160, 210), (250, 200, 150), (240, 160, 110)], 0, 1)
    evening = clouds(evening, 150, (255, 225, 205), 2, .7)
    ridge(ImageDraw.Draw(evening), 205, 40, (70, 96, 92), 6, 14)
    dusk = sky([(38, 40, 104), (92, 70, 150), (220, 130, 140), (240, 170, 130)], 260, 2)
    ridge(ImageDraw.Draw(dusk), 225, 50, (62, 50, 98), 8, 26)
    dusk = clouds(dusk, 195, (220, 160, 180), 4, .9)
    night = sky([(8, 10, 40), (22, 26, 80), (50, 44, 120), (90, 70, 150)], 1500, 3, (110, 60, 170))
    night = clouds(night, 185, (120, 120, 190), 5, 1)
    tower_room("bg_tower1.png", (112, 108, 96), (104, 98, 88), evening, (255, 150, 50), 1, (84, 122, 62))
    tower_room("bg_tower2.png", (92, 102, 128), (86, 92, 114), dusk, (255, 170, 70), 2, None)
    tower_room("bg_tower3.png", (94, 80, 124), (82, 70, 108), night, (170, 110, 255), 3, None)
    top_floor()
    logo()


if __name__ == "__main__":
    main()
