# -*- coding: utf-8 -*-
"""審査員・司会の表情の顔プレート(2026-12-23 ユーザー指示「萬田の笑顔表情がほしい」)。今は萬田の笑顔だけ。
  python3 tools/dotart/build_judge_faces.py [出力フォルダ]   (既定は images/px2。先に build_judges.py)
judge_manda.png の目と眉をドット単位で描き替え、変わったドットだけを face_manda_warai.png に書き出す(ほかのキャラと同じ紙芝居方式)。
- 笑顔(warai): 目を ∩ 型に閉じる(弧は主人公の笑顔と同じ形 = build_faces_dots.py)+眉を1ドット上げる。
  目の下の線は残す(同日ユーザー「ほうれい線ありの笑顔ドット絵で」。KEEP_BAG)。口は描かない。
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_hero as bh, build_faces_dots as fd

LINE, SKIN = (2, 1, 2), (254, 207, 168)
EYE = {'L': (71, 79, 66, 91), 'R': (71, 79, 102, 128)}   # 目のまわり(y0,y1,x0,x1)
BAG = {'L': (79, 84, 78, 92), 'R': (79, 84, 101, 115)}   # 目の下の線
BROW = {'L': (59, 65, 68, 86), 'R': (59, 65, 106, 128)}
KEEP_BAG = True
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

# ---- 島本(ひな壇ガヤの司会)の リラックス relax・怒り ikari (2026-12-24 ユーザー指示「ウケたときはリラックス、スベると怒り。
#      リラックス顔は主人公や矢田のものではなく、新橋のようにやや眉間にシワがあるもので」) ----
SK2, K2, WH2, WHS2, IR2, CR2, SH2 = (254, 205, 164), (6, 2, 2), (252, 252, 250), (205, 203, 228), (82, 76, 73), (90, 52, 40), (248, 158, 116)
S_EYE = {'L': (69, 82, 64, 91), 'R': (69, 82, 101, 128)}   # 目(y0,y1,x0,x1)
S_BROW = {'L': (58, 72, 64, 90), 'R': (58, 72, 102, 128)}
# 怒りの目(画面の左の目。右は左右を返し、光の点だけ右上へ置き直す)。k=線 w=白目 v=白目の影 i=黒目 .=肌
IKARI_EYE = """
.kkkk...................
kkkkkkkk................
.kkkkkkkkkkk............
..kkvvkkkkkkkkk.........
...kwwvvvkkkkkkkkk......
...kwwwwwkkkkkkkkkkkk...
....wwwwwkkkkkkkkkkkkkk.
....wwwwwwkkikkvvkkkkkk.
.....wwwwwkkikkwwwwkkk..
.....wwwwwwkkkwwwwwk....
......wwwwwwwwwwww......
""".strip().split('\n')

def s_split(A):
    """眉(中の灰色から4方向につながる黒い縁まで)と、目(残りの黒・白・黒目)"""
    c = A[..., :3].astype(int); is_ = lambda v: (abs(c - np.array(v)).sum(2) <= 3); out = {}
    skin = is_(SK2) | is_(SH2) | is_((252, 160, 138)) | is_(CR2)
    for s in 'LR':
        a, b, x0, x1 = S_BROW[s]; m = np.zeros(A.shape[:2], bool); m[a:b, x0:x1] = ~skin[a:b, x0:x1]
        seed = np.zeros_like(m); seed[a:b, x0:x1] = is_((46, 45, 45))[a:b, x0:x1]; todo = list(zip(*np.where(seed))); brow = seed.copy()
        while todo:
            y, x = todo.pop()
            for q in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if m[q] and not brow[q]: brow[q] = True; todo.append(q)
        a, b, x0, x1 = S_EYE[s]; e = np.zeros_like(m); e[a:b, x0:x1] = (~skin | is_(SH2))[a:b, x0:x1]
        if s == 'R': e[:, 126:] = False                  # 顔の右はしの影は残す
        out[s] = (brow, e & ~brow)
    return out

def s_brow(B, A, brow, side, fn):
    """眉の列ごとに上下へずらす(形・縁・太さは元のまま)。fn(t): t=0 眉尻 → 1 眉頭。返り値=ずらす量(下が正)"""
    xs = np.where(brow)[1]; o, i = (xs.min(), xs.max()) if side == 'L' else (xs.max(), xs.min())
    B[brow, :3] = SK2
    for x in range(xs.min(), xs.max() + 1):
        ys = np.where(brow[:, x])[0]; d = int(round(fn((x - o) / float(i - o))))
        B[ys + d, x] = A[ys, x]

def s_clear(A):
    B = A.copy(); sp = s_split(A)
    for s in 'LR': B[sp[s][1], :3] = SK2
    return B, sp

def s_uncrease(B):
    q = B[62:73, 97:104]; q[(abs(q[..., :3].astype(int) - np.array(CR2)).sum(2) <= 3), :3] = SK2   # 元の1本だけの皺

def shimamoto_relax(A):
    """閉じた ‿ の目(弧は主人公のリラックスと同じ)。眉は眉頭を上げてゆるめるが、少し下がったまま。眉間の皺は残し、左右にそろえる"""
    B, sp = s_clear(A); arcs = fd.hero_closed_eyes(bh.OUT)
    for s in 'LR':
        ys, xs = np.where(sp[s][1]); pts, w = arcs[s]; ox = int(round((xs.min() + xs.max()) / 2 - (w - 1) / 2))
        for dy, dx in pts: B[79 + dy, ox + dx, :3] = K2
        s_brow(B, A, sp[s][0], s, lambda t: 1 - 4 * t)
    s_uncrease(B)
    for y in range(65, 69): B[y, 93, :3] = CR2; B[y, 98, :3] = CR2
    return B

def shimamoto_ikari(A):
    """目を見開いてにらむ+眉頭をぐっと下げる+眉間の皺を深く"""
    B, sp = s_clear(A); col = dict(k=K2, w=WH2, v=WHS2, i=IR2)
    for s in 'LR':
        s_brow(B, A, sp[s][0], s, lambda t: -2 + 5 * t)
        for r, row in enumerate(IKARI_EYE):
            for c, ch in enumerate(row):
                x = 65 + c if s == 'L' else 126 - c
                if ch != '.' and tuple(B[71 + r, x, :3]) not in ((46, 45, 45),): B[71 + r, x, :3] = col[ch]
    s_uncrease(B)
    for dy, dx in ((0, 0), (1, 0), (2, 1), (3, 1), (4, 1), (5, 0), (6, 0)):
        B[66 + dy, 92 + dx, :3] = CR2; B[66 + dy, 99 - dx, :3] = CR2
    return B

def save(out, src, name, fn):
    A = np.asarray(Image.open(os.path.join(bh.OUT, src)).convert('RGBA')); B = fn(A)
    ch = (A != B).any(2); P = np.zeros_like(A); P[ch] = B[ch]
    assert (A[..., 3] == B[..., 3]).all()                # 輪郭の外へはみ出さない
    Image.fromarray(P, 'RGBA').save(os.path.join(out, name)); print(name, '変えたドット', int(ch.sum()))

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    save(out, 'judge_manda.png', 'face_manda_warai.png', warai)
    save(out, 'judge_shimamoto.png', 'face_shimamoto_relax.png', shimamoto_relax)
    save(out, 'judge_shimamoto.png', 'face_shimamoto_ikari.png', shimamoto_ikari)
