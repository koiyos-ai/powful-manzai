# -*- coding: utf-8 -*-
"""シナリオの背景画像を「みんちりえ」(https://min-chi.material.jp/)の素材から作る。

  python3 tools/bg/build_bg.py          # ドット化して images/bg/mc/<背景ID>_<時間帯>.png と data/backgrounds.json を書く
  python3 tools/bg/build_bg.py --raw    # 加工なし(1920x1080のjpg)で書く

- 2026-12-18 ユーザー決定: 一般的な場所の背景はみんちりえの素材を使う(作者1人の手描きで絵柄がそろう)。
  ドット化は「一度試して、合わなければそのまま使う」(--raw に切り替える)。
- 規約(各素材ページ): 商用OK・加工OK・クレジット任意・素材としての再配布と販売は禁止(加工の有無に関わらず)。
  リポジトリが公開のあいだは画像を git に入れない(.gitignore の images/bg/mc/)。元画像は tools/bg/_cache/ に置く(同じく git に入れない)。
- 劇場・舞台などゲーム固有の場所はここに無い(シナリオの bg は色のまま。success-play の BG_COLORS)。
"""
import json
import os
import subprocess
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CACHE = os.path.join(ROOT, 'tools', 'bg', '_cache')
OUT_DIR = os.path.join(ROOT, 'images', 'bg', 'mc')
OUT_JSON = os.path.join(ROOT, 'data', 'backgrounds.json')
URL = 'https://min-chi.material.jp/mc/materials/background-c/{slug}/{slug}_{n}.jpg'

# 背景ID → (みんちりえの素材名, {時間帯: 素材の番号})。番号は素材ページの差分の並び順(1から)
# 時間帯が無いものは昼の絵を使う(画面側)
BG = {
    'room':      ('cluttered_room',       {'day': 6, 'evening': 7, 'night': 8}),   # 少し散らかった部屋(主人公の部屋・矢田の部屋)
    'apartment': ('apartment',            {'day': 1, 'evening': 2, 'night': 3}),   # アパート(前・外階段・玄関・ポスト)
    'street':    ('urban_street',         {'day': 1, 'evening': 2, 'night': 3}),   # 都会の街中(駅前・劇場の前・陸橋 等)
    'shopping':  ('shopping_arcade',      {'day': 1, 'evening': 2, 'night': 3}),   # アーケード商店街(特設ステージ・古本屋・テーラー・銭湯)
    'river':     ('levee_trail',          {'day': 1, 'evening': 2, 'night': 3}),   # 川沿いの土手の遊歩道(河川敷・土手)
    'park':      ('small_playground',     {'day': 1, 'evening': 2, 'night': 3}),   # 住宅街の公園(2026-12-19 ネタ合わせの場所に公園を足すため河川敷から分けた)
    'cafe':      ('cafe',                 {'day': 1, 'evening': 2, 'night': 3}),   # 喫茶店(2026-12-19 同上。ファミレスから分けた)
    'izakaya':   ('izakaya_table',        {'day': 1}),                             # 居酒屋のテーブル席(居酒屋・料理店・カウンターの店)
    'famires':   ('casual_restaurant',    {'day': 1, 'evening': 2, 'night': 3}),   # 飲食店の店内(ファミレス)
    'office':    ('office',               {'day': 1}),                             # 事務所(会議室・平成レトロの事務所)
    'conbini':   ('in_convenience_store', {'day': 1}),                             # コンビニの店内
}

# ドット化: キャラのドット(画面で約1.24px)と同じ粗さ。背景の窓(高さ約387px)に cover で出すと 1px≒1.24px になる高さ
PX_W, PX_H, PX_COLORS = 555, 312, 48


def fetch(slug, n):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, '%s_%d.jpg' % (slug, n))
    if not os.path.exists(path):
        subprocess.run(['curl', '-sfL', '--max-time', '60', '-A', 'Mozilla/5.0', '-o', path, URL.format(slug=slug, n=n)], check=True)
    return path


def main():
    raw = '--raw' in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    images = {}
    for bg, (slug, times) in BG.items():
        for t, n in times.items():
            im = Image.open(fetch(slug, n)).convert('RGB')
            if raw:
                name = '%s_%s.jpg' % (bg, t)
                im.resize((1920, 1080), Image.LANCZOS).save(os.path.join(OUT_DIR, name), quality=85)
            else:
                name = '%s_%s.png' % (bg, t)
                small = im.resize((PX_W, PX_H), Image.LANCZOS)
                small.quantize(colors=PX_COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(os.path.join(OUT_DIR, name), optimize=True)
            images.setdefault(bg, {})[t] = 'images/bg/mc/' + name
    data = {'_note': 'tools/bg/build_bg.py が書く。背景の絵: みんちりえ https://min-chi.material.jp/',
            'pixel': not raw, 'images': images}
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('背景 %d か所 / %d 枚 (%s) → %s' % (len(images), sum(len(v) for v in images.values()), 'ドット化' if not raw else '加工なし', OUT_DIR))


if __name__ == '__main__':
    main()
