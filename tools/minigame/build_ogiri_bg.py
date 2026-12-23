# -*- coding: utf-8 -*-
"""大喜利ライブの会場とお題のボードを、ユーザーが Gemini で作った原画からドット絵にする。

  python3 tools/minigame/build_ogiri_bg.py

原画: images/bg/src/ogiri_venue.jpg(会場) / ogiri_board.jpg(ボード)
出力: images/bg/own/ogiri_top.png(照明と板) / ogiri_mid.png(無地の壁。縦に繰り返す) / ogiri_bottom.png(黄色い光と台) / ogiri_board.png(ボード)
      images/px2/ogiri_rivals.png(ほかの参加者のシルエット。原画は使わず、今あるキャラの立ち絵を黒く塗る)
- 会場は上・中・下に分ける。スマホの形で縦の長さが変わっても、中の無地の壁だけが伸び、照明は上、台は下にそろう。
- 粗さと色数は、ほかの背景(tools/bg/build_bg.py)と同じ(画面で1点=約1.25、48色)。
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC, OUT = os.path.join(ROOT, 'images', 'bg', 'src'), os.path.join(ROOT, 'images', 'bg', 'own')
W, COLORS = 312, 48          # 画面の横幅390に対して1点=1.25
TOP, BOTTOM = 286, 340       # ドット絵にした後の、上の絵の終わりと下の絵の始まり(間は無地の壁)
BOARD = (197, 154, 1147, 602)   # 原画の中のボードの外側(左,上,右,下)
BOARD_W = 172                # 枠の太さが10点になる幅


def venue():
    im = Image.open(os.path.join(SRC, 'ogiri_venue.jpg')).convert('RGB')
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    a = np.asarray(im)
    mid = np.median(a[TOP:BOTTOM], axis=0).astype('uint8')[None]
    # 継ぎ目が見えないように、上下とも継ぎ目に近い24行を無地の壁の色へ寄せる
    a = a.astype(float)
    for i in range(24):
        t = (i + 1) / 24
        a[TOP - 24 + i] = a[TOP - 24 + i] * (1 - t) + mid[0] * t
        a[BOTTOM + 23 - i] = a[BOTTOM + 23 - i] * (1 - t) + mid[0] * t
    a[TOP:BOTTOM] = mid
    a = a.round().astype('uint8')
    # 面積の小さい青と赤の光が灰色に落ちないように、左右のふちを増やした見本から48色を選ぶ
    edge = np.concatenate([a[215:470, :18], a[215:470, -18:]], axis=1)
    pal = Image.fromarray(np.concatenate([a.reshape(-1, 3)] + [edge.reshape(-1, 3)] * 12)[None])
    pal = pal.quantize(colors=COLORS, method=Image.Quantize.MAXCOVERAGE, kmeans=2, dither=Image.Dither.NONE)
    q = Image.fromarray(a).quantize(palette=pal, dither=Image.Dither.NONE)
    q.crop((0, 0, W, TOP)).save(os.path.join(OUT, 'ogiri_top.png'), optimize=True)
    q.crop((0, TOP, W, TOP + 8)).save(os.path.join(OUT, 'ogiri_mid.png'), optimize=True)
    q.crop((0, BOTTOM, W, q.height)).save(os.path.join(OUT, 'ogiri_bottom.png'), optimize=True)
    print('会場', q.size, '上', TOP, '下', q.height - BOTTOM)


# ボードの色(原画から取った色)。枠はまっすぐなので、左右の断面を読んで組み立てる(線が途切れない)
PAL = {'ink': (22, 35, 62), 'gray': (51, 51, 49), 'hi': (104, 104, 108), 'yellow': (252, 206, 62), 'shade': (196, 202, 212), 'white': (255, 255, 255)}
WEIGHT = {'yellow': 1.7, 'hi': 1.2}


def section(line, n):
    """断面(外→内)を n 点に縮める。1点ぶんの中でいちばん多い色にする(細い黄色の線は少し優先)"""
    names, cols = list(PAL), np.array(list(PAL.values()), float)
    k = np.argmin(((line[:, None].astype(float) - cols[None]) ** 2).sum(2), axis=1)
    step, out = BOARD_STEP, []
    for i in range(n):
        c = k[round(i * step):round((i + 1) * step)]
        out.append(names[max(range(len(names)), key=lambda m: (c == m).sum() * WEIGHT.get(names[m], 1))])
    return out


def board():
    global BOARD_STEP
    im = np.asarray(Image.open(os.path.join(SRC, 'ogiri_board.jpg')).convert('RGB').crop(BOARD))
    BOARD_STEP = im.shape[1] / BOARD_W
    w, h, n = BOARD_W, round(im.shape[0] / BOARD_STEP), 12
    cy = im.shape[0] // 2
    L, R = section(im[cy], n), section(im[cy, ::-1], n)
    T, B = L, R   # 光は左上から。上は左と、下は右と同じ断面にして、線の太さをそろえる
    out = np.zeros((h, w, 3), 'uint8')
    for y in range(h):
        for x in range(w):
            d, s = min((x, 0), (w - 1 - x, 1), (y, 2), (h - 1 - y, 3))
            out[y, x] = PAL[(L, R, T, B)[s][d]] if d < n else PAL['white']
    Image.fromarray(out).quantize(colors=8).save(os.path.join(OUT, 'ogiri_board.png'), optimize=True)
    print('ボード', (w, h), '\n 左', L, '\n 右', R)


# ほかの参加者。(立ち絵, 中心のx) 画面の横幅390のうちの位置。真ん中は主人公が立つので空ける
RIVALS = (('hirakata_base', 40), ('takeda_base', 101), ('shinbashi_base', 289), ('ogura_base', 350))
DOT = 164 / 192              # 主人公の1点の大きさ(画面の横幅390に対して)。シルエットも同じ粗さにする
RIVAL = 0.74                 # 主人公に対する大きさ(うしろに立つので小さい)
BODY, RIM, EDGE = (13, 13, 18), (214, 170, 66), (74, 66, 48)   # 体・光が当たる側のふち・反対側のふち


def rivals():
    n = round(192 * RIVAL)
    w = round(390 / DOT)
    out = np.zeros((n, w, 4), 'uint8')
    for name, cx in RIVALS:
        m = Image.open(os.path.join(ROOT, 'images', 'px2', name + '.png')).convert('RGBA').getchannel('A')
        m = np.asarray(m.resize((n, n), Image.BOX)) >= 128
        f = Image.fromarray((np.pad(m, 1) * 255).astype('uint8')).copy()   # 写しにしないと塗りが反映されない
        ImageDraw.floodfill(f, (0, 0), 128)
        m = np.asarray(f)[1:-1, 1:-1] != 128      # 腕と体の間などの小さな穴を埋める
        g = np.pad(m, 1)
        lit = 1 if cx < 195 else -1     # 光は画面の真ん中から
        side = m & ~(np.roll(g, -lit, 1) & np.roll(np.roll(g, -lit, 1), 1, 0))[1:-1, 1:-1]   # 真横と斜め上。線が途切れない
        edge = m & ~(np.roll(g, 1, 0) & np.roll(g, -1, 0) & np.roll(g, 1, 1) & np.roll(g, -1, 1))[1:-1, 1:-1]
        c = np.zeros((n, n, 4), 'uint8')
        c[m] = BODY + (255,)
        c[edge] = EDGE + (255,)
        c[side] = RIM + (255,)
        x = round(cx / DOT) - n // 2
        for i in range(n):              # 画面の外へ出る列は捨てる
            if 0 <= x + i < w:
                k = c[:, i, 3] > 0
                out[k, x + i] = c[k, i]
    Image.fromarray(out).save(os.path.join(ROOT, 'images', 'px2', 'ogiri_rivals.png'), optimize=True)
    print('参加者', (w, n))


venue()
board()
rivals()
