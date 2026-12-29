# -*- coding: utf-8 -*-
"""エンディングの一枚絵(SCRIPTS 終-xx・04 §3.1)を作る。

  python3 tools/ending/build_ending.py

ユーザーが Gemini で作った原画 images/ending/src/ → 直し → ドット化 → セピア → images/ending/<名前>.png
- セピアはここで付ける(どの絵も同じ色の階段にそろえる)。原画は色つきのまま残す。
- 直しは、ART_RULES(手は指のない丸い手)と台本に合わない小さな所だけ。
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'images', 'ending', 'src')
OUT = os.path.join(ROOT, 'images', 'ending')
W = 316        # 横のドット数。画面の横幅いっぱい(約390px)に出すと、1ドットがほかの背景やキャラと同じ約1.24px になる(tools/bg/build_bg.py)
TONES = 20     # セピアの段数
# 暗い所 → 明るい所
RAMP = [(0.0, (34, 20, 12)), (0.3, (92, 60, 36)), (0.6, (168, 124, 80)), (0.82, (218, 182, 132)), (1.0, (250, 232, 198))]


def mitten(im, cx, cy, rx, ry):
    """指のある手を、指のない丸い手に描きかえる(4倍で描いて縮める)"""
    k = 4
    box = (cx - rx - 6, cy - ry - 6, cx + rx + 6, cy + ry + 6)
    c = im.crop(box).resize(((rx + 6) * 2 * k, (ry + 6) * 2 * k), Image.LANCZOS)
    d = ImageDraw.Draw(c)
    e = lambda g, dx=0, dy=0: ((6 - g + dx) * k, (6 - g + dy) * k, (6 + 2 * rx + g + dx) * k, (6 + 2 * ry + g + dy) * k)
    d.ellipse(e(0), fill=(58, 34, 26))
    d.ellipse(e(-3), fill=(222, 160, 128))
    d.ellipse((e(-3)[0], e(-3)[1], e(-3)[2] - 3 * k, e(-3)[3] - 4 * k), fill=(248, 204, 176))
    im.paste(c.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS), box[:2])


def fix(name, im):
    if name == 'ogura':        # 男の子の手の指を消す
        mitten(im, 813, 502, 20, 18)
        mitten(im, 789, 545, 17, 16)
        d = ImageDraw.Draw(im)     # 小倉の涙(原画の涙は小さく、縮めると消える)
        d.polygon([(508, 336), (496, 362), (520, 362)], fill=(60, 40, 34))
        d.ellipse((494, 352, 522, 378), fill=(60, 40, 34))
        d.polygon([(508, 344), (500, 362), (516, 362)], fill=(255, 255, 255))
        d.ellipse((498, 356, 518, 374), fill=(255, 255, 255))
    if name == 'yuiitsu':      # 川西の涙(原画の涙は肌の色に近く、縮めると消える)。原画と同じ所に、はっきり描く
        d = ImageDraw.Draw(im)
        for x, y, r, tx, ty in ((1002, 436, 9, 1016, 424), (974, 472, 8, 982, 456), (1168, 408, 9, 1152, 404), (1190, 430, 7, 1180, 420)):
            for g, c in ((4, (60, 40, 34)), (0, (255, 255, 255))):    # ふち → 中。(tx, ty) がしずくの先
                q, n = r + g, ((x - tx) ** 2 + (y - ty) ** 2) ** .5
                nx, ny = (y - ty) / n * q, -(x - tx) / n * q
                ex, ey = (tx - x) / n * g, (ty - y) / n * g
                d.polygon([(tx + ex, ty + ey), (x + nx, y + ny), (x - nx, y - ny)], fill=c)
                d.ellipse((x - q, y - q, x + q, y + q), fill=c)
    if name == 'shinbashi':    # ズボンのすそに残った赤(見本の塗り残し)を紺に。靴の茶色は変えない
        a = np.array(im).astype(int)
        y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        m = (x > 535) & (x < 685) & (y > 538) & (y < 574) & (r > 90) & (r > 3.2 * g) & (r > 3.2 * b)
        a[m] = (a[m][:, :1] / 225 * np.array([50, 62, 118])).astype(int)
        im = Image.fromarray(a.clip(0, 255).astype('uint8'))
    return im


def sepia(im):
    g = np.asarray(im.convert('L')).astype(float)
    lo, hi = np.percentile(g, 1), np.percentile(g, 99)
    t = ((g - lo) / (hi - lo)).clip(0, 1)
    t = np.round(t * (TONES - 1)) / (TONES - 1)
    xs = [p for p, _ in RAMP]
    return Image.fromarray(np.dstack([np.interp(t, xs, [c[i] for _, c in RAMP]) for i in range(3)]).round().astype('uint8'))


def build(name, w=W):
    im = fix(name, Image.open(os.path.join(SRC, name + '.jpg')).convert('RGB'))
    small = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 60, 0))
    return im, sepia(small)


if __name__ == '__main__':
    for n in ('intai', 'ogura', 'shinbashi', 'variety', 'oudou', 'oomono', 'yuiitsu'):
        _, o = build(n)
        o.quantize(colors=TONES, dither=Image.Dither.NONE).save(os.path.join(OUT, n + '.png'), optimize=True)
        print(n, o.size, os.path.getsize(os.path.join(OUT, n + '.png')))
