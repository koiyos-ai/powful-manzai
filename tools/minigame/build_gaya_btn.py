# -*- coding: utf-8 -*-
"""ひな壇ガヤの丸いボタンを、ユーザーが Gemini で作った原画(灰色・無地)からドット絵にする。

  python3 tools/minigame/build_gaya_btn.py

原画: images/bg/src/gaya_button.jpg / 出力: images/bg/own/gaya_btn.png(左から ふだん・押した瞬間・光る の3コマ。1コマ FW x FH)
- 1枚に並べるのは、光る絵を初めて出すときに読み込みで遅れないため。コマの間に透明の1点を空ける。
- 粗さは、スタジオの絵(build_gaya_bg.py)と同じ(画面の横390で1点=約1.25)。◯✕△□は gaya-play.html が文字で重ねる。
- 原画の明るさを5段に分け、線は「その点に線が何割入るか」、ほかは多数決で決める(ぼけた中間の色を作らない)。
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
W = 112   # ボタンの直径(点)
# 段: 線, 影, 中, 明, つや。面(FACE)とふち(RIM)で別の色にする
COLORS = {
    'futsu': dict(line='0a0c16', face=('1c2136', '222740', '2b3150', '59628a'), rim=('2c3250', '4a5170', '69719a', '69719a')),
    'osu':   dict(line='0a0c16', face=('2c3350', '343b5b', '414a70', '7680ac'), rim=('333a5a', '565e82', '7780aa', '7780aa')),
    'hikaru': dict(line='3a1a00', face=('eba51f', 'f7c234', 'ffe14d', 'fffbe0'), rim=('c99a4a', 'f3e3b0', 'ffffff', 'ffffff')),
}


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


src = Image.open(os.path.join(ROOT, 'images', 'bg', 'src', 'gaya_button.jpg')).convert('RGB')
flood = src.copy()
for p in ((0, 0), (src.width - 1, 0), (0, src.height - 1), (src.width - 1, src.height - 1)):
    ImageDraw.floodfill(flood, p, (255, 0, 255), thresh=60)
out = (np.array(flood) == (255, 0, 255)).all(-1)   # 外側の緑
ys, xs = np.where(~out)
x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
k = (x1 - x0) / W
H = round((y1 - y0) / k)
lum = np.array(src.convert('L')).astype(int)
cls = np.digitize(lum, [105, 188, 224, 248])   # 0線 1影 2中 3明 4つや
inner = Image.fromarray(((cls > 0) & ~out).astype('uint8') * 255).copy()
ImageDraw.floodfill(inner, (int(x0 + x1) // 2, int(y0 + (x1 - x0) // 2)), 128)
face = np.array(inner) == 128   # 内側の線の中=押す面

idx = np.zeros((H, W), int)   # 0=透明 1=線 2..5=面 6..9=ふち
for j in range(H):
    for i in range(W):
        s = np.s_[round(y0 + j * k):round(y0 + (j + 1) * k), round(x0 + i * k):round(x0 + (i + 1) * k)]
        o, c, f = out[s], cls[s], face[s]
        if o.mean() > .5:
            continue
        v = ~o & (c > 0)
        if (~o & (c == 0)).mean() > .42 or not v.any():
            idx[j, i] = 1
            continue
        n = np.bincount(c[v], minlength=5)[1:]
        idx[j, i] = (2 if f[v].mean() > .5 else 6) + int(n.argmax())

FW, FH = W + 2, H + 2
sheet = np.zeros((FH, FW * len(COLORS), 4), 'uint8')
for n, c in enumerate(COLORS.values()):
    pal = np.array([[0, 0, 0, 0]] + [rgb(h) + [255] for h in (c['line'], *c['face'], *c['rim'])], 'uint8')
    sheet[1:H + 1, n * FW + 1:n * FW + 1 + W] = pal[idx]
path = os.path.join(ROOT, 'images', 'bg', 'own', 'gaya_btn.png')
Image.fromarray(sheet).quantize(64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True)
print(path, sheet.shape, 'コマ', FW, FH, os.path.getsize(path), 'bytes')
