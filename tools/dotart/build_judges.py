# -*- coding: utf-8 -*-
"""M-1決勝の審査員のバストアップ(2026-12-19 ユーザーの原画。ART_RULES §6)。
  python3 tools/dotart/build_judges.py [出力フォルダ]
- 2026-12-19 ユーザー指示「審査員らはバストアップのみでOK。表情もポーズも不要。ドット絵加工するのみでよい」。
  台本の【演出:〇〇のドット絵(アップ)】(SCRIPTS S-23 審査員発表)に使う絵。
- 原画は Gemini で作った胸から上の絵(864x1152・白い背景)。頭の大きさ(髪の上端〜あご)を立ち絵の主人公と
  同じ約102ドットにそろえ(1ドット=原画の6.5px)、頭のてっぺんを y=4、顔の中心を体の中心(書き出し x=96)に置く。
  下は全員 y=BOTTOM で水平に切る(切り口には線を引かない)。
- 梅田一志: ほうれい線(目頭の下の薄い橙の短い線)を「やや濃く大きく」(2026-12-19 ユーザー指示)。
  形は原画の線をそのまま使い、上の端(目頭側)を中心に FOLD_SCALE 倍に広げ、色を濃くする。
- 鵠沼美代子: 「首も短く。短くというより他のキャラのように肩からすぐ顔に」(2026-12-19 ユーザー指示)。
  あごの下(原画 y=NECK_CUT)で絵を上下に分け、体の側を NECK_UP px 持ち上げて肩をあごの高さに。
  あごの下に残る首の肌は、中に着ている黒い服の色で埋める。ほうれい線(細い茶色の線)は縮小で消えるので、
  原画の線をそのままドットに写す。
出力: <出力フォルダ>/judge_<id>.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, layers, build_hero as bh

S = 6.5            # 原画px / ドット
TOP = 4            # 頭のてっぺんの行
BOTTOM = 141       # この行まで描く(その下は切る。鵠沼の原画の下端の線より上)
CX = 128           # 顔の中心(作業座標。書き出しでは x=96)
FOLD_SCALE = 1.5   # 梅田のほうれい線を広げる倍率
NECK_CUT, NECK_UP = 805, 39   # 鵠沼: あごの下で分ける行(原画)/ 体を持ち上げる量(原画px=6ドット)

# 色(原画の k-means の代表色)。名前が k で始まるものは線(K)として扱う
JUDGES = {
    'umeda': dict(
        name='梅田一志', src='umeda_source.jpg', cx=431, top=140,
        pal=[('k', (2, 1, 1)), ('k', (2, 3, 10)), ('k', (20, 4, 1)), ('k', (13, 15, 27)), ('k', (29, 31, 44)),
             ('suitdk', (32, 37, 65)), ('brow_dk', (62, 35, 18)), ('suit', (48, 57, 88)), ('tiedk', (56, 60, 60)),
             ('tie', (88, 83, 69)), ('tiehi', (112, 116, 120)), ('hairsh', (194, 154, 92)), ('shirtsh', (157, 171, 203)),
             ('hairmid', (206, 166, 122)), ('cheek', (253, 151, 137)), ('sks', (250, 158, 115)), ('sk2', (249, 179, 141)),
             ('whs', (204, 204, 219)), ('hair', (237, 207, 135)), ('skmid', (238, 202, 165)), ('sk', (254, 206, 165)),
             ('hairhi', (253, 234, 189)), ('shirt', (229, 239, 252)), ('wh', (252, 252, 250))],
        # ほうれい線: 原画で線のある範囲(x0, y0, x1, y1)と、広げる中心(線の上の端=目頭側)
        folds=[((330, 628, 380, 662), (372, 637)), ((488, 628, 532, 662), (495, 638))],
        fold_color=(222, 122, 88)),
    'kugenuma': dict(
        name='鵠沼美代子', src='kugenuma_source.jpg', cx=428, top=120,
        pal=[('k', (4, 1, 2)), ('k', (23, 2, 2)), ('innerdk', (26, 25, 25)), ('hairdk', (57, 15, 9)), ('inner', (51, 49, 48)),
             ('hairdk2', (94, 45, 35)), ('hair2', (116, 44, 33)), ('redsh', (179, 23, 28)), ('hair3', (134, 59, 42)),
             ('innerhi', (85, 82, 79)), ('red2', (210, 37, 41)), ('red', (236, 36, 40)), ('hair4', (150, 78, 55)),
             ('hair', (171, 81, 51)), ('hairhi2', (197, 110, 80)), ('pearlsh', (157, 131, 123)), ('redhi', (244, 97, 101)),
             ('hairhi', (226, 141, 106)), ('sks', (239, 161, 135)), ('pearl', (202, 193, 189)), ('sk2', (244, 190, 166)),
             ('sk', (254, 221, 193)), ('wh', (251, 250, 248))],
        folds_copy=((320, 660, 545, 745), 170),   # ほうれい線: 範囲と、線とみなす明るさの上限
        fold_color=(130, 74, 54)),
}

def palette(cfg):
    """原画の代表色 -> ラベル。0=線(K)。代表色の並びと同じ順でラベルを振り、k は 0 にまとめる"""
    pal = [cfg['pal'][0][1]]; lab_of = []; names = {}
    for nm, c in cfg['pal']:
        if nm.startswith('k'): lab_of.append(0); continue
        names[nm] = len(pal); lab_of.append(len(pal)); pal.append(c)
    return pal, np.array(lab_of), names

def labels_src(cfg):
    im = Image.open(os.path.join(bh.IMG, 'parts', cfg['src'])).convert('RGB'); a = np.asarray(im).astype(np.int32)
    mx, mn = a.max(2), a.min(2)
    bg = seg.flood(((mx - mn) < 24) & (mn > 228))                     # 白い背景(JPEG のむらを許す)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for _, c in cfg['pal']], np.float32)
    pal, lab_of, names = palette(cfg)
    lab = lab_of[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]
    lab[~fg] = -1
    return lab, a, pal, names

def frame(cfg):
    return (S, cfg['cx'] - CX * S, cfg['top'] - TOP * S)

def lift_body(lab, names):
    """鵠沼: あごの下で分け、体を NECK_UP 持ち上げる(頭が上に重なる)。体の側の肌(首)は中の黒い服の色に"""
    head = lab.copy(); head[NECK_CUT:] = -1
    body = np.full_like(lab, -1); body[:-NECK_UP] = lab[NECK_UP:]; body[:NECK_CUT - NECK_UP] = -1
    skin = np.isin(body, [names['sk'], names['sk2'], names['sks']])
    body[skin] = names['inner']
    out = body.copy(); out[head >= 0] = head[head >= 0]
    return out

def fold_mask_umeda(a, cfg, fr):
    """梅田のほうれい線: 原画の線(肌より赤みの強い橙)を、上の端を中心に FOLD_SCALE 倍に広げてドットへ"""
    s, ox, oy = fr; out = np.zeros((seg.CH, seg.CW), bool)
    for (x0, y0, x1, y1), (ax, ay) in cfg['folds']:
        reg = a[y0:y1, x0:x1]
        line = (reg[:, :, 0] - reg[:, :, 2] > 110) & (reg[:, :, 1] < 175)   # 線(肌は g≈206・頬は範囲外)
        ys, xs = np.where(line); ys = ys + y0; xs = xs + x0
        cov = np.zeros((seg.CH, seg.CW))
        # 広げた線を細かく打って、ドットごとの面積(原画px換算)を数える
        for dy in np.linspace(-0.5, 0.5, 3):
            for dx in np.linspace(-0.5, 0.5, 3):
                X = ax + (xs + dx - ax) * FOLD_SCALE; Y = ay + (ys + dy - ay) * FOLD_SCALE
                cx = ((X - ox) / s).astype(int); cy = ((Y - oy) / s).astype(int)
                np.add.at(cov, (cy, cx), FOLD_SCALE ** 2 / 9)
        out |= cov >= s * s * 0.22
    return out

def fold_mask_copy(a, cfg, fr):
    """鵠沼のほうれい線: 原画の細い線をそのままドットへ(縮小の多数決では消えるので、面積の割合で拾う)"""
    s, ox, oy = fr; (x0, y0, x1, y1), lmax = cfg['folds_copy']
    reg = a[y0:y1, x0:x1].astype(float); lum = reg @ np.array([0.3, 0.59, 0.11])
    ys, xs = np.where(lum < lmax); ys = ys + y0; xs = xs + x0
    cov = np.zeros((seg.CH, seg.CW))
    np.add.at(cov, (((ys - oy) / s).astype(int), ((xs - ox) / s).astype(int)), 1)
    return cov >= s * s * 0.15

def build_one(jid):
    cfg = JUDGES[jid]; fr = frame(cfg)
    lab, a, pal, names = labels_src(cfg)
    if jid == 'kugenuma': lab = lift_body(lab, names)
    F = seg.despeckle(seg.down(lab, fr, npal=len(pal)))
    F[BOTTOM + 1:] = -1
    # ほうれい線(肌の上だけに置く)
    FOLD = len(pal); pal = pal + [cfg['fold_color']]
    fm = fold_mask_umeda(a, cfg, fr) if 'folds' in cfg else fold_mask_copy(a, cfg, fr)
    skin = np.isin(F, [names[n] for n in ('sk', 'sk2', 'skmid', 'sks') if n in names])
    F[fm & skin] = FOLD
    # 透明に接する塗りは線に(下の切り口は除く)。縁から1ドット飛び出したトゲは取る
    t = F < 0; n = np.zeros_like(t)
    n[1:] |= t[:-1]; n[:, 1:] |= t[:, :-1]; n[:, :-1] |= t[:, 1:]
    below = np.zeros_like(t); below[:-1] = t[1:]; below[BOTTOM] = False        # 切り口の下は数えない
    F[(F >= 0) & (F != seg.K) & (n | below)] = seg.K
    for _ in range(3):
        sp = qc.spurs(F); sp[BOTTOM] = False
        if not sp.any(): break
        F[sp] = -1
    # 髪・耳飾りの鎖・服に囲まれた1〜2ドットの透明(縮小で閉じたすき間)は、まわりの多い色で埋める
    for comp in qc._components(qc.holes(F), 1):
        if len(comp) > 2: continue
        for y, x in comp:
            nb = [F[y + dy, x + dx] for dy, dx in layers.N4 if F[y + dy, x + dx] >= 0]
            F[y, x] = max(set(nb), key=nb.count)
    return F, pal, int(fm.sum()), int((fm & skin).sum())

def bare(F):
    """線の途切れ(透明に接する塗り)。下の切り口の下側は数えない"""
    t = F < 0; n = np.zeros_like(t)
    n[1:] |= t[:-1]; n[:, 1:] |= t[:, :-1]; n[:, :-1] |= t[:, 1:]
    below = np.zeros_like(t); below[:-1] = t[1:]; below[BOTTOM] = False
    return int(((F >= 0) & (F != seg.K) & (n | below)).sum())

def build(out_dir):
    os.makedirs(out_dir, exist_ok=True); ok = True
    for jid, cfg in JUDGES.items():
        F, pal, nf, nfs = build_one(jid)
        hol = qc.holes(F); sp = qc.spurs(F); sp[BOTTOM] = False; nbare = bare(F)
        print('%-10s 穴 %d / トゲ %d / 線の途切れ %d / ほうれい線 %dドット(肌の上 %d) / 色数 %d' %
              (cfg['name'], int(hol.sum()), int(sp.sum()), nbare, nf, nfs, len(set(F[F >= 0].tolist()))))
        r = seg.export(F, pal, os.path.join(out_dir, 'judge_%s.png' % jid))
        print('  書き出し: judge_%s' % jid if r[0] else '  幅が足りない(必要幅 %d)' % r[1])
        ok &= bool(r[0]) and not hol.any() and not sp.any() and nbare == 0
    return ok

if __name__ == '__main__':
    sys.exit(0 if build(sys.argv[1] if len(sys.argv) > 1 else bh.OUT) else 1)
