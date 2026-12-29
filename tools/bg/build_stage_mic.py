# -*- coding: utf-8 -*-
"""舞台の絵に描いてあるスタンドマイクだけを切り抜く。

  python3 tools/bg/build_stage_mic.py
    → images/bg/own/stage_day_mic.png     劇場出番の舞台(stage_day.png)のマイク(555x312・マイク以外は透明)
    → images/bg/own/m1_final_day_mic.png  MIグランプリ決勝の舞台(m1_final_day.png)のマイク(同)
    → images/bg/own/m1_mic.png            MIグランプリ決勝のマイクだけの絵(周りを切り詰めたもの)。MIグランプリ予選の舞台に置く

- 2026-12-20 ユーザー指示「手が動く時にマイクより手が前になる」。
  劇場出番は絵のマイクを使う(重ねるマイク画像は二重になるので出さない・同日の指示)。
  そこで絵と同じ大きさの透明な画像にマイクの点だけを写し、二人より手前に重ねる。
  絵と同じ置き方(cover・center 62%)で重ねるので、点の位置は絵とぴったり重なり、二重にはならない。
- 2026-12-20 ユーザー指示「このマイクを切り出し、キャラの腕に被らないように。そして予選のマイクもこちらから切り出したマイクを流用」
  = MIグランプリ決勝の舞台も同じ作り方で手前に重ね、そのマイクだけの絵を予選の舞台のセンターマイクに使う。
- 切り抜く範囲は絵の点を見て決めた(build_bg.py で絵を作り直したら見直す)。
  劇場: 頭・支柱は行ごとの列の範囲そのまま、足(床の上)は暗い点だけ(床の明るい点と影は写さない)。
  決勝: 頭(後ろは赤い幕)は赤くない点(緑÷赤が0.55以上)、支柱(後ろは階段と床)は列の範囲、足は暗い点だけ。
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OWN = os.path.join(ROOT, 'images', 'bg', 'own')


def lum(p):
    return 0.3 * p[0] + 0.6 * p[1] + 0.1 * p[2]


def not_red(p):
    return p[0] == 0 or p[1] / p[0] >= 0.55


# 絵ごとの切り抜き方。(上の行, 下の行, 左の列, 右の列, 写す点の条件) いずれも含む。条件 None は全部写す
MICS = {
    'stage_day': [
        (130, 130, 277, 278, None),   # 頭のてっぺん
        (131, 131, 274, 280, None),
        (132, 142, 273, 281, None),   # 頭(網)
        (143, 143, 271, 282, None),   # 頭の下の金具
        (144, 153, 272, 281, None),   # 頭の胴
        (154, 157, 274, 281, None),
        (158, 167, 274, 279, None),   # 留め具
        (168, 195, 275, 278, None),   # 支柱(明るい幕の前)と継ぎ目
        (196, 247, 276, 278, None),   # 支柱(暗い幕・床の前)
        (248, 249, 275, 281, None),   # 足の付け根
        (250, 252, 274, 281, None),
        (253, 254, 273, 281, None),
        (255, 275, 246, 306, lambda p: lum(p) < 100),   # 足(三脚)。暗い点だけ
    ],
    'm1_final_day': [
        (175, 215, 268, 288, not_red),                  # 頭と支柱の上(後ろは赤い幕)
        (216, 270, 276, 278, None),                     # 支柱(後ろは階段と床)
        (271, 289, 260, 296, lambda p: lum(p) < 138),   # 足(三脚)。暗い点だけ
    ],
}
SPRITE = {'m1_final_day': 'm1_mic.png'}   # マイクだけの絵も書く


def main():
    for name, ranges in MICS.items():
        im = Image.open(os.path.join(OWN, name + '.png')).convert('RGB')
        out = Image.new('RGBA', im.size, (0, 0, 0, 0))
        n = 0
        for y0, y1, x0, x1, cond in ranges:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    p = im.getpixel((x, y))
                    if cond is None or cond(p):
                        out.putpixel((x, y), p + (255,))
                        n += 1
        out.save(os.path.join(OWN, name + '_mic.png'), optimize=True)
        print('wrote', name + '_mic.png', n, 'px')
        if name in SPRITE:
            box = out.getbbox()
            out.crop(box).save(os.path.join(OWN, SPRITE[name]), optimize=True)
            print('wrote', SPRITE[name], 'box', box, 'size', (box[2] - box[0], box[3] - box[1]))


if __name__ == '__main__':
    main()
