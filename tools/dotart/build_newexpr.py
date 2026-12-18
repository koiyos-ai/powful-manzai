"""新規表情の試作(2026-12-01): 3つの作り方を1種類ずつ試す。
  ① 組み合わせ … 真剣  = 通常の目 + ツッコミの眉 (hero / yada)
  ③ 手描き     … 悔しい = 手描きの「><」目 + 涙 + スベリの眉 (hero)
  ② 生成(fal.ai) は別経路(ネットワーク許可とキーが必要)。
前提: build_faces.py を先に実行し TMP/faces.npy があること。
出力: images/px2/face_<char>_<expr>.png と TMP/newexpr_preview.png"""
import os
import numpy as np
from PIL import Image
import seg, build_faces as bf, build_hero as bh, build_yada as by, expr_mix as em

def build():
    F = np.load(os.path.join(bf.TMP, 'faces.npy'), allow_pickle=True).item()
    hb, hframe, _ = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])
    out = {}
    for ch in ('hero', 'yada'):
        pal = seg.PAL[ch]; base, _ = F[ch + '|_poses']['base']
        frame = hframe if ch == 'hero' else by.yada_head(hb, hframe)[3]
        inner = bf.face_interior(base)
        ts = bf.expr_dots(ch, 'tsukkomi', frame, pal[:15])[0]; tb, _ = em.split_features(ts, inner)
        out[(ch, 'shinken')] = em.compose(base, inner, brows=(ts, tb))
        if ch == 'hero':
            sb = bf.expr_dots(ch, 'suberi', frame, pal[:15])[0]; sbb, _ = em.split_features(sb, inner)
            _, be = em.split_features(base, inner)
            ys, xs = np.where(be); L = xs < 128
            oL = (int(round(xs[L].mean() - 11)), int(round(ys[L].mean() - 5)))
            oR = (int(round(xs[~L].mean() - 10)), int(round(ys[~L].mean() - 5)))
            eL = em.grid_to_labels(em.GRIDS['eyeL'], em.LEGEND, oL, base.shape)
            eR = em.grid_to_labels(em.mirror_rows(em.GRIDS['eyeL']), em.LEGEND, oR, base.shape)
            tL = em.grid_to_labels(em.GRIDS['tearL'], em.LEGEND, (oL[0] - 1, oL[1] + 9), base.shape)
            tR = em.grid_to_labels(em.mirror_rows(em.GRIDS['tearL']), em.LEGEND, (oR[0] + 17, oR[1] + 9), base.shape)
            out[(ch, 'kuyashii')] = em.compose(base, inner, brows=(sb, sbb),
                                               eyes=(np.where(eL[1], eL[0], eR[0]), eL[1] | eR[1]), extra=[tL, tR])
        for k in [k for k in out if k[0] == ch]:
            face = out[k]; plate = em.to_plate(face, base, inner)
            probs, _ = bf.check(ch, plate, {p: F[ch + '|_poses'][p] for p in bh.POSES}, pal)
            print('%-5s %-9s %s  変わる範囲 %dドット' % (ch, k[1], '合格' if not probs else '不合格: ' + ' / '.join(probs), int((plate >= 0).sum())))
            if not probs and k != ('yada', 'shinken'):   # 矢田の真剣は build_faces_dots.py の作り直しを使う(2026-12-18)
                seg.export(by.to_yada_colors(plate) if ch == 'yada' else plate, pal,
                           os.path.join(bh.OUT, 'face_%s_%s.png' % k))
            out[k] = (face, plate)
    return F, out

def preview(F, out, path):
    rows = []
    for ch in ('hero', 'yada'):
        pal = seg.PAL[ch]; C0, _ = F[ch + '|_poses']['base']; x0 = seg.XO - 16
        faces = [C0]
        for e in ('tsukkomi', 'suberi'):
            M = C0.copy(); p = F['%s|%s' % (ch, e)]; M[p >= 0] = p[p >= 0]; faces.append(M)
        faces += [v[0] for k, v in sorted(out.items()) if k[0] == ch]
        tiles = []
        for M in faces:
            if ch == 'yada': M = by.to_yada_colors(M)
            im = seg.to_image(M[:, x0:x0 + 192], pal); bg = Image.new('RGBA', im.size, (120, 130, 150, 255)); bg.alpha_composite(im)
            tiles.append(bg.crop((40, 8, 152, 112)).resize((336, 312), Image.NEAREST))
        rows.append(tiles)
    z = Image.new('RGB', (5 * 340, 2 * 316), (255, 255, 255))
    for r, t in enumerate(rows):
        for i, im in enumerate(t): z.paste(im, (i * 340, r * 316))
    z.save(path)

if __name__ == '__main__':
    F, out = build()
    preview(F, out, os.path.join(bf.TMP, 'newexpr_preview.png'))
