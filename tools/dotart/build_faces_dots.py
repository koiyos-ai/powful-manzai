# -*- coding: utf-8 -*-
"""ドット単位で描き替える顔プレート。2026-12-17〜18 試作(ユーザー指示「二人とも笑顔と真剣を作ってみて」ほか)
  python3 tools/dotart/build_faces_dots.py [体の画像のフォルダ] [出力フォルダ]   (どちらも既定は images/px2)
体の画像(<キャラ>_base.png)の目と眉をドット単位で描き替え、変わったドットだけを顔プレート face_<キャラ>_<表情>.png
として書き出す(ART_RULES §2 の紙芝居方式。どのポーズにも同じ座標で重なる)。
枚方・竹田(build_hirakata.py / build_takeda.py の体):
- リラックス(relax): 目を閉じた弧 ‿(主人公のリラックスの目の形をそのまま写す)+眉を上げる
- 笑顔(warai): 同じ弧を上下に返した ∩ 型の目+眉を上げる
- 真剣(shinken): 元の眉の形のまま眉頭を下げる+上まぶたを下ろして目を細める+眉間の皺。
  黒目の白い光は消さずにまぶたと同じだけ下へずらす
主人公・矢田(build_faces.py のリラックスのプレートから):
- 笑顔(warai): リラックス(‿)の閉じた目を、その場で上下に返して ∩ 型にする。眉などほかの所はリラックスのまま
矢田:
- 真剣(shinken): 元の眉を上下に返して眉頭を下げる(目は通常のまま)+眉間の皺。build_newexpr.py の真剣(ツッコミの眉を重ねたもの)の作り直し
真剣の眉は、ただの直線ではなく元の眉の形から作る(2026-12-18 ユーザー指示「元の眉毛を参考に形を作って」):
- 列ごとに並べ直す(竹田・枚方): 眉の各列の縦の並び(縁取り・中の色・太さ)をそのまま、列の中心が「眉頭が下がった線」に乗るよう上下に動かす。
  元の山なりは keep の割合だけ残す
- 上下に返す(矢田): 眉の形をそのまま上下に返す。矢田の眉は眉頭が高く眉尻が低い斜めの帯なので、返すと眉頭の太い所が下がる
新橋(build_shinbashi.py の体):
- 笑顔(warai): ‿ 型の閉じた目(2026-12-18 ユーザー指示「新橋の笑顔も作成。新橋はＵ型で」)+眉頭を上げて眉をやわらげる+眉間の皺を消す。
  新橋の眉尻は目頭と斜めに接しているので、目は「白目と上下左右でつながる所」として眉と分ける
竹田:
- いけず(ikezu。京言葉モードの不敵な笑み): 黒目の白い光を消して真っ黒に+顔の上半分(目のすぐ下まで)に影をかける。
  2026-12-18 ユーザー指示「黒目のハイライトをなしに真っ黒に。顔の上半分を影がかかったように色を変え、不敵な笑みを演出する」
笑顔は ∩ 型を「笑顔(warai)」、‿ 型を「リラックス(relax)」とする(2026-12-18 ユーザー指示
「主人公らの笑顔も凸型にして、今のＵ型は(リラックス)という表情にし、適宜使用して」)。4人とも同じ。
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, build_hero as bh, build_hirakata as bk, build_takeda as bt, build_shinbashi as bs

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

def hero_closed_eyes(src_dir):
    """主人公のリラックスのプレートから、閉じた目の弧(輪郭色のドット)を左右別に取り出す。返り値: 左右それぞれ (下端からの行・左端からの列の並び, 幅)"""
    p = np.asarray(Image.open(os.path.join(src_dir, 'face_hero_relax.png')).convert('RGBA')).astype(int)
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

def brow_mask(L0, box, labels):
    y0, y1, x0, x1 = box; m = np.zeros(L0.shape, bool); m[y0:y1, x0:x1] = np.isin(L0[y0:y1, x0:x1], labels)
    return m

def recentre_brow(L, L0, m, x_outer, x_inner, drop, inner_down, keep):
    """眉の各列を上下に動かして、眉頭が下がった形にする。列の中の並び(縁取り・中の色・太さ)はそのまま。
    動かす量は、元の眉の中心線をなめらかな弓なり(2次式)で近似し、それを「外側の端から内側の端へ drop ドット下がる直線」
    (元の眉頭の位置から inner_down ドット下)に移す量。元の弓なりは keep の割合だけ残す。
    なめらかな式で動かすので、眉の上下の縁の細かい凹凸は隣の列とずれない。返り値: 動かしたあとの眉の位置"""
    xs = sorted(set(np.where(m)[1])); cols = {x: [(y, L0[y, x]) for y in np.where(m[:, x])[0]] for x in xs}
    X = np.array(xs, float); C = np.array([(cols[x][0][0] + cols[x][-1][0]) / 2 for x in xs])
    q = np.polyval(np.polyfit(X, C, 2), X); a, b = np.polyfit(X, C, 1); lin = a * X + b
    anchor = a * x_inner + b + inner_down
    L[m] = SK; out = np.zeros_like(m)
    for x, qx, lx in zip(xs, q, lin):
        t = (x - x_outer) / float(x_inner - x_outer)
        sft = int(np.floor(anchor - drop * (1 - t) + keep * (qx - lx) - qx + 0.5))
        for y, v in cols[x]: L[y + sft, x] = v; out[y + sft, x] = True
    return out

def flip_brow(L, L0, m, dy):
    """眉の形を上下に返し(外接する箱の中で)、dy ドット動かす。返り値: 動かしたあとの眉の位置"""
    ys, xs = np.where(m); vals = L0[ys, xs]; ny = ys.min() + ys.max() - ys + dy
    L[m] = SK; L[ny, xs] = vals; out = np.zeros_like(m); out[ny, xs] = True
    return out

def furrow(L, brow, inward, crease):
    """眉間の皺(主人公の真剣の眉頭と同じ作り。2026-12-18 ユーザー指示「主人公の真剣顔を参考に眉間の皺を入れる」):
    眉頭の上の角を肌の影に、眉頭の下へ輪郭色の曲がり2ドット+その外側に肌の影。inward は眉頭から顔の中心へ向かう向き(+1/-1)。
    crease>0 なら、眉頭の内側に肌の影の縦線を crease ドット足す(眉頭が眼鏡の縁に重なって曲がりが見えにくい枚方用)。
    眉頭 = 眉のいちばん内側の列(brow は眉の位置)"""
    xs = np.where(brow.any(0))[0]; xi = xs.max() if inward > 0 else xs.min()
    col = np.where(brow[:, xi])[0]
    bottom = max(np.where(brow[:, x])[0].max() for x in (xi, xi - inward))   # 眉頭の2列の下端(とがった眉頭でも曲がりが眉の下に出るように)
    if len(col) >= 3: L[col.min(), xi] = seg.SKS                                # 眉頭の上の角(太い眉頭だけ)
    for r in (1, 2):
        L[bottom + r, xi - inward] = K
        if L[bottom + r, xi - 2 * inward] == SK: L[bottom + r, xi - 2 * inward] = seg.SKS
    for r in range(crease):
        L[bottom - 1 - r, xi + 3 * inward] = seg.SKS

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

# 竹田のいけずの影の色(肌・肌の影・頬の赤み に影がかかった色。紫寄りに暗くする)。竹田の色の並びの後ろに足す
TK_SHADE = [(150, 112, 124), (116, 82, 100), (160, 92, 108)]
TK_PAL = list(bt.PAL) + TK_SHADE

# --- 各キャラの目と眉の位置(書き出し画像 192x192 の座標。build_hirakata / build_takeda の出力に合わせて実測)
CH = {
    'takeda': dict(pal=TK_PAL, down=bt.HEAD_DOWN, body='takeda_base.png', exprs=('relax', 'warai', 'shinken', 'ikezu'),
                   ikezu=dict(shade_to=69,                                          # この行より上の肌に影(目の下端の2行下まで。頬の赤みは明るいまま)
                              shade={SK: len(bt.PAL), seg.SKS: len(bt.PAL) + 1, seg.CHEEK: len(bt.PAL) + 2}),
                   eyes={'L': (57, 69, 67, 90), 'R': (57, 69, 102, 127)},          # (y0,y1,x0,x1)
                   brows={'L': (46, 56, 66, 91), 'R': (46, 56, 101, 125)},
                   inner={'L': 88, 'R': 104}, outer={'L': 68, 'R': 124},
                   serious=dict(boxes={'L': (47, 56, 64, 90), 'R': (47, 56, 102, 128)}, labels=(K, H),
                                outer={'L': 69, 'R': 122}, inner={'L': 86, 'R': 105},
                                brow=('recentre', 6, 2, 0.5), lid=2, crease=0,
                                catch={'L': (60, 63, 77, 79), 'R': (61, 64, 108, 110)})),   # 黒目の白い光(右目の光は build_takeda が足す)
    'hirakata': dict(pal=bk.PAL, body='hirakata_base.png',
                     eyes={'L': (62, 74, 71, 91), 'R': (62, 74, 103, 123)},
                     brows={'L': (52, 59, 72, 91), 'R': (52, 59, 101, 122)}, brow_tail=2,
                     inner={'L': 89, 'R': 104}, outer={'L': 73, 'R': 120},
                     serious=dict(boxes={'L': (52, 59, 73, 91), 'R': (52, 59, 101, 122)}, labels=(K, H, HH),
                                  outer={'L': 73, 'R': 121}, inner={'L': 89, 'R': 103},
                                  brow=('recentre', 7, 0, 0.5), lid=2, crease=3,
                                  catch={'L': (66, 68, 79, 80), 'R': (66, 69, 109, 110)})),
    'shinbashi': dict(pal=bs.PAL, body='shinbashi_base.png', exprs=('warai',), warai_arc='U',   # 新橋の笑顔は ‿ 型
                      split=dict(box=(56, 84, 60, 132), eye_top=70),                  # 目と眉がある範囲・目の上端の行
                      clear_sks=(58, 85, 62, 127),                                     # 眉間の皺と目のまわりの影を消す範囲
                      smile_brow=(2, -5, 0.5)),                                        # 眉: 外→内へ2ドット下がる線・眉頭を5ドット上げる・弓なりを半分残す
    'yada': dict(pal=seg.PAL['yada'], body='yada_base.png', exprs=('shinken',),           # 矢田の笑顔は HY(リラックスのプレートから)
                 serious=dict(boxes={'L': (55, 67, 64, 90), 'R': (55, 67, 104, 129)}, labels=(K,),
                              brow=('flip', -2), lid=0, crease=0)),
}
# 主人公・矢田: リラックスのプレートの閉じた目がある行と列(書き出し画像の座標。顔の輪郭は含まない)
HY = {'hero': dict(pal=seg.PAL['hero'], rows=(72, 82), cols=(62, 130)),
      'yada': dict(pal=seg.PAL['yada'], rows=(70, 80), cols=(62, 130))}
EYE_LABELS = (K, WH, WHS, EYE, H)

def eye_geom(L, box):
    """目の 上端・下端・横の中心"""
    y0, y1, x0, x1 = box; ys, xs = np.where(np.isin(L[y0:y1, x0:x1], (K, WH, WHS, EYE)))
    return y0 + ys.min(), y0 + ys.max(), x0 + (xs.min() + xs.max()) / 2

def eye_brow_split(L0, box, eye_top):
    """目と眉が斜めに接しているキャラ(新橋)用: 左右それぞれ (眉, 目) の位置。
    目=白目から上下左右(4方向)にたどれる所(eye_top 行より下)。眉尻と目頭は斜めにしか接しないので分かれる"""
    y0, y1, x0, x1 = box; feat = np.zeros(L0.shape, bool)
    feat[y0:y1, x0:x1] = np.isin(L0[y0:y1, x0:x1], (K, H, HH, WH, WHS))
    out = {}
    for c in qc._components(feat, 1):
        if len(c) < 100: continue                                         # 髪の端などの小片
        m = np.zeros(L0.shape, bool)
        for p in c: m[p] = True
        eye = m & np.isin(L0, (WH, WHS)); todo = list(zip(*np.where(eye)))
        while todo:
            y, x = todo.pop()
            for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                q = (y + a, x + b)
                if m[q] and not eye[q] and q[0] >= eye_top: eye[q] = True; todo.append(q)
        out['L' if np.where(m)[1].mean() < 96 else 'R'] = (m & ~eye, eye)
    return out

def make(src_dir, name, d, expr, arcs):
    L0 = load(os.path.join(src_dir, d['body']), d['pal'])
    if d.get('down'):                                                 # 頭を下げたキャラ(竹田): 元の高さに戻して描き、できたら同じだけ下げる
        L0, L = make_at(np.roll(L0, -d['down'], 0), name, d, expr, arcs)
        return np.roll(L0, d['down'], 0), np.roll(L, d['down'], 0)
    return make_at(L0, name, d, expr, arcs)

def make_at(L0, name, d, expr, arcs):
    L = L0.copy()
    if expr in ('relax', 'warai') and 'split' in d:
        y0, y1, x0, x1 = d['clear_sks']; sub = L[y0:y1, x0:x1]; sub[sub == seg.SKS] = SK
        for s, (brow, eye) in eye_brow_split(L0, d['split']['box'], d['split']['eye_top']).items():
            L[eye] = SK; ys, xs = np.where(eye)
            a = arcs[s] if (expr == 'relax' or d.get('warai_arc') == 'U') else flip(arcs[s])
            h = -min(dy for dy, dx in a[0]) + 1
            stamp(L, a, ys.max() if a is arcs[s] else int(round((ys.min() + ys.max()) / 2 + (h - 1) / 2)), (xs.min() + xs.max()) / 2)
            bx = np.where(brow)[1]; outer, inner = (bx.min(), bx.max()) if s == 'L' else (bx.max(), bx.min())
            recentre_brow(L, L0, brow, outer, inner, *d['smile_brow'])
        return L0, L
    if expr == 'ikezu':
        for box in d['serious']['catch'].values():                    # 黒目の白い光を消す(真っ黒に)
            y0, y1, x0, x1 = box; sub = L[y0:y1, x0:x1]; sub[np.isin(sub, (WH, WHS))] = K
        iz = d['ikezu']; top = L0[:iz['shade_to']]                    # 顔の上半分の肌に影(この高さに手は無い。耳も含む)
        for lab, sh in iz['shade'].items(): L[:iz['shade_to']][top == lab] = sh
    elif expr in ('relax', 'warai'):
        for s in ('L', 'R'):
            ty, by, cx = eye_geom(L0, d['eyes'][s])
            erase(L, d['eyes'][s], EYE_LABELS)
            if expr == 'relax':
                stamp(L, arcs[s], by, cx)                                     # ‿ は目の下端にそろえる
            else:
                a = flip(arcs[s]); h = -min(dy for dy, dx in a[0]) + 1
                stamp(L, a, int(round((ty + by) / 2 + (h - 1) / 2)), cx)      # ∩ は目の上下の真ん中にそろえる
            shift_up(L, d['brows'][s], (K, H, HH), 2)
            if d.get('brow_tail'): tail_to_rim(L, L0, d['brows'][s], d['brow_tail'], bk.GL)
    else:
        sr = d['serious']
        for s in ('L', 'R'):
            m = brow_mask(L0, sr['boxes'][s], sr['labels'])
            if sr['brow'][0] == 'flip':
                brow = flip_brow(L, L0, m, sr['brow'][1])
            else:
                brow = recentre_brow(L, L0, m, sr['outer'][s], sr['inner'][s], *sr['brow'][1:])
            furrow(L, brow, 1 if s == 'L' else -1, sr['crease'])
            if not sr['lid']: continue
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

def arch_from_relax(src_dir, name, d):
    """主人公・矢田: リラックス(体+リラックスのプレート)の閉じた目 ‿ を、左右それぞれその場で上下に返して ∩ にする"""
    L0 = load(os.path.join(src_dir, '%s_base.png' % name), d['pal']); L = L0.copy()
    P = load(os.path.join(src_dir, 'face_%s_relax.png' % name), d['pal']); L[P >= 0] = P[P >= 0]
    (y0, y1), (x0, x1) = d['rows'], d['cols']
    for xa, xb in ((x0, 96), (96, x1)):
        m = np.zeros(L.shape, bool); m[y0:y1, xa:xb] = L[y0:y1, xa:xb] == K
        ys, xs = np.where(m); L[m] = SK; L[ys.min() + ys.max() - ys, xs] = K
    return L0, L

if __name__ == '__main__':
    src_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    out_dir = sys.argv[2] if len(sys.argv) > 2 else bh.OUT
    os.makedirs(out_dir, exist_ok=True)
    arcs = hero_closed_eyes(src_dir)
    for name, d in CH.items():
        for expr in d.get('exprs', ('relax', 'warai', 'shinken')):
            L0, L = make(src_dir, name, d, expr, arcs)
            n = save_plate(L0, L, d['pal'], os.path.join(out_dir, 'face_%s_%s.png' % (name, expr)))
            print(name, expr, '変えたドット', n)
    for name, d in HY.items():
        L0, L = arch_from_relax(src_dir, name, d)
        n = save_plate(L0, L, d['pal'], os.path.join(out_dir, 'face_%s_warai.png' % name))
        print(name, 'warai', '変えたドット', n)
