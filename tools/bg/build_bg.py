# -*- coding: utf-8 -*-
"""シナリオの背景画像を「みんちりえ」(https://min-chi.material.jp/)の素材から作る。

  python3 tools/bg/build_bg.py          # ドット化して images/bg/mc/<背景ID>_<時間帯>.png と data/backgrounds.json を書く
  python3 tools/bg/build_bg.py --raw    # 加工なし(1920x1080のjpg)で書く

- 2026-12-18 ユーザー決定: 一般的な場所の背景はみんちりえの素材を使う(作者1人の手描きで絵柄がそろう)。
  ドット化は「一度試して、合わなければそのまま使う」(--raw に切り替える)。
- 規約(各素材ページ): 商用OK・加工OK・クレジット任意・素材としての再配布と販売は禁止(加工の有無に関わらず)。
  リポジトリが公開のあいだは画像を git に入れない(.gitignore の images/bg/mc/)。元画像は tools/bg/_cache/ に置く(同じく git に入れない)。
- 劇場・舞台などゲーム固有の場所はみんちりえに無い。ユーザーが Gemini で作った原画(images/bg/src/)を OWN に足す
  (2026-12-19〜。プロンプトは tools/bg/GEMINI_PROMPTS.md)。こちらは自前の絵なので、出力 images/bg/own/ も git に入れる。
- 絵の無い場所は色のまま(success-play の BG_COLORS)。
"""
import json
import os
import subprocess
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CACHE = os.path.join(ROOT, 'tools', 'bg', '_cache')
OUT_DIR = os.path.join(ROOT, 'images', 'bg', 'mc')
OWN_DIR = os.path.join(ROOT, 'images', 'bg', 'own')
OUT_JSON = os.path.join(ROOT, 'data', 'backgrounds.json')
URL = 'https://min-chi.material.jp/mc/materials/background-c/{slug}/{slug}_{n}.jpg'

# 背景ID → (みんちりえの素材名, {時間帯: 素材の番号})。番号は素材ページの差分の並び順(1から)
# 時間帯が無いものは昼の絵を使う(画面側)
BG = {
    'yada_room': ('cluttered_room',       {'day': 6, 'evening': 7, 'night': 8}),   # 少し散らかった部屋(矢田の部屋)
    'apartment': ('apartment',            {'day': 1, 'evening': 2, 'night': 3}),   # アパート(前・外階段・玄関・ポスト)
    'street':    ('urban_street',         {'day': 1, 'evening': 2, 'night': 3}),   # 都会の街中(駅前・陸橋 等)
    'shopping':  ('shopping_arcade',      {'day': 1, 'evening': 2, 'night': 3}),   # アーケード商店街(特設ステージ・古本屋・テーラー)
    'river':     ('levee_trail',          {'day': 1, 'evening': 2, 'night': 3}),   # 川沿いの土手の遊歩道(河川敷・土手)
    'park':      ('small_playground',     {'day': 1, 'evening': 2, 'night': 3}),   # 住宅街の公園(2026-12-19 ネタ合わせの場所に公園を足すため河川敷から分けた)
    'cafe':      ('cafe',                 {'day': 1, 'evening': 2, 'night': 3},    # 喫茶店(2026-12-19 同上。ファミレスから分けた)
                  (0.42, 0.08, 1.0, 0.73)),   # 手前の丸テーブルを外してカウンター側を切り抜く(2026-12-19ユーザー指摘「テーブルの上に立っているように見える」)
    'izakaya':   ('izakaya_table',        {'day': 1}),                             # 居酒屋のテーブル席(居酒屋・料理店・カウンターの店)
    'famires':   ('casual_restaurant',    {'day': 1, 'evening': 2, 'night': 3}),   # 飲食店の店内(ファミレス)
    'office':    ('office',               {'day': 1}),                             # 事務所(会議室・平成レトロの事務所)
    'conbini':   ('in_convenience_store', {'day': 1}),                             # コンビニの店内
}

# ユーザーが Gemini で作った原画 背景ID → {時間帯: 原画のパス(ROOT から)}
OWN = {
    'backstage': {'day': 'images/bg/src/backstage_day.jpg'},   # 劇場の楽屋(2026-12-19ユーザー採用「ドット絵加工して採用」)
    'wings':     {'day': 'images/bg/src/wings_day.jpg'},       # 劇場の舞台袖(2026-12-19ユーザー提供)
    'room':      {'day': 'images/bg/src/room_day.jpg',         # 主人公の部屋=古い木造アパートの六畳一間(2026-12-19ユーザー提供。みんちりえの部屋は「きれいすぎる」)
                  'evening': 'images/bg/src/room_evening.jpg', 'night': 'images/bg/src/room_night.jpg'},   # 夕方・夜(照明あり)も2026-12-19
    'stage':     {'day': 'images/bg/src/stage_day.jpg'},       # 劇場の舞台(黒い幕・スポットライト・スタンドマイク)。2026-12-19ユーザー指示「劇場出番の舞台を一枚目で」=漫才プレイの劇場出番の舞台にも使う
    'osaka':     {'day': 'images/bg/src/osaka_day.png'},       # 大阪(通天閣の見える商店街)。2026-12-19ユーザー提供「美咲との大阪のシーン用」=S-17 の大阪の場面と、美咲の電話の右側
    'theater_front': {'day': 'images/bg/src/theater_front_day.jpg'},   # 劇場の前(2026-12-20ユーザー提供「劇場前のイラストです。ドット絵加工してイベント背景に組み込んで」)。夕方・雨も昼の絵
    'm1_yosen':  {'day': 'images/bg/src/m1_yosen_day.jpg'},    # MIグランプリ予選(1回戦〜準決勝)の舞台(白い床・大きなモニター・照明の吊られたスタジオ)。2026-12-20ユーザー提供「こちらをM1予選舞台背景にして」=漫才プレイのMIグランプリ予選の舞台
    'm1_revival': {'day': 'images/bg/src/m1_revival_day.jpg'},   # MIグランプリ敗者復活戦の舞台(冬の夕暮れの屋外・鉄骨の仮設ステージ・かがり火)。2027-01-01ユーザー提供「敗者復活戦です」=S-26 と、漫才プレイの敗者復活戦の舞台
    'gp_stage':  {'day': 'images/bg/src/gp_stage_day.jpg'},    # 演芸グランプリの舞台(緑のスタジオ・電球のアーチ・大きなモニター)。2027-01-01ユーザー提供「演芸グランプリはこちらで」=S-10 と、漫才プレイの演芸グランプリの舞台
    'gp_judges': {'day': 'images/bg/src/gp_judges_day.jpg'},   # 演芸グランプリの審査員席(モニター付きの机が5つ)。同上。S-10 の審査のあいだ。席に座る人とモニターの○△はゲームが重ねる
    'm1_final':  {'day': 'images/bg/src/m1_final_day.jpg'},    # MIグランプリ決勝(ファーストラウンド・最終決戦)の舞台(金色のセット・中央の登場口と階段・センターマイク)。2026-12-20ユーザー提供「こちらをドット絵加工し採用で」(1枚目の案から「M」の文字を外すなど手直し済み)=漫才プレイのMIグランプリ決勝の舞台
    'ogiri':     {'day': 'images/bg/src/ogiri_venue.jpg'},     # 大喜利ライブの会場(S-28)。ミニゲームの会場と同じ原画の、舞台のところ(2026-12-23)
    'announce':  {'day': 'images/bg/src/announce_day.jpg'},    # 決勝進出者発表(芸人が並ぶホール。2026-12-20ユーザー提供)。S-25 の準決勝会場の大部屋
}

OWN_CROP = {'ogiri': (0, 0.40, 1, 0.905)}   # 縦長の原画から切り抜く所(左,上,右,下の割合)

# ドット化: キャラのドット(画面で約1.24px)と同じ粗さ。背景の窓(高さ約387px)に cover で出すと 1px≒1.24px になる高さ
PX_W, PX_H, PX_COLORS = 555, 312, 48


def fetch(slug, n):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, '%s_%d.jpg' % (slug, n))
    if not os.path.exists(path):
        subprocess.run(['curl', '-sfL', '--max-time', '60', '-A', 'Mozilla/5.0', '-o', path, URL.format(slug=slug, n=n)], check=True)
    return path


def make(im, crop, out_dir, bg, t, raw):
    """原画 → 画面用の絵。crop=(左,上,右,下)は原画に対する割合。高さはどれも同じ(ドット化なら PX_H)にして、画面での点の大きさをそろえる"""
    if crop:
        w, h = im.size
        im = im.crop((round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h)))
    if raw:
        name = '%s_%s.jpg' % (bg, t)
        im.resize((round(1080 * im.width / im.height), 1080), Image.LANCZOS).save(os.path.join(out_dir, name), quality=85)
    else:
        name = '%s_%s.png' % (bg, t)
        small = im.resize((round(PX_H * im.width / im.height), PX_H), Image.LANCZOS)
        if bg == 'ogiri':   # 細い青と赤の光が灰色に落ちないように、左右のふちを増やした見本から色を選ぶ(tools/minigame/build_ogiri_bg.py と同じ考え方)
            e = 16
            ref = Image.new('RGB', (small.width + e * 16, small.height))
            ref.paste(small, (0, 0))
            for i in range(8):
                ref.paste(small.crop((0, 0, e, small.height)), (small.width + e * 2 * i, 0))
                ref.paste(small.crop((small.width - e, 0, small.width, small.height)), (small.width + e * (2 * i + 1), 0))
            q = small.quantize(palette=ref.quantize(colors=PX_COLORS, method=Image.Quantize.MEDIANCUT, kmeans=3), dither=Image.Dither.NONE)
        elif bg == 'm1_revival':   # 灰色の多い絵なので、火と電球のオレンジ・夕暮れの空の紫を増やした見本から色を選ぶ(そのままだと灰色に落ちて昼に見える)
            get = lambda im: [im.getpixel((x, y)) for y in range(im.height) for x in range(im.width)]
            px = get(small)
            px += [p for p in px if max(p) - min(p) > 70 and p[0] > p[2]] * 6 + get(small.crop((195, 35, 355, 155))) + get(small.crop((238, 105, 316, 155))) * 4
            ref = Image.new('RGB', (small.width, -(-len(px) // small.width)), px[0])
            ref.putdata(px)
            q = small.quantize(palette=ref.quantize(colors=PX_COLORS, method=Image.Quantize.MEDIANCUT, kmeans=3), dither=Image.Dither.NONE)
        elif bg in ('gp_stage', 'gp_judges'):   # 電球のオレンジがクリーム色に落ちないように、オレンジの点を増やした見本から色を選ぶ
            px = [small.getpixel((x, y)) for y in range(small.height) for x in range(small.width)]
            px += [p for p in px if p[0] > 190 and p[0] - p[1] > 45] * 12
            ref = Image.new('RGB', (small.width, -(-len(px) // small.width)), px[0])
            ref.putdata(px)
            q = small.quantize(palette=ref.quantize(colors=PX_COLORS, method=Image.Quantize.MEDIANCUT, kmeans=3), dither=Image.Dither.NONE)
        else:
            q = small.quantize(colors=PX_COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        q.save(os.path.join(out_dir, name), optimize=True)
    return name


def main():
    raw = '--raw' in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(OWN_DIR, exist_ok=True)
    images = {}
    for bg, (slug, times, *opt) in BG.items():
        crop = opt[0] if opt else None
        for t, n in times.items():
            name = make(Image.open(fetch(slug, n)).convert('RGB'), crop, OUT_DIR, bg, t, raw)
            images.setdefault(bg, {})[t] = 'images/bg/mc/' + name
    for bg, times in OWN.items():
        for t, src in times.items():
            name = make(Image.open(os.path.join(ROOT, src)).convert('RGB'), OWN_CROP.get(bg), OWN_DIR, bg, t, raw)
            images.setdefault(bg, {})[t] = 'images/bg/own/' + name
    images['sento'] = {'day': 'images/bg/own/sento_day.png'}   # 銭湯(N-19)。絵は tools/bg/build_sento.py が描く(2027-01-01)
    images['room_tv'] = {'day': 'images/bg/own/room_tv_day.png'}   # 主人公の部屋(夜)のテレビがついている絵。tools/bg/build_room_tv.py が room_night から作る(2027-01-01)
    images['gaya'] = {'day': 'images/bg/own/gaya_studio.png'}   # ひな壇ガヤのスタジオ。絵は tools/minigame/build_gaya_bg.py が作る(テレビの収録の場面で使う・2026-12-25)
    data = {'_note': 'tools/bg/build_bg.py が書く。背景の絵: みんちりえ https://min-chi.material.jp/ (images/bg/mc)・ユーザーが Gemini で作った原画 (images/bg/own)',
            'pixel': not raw, 'images': images}
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('背景 %d か所 / %d 枚 (%s) → %s' % (len(images), sum(len(v) for v in images.values()), 'ドット化' if not raw else '加工なし', OUT_DIR))


if __name__ == '__main__':
    main()
