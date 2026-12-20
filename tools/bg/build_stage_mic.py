# -*- coding: utf-8 -*-
"""劇場の舞台の絵(images/bg/own/stage_day.png)から、描いてあるスタンドマイクだけを切り抜く。

  python3 tools/bg/build_stage_mic.py     # images/bg/own/stage_day_mic.png(555x312・マイク以外は透明)を書く

- 2026-12-20 ユーザー指示「手が動く時にマイクより手が前になる」。
  劇場出番は絵のマイクを使う(重ねるマイク画像は二重になるので出さない・同日の指示)。
  そこで絵と同じ大きさの透明な画像にマイクの点だけを写し、二人より手前に重ねる。
  絵と同じ置き方(cover・center 62%)で重ねるので、点の位置は絵とぴったり重なり、二重にはならない。
- 切り抜く範囲は stage_day.png の点を見て行ごとに決めた(build_bg.py で絵を作り直したら見直す)。
  頭・支柱は列の範囲そのまま。足(床の上)は暗い点だけ(床の明るい点と影は写さない)。
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'images', 'bg', 'own', 'stage_day.png')
OUT = os.path.join(ROOT, 'images', 'bg', 'own', 'stage_day_mic.png')

# (上の行, 下の行, 左の列, 右の列) いずれも含む。頭→留め具→支柱→足の付け根
RANGES = [
    (130, 130, 277, 278),   # 頭のてっぺん
    (131, 131, 274, 280),
    (132, 142, 273, 281),   # 頭(網)
    (143, 143, 271, 282),   # 頭の下の金具
    (144, 153, 272, 281),   # 頭の胴
    (154, 157, 274, 281),
    (158, 167, 274, 279),   # 留め具
    (168, 195, 275, 278),   # 支柱(明るい幕の前)と継ぎ目
    (196, 247, 276, 278),   # 支柱(暗い幕・床の前)
    (248, 249, 275, 281),   # 足の付け根
    (250, 252, 274, 281),
    (253, 254, 273, 281),
]
FOOT = (255, 275, 246, 306)   # 足(三脚)の範囲。ここは暗い点だけ写す
FOOT_DARK = 100               # 明るさ(0.3R+0.6G+0.1B)がこれ未満の点を足とみなす


def lum(p):
    return 0.3 * p[0] + 0.6 * p[1] + 0.1 * p[2]


def main():
    im = Image.open(SRC).convert('RGB')
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    n = 0
    for y0, y1, x0, x1 in RANGES:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                out.putpixel((x, y), im.getpixel((x, y)) + (255,))
                n += 1
    y0, y1, x0, x1 = FOOT
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            p = im.getpixel((x, y))
            if lum(p) < FOOT_DARK:
                out.putpixel((x, y), p + (255,))
                n += 1
    out.save(OUT, optimize=True)
    print('wrote', os.path.relpath(OUT, ROOT), n, 'px')


if __name__ == '__main__':
    main()
