# -*- coding: utf-8 -*-
"""真剣ですかの川西の立ち絵(2026-12-23 ユーザーの原画。ART_RULES §6)。
  python3 tools/dotart/build_kawanishi.py [出力フォルダ]
- 原画 images/parts/kawanishi_source.png はユーザーが Gemini で作ったもの。長い黒髪のオールバック・閉じた目・口ひげとあごひげ・
  白地に紺の格子の羽織(紺の襟)・白いTシャツ・黒いズボン・茶色の革靴。体の枠は美咲・小倉と同じ
- 立ち姿だけ(表情・ポーズなし)。大喜利ライブの参加者
- 羽織の格子は、原画の線の間隔が約2ドットで、そのまま落とすとつぶれるので、格子の線は細い線用の割合で拾う
出力: <出力フォルダ>/kawanishi_base.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh

SRC = os.path.join(bh.IMG, 'parts', 'kawanishi_source.png')
FRAME_G = (6.0328, -387.234, 70.074)       # Gemini の原画(768x1290)→ ドット(作業座標)。美咲・小倉と同じ枠
HAIRDK, HAO, HAOSH, NAVY, NAVYDK, PANTS, PANTSSH = range(15, 22)
NP = 22
PAL = list(seg.PAL['hero'])
PAL[seg.HAIR] = (47, 47, 49); PAL[seg.HAIRHI] = (112, 110, 112)
PAL[seg.WH] = (252, 252, 252); PAL[seg.WHS] = (196, 196, 216)
PAL[seg.SHOE] = (106, 67, 50); PAL[seg.SHOESH] = (69, 43, 32)
PAL += [(24, 24, 28), (252, 248, 231), (212, 196, 176), (45, 51, 86), (30, 34, 58), (46, 44, 52), (28, 27, 34)]
CLS = [((2, 1, 2), 'k'), ((14, 6, 7), 'k'), ((22, 22, 24), 'dk'), ((29, 30, 38), 'dk'), ((47, 47, 47), 'hair'),
       ((82, 82, 82), 'hi'), ((133, 129, 127), 'hi'), ((42, 41, 46), 'pants'),
       ((45, 51, 80), 'navy'), ((32, 36, 60), 'navydk'), ((252, 248, 231), 'hao'), ((212, 196, 176), 'haosh'),
       ((255, 255, 255), 'wh'), ((200, 198, 220), 'whs'), ((255, 206, 165), 'sk'), ((250, 153, 115), 'sks'), ((254, 147, 134), 'blush'),
       ((106, 67, 50), 'shoe'), ((69, 43, 32), 'shoesh'), ((233, 179, 147), 'shoehi')]

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
    H, W = mx.shape; yy, xx = np.mgrid[0:H, 0:W]
    white = ((mx - mn) < 24) & (mn > 228); bg = seg.flood(white)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    pc = np.array([c for c, _ in CLS], np.float32); names = np.array([n for _, n in CLS], object)
    near = lambda b: names[((b[:, :, None, :].astype(np.float32) - pc[None, None]) ** 2).sum(3).argmin(2)]
    cls = near(np.asarray(im.filter(ImageFilter.MedianFilter(5)))); fine = near(a)
    lab = np.full((H, W), -1)
    def put(m, v): lab[fg & m & (lab < 0)] = v
    isin = lambda *n: np.isin(cls, n)
    head = yy < 735; feet = yy > 1110; body = ~head & ~feet
    # 羽織の範囲: 髪とズボンを除いた上半身。格子の線は細いので、ぼかしていない絵から拾う
    robe = (yy > 690) & (yy < 990) & (xx > 145) & (xx < 630)
    put(robe & np.isin(fine, ['navy']), NAVY)
    put(isin('k'), seg.K)
    put(robe & isin('navy'), NAVY); put(robe & isin('navydk'), NAVYDK)
    put(robe & isin('hao'), HAO); put(robe & isin('haosh'), HAOSH)
    put(feet & isin('shoehi', 'wh', 'hao', 'haosh', 'sk', 'whs'), seg.WH)
    put(feet & isin('shoe', 'sks', 'blush'), seg.SHOE); put(feet & isin('shoesh', 'hair', 'pants', 'dk', 'navydk', 'hi'), seg.SHOESH)
    low = (yy > 940) & (xx > 215) & (xx < 555)
    put(low & isin('pants', 'hair', 'navy', 'hi'), PANTS); put(low & isin('dk', 'navydk'), PANTSSH)
    put(isin('hair', 'pants'), seg.HAIR); put(isin('hi'), seg.HAIRHI); put(isin('dk', 'navydk'), HAIRDK)
    put(isin('navy'), seg.HAIR)
    put(isin('blush') & (yy > 560) & (yy < 620), seg.CHEEK)
    put(isin('sk', 'hao', 'haosh') & head, seg.SK); put(isin('sk'), seg.SK); put(isin('sks', 'blush', 'shoehi', 'shoe', 'shoesh'), seg.SKS)
    put(isin('whs', 'haosh'), seg.WHS); put(isin('wh', 'hao'), seg.WH)
    put(fg, seg.K)
    return lab

def down(lab, frame):
    s, ox, oy = frame; h, w = lab.shape; res = np.full((seg.CH, seg.CW), -1)
    for cy in range(seg.CH):
        for cx in range(seg.CW):
            ya, yb, xa, xb = int(oy+cy*s), int(oy+(cy+1)*s)+1, int(ox+cx*s), int(ox+(cx+1)*s)+1
            if yb <= 0 or xb <= 0 or ya >= h or xa >= w: continue
            blk = lab[max(ya, 0):yb, max(xa, 0):xb].ravel(); n = blk.size
            if n == 0: continue
            cnt = np.bincount(blk + 1, minlength=NP + 1)
            if cnt[0] > n * 0.5: continue
            sx, sy = ox + (cx + .5) * s, oy + (cy + .5) * s
            must = 590 < sy < 652 and 295 < sx < 475                    # 口ひげ: 線より毛の色を優先し、真ん中の切れ目を残す
            if cnt[1] >= n * (0.62 if must else 0.34): res[cy, cx] = seg.K; continue
            if cnt[HAO + 1] + cnt[HAOSH + 1] > 0 and cnt[NAVY + 1] >= n * LINE: res[cy, cx] = NAVY; continue
            cnt[0] = 0; res[cy, cx] = cnt.argmax() - 1
    return res
LINE = 0.40            # 格子の線を採る割合(低いと詰まり、高いと途切れる)

def build_base():
    F = down(labels_src(), FRAME_G)
    c = seg.despeckle(F); robe = np.isin(F, (HAO, HAOSH, NAVY)); F = np.where(robe, F, c)   # 格子は1ドットの線なので均さない
    F[(F >= 0) & (F != seg.K) & layers.nb4(F < 0)] = seg.K                                  # 縁は線で閉じる
    F[qc.holes(F) & (np.mgrid[0:seg.CH, 0:seg.CW][0] > 140)] = seg.K                          # 手とズボンの間の1ドットの穴
    F[74, 115:119][F[74, 115:119] == seg.K] = seg.SK                                        # 左の目頭に残る、二重まぶたの線のかけら
    for comp in qc._components(F == seg.WHS, 1):                                            # Tシャツのしわの、離れた小さな点
        if len(comp) < 5:
            for p in comp: F[p] = seg.WH
    for _ in range(3):
        sp = qc.spurs(F)
        if not sp.any(): break
        F[sp] = -1
    return F

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else bh.OUT; os.makedirs(out, exist_ok=True)
    F = build_base()
    print('穴 %d / トゲ %d / 線の途切れ %d' % (int(qc.holes(F).sum()), int(qc.spurs(F).sum()), qc.bare_fill(F)))
    print(seg.export(F, PAL, os.path.join(out, 'kawanishi_base.png')))
