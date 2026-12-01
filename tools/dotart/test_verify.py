# -*- coding: utf-8 -*-
"""verify_combos.py が欠陥を本当に見つけるかの試験。書き出したファイルの複製をわざと壊し、検出されるかを見る。
  python3 tools/dotart/test_verify.py      (全部正しく判定できなければ終了コード1)
検査は「全部合格」でも、甘ければ同じ結果が出る。検査そのものを試すための試験。"""
import os, sys, shutil, tempfile, io, contextlib, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_hero as bh, verify_combos as vc

def edit(fn, f):
    def m(T):
        p = os.path.join(T, fn); a = np.asarray(Image.open(p).convert('RGBA')).copy(); f(a); Image.fromarray(a).save(p)
    return m
def shift_x(a): b = np.zeros_like(a); b[:, 2:] = a[:, :-2]; a[:] = b
def shift_y(a): b = np.zeros_like(a); b[1:] = a[:-1]; a[:] = b
def semi(a): ys, xs = np.where(a[..., 3] > 0); a[ys[0], xs[0], 3] = 128
def offpal(a): ys, xs = np.where(a[..., 3] > 0); a[ys[10], xs[10], :3] = (1, 2, 3)
def arm_over_face(a): a[70:76, 100:150] = (236, 22, 28, 255)
def hole(a): a[140, 120] = (0, 0, 0, 0)
def spur(a): ys, xs = np.where(a[..., 3] > 0); x = xs.min(); y = ys[xs == x][0]; a[y, x-1] = a[y, x]
def floating(a): a[10, 5] = (26, 18, 22, 255)

CASES = [('顔プレートを2ドット横にずらす', edit('face_hero_suberi.png', shift_x), True),
         ('顔プレートを1ドット下にずらす', edit('face_yada_odoroki.png', shift_y), True),
         ('顔プレートに半透明', edit('face_yada_warai.png', semi), True),
         ('パレット外の色', edit('hero_sideL.png', offpal), True),
         ('腕が顔の前を横切る', edit('hero_lowR.png', arm_over_face), True),
         ('体に閉じた穴', edit('yada_upL.png', hole), True),
         ('輪郭に1ドットのトゲ', edit('hero_banzai.png', spur), True),
         ('宙に浮いた1ドット', edit('yada_sideR.png', floating), True),
         ('何も壊さない(対照)', lambda T: None, False)]

def main():
    bad = 0
    for name, mutate, expect_fail in CASES:
        T = tempfile.mkdtemp(); shutil.rmtree(T); shutil.copytree(bh.OUT, T); mutate(T)
        old = bh.OUT; bh.OUT = T; buf = io.StringIO()
        with contextlib.redirect_stdout(buf): code = vc.main()
        bh.OUT = old; shutil.rmtree(T)
        ok = (code != 0) == expect_fail; bad += not ok
        print('%-22s → %s' % (name, ('検出した' if code else '合格') + ('' if ok else '  ★判定が誤り')))
    print('検査の試験: %s' % ('全ケース正しく判定' if not bad else '%d ケース誤り' % bad))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
