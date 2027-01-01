# -*- coding: utf-8 -*-
"""銭湯(N-19)の絵をプログラムで描く(生成AIは使わない)。 python3 tools/bg/build_sento.py

2027-01-01 ユーザー「水色1色で塗りつぶすだけでは、さすがに雑すぎ。もう少し風呂っぽくできないか?」
- images/bg/own/sento_day.png    … 奥の壁(555x312)。台本のト書き「湯気の向こうに古びたペンキ絵の富士山」
- images/bg/own/sento_water.png  … 手前の湯(横に繰り返す。高さ39=主人公の首の線から台詞窓まで)
- images/bg/own/sento_ripple.png … 主人公のまわりの波紋と、湯の中の肩
"""
import math
import os
import random

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'images', 'bg', 'own')
W, H = 555, 312
R = random.Random(19)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def wall():
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    p = im.load()
    MB = 166   # ペンキ絵の下端
    # 空(はけの跡が見えるくらいの段)
    sky = [(74, 148, 196), (94, 166, 208), (120, 184, 217), (150, 201, 222), (184, 218, 224), (214, 229, 220)]
    for y in range(MB):
        for x in range(W):
            t = (y + 3 * math.sin(x / 31) + 2 * math.sin(x / 9 + y)) / 118 * (len(sky) - 1)
            p[x, y] = sky[max(0, min(len(sky) - 1, int(t)))]
    # 雲
    def cloud(cx, cy, s):
        for c, dy in (((196, 222, 228), 2), ((240, 244, 238), 0)):
            for ox, oy, r in ((-22, 3, 7), (-10, -2, 10), (4, -5, 12), (18, 0, 9), (29, 4, 6)):
                d.ellipse([cx + (ox - r) * s, cy + dy + (oy - r * .62) * s, cx + (ox + r) * s, cy + dy + (oy + r * .62) * s], fill=c)
    cloud(150, 40, 1.0)
    cloud(432, 58, 1.1)
    cloud(60, 74, .9)
    cloud(520, 32, .8)
    # 富士山
    CX, TOP, BASE = 302, 22, 136
    def half(y):
        t = (y - TOP) / (BASE - TOP)
        return 13 + 24 * t + 138 * t ** 1.75
    for y in range(TOP, BASE + 1):
        h = half(y)
        for x in range(int(CX - h), int(CX + h) + 1):
            k = (x - CX) / h
            edge = 2 * math.sin(x / 2.3)
            snow = y < 50 + 13 * abs(math.sin(x / 6.5)) + 7 * math.sin(x / 15) + edge
            if y < TOP + 3 + 1.5 * math.sin(x / 2.5):
                continue
            if snow:
                c = (250, 250, 244) if k < .22 + .1 * math.sin(y / 3) else (196, 214, 226)
            else:
                base = mix((58, 98, 156), (104, 148, 186), (y - 50) / 86)
                c = mix(base, (34, 64, 118), .45) if k > .2 + .16 * math.sin(y / 7 + x / 23) else base
                if math.sin((x - CX) / (2.6 + (y - TOP) / 16)) > .9:
                    c = mix(c, (30, 60, 112), .3)
            p[x, y] = c
    # 遠くの森と湖
    for x in range(W):
        a = 126 + 4 * math.sin(x / 17) + 2 * math.sin(x / 5)
        for y in range(int(a), 142):
            p[x, y] = (62, 124, 104) if y < a + 3 else (44, 98, 88)
    for y in range(142, MB):
        for x in range(W):
            p[x, y] = (84, 158, 196) if (y + int(2 * math.sin(x / 13))) % 7 > 1 else (150, 204, 218)
    for y in range(144, 160):   # 逆さ富士
        h = 62 - (y - 144) * 3.2
        for x in range(int(CX - h), int(CX + h)):
            if y % 3:
                p[x, y] = (70, 128, 176)
    # 手前の松
    def pine(x0, y0, s, f):
        d.line([(x0, MB), (x0 + 6 * s * f, y0 + 26 * s), (x0 + 2 * s * f, y0)], fill=(96, 62, 44), width=max(3, round(4 * s)))
        for ox, oy, r in ((2, 0, 15), (16, 12, 14), (-12, 15, 13), (22, 28, 13), (-4, 31, 12)):
            cx, cy = x0 + ox * s * f, y0 + oy * s
            d.ellipse([cx - r * s, cy - r * .42 * s, cx + r * s, cy + r * .42 * s], fill=(24, 74, 60))
            d.ellipse([cx - r * .85 * s, cy - r * .42 * s - 1, cx + r * .7 * s, cy + r * .1 * s], fill=(52, 122, 78))
            d.ellipse([cx - r * .55 * s, cy - r * .38 * s - 1, cx + r * .25 * s, cy - r * .08 * s], fill=(92, 156, 92))
    pine(424, 92, 1.35, 1)
    pine(120, 108, 1.0, -1)
    pine(40, 96, 1.2, 1)
    pine(516, 104, 1.1, -1)
    # 古びたペンキ: 板の継ぎ目と、はげた所
    for x in range(92, W, 93):
        for y in range(MB):
            p[x, y] = mix(p[x, y], (40, 70, 90), .28)
    for _ in range(12):
        x, y = R.randrange(W), R.randrange(6, MB - 6)
        for _ in range(R.randrange(4, 12)):
            x = max(0, min(W - 1, x + R.choice((-1, 0, 1)))); y = max(0, min(MB - 1, y + R.choice((0, 1))))
            p[x, y] = mix(p[x, y], (226, 220, 200), .6)
    # 額のふち
    d.rectangle([0, MB, W, MB + 5], fill=(98, 66, 46))
    d.line([0, MB, W, MB], fill=(152, 108, 72)); d.line([0, MB + 5, W, MB + 5], fill=(56, 38, 32))
    # タイルの壁
    T, y0 = 12, MB + 6
    for y in range(y0, 250):
        for x in range(W):
            tx, ty, r = (x - 3) % T, (y - y0) % T, (y - y0) // T
            band = r == 1
            if tx == 0 or ty == 0:
                c = (150, 178, 178)
            else:
                v = ((x - 3) // T * 7 + r * 13) % 5
                c = mix((226, 238, 232), (206, 226, 222), v / 4)
                if band:
                    c = (52, 104, 160) if ((x - 3) // T) % 2 else (122, 178, 206)
                if tx == 1 or ty == 1:
                    c = mix(c, (255, 255, 255), .45)
                if tx == T - 1 or ty == T - 1:
                    c = mix(c, (110, 150, 160), .3)
            if y < y0 + 4:
                c = mix(c, (70, 100, 112), .35)
            p[x, y] = c
    # 湯船のふち(手前に湯が来る)
    for y in range(240, 258):
        for x in range(W):
            c = (238, 244, 236) if y < 243 else (214, 226, 220) if y < 249 else (104, 160, 176) if x % 8 and (y - 249) % 8 else (72, 124, 144)
            if y == 240: c = (120, 150, 152)
            if y == 248: c = (150, 176, 176)
            p[x, y] = c
    for y in range(258, H):
        for x in range(W):
            p[x, y] = (96, 184, 206)
    # 湯気: 湯の面から立ちのぼる筋(上ほど細く薄い。市松の点で3段に薄くする)
    for cx, top, w0 in ((70, 176, 20), (172, 158, 22), (262, 196, 18), (352, 164, 24), (462, 182, 20), (536, 168, 18)):
        for y in range(top, 258):
            t = (y - top) / (258 - top)
            mid = cx + 9 * math.sin(y / 13 + cx) * (1.2 - t)
            hw = 3 + w0 * t ** .8
            for x in range(max(0, int(mid - hw)), min(W, int(mid + hw) + 1)):
                k = .62 * t ** .6 * (1 - ((x - mid) / hw) ** 2)
                lv = int(k * 6 + ((x + y) % 2) * .5)
                if lv > 0:
                    p[x, y] = mix(p[x, y], (246, 250, 248), min(.6, lv * .13))
    # ふちに伏せた木の桶(文字なし)
    bx, by = 384, 241
    d.polygon([(bx, by), (bx + 4, by - 19), (bx + 36, by - 19), (bx + 40, by)], fill=(206, 152, 92))
    for k in range(6):
        d.line([(bx + 4 + k * 6.4, by - 18), (bx + 2 + k * 7.6, by)], fill=(172, 118, 68))
    d.line([(bx + 4, by - 19), (bx + 36, by - 19)], fill=(238, 196, 136), width=2)
    for yy in (by - 14, by - 5):
        d.line([(bx + 2, yy), (bx + 38, yy)], fill=(120, 84, 56), width=2)
    d.line([(bx, by), (bx + 40, by)], fill=(88, 60, 46))
    im = im.quantize(colors=64, method=Image.Quantize.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE)
    im.save(os.path.join(OUT, 'sento_day.png'), optimize=True)


def water():
    w, h = 240, 39
    im = Image.new('RGB', (w, h))
    p = im.load()
    for y in range(h):
        for x in range(w):
            s = lambda n, ph: math.sin(2 * math.pi * n * x / w + ph)   # 横に繰り返しても継ぎ目が出ない
            c = mix((134, 214, 224), (64, 158, 190), y // 5 / 7)
            z = y * (1.1 - y / 90)
            v = s(5, z * .9) + s(8, -z * .6 + 1) + .6 * s(13, z * 1.3)
            if v > 1.75: c = (226, 248, 246)
            elif v > 1.25: c = mix(c, (190, 238, 240), .6)
            elif v < -1.6: c = mix(c, (44, 128, 168), .4)
            if y == 0: c = (240, 252, 250)
            if y == 1: c = (190, 236, 238)
            if y == 2 and s(6, 0) > 0: c = (190, 236, 238)
            p[x, y] = c
    im.quantize(colors=24, dither=Image.Dither.NONE).save(os.path.join(OUT, 'sento_water.png'), optimize=True)


def ripple():
    w, h = 150, 39
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    p = im.load()
    for y in range(h):
        for x in range(w):
            dx = (x - w / 2 + .5)
            # 湯の中の肩(ゆらいで見える)
            k = dx + 2.5 * math.sin(y / 1.9)
            sh = 15 + min(1, max(0, (y - 2) / 13)) ** .7 * 30
            if y > 1 and abs(k) < sh:
                p[x, y] = (222, 190, 164, 150 if y < 14 else 120 if y < 26 else 88)
            # 首を中心にした波紋(手前だけ見える)
            r = math.hypot(dx / 2.6, y)
            for q, a in ((11, 235), (18, 190), (26, 130)):
                if abs(r - q + .5 * math.sin(dx / 7)) < .62 and (x // 3) % 9 != q % 9:
                    p[x, y] = (236, 252, 250, a)
            if y < 2 and abs(dx) < 34:
                p[x, y] = (250, 255, 253, 255) if y == 0 else (160, 220, 228, 255)
    im.save(os.path.join(OUT, 'sento_ripple.png'), optimize=True)


wall(); water(); ripple()
