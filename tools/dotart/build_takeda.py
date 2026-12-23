# -*- coding: utf-8 -*-
"""竹田の体ポーズ(型A: 主人公の体+竹田の頭。ART_RULES §6・2026-12-17 ユーザー決定)。
  python3 tools/dotart/build_takeda.py [出力フォルダ]
- 原画 images/parts/takeda_source.png はユーザーが Gemini で作った絵のスクリーンショットを切り出したもの
  (背景の紫と、輪郭の外側のにじみは自動で除く)
- 頭(髪・顔・あごひげ)だけ原画から取り、顔の大きさを主人公に合わせる。体は主人公の部位ラベルをそのまま使う
- 服の色は原画に合わせる: 茶のスーツ・水色のシャツ・紺のネクタイ
- 竹田はあごひげがあるので、あごの位置は「ひげの下端」で測る
- 小太り(CHARACTERS 4.2): 胴と脚を横に10ドット広げる(2026-12-17 ユーザー仮決定。試作3案のうち一番太いもの)。
  腕を上げたポーズでは、上げた側の脇腹を少しふくらませる。頭はそのまま
出力: <出力フォルダ>/takeda_<pose>.png (192x192・既定は images/px2)
"""
import os, sys, math, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh

SRC = os.path.join(bh.IMG, 'parts', 'takeda_source.png')
BEARD, CREASE, SHIRT, SHIRTSH = 15, 16, 17, 18   # 追加ラベル: あごひげ / スーツの皺 / シャツ(水色)とその影
NP = 19
HAIRLIKE = -2                                     # 髪かひげか、高さで決める色(仮ラベル)
# 原画の色 -> 部位ラベル(原画の色を k-means で分けて、どこに出るかを目で確かめた代表色)
CLS = [((4, 2, 2), seg.K), ((11, 8, 8), seg.K), ((20, 16, 15), seg.K),
       ((28, 24, 21), seg.HAIR), ((35, 30, 26), seg.HAIR), ((51, 48, 45), seg.HAIR), ((46, 39, 34), HAIRLIKE),
       ((78, 64, 55), HAIRLIKE), ((105, 99, 95), seg.HAIRHI),
       ((251, 197, 152), seg.SK), ((250, 197, 156), seg.SK), ((246, 202, 167), seg.SK), ((246, 210, 181), seg.SK),
       ((220, 192, 170), seg.SK), ((196, 170, 153), seg.SK), ((231, 166, 136), seg.SK),
       ((217, 145, 116), seg.SKS), ((150, 123, 105), seg.SKS), ((172, 147, 131), seg.SKS),
       ((230, 115, 92), seg.CHEEK), ((251, 248, 242), seg.WH), ((237, 225, 212), seg.WH),
       ((101, 120, 159), SHIRT), ((136, 88, 51), seg.SUIT), ((172, 126, 90), seg.SUIT)]   # 最後は上着の明るい面
PAL = list(seg.PAL['hero'])
PAL[seg.SUIT] = (140, 90, 52); PAL[seg.SUITSH] = (98, 58, 30)        # 茶のスーツ
PAL[seg.TIE] = (52, 68, 124); PAL[seg.TIESH] = (32, 40, 84)          # 紺のネクタイ
PAL += [(86, 62, 46), (66, 38, 20), (150, 184, 230), (104, 134, 188)]  # ひげ / 皺 / シャツ / シャツの影

def labels_src():
    im = Image.open(SRC).convert('RGB'); a = np.asarray(im).astype(np.int32)
    bg = seg.flood((a[:, :, 2] - np.maximum(a[:, :, 0], a[:, :, 1])) >= 10)   # 紫の背景と、輪郭の外のにじみ(青みのある色)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True                               # 体以外の小片(透かしの星など)を除く
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for c, _ in CLS], np.float32); lm = np.array([l for _, l in CLS])
    lab = lm[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]; lab[~fg] = -1
    # 髪とひげ: 目より下(耳の中ほどから下)の暗い毛はひげ、それより上は髪
    wr = np.where((lab[:lab.shape[0] // 2] == seg.WH).any(1))[0]; ey = (wr.min() + wr.max()) / 2
    neck = np.where((lab == SHIRT).sum(1) > 40)[0].min()                       # 襟の上端(手の肌を数えないため)
    sk = np.where((lab[:neck] == seg.SK).any(1))[0]; ys = np.mgrid[0:lab.shape[0], 0:lab.shape[1]][0]
    split = ey + 0.25 * (sk.max() - ey)
    low = ys > split
    lab[(lab == HAIRLIKE) & ~low] = seg.HAIR
    lab[np.isin(lab, (HAIRLIKE, seg.HAIR, seg.HAIRHI)) & low] = BEARD
    return lab

def down(lab, frame):
    """seg.down と同じ多数決(輪郭は34%で採用)。部位ラベルが19種あるだけが違い"""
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

def face(C, ey=None, beard=False):
    """顔(肌。beard=True ならあごひげも含む)の 左端・右端・目の高さ・下端(あご)。高さは「目〜あご」で測る"""
    if ey is None: ey = float(np.median(np.where(C[:100] == seg.WH)[0]))
    cand = [(x, y) for y in range(0, 120) for x in range(110, 146) if C[y, x] == seg.SK]
    seed = min(cand, key=lambda p: abs(p[1] - (ey + 8)) + abs(p[0] - 128))
    ok = (seg.SK, seg.SKS, seg.CHEEK) + ((BEARD,) if beard else ())
    m = layers.flood(C, seed, ok); ys, xs = np.where(m)
    return xs.min(), xs.max(), ey, ys.max()

def head_of(base):
    """竹田の頭を、顔の幅と高さ(目〜ひげの下端)が主人公の顔(目〜あご)に近く(両方の倍率の相乗平均)、
    ひげの下端が主人公のあごと一致する枠で読む"""
    hi = labels_src(); h = face(base)
    frN = seg.fit_frame(hi)
    wr = np.where((hi[:hi.shape[0] // 2] == seg.WH).any(1))[0]
    y = face(down(hi, frN), ((wr.min() + wr.max()) / 2 - frN[2]) / frN[0], beard=True)
    kw = (h[1] - h[0] + 1) / (y[1] - y[0] + 1); kh = (h[3] - h[2]) / (y[3] - y[2]); k = (kw * kh) ** 0.5
    sN, oxN, oyN = frN; s2 = sN / k
    cx = oxN + ((y[0] + y[1] + 1) / 2) * sN; cy = oyN + (y[3] + 1) * sN
    frY = (s2, cx - ((h[0] + h[1] + 1) / 2) * s2, cy - (h[3] + 1) * s2)
    d = down(hi, frY)
    yy, xx = np.mgrid[0:seg.CH, 0:seg.CW]; lim = yy <= h[3] + 1                    # あごより上
    core = np.isin(d, (seg.HAIR, seg.HAIRHI, seg.SK, seg.SKS, seg.CHEEK, seg.WH, seg.EYE, BEARD)) & lim
    comps = qc._components(core, 1); core = np.zeros_like(core)
    for p in max(comps, key=len): core[p] = True
    near = core.copy()                                                             # 輪郭は頭に接するものだけ(肩の線を拾わない)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): near |= np.roll(np.roll(core, dy, 0), dx, 1)
    head = core | ((d == seg.K) & near & lim)
    yd = face(np.where(head, d, -1), beard=True)
    d[head & (d == seg.WH) & ((xx < yd[0]) | (xx > yd[1]))] = seg.SK              # 耳の縁の白っぽい色は肌に
    skin = head & np.isin(d, (seg.SK, seg.SKS, seg.CHEEK))
    for comp in qc._components(skin, 1):                                           # 髪の中の小さな肌色の点は髪に
        if len(comp) > 4: continue
        nb = [d[y_ + a, x_ + b] for y_, x_ in comp for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)) if not skin[y_ + a, x_ + b]]
        if nb and all(v in (seg.HAIR, seg.HAIRHI, seg.K) for v in nb):
            for pt in comp: d[pt] = seg.HAIR
    return d, head, k

# 右目(画面の右)の黒目の白い光。原画の右目には無いので、左目と同じ形(横2×縦3)を黒目の同じ側(左上・まぶたのすぐ下)に足す
# (2026-12-18 ユーザー指示「竹田の基本表情の片目がホワイトない。修正」)。作業キャンバスの座標(書き出し画像では x-32)
CATCH_R = [(y, x) for y in (61, 62, 63) for x in (140, 141)]

def build_base():
    base, frame, hi = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])
    figH = layers.Figure(base)
    d, head, k = head_of(base)
    b = base.copy(); b[figH.P == layers.HEAD] = -1; b[head] = d[head]
    hol = qc.holes(b) & ~qc.holes(base)
    if hol.any(): b = layers.nearest_fill(b, hol, (b >= 0) & (b != seg.K))
    assert all(b[pt] == seg.K for pt in CATCH_R), '右目の白い光の位置が黒目から外れている(頭の位置が変わったら直す)'
    for pt in CATCH_R: b[pt] = seg.WH
    return b, k, head

# --- 小太り(2026-12-17 ユーザー仮決定: 横幅+10ドット・腹のふくらみ2ドット)
FAT_COLS = [108, 111, 114, 117, 120]   # 左半分で1列ずつ足す位置(右は鏡像 255-x)。上着の前身ごろ〜脚の中ほど。1か所に固めると影が四角い帯になる
BULGE, BULGE_AT, BULGE_Y = 2, 108, (114, 160)   # 脇腹のふくらみ(最大ドット数・足す位置・胸〜上着の裾)

def widen_row(row, bulge):
    """1行を中心から外へたどり、決めた位置で1列ずつ足す。足す色は左右が同じならその色(縦の線や影を太らせない)。
    bulge = {'L': 左の脇腹のふくらみ, 'R': 右}"""
    out = np.full_like(row, -1)
    for side in ('L', 'R'):
        xs = list(range(127, -1, -1)) if side == 'L' else list(range(128, seg.CW))
        mx = (lambda x: x) if side == 'L' else (lambda x: 255 - x)
        ins = {}
        for x in FAT_COLS: ins[mx(x)] = ins.get(mx(x), 0) + 1
        ins[mx(BULGE_AT)] = ins.get(mx(BULGE_AT), 0) + bulge[side]
        seq = []
        for x in xs:
            seq.append(row[x])
            if ins.get(x):
                l, r = row[x - 1], row[x + 1]
                seq += [l if l == r else row[x]] * ins[x]
        for i, x in enumerate(xs):
            if i < len(seq): out[x] = seq[i]
    return out

# 頭を下げる量(ドット)。ひげの下端だけが襟に触れて左右にすき間が空き、首が浮いて見えたため
# (2026-12-23 ユーザー指示「竹田の首が浮いてるので数ドットのみ顔を下にして」)。表情のプレートも同じだけ下がる
HEAD_DOWN = 3

def fatten(C, Pm, headmask, moved, full=None, down=0):
    """胴(と脚)を横に広げ、腕はそのぶん肩ごと外へずらす。頭はそのまま。
    脇腹のふくらみは腕を動かした側だけ(下ろした腕の側は袖が脇に重なっていて、ふくらませると脇の線が袖に隠れて途切れる)"""
    n = len(FAT_COLS); out = np.full_like(C, -1)
    head = (Pm == layers.HEAD) | (headmask & ~np.isin(Pm, moved))   # 竹田の頭は主人公より幅広く、端が胴や腕の扱いになっている
    body = np.where((Pm == layers.BODY) & ~head, C, -1)
    for y in range(C.shape[0]):
        b = int(round(BULGE * math.sin(math.pi * (y - BULGE_Y[0]) / (BULGE_Y[1] - BULGE_Y[0])))) if BULGE_Y[0] < y < BULGE_Y[1] else 0
        out[y] = widen_row(body[y], {'L': b if layers.ARM_L in moved else 0, 'R': b if layers.ARM_R in moved else 0})
    if full is None: out[head] = C[head]
    for part in (layers.ARM_L, layers.ARM_R):
        m = (Pm == part) & ~head
        if not m.any(): continue
        d = -n if part == layers.ARM_L else n
        ys, xs = np.where(m); out[ys, xs + d] = C[ys, xs]
    if full is not None:                                            # 完成した頭を down だけ下げて重ねる。動かした腕は頭の手前のまま
        arm = np.zeros(C.shape, bool)
        for part in moved:
            ys, xs = np.where((Pm == part) & ~head); arm[ys, xs + (-n if part == layers.ARM_L else n)] = True
        h = np.roll(full, down, 0); put = (h >= 0) & ~arm; out[put] = h[put]
    hol = qc.holes(out) & ~qc.holes(C)                              # 腕の付け根などにできた1ドットの隙間は周りの塗りで埋める
    if hol.any(): out = layers.nearest_fill(out, hol, (out >= 0) & (out != seg.K))
    return out

def pose_parts(ctx, name, off):
    """build_pose が選んだ拳のずらし量で組み直し、部位の図(どのドットが頭・胴・腕か)も得る"""
    dl, dr = bh.POSES[name]; pose = {}
    sl = bh.arm_spec(ctx, 'L', dl, off); sr = bh.arm_spec(ctx, 'R', None if dr is None else -dr, off)
    if sl: pose['L'] = sl
    if sr: pose['R'] = sr
    C, Pm, src = layers.compose(ctx[3], pose)
    moved = [p for p, d in ((layers.ARM_L, dl), (layers.ARM_R, dr)) if d is not None]
    return C, Pm, moved

def outline_hair(C, chin):
    """髪とひげの外周(背景に接するドット)を輪郭にする。毛先が背景に直接溶けないように"""
    out = C.copy()
    for y in range(1, chin + 2):
        for x in range(1, seg.CW - 1):
            if C[y, x] in (seg.HAIR, seg.HAIRHI, BEARD) and -1 in (C[y-1, x], C[y+1, x], C[y, x-1], C[y, x+1]):
                out[y, x] = seg.K
    return out

def finish(C, chin, down=0):
    """服の色: シャツの白を水色に(手と靴の光沢・目の白は白のまま)、スーツの皺(主人公では靴と同じ暗茶)を茶の皺に"""
    out = outline_hair(C, chin + down); yy = np.mgrid[0:out.shape[0], 0:out.shape[1]][0]
    wh = np.isin(out, (seg.WH, seg.WHS)) & (yy > chin)
    for comp in qc._components(wh, 1):
        nb = {out[y_ + a, x_ + b] for y_, x_ in comp for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))}
        if nb & {seg.SK, seg.SKS, seg.SHOE, seg.SHOESH}: continue                 # 手・靴の光沢
        for pt in comp: out[pt] = SHIRT if out[pt] == seg.WH else SHIRTSH
    out[(out == seg.SHOESH) & (yy < 172)] = CREASE
    return out

def head_image(ctx, headmask):
    """立ち姿の頭(髪・顔・耳とその線)だけの絵。-1=頭ではない"""
    off = bh.build_pose(ctx, 'base', quiet=True)[4]; C, Pm, _ = pose_parts(ctx, 'base', off)
    head = (Pm == layers.HEAD) | headmask
    return np.where(~seg.flood(~head), C, -1)

if __name__ == '__main__':
    out_dir = sys.argv[1] if len(sys.argv) > 1 else bh.OUT
    b, k, headmask = build_base()
    print('竹田の頭: 顔の大きさを主人公に合わせる倍率 %.3f' % k)
    chin = face(b, beard=True)[3]
    ctx = bh.setup(base_override=b, drop_face_lines=True)
    os.makedirs(out_dir, exist_ok=True); done = []; ng = []
    full = head_image(ctx, headmask)
    for name in bh.POSES:
        ok, need, C, line, off = bh.build_pose(ctx, name, quiet=True)
        if not ok: ng.append(name); print(line); continue
        C2, Pm, moved = pose_parts(ctx, name, off)
        assert (C2 == C).all()
        F = fatten(C, Pm, headmask, moved, full, HEAD_DOWN)
        sp = qc.spurs(C); sp |= np.roll(sp, HEAD_DOWN, 0)            # 毛先のトゲは頭と一緒に下がる
        bad = int((qc.holes(F) & ~qc.holes(C)).sum()) + int((qc.spurs(F) & ~sp).sum())
        if bad: ng.append(name); print('%-12s 太らせた後に穴・トゲ %d' % (name, bad)); continue
        r = seg.export(finish(F, chin, HEAD_DOWN), PAL, os.path.join(out_dir, 'takeda_%s.png' % name))
        (done if r[0] else ng).append(name)
    print('--- 書き出し: ' + ', '.join(done))
    if ng: print('--- 不合格・はみ出し: ' + ', '.join(ng))
