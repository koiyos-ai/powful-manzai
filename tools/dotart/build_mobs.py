# -*- coding: utf-8 -*-
"""モブキャラ(2026-12-23 ユーザー「まずモブキャラを作ります。今までに出たキャラのパーツを組み合わせれば何人か作れると思う」)。
  python3 tools/dotart/build_mobs.py [出力フォルダ]
新しい絵は描かない。できあがっているドット絵(images/px2)から、次の3つを取り出して組み合わせ、色を替える。
  髪型 = 頭(髪・耳・顔の輪郭)から目と眉を消したもの / 顔 = 目・眉・頬(眼鏡) / 体 = 首から下
出力: images/px2/manager_base.png(マネージャー)・neesan_base.png(姉さん) (192x192・立ち姿だけ)
  2026-12-23 ユーザー「4に3の身体をつけて、マネージャーに。7を姉さんのランダムイベントに。」
sakka_base.png(大物作家)・mob_{01,02,03,05,08,09}.png(モブ。02 は 06「先輩芸人の引退」の辞める先輩だけに使う)
  2026-12-23 ユーザー「1,2,3,5,8,9をモブとして採用。6を大物作家とする。」
11〜15番は同日ユーザー「あと4,5人モブ作って。全部男性で。」の候補(採用は返事待ち。出力フォルダを指定したときだけ書き出す)。10番(美咲がもと)は不採用(同日ユーザー「不採用です」)
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc, build_hero as bh, build_takeda as bt

PX = bh.OUT
hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
K, SK, SKS, CHEEK = hx('1a1216'), hx('faccaa'), hx('eea07d'), hx('f6968c')
CHIN = 105                       # 主人公のあごの行(肌の最後)
YY, XX = np.mgrid[0:192, 0:192]

# 髪の色(暗い順: 影・地・つや)。c=あごの行, eye=目の高さ, rect=輪郭にくっついて自動で外れない所(x0,y0,x1,y1)
HEAD = {
    'hero_base':       dict(hair=['2e2c32', '707078'], eye=78, rect=[(99, 56, 126, 86)]),
    'yada_base':       dict(hair=['2e2c32', '707078'], eye=75),
    'takeda_base':     dict(hair=['2e2c32', '707078'], eye=64 + bt.HEAD_DOWN, beard=['422614', '563e2e']),
    'shinbashi_base':  dict(hair=['42322a', '7a6458'], eye=77),
    'misaki_base':     dict(hair=['3e221c', '693f2e', 'a87662'], eye=76, long=True),
    'judge_keihin':    dict(hair=['0f0e0d', '252322', '7a7673'], eye=72, long=True, c=107),
    'judge_kitamura':  dict(hair=['1a1a19', '2f2e2c', '736f6c'], eye=77, rect=[(114, 87, 127, 100)], shade=True),
    'judge_kugenuma':  dict(hair=['390f09', '742c21', 'ab5133', 'e28d6a'], eye=75),
    'judge_manda':     dict(hair=['141414', '2d2d2d', '787878'], eye=75, rect=[(103, 59, 126, 64)]),
    'judge_nakatsu':   dict(hair=['181818', '292725', '6e6d6d'], eye=78, rect=[(113, 84, 127, 94)]),
    'judge_shimamoto': dict(hair=['181818', '2e2d2d', '737373'], eye=77, rect=[(99, 57, 127, 90)]),
    'judge_umeda':     dict(hair=['c29a5c', 'edcf87', 'fdeabd'], eye=76, hi_to=62),
    'judge_watanuki':  dict(hair=['161412', '272525', '6d6867'], eye=74, rect=[(103, 66, 128, 80)]),
    'ogura_base':      dict(hair=['3a302c'], eye=74, glasses=(62, 53, 130, 90), temple=(57, 60, 134, 67), clean=[(60, 69, 63, 72)]),
    'hirakata_base':   dict(hair=['2e2c32', '707078'], eye=71, long=True, featc=['969cac'],
                            featr=[(74, 53, 90, 60), (103, 53, 119, 60), (71, 61, 121, 80)]),
    'judge_asahi':     dict(hair=['cfb38a', 'f8e8c2', 'fcf4e1'], eye=78, featc=['c5c2cd', '6e6c76', '666872', 'a2a4ae'],
                            featr=[(66, 45, 121, 98), (74, 94, 118, 104), (66, 38, 73, 45), (62, 59, 125, 92), (60, 66, 66, 82), (122, 66, 132, 74), (122, 74, 130, 84)]),
    'judge_tamagawa':  dict(hair=['2a1f1b', '47332c', '8a6d61'], eye=77, glasses=(62, 67, 129, 92), temple=(57, 70, 134, 77),
                            clean=[(68, 60, 90, 60), (65, 61, 90, 67), (102, 60, 127, 61), (102, 62, 125, 67), (74, 88, 118, 104)]),
}
_c = {}

def load(n):
    a = np.array(Image.open(os.path.join(PX, n + '.png')).convert('RGBA'))
    a[a[..., 3] == 0] = 0
    return a

def eq(a, c): return (a[..., :3] == np.array(c)).all(2) & (a[..., 3] > 0)

def isskin(a):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    return (r >= 225) & (g >= 140) & (g <= 236) & (b >= 95) & (b <= 215) & (r - g >= 20) & (r - b >= 40) & (a[..., 3] > 0)

def grow(ok, seed):
    m = np.zeros_like(ok); m[seed] = ok[seed]
    while True:
        n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; n &= ok
        if (n == m).all(): return m
        m = n

def ring(m, r=1):
    o = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1): o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o

def biggest(m):
    o = np.zeros_like(m)
    for p in max(qc._components(m, 1), key=len): o[p] = True
    return o

def parts(n):
    """(髪型だけの頭 RGBA, 顔の部品 RGBA, 顔の範囲, あごの行)"""
    if n in _c: return _c[n]
    h = HEAD[n]; a = load(n); hair = np.zeros(a.shape[:2], bool)
    for c in h['hair'] + h.get('beard', []): hair |= eq(a, hx(c))
    if 'hi_to' in h: hair &= ~(eq(a, hx(h['hair'][-1])) & (YY > h['hi_to']))      # 耳のつやに使われた髪のつやの色
    sk = isskin(a) & ~hair                                # 金髪の地の色は肌に近いので、先に髪として除く
    f = grow(sk, (90, 96)); chin = h.get('c') or int(np.where(f)[0].max())
    face = ~seg.flood(~f)
    cols = [tuple(c) for c in a[f][:, :3]]; main = max(set(cols), key=cols.count)
    inner = grow(face, (90, 96))
    edge = ring(~face) & face
    feat = np.zeros_like(face)
    if 'glasses' in h:                                    # 眼鏡はつるが輪郭に届くので、枠の中を丸ごと取る
        x0, y0, x1, y1 = h['glasses']; box = (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
        feat |= box & ~eq(a, main) & ~(sk & ((XX < x0 + 3) | (XX > x1 - 3)))
        x0, y0, x1, y1 = h['temple']; feat |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1) & ~sk
    elif 'featr' in h:                                    # 細い眼鏡・しわ: 範囲(四角)と色で取る
        for x0, y0, x1, y1 in h['featr']:
            feat |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1) & ~eq(a, main) & ~(sk & ((XX < 74) | (XX > 118)))
        for c in h['featc']: feat |= eq(a, hx(c)) & (YY > 57) & (YY < 92)
    else:
        for c in qc._components(face & ~eq(a, main), 1):
            c = np.array(c)
            if not edge[c[:, 0], c[:, 1]].any(): feat[c[:, 0], c[:, 1]] = True
    for x0, y0, x1, y1 in h.get('rect', []):
        feat |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1) & ~eq(a, main) & (~sk | (not h.get('shade')))   # shade=ほおの影は残す
    # 肌の色を1組にそろえる
    b = a.copy(); r, g, bl = [a[..., i].astype(int) for i in range(3)]
    b[sk, :3] = SK; b[sk & (g < 190), :3] = SKS
    b[feat & sk & (g < 190) & (bl >= 128) & (r > 235) & ring(eq(a, main), 1), :3] = SKS
    cheek = np.zeros_like(sk)
    for c in qc._components(feat & sk & (g < 172) & (bl > 118), 20):
        c = np.array(c)
        if c[:, 0].mean() > h['eye'] + 4: cheek[c[:, 0], c[:, 1]] = True
    b[cheek, :3] = CHEEK
    F = np.zeros_like(b); F[feat] = b[feat]
    # 頭 = あごの行までの全部(体はその下から始まる) + あごの下の線2行 + 長い髪
    op = a[..., 3] > 0; line = (a[..., :3].max(2) < 48) & op
    tone = op & ~hair & ~line & (r - bl > 30) & (r > 120) & (g > 95)       # しわ・耳の影など、肌の仲間の色
    b[tone & ~sk & ~feat, :3] = SKS
    head = op & (YY <= chin) & ((YY < chin - 8) | hair | line | tone | sk | feat | ((a[..., :3].min(2) > 140) & (abs(XX - 95.5) > 28)))   # 耳飾りは残す。 あごの横に見えている服は除く
    head |= line & (YY <= chin + 2) & ring(sk & (YY <= chin) & (YY > chin - 12), 2)
    if h.get('long'):
        low = hair & (YY > chin - 6) & (YY <= chin + 14); keep = np.zeros_like(low)
        for c in qc._components(low, 6):                  # 頭の髪から下へつながっているものだけ(服の黒は拾わない)
            c = np.array(c)
            if c[:, 0].min() <= chin - 5: keep[c[:, 0], c[:, 1]] = True
        head |= keep | (line & ring(keep) & (abs(XX - 95.5) > 24))
    H = np.zeros_like(b); H[head] = b[head]; H[feat & head] = SK + (255,)
    if 'featr' in h: H[feat & head & (XX >= 124), :3] = SKS
    H[line & head & ~hair & ~feat, :3] = K
    for x0, y0, x1, y1 in h.get('clean', []): H[(XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1) & head, :3] = SK    # 眼鏡の上の眉・ほおのしわ
    if 'glasses' in h or 'featr' in h: face = face | ring(feat)       # 眼鏡のつるが輪郭に届く頭は、目の所が顔の範囲から抜けるので足す
    _c[n] = (H, F, face, chin)
    return _c[n]

def ramp(src, dst):
    """髪の色: 元の濃さの順(影・地・つや)のまま、新しい3色に塗り替える。中間の色は近い方へ"""
    s = np.array([hx(c) for c in src], int); d = [hx(c) for c in dst]
    if len(s) == 2: d = d[1:] if len(d) == 3 else d
    if len(s) == 4: d = [d[0], d[0], d[1], d[2]]
    return s, d

def recolor_hair(H, n, dst, beard=None):
    h = HEAD[n]; s, d = ramp(h['hair'], dst); out = H.copy(); op = H[..., 3] > 0
    sk = np.zeros_like(op); isk = eq(H, K)
    for c in (SK, SKS, CHEEK): sk |= eq(H, c)
    sk |= (YY > h['eye'] - 6) & (H[..., :3].min(2) > 150)          # 耳の白っぽいつや
    todo = op & ~sk & ~isk
    if 'beard' in h:
        bm = eq(H, hx(h['beard'][0])) | eq(H, hx(h['beard'][1]))
        todo &= ~bm
        bc = [hx(c) for c in (beard or h['beard'])]
        for i in (0, 1): out[eq(H, hx(h['beard'][i])), :3] = bc[i]
    if n == 'judge_kugenuma':                             # 耳飾りはそのまま
        todo &= ~((H[..., :3].min(2) > 140))
    q = ((H[..., None, :3].astype(int) - s[None, None]) ** 2).sum(3).argmin(2)
    for i in range(len(s)): out[todo & (q == i), :3] = d[i]
    return out

# ---- 体(首から下)
def bodies():
    base = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])[0]
    P = layers.Figure(base).P; x0 = seg.XO + (seg.SPEC_W - 192) // 2
    keep = ((base >= 0) & ((P != layers.HEAD) | ((base == seg.K) & (YYw(base) > CHIN + 2))))[:, x0:x0 + 192]
    B = {}
    a = load('hero_base'); a[~keep] = 0; B['hero_base'] = a
    for n in ('ogura_base', 'hirakata_base', 'shinbashi_base'):
        b = load(n); m = keep & (YY > CHIN + 2); o = a.copy(); o[m] = b[m]; B[n] = o
    for n, su, sh in (('ogura_base', '727274', '504f53'), ('hirakata_base', '764092', '461e60'), ('shinbashi_base', '2e3a64', '1e2646')):
        for k, v in (('ec161c', su), ('b00a12', sh)): B[n][eq(B[n], hx(k)), :3] = hx(v)   # 肩の1行だけ残る主人公の赤
    b = wide_body(); b[YY <= CHIN + 1] = 0; B['takeda_base'] = b
    return B

def wide_body():
    """竹田の太めの体。頭を下げる前の絵から取る(下げた頭に隠れる襟や肩の線まで残っているため)"""
    b, _, hm = bt.build_base(); chin = bt.face(b, beard=True)[3]
    ctx = bh.setup(base_override=b, drop_face_lines=True); off = bh.build_pose(ctx, 'base', quiet=True)[4]
    C, Pm, _ = bt.pose_parts(ctx, 'base', off)
    F = bt.finish(bt.fatten(C, Pm, hm, []), chin); x0 = seg.XO + (seg.SPEC_W - 192) // 2
    return np.array(seg.to_image(F[:, x0:x0 + 192], bt.PAL))

def YYw(c): return np.mgrid[0:c.shape[0], 0:c.shape[1]][0]

SUIT = dict(suit='ec161c', sh='b00a12', crease='421c16', tie='fad42c', tiesh='ce9618', shirt='fafafa', shirtsh='c4cce8')

def dress(b, n, col):
    """服の色替え。hero_base の体は名前で、ほかの体は {元の色: 新しい色} で渡す。手と靴のつやは変えない"""
    out = b.copy(); m0 = (YY > CHIN - 6) & (b[..., 3] > 0)
    for k, v in col.items():
        src = SUIT.get(k, k); m = eq(b, hx(src)) & m0
        if n == 'ogura_base': m &= YY < 159                  # 上着だけ。ズボンと靴は元の色
        if k == 'crease' or src == '421c16': m &= YY < 172
        if k in ('shirt', 'shirtsh'): m &= (abs(XX - 95.5) < 16) & (YY < 130)
        out[m, :3] = hx(v)
    return out

def paste(dst, src, dx=0, dy=0, only=None):
    s = np.roll(np.roll(src, dy, 0), dx, 1); m = s[..., 3] > 0
    if only is not None: m &= only
    dst[m] = s[m]; return dst

def build(m, B):
    H, _, face, chin = parts(m['hair']); H = H.copy()
    if m.get('hairc'): H = recolor_hair(H, m['hair'], m['hairc'], m.get('beard'))
    G = H.copy()
    for k, v in (m.get('capc') or {}).items(): H[eq(G, hx(k)), :3] = hx(v)          # 帽子の色
    skn = isskin(H); body_ = (H[..., 3] > 0) & ~eq(H, K) & ~skn & (H[..., :3].min(2) < 200)
    for c in qc._components(body_, 1):                    # 耳や頬に残った小さな点は肌の影に
        c = np.array(c)
        if len(c) <= 8 and c[:, 0].min() > HEAD[m['hair']]['eye'] - 8: H[c[:, 0], c[:, 1], :3] = SKS
    F = parts(m['face'])[1].copy()
    for k, v in (m.get('facec') or {}).items(): F[eq(F, hx(k)), :3] = hx(v)
    if m.get('eyesonly'):                                 # 前髪に隠れた眉の切れはしと、ほおのしわは使わない
        e = HEAD[m['face']]['eye']; F[(YY < e - m['eyesonly']) | ((YY > e + 6) & ~eq(F, CHEEK))] = 0
    dy = HEAD[m['hair']]['eye'] - HEAD[m['face']]['eye'] + m.get('fy', 0)
    if m.get('keepbrow'):                                 # 髪型の側の眉を残す
        G = parts(m['hair'])[1]; up_ = (G[..., 3] > 0) & (YY < HEAD[m['hair']]['eye'] - 8) & ~isskin(G)
        if m.get('browflip'):                             # 左右の眉を上下に返して、つり眉を下がり眉にする
            for s_ in (XX < 96, XX >= 96):
                r_ = np.where((up_ & s_).any(1))[0]; q = np.zeros_like(G); q[r_.min():r_.max() + 1] = G[r_.min():r_.max() + 1][::-1]
                G = np.where(s_[..., None], q, G)
            up_ = (G[..., 3] > 0) & (YY < HEAD[m['hair']]['eye'] - 8) & ~isskin(G)
        H[up_] = G[up_]; H[up_, :3] = hx(m['keepbrow'])
    head = paste(H, F, 0, dy, only=ring(face, 2) & (H[..., 3] > 0))
    out = dress(B[m['body']], m['body'], m['suit'])
    up = CHIN - chin + m.get('hy', 0)
    top = np.roll(out[..., 3] > 0, 1, 0); hd = np.roll(head[..., 3] > 0, up, 0)
    paste(out, head, 0, up)
    # 肩の上の線: 頭に隠れていた所が見えたら、線で閉じる
    op = out[..., 3] > 0; bare = op & ~np.roll(op, 1, 0) & (YY > CHIN - 2) & (YY < CHIN + 10) & ~top & ~hd
    out[bare, :3] = K
    hol = qc.holes(np.where(out[..., 3] > 0, 1, -1))      # 頭と体のすき間は線の色で埋める
    hol &= YY < 125
    out[hol] = K + (255,)
    big = biggest(out[..., 3] > 0); out[~big] = 0             # 離れた点は捨てる
    sp = qc.spurs(np.where(out[..., 3] > 0, 1, -1)) & (YY > CHIN - 4); out[sp] = 0
    return out, int(hol.sum())

X = np.mgrid[0:192, 0:192][1]

def tidy_manager(o):
    """マネージャー: 多摩川の頬に残った小さな影の点を消す"""
    for y, x0, x1 in ((90, 119, 125), (91, 119, 125), (92, 119, 123)): o[y, x0:x1, :3] = SK

def tidy_neesan(o):
    """姉さん: 鵠沼の赤い衣装の輪郭が、あごの下の左右に短い線で残るので消す。
    肌色に変わってしまった後れ毛と耳飾りの金具を、髪の濃い色と金具の色に戻す"""
    src = np.roll(load('judge_kugenuma'), -3, 0); y = YY; side = (X < 74) | (X > 118)
    sk = isskin(o) & (y >= 86) & side
    for c in HEAD['judge_kugenuma']['hair']: o[sk & eq(src, hx(c)), :3] = hx('1c1a24')
    grey = sk & (src[..., :3].min(2) > 150) & (np.ptp(src[..., :3].astype(int), axis=2) < 20); o[grey] = src[grey]
    o[(y == 105) & ((X < 72) | (X > 121)) & (X > 63) & (X < 128)] = 0
    o[(y == 104) & ((X >= 63) & (X < 71) | (X > 119) & (X < 128))] = 0

def tidy_14(o):
    """14番: 枚方の顔には頬の赤みが無く、眼鏡の下の影だけが残るので、その影を頬の色にする"""
    o[eq(o, SKS) & (YY > 82) & (YY < 95) & (((X > 62) & (X < 82)) | ((X > 112) & (X < 125))), :3] = CHEEK
    o[eq(o, SKS) & (X > 117) & (X < 126) & (YY > 54) & (YY < 85), :3] = SK

def tidy_13(o):
    """13番: 島本の眉間のしわが1本だけ残るので消す"""
    m = (o[..., :3].max(2) < 60) & (YY == 61) & (((X >= 65) & (X <= 69)) | ((X >= 122) & (X <= 127))); o[m, :3] = SK     # 島本のもみあげの線のかけら
    o[61:69, 99:102][~isskin(o)[61:69, 99:102] & (o[61:69, 99:102, 0] > 60)] = SK + (255,)

N = lambda a, b, c: [a, b, c]
MOBS = {
    '01': dict(hair='judge_manda', hairc=N('5e3a22', '8a5a34', 'c69460'), face='yada_base', body='hero_base',
              suit=dict(suit='2e8a5a', sh='1c5c3e', crease='0e3424', tie='f4f0e0', tiesh='c8bc98')),
    '02': dict(hair='judge_umeda', hairc=N('1c1a20', '3a383e', '66646c'), face='takeda_base', body='takeda_base', hy=2,
              suit={'8c5a34': '5c9cc4', '623a1e': '3c7098', '422614': '1e4460', '96b8e6': 'fafafa', '6886bc': 'c4cce8',
                    '34447c': 'e0662e', '202854': 'a8421a'}),
    '03': dict(hair='judge_keihin', hairc=N('a87838', 'dcb45c', 'f8e4a4'), face='judge_nakatsu', body='hirakata_base',
              suit={'764092': '3a3a46', '461e60': '24242e', '321446': '101016'}),
    'manager': dict(tidy=tidy_manager, hair='judge_kitamura', hairc=None, face='judge_tamagawa', body='hirakata_base',
              suit={'764092': '3a3a46', '461e60': '24242e', '321446': '101016'}),
    '05': dict(hair='judge_shimamoto', hairc=N('5a2016', '8c3a24', 'cc7850'), face='judge_keihin', body='shinbashi_base',
              suit={'2e3a64': 'd8d8dc', '1e2646': 'a4a6b0', '161c36': '5a5c68', '4870b6': 'c8283c', '2e4c84': '8c1828'}),
    'sakka': dict(hair='takeda_base', hairc=N('4a4a52', '6e6e78', 'a8a8b2'), beard=['4a4a52', '6e6e78'], face='ogura_base', body='ogura_base',
              suit={'727274': '6a7a48', '504f53': '46542e', '5c5c62': '58683c', '48484e': '3a4626', 'a09f9e': '94a470'}),
    'neesan': dict(tidy=tidy_neesan, hair='judge_kugenuma', hairc=N('1c1a24', '34323e', '7c7a8c'), keepbrow='34323e', face='misaki_base', body='hero_base',
              suit=dict(suit='ee84a8', sh='c05880', crease='6e2c48', tie='fafafa', tiesh='c4cce8')),
    '08': dict(hair='judge_nakatsu', hairc=N('6e5a4a', '9c8470', 'd0bca4'), face='shinbashi_base', body='hero_base',
              suit=dict(suit='e8842c', sh='b45c14', crease='6a3008', tie='2c5cac', tiesh='1c3c78')),
    '09': dict(hair='judge_watanuki', hairc=N('1a2030', '2c3650', '6a7ca4'), face='judge_umeda', facec={'fdeabd': 'faccaa', 'de7a58': 'faccaa'},
              body='takeda_base', hy=2, suit={'8c5a34': 'e8dcb8', '623a1e': 'bcae88', '422614': '6c5c3c', '96b8e6': 'fafafa',
                    '6886bc': 'c4cce8', '34447c': '2c4a8c', '202854': '1a2e5c'}),
    # 2026-12-23 ユーザー「もろもろ考えてあと4,5人モブ作って。全部男性で。」【採用は返事待ち】
    '11': dict(hair='hirakata_base', hairc=N('4a4038', '7c6c5c', 'b8a48c'), keepbrow='4a4038', face='judge_manda', eyesonly=8, body='hirakata_base',
              suit={'764092': '8c2c40', '461e60': '601a2c', '321446': '34101a'}),
    '12': dict(hair='ogura_base', capc={'1a1a1e': '1c3c78', '2f3238': '2c5cac', '686c74': '86aee0', '48484e': '2c5cac', '504f53': '2c5cac', '3a302c': '5e3a22'},
              face='judge_nakatsu', body='ogura_base',
              suit={'727274': 'e4bc3c', '504f53': 'b88c1c', '5c5c62': 'd0a42c', '48484e': '8a6410', 'a09f9e': 'f8e08c'}),
    '13': dict(tidy=tidy_13, hair='judge_tamagawa', hairc=N('8c6a4c', 'c09a70', 'ecd0a4'), face='judge_shimamoto', body='hero_base',
              suit=dict(suit='1f8a90', sh='13606a', crease='0a343c', tie='2e2c32', tiesh='1a1216')),
    '14': dict(tidy=tidy_14, hair='judge_asahi', hairc=N('2e2c32', '4a4850', '86848e'), face='hirakata_base', body='shinbashi_base',
              suit={'2e3a64': '6a5a50', '1e2646': '483c36', '161c36': '282020', '4870b6': '8a9a5a', '2e4c84': '5e6c38'}),
    '15': dict(hair='shinbashi_base', hairc=N('b06a2c', 'd8903c', 'f4c884'), keepbrow='7c4418', browflip=True, face='judge_kitamura', eyesonly=8, body='takeda_base', hy=2,
              suit={'8c5a34': 'e09ab4', '623a1e': 'b46a88', '422614': '6c344c', '96b8e6': 'fafafa', '6886bc': 'c4cce8',
                    '34447c': '6c4a9c', '202854': '46306c'}),
}

TRIAL = ('11', '12', '13', '14', '15')            # 採用が決まるまで、出力フォルダを指定したときだけ書き出す

if __name__ == '__main__':
    out_dir = sys.argv[1] if len(sys.argv) > 1 else PX
    B = bodies()
    for k, m in MOBS.items():
        if k in TRIAL and out_dir == PX: continue
        o, hol = build(m, B)
        if 'tidy' in m: m['tidy'](o)
        Image.fromarray(o).save(os.path.join(out_dir, ('mob_%s.png' if k.isdigit() else '%s_base.png') % k), optimize=True)
        L = np.where(o[..., 3] > 0, 1, -1)
        print(k, '色', len({tuple(c) for c in o[o[..., 3] > 0]}), '埋めた点', hol, 'かたまり', len(qc._components(L > 0, 1)), 'トゲ', int(qc.spurs(L).sum()))
