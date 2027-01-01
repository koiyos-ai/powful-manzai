# -*- coding: utf-8 -*-
"""美咲の涙顔 2種の顔プレート(2027-01-01 ユーザーの原画)。
  python3 tools/dotart/build_misaki_namida.py [出力フォルダ]   (既定は images/px2)
- namida(泣く)      … images/parts/misaki_namida_source.jpg
- nakiwarai(泣き笑い)… images/parts/misaki_nakiwarai_source.jpg
原画は misaki_source.jpg を Gemini で表情だけ変えたもので、位置は元の原画と完全に同じ。
目と眉は build_misaki.py と同じ手順・同じ枠でドットにし、涙は原画の涙の形(下の TEARS)をドットのますに写して塗る。
体・髪・頬は misaki_base.png のまま(変わったドットだけをプレートにする)。鼻のあたりの赤みは入れない(鼻は描かない決まり)。
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, build_hero as bh, build_misaki as bm, build_misaki_faces as mf

S, OX, OY = bm.FRAME_G
DX = seg.XO + (seg.SPEC_W - seg.EXPORT_W) // 2                       # 書き出し画像の列 → 作業座標の列
T = {'o': (92, 152, 204), 'm': (156, 210, 240), 'l': (212, 240, 252), 'w': (255, 255, 255)}
# 涙の形: 原画の (180,400) を左上に2倍にした座標でなぞった輪郭
TEARS = {
    'namida': [
        [(95, 285), (135, 280), (190, 300), (255, 288), (275, 303), (265, 318), (190, 325), (145, 335), (130, 370), (122, 410), (120, 460), (135, 520),
         (165, 555), (172, 580), (150, 595), (125, 590), (110, 560), (105, 520), (88, 460), (92, 400), (100, 350), (82, 325), (78, 305)],
        [(545, 300), (560, 287), (620, 300), (690, 280), (730, 288), (738, 310), (722, 335), (722, 380), (730, 440), (710, 500), (703, 540), (700, 575),
         (680, 597), (655, 595), (643, 575), (650, 555), (680, 520), (695, 470), (697, 420), (692, 370), (675, 335), (630, 322), (555, 320)]],
    'nakiwarai': [
        [(60, 265), (120, 260), (150, 280), (140, 300), (110, 315), (95, 345), (88, 400), (95, 470), (115, 520), (145, 550), (147, 575), (125, 582),
         (100, 570), (85, 540), (65, 470), (63, 400), (72, 345), (65, 320), (45, 300), (48, 275)],
        [(670, 280), (690, 262), (760, 265), (770, 290), (750, 318), (752, 370), (752, 420), (738, 490), (728, 550), (710, 572), (685, 575), (673, 555),
         (700, 520), (722, 450), (730, 400), (725, 340), (710, 315), (675, 300)]],
}
# しずくの先(原画の丸いふくらみ)の左上のます。5x5 の丸に、左上の白い光
BULB = {'namida': [(72, 99), (115, 99)], 'nakiwarai': [(70, 98), (118, 98)]}
ROUND = ['olmmo', 'owlmo', 'owlmo', 'olmmo', '.ooo.']
# まぶたの上の二重の線(原画の線をなぞった点。ますの多数決だと切れ切れの点になるため、線で引く)
LID_LINE = {'namida': [[(120, 149), (145, 137), (190, 131), (240, 138), (262, 147)], [(553, 147), (575, 138), (625, 131), (670, 138), (695, 149)]],
            'nakiwarai': [[(130, 192), (160, 180), (200, 177), (240, 184), (265, 195)], [(555, 195), (580, 184), (620, 177), (660, 180), (690, 192)]]}
LINE_COL = (206, 138, 112)
FACE = (56, 82, 60, 130)      # 目と眉を描き替える範囲(y0,y1,x0,x1。書き出し画像の座標)


def tear_mask(polys, grow=0.0):
    """原画の涙の形 → ますごとの「涙が占める割合」"""
    im = Image.new('L', (768, 1290), 0); d = ImageDraw.Draw(im)
    for p in polys: d.polygon([(180 + x / 2, 400 + y / 2) for x, y in p], fill=255)
    a = np.asarray(im) / 255.0; out = np.zeros((192, 192))
    for y in range(60, 110):
        for x in range(50, 140):
            ya, xa = OY + y * S, OX + (x + DX) * S
            out[y, x] = a[int(ya):int(ya + S) + 1, int(xa):int(xa + S) + 1].mean()
    return out >= 0.45


def clean(L, L0, m, expr):
    """ますの多数決で残った半端な点を消す: まぶたの上の線の切れ端(二重の線は別に引く)と、涙の下・閉じた目の中の白い点"""
    SK, K = seg.SK, seg.K
    for y in range(64, 73):
        for x in range(64, 128):
            if L[y, x] in (seg.HAIR, seg.SKS, bm.HAIRDK, bm.REDDK) and (x < 110 or y > 63): L[y, x] = SK
    below = np.cumsum(m, 0) > 0
    white = np.isin(L, (seg.WH, seg.WHS))
    L[white & below & ~m & (np.arange(192)[:, None] > 75)] = SK
    if expr == 'nakiwarai':
        for y, x in zip(*np.where(white[:84, 60:130])):
            x += 60; L[y, x] = K if L[y - 1, x] == K and L[y + 1, x] == K else SK


def make(expr, base, L0):
    bm.SRC = os.path.join(bh.IMG, 'parts', 'misaki_%s_source.jpg' % expr)
    F = bm.down(bm.labels_src(), bm.FRAME_G)[:, DX:DX + 192]
    m = tear_mask(TEARS[expr])
    L = L0.copy(); y0, y1, x0, x1 = FACE
    L[y0:y1, x0:x1] = F[y0:y1, x0:x1]
    clean(L, L0, m, expr)
    pal = np.array(mf.PAL, np.uint8); a = base[:, :, :3].copy()
    ch = (L != L0) & (L >= 0); a[ch] = pal[L[ch]]
    for ln in LID_LINE[expr]:                                        # 二重の線: 横1列に1ドット
        pts = [((180 + x / 2 - OX) / S - DX, (400 + y / 2 - OY) / S) for x, y in ln]
        for x in range(int(pts[0][0]), int(pts[-1][0]) + 1):
            a[int(np.interp(x + .5, [q[0] for q in pts], [q[1] for q in pts])), x] = LINE_COL
    for y, x in zip(*np.where(m)):                                   # 涙の塗り: 右と下の縁が濃い青、左が明るい
        r, l, b, t = (not m[y, x + 1]), (not m[y, x - 1]), (not m[y + 1, x]), (not m[y - 1, x])
        a[y, x] = T['o'] if (r or b) else T['l'] if (l or t) else T['m']
    for n, (bx, by) in enumerate(BULB[expr]):
        for dy, row in enumerate(ROUND):
            for dx, c in enumerate(row):
                if c != '.': a[by + dy, bx + dx] = T[c]; m[by + dy, bx + dx] = True
                else: a[by + dy, bx + dx] = base[by + dy, bx + dx, :3]
    for s in ('L', 'R'):                                             # 涙のたまりに光を1つ
        ys, xs = np.where(m[:90] & ((np.arange(192) < 95) == (s == 'L'))); y = ys.min() + 2
        row = [x for x in xs[ys == y]]; x = (min(row) + 2) if s == 'L' else (max(row) - 3)
        a[y, x] = a[y, x + 1] = T['w']
    return a, m, F


def plate(a, base):
    out = np.zeros(base.shape, np.uint8); d = (a != base[:, :, :3]).any(2)
    out[d, :3] = a[d]; out[d, 3] = 255
    return Image.fromarray(out)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else bh.OUT; os.makedirs(out, exist_ok=True)
    p = os.path.join(bh.OUT, 'misaki_base.png')
    base = np.array(Image.open(p).convert('RGBA')); L0 = mf.fd.load(p, mf.PAL)
    for expr in TEARS:
        plate(make(expr, base, L0)[0], base).save(os.path.join(out, 'face_misaki_%s.png' % expr))
        print('face_misaki_%s' % expr)
