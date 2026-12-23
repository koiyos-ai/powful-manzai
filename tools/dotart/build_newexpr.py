"""主人公の真剣(2026-12-01)。部品は expr_mix.py。悔しいは build_kuyashii.py で作り直した(2026-12-23)。
  組み合わせ … 真剣  = 通常の目 + ツッコミの眉 (hero。矢田の真剣は build_faces_dots.py)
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
