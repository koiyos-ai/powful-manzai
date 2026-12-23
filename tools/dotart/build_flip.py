# -*- coding: utf-8 -*-
"""大喜利ライブの主人公「フリップに書いている」「フリップを見せる」(2026-12-23 ユーザーの原画・同日採用)。
  python3 tools/dotart/build_flip.py [出力フォルダ]
- 原画 images/parts/hero_flip_{write,show}_source.jpg はユーザーが Gemini で作ったもの(プロンプトは tools/minigame/GEMINI_PROMPTS.md の6・7)
- 顔の向きが立ち姿と少しちがうので、頭の差し替えや表情プレートは使わず、全身を原画のままドットにする。
  大きさは立ち姿と同じ高さ・同じ足元(seg.fit_frame)、色は主人公のパレット+フリップの2色
- 見せる絵の手は原画では指があるので、2つとも丸い手に替える(同日ユーザー指示「元々の◯の手に」)。
  持つ手=書いている絵の丸い手 / 下ろした手=立ち姿の丸い手
出力: <出力フォルダ>/hero_flip_{write,show,hand}.png (192x192・既定は images/px2)。
  hand は持つ手だけ(ゲームで大きなフリップを描いた上に重ねる)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh, build_misaki as bm

SRC = os.path.join(bh.IMG, 'parts', 'hero_flip_write_source.jpg')
SRC_SHOW = os.path.join(bh.IMG, 'parts', 'hero_flip_show_source.jpg')
FLIP, FLIPSH = 15, 16
PAL = list(seg.PAL['hero']) + [(214, 212, 208), (160, 156, 156)]      # フリップの裏 / 厚み
CLS = [((2, 1, 2), 'k'), ((10, 4, 4), 'k'), ((34, 3, 2), 'k'), ((20, 20, 19), 'k'), ((44, 44, 44), 'hair'), ((79, 70, 66), 'g79'),
       ((126, 123, 122), 'g126'), ((114, 97, 91), 'g79'), ((178, 162, 155), 'g178'), ((210, 209, 207), 'g210'),
       ((231, 230, 230), 'wh'), ((254, 254, 254), 'wh'), ((225, 218, 240), 'whs'), ((200, 192, 225), 'whs'),
       ((255, 203, 164), 'sk'), ((248, 206, 172), 'sk'), ((248, 154, 119), 'sks'), ((250, 150, 140), 'cheek'),
       ((239, 6, 14), 'red'), ((180, 3, 6), 'redsh'), ((100, 23, 19), 'shoe'), ((60, 18, 14), 'shoesh'),
       ((250, 205, 40), 'tie'), ((205, 150, 25), 'tiesh')]

def labels_src(src=SRC, show=False):
    im = Image.open(src).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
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
    if show:                                                          # フリップを見せる絵: ペンは無い。フリップは白い面と、右の厚み
        pen = np.zeros((H, W), bool); flip = (yy > 740) & (yy < 965) & (xx > 72) & (xx < 402)
    def put(m, v): lab[fg & m & (lab < 0)] = v
    c = lambda *n: np.isin(cls, n)
    put(c('k'), seg.K)
    put(eyes & c('hair', 'g79', 'g126'), seg.EYE); put(eyes & c('g178', 'whs'), seg.WHS); put(eyes & c('wh', 'g210'), seg.WH)
    put(pen & c('hair', 'g79'), seg.HAIR); put(pen & c('g126'), seg.HAIRHI)
    if show:
        put(flip & (xx > 384) & c('g210', 'g178', 'g126', 'whs'), FLIPSH); put(flip & c('wh', 'g210', 'whs', 'g178', 'g126'), seg.WH)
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

def tidy(F):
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

def round_hand(W):
    """丸い手(指なし)。書いている絵の、フリップを持つ手の下半分を上下に折り返して、線の閉じた丸にする"""
    low = W[136:144, 131:151].copy()                                  # 手の下半分(線つき)
    for r in range(8):                                                # 行ごとに、左の線〜右の線だけを残す(フリップ・袖口は除く)
        sk = np.where(np.isin(low[r], (seg.SK, seg.SKS)))[0]
        row = np.full(low.shape[1], -1)
        if len(sk): l, h = sk.min(), sk.max(); row[max(0, l - 2):h + 3] = seg.K
        else: row[l:h + 1] = seg.K                                    # いちばん下は線だけ(1つ上の行の肌の幅)
        if len(sk): row[l:h + 1] = np.where(np.isin(low[r, l:h + 1], (seg.SK, seg.SKS)), low[r, l:h + 1], seg.SK)
        low[r] = row
    up = low[::-1].copy(); up[up == seg.SKS] = seg.SK
    return np.vstack([up, low])

def paste(F, H, y, x):
    m = np.zeros(F.shape, bool); h, w = H.shape; m[y:y + h, x:x + w] = H >= 0
    F[y:y + h, x:x + w] = np.where(H >= 0, H, F[y:y + h, x:x + w]); return m

def build_write():
    lab = labels_src(); bm.NP = len(PAL); fr = seg.fit_frame(lab)
    F = bm.outline(bm.down(lab, fr)); raw = F.copy(); top_edge(F, fr); tidy(F); return F, raw

# 見せる絵の目: 原画は目を伏せているので、前を向いた目に描き替える(2026-12-23 ユーザー指示: 目線を上へ
# → 上げすぎて「空目しているようにみえてしまう。もう少し下かつ正面」「こちらからみて左側に数ドット」)。
# 白目の形に、黒目(9x8)を左上の角の位置で重ねる。w=白 W=白の影 e=瞳の明るい所 #=線 o/s=肌/肌の影 ?=そのまま
EYES = (70, ((97, """
oooo#####ooooss???
##############ssss
#################s
##WWWWWWWWWWWW###s
##WWWwwwwwwwwww##o
o#wwwwwwwwwwwww##o
o##wwwwwwwwwwwww#o
oo#wwwwwwwwwwwwwwo
ooowwwwwwwwwwwwwwo
ooowwwwwwwwwwwwwoo
oooowwwwwwwwwwwwoo
ooooooowwwwwwwwooo"""), (130, """
?ssooooooo#####ooooooo
sss##################o
######################
###WWWWWWWWWWWWWWWW###
##WWWWwwwwwwwwwWWWW##o
##wwwwwwwwwwwwwwwwW##o
wwwwwwwwwwwwwwwwwww##o
owwwwwwwwwwwwwwwwww#oo
owwwwwwwwwwwwwwwwwwooo
owwwwwwwwwwwwwwwwwoooo
oowwwwwwwwwwwwwwwooooo
ooowwwwwwwwwwwwooooooo
oooooooooooooooooooooo""")))
PUPIL = """
#########
##ww#####
##ww#####
#########
##e###e##
##eeeee##
?##eee##?
??#####??"""
PUPIL_AT = ((102, 73), (133, 73))

def paint(F, x0, y0, pat):
    key = {'#': seg.K, 'o': seg.SK, 's': seg.SKS, 'w': seg.WH, 'W': seg.WHS, 'e': seg.EYE}
    L = pat.strip('\n').split('\n'); assert len({len(r) for r in L}) == 1, L
    for y, row in enumerate(L):
        for x, c in enumerate(row):
            if c != '?': F[y0 + y, x0 + x] = key[c]

def eyes_front(F):
    for x0, pat in EYES[1]: paint(F, x0, EYES[0], pat)
    for x, y in PUPIL_AT: paint(F, x, y, PUPIL)

def build_show(raw):
    """フリップを見せる絵。原画の手には指があるので、2つとも指のない丸い手に替える(2026-12-23 ユーザー指示)"""
    lab = labels_src(SRC_SHOW, True); bm.NP = len(PAL)
    F = bm.outline(bm.down(lab, seg.fit_frame(lab)))
    yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
    skin = np.isin(F, (seg.SK, seg.SKS))
    F[(yy < 114) & (yy > 104) & np.isin(F, (FLIP, FLIPSH))] = seg.WHS  # えりの影
    # フリップを持つ手
    F[(yy > 104) & (yy < 113) & (xx < 101)] = -1
    F[(yy > 113) & (yy < 145) & (xx > 80) & (xx < 129)] = seg.WH; F[113, 80:131] = seg.K
    F[145, 79:131] = seg.K; F[146, 79:131][F[147, 79:131] < 0] = -1; F[114:145, 129] = seg.K; F[114:145, 130] = FLIPSH; F[114:146, 131] = seg.K
    hand = paste(F, round_hand(raw), 105, 87)
    # 下ろした手: 立ち姿の主人公の丸い手を、袖口の下につける
    B, _, _ = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])
    m = np.zeros(B.shape, bool); m[138:157, 153:176] = True
    pal = np.isin(B, (seg.SK, seg.SKS, seg.WH)) & m; best = max(qc._components(pal, 1), key=len); fill = np.zeros_like(m)
    for q in best: fill[q] = True
    grow = fill | layers.nb4(fill); grow |= layers.nb4(grow); grow &= fill | (B == seg.K)
    old = (yy > 143) & (yy < 156) & (xx > 153) & (skin | (F == seg.K)); F[old & (xx > 155)] = -1
    F[143, 153:164] = seg.K; F[143, 164:167] = seg.SK                # 袖口の下の線
    dy, dx = 4, -2
    for y, x in zip(*np.where(grow)):
        if y + dy >= 144: F[y + dy, x + dx] = B[y, x]
    F = bm.outline(F); tidy(F); F[qc.holes(F)] = seg.K               # 髪の毛先の間に残った1ドットの抜けは線に
    eyes_front(F)
    H = np.full(F.shape, -1); H[hand] = F[hand]; return F, H

def build(out_dir):
    W, raw = build_write(); G, H = build_show(raw); os.makedirs(out_dir, exist_ok=True)
    for name, F in (('write', W), ('show', G), ('hand', H)):
        r = seg.export(F, PAL, os.path.join(out_dir, 'hero_flip_%s.png' % name))
        q = '' if name == 'hand' else ' 穴 %d / トゲ %d / 線の途切れ %d' % (int(qc.holes(F).sum()), int(qc.spurs(F).sum()), qc.bare_fill(F))
        print(name, '書き出し' if r[0] else '幅が足りない(必要幅 %d)' % r[1], q)
    return G

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else bh.OUT)
