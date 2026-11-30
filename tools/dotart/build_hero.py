# -*- coding: utf-8 -*-
"""主人公の体ポーズを原画から生成し、検査に合格したものだけを書き出す。
  python3 tools/dotart/build_hero.py
出力: images/px2/hero_<pose>.png (160x192)。160に収まらないポーズは書き出さず、必要幅を表示する。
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

def setup():
    pal = seg.PAL['hero']
    base, frame, hi = seg.segment(os.path.join(IMG, 'hero.png'), pal)
    hi_up = seg.labels_hi(os.path.join(IMG, 'hero_up.png'), pal)
    ref = seg.despeckle(seg.down(hi_up, frame))                   # 挙手原画(正解データ)。base と同じ枠で読む
    fig = layers.Figure(base, hi=hi, frame=frame)
    kL = layers.ArmKey(fig, ref, 'L', UP_FIST, UP_SLEEVE, hi=hi_up)
    kR = kL.mirrored(fig.cx, frame)
    pR = (2 * (fig.cx + 0.5) - PIVOT_L[0] - 1, PIVOT_L[1])
    return pal, base, ref, fig, kL, kR, pR

def arm_spec(key, delta, pivot, off=0.0):
    if delta is None: return None
    if delta == 0: return dict(key=key)
    sp = dict(key=key, delta=delta, pivot=pivot)
    if off:                                                       # 拳を腕の向きへ off ドット外へ(袖口に食い込ませない)
        v = key.fist_c - np.array(pivot); r = np.radians(delta)
        w = np.array([v[0]*np.cos(r) - v[1]*np.sin(r), v[0]*np.sin(r) + v[1]*np.cos(r)]); w /= np.hypot(*w)
        sp['fist_off'] = tuple(w * off)
    return sp

def build_pose(ctx, name, quiet=False):
    pal, base, ref, fig, kL, kR, pR = ctx
    dl, dr = POSES[name]
    best = None
    for off in (0.0, 1.0, 2.0):                                   # 検査に通る最小の拳のずらし量を選ぶ
        pose = {}
        sl = arm_spec(kL, dl, PIVOT_L, off); sr = arm_spec(kR, None if dr is None else -dr, pR, off)
        if sl: pose['L'] = sl
        if sr: pose['R'] = sr
        C, Pm, src = layers.compose(fig, pose)
        checks = []
        if 'L' in pose: checks.append(('左袖口', Pm == layers.ARM_L, np.where(kL.mask, ref, -1), (seg.WH, seg.WHS)))
        if 'R' in pose: checks.append(('右袖口', Pm == layers.ARM_R, np.where(kR.mask, kR.src, -1), (seg.WH, seg.WHS)))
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
        if ok and need <= seg.SPEC_W:
            seg.export(C, pal, os.path.join(OUT, 'hero_%s.png' % name))
    print('--- 書き出し: ' + ', '.join(n for n, r in results.items() if r[0] and r[1] <= seg.SPEC_W))
    wide = [(n, r[1]) for n, r in results.items() if r[0] and r[1] > seg.SPEC_W]
    if wide: print('--- 検査は合格だが160に入らず書き出していない: ' + ', '.join('%s(必要幅%d)' % w for w in wide))
    ng = [n for n, r in results.items() if not r[0]]
    if ng: print('--- 不合格: ' + ', '.join(ng))
    np.save(os.path.join(os.environ.get('DOTART_PREVIEW', '/tmp'), 'hero_poses.npy'), {n: r[2] for n, r in results.items()}, allow_pickle=True)
