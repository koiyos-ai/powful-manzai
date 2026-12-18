# -*- coding: utf-8 -*-
"""ドット単位で描き替える顔プレート。2026-12-17〜18 試作(ユーザー指示「二人とも笑顔と真剣を作ってみて」ほか)
  python3 tools/dotart/build_faces_dots.py [体の画像のフォルダ] [出力フォルダ]   (どちらも既定は images/px2)
体の画像(<キャラ>_base.png)の目と眉をドット単位で描き替え、変わったドットだけを顔プレート face_<キャラ>_<表情>.png
として書き出す(ART_RULES §2 の紙芝居方式。どのポーズにも同じ座標で重なる)。
枚方・竹田(build_hirakata.py / build_takeda.py の体):
- 笑顔(warai): 目を閉じた弧 ‿(主人公の笑顔の目の形をそのまま写す)+眉を上げる
- 笑顔(warai_arch): 同じ弧を上下に返した ∩ 型の目+眉を上げる
- 真剣(shinken): 眉の内側を下げる(主人公の真剣と同じ「への字」)+上まぶたを下ろして目を細める+眉間の皺。
  黒目の白い光は消さずにまぶたと同じだけ下へずらす
主人公・矢田(build_faces.py の笑顔プレートから):
- 笑顔(warai_arch): 今の笑顔(‿)の閉じた目を、その場で上下に返して ∩ 型にする。眉などほかの所は今の笑顔のまま
笑顔は ‿ と ∩ の両方を使う方向(2026-12-18 ユーザー「両方採用する方向で」)。どの場面でどちらを出すかは未決。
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

def tail_to_rim(L, L0, box, rows, rim):
    """眉の箱のすぐ下 rows 行で、眉とつながっている輪郭色のドット(眉頭が眼鏡の縁に重なっていた所)を縁の色にする。
    眉を上げたあと、ここが黒いまま残ると眉が切れて見えるため(2026-12-18 ユーザー指摘「枚方の笑顔で眉毛が切れている」)"""
    y0, y1, x0, x1 = box
    cand = np.zeros(L.shape, bool); cand[y1:y1 + rows, x0:x1] = L0[y1:y1 + rows, x0:x1] == K
    seen = np.zeros_like(cand); todo = [(y1 - 1, x) for x in range(x0, x1) if L0[y1 - 1, x] == K]
    while todo:
        y, x = todo.pop()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if cand[y + a, x + b] and not seen[y + a, x + b]: seen[y + a, x + b] = True; todo.append((y + a, x + b))
    L[seen] = rim

def draw_brow(L, x_outer, x_inner, top_outer, drop, thick=4):
    """斜めの眉を描く(外側の端の上端 top_outer から、内側の端で drop ドット下がる)。上下の縁と両端は輪郭色、中は髪の色"""
    step = 1 if x_inner > x_outer else -1
    for x in range(x_outer, x_inner + step, step):
        t = (x - x_outer) / float(x_inner - x_outer); top = top_outer + int(round(drop * t))
        for r in range(thick):
            edge = r in (0, thick - 1) or x in (x_outer, x_inner)
            L[top + r, x] = K if edge else H

def furrow(L, x_inner, top, bottom, inward, crease):
    """眉間の皺(主人公の真剣の眉頭と同じ作り。2026-12-18 ユーザー指示「主人公の真剣顔を参考に眉間の皺を入れる」):
    眉頭の上の角を肌の影に、眉頭の下へ輪郭色の曲がり2ドット+その外側に肌の影。inward は眉頭から顔の中心へ向かう向き(+1/-1)。
    crease>0 なら、眉頭の内側に肌の影の縦線を crease ドット足す(眉頭が眼鏡の縁に重なって曲がりが見えにくい枚方用)"""
    L[top, x_inner] = seg.SKS
    for r in (1, 2):
        L[bottom + r, x_inner - inward] = K; L[bottom + r, x_inner - 2 * inward] = seg.SKS
    for r in range(crease):
        L[bottom - 1 - r, x_inner + 3 * inward] = seg.SKS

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
                                catch={'L': (60, 63, 77, 79), 'R': (61, 64, 108, 110)}, crease=0)),   # 黒目の白い光(右目の光は build_takeda が足す)
    'hirakata': dict(pal=bk.PAL, body='hirakata_base.png',
                     eyes={'L': (62, 74, 71, 91), 'R': (62, 74, 103, 123)},
                     brows={'L': (52, 59, 72, 91), 'R': (52, 59, 101, 122)}, brow_tail=2,
                     inner={'L': 89, 'R': 104}, outer={'L': 73, 'R': 120},
                     serious=dict(erase={'L': (51, 60, 74, 92), 'R': (51, 60, 101, 120)}, top=51, drop=7, lid=2,
                                  catch={'L': (66, 68, 79, 80), 'R': (66, 69, 109, 110)}, crease=3)),
}
# 主人公・矢田: 笑顔プレートの閉じた目がある行と列(書き出し画像の座標。顔の輪郭は含まない)
HY = {'hero': dict(pal=seg.PAL['hero'], rows=(72, 82), cols=(62, 130)),
      'yada': dict(pal=seg.PAL['yada'], rows=(70, 80), cols=(62, 130))}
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
            if d.get('brow_tail'): tail_to_rim(L, L0, d['brows'][s], d['brow_tail'], bk.GL)
    else:
        sr = d['serious']
        for s in ('L', 'R'):
            erase(L, sr['erase'][s], (K, H, HH))
            draw_brow(L, d['outer'][s], d['inner'][s], sr['top'], sr['drop'])
            bottom = sr['top'] + sr['drop'] + 3                         # 眉頭の下端(draw_brow の太さ4)
            furrow(L, d['inner'][s], bottom - 3, bottom, 1 if s == 'L' else -1, sr['crease'])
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

def arch_from_warai(src_dir, name, d):
    """主人公・矢田: 今の笑顔(体+笑顔プレート)の閉じた目 ‿ を、左右それぞれその場で上下に返して ∩ にする"""
    L0 = load(os.path.join(src_dir, '%s_base.png' % name), d['pal']); L = L0.copy()
    P = load(os.path.join(src_dir, 'face_%s_warai.png' % name), d['pal']); L[P >= 0] = P[P >= 0]
    (y0, y1), (x0, x1) = d['rows'], d['cols']
    for xa, xb in ((x0, 96), (96, x1)):
        m = np.zeros(L.shape, bool); m[y0:y1, xa:xb] = L[y0:y1, xa:xb] == K
        ys, xs = np.where(m); L[m] = SK; L[ys.min() + ys.max() - ys, xs] = K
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
    for name, d in HY.items():
        L0, L = arch_from_warai(src_dir, name, d)
        n = save_plate(L0, L, d['pal'], os.path.join(out_dir, 'face_%s_warai_arch.png' % name))
        print(name, 'warai_arch', '変えたドット', n)
