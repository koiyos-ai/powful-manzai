# -*- coding: utf-8 -*-
"""新しい表情を作る3つの方式の試作(2026-12)。
  ① mix  : 承認済みの目と眉を組み合わせる(新しく描かない)
  ② gen  : 新しい目パーツを生成AIで作り、build_faces と同じ手順でドット化する(fal.ai。接続とキーが要る)
  ③ draw : ドットを手で置いた格子(GRIDS)で描く。数式の図形は使わない(PXFEEDBACK R-07)
"""
import numpy as np
import seg, layers, qc
from seg import K, SK, SKS, CHEEK, WH, WHS, EYE

def split_features(lab, inner):
    """顔の中の目・眉を、眉(上)と目(下)に分ける。眉と目の間に肌の隙間がある列で境目を測り、
    つながっている列(目頭側)はその境目の直線を延長して分ける"""
    feat = inner & ~np.isin(lab, (SK, SKS, CHEEK))
    brow = np.zeros_like(feat); eye = np.zeros_like(feat)
    comps = qc._components(feat, 100)
    cores = [any(lab[p] in (WH, WHS, EYE) for p in c) for c in comps]
    eye_top = min((min(p[0] for p in c) for c, k in zip(comps, cores) if k), default=None)
    for c, k in zip(comps, cores):
        m = np.zeros_like(feat)
        for p in c: m[p] = True
        if not k:                                   # 目とつながっていない成分: 目より上なら眉(スベリの困り眉など)
            if eye_top is not None and np.mean([p[0] for p in c]) < eye_top: brow |= m
            continue
        core = m & np.isin(lab, (WH, WHS, EYE))
        sx, sy = [], []
        for x in np.unique(np.where(m)[1]):
            ys = np.where(m[:, x])[0]
            gaps = np.where(np.diff(ys) > 1)[0]
            if len(gaps): g = gaps[0]; sx.append(x); sy.append((ys[g] + ys[g+1]) / 2)
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        if len(sx) >= 3: a, b = np.polyfit(sx, sy, 1); split = a * xx + b
        else: split = np.full(m.shape, np.where(core)[0].min() - 2.5)
        brow |= m & (yy < split); eye |= m & (yy >= split)
    return brow, eye

def compose(base, inner, brows=None, eyes=None, extra=None):
    """通常の顔(base)の目・眉を消し、指定の眉・目を置く。brows/eyes = (ラベル図, マスク)。extra = [(ラベル図, マスク)]"""
    bb, be = split_features(base, inner)
    out = base.copy()
    for src, keep in ((brows, bb), (eyes, be)):
        if src is None: continue
        out[keep] = SK                                         # 通常の眉(目)を消して肌に
    for src in (brows, eyes):
        if src is None: continue
        lab, m = src; out[m] = lab[m]
    for lab, m in (extra or []): out[m] = lab[m]
    # 眉とまぶたが1〜2ドットの肌を挟んで並ぶ所は、線でつないで1本にする(原画では眉とまぶたが接している)
    changed = out != base
    for _ in range(2):
        # 基準は通常の顔と「流用した部分だけ」。流用元の顔全体を入れると、そこにある似た形を理由に見逃す
        dl = qc.new_defects(out, [base] + [np.where(s_[1], s_[0], -1) for s_ in (brows, eyes) if s_ is not None])
        if not dl: break
        for pts in dl:
            for p in pts:
                if out[p] in (SK, SKS) and changed[p] | layers.nb4(changed)[p]: out[p] = K
    return out

def grid_to_labels(rows, legend, origin, shape):
    """手で置いた格子を、指定位置にラベル図として置く。'.' は置かない"""
    lab = np.full(shape, -1); m = np.zeros(shape, bool)
    x0, y0 = origin
    for dy, r in enumerate(rows):
        for dx, ch in enumerate(r):
            if ch == '.': continue
            lab[y0+dy, x0+dx] = legend[ch]; m[y0+dy, x0+dx] = True
    return lab, m

# ③ 手で描いた格子。K=輪郭 / t=涙(白目の影色) / h=涙の光(白)
# 悔しい: ぎゅっとつぶった目(画面左の目は「>」、右の目は「<」)。目尻から涙が流れる
GRIDS = {
    'eyeL': [   # 画面左の目 「>」  22x11
        "KK....................",
        "KKKK..................",
        ".KKKKKK...............",
        "...KKKKKKK............",
        "......KKKKKKK.........",
        ".........KKKKKKKK.....",
        "......KKKKKKK.........",
        "...KKKKKKK............",
        ".KKKKKK...............",
        "KKKK..................",
        "KK....................",
    ],
    'tearL': [  # 目尻(外側の端)から頬へ流れる涙  5x10
        ".KKK.",
        "KhttK",
        "KhttK",
        "KhttK",
        "KhttK",
        "KhttK",
        "KhttK",
        "KhtttK",
        ".KhtK",
        "..KK.",
    ],
}
LEGEND = {'K': K, 't': WHS, 'h': WH}

def mirror_rows(rows):
    return [r[::-1] for r in rows]

def to_plate(face, base, inner):
    """顔プレートにする。build_faces と同じく、変わった所の周り2ドットの肌まで含める
    (縁が体の顔と一致するので、重ねたときの位置ずれを検査で見分けられる)"""
    region = layers.nb4(layers.nb4(face != base)) & inner
    return np.where(region, face, -1)
