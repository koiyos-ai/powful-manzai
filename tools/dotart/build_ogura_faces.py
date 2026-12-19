# -*- coding: utf-8 -*-
"""小倉の表情の顔プレート(2026-12-19 ユーザー指示「小倉の表情を作って」)。
  python3 tools/dotart/build_ogura_faces.py [体の画像のフォルダ] [出力フォルダ]   (どちらも既定は images/px2)
体の画像 ogura_base.png(build_ogura.py)の目と眉をドット単位で描き替え、変わったドットだけを
face_ogura_<表情>.png として書き出す(build_faces_dots.py と同じ紙芝居方式。どのポーズにも同じ座標で重なる)。
小倉の目は黒縁の眼鏡の内側にあり、眼鏡の枠とは肌のドットで離れている。目 = レンズの中で黒目を含むひとかたまり。
- 笑顔(warai)    : 目を ∩ 型に閉じる(主人公のリラックスの閉じた目を上下に返した形)+眉を上げる
- リラックス(relax): 目を ‿ 型に閉じる(主人公のリラックスの閉じた目の形)+眉を上げる
- 真剣(shinken)  : 元の眉の形のまま眉頭を下げる+上まぶたを2ドット下ろして目を細める(黒目の白い光はまぶたと同じだけ下へ)
- 困り(suberi)    : 元の眉の形のまま眉頭を上げ眉尻を下げる(困り眉)+上まぶたを1ドット下ろす
- 驚き(odoroki)  : 眉を3ドット上げる+上まぶたを細くし、黒目を元の形のまま縮めて白目で囲む
閉じた目の弧・眉を上げる量は 枚方(同じく眼鏡)の作り方(build_faces_dots.py)と同じ。
眉を傾けるときは列ごとに上下へずらす(recentre_brow と同じ考え方)が、ずらし量の丸め方を縁がギザギザにならないよう選ぶ(tilt_brow)。
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, build_hero as bh, build_ogura as bo, build_faces_dots as fd

K, H, SK, SKS, WH, WHS, EYE = seg.K, seg.HAIR, seg.SK, seg.SKS, seg.WH, seg.WHS, seg.EYE
PAL = bo.PAL
EXPRS = ('warai', 'relax', 'shinken', 'suberi', 'odoroki')
POSES = ('base', 'upL', 'upR', 'banzai', 'reachL', 'reachR', 'sideL', 'sideR', 'lowL', 'lowR')

# 書き出し画像(192x192)の座標。ogura_base.png で実測
LENS = {'L': (65, 83, 64, 90), 'R': (65, 83, 98, 128)}      # レンズのまわり(y0,y1,x0,x1)。目はこの中のいちばん大きいかたまり
BROW = {'L': (53, 61, 66, 89), 'R': (53, 61, 101, 127)}     # 眉(輪郭色+眉の色)。眉尻の垂れ(60行目)も含む
OUTER = {'L': 68, 'R': 124}; INNER = {'L': 86, 'R': 104}     # 眉尻・眉頭の列

def eye_mask(L0, s):
    y0, y1, x0, x1 = LENS[s]; m = np.zeros(L0.shape, bool)
    m[y0:y1, x0:x1] = np.isin(L0[y0:y1, x0:x1], (K, WH, WHS, EYE))
    c = max(qc._components(m, 1), key=len); out = np.zeros_like(m)
    for p in c: out[p] = True
    return out

def brow_mask(L0, s):
    return fd.brow_mask(L0, BROW[s], (K, H))

def closed(L, L0, arcs, s, kind):
    """目を閉じる: 目を肌にして、主人公の閉じた目の弧を置く(‿ は目の下端から3行上、∩ は目の上下の真ん中)。
    小倉の目は縦に大きく下端がレンズの縁に近いので、‿ を目の下端にそろえると低すぎるため3行上げる"""
    e = eye_mask(L0, s); ys, xs = np.where(e); L[e] = SK
    cx = (xs.min() + xs.max()) / 2
    if kind == 'relax':
        fd.stamp(L, arcs[s], ys.max() - 3, cx)
    else:
        a = fd.flip(arcs[s]); h = -min(dy for dy, dx in a[0]) + 1
        fd.stamp(L, a, int(round((ys.min() + ys.max()) / 2 + (h - 1) / 2)), cx)

def move_brow(L, L0, s, dy):
    m = brow_mask(L0, s); ys, xs = np.where(m); vals = L0[ys, xs]
    L[m] = SK; L[ys - dy, xs] = vals

def lid(L, L0, s, n):
    """上まぶたを n ドット下ろす(黒目の白い光は同じだけ下へ)"""
    e = eye_mask(L0, s); ys, xs = np.where(e)
    box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
    # 黒目の白い光 = 目の上半分にある白(白目は目の下半分)
    mid = (ys.min() + ys.max()) / 2
    hl = [(y, x, L0[y, x]) for y, x in zip(ys, xs) if L0[y, x] == WH and y < mid and
          any(L0[y + a, x + b] == K for a, b in ((-1, 0), (0, -1), (0, 1))) and
          sum(L0[y + a, x + b] in (K, EYE) for a in (-1, 0, 1) for b in (-1, 0, 1)) >= 4]
    fd.lower_lid(L, box, n)
    for y, x, v in hl:
        if L[y, x] == K: L[y, x] = L0[y + n, x] if L0[y + n, x] in (K, EYE) else K
    for y, x, v in hl: L[y + n, x] = v

def eye_parts(L0, s):
    """目のかたまり → (目の範囲, 輪郭, 黒目)。
    目の範囲 = かたまりを行・列ごとに端まで埋めた所。
    輪郭 = 上まぶた(各列の上端から続く黒・太さ3まで)+目尻側の縁の黒(外側から2ドット以内で上まぶたとつながる所)。
    小倉の目は目尻側にだけ縦の輪郭があり、目頭側と下側は白目が直接肌に接している。
    黒目 = 輪郭を除いた黒と瞳の色のいちばん大きいかたまり+その中の白い光(まわりを黒目の色だけに囲まれた白)"""
    e = eye_mask(L0, s); fill = np.zeros_like(e)
    for y in np.where(e.any(1))[0]:
        xs = np.where(e[y])[0]; fill[y, xs.min():xs.max() + 1] = True
    for x in np.where(e.any(0))[0]:
        ys = np.where(fill[:, x])[0]; fill[ys.min():ys.max() + 1, x] = True
    top = np.zeros_like(e)
    for x in np.where(fill.any(0))[0]:
        cy = np.where(fill[:, x])[0]; y = cy.min(); k = 0
        while y + k <= cy.max() and L0[y + k, x] == K and k < 3: top[y + k, x] = True; k += 1
    inner1 = fill & np.roll(fill, 1, 0) & np.roll(fill, -1, 0) & np.roll(fill, 1, 1) & np.roll(fill, -1, 1)
    inner2 = inner1 & np.roll(inner1, 1, 1) & np.roll(inner1, -1, 1)
    xs = np.where(fill.any(0))[0]; cx = (xs.min() + xs.max()) / 2
    cols = np.arange(L0.shape[1])[None, :]
    outer_side = (cols < cx) if s == 'L' else (cols > cx)
    edge = fill & ~inner2 & outer_side & (L0 == K)
    line = top.copy(); todo = list(zip(*np.where(top)))
    while todo:                                                   # 上まぶたから縁の黒をたどる
        y, x = todo.pop()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                q = (y + a, x + b)
                if edge[q] and not line[q]: line[q] = True; todo.append(q)
    dark = np.isin(L0, (K, EYE))
    body = max(qc._components(fill & ~line & dark, 1), key=len); iris = np.zeros_like(e)
    for p in body: iris[p] = True
    for c in qc._components(fill & (L0 == WH), 1):
        if all(iris[y + a, x + b] or (y + a, x + b) in c for y, x in c for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            for p in c: iris[p] = True
    return fill, line, iris

def small_iris(L, L0, s, scale, gap):
    """驚き: 目の輪郭(上まぶたと目尻側の縁)はそのまま、中を白目にして、元の黒目を scale 倍に縮めて置く。
    置く高さは上まぶたの下に gap 行の白目をあけた所(gap=0 なら上まぶたに付ける)。横は目の中の白い所の真ん中。
    黒目の白い光は、縮めた先で黒目の内側(上下左右が黒目)に入るドットだけ残す(縁にかかると黒目が欠けて見えるため)。
    白目の影(元の白目の影の色)は黒目にかからない所だけ残す"""
    fill, line, iris = eye_parts(L0, s)
    ytop = np.where(fill.any(1))[0].min()
    for x in np.where(line.any(0))[0]:                         # 上まぶたを細く(各列の上から LID_KEEP 行だけ残す)。目が大きく開いて見える
        cy = np.where(fill[:, x])[0]; y = cy.min()
        if y > ytop + 2: continue                              # 目尻・目頭の斜めの縁(横向きのまぶたではない)はそのまま
        run = [y + k for k in range(3) if line[y + k, x]]
        for yy in run[LID_KEEP:]: line[yy, x] = False
    room = fill & ~line
    L[room] = np.where(L0[room] == WHS, WHS, WH)
    ys, xs = np.where(iris); cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    h = (ys.max() - ys.min() + 1) * scale
    ry, rx = np.where(room); ex = (rx.min() + rx.max()) / 2
    icol = [x for x in range(int(round(ex - h / 2)), int(round(ex + h / 2)) + 1)]
    lid_bottom = max(np.where(line[:, x])[0].max() for x in icol if line[:, x].any())
    ey = lid_bottom + 1 + gap + (h - 1) / 2
    new = np.zeros_like(fill); val = {}
    for y, x in zip(ry, rx):                                   # 縮めた先の各ドットに元の黒目のドットを当てる
        sy = int(round(cy + (y - ey) / scale)); sx = int(round(cx + (x - ex) / scale))
        if iris[sy, sx]: new[y, x] = True; val[(y, x)] = L0[sy, sx]
    inside = new & np.roll(new, 1, 0) & np.roll(new, -1, 0) & np.roll(new, 1, 1) & np.roll(new, -1, 1)
    for (y, x), v in val.items():
        L[y, x] = v if (v != WH or inside[y, x]) else K

ODOROKI = (0.55, 3)  # 驚きの黒目の大きさ(元の何倍か)と上まぶたとのすき間(行)
LID_KEEP = 2         # 驚きの上まぶたの太さ

def tilt_brow(L, L0, m, x_outer, x_inner, drop, inner_down, keep):
    """眉を傾ける(build_faces_dots.recentre_brow と同じ考え方: 列の中の並びはそのまま、列ごとに上下へずらす)。
    目標のずらし量も recentre_brow と同じ式(外側の端から内側の端へ drop ドット下がる直線・元の弓なりを keep の割合だけ残す)。
    違いは、整数に丸めるときに「眉の上の縁・下の縁が2ドット以上とぶ所」「縁が1ドットだけ凹む・出っ張る所」が
    できるだけ出ないよう、列ごとのずらし量をまとめて選ぶ(動的計画法)こと。小倉の眉は細い弓なりで、
    ただ丸めると縁がギザギザになったため。返り値: 動かしたあとの眉の位置"""
    xs = sorted(set(np.where(m)[1])); cols = {x: [(y, L0[y, x]) for y in np.where(m[:, x])[0]] for x in xs}
    X = np.array(xs, float); C = np.array([(cols[x][0][0] + cols[x][-1][0]) / 2 for x in xs])
    q = np.polyval(np.polyfit(X, C, 2), X); a, b = np.polyfit(X, C, 1); lin = a * X + b
    anchor = a * x_inner + b + inner_down
    tgt = [anchor - drop * (1 - (x - x_outer) / float(x_inner - x_outer)) + keep * (qx - lx) - qx for x, qx, lx in zip(xs, q, lin)]
    t0 = [cols[x][0][0] for x in xs]; b0 = [cols[x][-1][0] for x in xs]
    best = {}
    for i, x in enumerate(xs):
        cands = range(int(np.floor(tgt[i])) - 2, int(np.ceil(tgt[i])) + 3)
        nb = {}
        for s in cands:
            c0 = 4 * (s - tgt[i]) ** 2
            if i == 0:
                nb[(s, 0, 0)] = (c0, [s]); continue
            for (sp, dT, dB), (cp, path) in best.items():
                c = cp + c0
                if abs(s - sp) > 1: continue
                DT = (t0[i] + s) - (t0[i-1] + sp); DB = (b0[i] + s) - (b0[i-1] + sp)
                ndT, ndB = dT, dB
                for D, d in ((DT, dT), (DB, dB)):
                    if abs(D) >= 2: c += 50                       # 縁がとぶ
                    if D != 0 and d != 0 and np.sign(D) != d: c += 10   # 縁の向きが変わる(凹み・出っ張り)
                if DT != 0: ndT = int(np.sign(DT))
                if DB != 0: ndB = int(np.sign(DB))
                k = (s, ndT, ndB)
                if k not in nb or nb[k][0] > c: nb[k] = (c, path + [s])
        best = nb
    cost, path = min(best.values(), key=lambda v: v[0])
    L[m] = SK; out = np.zeros_like(m)
    for x, s in zip(xs, path):
        for y, v in cols[x]: L[y + s, x] = v; out[y + s, x] = True
    return out

def make(L0, arcs, expr):
    L = L0.copy()
    for s in ('L', 'R'):
        if expr in ('warai', 'relax'):
            closed(L, L0, arcs, s, expr); move_brow(L, L0, s, 2)
        elif expr == 'shinken':
            tilt_brow(L, L0, brow_mask(L0, s), OUTER[s], INNER[s], 5, 1, 0.5)
            lid(L, L0, s, 2)
        elif expr == 'suberi':
            tilt_brow(L, L0, brow_mask(L0, s), OUTER[s], INNER[s], -4, -3, 0.3)
            lid(L, L0, s, 1)
        elif expr == 'odoroki':
            move_brow(L, L0, s, 3); small_iris(L, L0, s, ODOROKI[0], ODOROKI[1])
    return L

def check(src_dir, plate, L0):
    """全ポーズに重ねて検査(build_faces.check・verify_combos.py と同じ基準): 顔の前に腕などがある所へ重ならないか /
    重ねた結果に二重線・トゲ・穴・輪郭の無い縁が生まれないか。立ち姿では表情の顔そのものを、
    ほかのポーズでは「立ち姿+この表情」に無いもの(腕との組み合わせで生まれたもの)を調べる"""
    probs = []; reg = plate >= 0
    F = L0.copy(); F[reg] = plate[reg]                          # 立ち姿+この表情(表情の顔そのものは正規の形)
    for p in POSES:
        B = fd.load(os.path.join(src_dir, 'ogura_%s.png' % p), PAL)
        over = reg & (B != L0)
        if over.any(): probs.append('%s: 腕などと%dドット重なる' % (p, int(over.sum())))
        C = B.copy(); C[reg] = plate[reg]
        dl = qc.new_defects(C, [B, plate] + ([F] if p != 'base' else []))   # プレートそのものの細い帯(眉の帯など)は正規の形(build_faces.check と同じ)
        sp = qc.spurs(C) & ~qc.spurs(L0); ho = qc.holes(C) & ~qc.holes(L0)
        if p != 'base': sp &= ~qc.spurs(F); ho &= ~qc.holes(F)
        bare = qc.bare_fill(C) - qc.bare_fill(L0)
        if dl: probs.append('%s: 二重線 %d' % (p, len(dl)))
        if sp.any(): probs.append('%s: トゲ %d' % (p, int(sp.sum())))
        if ho.any(): probs.append('%s: 穴 %d' % (p, int(ho.sum())))
        if bare > 0: probs.append('%s: 輪郭の無い縁 +%d' % (p, bare))
    return probs

if __name__ == '__main__':
    src_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    out_dir = sys.argv[2] if len(sys.argv) > 2 else bh.OUT
    os.makedirs(out_dir, exist_ok=True)
    arcs = fd.hero_closed_eyes(bh.OUT)
    L0 = fd.load(os.path.join(src_dir, 'ogura_base.png'), PAL)
    bad = 0
    for expr in EXPRS:
        L = make(L0, arcs, expr); path = os.path.join(out_dir, 'face_ogura_%s.png' % expr)
        n = fd.save_plate(L0, L, PAL, path)
        probs = check(src_dir, fd.load(path, PAL), L0)
        print('ogura', expr, '変えたドット', n, '合格' if not probs else '不合格: ' + ' / '.join(probs))
        bad += bool(probs)
    sys.exit(1 if bad else 0)
