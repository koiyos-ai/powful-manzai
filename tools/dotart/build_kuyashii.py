# -*- coding: utf-8 -*-
"""主人公の悔しい(2026-12-23 作り直し。ユーザー「主人公の悔しい絵がおかしい。作り直して」)。
  python3 tools/dotart/build_kuyashii.py [出力フォルダ]   (既定は images/px2。先に build_newexpr.py)
前の絵(2026-12-01)は、線が1〜2ドットで細く切れ切れ、困り眉の切れ端が目に重なり、涙が筒のように浮いていたのでやめた。
- 眉: 真剣(face_hero_shinken.png)の眉をそのまま使う
- 目: ぎゅっとつぶった目。ほかの閉じた目(笑顔・リラックス)と同じ太さ(2〜3ドット)の線で描く。涙は付けない
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, build_hero as bh, build_faces as bf, build_faces_dots as fd, build_misaki_faces as mf, expr_mix as em

X0, AXIS = 60, 192                                   # 左の目の左端の基準 / 右の目は左右を返して置く(x -> AXIS - x)
EYE_AT = (74, 68)                                    # 左の目の左上(行, 列)
EYE = """
###...............
#######...........
##########........
.############.....
....############..
........##########
.........#########
.....#########....
..########........
.#####............
.##..............."""

def make(D):
    pal = seg.PAL['hero']; L0 = fd.load(os.path.join(D, 'hero_base.png'), pal); L = L0.copy()
    sh = fd.load(os.path.join(D, 'face_hero_shinken.png'), pal); C = L0.copy(); C[sh >= 0] = sh[sh >= 0]
    for box in ((slice(54, 60), slice(66, 127)), (slice(60, 84), slice(62, 130))):       # 目と眉を肌に(髪・頬・顔の影はそのまま)
        b = L[box]; b[~np.isin(b, (seg.SK, seg.SKS))] = seg.SK
    b = L[68:75, 84:110]; b[b == seg.SKS] = seg.SK
    cut = {70: 20, 71: 23, 72: 26, 73: 99}                                               # 眉と上まぶたがくっつく行は、眉の側だけ取る
    for y in range(59, 74):
        for x in range(62, 130):
            c = min(x - X0, AXIS - x - X0)
            if C[y, x] == seg.K and c >= cut.get(y, 0): L[y, x] = seg.K
    y0, x0 = EYE_AT
    for i, row in enumerate(EYE.strip('\n').split('\n')):
        for j, ch in enumerate(row):
            if ch == '#': L[y0 + i, x0 + j] = L[y0 + i, AXIS - x0 - j] = seg.K
    return L0, L

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    L0, L = make(bh.OUT); p = os.path.join(out, 'face_hero_kuyashii.png')
    pl = em.to_plate(L, L0, bf.face_interior(L0)); n = int((pl >= 0).sum())             # ほかの主人公の顔と同じく、周りの肌を2ドット含める
    assert ((L != L0) <= (pl >= 0)).all()
    out_im = np.zeros(L.shape + (4,), np.uint8); m = pl >= 0; out_im[m, :3] = np.array(seg.PAL['hero'])[pl[m]]; out_im[m, 3] = 255
    Image.fromarray(out_im, 'RGBA').save(p); pr = mf.check(fd.load(p, seg.PAL['hero']), L0)
    print('hero kuyashii 変わる範囲', n, '合格' if not pr else '不合格: ' + ' / '.join(pr)); sys.exit(bool(pr))
