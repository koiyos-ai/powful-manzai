# -*- coding: utf-8 -*-
"""美咲の表情の顔プレート(2026-12-19 ユーザー指示「表情バリュエーションのみ作って」「笑顔、リラックス、真剣の3種で」)。
  python3 tools/dotart/build_misaki_faces.py [体の画像のフォルダ] [出力フォルダ]   (どちらも既定は images/px2)
体の画像 misaki_base.png(build_misaki.py)の目と眉をドット単位で描き替え、変わったドットだけを
face_misaki_<表情>.png として書き出す(build_faces_dots.py・build_ogura_faces.py と同じ紙芝居方式)。
美咲の目は大きく、上まぶた(まつ毛)の線が太い。眉はほとんど前髪に隠れていて、右眉が短く1本だけ見えている。
- 笑顔(warai)    : 目を ∩ 型に閉じる + 見えている眉を1ドット上げる
- リラックス(relax): 目を ‿ 型に閉じる + 見えている眉を1ドット上げる
- 真剣(shinken)  : 上まぶたを2ドット下ろして目を細める(黒目の白い光はまぶたと同じだけ下へ)+ 見えている眉の眉頭を1ドット下げる
閉じた目は、主人公の弧を使わず美咲自身の上まぶた(まつ毛)の帯を太さごとそのまま使う
(主人公の目より大きく、目尻にまつ毛の跳ねがあるため。帯は真ん中が太く端が細い=ほかのキャラの閉じた目と同じ形になる)。
∩ はその帯を目の上下の真ん中へ、‿ は上下に返して目の下寄りへ置く。形は原画の上まぶたから取り、AIの想像で作らない(ART_RULES)。
"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, build_hero as bh, build_misaki as bm, build_faces_dots as fd

K, H, SK, WH, WHS, EYE = seg.K, seg.HAIR, seg.SK, seg.WH, seg.WHS, seg.EYE
PAL = bm.PAL
EXPRS = ('warai', 'relax', 'shinken')
EYE_LABELS = (K, WH, WHS, EYE, bm.IRIS2)

# 書き出し画像(192x192)の座標。misaki_base.png で実測
EYEBOX = {'L': (66, 84, 62, 91), 'R': (66, 84, 99, 131)}    # 目のまわり(y0,y1,x0,x1)。目はこの中のいちばん大きいかたまり
BROW = (63, 67, 106, 118)                                   # 前髪の下に見えている右眉
BAND_MAX = 3                                                # 閉じた目に使う上まぶたの帯の太さの上限
LID = 2                                                     # 真剣で上まぶたを下ろす量

def eye_mask(L0, s):
    y0, y1, x0, x1 = EYEBOX[s]; m = np.zeros(L0.shape, bool)
    m[y0:y1, x0:x1] = np.isin(L0[y0:y1, x0:x1], EYE_LABELS)
    c = max(qc._components(m, 1), key=len); out = np.zeros_like(m)
    for p in c: out[p] = True
    return out

def lid_band(L0, e):
    """上まぶた(まつ毛)の帯: 各列の目のいちばん上から続く輪郭色(太さは最大 BAND_MAX)。{x: (上端の行, 太さ)}。
    目尻のまつ毛の先が帯から離れた点になっている列は除く(帯とつながる列だけ)"""
    band = {}
    for x in np.where(e.any(0))[0]:
        y = int(np.where(e[:, x])[0].min()); k = 0
        while L0[y + k, x] == K and k < BAND_MAX: k += 1
        if k: band[int(x)] = (y, k)
    xs = sorted(band); mid = xs[len(xs) // 2]; keep = {mid}
    for step in (1, -1):                                       # 真ん中から左右へ、上下に重なる列だけたどる
        x = mid
        while x + step in band:
            (ya, ka), (yb, kb) = band[x], band[x + step]
            if yb > ya + ka or ya > yb + kb: break
            x += step; keep.add(x)
    return {x: band[x] for x in keep}

def closed(L, L0, s, kind):
    """目を閉じる: 目を肌にして、上まぶたの帯を ∩(笑顔: 目の上下の真ん中へ)/ ‿(リラックス: 上下に返して目の下寄りへ)で置く"""
    e = eye_mask(L0, s); ys, xs = np.where(e); band = lid_band(L0, e)
    L[e] = SK
    t0 = min(y for y, k in band.values()); t1 = max(y + k - 1 for y, k in band.values())
    h = t1 - t0 + 1                                           # 帯の高さ
    if kind == 'warai':
        y_top = int(round((ys.min() + ys.max()) / 2 - (h - 1) / 2))
        for x, (y, k) in band.items():
            for i in range(k): L[y_top + (y - t0) + i, x] = K
    else:
        y_bot = ys.max() - 3
        for x, (y, k) in band.items():
            for i in range(k): L[y_bot - (y - t0) - i, x] = K

def brow(L0):
    y0, y1, x0, x1 = BROW; m = np.zeros(L0.shape, bool); m[y0:y1, x0:x1] = L0[y0:y1, x0:x1] == H
    return m

def move_brow(L, L0, dy):
    m = brow(L0); ys, xs = np.where(m); L[m] = SK; L[ys - dy, xs] = H

def tilt_brow_inner(L, L0, n):
    """右眉の眉頭(顔の中心側の2列)を n ドット下げる"""
    m = brow(L0); xs = sorted(set(np.where(m)[1])); inner = xs[:2]
    for x in inner:
        ys = np.where(m[:, x])[0]; L[ys, x] = SK; L[ys + n, x] = H

def lid(L, L0, s, n):
    """上まぶたを n ドット下ろす(黒目の白い光は同じだけ下へ)。build_ogura_faces.lid と同じ"""
    e = eye_mask(L0, s); ys, xs = np.where(e)
    box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
    mid = (ys.min() + ys.max()) / 2
    hl = [(y, x, L0[y, x]) for y, x in zip(ys, xs) if L0[y, x] == WH and y < mid and
          sum(L0[y + a, x + b] in (K, EYE) for a in (-1, 0, 1) for b in (-1, 0, 1)) >= 4]
    fd.lower_lid(L, box, n)
    for y, x, v in hl:
        if L[y, x] == K: L[y, x] = L0[y + n, x] if L0[y + n, x] in (K, EYE, bm.IRIS2) else K
    for y, x, v in hl: L[y + n, x] = v

def make(L0, expr):
    L = L0.copy()
    for s in ('L', 'R'):
        if expr in ('warai', 'relax'): closed(L, L0, s, expr)
        elif expr == 'shinken': lid(L, L0, s, LID)
    if expr in ('warai', 'relax'): move_brow(L, L0, 1)
    elif expr == 'shinken': tilt_brow_inner(L, L0, 1)
    return L

def check(plate, L0):
    """立ち姿に重ねて検査(build_ogura_faces.check と同じ基準。美咲はポーズが立ち姿だけ)"""
    probs = []; reg = plate >= 0
    C = L0.copy(); C[reg] = plate[reg]
    dl = qc.new_defects(C, [L0, plate])
    sp = qc.spurs(C) & ~qc.spurs(L0); ho = qc.holes(C) & ~qc.holes(L0)
    bare = qc.bare_fill(C) - qc.bare_fill(L0)
    if dl: probs.append('二重線 %d' % len(dl))
    if sp.any(): probs.append('トゲ %d' % int(sp.sum()))
    if ho.any(): probs.append('穴 %d' % int(ho.sum()))
    if bare > 0: probs.append('輪郭の無い縁 +%d' % bare)
    return probs

if __name__ == '__main__':
    src_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    out_dir = sys.argv[2] if len(sys.argv) > 2 else bh.OUT
    os.makedirs(out_dir, exist_ok=True)
    L0 = fd.load(os.path.join(src_dir, 'misaki_base.png'), PAL)
    bad = 0
    for expr in EXPRS:
        L = make(L0, expr); path = os.path.join(out_dir, 'face_misaki_%s.png' % expr)
        n = fd.save_plate(L0, L, PAL, path)
        probs = check(fd.load(path, PAL), L0)
        print('misaki', expr, '変えたドット', n, '合格' if not probs else '不合格: ' + ' / '.join(probs))
        bad += bool(probs)
    sys.exit(1 if bad else 0)
