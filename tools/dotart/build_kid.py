# -*- coding: utf-8 -*-
"""子どものモブ(2027-01-01 ユーザー指示「子どものモブを作って。原画はエンディングの絵から」)。
  python3 tools/dotart/build_kid.py [出力フォルダ]   (既定は images/px2)
- 原画は images/ending/src/variety.jpg(終-05 バラエティ)の、青緑のシャツの男の子。Gemini で作ったユーザーの絵で、新しい絵は足していない
- 原画は両手を上げているので、腕だけを下ろした形に描き直す(袖・腕・指のない丸い手。ART_RULES)。頭・胴・足は原画のまま
- 頭の高さは大人の約7割。あごの行を大人とほぼ同じにして、バストアップの窓(上から136行)に頭と胸が入るようにする
出力: kid_base.png (192x192・立ち姿だけ)
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, layers, build_hero as bh

SRC = os.path.join(bh.IMG, 'ending', 'src', 'variety.jpg')
BOX, Z = (745, 405, 945, 725), 4                 # 原画の切り出し / 拡大
S, CX, TOP, SOLE = 7.45, 328, 45, 1222           # 1ドット=7.45px(拡大後) / 体の中心 / 頭の上 / 靴の底
GROUND = 190                                     # 靴の底の行(大人と同じ)

K, HAIR, HAIRHI, SK, SKS, CHEEK, WH, WHS, IRIS, IRIS2, TEAL, TEALSH, PANTS, PANTSSH, SHOE = range(15)
PAL = [(26, 18, 22), (46, 44, 50), (112, 112, 120), (250, 204, 170), (238, 160, 125), (246, 150, 140), (252, 252, 252), (196, 190, 204),
       (66, 46, 42), (128, 96, 86), (88, 176, 170), (50, 124, 128), (200, 176, 140), (152, 128, 98), (50, 124, 140)]
# 原画の色 → ラベル
CLS = [((14, 10, 10), K), ((34, 28, 26), K), ((60, 60, 57), HAIR), ((48, 48, 46), HAIR), ((74, 74, 70), HAIR), ((118, 118, 114), HAIRHI), ((100, 100, 96), HAIRHI),
       ((254, 216, 168), SK), ((252, 205, 155), SK), ((232, 166, 120), SKS), ((214, 140, 100), SKS), ((247, 168, 140), CHEEK),
       ((252, 252, 252), WH), ((214, 214, 216), WHS), ((70, 50, 42), IRIS), ((118, 92, 78), IRIS2),
       ((95, 175, 170), TEAL), ((52, 124, 128), TEALSH), ((200, 178, 140), PANTS), ((150, 130, 102), PANTSSH)]
# 頭(髪・顔・耳)の外まわり。腕や背景と切り離す線(拡大後の座標)
HEAD = [(38, 282), (55, 205), (105, 130), (200, 66), (340, 36), (440, 50), (482, 74), (484, 50), (530, 84), (545, 118), (604, 128), (612, 168), (584, 172),
        (622, 230), (642, 310), (636, 400), (604, 462), (580, 505), (515, 546), (478, 556), (420, 588), (345, 612), (270, 604), (190, 574), (128, 526),
        (98, 482), (92, 436), (76, 410), (76, 340), (74, 270)]
TORSO = [(186, 560), (478, 560), (462, 680), (480, 760), (512, 900), (520, 1300), (120, 1300), (128, 900), (172, 720), (184, 640)]


def poly(shape, pts):
    im = Image.new('L', (shape[1], shape[0])); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(im) > 0


def smooth(pts, n=10):
    """点をなめらかにつなぐ閉じた線(Catmull-Rom)"""
    P = np.array(pts, float); out = []
    for i in range(len(P)):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for t in np.arange(n) / n:
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def arm(L, side):
    """下ろした腕。side=1 は画面の左、-1 は右(左右対称)"""
    f = lambda pts: [((x if side == 1 else 2 * 318 - x), y) for x, y in pts]
    def put(pts, fill, line=11):
        q = f(pts); im = Image.new('L', (L.shape[1], L.shape[0])); d = ImageDraw.Draw(im)
        d.polygon([tuple(p) for p in q], fill=1); d.line([tuple(p) for p in q] + [tuple(q[0]), tuple(q[1])], fill=2, width=line, joint='curve')
        a = np.asarray(im); L[a == 1] = fill; L[a == 2] = K
        return a == 1
    fore = put(smooth([(104, 735), (96, 800), (90, 850), (134, 856), (146, 800), (154, 740)]), SK)
    c = (105, 872) ; r = 47
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    hand = put([(c[0] + r * np.cos(t), c[1] + r * np.sin(t)) for t in th], SK)
    yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]; xs = xx if side == 1 else 2 * 318 - xx
    L[hand & ((xs - c[0] + 12) ** 2 + (yy - c[1] + 14) ** 2 > 48 ** 2)] = SKS
    L[fore & (yy < 785) & (L == SK)] = SKS
    sl = put(smooth([(206, 585), (150, 598), (112, 650), (86, 735), (126, 764), (172, 762), (188, 690), (200, 640)]), TEAL)
    L[sl & (xs - 160 > (720 - yy) * .35)] = TEALSH


def labels():
    im = Image.open(SRC).convert('RGB').crop(BOX); im = im.resize((im.width * Z, im.height * Z), Image.LANCZOS)
    a = np.asarray(im).astype(int); bg = seg.flood(a.max(2) >= 95)          # 濃い輪郭の外側=背景
    pc = np.array([c for c, _ in CLS]); cls = np.array([v for _, v in CLS])[((a[:, :, None] - pc[None, None]) ** 2).sum(3).argmin(2)]
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    head = poly(a.shape, HEAD) & ~bg; torso = poly(a.shape, TORSO) & ~bg
    lab = cls.copy(); dark = a.max(2)
    isin = lambda *v: np.isin(cls, v)
    # 場所で部位を決め直す
    eyes = (yy > 308) & (yy < 462) & (((xx > 138) & (xx < 240)) | ((xx > 330) & (xx < 462) & (xx - 330 < 470 - yy + 130)))
    cheek = (((xx - 152) / 32) ** 2 + ((yy - 456) / 23) ** 2 < 1) | (((xx - 413) / 42) ** 2 + ((yy - 490) / 28) ** 2 < 1)
    face = head & ~eyes
    lab[face & isin(WH, WHS, PANTS)] = SK; lab[face & isin(PANTSSH, IRIS2, IRIS)] = SKS
    lab[face & (a[..., 0] - a[..., 2] < 32) & (dark >= 42) & (dark < 92)] = HAIR
    lab[face & (a[..., 0] - a[..., 2] < 32) & (dark >= 92) & (dark < 175)] = HAIRHI
    lab[face & (dark < 42)] = K
    lab[head & cheek & ~isin(K)] = CHEEK
    lab[head & eyes & isin(HAIR, TEALSH)] = IRIS; lab[head & eyes & isin(HAIRHI, PANTSSH)] = IRIS2; lab[head & eyes & isin(PANTS)] = WHS
    body = torso & ~head
    lab[body & isin(HAIR, HAIRHI, IRIS) ] = K
    sh = yy > 890; lab[body & sh & (yy < 1040) & isin(IRIS2, SKS)] = PANTSSH; lab[body & (yy < 890) & (yy > 640) & isin(IRIS2, WHS, HAIRHI)] = TEALSH
    lab[body & (yy > 1040) & isin(PANTSSH, IRIS2)] = SKS; lab[body & (yy > 1040) & isin(PANTS)] = SK; lab[body & (yy > 1110) & isin(TEAL, TEALSH)] = SHOE
    L = np.full(a.shape[:2], -1); L[body] = lab[body]
    for s in (1, -1): arm(L, s)
    L[head] = lab[head]
    return L


def down(L):
    """1ドットの枠の中の多数決。輪郭は細いので30%で採用"""
    h, w = L.shape; R = np.full((192, 192), -1); oy = SOLE - GROUND * S; ox = CX - 96 * S
    for y in range(192):
        for x in range(192):
            ya, yb, xa, xb = int(oy + y * S), int(oy + (y + 1) * S) + 1, int(ox + x * S), int(ox + (x + 1) * S) + 1
            if yb <= 0 or xb <= 0 or ya >= h or xa >= w: continue
            b = L[max(ya, 0):yb, max(xa, 0):xb].ravel(); c = np.bincount(b + 1, minlength=16)
            if c[0] > b.size * .5: continue
            if c[1] >= b.size * .30: R[y, x] = K; continue
            c[0] = 0; R[y, x] = c.argmax() - 1
    return despeckle(R)


def despeckle(R, rounds=2):
    for _ in range(rounds):
        r2 = R.copy()
        for y, x in zip(*np.where(R[1:-1, 1:-1] >= 0)):
            y += 1; x += 1; nb = [R[y - 1, x], R[y + 1, x], R[y, x - 1], R[y, x + 1]]
            if R[y, x] not in nb:
                nn = [q for q in nb if q >= 0]
                if nn: r2[y, x] = max(set(nn), key=nn.count)
        R = r2
    return R


def build():
    F = down(labels()); F[(F >= 0) & (F != K) & layers.nb4(F < 0)] = K      # 輪郭は必ず線で閉じる
    for _ in range(3):
        sp = qc.spurs(F)
        if not sp.any(): break
        F[sp] = -1
    return tidy(F)


def tidy(F):
    """縮めたときに崩れた所を、ドットで直す"""
    yy, xx = np.mgrid[0:192, 0:192]
    at = lambda y0, y1, x0, x1: (yy >= y0) & (yy <= y1) & (xx >= x0) & (xx <= x1)
    F[at(67, 71, 103, 109) & (F == WHS)] = SK                       # 前髪の下の灰色の点
    F[at(87, 100, 125, 134) & np.isin(F, (SK, HAIR))] = K            # 耳の後ろの髪の先
    F[at(100, 106, 76, 108) & (F == CHEEK)] = SKS; F[at(103, 103, 100, 130) & (F == TEAL)] = K
    F[at(107, 111, 70, 116) & (F == PANTS)] = TEALSH                 # えり
    F[at(150, 163, 70, 124) & np.isin(F, (WHS, SK))] = PANTS         # 半ズボンの縁
    for y, x0, x1 in ((59, 75, 79), (60, 73, 81), (61, 79, 82)): F[y, x0:x1 + 1] = K    # 左の眉(原画の山なり)
    F[qc.holes(F)] = K                                               # 腕と胴のあいだの1ドットの穴
    return F


if __name__ == '__main__':
    o = sys.argv[1] if len(sys.argv) > 1 else bh.OUT; F = build()
    a = np.zeros((192, 192, 4), np.uint8); op = F >= 0; a[op, :3] = np.array(PAL)[F[op]]; a[op, 3] = 255
    Image.fromarray(a).save(os.path.join(o, 'kid_base.png'), optimize=True)
    ys, xs = np.where(op); print('kid_base 高さ %d-%d 幅 %d-%d かたまり %d トゲ %d' % (ys.min(), ys.max(), xs.min(), xs.max(), len(qc._components(op, 1)), int(qc.spurs(F).sum())))
