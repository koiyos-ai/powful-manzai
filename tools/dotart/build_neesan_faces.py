# -*- coding: utf-8 -*-
"""姉さんの表情 2種の顔プレート(2027-01-01 ユーザー指示「姉さんモブの笑顔と怒り顔を作成して」)。
  python3 tools/dotart/build_neesan_faces.py [出力フォルダ]   (既定は images/px2)
neesan_base.png(build_mobs.py)の目と眉だけをドット単位で描き替える(紙芝居方式)。鼻と口は描かない。
- 笑顔(warai)     : 姉さん自身の上まぶた(まつ毛)の線を、目の真ん中へ下ろして ∩ 型に閉じる + 目尻に上向きのまつ毛 + 見えている眉を1ドット上げる(美咲の笑顔と同じ作り方)
- 怒り(tsukkomi) : 眉頭を下げた太い眉(主人公・矢田の怒りと同じ形)+ 上まぶたを目頭側ほど下ろして、つり目にする
"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_hero as bh

LINE, BROWC, SKIN, SHADE, WHITE = (26, 18, 22), (28, 26, 36), (250, 204, 170), (238, 160, 125), (252, 252, 252)
EYES = {'L': (63, 78, 63, 88), 'R': (63, 78, 103, 128)}      # y0,y1,x0,x1


# 笑顔のまつ毛(右目の座標。行: [(左端, 右端)…])。根元を太く先を細く、上向きに2本。目尻の線と合わせて3本に見える
_LASH = {65: [(125, 125)], 66: [(123, 125)], 67: [(121, 124)], 68: [(121, 123), (127, 128)], 69: [(125, 127)], 70: [(124, 126)], 71: [(124, 125)]}
LASH = [(y, x) for y, r in _LASH.items() for x0, x1 in r for x in range(x0, x1 + 1)]


def eq(a, c): return (a == np.array(c)).all(-1)


def eye(a, s):
    y0, y1, x0, x1 = EYES[s]; m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = ~(eq(a, SKIN) | eq(a, SHADE))[y0:y1, x0:x1]
    return m


def crease(a):
    """目の上の二重の線の切れ端を消す"""
    for y, x0, x1 in ((62, 75, 82), (61, 108, 118), (62, 108, 118)): a[y, x0:x1] = SKIN


def shade(a):
    """左の眉頭の下に浮いた影のかたまりを消す"""
    a[59:63, 80:90] = SKIN


def warai(a, b):
    crease(a)
    for s in 'LR':
        e = eye(b, s); ys, xs = np.where(e); a[e] = SKIN
        band = {}
        for x in sorted(set(xs)):
            y = int(np.where(e[:, x])[0].min()); k = 0
            while k < 3 and eq(b[y + k, x], LINE): k += 1
            if k: band[x] = (y, k)
        t0 = min(y for y, k in band.values()); t1 = max(y + k - 1 for y, k in band.values())
        top = round((ys.min() + ys.max()) / 2 - (t1 - t0) / 2)
        for x, (y, k) in band.items(): a[top + y - t0:top + y - t0 + k, x] = LINE
    # 左の目尻はまつ毛が切れ切れになるので、きれいに出た右目を左右に返して使う
    L = slice(62, 89); a[60:79, L][eq(a, LINE)[60:79, L]] = SKIN
    for y, x in zip(*np.where(eq(a, LINE)[62:78, 103:129])): a[62 + y, 191 - (103 + x)] = LINE
    # まつ毛(2027-01-01 ユーザー「姉さんは女性なので笑顔の目にまつ毛を書き足して」): 右目の座標で描き、左は左右に返す
    for y, x in LASH:
        a[y, x] = LINE; a[y, 191 - x] = LINE
    shade(a)
    brow = np.zeros(b.shape[:2], bool); brow[54:60, 104:127] = eq(b, (52, 50, 62))[54:60, 104:127]
    a[brow] = SKIN; ys, xs = np.where(brow); a[ys - 1, xs] = (52, 50, 62)


def okori(a, b):
    crease(a)
    # 右の眉を消す。左は、前髪の下に出ている眉だけ消す(前髪の縁は残す)
    m = eq(b, (52, 50, 62)); a[54:60, 104:127][m[54:60, 104:127]] = SKIN
    for y in (57, 58):
        for x in range(67, 88): a[y, x] = SKIN
    a[56, 73:88] = SKIN; shade(a)
    for s in 'LR':
        sg = 1 if s == 'L' else -1; cx = 88 if s == 'L' else 102          # 目頭の列
        e = eye(b, s); ys, xs = np.where(e)
        out = b.copy(); keep = a.copy(); keep[e] = SKIN
        for x in sorted(set(xs)):
            col = np.where(e[:, x])[0]; y0, y1 = int(col.min()), int(col.max())
            t = min(1, max(0, 1 - abs(cx - x) / 24))                     # 目頭=1、目尻=0
            n = round(4 * t); k = 0
            while k < 9 and eq(b[y0 + k, x], LINE): k += 1
            for y in range(y0 + n, y1 + 1): keep[y, x] = b[y, x]
            for y in range(y0 + n, min(y1 + 1, y0 + n + 3)): keep[y, x] = LINE
        a[:] = keep
        hx = 76 if s == 'L' else 109                                     # 黒目の白い光
        for y, x in ((70, hx), (70, hx + 1), (71, hx), (71, hx + 1)): a[y, x] = WHITE
        # 眉: 目尻の上から目頭へ下がる、太さ3〜4の帯
        for i in range(22):
            x = (66 if s == 'L' else 124) + sg * i; yc = 56.2 + i * 8.2 / 21
            w = 2 if i < 2 else 3 if i < 8 else 4
            if i > 19: w = 3
            y = int(round(yc)); a[y:y + w, x] = BROWC
            if i > 11:                                               # 眉頭と目のあいだに残る1〜2ドットの肌のすき間を埋める
                q = y + w
                while q < 70 and eq(a[q, x], SKIN): q += 1
                if q < 70 and q - y - w <= 2 and eq(a[q, x], LINE): a[y + w:q, x] = LINE


def plate(a, b):
    out = np.zeros(a.shape[:2] + (4,), np.uint8); d = (a != b).any(2); out[d, :3] = a[d]; out[d, 3] = 255
    return Image.fromarray(out)


if __name__ == '__main__':
    o = sys.argv[1] if len(sys.argv) > 1 else bh.OUT; os.makedirs(o, exist_ok=True)
    b = np.array(Image.open(os.path.join(bh.OUT, 'neesan_base.png')).convert('RGBA'))[:, :, :3]
    for k, f in (('warai', warai), ('tsukkomi', okori)):
        a = b.copy(); f(a, b); plate(a, b).save(os.path.join(o, 'face_neesan_%s.png' % k)); print('face_neesan_' + k)
