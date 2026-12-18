# -*- coding: utf-8 -*-
"""表情の顔プレート(ART_RULES §2)。体の画像に同じ座標で重ねる、目・眉まわりだけの画像。
  python3 tools/dotart/build_faces.py
出力: images/px2/face_<キャラ>_<表情>.png (192x192・体と同じキャンバス。変わる部分だけ不透明)
      目を閉じた ‿ の素材(eyes_warai)は「リラックス」として face_<キャラ>_relax.png に書き出す
      (2026-12-18 ユーザー指示。∩ 型の笑顔 face_<キャラ>_warai.png は build_faces_dots.py がこれを返して作る)

素材: images/parts/<キャラ>_noeyes.png(目と眉を消した素顔) + <キャラ>_eyes_<表情>.png(目と眉だけ)。
      いずれも原画と同じキャンバス(主人公=hero.png、矢田=yada_source.png)なので、体と同じ枠でドット化すれば位置が合う。
「通常」は体の画像の顔そのもの(プレート不要)。主人公の eyes_base パーツは左眉が欠けているため使わない。
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh, build_yada as by

EXPRS = ['warai', 'suberi', 'tsukkomi', 'odoroki']           # 素材がある表情(通常=base は体の顔そのもの)
OUT_NAME = {'warai': 'relax'}                                 # 書き出す名前(素材の名前と違うもの)
PARTS = os.path.join(bh.IMG, 'parts')
TMP = os.environ.get('DOTART_PREVIEW', '/tmp')

def expr_dots(char, expr, frame, pal):
    """素顔+目パーツを原画解像度で重ねてからドット化。あわせて目パーツの範囲(ドット)を返す"""
    nb = Image.open(os.path.join(PARTS, '%s_noeyes.png' % char)).convert('RGBA')
    ey = Image.open(os.path.join(PARTS, '%s_eyes_%s.png' % (char, expr))).convert('RGBA')
    nb.alpha_composite(ey)
    bg = Image.new('RGBA', nb.size, (255, 255, 255, 255)); bg.alpha_composite(nb)
    p = os.path.join(TMP, '_face_%s_%s.png' % (char, expr)); bg.convert('RGB').save(p)
    lab = seg.despeckle(seg.down(seg.labels_hi(p, pal), frame))
    a = (np.asarray(ey)[..., 3] > 0).astype(np.int32)           # 目パーツの範囲をドットへ
    part = seg.down(a - (a == 0).astype(np.int32), frame) >= 0
    return lab, part

def face_interior(base):
    """顔の輪郭の内側(輪郭線・髪・耳は含まない)"""
    skin = layers.flood(base, (128, 70), (seg.SK, seg.SKS, seg.CHEEK))
    m = np.zeros_like(skin)
    for y in np.unique(np.where(skin)[0]):
        xs = np.where(skin[y])[0]; m[y, xs.min():xs.max()+1] = True
    return m & (base >= 0)

def plates_for(char, base, frame, pal):
    inner = face_interior(base)
    feat = inner & ~np.isin(base, (seg.SK, seg.SKS, seg.CHEEK))    # 通常の顔の目・眉
    out = {}
    for e in EXPRS:
        lab, part = expr_dots(char, e, frame, pal)
        region = layers.nb4(layers.nb4(part | feat)) & inner          # 目・眉が変わる範囲(この外は体の顔のまま)
        plate = np.where(region, lab, -1)
        out[e] = plate
    return out

def check(char, plate, poses, pal):
    """全ポーズに重ねて検査: 腕と重ならないか / 重ねた結果に元絵にない欠陥がないか"""
    probs = []
    reg = plate >= 0
    for pn, (C, Pm) in poses.items():
        over = reg & np.isin(Pm, (layers.ARM_L, layers.ARM_R))
        if over.any(): probs.append('%s: 腕と%dドット重なる' % (pn, int(over.sum())))
    C, Pm = poses['base']
    comp = C.copy(); comp[reg] = plate[reg]
    dl = qc.new_defects(comp, [C, plate]); sp = qc.spurs(comp) & ~qc.spurs(C)
    if dl: probs.append('二重線 %d' % len(dl))
    if sp.any(): probs.append('トゲ %d' % int(sp.sum()))
    return probs, comp

if __name__ == '__main__':
    os.makedirs(bh.OUT, exist_ok=True)
    results = {}
    for char in ('hero', 'yada'):
        if char == 'hero':
            ctx = bh.setup(); base, frame = ctx[1], seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])[1]
            pal = seg.PAL['hero']; frame_parts = frame
        else:
            yb, k = by.build_base(); ctx = bh.setup(base_override=yb, drop_face_lines=True); base = yb
            pal = seg.PAL['yada']
            hb, hframe, _ = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])
            frame_parts = by.yada_head(hb, hframe)[3]                 # 矢田の頭を合わせた枠(パーツは原画と同じキャンバス)
        poses = {}
        for pn in bh.POSES:
            dl, dr = bh.POSES[pn]; pose = {}
            sl = bh.arm_spec(ctx, 'L', dl); sr = bh.arm_spec(ctx, 'R', None if dr is None else -dr)
            if sl: pose['L'] = sl
            if sr: pose['R'] = sr
            C, Pm, _ = layers.compose(ctx[3], pose); poses[pn] = (C, Pm)
        plates = plates_for(char, base, frame_parts, pal[:15])
        for e, pl in plates.items():
            probs, comp = check(char, pl, poses, pal)
            ok = not probs
            print('%-5s %-9s %s  %s' % (char, e, '合格' if ok else '不合格', ' / '.join(probs) if probs else '変わる範囲 %dドット' % int((pl >= 0).sum())))
            if ok: seg.export(pl, pal, os.path.join(bh.OUT, 'face_%s_%s.png' % (char, OUT_NAME.get(e, e))))
            results[(char, e)] = (pl, ok)
        results[(char, '_poses')] = poses
    np.save(os.path.join(TMP, 'faces.npy'), {('%s|%s' % k): (v if k[1] == '_poses' else v[0]) for k, v in results.items()}, allow_pickle=True)
