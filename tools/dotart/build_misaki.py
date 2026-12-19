# -*- coding: utf-8 -*-
"""美咲の立ち絵(2026-12-19 ユーザーの原画。ART_RULES §6)。
  python3 tools/dotart/build_misaki.py [出力フォルダ]
- 原画 images/parts/misaki_source.jpg はユーザーが Gemini で作ったもの。茶色の長い髪(前髪あり・肩の下まで)・
  赤いフリルの半袖ブラウス・紺のベルト・青いスカート・焦げ茶の靴・金の小さな耳飾り。
  体の枠は主人公の原画と同じ(Gemini が主人公の体のまま描き替えた)ので、小倉と同じ枠でドットに落とす
- 2026-12-19 ユーザー指示「美咲は体勢変更しなくてよい。表情バリュエーションのみ作って」: 腕のポーズは作らず、
  立ち姿(misaki_base)だけを書き出す。表情は build_misaki_faces.py
出力: <出力フォルダ>/misaki_base.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh

SRC = os.path.join(bh.IMG, 'parts', 'misaki_source.jpg')
FRAME_G = (6.0328, -387.234, 70.074)       # Gemini の原画(768x1290)→ ドット(作業座標)。小倉と同じ枠
# 追加ラベル
HAIRDK, IRIS2, SKIRT, SKIRTSH, BELT, BELTDK, REDDK = range(15, 22)
NP = 22
PAL = list(seg.PAL['hero'])
PAL[seg.HAIR] = (105, 63, 46); PAL[seg.HAIRHI] = (168, 118, 98)          # 髪(原画の代表色)
PAL[seg.SK] = (253, 215, 184); PAL[seg.SKS] = (236, 160, 134); PAL[seg.CHEEK] = (240, 150, 132)
PAL[seg.WH] = (252, 252, 252); PAL[seg.WHS] = (196, 190, 204)
PAL[seg.SUIT] = (236, 52, 44); PAL[seg.SUITSH] = (180, 28, 26)            # ブラウス
PAL[seg.SHOE] = (72, 48, 44); PAL[seg.SHOESH] = (44, 26, 22); PAL[seg.EYE] = (66, 46, 42)
PAL += [(62, 34, 28),                                                       # 髪の影
        (128, 96, 86),                                                      # 瞳の明るい所
        (94, 140, 180), (62, 94, 134),                                      # スカート / その影
        (48, 64, 90), (28, 38, 56),                                         # ベルト / その影
        (110, 14, 12)]                                                      # フリルの線
# 原画の色(k-means の代表色)-> 仮の分類。場所で部位ラベルに直す(下の labels_src)
CLS = [((2, 1, 3), 'k'), ((12, 2, 2), 'k'), ((34, 9, 7), 'k'),
       ((105, 63, 46), 'hair'), ((100, 62, 45), 'hair'), ((65, 33, 27), 'hairdk'), ((48, 29, 26), 'hairdk'),
       ((174, 124, 104), 'hairhi'), ((69, 52, 50), 'dk2'), ((124, 95, 86), 'gr'),
       ((253, 217, 186), 'sk'), ((253, 218, 190), 'sk'), ((241, 186, 161), 'sk'), ((236, 159, 134), 'sks'),
       ((93, 140, 180), 'skirt'), ((96, 143, 183), 'skirt'), ((62, 93, 133), 'skirtsh'),
       ((48, 64, 89), 'belt'), ((27, 37, 54), 'beltdk'),
       ((239, 52, 45), 'red'), ((214, 46, 41), 'red'), ((185, 27, 26), 'redsh'), ((93, 9, 7), 'reddk'),
       ((193, 188, 196), 'whs'), ((252, 252, 252), 'wh')]

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
    white = ((mx - mn) < 24) & (mn > 228)
    bg = seg.flood(white)                                          # 白い背景(JPEG のむらを許す)
    H, W = white.shape; yy, xx = np.mgrid[0:H, 0:W]
    for comp in qc._components(white & ~bg, 30):                   # 腕と胴の間に囲まれた背景(下げ腕の内側の隙間)
        cy = np.mean([p[0] for p in comp]); cx = np.mean([p[1] for p in comp])
        if cy > 850 and (abs(cx - 240) < 20 or abs(cx - 528) < 20):
            for p in comp: bg[p] = True
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for c, _ in CLS], np.float32); names = [n for _, n in CLS]
    cls = np.array(names, object)[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]
    lab = np.full((H, W), -1)
    head = yy < 700
    eyes = (yy > 470) & (yy < 570) & (((xx > 190) & (xx < 335)) | ((xx > 430) & (xx < 580)))
    blush = (yy > 565) & (yy < 615) & ((np.abs(xx - 235) < 45) | (np.abs(xx - 535) < 45))
    feet = yy > 1120
    def put(m, v): lab[fg & m & (lab < 0)] = v
    c = lambda n: cls == n; isin = lambda *n: np.isin(cls, n)
    put(c('k'), seg.K)
    # 目
    put(eyes & c('dk2'), seg.EYE); put(eyes & c('gr'), IRIS2); put(eyes & c('whs'), seg.WHS); put(eyes & c('wh'), seg.WH)
    put(eyes & isin('hairdk', 'beltdk', 'belt'), seg.K)
    # 靴
    put(feet & isin('dk2', 'gr', 'whs', 'hair'), seg.SHOE); put(feet & isin('hairdk', 'beltdk', 'belt'), seg.SHOESH)
    # 髪(頭から肩の下まで)
    put(~feet & c('hair'), seg.HAIR); put(~feet & c('hairhi'), seg.HAIRHI); put(~feet & c('hairdk'), HAIRDK)
    put(~feet & isin('dk2', 'gr') & (yy < 860), HAIRDK)
    # 肌
    put(blush & c('sks'), seg.CHEEK)
    put(isin('sk'), seg.SK); put(isin('sks'), seg.SKS)
    put(head & isin('reddk', 'red', 'redsh'), seg.SKS)              # 耳の内側の線
    put(head & isin('wh', 'whs'), seg.SK)
    # 服
    put(c('red'), seg.SUIT); put(c('redsh'), seg.SUITSH); put(c('reddk'), REDDK)
    put(c('skirt'), SKIRT); put(c('skirtsh'), SKIRTSH); put(c('belt'), BELT); put(c('beltdk'), BELTDK)
    put(isin('wh', 'whs'), seg.WH)
    put(fg, seg.K)                                                 # 残りは線
    return lab

def down(lab, frame):
    """seg.down と同じ多数決(輪郭は34%で採用)。部位ラベルが NP 種あるだけが違い"""
    s, ox, oy = frame; h, w = lab.shape; res = np.full((seg.CH, seg.CW), -1)
    for cy in range(seg.CH):
        for cx in range(seg.CW):
            ya, yb, xa, xb = int(oy+cy*s), int(oy+(cy+1)*s)+1, int(ox+cx*s), int(ox+(cx+1)*s)+1
            if yb <= 0 or xb <= 0 or ya >= h or xa >= w: continue
            blk = lab[max(ya, 0):yb, max(xa, 0):xb].ravel(); n = blk.size
            if n == 0: continue
            cnt = np.bincount(blk + 1, minlength=NP + 1)
            if cnt[0] > n * 0.5: continue
            if cnt[1] >= n * 0.34: res[cy, cx] = seg.K; continue
            cnt[0] = 0; res[cy, cx] = cnt.argmax() - 1
    return seg.despeckle(res)

def outline(F):
    """透明に接する塗りは線に(シルエットは必ず線で閉じる)"""
    F = F.copy(); F[(F >= 0) & (F != seg.K) & layers.nb4(F < 0)] = seg.K; return F

def build_base():
    """原画のドット(透明に接する塗りは線で閉じる。縁から1ドット飛び出したトゲはドット化のゆらぎなので取る)"""
    F = outline(down(labels_src(), FRAME_G))
    for _ in range(3):
        sp = qc.spurs(F)
        if not sp.any(): break
        F[sp] = -1
    return F

def gaps(F):
    """下げ腕と胴のあいだのすき間(原画でも背景が見えている。穴の検査から除く)"""
    yy, xx = np.mgrid[0:seg.CH, 0:seg.CW]; ok = np.zeros(F.shape, bool)
    for comp in qc._components(qc.holes(F), 1):
        cy = np.mean([q[0] for q in comp]); cx = np.mean([q[1] for q in comp])
        if 130 < cy < 148 and (abs(cx - 104) < 4 or abs(cx - 151) < 4):
            for q in comp: ok[q] = True
    return ok

def build(out_dir):
    F = build_base()
    # 検査(穴・トゲ・線の途切れ)。主人公の立ち姿と同じ規則
    hol = qc.holes(F) & ~gaps(F); sp = qc.spurs(F); bare = qc.bare_fill(F)
    print('穴 %d / トゲ %d / 線の途切れ %d' % (int(hol.sum()), int(sp.sum()), bare))
    os.makedirs(out_dir, exist_ok=True)
    r = seg.export(F, PAL, os.path.join(out_dir, 'misaki_base.png'))
    print('書き出し: misaki_base' if r[0] else '幅が足りない(必要幅 %d)' % r[1])
    return F

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else bh.OUT)
