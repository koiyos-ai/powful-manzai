# -*- coding: utf-8 -*-
"""審査員・司会の表情の顔プレート(2026-12-23 ユーザー指示「萬田の笑顔表情がほしい」)。今は萬田の笑顔だけ。
  python3 tools/dotart/build_judge_faces.py [出力フォルダ]   (既定は images/px2。先に build_judges.py)
judge_manda.png の目と眉をドット単位で描き替え、変わったドットだけを face_manda_warai.png に書き出す(ほかのキャラと同じ紙芝居方式)。
- 笑顔(warai): 目を ∩ 型に閉じる(弧は主人公の笑顔と同じ形 = build_faces_dots.py)+眉を1ドット上げる。
  目の下の線は、閉じた目とつながって「<」に見えるので、笑顔のときだけ消す(KEEP_BAG)。口は描かない。
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_hero as bh, build_faces_dots as fd

LINE, SKIN = (2, 1, 2), (254, 207, 168)
EYE = {'L': (71, 79, 66, 91), 'R': (71, 79, 102, 128)}   # 目のまわり(y0,y1,x0,x1)
BAG = {'L': (79, 84, 78, 92), 'R': (79, 84, 101, 115)}   # 目の下の線
BROW = {'L': (59, 65, 68, 86), 'R': (59, 65, 106, 128)}
KEEP_BAG = False
ARC_DY = 0                                               # 弧を目の中心から下げる量

def part(A, box, thr=330):
    """box の中の、肌でない暗い・白い・灰色のドット(目や眉)"""
    y0, y1, x0, x1 = box; m = np.zeros(A.shape[:2], bool); b = A[y0:y1, x0:x1].astype(int)
    skin = (b[..., 0] > 240) & (b[..., 2] < 200)
    m[y0:y1, x0:x1] = ~skin & (b[..., 3] > 0); return m

def warai(A):
    B = A.copy(); arcs = fd.hero_closed_eyes(bh.OUT)
    for s in 'LR':
        e = part(A, EYE[s])
        ys, xs = np.where(e); cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        B[e, :3] = SKIN
        if not KEEP_BAG:                                 # 線と、その脇のほんのりした影も肌にする
            a, b, c, d = BAG[s]; q = B[a:b, c:d]; q[(q[..., 2] != 136) & (q[..., 3] > 0), :3] = SKIN
        pts, w = fd.flip(arcs[s]); r = [p[0] for p in pts]
        oy = round(cy - (min(r) + max(r)) / 2) + ARC_DY; ox = round(cx - (w - 1) / 2)
        for y, x in pts: B[oy + y, ox + x, :3] = LINE
        m = part(A, BROW[s]); ys, xs = np.where(m); B[m, :3] = SKIN; B[ys - 1, xs] = A[ys, xs]
    return B

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    A = np.asarray(Image.open(os.path.join(bh.OUT, 'judge_manda.png')).convert('RGBA')); B = warai(A)
    ch = (A != B).any(2); P = np.zeros_like(A); P[ch] = B[ch]
    assert (A[..., 3] == B[..., 3]).all()                # 輪郭の外へはみ出さない
    Image.fromarray(P, 'RGBA').save(os.path.join(out, 'face_manda_warai.png')); print('manda warai 変えたドット', int(ch.sum()))
