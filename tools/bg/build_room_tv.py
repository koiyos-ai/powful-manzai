# -*- coding: utf-8 -*-
"""主人公の部屋(夜)の、テレビがついている絵を作る → images/bg/own/room_tv_day.png(背景ID room_tv)

  python3 tools/bg/build_room_tv.py

- 2027-01-01 ユーザー指示「主人公の部屋のテレビをオンにすることはできる？青白く光らせるだけでOK」。
- room_night.png(build_bg.py の出力)の、テレビの画面を青白く塗り、まわりに光を足すだけ。ほかの点は変えない。生成AIは使わない。
- room_night を作り直したら、これも作り直す。使う場面は build_scripts.py(S-07-2・S-16-D)。
"""
import math
import os

from PIL import Image

OWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'images', 'bg', 'own')
X0, Y0, X1, Y1 = 261, 162, 287, 183          # 画面のガラスの範囲(両端を含む)
CUT = {(0, 0), (1, 0), (0, 1)}               # 角の丸み(角からの横・縦の点数)
SCREEN = [(0.42, (240, 250, 255)), (0.68, (208, 234, 252)), (0.90, (172, 212, 242)), (9, (134, 182, 222))]   # 中心からの遠さ → 色
GLOW = (150, 200, 245)                       # まわりに落ちる光の色
BANDS = [(3, .42), (7, .34), (13, .24), (21, .14), (31, .07)]   # 画面の端からの距離(点) → 光の濃さ


def main():
    im = Image.open(os.path.join(OWN, 'room_night.png')).convert('RGB')
    px = im.load()
    cx, cy, rx, ry = (X0 + X1) / 2, (Y0 + Y1) / 2, (X1 - X0 + 1) / 2, (Y1 - Y0 + 1) / 2
    for y in range(im.height):
        for x in range(im.width):
            inside = X0 <= x <= X1 and Y0 <= y <= Y1 and (min(x - X0, X1 - x), min(y - Y0, Y1 - y)) not in CUT
            if inside:
                d = math.hypot((x - cx) / rx, (y - cy) / ry) / math.sqrt(2) * 1.25
                px[x, y] = next(c for r, c in SCREEN if d <= r)
                continue
            far = math.hypot(max(X0 - x, 0, x - X1), max(Y0 - y, 0, y - Y1))
            a = next((a for r, a in BANDS if far <= r), 0)
            if a:   # 明るい所ほど光を受ける(テレビの黒い枠は黒いまま)
                p = px[x, y]
                a *= .35 + .65 * sum(p) / 765
                px[x, y] = tuple(round(v + ((255 - (255 - v) * (255 - g) / 255) * .5 + g * .5 - v) * a) for v, g in zip(p, GLOW))
    cols = im.getcolors(1 << 16)
    assert len(cols) <= 256, len(cols)
    idx = {c: i for i, (_, c) in enumerate(cols)}
    out = Image.new('P', im.size)   # 色をそのまま番号に(近い色への置き換えをしない)
    out.putpalette([v for _, c in cols for v in c])
    out.putdata([idx[px[x, y]] for y in range(im.height) for x in range(im.width)])
    out.save(os.path.join(OWN, 'room_tv_day.png'), optimize=True)
    print('room_tv_day.png', out.size, len(cols), '色')


if __name__ == '__main__':
    main()
