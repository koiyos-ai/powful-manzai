# -*- coding: utf-8 -*-
"""美咲の涙顔(2027-01-01 ユーザー「正規エンド用に美咲の涙顔が必要。作ってみて」)。
  python3 tools/dotart/build_misaki_namida.py [出力フォルダ]
目は build_misaki_faces.py と同じ美咲自身の目の線を使い、眉と涙だけを足す(鼻と口は描かない)。【提案・未承認】の案3つ(ゲームには未組み込み):
  a = 目をふせて静かに泣く(‿) / b = 泣き笑い(∩) / c = 目を開けたまま、涙がこぼれる
涙は目の縁から細く始まり、頬に沿って流れ、先がしずくになる(筒のように浮かせない)。"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_misaki_faces as mf

T = {'o': (86, 150, 206), 'm': (150, 208, 240), 'l': (208, 238, 252), 'w': (255, 255, 255)}   # 涙の縁・中・明るい所・光
SKIN, BROWN = mf.PAL[mf.SK], mf.PAL[mf.H]


def put(a, x, y, c): a[y, x] = T[c] if isinstance(c, str) else c


LONG = ['.ll...', '.llm..', '.llm..', '.llmo.', '.llmo.', 'ollmm.', 'olllmo', 'owllmo', 'owwlmo', 'owllmo', 'ollmmo', '.ommo.', '..oo..']
SHORT = ['.ll..', '.llm.', 'ollm.', 'owlmo', 'owlmo', 'olmmo', '.ooo.']


def tear(a, x0, y0, shape, flip=False):
    """(x0,y0)=目の縁に付く所。なだらかに太るしずく。flip=左右を返す"""
    for dy, row in enumerate(shape):
        for dx, c in enumerate(row[::-1] if flip else row):
            if c != '.': put(a, x0 - len(row) // 2 + dx, y0 + dy, c)


def pool(a, pts):
    for x, y, c in pts: put(a, x, y, c)


def sad_brow(a):
    """見えている右眉(画面の右)を、眉頭が上がった形にする"""
    a[65, 111:116] = SKIN
    for x, y in ((109, 63), (110, 63), (111, 64), (112, 64), (113, 64), (114, 65), (115, 65), (116, 66)): a[y, x] = BROWN


def make(kind, base, L0):
    pal = np.array(mf.PAL, np.uint8)
    L = L0.copy()
    if kind in 'ab':
        for s in 'LR': mf.closed(L, L0, s, 'relax' if kind == 'a' else 'warai')
    a = base.copy(); ch = L != L0; a[ch, :3] = pal[L[ch]]
    a = a[:, :, :3].copy()
    sad_brow(a)
    if kind == 'a':
        tear(a, 72, 78, LONG); tear(a, 118, 78, SHORT, True)
    elif kind == 'b':
        tear(a, 67, 76, SHORT); tear(a, 122, 76, SHORT, True)
    else:
        # 目の下の縁に涙をため、黒目の光を大きくする
        for s in 'LR':
            e = mf.eye_mask(L0, s); xs = np.where(e.any(0))[0]
            for x in xs[3:-2]:
                b = int(np.where(e[:, x])[0].max())
                if b < 76: continue
                put(a, x, b, 'o'); put(a, x, b - 1, 'l'); put(a, x, b - 2, 'm')
        for cx in (78, 112):                        # うるんだ光(下の小さい光を足す)
            for x, y in ((cx, 75), (cx + 1, 75), (cx, 76), (cx + 1, 76), (cx + 2, 76)): put(a, x, y, 'w')
        tear(a, 73, 80, LONG); tear(a, 117, 80, SHORT, True)
    out = np.zeros(base.shape, np.uint8); d = (a != base[:, :, :3]).any(2)
    out[d, :3] = a[d]; out[d, 3] = 255
    return Image.fromarray(out)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    p = os.path.join(mf.bh.OUT, 'misaki_base.png')
    base = np.array(Image.open(p).convert('RGBA')); L0 = mf.fd.load(p, mf.PAL)
    for k in 'abc': make(k, base, L0).save(os.path.join(out, 'namida_%s.png' % k))
