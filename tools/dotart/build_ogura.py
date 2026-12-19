# -*- coding: utf-8 -*-
"""小倉の体ポーズ(2026-12-19 ユーザーの原画。ART_RULES §6)。
  python3 tools/dotart/build_ogura.py [出力フォルダ]
- 原画 images/parts/ogura_source.jpg はユーザーが Gemini で作ったもの。黒いキャップ・黒縁の眼鏡・グレーのコート・
  クリーム色のセーター・黒いズボンと靴。体の輪郭は主人公の原画と同じ(Gemini が主人公の体のまま服を描き替えた)
- 作り方: 主人公の体で10ポーズを組み(腕の動かし方・検査は主人公と同じ)、動かない所(頭・胴・脚・下ろしたままの腕)は
  原画のドットに置き換える。動かした腕は主人公の腕の形のまま、袖をコートの色にして袖口の白を消す。
  上げた腕の下に見える胴は、まわりのコートの色で埋める
- Gemini の原画の枠(元の主人公の原画と同じ体)からドットへの対応は、主人公の表情原画(同じ枠)を主人公のドットに
  重ねて測った値(体の一致率 98%)
出力: <出力フォルダ>/ogura_<pose>.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh

SRC = os.path.join(bh.IMG, 'parts', 'ogura_source.jpg')
FRAME_G = (6.0328, -387.234, 70.074)       # Gemini の原画(768x1290)→ ドット(作業座標)
# 追加ラベル
COATHI, COATDK, PANTS, PANTSSH, PANTSHI, CAP, CAPSH, CAPHI, SWT, SWTSH = range(15, 25)
NP = 25
PAL = list(seg.PAL['hero'])
PAL[seg.HAIR] = (58, 48, 44); PAL[seg.HAIRHI] = (96, 82, 76)            # 眉ともみあげ(焦げ茶がかった黒)
PAL[seg.SUIT] = (114, 114, 116); PAL[seg.SUITSH] = (80, 79, 83)         # コート
PAL += [(160, 159, 158), (54, 53, 57),                                    # コートの明るい所 / 襟の影・ボタン
        (56, 55, 60), (31, 30, 35), (92, 92, 98),                         # ズボンと靴 / その影 / 光
        (47, 50, 56), (26, 26, 30), (104, 108, 116),                      # キャップ / つば・影 / 光
        (246, 238, 215), (212, 197, 168)]                                 # セーター / その影
# 原画の色(k-means の代表色)-> 仮の分類。場所で部位ラベルに直す(下の labels_src)
CLS = [((1, 1, 2), 'k'), ((9, 3, 3), 'k'), ((27, 3, 2), 'k'), ((15, 14, 16), 'k'),
       ((26, 26, 30), 'd1'), ((31, 30, 35), 'd1'), ((39, 38, 38), 'd3'), ((47, 50, 56), 'cap'), ((57, 55, 57), 'mid'),
       ((79, 78, 81), 'g79'), ((114, 114, 114), 'g114'), ((116, 116, 117), 'g114'), ((165, 163, 161), 'g165'),
       ((70, 32, 19), 'iris'), ((109, 71, 55), 'iris'), ((157, 114, 95), 'iris'),
       ((248, 155, 117), 'sks'), ((254, 206, 167), 'sk'), ((249, 208, 174), 'sk'),
       ((248, 233, 212), 'cream'), ((254, 254, 255), 'cream'), ((209, 189, 165), 'creamsh'), ((204, 203, 220), 'whs')]

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32); mx, mn = a.max(2), a.min(2)
    bg = seg.flood(((mx - mn) < 24) & (mn > 228))                  # 白い背景(JPEG のむらを許す)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for c, _ in CLS], np.float32); names = [n for _, n in CLS]
    idx = ((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)
    cls = np.array(names, object)[idx]
    H, W = idx.shape; yy, xx = np.mgrid[0:H, 0:W]
    lab = np.full((H, W), -1)
    g114 = (cls == 'g114') & (yy > 700)
    hem = np.full(W, 1040)                                         # コートの裾(列ごと。グレーの下端)
    for x in range(W):
        ys = np.where(g114[700:1060, x])[0]
        if len(ys): hem[x] = 700 + ys.max()
    pants = yy > hem[None, :] + 3
    head = yy < 688
    sweater = (xx > 320) & (xx < 450) & (yy < 800) & ~head
    blush = (yy > 560) & (yy < 640) & ((np.abs(xx - 215) < 60) | (np.abs(xx - 548) < 60))
    def put(m, v): lab[fg & m & (lab < 0)] = v
    c = lambda n: cls == n
    put(c('k'), seg.K)
    # 頭
    put(head & np.isin(cls, ['d1']) & (yy < 450), CAPSH)
    put(head & c('cap') & (yy < 450), CAP)
    put(head & c('d3') & (((xx < 185) | (xx > 580)) & (yy < 500) | (yy < 445)), seg.HAIR)   # もみあげ
    put(head & c('mid') & (yy >= 380) & (yy < 470), seg.HAIR)                              # 眉
    put(head & c('mid') & (yy < 380), CAP)
    put(head & np.isin(cls, ['g79', 'g114', 'g165']) & (yy < 400), CAPHI)
    put(head & np.isin(cls, ['d1', 'd3', 'cap', 'mid']), seg.K)                            # 眼鏡の枠
    put(head & np.isin(cls, ['g79', 'iris']), seg.EYE)
    put(head & np.isin(cls, ['g114', 'g165', 'whs']), seg.WHS)
    put(head & c('sks') & blush, seg.CHEEK)
    put(head & c('sks'), seg.SKS)
    put(head & c('sk'), seg.SK)
    lens = (yy > 440) & (yy < 570) & (xx > 170) & (xx < 610)        # 眼鏡の内側(白目・黒目の光)
    put(head & lens & np.isin(cls, ['cream', 'creamsh']), seg.WH)
    put(head & np.isin(cls, ['cream', 'creamsh']), seg.SK)                                 # 耳のふちの明るい所は肌
    # 体
    put(~head & pants & np.isin(cls, ['g79', 'g114', 'g165']), PANTSHI)
    put(~head & pants & np.isin(cls, ['mid', 'cap', 'd3']), PANTS)
    put(~head & pants & c('d1'), PANTSSH)
    put(~head & sweater & c('cream'), SWT)
    put(~head & sweater & c('creamsh'), SWTSH)
    put(~head & c('g114'), seg.SUIT)
    put(~head & c('g79'), seg.SUITSH)
    put(~head & c('g165'), COATHI)
    put(~head & np.isin(cls, ['mid', 'cap', 'd3', 'd1']), COATDK)
    put(~head & c('sks'), seg.SKS)
    put(~head & c('sk'), seg.SK)
    put(~head & np.isin(cls, ['cream', 'whs']), seg.WH)
    put(~head & c('creamsh'), seg.SKS)
    put(fg, seg.K)                                                 # 残り(茶の小さな点など)は線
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

TO_HERO = {CAP: seg.HAIR, CAPSH: seg.HAIR, CAPHI: seg.HAIRHI, COATHI: seg.SUIT, COATDK: seg.SUITSH,
           PANTS: seg.SUIT, PANTSSH: seg.SUITSH, PANTSHI: seg.SUIT, SWT: seg.TIE, SWTSH: seg.TIESH}
def to_hero(C):
    out = C.copy()
    for a, b in TO_HERO.items(): out[C == a] = b
    return out

def build_base():
    """主人公の体に小倉の頭を載せたもの(ポーズを組む土台)と、小倉の原画のドット O"""
    base, frame, hi = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])
    figH = layers.Figure(base)
    O = down(labels_src(), FRAME_G)
    yy = np.mgrid[0:seg.CH, 0:seg.CW][0]
    chin = int(np.where((figH.P == layers.HEAD) & (base != seg.K))[0].max())
    head = (O >= 0) & (yy <= chin + 1) & ~np.isin(O, (seg.SUIT, seg.SUITSH, COATHI, COATDK, SWT, SWTSH))
    comps = qc._components(head, 1); head = np.zeros_like(head)
    for p in max(comps, key=len): head[p] = True
    b = base.copy(); b[figH.P == layers.HEAD] = -1; b[head] = to_hero(O)[head]
    hol = qc.holes(b) & ~qc.holes(base)
    if hol.any(): b = layers.nearest_fill(b, hol, (b >= 0) & (b != seg.K))
    return b, O, figH

def near_clear(C, r=2):
    """透明から r ドット以内"""
    m = C < 0
    for _ in range(r): m = m | layers.nb4(m)
    return m

def dress(C, Pm, b, O, figH, moved):
    """主人公の体で組んだポーズ C を小倉の服にする"""
    F = C.copy()
    mv = np.isin(Pm, moved) if moved else np.zeros(C.shape, bool)
    static = (C == b) & ~mv & (C >= 0)
    sil = (C == seg.K) & near_clear(C, 1)                          # 主人公の体のシルエットの線はそのまま(原画と1ドットずれる所がある)
    tr = static & (O >= 0) & ~sil
    F[tr] = O[tr]
    # 上げた腕の下に見える胴: 線(シルエットの縁)は残し、塗りはまわりのコートの色で
    unc = ~mv & (C != b) & (C >= 0) & (Pm != layers.HEAD)
    keep = (C == seg.K) & near_clear(C, 2)
    fillm = unc & ~keep
    if fillm.any():
        src = static & np.isin(F, (seg.SUIT, seg.SUITSH, COATHI)) & (figH.P == layers.BODY)
        F = layers.nearest_fill(F, fillm, src)
    # 動かした腕: 袖口の白を袖の色に(拳の光は残す)、袖口と袖の間の線を消す
    if mv.any():
        wh = mv & np.isin(F, (seg.WH, seg.WHS)); cuff = np.zeros(C.shape, bool)
        for comp in qc._components(wh, 1):
            cs = set(comp)
            nb = [F[y + a, x + c] for y, x in comp for a, c in ((-1, 0), (1, 0), (0, -1), (0, 1)) if (y + a, x + c) not in cs]
            if sum(v in (seg.SK, seg.SKS) for v in nb) > 0.6 * len(nb): continue
            for p in comp: cuff[p] = True
        F[cuff] = seg.SUIT
        zone = cuff.copy()
        for _ in range(2): zone = zone | layers.nb4(zone)
        for _ in range(2):
            coat = np.isin(F, (seg.SUIT, seg.SUITSH))
            ud = np.zeros(C.shape, bool); lr = np.zeros(C.shape, bool)
            ud[1:-1] = coat[:-2] & coat[2:]; lr[:, 1:-1] = coat[:, :-2] & coat[:, 2:]
            sk = layers.nb4(np.isin(F, (seg.SK, seg.SKS)))
            seam = mv & zone & (F == seg.K) & (ud | lr) & ~near_clear(F, 1) & ~sk
            F[seam] = seg.SUIT
    F[(F >= 0) & (F != seg.K) & layers.nb4(F < 0)] = seg.K        # 透明に接する塗りは線に(シルエットは必ず線で閉じる)
    return F

def build(out_dir):
    b, O, figH = build_base()
    ctx = bh.setup(base_override=b, drop_face_lines=True)
    fig = ctx[3]
    os.makedirs(out_dir, exist_ok=True); done = []; ng = []; res = {}
    for name in bh.POSES:
        ok, need, C, line, off = bh.build_pose(ctx, name, quiet=True)
        if not ok: ng.append(name); print(line); continue
        dl, dr = bh.POSES[name]; pose = {}
        sl = bh.arm_spec(ctx, 'L', dl, off); sr = bh.arm_spec(ctx, 'R', None if dr is None else -dr, off)
        if sl: pose['L'] = sl
        if sr: pose['R'] = sr
        C2, Pm, src = layers.compose(fig, pose)
        assert (C2 == C).all()
        moved = [fig.arm[s]['part'] for s in pose]
        F = dress(C, Pm, b, O, figH, moved)
        # 着せ替えの後にもう一度検査(穴・トゲ・線の途切れ。二重線は元絵どうしの差で出るので数だけ見る)
        hol = qc.holes(F) & ~qc.holes(b); sp = qc.spurs(F) & ~qc.spurs(O) & ~qc.spurs(C); bare = qc.bare_fill(F)
        flag = '' if not hol.any() and not sp.any() and bare == 0 else '  着せ替え後: 穴 %d / トゲ %d / 線の途切れ %d' % (int(hol.sum()), int(sp.sum()), bare)
        r = seg.export(F, PAL, os.path.join(out_dir, 'ogura_%s.png' % name))
        print('%-8s %s%s' % (name, line.split()[1] if line else '', flag))
        (done if r[0] and not flag else ng).append(name); res[name] = F
    print('--- 書き出し: ' + ', '.join(done))
    if ng: print('--- 要確認・不合格: ' + ', '.join(ng))
    return res

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else bh.OUT)
