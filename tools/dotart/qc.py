# -*- coding: utf-8 -*-
"""欠陥の自動検出。人に見せる前に必ず通す。
  double_lines : 輪郭(K)が1〜2ドットの塗りを挟んで平行に走る箇所(二重線・はみ出した下塗り)
  bare_fill    : 輪郭なしで透過に接している塗り(線の途切れ)
  specks       : 4近傍に同じラベルが無い孤立ドット
"""
import numpy as np
from collections import deque
from seg import K

def _components(m, minsize):
    h, w = m.shape; seen = np.zeros_like(m); out = []
    for y, x in zip(*np.where(m)):
        if seen[y, x]: continue
        dq = deque([(y, x)]); seen[y, x] = True; pts = []
        while dq:
            a, b = dq.popleft(); pts.append((a, b))
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    c, d = a+da, b+db
                    if 0 <= c < h and 0 <= d < w and m[c, d] and not seen[c, d]: seen[c, d] = True; dq.append((c, d))
        if len(pts) >= minsize: out.append(pts)
    return out

def double_lines(C, minlen=8):
    """塗りドットで、上下または左右のどちらかの向きに『K/透過 - 塗り1〜2個 - K』と挟まれているものの連なり"""
    h, w = C.shape; fillm = (C >= 0) & (C != K); isk = C == K; thin = np.zeros((h, w), bool)
    for dy, dx in ((0, 1), (1, 0)):
        for y in range(2, h-2):
            for x in range(2, w-2):
                if not fillm[y, x]: continue
                a = 1
                while a <= 2 and fillm[y - dy*a, x - dx*a]: a += 1
                b = 1
                while b <= 2 and fillm[y + dy*b, x + dx*b]: b += 1
                if a + b - 1 <= 2:
                    p, q = (y - dy*a, x - dx*a), (y + dy*b, x + dx*b)
                    ends = [isk[p], isk[q], C[p] < 0, C[q] < 0]
                    if (ends[0] and (ends[1] or ends[3])) or (ends[1] and ends[2]): thin[y, x] = True
    return _components(thin, minlen)

def bare_fill(C):
    op = C >= 0; t = ~op
    nb = np.zeros_like(op); nb[1:] |= t[:-1]; nb[:-1] |= t[1:]; nb[:, 1:] |= t[:, :-1]; nb[:, :-1] |= t[:, 1:]
    return int((op & (C != K) & nb).sum())

def specks(C):
    n = 0
    for y, x in zip(*np.where(C >= 0)):
        if 0 < y < C.shape[0]-1 and 0 < x < C.shape[1]-1 and C[y, x] not in (C[y-1, x], C[y+1, x], C[y, x-1], C[y, x+1]): n += 1
    return n

def report(name, C, baseline=None):
    dl = double_lines(C)
    if baseline is not None:      # 原画由来の細い面(カフ・ラペル等)は欠陥ではないので、baseにも在るものは除く
        bm = np.zeros(C.shape, bool)
        for pts in double_lines(baseline, 1):
            for p in pts: bm[p] = True
        dl = [pts for pts in dl if sum(not bm[p] for p in pts) >= 8]
    boxes = [(min(p[1] for p in pts), min(p[0] for p in pts), max(p[1] for p in pts), max(p[0] for p in pts), len(pts)) for pts in dl]
    print('%-12s 二重線 %d箇所 %s / 線の途切れ %d / 孤立ドット %d' % (name, len(dl), boxes, bare_fill(C), specks(C)))
    return dl

def thin_mask(C):
    m = np.zeros(C.shape, bool)
    for pts in double_lines(C, 1):
        for p in pts: m[p] = True
    return m

def new_defects(C, sources, minlen=4):
    """合成で新たに生まれた二重線だけを返す。sources = 元絵側のラベル図(base・キー腕の原画・単体で描いた回転腕)。
    元絵に既にある細い帯(袖口・髪の房・ポケットのふた等)は正規の形なので除外する"""
    allowed = np.zeros(C.shape, bool)
    for S in sources: allowed |= thin_mask(S)
    a = allowed.copy(); a[1:] |= allowed[:-1]; a[:-1] |= allowed[1:]; a[:, 1:] |= allowed[:, :-1]; a[:, :-1] |= allowed[:, 1:]
    return [pts for pts in double_lines(C, minlen) if sum(not a[p] for p in pts) >= minlen]

def gate(name, C, sources, spec_w=160, xo=48):
    """見せる前の合否判定。全項目を満たさなければ False"""
    dl = new_defects(C, sources)
    bare = bare_fill(C)
    xs = np.where(C >= 0)[1]; c = xo + spec_w / 2
    need = int(2 * np.ceil(max(c - xs.min(), xs.max() + 1 - c)))
    ncol = len(set(C[C >= 0].tolist()))
    ok = not dl and bare == 0 and need <= spec_w
    boxes = [(int(min(p[1] for p in pts)) - xo, int(min(p[0] for p in pts))) for pts in dl]
    print('%-14s %s  新しい二重線 %d %s / 線の途切れ %d / 必要幅 %d / 色数 %d' % (name, '合格' if ok else '不合格', len(dl), boxes, bare, need, ncol))
    return ok, dl

def holes(C):
    """体の内側に閉じ込められた透明の穴(キャンバスの外とつながっていない透過領域)"""
    t = C < 0; h, w = C.shape; seen = np.zeros_like(t); out = []
    dq = deque([(y, x) for y in range(h) for x in (0, w-1) if t[y, x]] + [(y, x) for x in range(w) for y in (0, h-1) if t[y, x]])
    for p in dq: seen[p] = True
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny, nx = y+dy, x+dx
            if 0 <= ny < h and 0 <= nx < w and t[ny, nx] and not seen[ny, nx]: seen[ny, nx] = True; dq.append((ny, nx))
    return t & ~seen

def fragments(C, labels):
    """指定ラベル(袖口の白など)の連結成分の数。回転で帯が途切れると増える"""
    return len(_components(np.isin(C, labels), 1))

def spurs(C):
    """縁から1ドットだけ飛び出したトゲ(4方向のうち3方向以上が透明な不透明ドット)"""
    op = C >= 0; t = (~op).astype(int); n = np.zeros_like(t)
    n[1:] += t[:-1]; n[:-1] += t[1:]; n[:, 1:] += t[:, :-1]; n[:, :-1] += t[:, 1:]
    return op & (n >= 3)

def gate2(name, C, sources, part_checks=(), spec_w=192, xo=48):
    """見せる前の合否判定(全項目)。part_checks = [(名前, 出力側マスク, 元絵側マスク, ラベル)] 帯の途切れ検査"""
    dl = new_defects(C, sources)
    hol = holes(C)
    allowed = np.zeros(C.shape, bool)
    for S in sources: allowed |= holes(S)
    hol &= ~allowed
    frag = []
    for pn, mo, ms, labs in part_checks:
        a, b = fragments(np.where(mo, C, -1), labs), fragments(ms, labs)   # ms = 元絵側のその部品のラベル図
        if a > b: frag.append('%s %d->%d' % (pn, b, a))
    bare = bare_fill(C)
    al = np.zeros(C.shape, bool)
    for S in getattr(sources, 'true', sources): al |= spurs(S)       # 本物の元絵だけを基準に(回した腕の単体は除く)
    sp = spurs(C) & ~al                                                 # 元絵に無いトゲ(髪の毛先などは元絵にある)
    import seg as _seg
    xs = np.where(C >= 0)[1]; c = _seg.XO + _seg.SPEC_W / 2          # 体の中心(作業座標で固定。書き出し幅とは無関係)
    need = int(2 * np.ceil(max(c - xs.min(), xs.max() + 1 - c)))
    ok = not dl and not hol.any() and not frag and bare == 0 and not sp.any()
    print('%-12s %s  二重線 %d / 穴 %d / 帯の途切れ %s / 線の途切れ %d / トゲ %d / 必要幅 %d%s' % (
        name, '合格' if ok else '不合格', len(dl), int(hol.sum()), frag or 0, bare, int(sp.sum()), need, '' if need <= spec_w else '(%dに入らない)' % spec_w))
    return ok, need
