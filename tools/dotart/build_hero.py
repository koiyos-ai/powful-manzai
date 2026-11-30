# -*- coding: utf-8 -*-
"""主人公の体ポーズを原画から生成し、検査に合格したものだけを書き出す。
  python3 tools/dotart/build_hero.py
出力: images/px2/hero_<pose>.png (192x192・体の中心 x=96)。収まらないポーズは書き出さず、必要幅を表示する。
依存: Python3, numpy, Pillow
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, layers, qc
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
IMG = os.path.join(ROOT, 'images'); OUT = os.path.join(IMG, 'px2')

# 挙手原画の腕の取り出し位置(作業キャンバス座標)と、肩の回転中心(挙手原画の腕の軸上。base の肩から1.8ドット)
UP_FIST, UP_SLEEVE, PIVOT_L = (68, 67), (80, 95), (102.5, 109.5)

# ポーズ一覧。角度は「挙手(承認済み原画)からの回転」。負=腕を下ろす方向(左腕)。右腕は鏡像
#   名前        左腕             右腕
POSES = {
    'base':     (None,           None),            # 立ち(原画そのもの)
    'upL':      (0,              None),            # 片手挙げ(承認済み原画)
    'upR':      (None,           0),
    'banzai':   (0,              0),               # 両手挙げ
    'reachL':   (-20,            None),            # 腕を斜め上へ
    'reachR':   (None,           -20),
    'sideL':    (-46,            None),            # 腕を真横へ
    'sideR':    (None,           -46),
    'lowL':     (-92,            None),            # 腕を斜め下へ(差し出す・ツッコミの手)
    'lowR':     (None,           -92),
}

USE_UNDER = False        # 挙手原画から腕の下の胴を補う(検証用の切り替え)
THETA_REACH = 116.5      # 指摘の無かった「斜め上」の角度(真下から)。これ以上は挙手原画の大きさのまま
THETA_FLAT = 90.0        # 真横。これ以下は立ち姿の原画(下げ腕)の長さ・太さ・拳にする

def setup(base_override=None, drop_face_lines=False):
    pal = seg.PAL['hero']
    base, frame, hi = seg.segment(os.path.join(IMG, 'hero.png'), pal)
    if base_override is not None: base = base_override
    hi_up = seg.labels_hi(os.path.join(IMG, 'hero_up.png'), pal)
    ref = seg.despeckle(seg.down(hi_up, frame))                   # 挙手原画(正解データ)。base と同じ枠で読む
    fig = layers.Figure(base, hi=hi, frame=frame)
    kL = layers.ArmKey(fig, ref, 'L', UP_FIST, UP_SLEEVE, hi=hi_up, drop_face_lines=drop_face_lines)
    kR = kL.mirrored(fig.cx, frame)
    pR = (2 * (fig.cx + 0.5) - PIVOT_L[0] - 1, PIVOT_L[1])
    # 腕の下に隠れていた左の胴(脇の線)= 立ち姿で左腕があった所に、挙手原画が描いている上着
    under_L = np.where((fig.P == layers.ARM_L) & np.isin(ref, (seg.SUIT, seg.SUITSH, seg.SHOESH, seg.K)) & ~kL.mask, ref, -1)
    # 寸法の実測(挙手原画の腕は手前に突き出す分だけ大きい: 長さ1.42倍・太さ1.28倍・拳1.14倍)
    m = {}
    for sd, key, piv in (('L', kL, np.array(PIVOT_L)), ('R', kR, np.array(pR))):
        a = fig.arm[sd]; u = (key.fist_c - piv) / np.hypot(*(key.fist_c - piv))
        rad = lambda mk: (np.ptp(np.where(mk)[1]) + np.ptp(np.where(mk)[0]) + 2) / 4
        ys, xs = np.where(key.mask & np.isin(key.lab, (seg.WH, seg.WHS)) & ~key.fist)
        d_end = ((xs - piv[0]) * u[0] + (ys - piv[1]) * u[1]).max()           # 袖口の先端(肩から)
        bf = np.isin(a['fist_lab'], (seg.SK, seg.SKS, seg.WH))
        m[sd] = dict(len_ratio=np.hypot(*(a['fist_c'] - piv)) / np.hypot(*(key.fist_c - piv)),
                     r_key=rad(key.fist), r_base=rad(bf), d_end=d_end, L_key=np.hypot(*(key.fist_c - piv)),
                     fist=(a['fist_lab'], a['fist_c']))
    w_ratio = 12.9 / 16.5                                          # 袖の太さ 下げ腕/挙手(実測)
    # 真横から下で使う拳: 挙手原画の拳(輪郭が全部描かれている)を、立ち姿の拳の大きさに縮めたもの。
    # 立ち姿の拳は上側が袖口に隠れていて輪郭が描かれていない(そのまま移すと袖口の切れ端が付き、外すと輪郭が欠ける)
    s_, ox, oy = frame; H, W = hi_up.shape
    YY, XX = np.mgrid[0:H, 0:W]
    dx = np.clip(((XX - ox) / s_).astype(int), 0, seg.CW-1); dy = np.clip(((YY - oy) / s_).astype(int), 0, seg.CH-1)
    fring = kL.fist | ((ref == seg.K) & layers.nb4(layers.nb4(kL.fist)) & kL.mask)
    f = m['L']['r_base'] / m['L']['r_key']; c = kL.fist_c + 0.5
    hiF = np.where(fring[dy, dx], hi_up, -1)
    small = seg.down(hiF, (s_ / f, ox + s_ * c[0] * (1 - 1 / f), oy + s_ * c[1] * (1 - 1 / f)))
    op = small >= 0; small[op & (small != seg.K) & layers.nb4(~op)] = seg.K     # 縮めた縁を輪郭で閉じる
    for _ in range(3):                                             # 縁から1ドット飛び出したトゲ(3方向が透明)を取る
        op = small >= 0; t = (~op).astype(int)
        nt = np.zeros_like(t); nt[1:] += t[:-1]; nt[:-1] += t[1:]; nt[:, 1:] += t[:, :-1]; nt[:, :-1] += t[:, 1:]
        spur = op & (nt >= 3)
        if not spur.any(): break
        small[spur] = -1
    for sd in ('L', 'R'):
        m[sd]['fist'] = (small, kL.fist_c)                         # 拳は球なので左右同じもの(ハイライトは右上)
    return pal, base, ref, fig, kL, kR, pR, under_L, m, w_ratio

def arm_spec(ctx, side, delta, off=0.0):
    pal, base, ref, fig, kL, kR, pR, under_L, m, w_ratio = ctx
    if delta is None: return None
    key, pivot = (kL, PIVOT_L) if side == 'L' else (kR, pR)
    if delta == 0: return dict(key=key)
    mm = m[side]
    theta = 136.5 + (delta if side == 'L' else -delta)            # 真下からの角度
    t = float(np.clip((theta - THETA_FLAT) / (THETA_REACH - THETA_FLAT), 0, 1))
    sl = mm['len_ratio'] + (1 - mm['len_ratio']) * t
    sw = w_ratio + (1 - w_ratio) * t
    sp = dict(key=key, delta=delta, pivot=pivot, sl=sl, sw=sw)
    if side == 'L' and USE_UNDER: sp['under'] = under_L
    v = key.fist_c - np.array(pivot); r = np.radians(delta)
    w = np.array([v[0]*np.cos(r) - v[1]*np.sin(r), v[0]*np.sin(r) + v[1]*np.cos(r)]); w /= np.hypot(*w)
    extra = off
    if theta <= THETA_FLAT + 5:                                    # 真横から下は立ち姿の拳(小さい・承認済み)
        sp['fist'] = mm['fist']
        gap = mm['L_key'] - mm['d_end']                            # 袖口の先端から拳の中心まで
        want = sl * mm['d_end'] + gap * mm['r_base'] / mm['r_key']
        extra += want - sl * mm['L_key']
    if extra: sp['fist_off'] = tuple(w * extra)
    return sp

def build_pose(ctx, name, quiet=False):
    pal, base, ref, fig, kL, kR, pR = ctx[:7]
    dl, dr = POSES[name]
    best = None
    for off in (0.0, 1.0, -1.0, 2.0):                                   # 検査に通る最小の拳のずらし量を選ぶ
        pose = {}
        sl = arm_spec(ctx, 'L', dl, off); sr = arm_spec(ctx, 'R', None if dr is None else -dr, off)
        if sl: pose['L'] = sl
        if sr: pose['R'] = sr
        C, Pm, src = layers.compose(fig, pose)
        checks = []
        if 'L' in pose: checks.append(('左袖口', Pm == layers.ARM_L, np.where(kL.mask, ref, -1), (seg.WH, seg.WHS)))
        if 'R' in pose: checks.append(('右袖口', Pm == layers.ARM_R, np.where(kR.mask, kR.src, -1), (seg.WH, seg.WHS)))
        if any('fist' in sp for sp in pose.values()): checks = []   # 拳を差し替えた腕は袖口の数の比較が成り立たない(帯の途切れは二重線検査で見る)
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): ok, need = qc.gate2(name, C, src, checks)
        best = (ok, need, C, buf.getvalue().strip(), off)
        if ok or not pose: break
    if not quiet: print(best[3] + ('  (拳を%.0fドット外へ)' % best[4] if best[4] else ''))
    return best

if __name__ == '__main__':
    ctx = setup(); pal = ctx[0]
    C0 = layers.compose(ctx[3])[0]
    print('base の再現(部品に分解して組み直す): 不一致 %d ドット' % int((C0 != ctx[1]).sum()))
    os.makedirs(OUT, exist_ok=True)
    results = {}
    for name in POSES:
        ok, need, C, line, off = build_pose(ctx, name)
        results[name] = (ok, need, C)
        if ok and need <= seg.EXPORT_W:
            seg.export(C, pal, os.path.join(OUT, 'hero_%s.png' % name))
    print('--- 書き出し: ' + ', '.join(n for n, r in results.items() if r[0] and r[1] <= seg.EXPORT_W))
    wide = [(n, r[1]) for n, r in results.items() if r[0] and r[1] > seg.EXPORT_W]
    if wide: print('--- 検査は合格だが%dに入らず書き出していない: ' % seg.EXPORT_W + '' + ', '.join('%s(必要幅%d)' % w for w in wide))
    ng = [n for n, r in results.items() if not r[0]]
    if ng: print('--- 不合格: ' + ', '.join(ng))
    np.save(os.path.join(os.environ.get('DOTART_PREVIEW', '/tmp'), 'hero_poses.npy'), {n: r[2] for n, r in results.items()}, allow_pickle=True)
