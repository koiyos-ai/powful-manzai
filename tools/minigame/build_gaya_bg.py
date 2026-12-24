# -*- coding: utf-8 -*-
"""ひな壇ガヤの収録スタジオを、ユーザーが Gemini で作った原画からドット絵にする。

  python3 tools/minigame/build_gaya_bg.py

原画: images/bg/src/gaya_studio.jpg / 出力: images/bg/own/gaya_studio.png(正方形。画面の上半分いっぱいに出す)
- 切り抜く所(CROP)は、うしろの列の芸人の足がひな壇の上の段に乗り、段の左のふちが列の左端にそろう所。
- 粗さと色数は、ほかの背景(tools/bg/build_bg.py)と同じ(画面で1点=約1.25、48色)。
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CROP = (112, 0, 932, 820)   # 原画1024x1024の中の(左,上,右,下)
PX, COLORS = 312, 48

im = Image.open(os.path.join(ROOT, 'images', 'bg', 'src', 'gaya_studio.jpg')).convert('RGB').crop(CROP).resize((PX, PX), Image.LANCZOS)
q = im.quantize(colors=COLORS, method=Image.Quantize.MAXCOVERAGE, kmeans=3, dither=Image.Dither.NONE)
out = os.path.join(ROOT, 'images', 'bg', 'own', 'gaya_studio.png')
q.save(out, optimize=True)
print(out, q.size, os.path.getsize(out))
