# -*- coding: utf-8 -*-
"""MIグランプリ決勝の審査員のバストアップ(2026-12-19 ユーザーの原画。ART_RULES §6)。
  python3 tools/dotart/build_judges.py [出力フォルダ]
- 2026-12-19 ユーザー指示「審査員らはバストアップのみでOK。表情もポーズも不要。ドット絵加工するのみでよい」。
  台本の【演出:〇〇のドット絵(アップ)】(SCRIPTS S-23 審査員発表)に使う絵。
- 原画は Gemini で作った胸から上の絵(864x1152・白い背景)。頭の大きさ(髪の上端〜あご)を立ち絵の主人公と
  同じ約102ドットにそろえ(1ドット=原画の6.5px)、頭のてっぺんを y=4、顔の中心を体の中心(書き出し x=96)に置く。
  下は y=BOTTOM で水平に切る(切り口には線を引かない)。
- 梅田一志: ほうれい線(目頭の下の薄い橙の短い線)を「やや濃く大きく」(2026-12-19 ユーザー指示)。
  形は原画の線をそのまま使い、上の端(目頭側)を中心に FOLD_SCALE 倍に広げ、色を濃くする。
- 鵠沼美代子: 「首も短く。短くというより他のキャラのように肩からすぐ顔に」(2026-12-19 ユーザー指示)。
  あごの下(原画 y=NECK_CUT)で絵を上下に分け、体の側を NECK_UP px 持ち上げて肩をあごの高さに。
  あごの下に残る首の肌は、中に着ている黒い服の色で埋める。ほうれい線(細い茶色の線)は縮小で消えるので、
  原画の線をそのままドットに写す。
- 島本伸一・オールド阪急・朝日(2026-12-19 ユーザーの原画): 原画は主人公と同じ型の全身の絵(768x1290・赤いスーツ)。
  1ドット=原画の S_FULL px(耳から耳が主人公の立ち絵とほぼ同じ幅)、あご(肌の最後の行)を y=CHIN_FULL にそろえる
  (朝日は髪が薄く頭のてっぺんが低いので、てっぺんではなくあごでそろえる)。
  服は「朝日はストライプのスーツ。島本は黒スーツで」(2026-12-19 ユーザー指示): 赤いスーツの色を塗り替え、
  朝日は上着に縦のストライプ(STRIPE ドットおき)を入れる。
  縮小で消える細い線(朝日のしわ・眼鏡のふち、島本の眉間のしわ)は原画の線の芯を1ドットの線として写し、
  島本の瞳のハイライト(白い点)は横2ドットの白で戻す。服の色は「島本はネクタイ黒、朝日はブラウン」(2026-12-19 ユーザー指示)。
- 多摩川気らく・北村清彦(2026-12-19 ユーザーの原画・同じ型の全身の絵): 服は原画のまま。
- 梅田の体: 「梅田の体の縮尺がおかしい。主人公ボディの色違いにして。色構成は今のままで」(2026-12-19 ユーザー指示)。
  頭は原画のドット、体は主人公の立ち姿の部位ラベルを梅田の色で塗る(hero_body)。
- 綿貫正義・中津連二(2026-12-20 ユーザーの原画・同じ型の全身の絵。「二人ともバストアップのみ表情なしポーズなしで」):
  綿貫は「開襟シャツで」(原画のまま・ネクタイなし)。原画が 832x1248 で頭が少し小さいので s=5.7。
  中津は原画だけで作る(2026-12-20 ユーザー指示「矢田の輪郭流用しなくてよい。中津だけで作って」。最初の指示
  「矢田の輪郭を流用」で矢田の頭の形に差し替えたが、矢田の絵が残って見えたため取りやめ)。
  服は「グレーのスーツに白シャツ、紺ネクタイで」(2026-12-20 ユーザー指示): 赤いスーツと黄色のネクタイを塗り替える。
- 景品(2026-12-20 ユーザーの原画): 「ちょっと面長になりすぎたので縮尺は枚方と揃えて」「黒スーツに黄色ネクタイで」。
  目の下〜あごを縦に縮めて枚方の顔の比率に合わせる(squash。プレビューを見て「OK」2026-12-20 ユーザー)。
  「額をもっと狭く、顔の下半分に余白が欲しい。輪郭はそのままで、顔のパーツのみを上に」(ユーザー指示):
  眉・目・その間の影・頬だけを8ドット上げる(move_parts。6/8/10ドットの比べから「8ドット上げで確定」2026-12-20 ユーザー)。
- 萬田ジュリア(2026-12-22 ユーザーの原画・同じ型の全身の絵): 「ドット絵加工してバストアップのみ表情なしポーズなしで」。
  黒いスーツと白いTシャツは原画の色のまま。目の下の線は縮小で切れるので、線の芯を1ドットの線で写す。
出力: <出力フォルダ>/judge_<id>.png (192x192・既定は images/px2)
"""
import os, sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg, qc, layers, build_hero as bh

S = 6.5            # 原画px / ドット
TOP = 4            # 頭のてっぺんの行
BOTTOM = 141       # この行まで描く(その下は切る。鵠沼の原画の下端の線より上)
CX = 128           # 顔の中心(作業座標。書き出しでは x=96)
FOLD_SCALE = 1.5   # 梅田のほうれい線を広げる倍率
NECK_CUT, NECK_UP = 805, 39   # 鵠沼: あごの下で分ける行(原画)/ 体を持ち上げる量(原画px=6ドット)
S_FULL, CHIN_FULL = 6.0, 107  # 全身の原画(島本・朝日): 原画px / ドット と、あごの行
BOTTOM_FULL = 134             # 全身の原画の切る行(その下に袖口と手が出るので、その上で切る)
STRIPE = 4                    # 朝日のスーツのストライプの間隔(ドット)
NEAR, LUM_DARK = 5, 110       # 細い線を写すとき: 太い線・髪の際から除く幅(原画px)/ 濃い線(眼鏡のふち)とみなす明るさ
OPEN_K, MIN_PX, MIN_DOTS = 9, 30, 3   # 太い線とみなす太さ(原画px)/ ごみとして捨てる線の大きさ(原画px・ドット)
HOLE_PX = 400                 # 線に囲まれたこの大きさ(原画px)までのすき間は線の中として埋める(筆の形のしわ)

# 色(原画の k-means の代表色)。名前が k で始まるものは線(K)として扱う
JUDGES = {
    'umeda': dict(
        name='梅田一志', src='umeda_source.jpg', cx=431, top=140,
        pal=[('k', (2, 1, 1)), ('k', (2, 3, 10)), ('k', (20, 4, 1)), ('k', (13, 15, 27)), ('k', (29, 31, 44)),
             ('suitdk', (32, 37, 65)), ('brow_dk', (62, 35, 18)), ('suit', (48, 57, 88)), ('tiedk', (56, 60, 60)),
             ('tie', (88, 83, 69)), ('tiehi', (112, 116, 120)), ('hairsh', (194, 154, 92)), ('shirtsh', (157, 171, 203)),
             ('hairmid', (206, 166, 122)), ('cheek', (253, 151, 137)), ('sks', (250, 158, 115)), ('sk2', (249, 179, 141)),
             ('whs', (204, 204, 219)), ('hair', (237, 207, 135)), ('skmid', (238, 202, 165)), ('sk', (254, 206, 165)),
             ('hairhi', (253, 234, 189)), ('shirt', (229, 239, 252)), ('wh', (252, 252, 250))],
        # ほうれい線: 原画で線のある範囲(x0, y0, x1, y1)と、広げる中心(線の上の端=目頭側)
        folds=[((330, 628, 380, 662), (372, 637)), ((488, 628, 532, 662), (495, 638))],
        fold_color=(222, 122, 88),
        # 体は主人公の立ち姿の色違い(2026-12-19 ユーザー指示「梅田の体の縮尺がおかしい。主人公ボディの色違いにして。
        # 色構成は今のままで」)。主人公の部位ラベル -> 梅田の色の名前。ネクタイの柄(tiehi)は斜めの線で入れる
        hero_body=dict(chin=104, neck=2, map={seg.K: 'k', seg.SUIT: 'suit', seg.SUITSH: 'suitdk', seg.SHOESH: 'suitdk',
                                      seg.WH: 'shirt', seg.WHS: 'shirtsh', seg.TIE: 'tie', seg.TIESH: 'tiedk',
                                      seg.SK: 'sk', seg.SKS: 'sks', seg.CHEEK: 'sks'},
                       body=('suitdk', 'suit', 'tiedk', 'tie', 'tiehi', 'shirtsh', 'shirt'), pattern='tiehi'),
        bottom=BOTTOM_FULL),
    'kugenuma': dict(
        name='鵠沼美代子', src='kugenuma_source.jpg', cx=428, top=120,
        pal=[('k', (4, 1, 2)), ('k', (23, 2, 2)), ('innerdk', (26, 25, 25)), ('hairdk', (57, 15, 9)), ('inner', (51, 49, 48)),
             ('hairdk2', (94, 45, 35)), ('hair2', (116, 44, 33)), ('redsh', (179, 23, 28)), ('hair3', (134, 59, 42)),
             ('innerhi', (85, 82, 79)), ('red2', (210, 37, 41)), ('red', (236, 36, 40)), ('hair4', (150, 78, 55)),
             ('hair', (171, 81, 51)), ('hairhi2', (197, 110, 80)), ('pearlsh', (157, 131, 123)), ('redhi', (244, 97, 101)),
             ('hairhi', (226, 141, 106)), ('sks', (239, 161, 135)), ('pearl', (202, 193, 189)), ('sk2', (244, 190, 166)),
             ('sk', (254, 221, 193)), ('wh', (251, 250, 248))],
        folds_copy=((320, 660, 545, 745), 170),   # ほうれい線: 範囲と、線とみなす明るさの上限
        fold_color=(130, 74, 54)),
    # 全身の原画(主人公と同じ型)。chin=原画のあご(顔の中心の列で肌が終わる行)。同じ名前の色は同じラベル
    'shimamoto': dict(
        name='島本伸一', src='shimamoto_source.jpg', cx=383, chin=708, s=S_FULL,
        pal=[('k', (6, 2, 2)), ('suitdk', (47, 2, 1)), ('hairdk', (24, 24, 24)), ('suitsh', (100, 3, 4)),
             ('hair', (46, 45, 45)), ('hair', (49, 48, 48)), ('suitsh', (153, 5, 9)), ('suitm', (181, 1, 4)),
             ('hairhi', (82, 76, 73)), ('suitm', (205, 10, 16)), ('suit', (229, 11, 18)), ('suit', (243, 8, 15)),
             ('suit', (244, 10, 17)), ('skline', (144, 104, 71)), ('hairhi2', (115, 115, 115)), ('skline2', (177, 143, 124)),
             ('tie', (244, 202, 40)), ('sks', (248, 158, 116)), ('hairhi3', (178, 176, 177)), ('cheek', (252, 160, 138)),
             ('skmid', (223, 192, 163)), ('sk', (254, 205, 164)), ('sk', (254, 206, 166)), ('sk2', (249, 207, 172)),
             ('whs', (205, 203, 228)), ('wh', (252, 252, 250))],
        # 黒いスーツ(線の黒と見分けがつくよう、少し明るい黒)・黒のネクタイ(2026-12-19 ユーザー指示)
        recolor={'suit': (58, 60, 68), 'suitm': (48, 50, 58), 'suitsh': (38, 40, 46), 'suitdk': (28, 28, 34),
                 'tie': (30, 30, 36)},
        # 細い線: (原画の範囲, 薄い線の色, 濃い線の色[, 残す線の最短ドット数])。眉間のしわ(短い1本)
        lines=[((395, 440, 440, 500), (200, 130, 100), (90, 52, 40), 2)],
        eye_hi=(400, 600),    # 瞳のハイライト(白い点)を探す原画の行の範囲
        bottom=BOTTOM_FULL),
    'asahi': dict(
        name='オールド阪急・朝日', src='asahi_source.png', cx=383, chin=693, s=S_FULL,
        pal=[('k', (18, 3, 3)), ('k', (37, 13, 11)), ('suitdk', (69, 4, 3)), ('brow', (82, 60, 50)),
             ('brow2', (121, 94, 77)), ('suitsh', (130, 3, 5)), ('skline', (168, 131, 113)), ('suitm', (182, 1, 3)),
             ('suitm', (205, 6, 11)), ('suit', (228, 9, 16)), ('suit', (243, 8, 14)), ('suit', (246, 7, 14)),
             ('suit', (245, 9, 16)), ('tie', (243, 195, 33)), ('hairsh', (207, 179, 138)), ('sks', (249, 160, 117)),
             ('sks2', (248, 167, 127)), ('cheek', (254, 152, 138)), ('hairmid', (222, 195, 160)), ('sk2', (249, 183, 146)),
             ('whs', (197, 194, 205)), ('sk', (254, 204, 164)), ('sk', (254, 206, 166)), ('sk', (252, 208, 172)),
             ('hair', (248, 232, 194)), ('hairhi', (252, 244, 225)), ('wh', (252, 252, 250))],
        # グレーのスーツに白っぽい縦のストライプ・ブラウンのネクタイ(2026-12-19 ユーザー指示)
        recolor={'suit': (118, 120, 130), 'suitm': (102, 104, 114), 'suitsh': (80, 82, 92), 'suitdk': (58, 60, 68),
                 'tie': (122, 74, 42)},
        stripe={'suit': (178, 180, 190), 'suitm': (162, 164, 174), 'suitsh': (124, 126, 136), 'suitdk': (96, 98, 108)},
        # 細い線: 顔のしわ(額・眉間・目の下・目尻・ほうれい線)と眼鏡のふち(濃い線)
        lines=[((165, 320, 605, 670), (172, 120, 98), (110, 108, 118))],
        bottom=BOTTOM_FULL),
    'tamagawa': dict(
        name='多摩川気らく', src='tamagawa_source.jpg', cx=383, chin=693, s=S_FULL,
        pal=[('k', (3, 1, 2)), ('k', (10, 4, 5)), ('k', (23, 4, 3)), ('k', (27, 17, 16)), ('kframe', (46, 23, 18)),
             ('hairdk', (42, 31, 27)), ('haoridk', (45, 34, 43)), ('hairdk2', (57, 42, 38)), ('himodk', (89, 33, 37)),
             ('hair', (71, 51, 44)), ('hair', (73, 53, 46)), ('haori', (67, 54, 64)), ('hairmid', (91, 69, 60)),
             ('himo', (128, 56, 62)), ('mid', (104, 86, 89)), ('haorihi', (119, 105, 121)), ('hairhi', (138, 109, 97)),
             ('skline', (192, 139, 114)), ('robe', (162, 149, 163)), ('sks', (247, 156, 117)), ('cheek', (247, 157, 138)),
             ('skmid', (237, 184, 153)), ('whs', (203, 198, 215)), ('sk', (254, 206, 169)), ('sk2', (253, 208, 174)),
             ('whc', (251, 233, 215)), ('wh', (252, 252, 250))],
        # 細い線: 丸眼鏡のふち(縮小で切れた所を濃い線で)・ほうれい線
        lines=[((150, 440, 620, 680), (196, 136, 108), (46, 23, 18))],
        eye_hi=(400, 620), bottom=139),   # 羽織紐の房まで(その下の行から手が出る)
    'kitamura': dict(
        name='北村清彦', src='kitamura_source.jpg', cx=383, chin=701, s=S_FULL,
        pal=[('k', (3, 2, 2)), ('k', (8, 5, 5)), ('k', (25, 5, 2)), ('hairdk', (16, 16, 16)), ('hair', (26, 26, 25)),
             ('hair2', (36, 34, 34)), ('hair3', (47, 46, 44)), ('hair3', (51, 50, 49)), ('hair3', (54, 50, 47)),
             ('skl', (90, 48, 33)), ('hairhi', (70, 68, 66)), ('hairhi2', (98, 90, 85)), ('hairhi3', (115, 111, 108)),
             ('suitsh', (144, 146, 155)), ('skline2', (178, 137, 117)), ('suitm', (171, 169, 170)), ('sks', (237, 159, 123)),
             ('cheek', (247, 165, 143)), ('suit', (193, 194, 193)), ('suit', (197, 198, 198)), ('suit', (201, 202, 201)),
             ('whs', (204, 203, 222)), ('sk', (254, 206, 169)), ('sk', (252, 207, 171)), ('sk2', (246, 211, 180)),
             ('suithi', (226, 225, 224)), ('skhi', (254, 234, 211)), ('wh', (252, 252, 250))],
        # しわの先の濃い茶(skl)は縮小で茶色の塊になるので、しわの薄い茶にする
        recolor={'skl': (178, 137, 117)},
        # 細い線: 目尻のしわ・笑いじわ(ほうれい線)。1色(濃い所も薄い線の色)
        lines=[((170, 440, 600, 680), (196, 140, 112), (196, 140, 112))],
        eye_hi=(400, 620), bottom=BOTTOM_FULL),
    'nakatsu': dict(
        name='中津連二', src='nakatsu_source.jpg', cx=383, chin=693, s=S_FULL,
        pal=[('k', (3, 2, 2)), ('k', (18, 3, 2)), ('suitdk', (42, 2, 1)), ('hairdk', (24, 24, 24)), ('suitdk', (81, 3, 3)),
             ('hair', (41, 39, 37)), ('hair', (48, 48, 47)), ('suitsh', (142, 7, 10)), ('suitm', (181, 2, 5)),
             ('suitm', (203, 12, 17)), ('hairhi', (80, 72, 66)), ('suit', (227, 13, 18)), ('suit', (243, 9, 14)),
             ('hairhi2', (110, 109, 109)), ('skline', (158, 109, 81)), ('eyehi', (174, 162, 155)), ('sks2', (235, 161, 124)),
             ('sks', (249, 157, 115)), ('cheek', (253, 153, 139)), ('tie', (242, 199, 36)), ('sk2', (245, 183, 148)),
             ('whs', (205, 203, 224)), ('skmid', (243, 204, 169)), ('sk', (254, 205, 165)), ('sk', (254, 206, 168)),
             ('sk2', (251, 213, 182)), ('wh', (252, 252, 250))],
        # グレーのスーツ・白シャツ・紺のネクタイ(2026-12-20 ユーザー指示。シャツは原画の白のまま)
        recolor={'suit': (140, 142, 148), 'suitm': (124, 126, 132), 'suitsh': (100, 102, 108), 'suitdk': (72, 74, 80),
                 'tie': (34, 48, 100)},
        eye_hi=(450, 600), bottom=BOTTOM_FULL),
    'watanuki': dict(
        name='綿貫正義', src='watanuki_source.jpg', cx=412, chin=677, s=5.7,
        pal=[('k', (2, 1, 1)), ('k', (20, 2, 1)), ('k', (9, 7, 9)), ('hairdk', (22, 20, 18)), ('hairdk', (29, 27, 27)),
             ('hairdk2', (32, 31, 35)), ('hair', (39, 37, 37)), ('hair', (47, 42, 39)), ('hair', (45, 44, 47)),
             ('hair', (49, 43, 39)), ('hair', (48, 44, 41)), ('hair2', (51, 49, 52)), ('hairhi', (67, 65, 67)),
             ('mole', (95, 41, 29)), ('mole', (61, 24, 12)), ('skline', (115, 60, 40)), ('hairhi2', (92, 87, 87)),
             ('hairhi3', (109, 104, 103)), ('skline2', (174, 127, 105)), ('sks', (248, 153, 119)), ('cheek', (253, 150, 137)),
             ('whs', (189, 178, 198)), ('sks2', (239, 173, 140)), ('sk', (254, 205, 165)), ('sk', (252, 207, 166)),
             ('shirt', (236, 224, 242)), ('wh', (252, 252, 250))],
        lines=[((170, 300, 660, 660), (190, 130, 104), (190, 130, 104))],
        eye_hi=(430, 560), bottom=BOTTOM_FULL),
    # 景品(2026-12-20 ユーザーの原画・832x1248)。「ちょっと面長になりすぎたので縮尺は枚方と揃えて」(ユーザー指示):
    # 枚方の立ち絵の顔(目の中心〜あご 35.5ドット・その中ほどの行の顔の幅 57ドット)に合わせる。
    # 顔の幅から 1ドット=原画4.84px、目の下(原画 y=466)〜あごの下(y=700)を縦に0.64倍に縮めて目〜あごを合わせる。
    # 「黒スーツに黄色ネクタイで」(ユーザー指示): 赤いスーツを島本と同じ黒に塗り替え、ネクタイは原画の黄色のまま
    'keihin': dict(
        name='景品', src='keihin_source.jpg', cx=412, chin=611, s=4.84, squash=(466, 700, 0.64),
        pal=[('k', (1, 1, 1)), ('k', (5, 2, 2)), ('k', (8, 6, 7)), ('k', (20, 1, 1)), ('hairdk', (15, 14, 13)),
             ('suitdk', (46, 2, 1)), ('hairdk', (23, 23, 23)), ('suitdk', (80, 2, 3)), ('hair', (37, 35, 34)),
             ('suitsh', (119, 9, 10)), ('hair', (45, 45, 45)), ('hair', (49, 49, 49)), ('suitsh', (155, 11, 13)),
             ('brow', (79, 51, 32)), ('suitm', (176, 8, 9)), ('suitm', (194, 17, 20)), ('suit', (213, 20, 23)),
             ('suit', (227, 19, 22)), ('suit', (236, 16, 20)), ('suit', (238, 16, 21)), ('suit', (234, 18, 22)),
             ('hairhi', (94, 84, 77)), ('hairhi2', (122, 118, 115)), ('tiedk', (195, 144, 43)), ('sks', (236, 160, 109)),
             ('whs', (197, 194, 211)), ('cheek', (254, 164, 145)), ('tie', (253, 217, 44)), ('sk', (254, 206, 169)),
             ('wh', (252, 252, 250))],
        recolor={'suit': (58, 60, 68), 'suitm': (48, 50, 58), 'suitsh': (38, 40, 46), 'suitdk': (28, 28, 34)},
        # 髪が高いので、あごを y=113 に置いて頭のてっぺんを他の審査員と同じ y=3 に(y=107 だと髪の上が切れる)。
        # 下は y=141 で切る(袖口と手はもっと下)。hole_max: 髪の先と肩のすき間(5ドット)も埋める
        # parts_up: 顔のパーツだけを8ドット上げる(「8ドット上げで確定」2026-12-20 ユーザー)
        chin_row=113, eye_hi=(380, 520), hole_max=6, parts_up=8, bottom=BOTTOM),
    'manda': dict(
        name='萬田ジュリア', src='manda_source.jpg', cx=383, chin=709, s=S_FULL,
        pal=[('k', (2, 1, 2)), ('k', (9, 5, 6)), ('k', (25, 4, 2)), ('hairdk', (20, 20, 20)), ('suitdk', (28, 25, 26)),
             ('hair', (45, 45, 45)), ('hair', (38, 38, 38)), ('hairmid', (74, 73, 72)), ('hairhi', (120, 120, 120)),
             ('hairhi', (103, 102, 101)), ('sks', (251, 152, 110)), ('sks', (251, 156, 116)), ('cheek', (254, 150, 136)),
             ('sk2', (251, 181, 145)), ('skmid', (251, 200, 162)), ('sk', (254, 207, 168)), ('sk', (254, 208, 171)),
             ('whs', (212, 209, 228)), ('wh', (252, 252, 250))],
        # 目の下の線(原画と同じ黒)
        lines=[((255, 535, 515, 580), (2, 1, 2), (2, 1, 2))],
        # 瞳のハイライトは大きいほうの白い点だけ(小さいほうは縮小すると片目にしか残らない)
        eye_hi=(480, 560), eye_min=80, bottom=BOTTOM_FULL),
}

def palette(cfg):
    """原画の代表色 -> ラベル。0=線(K)。代表色の並びと同じ順でラベルを振り、k は 0 にまとめる"""
    pal = [cfg['pal'][0][1]]; lab_of = []; names = {}
    for nm, c in cfg['pal']:
        if nm.startswith('k'): lab_of.append(0); continue
        if nm not in names: names[nm] = len(pal); pal.append(c)
        lab_of.append(names[nm])
    return pal, np.array(lab_of), names

def labels_src(cfg):
    im = Image.open(os.path.join(bh.IMG, 'parts', cfg['src'])).convert('RGB')
    if 'squash' in cfg:   # 原画の y1〜y2 の行(目の下〜あごの下)を縦に f 倍に縮める(面長を直す)
        y1, y2, f = cfg['squash']; w, h = im.size
        mid = im.crop((0, y1, w, y2)).resize((w, round((y2 - y1) * f)), Image.LANCZOS)
        sq = Image.new('RGB', (w, h - (y2 - y1) + mid.height), (255, 255, 255))
        sq.paste(im.crop((0, 0, w, y1)), (0, 0)); sq.paste(mid, (0, y1)); sq.paste(im.crop((0, y2, w, h)), (0, y1 + mid.height))
        im = sq
    a = np.asarray(im).astype(np.int32)
    mx, mn = a.max(2), a.min(2)
    bg = seg.flood(((mx - mn) < 24) & (mn > 228))                     # 白い背景(JPEG のむらを許す)
    comps = qc._components(~bg, 1); fg = np.zeros_like(bg)
    for p in max(comps, key=len): fg[p] = True
    bl = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    pc = np.array([c for _, c in cfg['pal']], np.float32)
    pal, lab_of, names = palette(cfg)
    lab = lab_of[((bl[:, :, None, :] - pc[None, None]) ** 2).sum(3).argmin(2)]
    lab[~fg] = -1
    return lab, a, pal, names

def frame(cfg):
    if 'chin' in cfg:   # 全身の原画: あごを CHIN_FULL の行に
        s = cfg['s']; return (s, cfg['cx'] - CX * s, cfg['chin'] - cfg.get('chin_row', CHIN_FULL) * s)
    return (S, cfg['cx'] - CX * S, cfg['top'] - TOP * S)

def lift_body(lab, names):
    """鵠沼: あごの下で分け、体を NECK_UP 持ち上げる(頭が上に重なる)。体の側の肌(首)は中の黒い服の色に"""
    head = lab.copy(); head[NECK_CUT:] = -1
    body = np.full_like(lab, -1); body[:-NECK_UP] = lab[NECK_UP:]; body[:NECK_CUT - NECK_UP] = -1
    skin = np.isin(body, [names['sk'], names['sk2'], names['sks']])
    body[skin] = names['inner']
    out = body.copy(); out[head >= 0] = head[head >= 0]
    return out

def fold_mask_umeda(a, cfg, fr):
    """梅田のほうれい線: 原画の線(肌より赤みの強い橙)を、上の端を中心に FOLD_SCALE 倍に広げてドットへ"""
    s, ox, oy = fr; out = np.zeros((seg.CH, seg.CW), bool)
    for (x0, y0, x1, y1), (ax, ay) in cfg['folds']:
        reg = a[y0:y1, x0:x1]
        line = (reg[:, :, 0] - reg[:, :, 2] > 110) & (reg[:, :, 1] < 175)   # 線(肌は g≈206・頬は範囲外)
        ys, xs = np.where(line); ys = ys + y0; xs = xs + x0
        cov = np.zeros((seg.CH, seg.CW))
        # 広げた線を細かく打って、ドットごとの面積(原画px換算)を数える
        for dy in np.linspace(-0.5, 0.5, 3):
            for dx in np.linspace(-0.5, 0.5, 3):
                X = ax + (xs + dx - ax) * FOLD_SCALE; Y = ay + (ys + dy - ay) * FOLD_SCALE
                cx = ((X - ox) / s).astype(int); cy = ((Y - oy) / s).astype(int)
                np.add.at(cov, (cy, cx), FOLD_SCALE ** 2 / 9)
        out |= cov >= s * s * 0.22
    return out

def fold_mask_copy(a, cfg, fr):
    """鵠沼のほうれい線: 原画の細い線をそのままドットへ(縮小の多数決では消えるので、面積の割合で拾う)"""
    s, ox, oy = fr; (x0, y0, x1, y1), lmax = cfg['folds_copy']
    reg = a[y0:y1, x0:x1].astype(float); lum = reg @ np.array([0.3, 0.59, 0.11])
    ys, xs = np.where(lum < lmax); ys = ys + y0; xs = xs + x0
    cov = np.zeros((seg.CH, seg.CW))
    np.add.at(cov, (((ys - oy) / s).astype(int), ((xs - ox) / s).astype(int)), 1)
    return cov >= s * s * 0.15

def _thin(m):
    """Zhang-Suen の細線化(1px の芯にする)"""
    m = np.pad(m.astype(np.uint8), 1)
    while True:
        changed = False
        for step in (0, 1):
            P = [np.roll(np.roll(m, -dy, 0), -dx, 1) for dy, dx in
                 ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]   # p2..p9
            B = sum(P); A = sum(((P[i] == 0) & (P[(i + 1) % 8] == 1)).astype(int) for i in range(8))
            c = (P[0] * P[2] * P[4] == 0) & (P[2] * P[4] * P[6] == 0) if step == 0 else \
                (P[0] * P[2] * P[6] == 0) & (P[0] * P[4] * P[6] == 0)
            rm = (m == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any(): m[rm] = 0; changed = True
        if not changed: return m[1:-1, 1:-1].astype(bool)

def _open(m, k):
    im = Image.fromarray(m.astype(np.uint8) * 255)
    return np.asarray(im.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))) > 0

def _grow(m, k, op=ImageFilter.MaxFilter):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(op(k))) > 0

def thin_lines(a, lab, names, cfg, fr, box, min_dots=None):
    """原画の細い線(しわ・眼鏡のふち・眉間のしわ)を、縮小で途切れないよう1ドットの線としてドットへ写す。
    線=まわり(21px の中央値)より暗い画素。太い線(輪郭・眉・目)と髪の固まりの際 NEAR px 以内は除く
    (輪郭を太らせないため。細い線は太さ OPEN_K 未満なので除外の対象にならない)。
    近い線(眼鏡のふちの両側の線)はつないでから芯を取り、芯の通るドットを線にする。
    返り値: 線を置くドット / そのドットの線が濃い(LUM_DARK より暗い=眼鏡のふち)か"""
    s, ox, oy = fr; x0, y0, x1, y1 = box
    L = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11).astype(np.uint8)
    med = np.asarray(Image.fromarray(L).filter(ImageFilter.MedianFilter(21))).astype(int)
    line = np.zeros(L.shape, bool); line[y0:y1, x0:x1] = (med - L.astype(int) > 22)[y0:y1, x0:x1]
    thick = _open(np.isin(lab, [0] + [names[n] for n in names if n.startswith(('hair', 'brow'))]), OPEN_K)
    line &= ~_grow(thick, 2 * NEAR + 1)
    if 'cheek' in names:   # 頬の赤み(大きな丸)の縁は線ではない。眉の下の細い影は除かない
        line &= ~_grow(_open(lab == names['cheek'], 15), 2 * NEAR + 1)
    for comp in qc._components(line, 1):          # ごみ(小さな点)は捨てる
        if len(comp) < MIN_PX: line[tuple(np.array(comp).T)] = False
    # 筆の形のしわ(中が薄い色で、縁だけが線として拾われる)は、縁に囲まれた中を埋めて1本にする
    sub = ~line[y0:y1, x0:x1]
    for comp in qc._components(sub, 1):
        c = np.array(comp)
        if len(c) <= HOLE_PX and c[:, 0].min() > 0 and c[:, 1].min() > 0 and \
                c[:, 0].max() < sub.shape[0] - 1 and c[:, 1].max() < sub.shape[1] - 1:
            line[c[:, 0] + y0, c[:, 1] + x0] = True
    core = _thin(_grow(_grow(line, 5), 5, ImageFilter.MinFilter) | line)   # すき間を閉じてから芯
    ys, xs = np.where(core); cy = ((ys - oy) / s).astype(int); cx = ((xs - ox) / s).astype(int)
    on = np.zeros((seg.CH, seg.CW), bool); on[cy, cx] = True
    # 角(L 字)の余分なドットを1つずつ取って1ドットの線にし(斜めでつながる)、短すぎる線(MIN_DOTS 未満)は捨てる
    for y, x in zip(*np.where(on)):
        u, d, l, r = (int(on[y + dy, x + dx]) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        if u + d + l + r == 2 and (u or d) and (l or r) and not on[y + (1 if d else -1), x + (1 if r else -1)]:
            on[y, x] = False
    comps = qc._components(on, 1)
    for comp in comps:
        if len(comp) < (min_dots or MIN_DOTS): on[tuple(np.array(comp).T)] = False
    ly, lx = np.where(line); cnt = np.zeros(on.shape); lum = np.zeros(on.shape)
    np.add.at(cnt, (((ly - oy) / s).astype(int), ((lx - ox) / s).astype(int)), 1)
    np.add.at(lum, (((ly - oy) / s).astype(int), ((lx - ox) / s).astype(int)), L[ly, lx])
    dark = lum / np.maximum(cnt, 1) < LUM_DARK
    for comp in comps:          # 濃い/薄いは1本の線ごとに多数決で決める(線の途中で色が変わらないように)
        ix = tuple(np.array(comp).T); dark[ix] = dark[ix].mean() >= 0.5
    return on, dark

HERO_CHIN = 103   # 主人公の立ち姿のあご(顔の中心の列で肌が終わる行)

def hero_body(F, names, cfg):
    """頭(あごとその下の首の影 neck 行まで)は原画のドットのまま、体を主人公の立ち姿の体(部位ラベル)に差し替えて、
    梅田の色で塗る。主人公の体はあごが梅田のあごの行にくるよう縦にずらす(主人公も首の影が2行ある)。
    頭と体のすき間は近い色で埋める"""
    hb = cfg['hero_body']; base = seg.segment(os.path.join(bh.IMG, 'hero.png'), seg.PAL['hero'])[0]
    P = layers.Figure(base).P; dy = hb['chin'] - HERO_CHIN
    lab_of = {k: (0 if v == 'k' else names[v]) for k, v in hb['map'].items()}
    yy = np.mgrid[0:F.shape[0], 0:F.shape[1]][0]
    # 主人公の体 + 主人公のあごの下の線(頭の部品だが、梅田の首の影の下の線になる)
    body = np.full_like(F, -1); src = (base >= 0) & ((P != layers.HEAD) | ((base == seg.K) & (yy > HERO_CHIN + hb['neck'])))
    ys, xs = np.where(src); keep = ys + dy < F.shape[0]
    body[ys[keep] + dy, xs[keep]] = [lab_of.get(v, -1) for v in base[ys[keep], xs[keep]]]
    if hb.get('pattern'):     # ネクタイの柄: 斜めの線(原画の柄の線の向き)
        yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
        body[(body == names['tie']) & ((xx + yy) % 3 == 0)] = names[hb['pattern']]
    head = (F >= 0) & ~np.isin(F, [names[n] for n in hb['body']]) & (yy <= hb['chin'] + hb['neck'])   # 頭+首の影
    comps = qc._components(head, 1); head = np.zeros_like(head)
    for pt in max(comps, key=len): head[pt] = True
    out = body.copy(); out[head] = F[head]
    hol = qc.holes(out)
    if hol.any(): out = layers.nearest_fill(out, hol, (out >= 0) & (out != seg.K))
    return out

def move_parts(F, names, up):
    """顔のパーツ(眉・目・その間の影・頬)だけを up ドット上へ動かす。輪郭・髪・耳はそのまま。
    パーツ=顔の肌の中にある肌以外の塊のうち、顔のふちに触れないもの(ふちの影は輪郭の側なので動かさない)。
    元の場所は肌の色で埋め、動かした先が顔の外(髪の生え際)にかかる所は置かない"""
    skin = [names[n] for n in ('sk', 'sk2', 'skmid', 'sks', 'sks2', 'cheek') if n in names]
    col = np.where(F[:, CX] == names['sk'])[0]
    m = layers.flood(F, (CX, int(col.max()) - 5), tuple(skin))
    face = ~seg.flood(~m)
    edge = np.zeros_like(face)
    edge[1:] |= ~face[:-1]; edge[:-1] |= ~face[1:]; edge[:, 1:] |= ~face[:, :-1]; edge[:, :-1] |= ~face[:, 1:]
    out = F.copy(); moved = 0
    for comp in qc._components(face & (F != names['sk']), 1):
        c = np.array(comp)
        if edge[c[:, 0], c[:, 1]].any(): continue
        out[c[:, 0], c[:, 1]] = names['sk']; moved += len(c)
    for comp in qc._components(face & (F != names['sk']), 1):
        c = np.array(comp)
        if edge[c[:, 0], c[:, 1]].any(): continue
        ok = face[c[:, 0] - up, c[:, 1]]
        out[c[ok, 0] - up, c[ok, 1]] = F[c[ok, 0], c[ok, 1]]
    return out

def build_one(jid):
    cfg = JUDGES[jid]; fr = frame(cfg)
    lab, a, pal, names = labels_src(cfg)
    if jid == 'kugenuma': lab = lift_body(lab, names)
    F = seg.despeckle(seg.down(lab, fr, npal=len(pal)))
    if 'hero_body' in cfg: F = hero_body(F, names, cfg)
    bot = cfg.get('bottom', BOTTOM); F[bot + 1:] = -1
    # ほうれい線(肌の上だけに置く)
    skin = np.isin(F, [names[n] for n in ('sk', 'sk2', 'skmid', 'sks') if n in names])
    if 'fold_color' in cfg:
        FOLD = len(pal); pal = pal + [cfg['fold_color']]
        fm = fold_mask_umeda(a, cfg, fr) if 'folds' in cfg else fold_mask_copy(a, cfg, fr)
        F[fm & skin] = FOLD
    else:
        fm = np.zeros_like(skin)
    # 細い線(朝日のしわと眼鏡のふち・島本の眉間のしわ)。肌と頬の上だけに置く
    for box, col, dcol, *mn in cfg.get('lines', []):
        on, dark = thin_lines(a, lab, names, cfg, fr, box, *mn)
        put = on & np.isin(F, [names[n] for n in ('sk', 'sk2', 'skmid', 'sks', 'sks2', 'cheek') if n in names])
        F[put & ~dark] = len(pal); pal = pal + [col]
        if dcol: F[put & dark] = len(pal); pal = pal + [dcol]
        fm = fm | put
    # 瞳のハイライト: 原画で黒目に囲まれた小さな白い点を、黒目の上に横2ドットの白で置く(縮小で消える・片方だけ残るため)
    if 'eye_hi' in cfg:
        s, ox, oy = fr; y0, y1 = cfg['eye_hi']; w = np.zeros(lab.shape, bool)
        w[y0:y1] = a[y0:y1].min(2) > 225
        for comp in qc._components(w, 1):
            c = np.array(comp); (ya, xa), (yb, xb) = c.min(0), c.max(0)
            if not cfg.get('eye_min', 40) <= len(c) <= 200 or a[max(0, ya - 4):yb + 5, max(0, xa - 4):xb + 5].mean() > 120: continue
            cy, cx = (c.mean(0) - (oy, ox)) / s - 0.5      # ドット座標(中心)
            # 横2ドット(原画の点の大きさ)。両側が黒目になる位置のうち、中心に一番近いところ
            ok = lambda y, x: F[y, x - 1] == seg.K and F[y, x + 2] == seg.K and \
                np.isin(F[y, x:x + 2], [seg.K, names['wh']]).all()
            cand = [(abs(y - cy) + abs(x + 0.5 - cx), y, x) for y in range(int(cy) - 1, int(cy) + 3)
                    for x in range(int(cx) - 2, int(cx) + 3) if ok(y, x)]
            if cand: _, y, x = min(cand); F[y, x:x + 2] = names['wh']
    if cfg.get('parts_up'): F = move_parts(F, names, cfg['parts_up'])
    # スーツの塗り替え(島本=黒・朝日=グレー)と、朝日の縦のストライプ
    pal = list(pal)
    for nm, c in cfg.get('recolor', {}).items(): pal[names[nm]] = c
    xx = np.mgrid[0:F.shape[0], 0:F.shape[1]][1]
    for nm, c in cfg.get('stripe', {}).items():
        on = (F == names[nm]) & (xx % STRIPE == CX % STRIPE)
        F[on] = len(pal); pal.append(c)
    # 透明に接する塗りは線に(下の切り口は除く)。縁から1ドット飛び出したトゲは取る
    t = F < 0; n = np.zeros_like(t)
    n[1:] |= t[:-1]; n[:, 1:] |= t[:, :-1]; n[:, :-1] |= t[:, 1:]
    below = np.zeros_like(t); below[:-1] = t[1:]; below[bot] = False        # 切り口の下は数えない
    F[(F >= 0) & (F != seg.K) & (n | below)] = seg.K
    for _ in range(3):
        sp = qc.spurs(F); sp[bot] = False
        if not sp.any(): break
        F[sp] = -1
    # 髪・耳飾りの鎖・服に囲まれた1〜2ドットの透明(縮小で閉じたすき間)は、まわりの多い色で埋める
    for comp in qc._components(qc.holes(F), 1):
        if len(comp) > cfg.get('hole_max', 2): continue
        for y, x in comp:
            nb = [F[y + dy, x + dx] for dy, dx in layers.N4 if F[y + dy, x + dx] >= 0]
            F[y, x] = max(set(nb), key=nb.count)
    return F, pal, int(fm.sum()), int((fm & skin).sum())

def bare(F, bot):
    """線の途切れ(透明に接する塗り)。下の切り口(bot 行)の下側は数えない"""
    t = F < 0; n = np.zeros_like(t)
    n[1:] |= t[:-1]; n[:, 1:] |= t[:, :-1]; n[:, :-1] |= t[:, 1:]
    below = np.zeros_like(t); below[:-1] = t[1:]; below[bot] = False
    return int(((F >= 0) & (F != seg.K) & (n | below)).sum())

def build(out_dir):
    os.makedirs(out_dir, exist_ok=True); ok = True
    for jid, cfg in JUDGES.items():
        F, pal, nf, nfs = build_one(jid)
        bot = cfg.get('bottom', BOTTOM); hol = qc.holes(F); sp = qc.spurs(F); sp[bot] = False; nbare = bare(F, bot)
        print('%-10s 穴 %d / トゲ %d / 線の途切れ %d / 足した線(ほうれい線・しわ) %dドット(肌の上 %d) / 色数 %d' %
              (cfg['name'], int(hol.sum()), int(sp.sum()), nbare, nf, nfs, len(set(F[F >= 0].tolist()))))
        r = seg.export(F, pal, os.path.join(out_dir, 'judge_%s.png' % jid))
        print('  書き出し: judge_%s' % jid if r[0] else '  幅が足りない(必要幅 %d)' % r[1])
        ok &= bool(r[0]) and not hol.any() and not sp.any() and nbare == 0
    return ok

if __name__ == '__main__':
    sys.exit(0 if build(sys.argv[1] if len(sys.argv) > 1 else bh.OUT) else 1)
