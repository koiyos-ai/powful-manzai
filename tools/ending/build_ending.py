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


def poly(im, pts, fill, k=4):
    """ふちのなめらかな多角形(4倍で描いて縮める)"""
    x0, y0 = min(p[0] for p in pts) - 4, min(p[1] for p in pts) - 4
    x1, y1 = max(p[0] for p in pts) + 5, max(p[1] for p in pts) + 5
    m = Image.new('L', ((x1 - x0) * k, (y1 - y0) * k), 0)
    ImageDraw.Draw(m).polygon([((x - x0) * k, (y - y0) * k) for x, y in pts], fill=255)
    m = m.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    im.paste(Image.new('RGB', m.size, fill), (x0, y0), m)


def wipe(im, cx, cy, rx, ry, sx, sy, k=4):
    """小さな口や鼻を消す(だ円の中を、(sx, sy) の肌の色で塗る)"""
    c = tuple(int(v) for v in np.array(im.crop((sx - 1, sy - 1, sx + 2, sy + 2))).reshape(-1, 3).mean(0).round())
    m = Image.new('L', ((2 * rx + 5) * k, (2 * ry + 5) * k), 0)
    ImageDraw.Draw(m).ellipse((2 * k, 2 * k, (2 * rx + 3) * k, (2 * ry + 3) * k), fill=255)
    m = m.resize((2 * rx + 5, 2 * ry + 5), Image.LANCZOS)
    im.paste(Image.new('RGB', m.size, c), (cx - rx - 2, cy - ry - 2), m)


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
    if name == 'nitoryu':      # 2026-12-29 ユーザー「あなたの修正版で採用」
        a = np.array(im)           # 右の審査員2人の体が机の上にのって見える → 机の奥のふちで切る(天板とふちを描き足す)
        for (xa, ya), (xb, yb) in (((903, 487), (1010, 495)), ((1138, 500), (1268, 509))):
            for x in range(xa, xb + 1):
                y = round(ya + (yb - ya) * (x - xa) / (xb - xa))
                n = np.nonzero(a[y:y + 26, x].max(1) < 70)[0]              # 黒い体の所だけ
                for j in range(n[-1] + 3 if len(n) else 0):
                    a[y + j, x] = (226, 176, 108) if j < 3 else (70, 30, 22) if j == 3 else (168, 42, 38)
        im = Image.fromarray(a)
        poly(im, [(484, 500), (490, 503), (496, 521), (488, 535), (474, 541), (477, 526)], (222, 148, 112))    # 泥棒の頬の白い布 → 肌
        ImageDraw.Draw(im).line([(488, 486), (485, 502), (476, 540)], fill=(24, 20, 14), width=3)
        # 主人公が怒って見える → 片方の眉を上げて余裕のある顔に
        poly(im, [(700, 326), (716, 326), (742, 309), (764, 318), (764, 327), (742, 328), (722, 334), (722, 337), (714, 343), (702, 340)], (249, 204, 163))
        poly(im, [(711, 322), (728, 312), (742, 303), (752, 307), (763, 317), (752, 311), (742, 311), (730, 319), (717, 328), (712, 327)], (26, 24, 22))
    if name == 'koushi':       # 右手前の生徒の開いた口を消す(鼻と口は描かない)
        poly(im, [(1057, 586), (1070, 586), (1073, 597), (1072, 606), (1067, 606), (1064, 603), (1061, 599), (1059, 595), (1057, 591)], (245, 206, 172))
    if name == 'cult':         # 列の客4人の口と、お年寄りの鼻を消す(鼻と口は描かない)
        for q in ((347, 437, 5, 5, 356, 437), (554, 434, 8, 5, 563, 430), (718, 416, 13, 4, 718, 410), (716, 399, 3, 5, 722, 400), (923, 422, 7, 6, 935, 420)):
            wipe(im, *q)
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
    for n in ('intai', 'ogura', 'shinbashi', 'variety', 'oudou', 'oomono', 'yuiitsu', 'nitoryu', 'waki', 'koushi', 'cult', 'kaisan'):
        _, o = build(n)
        o.quantize(colors=TONES, dither=Image.Dither.NONE).save(os.path.join(OUT, n + '.png'), optimize=True)
        print(n, o.size, os.path.getsize(os.path.join(OUT, n + '.png')))
