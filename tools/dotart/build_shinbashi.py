# -*- coding: utf-8 -*-
"""新橋の体ポーズ(型A: 主人公の体+新橋の頭。ART_RULES §6・2026-12-18 ユーザー指示)。
  python3 tools/dotart/build_shinbashi.py [出力フォルダ]
- 原画 images/parts/shinbashi_source.jpg はユーザーが Gemini で作ったもの(体は主人公の流用。白い背景は自動で除く)
- 頭(髪・顔・耳)だけ原画から取り、顔の大きさを主人公に合わせる。体は主人公の部位ラベルをそのまま使う(体型は普通)
- 服は紺のスーツ・黒のシャツ・青のネクタイ(2026-12-18 ユーザー指示。モデルの写真の衣装)
出力: <出力フォルダ>/shinbashi_<pose>.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh, build_hirakata as bk

SRC = os.path.join(bh.IMG, 'parts', 'shinbashi_source.jpg')
CREASE, SHIRT, SHIRTSH = 15, 16, 17          # 追加ラベル: スーツの皺 / シャツ(黒)とその影
NP = 18
# 原画の色 -> 部位ラベル(原画の色を k-means で分け、どこに出るかを確かめた代表色)
CLS = [((3, 1, 1), seg.K), ((18, 4, 3), seg.K),
       ((40, 32, 26), seg.HAIR), ((56, 44, 37), seg.HAIR), ((72, 56, 48), seg.HAIR), ((103, 73, 66), seg.HAIR),
       ((112, 91, 74), seg.HAIR), ((141, 118, 107), seg.HAIRHI),
       ((254, 207, 167), seg.SK), ((251, 157, 115), seg.SKS), ((255, 149, 136), seg.CHEEK),
       ((254, 254, 255), seg.WH), ((219, 212, 218), seg.WHS), ((198, 193, 227), seg.WHS),
       ((245, 8, 16), seg.SUIT), ((49, 9, 2), seg.SUITSH), ((254, 219, 38), seg.TIE)]
PAL = list(seg.PAL['hero'])
PAL[seg.SUIT] = (46, 58, 100); PAL[seg.SUITSH] = (30, 38, 70)        # 紺のスーツ
PAL[seg.TIE] = (72, 112, 182); PAL[seg.TIESH] = (46, 76, 132)        # 青のネクタイ
PAL[seg.HAIR] = (66, 50, 42); PAL[seg.HAIRHI] = (122, 100, 88)    # 髪は原画の焦げ茶
PAL += [(22, 28, 54), (50, 50, 58), (34, 34, 42)]                     # 皺 / シャツ(黒) / シャツの影

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
    bg = seg.flood(((mx - mn) < 24) & (mn > 228))                  # 白い背景(JPEG のむらを許す)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for c, _ in CLS], np.float32); lm = np.array([l for _, l in CLS])
    lab = lm[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]; lab[~fg] = -1
    return lab

def down(lab, frame):
    """seg.down と同じ多数決(輪郭は34%で採用)。部位ラベルが18種あるだけが違い"""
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

def head_of(base):
    """新橋の頭を、顔の幅と高さ(目〜あご)が主人公に近く(両方の倍率の相乗平均)、あごの下端が主人公と一致する枠で読む"""
    hi = labels_src(); h = bk.face(base)
    frN = seg.fit_frame(hi)
    eyes = [c for c in qc._components(hi[:hi.shape[0] // 2] == seg.WH, 1) if len(c) >= 50]   # 白目(髪の毛先の間の白い点は数えない)
    wr = np.array([y_ for c in eyes for y_, _ in c])
    y = bk.face(down(hi, frN), ((wr.min() + wr.max()) / 2 - frN[2]) / frN[0])
    kw = (h[1] - h[0] + 1) / (y[1] - y[0] + 1); kh = (h[3] - h[2]) / (y[3] - y[2]); k = (kw * kh) ** 0.5
    sN, oxN, oyN = frN; s2 = sN / k
    cx = oxN + ((y[0] + y[1] + 1) / 2) * sN; cy = oyN + (y[3] + 1) * sN
    frY = (s2, cx - ((h[0] + h[1] + 1) / 2) * s2, cy - (h[3] + 1) * s2)
    d = down(hi, frY)
    yy = np.mgrid[0:seg.CH, 0:seg.CW][0]
    head = (d >= 0) & ~np.isin(d, (seg.SUIT, seg.SUITSH, seg.TIE)) & (yy <= h[3] + 1)   # あごより上(肩の上着は除く)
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

def finish(C, fc):
    """シャツの白を黒に(手と靴の光沢・目の白は白のまま)、スーツの皺(主人公では靴と同じ暗茶)を紺の皺に。
    fc=顔(左端・右端・目の高さ・あご)。顔の外(あごより下と、顔の左右=上げた腕の袖口)の白を見る"""
    chin = fc[3]; out = bk.outline_hair(C, chin); yy, xx = np.mgrid[0:out.shape[0], 0:out.shape[1]]
    wh = np.isin(out, (seg.WH, seg.WHS)) & ((yy > chin) | (xx < fc[0]) | (xx > fc[1]))
    for comp in qc._components(wh, 1):
        cs = set(comp)
        nb = [out[y_ + a, x_ + b] for y_, x_ in comp for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)) if (y_ + a, x_ + b) not in cs]
        if {seg.SHOE, seg.SHOESH} & set(nb): continue                               # 靴の光沢
        if not {seg.SUIT, seg.SUITSH} & set(nb) and sum(v in (seg.SK, seg.SKS) for v in nb) > 0.6 * len(nb):
            continue                                                                # 手の光沢(まわりがほぼ肌で、上着に触れない)。襟・袖口は肌に触れても黒くする
        for pt in comp: out[pt] = SHIRT if out[pt] == seg.WH else SHIRTSH
    out[(out == seg.SHOESH) & (yy < 172)] = CREASE
    return out

if __name__ == '__main__':
    out_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    b, k = build_base()
    print('新橋の頭: 顔の大きさを主人公に合わせる倍率 %.3f' % k)
    fc = bk.face(seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])[0])
    ctx = bh.setup(base_override=b, drop_face_lines=True)
    os.makedirs(out_dir, exist_ok=True); done = []; ng = []
    for name in bh.POSES:
        ok, need, C, line, off = bh.build_pose(ctx, name, quiet=True)
        if not ok: ng.append(name); print(line); continue
        r = seg.export(finish(C, fc), PAL, os.path.join(out_dir, 'shinbashi_%s.png' % name))
        (done if r[0] else ng).append(name)
    print('--- 書き出し: ' + ', '.join(done))
    if ng: print('--- 不合格・はみ出し: ' + ', '.join(ng))
