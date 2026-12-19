# -*- coding: utf-8 -*-
"""体ポーズ × 表情の全組み合わせを、書き出したPNGファイルそのもので検証する(ゲームが読むのはファイルなので)。
  python3 tools/dotart/verify_combos.py
体の画像に顔プレートを画像として重ね(CSSで重ねるのと同じ)、次を調べる:
  1. 寸法・透明度: 全ファイル192x192、透明度は0か255のみ(半透明があるとCSSの重ね結果がずれる)
  2. 色: 重ねた結果の全ドットがそのキャラのパレットの色(想定外の色が混ざらない)
  3. 腕との重なり: 顔プレートが不透明な場所で、そのポーズの体が立ち姿と同じ(=腕など別の物が顔の前に無い)
  4. 位置: 顔プレートの縁が体の顔とぴったり一致する(ずれて重なると縁で食い違う)
  5. 欠陥: 重ねた結果に二重線・トゲ・閉じた穴・輪郭の無い縁が生まれていない。
     二重線はそのポーズの体を基準に(腕の形は正規)、トゲ・穴・縁は立ち姿を基準に判定する
     (検査対象の体そのものを基準にすると、その体の欠陥まで「元からある形」として許してしまう)
不合格が1つでもあれば終了コード1。
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, build_hero as bh

EXPRS = ['base', 'warai', 'suberi', 'tsukkomi', 'odoroki', 'shinken', 'kuyashii', 'katamayu']   # base = 顔プレートなし(体の顔のまま)
CHARS = ('hero', 'yada')

def load(path):
    a = np.asarray(Image.open(path).convert('RGBA'))
    return a

def to_labels(a, pal):
    """色 -> ラベル(パレットに無い色は -9)"""
    lut = {tuple(c): i for i, c in enumerate(pal)}
    out = np.full(a.shape[:2], -1)
    op = a[..., 3] > 0
    for y, x in zip(*np.where(op)):
        out[y, x] = lut.get(tuple(int(v) for v in a[y, x, :3]), -9)
    return out

def main():
    fails = []; n = 0
    for ch in CHARS:
        pal = seg.PAL[ch]
        bodies = {p: load(os.path.join(bh.OUT, '%s_%s.png' % (ch, p))) for p in bh.POSES}
        faces = {e: load(os.path.join(bh.OUT, 'face_%s_%s.png' % (ch, e))) for e in EXPRS
                 if e != 'base' and os.path.exists(os.path.join(bh.OUT, 'face_%s_%s.png' % (ch, e)))}
        for nm, a in list(bodies.items()) + [('face_' + k, v) for k, v in faces.items()]:
            if a.shape[:2] != (192, 192): fails.append('%s %s: 寸法 %s' % (ch, nm, a.shape[:2]))
            semi = ((a[..., 3] > 0) & (a[..., 3] < 255)).sum()
            if semi: fails.append('%s %s: 半透明 %d' % (ch, nm, semi))
        base_body = bodies['base']; Bb = to_labels(base_body, pal)
        for p, body in bodies.items():
            B = to_labels(body, pal)
            for e in EXPRS:
                if e != 'base' and e not in faces: continue          # そのキャラにまだ無い表情
                n += 1
                comp = Image.fromarray(body.copy())
                if e != 'base':
                    face = faces[e]; comp.alpha_composite(Image.fromarray(face))
                    reg = face[..., 3] > 0
                    # 3. 顔の前に別の物(腕)がある所へプレートを重ねていないか
                    diff = reg & (np.any(body != base_body, axis=2))
                    if diff.any(): fails.append('%s %s+%s: 顔プレートが腕などに %d ドット重なる' % (ch, p, e, int(diff.sum())))
                C = to_labels(np.asarray(comp), pal)
                # 2. 色
                bad = (C == -9).sum()
                if bad: fails.append('%s %s+%s: パレット外の色 %d' % (ch, p, e, bad))
                # 4. 欠陥(体の画像・顔プレートそれぞれに無いもの)
                srcs = [B] + ([to_labels(faces[e], pal)] if e != 'base' else [])
                if e != 'base':                                     # 表情の顔そのもの(立ち姿+プレート)も正規の形
                    fb = Image.fromarray(base_body.copy()); fb.alpha_composite(Image.fromarray(faces[e]))
                    srcs.append(to_labels(np.asarray(fb), pal))
                dl = qc.new_defects(C, srcs)
                ref = [Bb] + srcs[1:]                               # トゲ・穴・縁の基準 = 立ち姿(+表情)
                sp = qc.spurs(C)
                for S_ in ref: sp &= ~qc.spurs(S_)
                hol = qc.holes(C)
                for S_ in ref: hol &= ~qc.holes(S_)
                bare = qc.bare_fill(C) - qc.bare_fill(Bb)
                probs = []
                if e != 'base':                                     # 4. 位置: プレートの縁 = 体の顔
                    reg = faces[e][..., 3] > 0; t = ~reg
                    edge = reg & (np.roll(t, 1, 0) | np.roll(t, -1, 0) | np.roll(t, 1, 1) | np.roll(t, -1, 1))
                    F = to_labels(faces[e], pal)
                    mism = (edge & (F != Bb)).sum() / max(edge.sum(), 1)
                    if mism > 0.05: probs.append('顔プレートの縁が体の顔と %.0f%% 食い違う(位置ずれ)' % (100 * mism))
                if dl: probs.append('二重線 %d' % len(dl))
                if sp.any(): probs.append('トゲ %d' % int(sp.sum()))
                if hol.any(): probs.append('穴 %d' % int(hol.sum()))
                if bare > 0: probs.append('輪郭の無い縁 +%d' % bare)
                if probs: fails.append('%s %s+%s: %s' % (ch, p, e, ' / '.join(probs)))
    print('検証した組み合わせ: %d (キャラ%d × ポーズ%d × 表情%d)' % (n, len(CHARS), len(bh.POSES), len(EXPRS)))
    if fails:
        print('不合格 %d 件:' % len(fails)); [print('  -', f) for f in fails]; return 1
    print('全組み合わせ合格'); return 0

if __name__ == '__main__':
    sys.exit(main())
