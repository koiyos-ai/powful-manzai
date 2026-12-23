# -*- coding: utf-8 -*-
"""大喜利ライブの参加者(モブ6人と川西)が、フリップに書きながら考えている絵
(2026-12-23 ユーザー「モブらにもフリップを持たせたい。回答パートはなくてよい、ずっと考えてるときの一枚絵のみでOK」)。
  python3 tools/dotart/build_mob_flip.py [出力フォルダ]
新しい絵は描かない。首から下は主人公の hero_flip_write(ユーザーの原画)、頭は各自の立ち姿のもの。服の色は各自の立ち姿に合わせる。
重ねる順: 体 → 頭 → ペンを持つ手(あごより手前)。川西だけは 垂れた髪 → 体(羽織の格子) → 頭・ひげ・襟元 → 手
出力: mob_{01,02,03,05,08,09}_flip.png・kawanishi_flip.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qc, build_mobs as bm
from build_mobs import hx, eq, X, YY, K

# 主人公の服の色 → 各自の色(build_mobs の suit と同じ値)。wide=竹田の太めの体(列を足して広げる)、tee=ネクタイ無しの白いTシャツ
WEAR = {
    '01': dict(suit='2e8a5a', sh='1c5c3e', crease='0e3424', tie='f4f0e0', tiesh='c8bc98'),
    '02': dict(suit='5c9cc4', sh='3c7098', crease='1e4460', tie='e0662e', tiesh='a8421a', wide=True),
    '03': dict(suit='3a3a46', sh='24242e', crease='101016', tee=True),
    '05': dict(suit='d8d8dc', sh='a4a6b0', crease='5a5c68', tie='c8283c', tiesh='8c1828', shirt='2e2c32', shirtsh='2e2c32'),
    '08': dict(suit='e8842c', sh='b45c14', crease='6a3008', tie='2c5cac', tiesh='1c3c78'),
    '09': dict(suit='e8dcb8', sh='bcae88', crease='6c5c3c', tie='2c4a8c', tiesh='1a2e5c', wide=True),
}

def split():
    """主人公の書いている絵を、体(頭を除く)と、ペンを持つ手に分ける"""
    a = bm.load('hero_flip_write'); red = eq(a, hx('ec161c')) | eq(a, hx('b00a12'))
    hand = (a[..., 3] > 0) & ~red & (((X <= 70) & (YY >= 99) & (YY <= 107)) | ((X <= 77) & (YY >= 108) & (YY <= 116)))
    body = a.copy(); body[YY < 104] = 0
    skin = eq(a, bm.SK) | eq(a, bm.SKS); body[skin & (YY < 108) & (X > 70), :3] = K      # 主人公のあご
    body[(X <= 70) & (YY < 108)] = 0
    front = np.zeros_like(a); front[hand] = a[hand]
    return body, front

def widen(a, cols):
    """指定した列を2回並べて、左右に同じだけ広げる"""
    l = sorted(c for c in cols if c < 96); r = sorted(c for c in cols if c >= 96); o = np.zeros_like(a)
    for x in range(192):
        d = -sum(1 for c in l if x < c) if x < 96 else sum(1 for c in r if x > c)
        if 0 <= x + d < 192: o[:, x + d] = a[:, x]
        if x in l: o[:, x + d - 1] = a[:, x]
        if x in r: o[:, x + d + 1] = a[:, x]
    return o

def wear(b, w):
    o = b.copy(); shirt = (X > 84) & (X < 107) & (YY < 117); cuff = (X > 112) & (YY > 128) & (YY < 141)
    for k in ('suit', 'sh', 'tie', 'tiesh', 'crease'):
        if k in w: o[eq(b, hx(bm.SUIT[k])) & ((k != 'crease') | (YY < 166)), :3] = hx(w[k])
    for k in ('shirt', 'shirtsh'):
        if k in w: o[eq(b, hx(bm.SUIT[k])) & (shirt | cuff), :3] = hx(w[k])
    if w.get('tee'):
        red = eq(b, hx('ec161c')) | eq(b, hx('b00a12'))
        for y in range(107, 117):                          # 左右の襟の線の内側を白くする
            r = np.where(red[y])[0]; l, h = r[r < 95].max() + 2, r[r > 97].min() - 2
            o[y, l:h + 1, :3] = hx('c4cce8') if y == 107 else hx('fafafa')
    return o

def over(d, s): m = s[..., 3] > 0; d[m] = s[m]; return d

def head_of(name, chin):
    """立ち姿の絵の、あごの線までと、その下の後れ毛"""
    a = bm.load(name); o = a.copy(); o[YY > chin] = 0; return o

def finish(o):
    op = o[..., 3] > 0; hol = qc.holes(np.where(op, 1, -1)); o[hol] = K + (255,)
    for _ in range(3):
        sp = qc.spurs(np.where(o[..., 3] > 0, 1, -1)) & (YY > 100)
        if not sp.any(): break
        o[sp] = 0
    o[~bm.biggest(o[..., 3] > 0)] = 0
    return o, int(hol.sum())

def mob(k):
    m, w = bm.MOBS[k], WEAR[k]; b, front = split(); b = wear(b, w)
    if w.get('wide'): b, front = widen(b, WIDE), widen(front, WIDE)
    keep = bm.build(dict(m, body='none', suit={}), {'none': np.zeros((192, 192, 4), np.uint8)})[0]   # 体なし=頭だけ
    return finish(over(over(b, keep), front))
WIDE = (72, 80, 88, 102, 118, 124)

def basket(y, x):
    """羽織の格子: 縦2本と横2本のます目を、互いちがいに並べる"""
    c = 6; v = ((y // c) + (x // c)) % 2; return np.where(v, x % 3 == 0, y % 3 == 0)

def kawanishi():
    a = bm.load('kawanishi_base'); b, front = split(); o = b.copy()
    HAO, HAOSH, NAVY, PANTS, PANTSSH = [hx(c) for c in ('fcf8e7', 'd4c4b0', '2d3356', '2e2c34', '1c1b22')]
    red, sh, cr = eq(b, hx('ec161c')), eq(b, hx('b00a12')), eq(b, hx('421c16')) & (YY < 170)
    cloth = red | sh | cr; low = np.zeros_like(red)
    for c in bm.qc._components(cloth, 1):                    # 上着のすその線より下=ズボン
        c = np.array(c)
        if c[:, 0].min() >= 148: low[c[:, 0], c[:, 1]] = True
    top = cloth & ~low; g = basket(YY, X)
    o[top, :3] = HAO; o[top & (sh | cr), :3] = HAOSH; o[top & g, :3] = NAVY
    hem = top & (YY > 143); o[hem & (((X >= 82) & (X <= 88)) | ((X >= 103) & (X <= 109))), :3] = NAVY
    o[hem & (X > 88) & (X < 103), :3] = PANTSSH
    o[low, :3] = PANTS; o[low & (sh | cr), :3] = PANTSSH
    shoe = YY >= 166
    o[shoe & eq(b, hx('783826')), :3] = (106, 67, 50); o[shoe & eq(b, hx('421c16')), :3] = (69, 43, 32)
    hair = (eq(a, (47, 47, 49)) | eq(a, (112, 110, 112)) | eq(a, (24, 24, 28))) & (YY > 100) & (YY < 135) & (abs(X - 95.5) > 18)
    back = np.zeros_like(a); m = bm.ring(hair) & (hair | eq(a, a[74, 62][:3]) | eq(a, bm.K)) & (a[..., 3] > 0); back[m] = a[m]
    chest = np.zeros_like(a); fl = eq(b, hx('d6d4d0')) | eq(b, hx('a09c9c'))
    m = (X >= 76) & (X <= 115) & (YY >= 103) & (YY <= 117) & (a[..., 3] > 0) & (b[..., 3] > 0)
    for x in range(192):                                     # フリップの上のふちより上だけ
        f = np.where(fl[:, x])[0]
        if len(f): m[max(0, f.min() - 2):, x] = False
    chest[m] = a[m]
    r = over(over(over(over(back, o), chest), head_of('kawanishi_base', 105)), front)
    return finish(r)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else bm.PX
    for k in list(WEAR) + ['kawanishi']:
        o, n = kawanishi() if k == 'kawanishi' else mob(k)
        Image.fromarray(o).save(os.path.join(out, '%s_flip.png' % (k if k == 'kawanishi' else 'mob_' + k)), optimize=True)
        L = np.where(o[..., 3] > 0, 1, -1); ys = np.where(L > 0)[0]
        print(k, '埋めた点', n, 'かたまり', len(qc._components(L > 0, 1)), 'トゲ', int(qc.spurs(L).sum()), '足元', ys.max())
