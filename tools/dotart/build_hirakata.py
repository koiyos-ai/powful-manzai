# -*- coding: utf-8 -*-
"""枚方の体ポーズ(型A: 主人公の体+枚方の頭。ART_RULES §6・2026-12-17 ユーザー決定)。
  python3 tools/dotart/build_hirakata.py [出力フォルダ]
- 原画 images/parts/hirakata_source.png はユーザーが Gemini で作ったもの(背景の市松は自動で除く)
- 頭(髪・顔・眼鏡)だけ原画から取り、顔の大きさを主人公に合わせる。体は主人公の部位ラベルをそのまま使う
- スーツは紫、眼鏡は銀縁(CHARACTERS 4.1)。ネクタイは外して白いTシャツにする(2026-12-17 ユーザー指示)
出力: <出力フォルダ>/hirakata_<pose>.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh

SRC = os.path.join(bh.IMG, 'parts', 'hirakata_source.png')
GL, CREASE = 15, 16                       # 追加ラベル: 眼鏡 / スーツの皺(紫)
NP = 17
# 原画の色 -> 部位ラベル(原画の色を k-means で分けて目で確かめた代表色)
CLS = [((2, 1, 1), seg.K), ((18, 7, 10), seg.K), ((51, 50, 47), seg.HAIR), ((31, 29, 26), seg.HAIR),
       ((107, 104, 103), seg.HAIRHI), ((249, 199, 156), seg.SK), ((212, 148, 118), seg.SKS), ((232, 150, 130), seg.CHEEK),
       ((254, 254, 253), seg.WH), ((178, 171, 166), seg.WHS),
       ((91, 53, 99), seg.SUIT), ((94, 55, 102), seg.SUIT), ((82, 47, 89), seg.SUIT), ((70, 35, 77), seg.SUIT),
       ((136, 100, 138), seg.SUIT), ((58, 25, 65), seg.SUITSH), ((36, 3, 43), seg.SUITSH),
       ((90, 76, 67), GL), ((239, 221, 203), GL), ((200, 165, 110), GL)]
PAL = list(seg.PAL['hero']); PAL[seg.SUIT] = (118, 64, 146); PAL[seg.SUITSH] = (70, 30, 96)
PAL += [(150, 156, 172), (50, 20, 70)]

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
    bg = seg.flood(((mx - mn) < 18) & (mn > 185))                  # 白と灰色の市松(焼き込み)
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for c, _ in CLS], np.float32); lm = np.array([l for _, l in CLS])
    lab = lm[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]; lab[bg] = -1
    return lab

def down(lab, frame):
    """seg.down と同じ多数決。眼鏡の枠は細線なので、輪郭と同じく一定の割合で採用する"""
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
            if cnt[GL + 1] >= n * 0.25: res[cy, cx] = GL; continue
            cnt[0] = 0; res[cy, cx] = cnt.argmax() - 1
    return seg.despeckle(res)

def face(C, ey=None):
    """顔の肌(目の少し下の中央から塗りつぶし)の 左端・右端・目の高さ・下端(あご)。
    顔の上端は眼鏡や前髪で途切れるので、高さは「目〜あご」で測る。ey=目の高さ(省略時は白目の行から)"""
    if ey is None: ey = float(np.median(np.where(C[:110] == seg.WH)[0]))
    cand = [(x, y) for y in range(0, 120) for x in range(110, 146) if C[y, x] == seg.SK]
    seed = min(cand, key=lambda p: abs(p[1] - (ey + 8)) + abs(p[0] - 128))
    m = layers.flood(C, seed, (seg.SK, seg.SKS, seg.CHEEK)); ys, xs = np.where(m)
    return xs.min(), xs.max(), ey, ys.max()

def head_of(base):
    """枚方の頭を、顔の幅と高さ(目〜あご)が主人公に近く(両方の倍率の相乗平均)、あごの下端が主人公と一致する枠で読む"""
    hi = labels_src(); h = face(base)
    frN = seg.fit_frame(hi)
    wr = np.where((hi[:hi.shape[0] // 2] == seg.WH).any(1))[0]          # 白目の行(原画の解像度で測る。ドットでは眼鏡に埋もれる)
    y = face(down(hi, frN), ((wr.min() + wr.max()) / 2 - frN[2]) / frN[0])
    kw = (h[1] - h[0] + 1) / (y[1] - y[0] + 1); kh = (h[3] - h[2]) / (y[3] - y[2]); k = (kw * kh) ** 0.5
    sN, oxN, oyN = frN; s2 = sN / k
    cx = oxN + ((y[0] + y[1] + 1) / 2) * sN; cy = oyN + (y[3] + 1) * sN
    frY = (s2, cx - ((h[0] + h[1] + 1) / 2) * s2, cy - (h[3] + 1) * s2)
    d = down(hi, frY)
    yy = np.mgrid[0:seg.CH, 0:seg.CW][0]
    head = (d >= 0) & ~np.isin(d, (seg.SUIT, seg.SUITSH)) & (yy <= h[3] + 1)   # あごより上(肩の上着は除く)
    comps = qc._components(head, 1); head = np.zeros_like(head)
    for p in max(comps, key=len): head[p] = True
    return d, head, k

def build_base():
    base, frame, hi = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])
    figH = layers.Figure(base)
    d, head, k = head_of(base)
    b = base.copy(); b[figH.P == layers.HEAD] = -1; b[head] = d[head]
    hol = qc.holes(b) & ~qc.holes(base)
    if hol.any(): b = layers.nearest_fill(b, hol, (b >= 0) & (b != seg.K))
    return b, k

def tshirt(C):
    """ネクタイとシャツの襟の線を消して、襟の間を白いTシャツにする(体の中心付近・胸の高さだけ)"""
    out = C.copy(); c = seg.XO + seg.SPEC_W // 2
    shirt = (seg.WH, seg.WHS, seg.TIE, seg.TIESH)
    for y in range(106, 130):
        row = out[y]; xs = [x for x in range(c - 16, c + 16) if row[x] in shirt]
        if not xs: continue
        x0, x1 = min(xs), max(xs)
        for x in range(x0, x1 + 1):
            if row[x] in (seg.TIE, seg.TIESH, seg.WHS): row[x] = seg.WH
            elif row[x] == seg.K:                                  # 襟とネクタイの線(左右とも白に挟まれた線)
                l = x
                while l > x0 and row[l] == seg.K: l -= 1
                r = x
                while r < x1 and row[r] == seg.K: r += 1
                if row[l] in shirt and row[r] in shirt: row[x] = seg.WH
    top = [y for y in range(104, 112) if (out[y, c - 3:c + 4] == seg.WH).any()]
    if top: out[top[0], c - 6:c + 7][out[top[0], c - 6:c + 7] == seg.WH] = seg.WHS   # 首まわりの影
    return out

def outline_hair(C, chin):
    """髪の外周(背景に接するドット)を輪郭にする。髪の毛先が背景に直接溶けないように"""
    out = C.copy()
    for y in range(1, chin):
        for x in range(1, seg.CW - 1):
            if C[y, x] in (seg.HAIR, seg.HAIRHI) and -1 in (C[y-1, x], C[y+1, x], C[y, x-1], C[y, x+1]):
                out[y, x] = seg.K
    return out

def finish(C, chin):
    out = tshirt(outline_hair(C, chin)); yy = np.mgrid[0:out.shape[0], 0:out.shape[1]][0]
    out[(out == seg.SHOESH) & (yy < 172)] = CREASE                 # スーツの皺(主人公では靴と同じ暗茶)を紫に
    return out

if __name__ == '__main__':
    out_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    b, k = build_base()
    print('枚方の頭: 顔の大きさを主人公に合わせる倍率 %.3f' % k)
    chin = face(seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])[0])[3]
    ctx = bh.setup(base_override=b, drop_face_lines=True)
    os.makedirs(out_dir, exist_ok=True); done = []; ng = []
    for name in bh.POSES:
        ok, need, C, line, off = bh.build_pose(ctx, name, quiet=True)
        if not ok: ng.append(name); print(line); continue
        r = seg.export(finish(C, chin), PAL, os.path.join(out_dir, 'hirakata_%s.png' % name))
        (done if r[0] else ng).append(name)
    print('--- 書き出し: ' + ', '.join(done))
    if ng: print('--- 不合格・はみ出し: ' + ', '.join(ng))
