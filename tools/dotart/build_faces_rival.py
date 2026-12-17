# -*- coding: utf-8 -*-
"""枚方・竹田の表情の顔プレート(笑顔 warai・真剣 shinken)。2026-12-17 試作(ユーザー指示「二人とも笑顔と真剣を作ってみて」)
  python3 tools/dotart/build_faces_rival.py [体の画像のフォルダ] [出力フォルダ]   (どちらも既定は images/px2)
体の画像(<キャラ>_base.png。build_hirakata.py / build_takeda.py の出力)の目と眉をドット単位で描き替え、
変わったドットだけを顔プレート face_<キャラ>_<表情>.png として書き出す(ART_RULES §2 の紙芝居方式。どのポーズにも同じ座標で重なる)。
- 笑顔(warai): 目を閉じた弧 ‿(主人公の笑顔の目の形をそのまま写す=主人公・矢田と形をそろえる)+眉を上げる
- 笑顔の別案(warai_arch): 同じ弧を上下に返した ∩ 型の目。2026-12-17 ユーザー指示「笑顔は∩型の目も試してみて」。どちらを使うかは未決
- 真剣(shinken): 眉の内側を下げる(主人公の真剣と同じ「への字」)+上まぶたを下ろして目を細める。黒目の白い光は消さずにまぶたと同じだけ下へずらす
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, build_hero as bh, build_hirakata as bk, build_takeda as bt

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

def flip(arc):
    """弧を上下に返す(‿ → ∩)"""
    pts, w = arc; h = -min(dy for dy, dx in pts)
    return [(-h - dy, dx) for dy, dx in pts], w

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

LID_MAX = 3      # まぶたの線の太さの上限(黒目とつながって下まで黒い列で、目の下側まで塗らないため)

def lower_lid(L, box, n):
    """上まぶたを n ドット下ろす: 目の各列で、まぶた(輪郭色)のすぐ下の n ドットを輪郭色に。
    塗るのは目の内側だけ(同じ行の左右に目のドットがある所。目尻のまつ毛や目の外の肌は塗らない)、
    かつ目の上端から LID_MAX+n 行まで(目頭・目尻の斜めの輪郭の下にある白目は塗らない)"""
    y0, y1, x0, x1 = box; L0 = L.copy()
    eye = np.isin(L0, (K, WH, WHS, EYE))
    ytop = y0 + np.where(eye[y0:y1, x0:x1].any(1))[0][0]
    for x in range(x0, x1):
        col = L0[y0:y1, x]; ks = np.where(col == K)[0]
        if len(ks) == 0: continue
        top = ks[0]; k = top
        while k + 1 < len(col) and col[k + 1] == K and k + 1 - top < LID_MAX: k += 1   # まぶたの線の下端
        for i in range(1, n + 1):
            y = y0 + k + i
            if y >= min(y1, ytop + LID_MAX + n) or L0[y, x] not in (WH, WHS, EYE, K, H, SK): continue
            if eye[y, x0:x].any() and eye[y, x + 1:x1].any(): L[y, x] = K

# --- 各キャラの目と眉の位置(書き出し画像 192x192 の座標。build_hirakata / build_takeda の出力に合わせて実測)
CH = {
    'takeda': dict(pal=bt.PAL, body='takeda_base.png',
                   eyes={'L': (57, 69, 67, 90), 'R': (57, 69, 102, 127)},          # (y0,y1,x0,x1)
                   brows={'L': (46, 56, 66, 91), 'R': (46, 56, 101, 125)},
                   inner={'L': 88, 'R': 104}, outer={'L': 68, 'R': 124},
                   serious=dict(erase={'L': (46, 56, 66, 91), 'R': (46, 56, 101, 125)}, top=47, drop=6, lid=2,
                                catch={'L': (60, 63, 77, 79)})),                     # 黒目の白い光(右目は元の絵に無い)
    'hirakata': dict(pal=bk.PAL, body='hirakata_base.png',
                     eyes={'L': (62, 74, 71, 91), 'R': (62, 74, 103, 123)},
                     brows={'L': (52, 59, 72, 91), 'R': (52, 59, 101, 122)},
                     inner={'L': 89, 'R': 104}, outer={'L': 73, 'R': 120},
                     serious=dict(erase={'L': (51, 60, 74, 92), 'R': (51, 60, 101, 120)}, top=51, drop=7, lid=2,
                                  catch={'L': (66, 68, 79, 80), 'R': (66, 69, 109, 110)})),
}
EYE_LABELS = (K, WH, WHS, EYE, H)

def eye_geom(L, box):
    """目の 上端・下端・横の中心"""
    y0, y1, x0, x1 = box; ys, xs = np.where(np.isin(L[y0:y1, x0:x1], (K, WH, WHS, EYE)))
    return y0 + ys.min(), y0 + ys.max(), x0 + (xs.min() + xs.max()) / 2

def make(src_dir, name, d, expr, arcs):
    L0 = load(os.path.join(src_dir, d['body']), d['pal']); L = L0.copy()
    if expr in ('warai', 'warai_arch'):
        for s in ('L', 'R'):
            ty, by, cx = eye_geom(L0, d['eyes'][s])
            erase(L, d['eyes'][s], EYE_LABELS)
            if expr == 'warai':
                stamp(L, arcs[s], by, cx)                                     # ‿ は目の下端にそろえる
            else:
                a = flip(arcs[s]); h = -min(dy for dy, dx in a[0]) + 1
                stamp(L, a, int(round((ty + by) / 2 + (h - 1) / 2)), cx)      # ∩ は目の上下の真ん中にそろえる
            shift_up(L, d['brows'][s], (K, H, HH), 2)
    else:
        sr = d['serious']
        for s in ('L', 'R'):
            erase(L, sr['erase'][s], (K, H, HH))
            draw_brow(L, d['outer'][s], d['inner'][s], sr['top'], sr['drop'])
            hl = []
            if s in sr.get('catch', {}):
                y0, y1, x0, x1 = sr['catch'][s]
                hl = [(y, x, L0[y, x]) for y in range(y0, y1) for x in range(x0, x1) if L0[y, x] in (WH, WHS)]
            lower_lid(L, d['eyes'][s], sr['lid'])
            for y, x, v in hl: L[y + sr['lid'], x] = v                      # 白い光はまぶたと同じだけ下へ
    if name == 'hirakata':                                        # 眼鏡の枠は目と眉の手前
        g = L0 == bk.GL
        if expr != 'shinken':                                     # 目を閉じる表情では、目の箱の中の小さな灰色(下まつ毛)は目と一緒に消す
            for pts in qc._components(g, 1):
                if len(pts) <= 4 and any(all(y0 <= y < y1 and x0 <= x < x1 for y, x in pts) for y0, y1, x0, x1 in d['eyes'].values()):
                    for y, x in pts: g[y, x] = False; L[y, x] = SK
        L[g] = bk.GL
    return L0, L

if __name__ == '__main__':
    src_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    out_dir = sys.argv[2] if len(sys.argv) > 2 else bh.OUT
    os.makedirs(out_dir, exist_ok=True)
    arcs = hero_closed_eyes()
    for name, d in CH.items():
        for expr in ('warai', 'warai_arch', 'shinken'):
            L0, L = make(src_dir, name, d, expr, arcs)
            n = save_plate(L0, L, d['pal'], os.path.join(out_dir, 'face_%s_%s.png' % (name, expr)))
            print(name, expr, '変えたドット', n)
