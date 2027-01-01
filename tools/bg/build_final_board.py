# -*- coding: utf-8 -*-
"""決勝の採点ボードの絵(images/final/)を作る。

  python3 tools/bg/build_final_board.py

原画: images/parts/final_board_source.gif(ユーザーが Gemini で作った「空席の審査員席」360×640・30コマ。使うのは1コマ目だけ)
出すもの(画面での重ね方は js/final-board.js):
  seats.png  天井・壁・机(300×324)。壁は決勝の舞台(images/bg/own/m1_final_day.png)の左右の端を暗くしたもの。机の名札は消す
  frame.png  大モニターの枠(透明)。原画の枠の左半分を使い、電球の並びを継ぎ足して、大きなモニター1枚の形に広げる
  plate.png  机の名札(1枚ぶん)
  sky.webp / stars.webp  モニターの中の宇宙(星雲と、透明な星)。乱数の種は固定なので、いつ作っても同じ絵になる
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'images', 'parts', 'final_board_source.gif')
STAGE = os.path.join(ROOT, 'images', 'bg', 'own', 'm1_final_day.png')
OUT = os.path.join(ROOT, 'images', 'final')
PLATES = (48, 114, 180, 245, 311)   # 原画の名札5枚の中心x
PLATE_PAL = (                        # 名札の色(ユーザーが承認した試作の絵と同じになるように、色を決めておく)
    '0d090a0d0d0e100f0f13100f1314121713101914101a100d1a17141c19161f1c19210b0a23130e24100d241d1726150f28231e2c25202e0d0d'
    '2e1c0f30221731251f312a20372314382f273b342c3c2a1d3f1f1241251b422a1b43372b453b31462a13492f1c4a331f553319584d4159381b'
    '5939265c432d6b4d306c543c7c593880603e8c643a8d69429974499f7b4fa77d4cae8451b88d57bc945ec4985fd0a86ee3b578f1d093faeabb')


def no_plates(a):
    """机から名札を消す(となりの天板を写す)"""
    d = a.copy()
    for cx in PLATES:
        sx = cx + 33 if cx < 300 else cx - 33
        s = d[388:406, sx - 13:sx + 13]
        d[397:406, cx - 20:cx + 20] = np.concatenate([s, s[:, ::-1]], 1)[9:18, :40]
    return d


def frame(a):
    k = 4
    m = Image.new('L', (360 * k, 640 * k), 0)
    d = ImageDraw.Draw(m)
    outer = [(31.8, 99), (44.8, 90.4), (51.6, 82.9), (57.3, 74), (230, 74), (230, 236.4), (56.6, 236.4), (50.5, 227), (43, 220), (31.8, 214.6)]
    inner = [(63.8, 116), (75.4, 105.2), (230, 105.2), (230, 208.8), (74, 208.8), (63.8, 198.5)]
    d.polygon([(x * k, y * k) for x, y in outer], fill=255)
    d.polygon([(x * k, y * k) for x, y in inner], fill=0)
    p = np.dstack([a, np.array(m.resize((360, 640), Image.LANCZOS))])[74:237]
    left, bulbs = p[:, 32:87], p[:, 87:211]
    row = np.concatenate([left, bulbs, bulbs[:, ::-1], bulbs, left[:, ::-1]], 1)
    t, b = round(126.5 - 74), round(183.5 - 74)
    mid = row[t:b]
    im = Image.fromarray(np.concatenate([row[:t], mid, mid[::-1], mid, row[b:]]), 'RGBA')
    return im.resize((294, round(im.height * 294 / im.width)), Image.LANCZOS)


def seats(f, a):
    st = Image.open(STAGE).convert('RGB')
    wall = Image.new('RGB', (300, 256))
    wall.paste(st.crop((0, 40, 150, 296)), (0, 0))
    wall.paste(st.crop((405, 40, 555, 296)), (150, 0))
    wall = wall.quantize(128).convert('RGB').crop((0, 70, 300, 206)).resize((360, 163), Image.LANCZOS)
    im = Image.new('RGB', (360, 389))
    im.paste(f.crop((0, 0, 360, 70)), (0, 0))
    im.paste(ImageEnhance.Brightness(wall).enhance(.42), (0, 145))
    dim = np.ones((389, 1, 1))
    for y in range(215, 306):   # 審査員の後ろは、机に近いほど明るく
        dim[y] = .35 + .65 * min(1, (y - 215) / 60)
    im = Image.fromarray((np.array(im) * dim).astype('uint8'))
    im.paste(Image.fromarray(no_plates(a)[397:481]), (0, 305))
    return im.resize((300, 324), Image.LANCZOS).quantize(128, method=Image.MEDIANCUT, dither=0).convert('RGB')


def sky():
    w, h = 900, 480
    rng = np.random.default_rng(11)

    def noise(base, octaves=6):
        o, amp = np.zeros((h, w)), 1
        for k in range(octaves):
            n = base * 2 ** k
            g = rng.random((max(2, int(n * h / w)) + 2, n + 2))
            o += amp * np.array(Image.fromarray((g * 255).astype('uint8')).resize((w, h), Image.BICUBIC)) / 255
            amp *= .52
        return (o - o.min()) / (o.max() - o.min())

    yy, xx = np.mgrid[0:h, 0:w]

    def warp(a, dx, dy, s):
        return a[np.clip(yy + (dy - .5) * s, 0, h - 1).astype(int), np.clip(xx + (dx - .5) * s, 0, w - 1).astype(int)]

    n1 = warp(noise(4), noise(3), noise(3), 260)
    n2 = warp(noise(5), noise(4), noise(4), 220)
    n3 = warp(noise(6, 7), noise(3), noise(4), 300)
    band = np.exp(-((yy / h - .5 + (xx / w - .5) * .55) / .24) ** 2)   # 斜めに流れる星雲の帯
    rise = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 1.6
    c = np.zeros((h, w, 3)) + np.array([4, 4, 9])
    for m, col in ((rise(n1, .38, .95) * (.25 + .75 * band), (62, 40, 128)), (rise(n2, .45, .95) * (.15 + .85 * band), (18, 70, 140)), (rise(n3, .55, .98) * band, (170, 96, 40))):
        c += m[..., None] * np.array(col)
    c *= (1 - .75 * rise(1 - n2, .5, .9) * band)[..., None]   # 暗い筋
    c += rng.normal(0, 1.2, (h, w, 1))
    neb = Image.fromarray(np.clip(c, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.8))

    s, big = np.zeros((h, w)), np.zeros((h, w))
    for _ in range(520):
        s[rng.integers(h), rng.integers(w)] = rng.random() ** 2 * .9 + .1
    for _ in range(26):
        big[rng.integers(h), rng.integers(w)] = 1

    def glow(a, r, k):
        x = np.arange(-int(4 * r) - 1, int(4 * r) + 2)
        g = np.exp(-x * x / (2 * r * r))
        g /= g.sum()
        f = lambda m: np.apply_along_axis(lambda v: np.convolve(v, g, 'same'), 0, m)
        return f(f(a).T).T * k

    big = big * (.35 + .65 * rng.random((h, w)))
    al = np.clip(s * .9 + glow(s, .7, 2) + big + glow(big, 1.1, 5) + glow(big, 3.5, 9), 0, 1)
    o = np.dstack([np.full((h, w), 225), np.full((h, w), 232), np.full((h, w), 255), al * 255]).astype('uint8')
    return neb, Image.fromarray(o, 'RGBA')


def main():
    os.makedirs(OUT, exist_ok=True)
    f = Image.open(SRC).convert('RGB')
    a = np.array(f)
    seats(f, a).save(os.path.join(OUT, 'seats.png'), optimize=True)
    frame(a).save(os.path.join(OUT, 'frame.png'), optimize=True)
    pal = Image.new('P', (1, 1))
    c = list(bytes.fromhex(PLATE_PAL))
    pal.putpalette(c + c[:3] * (256 - len(c) // 3))
    f.crop((97, 390, 132, 404)).resize((46, 18), Image.LANCZOS).quantize(palette=pal, dither=0).convert('RGB').save(os.path.join(OUT, 'plate.png'))
    neb, stars = sky()
    neb.save(os.path.join(OUT, 'sky.webp'), quality=82)
    stars.save(os.path.join(OUT, 'stars.webp'), quality=80)
    for n in sorted(os.listdir(OUT)):
        print(n, Image.open(os.path.join(OUT, n)).size, os.path.getsize(os.path.join(OUT, n)) // 1024, 'KB')


if __name__ == '__main__':
    main()
