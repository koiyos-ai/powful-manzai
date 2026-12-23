# -*- coding: utf-8 -*-
"""大喜利ライブの主人公「フリップに書いている」(2026-12-23 ユーザーの原画)。
  python3 tools/dotart/build_flip.py <出力フォルダ>
- 原画 images/parts/hero_flip_write_source.jpg はユーザーが Gemini で作ったもの(プロンプトは tools/minigame/GEMINI_PROMPTS.md の6)
- 顔の向きが立ち姿と少しちがうので、頭の差し替えや表情プレートは使わず、全身を原画のままドットにする。
  大きさは立ち姿と同じ高さ・同じ足元(seg.fit_frame)、色は主人公のパレット+フリップの2色
出力: <出力フォルダ>/hero_flip_write.png (192x192)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh, build_misaki as bm

SRC = os.path.join(bh.IMG, 'parts', 'hero_flip_write_source.jpg')
FLIP, FLIPSH = 15, 16
PAL = list(seg.PAL['hero']) + [(214, 212, 208), (160, 156, 156)]      # フリップの裏 / 厚み
CLS = [((2, 1, 2), 'k'), ((10, 4, 4), 'k'), ((34, 3, 2), 'k'), ((20, 20, 19), 'k'), ((44, 44, 44), 'hair'), ((79, 70, 66), 'g79'),
       ((126, 123, 122), 'g126'), ((114, 97, 91), 'g79'), ((178, 162, 155), 'g178'), ((210, 209, 207), 'g210'),
       ((231, 230, 230), 'wh'), ((254, 254, 254), 'wh'), ((225, 218, 240), 'whs'), ((200, 192, 225), 'whs'),
       ((255, 203, 164), 'sk'), ((248, 206, 172), 'sk'), ((248, 154, 119), 'sks'), ((250, 150, 140), 'cheek'),
       ((239, 6, 14), 'red'), ((180, 3, 6), 'redsh'), ((100, 23, 19), 'shoe'), ((60, 18, 14), 'shoesh'),
       ((250, 205, 40), 'tie'), ((205, 150, 25), 'tiesh')]

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
    bg = seg.flood(((mx - mn) < 24) & (mn > 228))                     # 白い背景(JPEG のむらを許す)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for c, _ in CLS], np.float32)
    cls = np.array([n for _, n in CLS], object)[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]
    H, W = cls.shape; yy, xx = np.mgrid[0:H, 0:W]; lab = np.full((H, W), -1)
    eyes = (yy > 495) & (yy < 570) & (((xx > 190) & (xx < 295)) | ((xx > 390) & (xx < 510)))
    blush = (yy > 560) & (yy < 615) & ((np.abs(xx - 212) < 42) | (np.abs(xx - 492) < 45))
    pen = (yy > 660) & (yy < 775) & (xx > 160) & (xx < 262); feet = yy > 1095
    flip = (yy > 765) & (yy < 955) & (xx > 155) & (xx < 485)
    def put(m, v): lab[fg & m & (lab < 0)] = v
    c = lambda *n: np.isin(cls, n)
    put(c('k'), seg.K)
    put(eyes & c('hair', 'g79', 'g126'), seg.EYE); put(eyes & c('g178', 'whs'), seg.WHS); put(eyes & c('wh', 'g210'), seg.WH)
    put(pen & c('hair', 'g79'), seg.HAIR); put(pen & c('g126'), seg.HAIRHI)
    put(flip & c('g210', 'wh', 'whs'), FLIP); put(flip & c('g178', 'g126'), FLIPSH)
    put(feet & c('hair', 'shoe', 'g79'), seg.SHOE); put(feet & c('shoesh'), seg.SHOESH)
    put(c('hair'), seg.HAIR); put((yy < 420) & c('g79', 'g126', 'g178'), seg.HAIRHI)
    put(blush & c('sks', 'cheek'), seg.CHEEK); put(c('sks', 'cheek'), seg.SKS); put(c('sk'), seg.SK)
    put((yy < 690) & c('red', 'redsh', 'shoe', 'shoesh'), seg.SKS)       # 耳の内側の線
    put(c('red'), seg.SUIT); put(c('redsh'), seg.SUITSH); put(c('tie'), seg.TIE); put(c('tiesh'), seg.TIESH)
    put(c('wh', 'g210'), seg.WH); put(c('whs', 'g178'), seg.WHS)
    put(~feet & c('shoe'), seg.SUITSH)
    put(fg, seg.K)                                                    # 残りは線
    return lab

TOP = ((160, 771.6), (436, 785.6))                                    # フリップの上のふち(原画の座標。左端 - 右端)

def top_edge(F, frame):
    """上のふちは細い線が2本並び、多数決では点々になる。原画の線の位置に、線・厚みの明るい面・うすい線を1行ずつ引き直す"""
    s, ox, oy = frame; (x0, y0), (x1, y1) = TOP; c0, c1 = int((x0 - ox) / s) + 1, int((x1 - ox) / s)
    for x in range(c0, c1 + 1):
        y = int((y0 + (x * s + ox - x0) * (y1 - y0) / (x1 - x0) - oy) / s)
        up = F[y - 3:y, x]; up[np.isin(up, (FLIP, FLIPSH))] = seg.WH      # ふちより上はシャツの白
        F[y, x] = seg.K; F[y + 1, x] = seg.WH; F[y + 2, x] = FLIPSH
        for v in range(y + 3, y + 7):
            if F[v, x] == seg.K and x < c1 - 1: F[v, x] = FLIP

def build(out_dir):
    lab = labels_src(); bm.NP = len(PAL)
    F = bm.outline(bm.down(lab, seg.fit_frame(lab)))
    top_edge(F, seg.fit_frame(lab))
    yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]                     # 眉と目の間の細いしわは、ドットでは点になって残るので消す
    skin = np.isin(F, (seg.SK, seg.SKS))
    for comp in qc._components((F == seg.K) & (yy > 60) & (yy < 110), 1):
        if len(comp) <= 8 and all(skin[y + a, x + b] or (y + a, x + b) in set(comp) for y, x in comp for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            for q in comp: F[q] = seg.SK
    for comp in qc._components(np.isin(F, (seg.SK, seg.SKS)) & (yy > 100), 1):   # 袖の光の線が肌色の点になった所は袖の色に
        if len(comp) <= 4:
            for q in comp: F[q] = seg.SUIT
    for _ in range(3):                                                # 縁から1ドット飛び出したトゲ(ドット化のゆらぎ)を取る
        sp = qc.spurs(F)
        if not sp.any(): break
        F[sp] = -1
    print('穴 %d / トゲ %d / 線の途切れ %d' % (int(qc.holes(F).sum()), int(qc.spurs(F).sum()), qc.bare_fill(F)))
    os.makedirs(out_dir, exist_ok=True); r = seg.export(F, PAL, os.path.join(out_dir, 'hero_flip_write.png'))
    print('書き出し' if r[0] else '幅が足りない(必要幅 %d)' % r[1]); return F

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit('出力フォルダを指定する(採用が決まるまで images/px2 には置かない)')
    build(sys.argv[1])
