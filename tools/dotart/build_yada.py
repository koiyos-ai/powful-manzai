# -*- coding: utf-8 -*-
"""矢田の体ポーズ。主人公の絵を流用し、頭だけ矢田の原画から差し替える(2026-07 承認の矢田と同じ作り方)。
  python3 tools/dotart/build_yada.py
- 胴体・腕・脚は主人公の部位ラベルをそのまま使い、スーツの2色を青で描く(色違い)
- 頭は yada_source.png を部位ラベル化し、顔の幅とあごの位置を主人公に合わせて差し替える(ART_RULES §2 頭の位置・大きさ固定)
- スーツの皺は主人公では靴と同じ暗茶ラベルなので、靴以外の皺を青に置き換えて書き出す
出力: images/px2/yada_<pose>.png (192x192)
"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh

def yada_head(base_hero, frame_hero):
    """矢田の原画を、顔(輪郭で囲まれた肌)の幅とあごの下端が主人公と一致する枠でラベル化し、頭の部分を返す"""
    pal = seg.PAL['yada'][:15]
    hiY = seg.labels_hi(os.path.join(bh.IMG, 'yada_source.png'), pal)
    def face(C):
        m = layers.flood(C, (128, 70), (seg.SK, seg.SKS, seg.CHEEK))
        ys, xs = np.where(m); return xs.min(), xs.max(), ys.max()
    h = face(base_hero)
    frN = seg.fit_frame(hiY); y = face(seg.despeckle(seg.down(hiY, frN)))
    k = (h[1] - h[0] + 1) / (y[1] - y[0] + 1); sN, oxN, oyN = frN; s2 = sN / k
    cx = oxN + ((y[0] + y[1] + 1) / 2) * sN; cy = oyN + (y[2] + 1) * sN
    frY = (s2, cx - ((h[0] + h[1] + 1) / 2) * s2, cy - (h[2] + 1) * s2)
    dY = seg.despeckle(seg.down(hiY, frY))
    figY = layers.Figure(dY)                                   # 部品分けは主人公と同じ規則
    # 頭として使うのは、あごより上で顔とつながっている範囲だけ(靴の暗い部分が「髪」と判定され頭に入っていた)
    head = (figY.P == layers.HEAD) & (np.mgrid[0:seg.CH, 0:seg.CW][0] <= h[2] + 1)
    comps = qc._components(head, 1); head = np.zeros_like(head)
    for p in max(comps, key=len): head[p] = True
    return dY, head, k, frY

def build_base():
    pal = seg.PAL['hero']
    base, frame, hi = seg.segment(os.path.join(bh.IMG, 'hero.png'), pal)
    figH = layers.Figure(base)
    dY, headY, k, frY = yada_head(base, frame)
    yb = base.copy()
    yb[figH.P == layers.HEAD] = -1                             # 主人公の頭を外す
    yb[headY] = dY[headY]                                      # 矢田の頭を置く
    # 頭を差し替えた継ぎ目(首まわり)に閉じた隙間ができたら周りで埋める
    hol = qc.holes(yb) & ~qc.holes(base)
    if hol.any(): yb = layers.nearest_fill(yb, hol, (yb >= 0) & (yb != seg.K))
    return yb, k

def to_yada_colors(C):
    """スーツの皺(靴以外の暗茶)を青い皺に置き換える"""
    out = C.copy(); yy = np.mgrid[0:C.shape[0], 0:C.shape[1]][0]
    out[(C == seg.SHOESH) & (yy < 172)] = seg.CREASE_BLUE
    return out

if __name__ == '__main__':
    yb, k = build_base()
    print('矢田の頭: 顔の幅を主人公に合わせる倍率 %.3f' % k)
    ctx = bh.setup(base_override=yb, drop_face_lines=True)
    C0 = layers.compose(ctx[3])[0]
    print('矢田 base の再現(部品に分解して組み直す): 不一致 %d ドット' % int((C0 != yb).sum()))
    pal = seg.PAL['yada']; os.makedirs(bh.OUT, exist_ok=True); res = {}
    for name in bh.POSES:
        ok, need, C, line, off = bh.build_pose(ctx, name)
        res[name] = (ok, need, to_yada_colors(C))
        if ok and need <= seg.EXPORT_W:
            seg.export(res[name][2], pal, os.path.join(bh.OUT, 'yada_%s.png' % name))
    print('--- 書き出し: ' + ', '.join(n for n, r in res.items() if r[0] and r[1] <= seg.EXPORT_W))
    ng = [n for n, r in res.items() if not r[0]]
    if ng: print('--- 不合格: ' + ', '.join(ng))
    np.save(os.path.join(os.environ.get('DOTART_PREVIEW', '/tmp'), 'yada_poses.npy'), {n: r[2] for n, r in res.items()}, allow_pickle=True)
