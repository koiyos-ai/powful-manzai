# -*- coding: utf-8 -*-
"""枚方・竹田の表情の顔プレート(笑顔 warai・真剣 shinken)。2026-12-17 試作(ユーザー指示「二人とも笑顔と真剣を作ってみて」)
  python3 tools/dotart/build_faces_rival.py [体の画像のフォルダ] [出力フォルダ]   (どちらも既定は images/px2)
体の画像(<キャラ>_base.png。build_hirakata.py / build_takeda.py の出力)の目と眉をドット単位で描き替え、
変わったドットだけを顔プレート face_<キャラ>_<表情>.png として書き出す(ART_RULES §2 の紙芝居方式。どのポーズにも同じ座標で重なる)。
- 笑顔: 目を閉じた弧(主人公の笑顔の目の形をそのまま写す=主人公・矢田と形をそろえる)+眉を上げる
- 真剣: 眉の内側を下げる(主人公の真剣と同じ「への字」)+上まぶたを下ろして目を細める
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, build_hero as bh, build_hirakata as bk, build_takeda as bt

K, H, HH, SK, WH, WHS, EYE = seg.K, seg.HAIR, seg.HAIRHI, seg.SK, seg.WH, seg.WHS, seg.EYE

def load(path, pal):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(int)
    P = np.array(pal); L = np.full(a.shape[:2], -1); op = a[..., 3] > 0
    d = ((a[..., None, :3] - P[None, None]) ** 2).sum(3); L[op] = d.argmin(2)[op]
    return L

def save_plate(L0, L1, pal, path):
    """変わったドットだけ不透明にした 192x192 の画像"""
    out = np.zeros(L0.shape + (4,), np.uint8); ch = L1 != L0
    for y, x in zip(*np.where(ch)):
        if L1[y, x] >= 0: out[y, x, :3] = pal[L1[y, x]]; out[y, x, 3] = 255
    Image.fromarray(out, 'RGBA').save(path)
    return int(ch.sum())

def hero_closed_eyes():
    """主人公の笑顔プレートから、閉じた目の弧(輪郭色のドット)を左右別に取り出す。返り値: 左右それぞれ (下端からの行・左端からの列の並び, 幅)"""
    p = np.asarray(Image.open(os.path.join(bh.OUT, 'face_hero_warai.png')).convert('RGBA')).astype(int)
    dark = (p[..., 3] > 0) & (p[..., :3].sum(2) < 150)
    dark[:72] = False; dark[82:] = False                      # 目の高さだけ(眉は除く)
    res = {}
    for side, xr in (('L', range(0, 96)), ('R', range(96, 192))):
        m = np.zeros_like(dark); m[:, list(xr)] = dark[:, list(xr)]
        ys, xs = np.where(m); by = ys.max(); x0 = xs.min(); w = xs.max() - x0 + 1
        res[side] = ([(y - by, x - x0) for y, x in zip(ys, xs)], w)   # 下端からの行・左端からの列(整数)と幅
    return res

def erase(L, box, labels, to=SK):
    y0, y1, x0, x1 = box; sub = L[y0:y1, x0:x1]
    sub[np.isin(sub, labels)] = to

def stamp(L, arc, bottom, cx):
    pts, w = arc; left = int(round(cx - (w - 1) / 2))
    for dy, dx in pts:
        L[int(bottom + dy), left + dx] = K

def shift_up(L, box, labels, n, fill=SK):
    """box 内の labels のドットを n ドット上へ(空いた所は肌)"""
    y0, y1, x0, x1 = box; m = np.zeros(L.shape, bool); m[y0:y1, x0:x1] = np.isin(L[y0:y1, x0:x1], labels)
    vals = L[m]; ys, xs = np.where(m); L[m] = fill; L[ys - n, xs] = vals

def draw_brow(L, x_outer, x_inner, top_outer, drop, thick=4):
    """斜めの眉を描く(外側の端の上端 top_outer から、内側の端で drop ドット下がる)。上下の縁と両端は輪郭色、中は髪の色"""
    step = 1 if x_inner > x_outer else -1
    for x in range(x_outer, x_inner + step, step):
        t = (x - x_outer) / float(x_inner - x_outer); top = top_outer + int(round(drop * t))
        for r in range(thick):
            edge = r in (0, thick - 1) or x in (x_outer, x_inner)
            L[top + r, x] = K if edge else H

def lower_lid(L, box, n):
    """上まぶたを n ドット下ろす: 目の各列で、まぶた(輪郭色)のすぐ下の n ドットを輪郭色に"""
    y0, y1, x0, x1 = box
    for x in range(x0, x1):
        col = L[y0:y1, x]; ks = np.where(col == K)[0]
        if len(ks) == 0: continue
        top = ks[0]
        k = top
        while k + 1 < len(col) and col[k + 1] == K: k += 1        # まぶたの線の下端
        for i in range(1, n + 1):
            if k + i < len(col) and col[k + i] in (WH, WHS, EYE, K, H): col[k + i] = K

# --- 各キャラの目と眉の位置(書き出し画像 192x192 の座標。build_hirakata / build_takeda の出力に合わせて実測)
CH = {
    'takeda': dict(pal=bt.PAL, body='takeda_base.png',
                   eyes={'L': (57, 69, 67, 90), 'R': (57, 69, 102, 127)},          # (y0,y1,x0,x1)
                   brows={'L': (46, 56, 66, 91), 'R': (46, 56, 101, 125)},
                   inner={'L': 88, 'R': 104}, outer={'L': 68, 'R': 124},
                   serious=dict(erase={'L': (46, 56, 66, 91), 'R': (46, 56, 101, 125)}, top=47, drop=6, lid=2)),
    'hirakata': dict(pal=bk.PAL, body='hirakata_base.png',
                     eyes={'L': (62, 74, 71, 91), 'R': (62, 74, 103, 123)},
                     brows={'L': (52, 59, 72, 91), 'R': (52, 59, 101, 122)},
                     inner={'L': 89, 'R': 104}, outer={'L': 73, 'R': 120},
                     serious=dict(erase={'L': (51, 60, 74, 92), 'R': (51, 60, 101, 120)}, top=51, drop=7, lid=2)),
}
EYE_LABELS = (K, WH, WHS, EYE, H)

def eye_geom(L, box):
    y0, y1, x0, x1 = box; ys, xs = np.where(np.isin(L[y0:y1, x0:x1], (K, WH, WHS, EYE)))
    return y0 + ys.max(), x0 + (xs.min() + xs.max()) / 2

def make(src_dir, name, d, expr, arcs):
    L0 = load(os.path.join(src_dir, d['body']), d['pal']); L = L0.copy()
    if expr == 'warai':
        for s in ('L', 'R'):
            by, cx = eye_geom(L0, d['eyes'][s])
            erase(L, d['eyes'][s], EYE_LABELS)
            stamp(L, arcs[s], by, cx)
            shift_up(L, d['brows'][s], (K, H, HH), 2)
    else:
        sr = d['serious']
        for s in ('L', 'R'):
            erase(L, sr['erase'][s], (K, H, HH))
            draw_brow(L, d['outer'][s], d['inner'][s], sr['top'], sr['drop'])
            lower_lid(L, d['eyes'][s], sr['lid'])
    if name == 'hirakata':                                        # 眼鏡の枠は目と眉の手前
        g = L0 == bk.GL; L[g] = bk.GL
    return L0, L

if __name__ == '__main__':
    src_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    out_dir = sys.argv[2] if len(sys.argv) > 2 else bh.OUT
    os.makedirs(out_dir, exist_ok=True)
    arcs = hero_closed_eyes()
    for name, d in CH.items():
        for expr in ('warai', 'shinken'):
            L0, L = make(src_dir, name, d, expr, arcs)
            n = save_plate(L0, L, d['pal'], os.path.join(out_dir, 'face_%s_%s.png' % (name, expr)))
            print(name, expr, '変えたドット', n)
