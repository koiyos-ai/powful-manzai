# -*- coding: utf-8 -*-
"""島本伸一が、首元に手をやってネクタイを直すしぐさ(ひな壇ガヤの司会。2026-12-23 ユーザー指示
「島本はネクタイを直すしぐさがポイント。首元に手をやって左右に手を細かく動かします」
「ゴシゴシではなく、BGMのテンポにあわせてチャッチャッと。手が右に、左に」「チャチャッは半拍に」)。
  python3 tools/dotart/build_shimamoto_tie.py [出力フォルダ]
体と顔は承認済みの judge_shimamoto.png のまま1ドットも変えず、その上に 前腕(袖)・袖口・手 を重ねる。
手は指のない丸い手で、大きさは本人の原画(shimamoto_source.jpg)の拳と同じ約20ドット。光は右上(影は左下)。
コマ: _tie_up=手を上げる途中 / _tie_c=首元 / _tie_r・_tie_l=画面の右・左で止まる / _tie_r2・_tie_l2=動いた瞬間の行きすぎ(手が動くとネクタイの下も1ドット動く)
出力: judge_shimamoto_tie_{up,c,r,r2,l,l2}.png (192x192・既定は images/px2)
新橋(2026-12-24 ユーザー指示「新橋のネクタイしぐさも作って」。練習で島本の役をする): 同じ腕の付け方で、体は shinbashi_base.png、
袖=紺・袖口=黒いシャツ・手は本人の色。司会の位置では胸から上しか映らないので、島本と同じ高さで切る。出力 shinbashi_tie_*.png
"""
import os, sys, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); PX = os.path.join(HERE, '..', '..', 'images', 'px2')
Y, X = np.mgrid[0:192, 0:192].astype(float)
BOTTOM = 134                     # バストアップの切り口(build_judges.BOTTOM_FULL)
ELBOW = (66.0, 141.0)            # ひじ(切り口の少し下)
HAND = (95.0, 116.0)             # 首元の手の中心
R = 9.6                          # 手の半径(線を含む)
SLEEVE = 8.2                     # 袖の半分の太さ(線を含む)
STEP, OVER = 4, 6                # 左右に動かすドット数 / 動いた瞬間だけ行きすぎるドット数(「チャッ」と止まって見せる)
FRAMES = {'up': (-9, 11), 'c': (0, 0), 'r': (STEP, 0), 'r2': (OVER, 0), 'l': (-STEP, 0), 'l2': (-OVER, 0)}

def frame(base, col, dx, dy, tie=(28, 30)):
    o = base.copy(); put = lambda m, c: o.__setitem__(m & (Y <= BOTTOM), col[c] + (255,))
    if dx and not dy:            # 手に引かれて、ネクタイの下のほうも1ドット動く
        s = 1 if dx > 0 else -1
        ys, xs = np.where(np.isin(base[..., 0], tie) & (Y >= 118) & (Y <= 130) & (abs(X - 96) < 7))
        o[ys, xs + s] = base[ys, xs]
    hx, hy = HAND[0] + dx, HAND[1] + dy; ex, ey = ELBOW
    d = np.array([hx - ex, hy - ey]); L = np.hypot(*d); u = d / L
    along = (X - ex) * u[0] + (Y - ey) * u[1]; side = (X - ex) * -u[1] + (Y - ey) * u[0]     # side>0=腕の下側
    wid = SLEEVE - 1.0 * np.clip(along / L, 0, 1)                                          # 手首へ向けて少し細く
    end = L - 11.5                                                                        # 袖の終わり
    arm = (along <= end) & (along > -6) & (abs(side) <= wid)
    put(arm, 'k'); inn = (along <= end - 1.4) & (along > -6) & (abs(side) <= wid - 1.5)
    put(inn, 'suit'); put(inn & (side > wid - 5.2), 'suitsh')
    cuff = (along > end - .6) & (along <= end + 3) & (abs(side) <= wid - .2); put(cuff, 'k')
    put((along > end - .1) & (along <= end + 3) & (abs(side) <= wid - 1.7), 'shirt')
    r = np.hypot(X - hx, (Y - hy) * 1.04); put(r <= R, 'k'); put(r <= R - 1.5, 'skin')
    put((r <= R - 1.5) & (np.hypot(X - hx - 2.6, Y - hy + 2.6) > R - 1.1), 'skinsh')
    put((abs(X - hx - 3) <= 1.6) & (abs(Y - hy + 4) <= 1.1), 'hi')
    return o

def main(out):
    for src, dst, col, tie in CHARS: one(out, src, dst, col, tie)

def one(out, src, dst, col, tie):
    base = np.array(Image.open(os.path.join(PX, src)).convert('RGBA')); base[BOTTOM + 1:] = 0
    print(dst)
    for n, (dx, dy) in FRAMES.items():
        o = frame(base, col, dx, dy, tie); Image.fromarray(o).save(os.path.join(out, dst + '_%s.png' % n), optimize=True)
        ch = (o != base).any(2); ys, xs = np.where(ch)
        print(n, '変えた範囲 x%d-%d y%d-%d' % (xs.min(), xs.max(), ys.min(), ys.max()), '切り口より下', int((o[BOTTOM + 1:, :, 3] > 0).sum()))
# 色は judge_shimamoto.png にあるものだけを使う
COL = dict(k=(6, 2, 2), suit=(58, 60, 68), suitsh=(48, 50, 58), shirt=(252, 252, 250), skin=(254, 205, 164), skinsh=(248, 158, 116), hi=(252, 252, 250))
# 新橋(色は shinbashi_base.png にあるものだけ)
COL_S = dict(k=(26, 18, 22), suit=(46, 58, 100), suitsh=(30, 38, 70), shirt=(50, 50, 58), skin=(250, 204, 170), skinsh=(238, 160, 125), hi=(250, 250, 250))
CHARS = [('judge_shimamoto.png', 'judge_shimamoto_tie', COL, (28, 30)), ('shinbashi_base.png', 'shinbashi_tie', COL_S, (72, 46))]
if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else PX)
