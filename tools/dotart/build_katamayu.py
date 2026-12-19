# -*- coding: utf-8 -*-
"""主人公の表情「片眉」(右の眉を上げる。2026-12-19 ユーザーの原画)の顔プレート。
  python3 tools/dotart/build_katamayu.py [出力フォルダ]
- 原画 images/parts/hero_mayu_source.png はユーザーが Gemini で作ったもの(主人公の全身。新橋の原画と同じ枠)
- 原画の頭を、顔の幅と高さ(目〜あご)が主人公のドットに合う枠で読み(新橋の頭と同じ合わせ方)、
  顔の中の眉と目だけを主人公の体の顔に置く。目も原画のまま(上げた眉の反対側の目が細い)
- 全10ポーズで腕と重ならないこと・重ねた結果に元絵にない二重線やトゲが出ないことを検査してから書き出す
出力: <出力フォルダ>/face_hero_katamayu.png (192x192)
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh, build_shinbashi as bs, build_faces as bf, expr_mix as em

SRC = os.path.join(bh.IMG, 'parts', 'hero_mayu_source.png')

def build(out_dir):
    ctx = bh.setup(); base = ctx[1]; pal = seg.PAL['hero']
    bs.SRC = SRC
    bs.CLS = bs.CLS + [((80, 70, 68), seg.EYE)]                  # 黒目のふち(灰色がかった茶)
    d, head, k = bs.head_of(base)
    print('原画の頭を主人公の顔に合わせる倍率 %.3f' % k)
    inner = bf.face_interior(base)
    d = np.where(d < 15, d, seg.K)                                 # 体の追加ラベル(顔の中には無い)は使わない
    nb, ne = em.split_features(d, inner)
    # 目と離れた眉は1本99ドットで、split_features の最小の大きさ(100)に届かない。目より上にある40ドット以上の成分を眉に足す
    feat = inner & ~np.isin(d, (seg.SK, seg.SKS, seg.CHEEK)); eye_top = np.where(ne)[0].min()
    for c in qc._components(feat, 40):
        if any(d[p] in (seg.WH, seg.WHS, seg.EYE) for p in c) or np.mean([p[0] for p in c]) >= eye_top: continue
        for p in c: nb[p] = True
    d[nb & (d == seg.EYE)] = seg.HAIR                              # 眉のふちの色は眉
    face = em.compose(base, inner, brows=(d, nb), eyes=(d, ne))
    # 変わった所の周り2ドットまで(em.to_plate は nb4 を2回重ねるので、変化がまばらな所では1ドットおきに抜ける。
    # 見た目は同じだが縁が体の顔と食い違って見えるので、ここでは隙間なく広げる)
    ch = face != base; r1 = ch | layers.nb4(ch); r2 = r1 | layers.nb4(r1)
    plate = np.where(r2 & inner, face, -1)
    poses = {}
    for pn in bh.POSES:
        dl, dr = bh.POSES[pn]; pose = {}
        sl = bh.arm_spec(ctx, 'L', dl); sr = bh.arm_spec(ctx, 'R', None if dr is None else -dr)
        if sl: pose['L'] = sl
        if sr: pose['R'] = sr
        C, Pm, _ = layers.compose(ctx[3], pose); poses[pn] = (C, Pm)
    probs, comp = bf.check('hero', plate, poses, pal)
    print('hero katamayu %s  %s' % ('合格' if not probs else '不合格', ' / '.join(probs) if probs else '変わる範囲 %dドット' % int((plate >= 0).sum())))
    if not probs:
        os.makedirs(out_dir, exist_ok=True)
        seg.export(plate, pal, os.path.join(out_dir, 'face_hero_katamayu.png'))
    return plate, comp

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else bh.OUT)
