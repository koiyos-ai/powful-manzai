# -*- coding: utf-8 -*-
"""SCRIPTS.md / events/*.md の確定脚本を data/scripts.json の steps 形式に変換する。
  python3 tools/scenario/build_scripts.py          # 変換して data/scripts.json に書き込む
  python3 tools/scenario/build_scripts.py --check  # 書き込まずに検証だけ

方針(CLAUDE.md「台詞・脚本は一字一句コピー」):
- 台詞(> 名前: 「…」)・モノローグ・システム表示は**本文を一字一句そのまま**使う。
  変えるのは書式だけ: 話者「主人公」→{player}、本文の「〇〇」→{player}(「〇〇〇〇」は別コンビ名の伏せ字なので残す)、
  システム表示の ** を外す。
- ト書き【…】は表示しない。場所→背景、立ち絵→キャラの表示/退場/表情、間→《・・・》、に置き換えるだけ。
  【SE:…】は使わない(2026-12-16ユーザー決定。音は「> 演出文字: （…）」で書く)。残っていたら止まる。
- 最後に「元の台詞行」と「変換後の say」を突き合わせ、1文字でも違えば止まる。
- 効果(eff)の量は PARAMS §11・§13。
"""
import glob
import copy, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_MD = os.path.join(ROOT, 'SCRIPTS.md')
EVENTS_DIR = os.path.join(ROOT, 'events')   # 分類ごとのイベント台本(索引は EVENTS.md)
OUT = os.path.join(ROOT, 'data', 'scripts.json')

NAMES = {'主人公': 'hero', '矢田': 'partner', '枚方': 'hirakata', '竹田': 'takeda', '小倉': 'ogura',
         '美咲': 'misaki', '新橋': 'shinbashi', '先輩芸人': 'senpai', 'マネージャー': 'manager',
         '姉さん': 'neesan',   # 24 の差し入れの先輩(2026-12-23 立ち絵ができた)
         '放送作家': 'sakka',   # 02 の作家=大物作家(2026-12-23 ユーザー決定「同じ人です」)
         '萬田': 'manda', '川西': 'kawanishi',   # S-28 ダイナミック関西(2026-12-23)
         '多摩川': 'tamagawa', '朝日': 'asahi', '北村': 'kitamura',   # 多-1〜3・朝-1〜3・北-1〜3(2026-12-24)
         '鵠沼': 'kugenuma', '島本': 'shimamoto', '綿貫': 'watanuki',   # 鵠-1〜3・島-1〜3・綿-1〜3(2026-12-25)
         '梅田': 'umeda'}   # 梅田一志=18 の来場(2026-12-19 名無しの超大物から。立ち絵は審査員のバストアップ・表情なし)
POS = {'hero': 'L', 'partner': 'R', 'hirakata': 'C', 'takeda': 'R', 'ogura': 'C', 'misaki': 'R',
       'shinbashi': 'C', 'senpai': 'C', 'manager': 'C', 'neesan': 'C', 'sakka': 'C', 'umeda': 'C', 'tamagawa': 'C', 'asahi': 'C', 'kitamura': 'C', 'manda': 'R', 'kawanishi': 'C',
       'kugenuma': 'C', 'shimamoto': 'C', 'watanuki': 'C'}
QUAD = {'hero': 'L', 'partner': 'LC', 'hirakata': 'RC', 'takeda': 'R'}   # 4人そろう場面(最終決戦の袖・結果発表)
_CHARAS = json.load(open(os.path.join(ROOT, 'data', 'charas.json'), encoding='utf-8'))
FACES = {c: set(d['sprite']['faces']) for c, d in _CHARAS.items() if 'sprite' in d}   # キャラごとの表情の絵(base は体の顔)
SPRITE = tuple(FACES)   # 表情の絵があるキャラ
STAGE_NAMES = ('ばいく', 'スモーク')   # 「枚方ばいく」「竹田スモーク」(芸名)は名前として読む
# 立ち絵のト書きの言葉 → 表情。上から順に見る(2026-12-18: ∩型=笑顔 warai、‿型=リラックス relax。
# relax は穏やかな笑み・ふっと緩む顔なので warai より先に見る)
FACE_KEYS = [
    ('katamayu', ['怪訝', '訝し', 'いぶかし', '眉を上げ']),   # 2026-12-19 ユーザー指示「怪訝や眉を上げるは片眉にして」(片眉の絵は主人公だけ。ほかのキャラは次の言葉を見る)
    ('odoroki', ['驚', 'はっと', 'ハッと', '見開', '目を丸', '呆然', '唖然', 'ぎょっ']),   # 2026-12-18 ユーザー指示(驚きの言葉→驚き顔)
    ('relax', ['穏やか', 'ふっと笑', '表情が緩', '和らぐ', 'ほころ', '苦笑', '愛想笑', '笑顔の裏', '小さく笑', '充実',
               'のんびり', 'もたれ', '微笑', '笑み']),
    ('warai', ['笑', '吹き出', '高揚', '喜', '照れ', '胸を張', 'おどけ', 'にこやか', '拍手を送る', '感極ま']),
    ('suberi', ['伏せ', '詰まる', '固ま', '曇', '落ち込', '悔', '涙', '泣', 'うつむ', '硬い', '疲労', '震え',
                '答えない', '動かない', '無言', '止まる', '見送', 'ひとり', '目を細', '引く']),
    ('shinken', ['真剣', '決意', 'まっすぐ', '引き締', '拳を握', '見返', '身構え', '見据え', '息を呑']),
]
BG_KEYS = [  # 場所のト書き → 背景ID(上から順に見て最初に当たったもの)。2026-12-18 13か所にまとめた(ユーザー指示「似た景色を一つの背景にまとめられないか」)。2026-12-19 公園・喫茶店を分けて15か所(ネタ合わせの場所)
    # 一般的な場所の絵はみんちりえ(tools/bg/build_bg.py → data/backgrounds.json)。絵の無いIDは success-play の BG_COLORS の色
    ('black', ['暗転']), ('sepia_flashback', ['回想']),
    ('keiko', ['稽古']),                                                    # 劇場の稽古場・貸し稽古スタジオ(固有・絵は未作成)
    ('office', ['事務所', '打ち合わせ', '会議室']),                           # 平成レトロの事務所も
    ('studio', ['テレビ局', 'スタジオ', 'テレビ収録', '深夜番組', '収録']),     # 局の廊下も(固有・絵は未作成)
    ('ogiri', ['大喜利ライブの会場']),   # 2026-12-23 S-28。ミニゲームの会場の原画(ユーザー)の舞台のところ
    ('announce', ['準決勝の会場']),   # 2026-12-20 ユーザーの原画「決勝進出者発表のイラスト」(S-25 の「MIグランプリ準決勝の会場。…大部屋」)
    ('backstage', ['楽屋', '大部屋', '予選会場', 'オーディション会場', '劇場の廊下']),   # 固有
    ('sento', ['銭湯']),                                                     # 2026-12-19 商店街から分けた(ユーザー指摘「銭湯が商店街になってる」)。絵は未作成
    ('osaka', ['大阪', '地元の']),   # 2026-12-19 ユーザーの原画「美咲との大阪のシーン用」。S-17 の「大阪、地元の駅前」「地元の商店街」
    ('shopping', ['商店街', '古本屋', 'テーラー', '特設ステージ']),
    # 舞台は3つに分けた(2026-12-19 劇場の舞台袖の絵が来たため): 賞レースの決勝会場 / いつもの劇場の舞台袖 / 客席・舞台の上
    ('m1_revival', ['敗者復活']),   # 2027-01-01 ユーザーの原画「敗者復活戦です」(S-26)
    ('gp_stage', ['演芸グランプリ']),   # 2027-01-01 ユーザーの原画「演芸グランプリはこちらで」(S-10。審査のあいだの審査員席 gp_judges は story.js の composeGp が切り替える)
    ('final', ['最終決戦', '決勝会場', 'ファーストラウンド', '舞台に並ぶ']),
    ('wings', ['舞台袖', 'ステージ袖']),
    ('stage', ['舞台上', '客席']),   # 固有
    ('conbini', ['コンビニ']),
    ('cafe', ['喫茶店']), ('famires', ['ファミレス']),
    ('izakaya', ['居酒屋', '料理店', '焼き鳥', 'ラーメン', '定食', 'お好み焼き']),
    ('apartment', ['アパートの前', 'アパートの外', '外階段', '玄関', 'ポスト']),
    ('yada_room', ['矢田の部屋']),
    ('room', ['アパート', '部屋', 'ワンルーム']),
    ('river', ['河川敷', '土手', 'ネタ合わせの場所']), ('park', ['公園']),
    ('theater_front', ['劇場の前', '劇場前', '劇場の外']),   # 2026-12-20 ユーザーの原画「劇場前のイラスト」
    ('street', ['駅', '街中', '通り', '陸橋', '駐輪場', '線路', '電車',
                'ゲームセンター', 'バッティングセンター', 'コインランドリー', '帰り道', '広場']),
]
BG_TIME = [('night', ('深夜', '夜', '明け方')), ('evening', ('夕方', '夕暮れ', '夕焼け', '夕日', '夕陽'))]   # 場所のト書きの時間帯 → 背景IDの後ろ(_night/_evening)。無ければ昼
# 電話の相手を画面の右4割に出す(2026-12-19ユーザー指示「美咲との電話イベントは画面を6:4くらいで区切って左側に主人公の家背景で主人公、
# 右側四割に大阪背景の美咲を入れて」)。話者名 → (立ち絵ID, 右側の背景ID)。その話者の最初の台詞の前に phone step を入れる
PHONE = {'美咲(電話)': ('misaki', 'osaka')}
PHONE_OFF = {'日-53': '切れとる', '日-40': 'サイン、考えとくか'}   # 場所が変わらずに電話が切れる台本 → 分割を閉じる台詞の一部(2026-12-25)
# イベントごとの背景の指定(ト書きの場所より優先)。台本 → {ト書きの場所から決まった背景ID: 使う背景ID(同じ場所が2回以上なら並びで)}
BG_EVENT = {
    '日-22': {'studio': 'backstage'},   # 2026-12-20 ユーザー指示「新橋のテレビ見学イベントは楽屋背景で」(ト書きは「テレビ局の廊下」)
    '小-03': {'keiko': 'wings'},        # 2026-12-20 ユーザー指示「小倉の新喜劇観覧イベントは舞台裏で」(ト書きは「劇場の稽古場」)
    # 2026-12-20 ユーザー決定「稽-01・N-22・チ-01: ネタ合わせの背景(公園・河川敷・喫茶店のどれかがランダム)にする」。
    # awase = その週のネタ合わせの場所(画面側がくじで決めた公園・河川敷・喫茶店。success-play の awasePlace)
    '稽-01': {'keiko': 'awase'}, 'N-22': {'keiko': 'awase'}, 'チ-01': {'keiko': 'awase'},
    '稽-03': {'river': 'awase'},        # 台本の【画面】「背景はその週のネタ合わせの場所」(2026-12-22 ユーザー確定)
    # 2026-12-20 ユーザー決定「S-27・倉-3は楽屋背景で」(ト書きは「劇場の稽古場。夜」「夜の稽古場」)
    'S-27': {'keiko_night': 'backstage_night'}, '倉-3': {'keiko_night': 'backstage_night'},
    'S-06B': {'final': 'm1_final'},   # 2026-12-20 ユーザー指示「主人公らも決勝進出している場合は決勝舞台背景で」(ト書きは「決勝会場のステージ袖」。下の SCENES)
    # 2027-01-01 ユーザー承認「舞台袖と決勝の舞台の絵もOK」: S-16 の最終決戦の直前と、残れなかった場面=舞台袖 / 優勝の発表=決勝の舞台
    'S-16-B': {'final': 'wings'}, 'S-16-B-rival': {'final': 'wings'}, 'S-16-B2': {'final': 'wings'}, "S-16-B'": {'final': 'wings'},
    'S-16-C-win': {'final': 'm1_final'}, 'S-16-C-lose': {'final': 'm1_final'},
    'S-26-2': {'final': 'm1_revival'},   # 2027-01-01 結果発表も本番前と同じ会場(ト書きは「同じ会場。…舞台に並ぶ」)
    '補': {'office': 'm1_yosen'},      # 2026-12-25 ユーザー指示「事務所の本流の劇場（M1予選会場の背景で。）」(ト書きは「事務所の本流の劇場」)
    # 2026-12-25 ユーザー指示「バラエティ番組のオファーイベントで…収録中の背景は島本ミニゲームにして」。gaya=ひな壇ガヤのスタジオの絵。
    #   07 のひな壇の収録も同じ絵にする。TV-1 の「収録後の廊下」は、日-22(テレビ局の廊下)と同じ楽屋
    'TV-1': {'studio': ['gaya', 'backstage']}, '07': {'studio': 'gaya'},
    # 2027-01-01 ユーザー指示「主人公の部屋のテレビをオンに…青白く光らせるだけでOK」。ト書き「テレビがついている」から「テレビを消す」まで(消した後は下の SCENES で room_night に戻す)
    'S-07-2': {'room_night': 'room_tv'}, 'S-16-D': {'room_night': 'room_tv'},
    '03': {'backstage': 'theater_front'},   # 2026-12-20 ユーザー指示「ファンからの差し入れが楽屋背景になっている。劇場前の背景にして」(ト書きは「劇場の楽屋裏」)
}
# 短い動き(エンジンの act)。台本 → (付ける step の条件, act)。step は増やさない(表情・ポーズ決めの記録の位置をずらさない)
# 日-18: 2026-12-20 ユーザー指示「「やる」を選択した場合、主人公ひとりを画面の中央に配置して、顔は驚いた顔のまま、
#   バンザイ→右手上げ→左手上げに動かして、その後に新橋からの評価イベントに繋げて」。やる→成功/失敗の抽選(roll)の前に付ける。
#   右手=画面の右に上がる腕(upR。腕のポーズの「右腕」と同じ呼び方)・1枚 600ms(どちらも 2026-12-20 ユーザー承認)
ACTS = {
    '日-18': (lambda x: 'roll' in x, {'solo': 'hero', 'face': 'odoroki', 'poses': ['banzai', 'upR', 'upL'], 'ms': 600}),
    # 日-33: 2026-12-21 ユーザー承認「思いきりはたく」→ 結果の前に主人公が腕を前に出すポーズを一瞬(日-18と同じ仕組み)。
    #   腕は画面の右へ(reachR)・600ms。顔の真剣は【提案・未承認】
    '日-33': (lambda x: 'roll' in x, {'solo': 'hero', 'face': 'shinken', 'poses': ['reachR'], 'ms': 600}),
}
# 場面の差し替え(エンジンの scene)。台本 → [(台詞の一部, scene)]。その台詞の前に背景・立ち絵を入れ替える。step は増やさない(表情・ポーズ決めの記録の位置をずらさない)
#   scene = {'bg': 背景ID, 'hide': 'all', 'show': [[キャラ, 位置], ...]}(どれも省略可。bg → hide → show の順)
# 立ち位置の差し替え。台本 → {キャラ: 位置}(その台本の立ち絵の step の pos を置き換える)
# S-06: 2026-12-20 ユーザー指示「連覇宣言→主人公らが楽屋で見ているパターンは、平成レトロが話すパートではM1決勝舞台で平成レトロ二人の画面にする。
#   主人公らも決勝進出している場合は決勝舞台背景で中央に平成レトロ、奥に主人公ら」
#   A: 【テレビ画面:優勝者インタビュー】の枚方の台詞から(ワァァァ…パチパチパチ)までを決勝の舞台+枚方・竹田に。【立ち絵:主人公、テレビをじっと見つめる】(=【間】)で楽屋に戻す
#   B: 場面全体を決勝の舞台に。中央(CL/CR)=平成レトロ、奥(BL/BR)=主人公・矢田(success-play の #sc-chara-layer.depth)
SCENES = {
    'S-06A': [('めっちゃ嬉しいです', {'bg': 'm1_final', 'hide': 'all', 'show': [['hirakata', 'L'], ['takeda', 'R']]}),
              ('《・・・》', {'bg': 'backstage', 'hide': 'all', 'show': [['hero', 'L'], ['partner', 'R']]})],
    'S-06B': [('優勝は――平成レトロ', {'show': [['hirakata', 'CL'], ['takeda', 'CR']]})],
}
POS_EVENT = {'S-06B': {'hero': 'BL', 'partner': 'BR'}, '日-72': {'ogura': 'R'}, '日-85': {'shinbashi': 'R'}}   # 日-72: 新橋と小倉が同じ場所に重ならないように
# 収録の場面のマネージャー(2026-12-25 ユーザー指示「収録中もマネージャーがいるまんまになっている。無くして」)。
#   ト書きの登場にマネージャーがいるので、収録に入った最初の台詞で下げる(TV-1 の収録後の廊下にはいる)
# S-10: 2027-01-01 ユーザー承認「審査員席の切り替えもOK」。矢田の「あれ! 五人目、新橋さんでげす!」の1行だけ、5人が座った審査員席にする(panel=エンジンの審査員パネル)
SCENES['S-10'] = [('あれ! 五人目、新橋さん', {'bg': 'gp_judges', 'hide': 'all', 'panel': {'seats': ['gpA', 'gpB', 'gpC', 'gpD', 'shinbashi']}}),
                  ('新橋さんが審査員か', {'bg': 'gp_stage', 'show': [['hero', 'L'], ['partner', 'R']], 'panel': None})]
# 稽-02: 2027-01-01 ユーザー指示「河川敷の通し稽古の最初のページに笑顔の子どものソロを」。次の台詞でコンビに戻す
SCENES['稽-02'] = [('（キャッキャッ）', {'hide': 'all', 'show': [['kid', 'C', 'warai']]}),
                  ('散歩中の子が、笑ってる', {'hide': 'all', 'show': [['hero', 'L'], ['partner', 'R']]})]
# S-07-2・S-16-D: 2027-01-01 ユーザー指示「テレビに出ている誰かをみているので、シーンを変更したい。平成レトロなどが話していて、主人公からカットが切り替わる」。
#   S-06A と同じやり方。平成レトロがテレビで話す台詞の間だけ二人の画面にし、主人公の台詞で部屋に戻す。
#   背景は、優勝の場面=決勝の舞台(S-06A と同じ)。独立の会見=事務所の絵(編集ページでユーザー確定)。ト書き【テレビを消す】の台詞から、テレビの消えた部屋
_ROOM = {'bg': 'room_tv', 'hide': 'all', 'show': [['hero', 'L']]}
_RETRO = [['hirakata', 'L'], ['takeda', 'R']]
SCENES['S-07-2'] = [('二人で事務所をつくることに', {'bg': 'office', 'hide': 'all', 'show': _RETRO}), ('……独立、か', _ROOM), ('俺は、俺のネタや', {'bg': 'room_night'})]
SCENES['S-16-D'] = [('連覇します』って言っちゃった', {'bg': 'm1_final', 'hide': 'all', 'show': _RETRO}), ('「…………」', _ROOM), ('美咲に、なんて言うたら', {'bg': 'room_night'})]
# 日-76: 2027-01-01 ユーザー承認。オカンの声の間は美咲(電話の分割画面)を出さない。「……うちやで」のオチが先にわからないように
_MISAKI = {'chara': 'misaki', 'bg': 'osaka'}
SCENES['日-76'] = [('ちゃんと食べてるか', {'phone': None}), ('……うちやで', {'phone': _MISAKI}),
                   ('野菜食べてへんのか', {'phone': None}), ('二人分の笑い声', {'phone': _MISAKI})]
# 日-89: 2027-01-01 ユーザー承認。小倉は、声をかける台詞から出す
SCENES['日-89'] = [('もう一周いくか', {'hide': 'ogura'}), ('僕もいっしょに走らせて', {'show': [['ogura', 'C']]})]
SCENES['TV-1'] = [('足、震えてるでげす', {'hide': 'manager'})]
SCENES['S-03'] = [('長いこと居はる', {'hide': 'hirakata'})]   # 枚方は先に行き、竹田だけが残っていけずを言う(あとの「枚方(声だけ)」とそろえる・2026-12-26)
SCENES['07'] = [('ひな壇で爪痕を残した', {'hide': 'manager'})]
# モブの立ち絵(2026-12-25 ユーザー指示「後輩におごるイベントでモブキャラを出して。その他にもモブキャラが出るイベントがあるが、せっかく作ったモブキャラたちが出てこない」)。
#   今ある絵(images/px2/mob_*)だけを使う。台本 → {'who': {話者名: キャラ}, 'at': [(最初に出る台詞の一部, [キャラ…])], 'off': [立ち去ったあとの台詞の一部]}。
#   **使うのは芸人の役だけ**(同日ユーザー「ファンや支配人など、芸人ではないキャラに今のモブを入れるのはおかしい」)。客・店の人・支配人・作家などは声だけで出す。
#   子どもの役だけは、子どもの絵 kid を出す(2027-01-01 ユーザー指示「子どものモブを作って。原画はエンディングの絵から」)。
#   だれをどの絵にしたかは CHARACTERS §11。step は増やさない(SCENES と同じ scene を台詞に付ける)
_KOHAI, _GEININ = {'後輩': 'mob_01'}, {'芸人A': 'mob_05', '芸人B': 'mob_13'}
MOBS = {
    '日-08': {'who': _KOHAI, 'at': [('ネタが全然ウケなくて', ['mob_01'])]},
    '日-64': {'who': _KOHAI, 'at': [('出番前の癖、まねしても', ['mob_01'])]},
    '日-69': {'who': _KOHAI, 'at': [('僕に出させてください', ['mob_01'])]},
    '日-77': {'who': _KOHAI, 'at': [('いつもメモしてるんです', ['mob_01'])]},
    '日-85': {'who': _KOHAI, 'at': [('最後の一個、どうぞ', ['mob_01'])]},
    '日-106': {'who': _KOHAI, 'at': [('今日、母が劇場に', ['mob_01']), ('母、知ってました', ['mob_01'])]},
    '日-111': {'who': _KOHAI, 'at': [('そこのお茶取ってくれて', ['mob_01'])]},
    '05': {'who': _KOHAI, 'at': [('今日もお疲れさまっす', ['mob_01']), ('めっちゃ勉強になる', ['mob_01'])]},
    '15': {'who': _GEININ, 'at': [('あの若手コンビ、最近すごいよな', ['mob_05', 'mob_13'])], 'off': ['ずっと後輩でげすよね']},
    'S-06A': {'who': _GEININ, 'at': [('獲っちゃったよ', ['mob_05', 'mob_13'])], 'off': ['「…………」']},
    '遊-03': {'who': {'子ども': 'kid'}, 'at': [('あ、芸人さんでしょ', ['kid'])]},
    '日-79': {'who': {'子ども': 'kid'}, 'at': [('おじさん、一人で何してるの', ['kid'])]},
    '入-06': {'who': {'男の子': 'kid'}, 'at': [('動かないでください', ['kid'])]},
    '20': {'who': {'同期A': 'mob_03'}, 'at': [('まだ漫才続けてるんやな', ['mob_03'])], 'off': ['楽しかったでげすね']},   # 同期Bは会社員なので声だけ
}
# 台詞ごとに決めた表情。台本 → [(台詞の一部, {キャラ: 表情})]。その台詞から変え、次に決めた台詞まで続く(step.faces)。step は増やさない
# 2026-12-24 ユーザー「OK」: 12「島本さんの番組」の主人公(驚き・笑顔・困り顔)。台本が変わって当たらなくなったら止まる
NEW3, KNOWN3 = 'を教わった！$', 'を教わった！（発想力'   # コンボを教わったとき(初めて / もう知っている)
FACE_PICK = {
    # 2027-01-01 テレビの中の平成レトロ(SCENES。表情は Claude の案。確定の記録が優先)
    'S-07-2': [('二人で事務所をつくることに', {'hirakata': 'relax', 'takeda': 'base'}), ('感謝しかありません', {'hirakata': 'relax', 'takeda': 'shinken'})],
    'S-16-D': [('連覇します』って言っちゃった', {'hirakata': 'warai', 'takeda': 'warai'})],
    # 2027-01-02 審査員発表・敗者復活待ちの新しい3行(表情は Claude の案。ほかの行は元の台本の確定記録を写した)
    'S-23-R-1': [('まだ決勝に上がってへんぞ', {'hero': 'relax', 'ogura': 'shinken', 'partner': 'odoroki'}), ('今しかないんです', {'hero': 'shinken', 'ogura': 'shinken', 'partner': 'shinken'})],
    # 2026-12-30 追加したランダムイベント(表情は Claude の案)
    '日-56': [('おまけに道で', {'hero': 'suberi'})], '日-57': [('今、着とるんやけどな', {'hero': 'suberi'})],
    '日-58': [('「は?」', {'hero': 'odoroki'}), ('どれがよかったんや', {'hero': 'base'})],
    '日-61': [('触らんでええんすか', {'hero': 'odoroki'})], '日-64': [('やったことないぞ', {'hero': 'odoroki'}), ('気になって出られへん', {'hero': 'suberi'})],
    '日-65': [('照れますわ', {'hero': 'warai'}), ('いつ見せたんすか', {'hero': 'odoroki'})],
    '日-68': [('ええ話っすね', {'hero': 'relax'}), ('それも数えてるんすか', {'hero': 'odoroki'})],
    '日-69': [('CMはCMや', {'hero': 'warai'}), ('足りんのか', {'hero': 'base'}), ('ええ顔しとるな', {'hero': 'relax'}), ('半分、いけるか', {'hero': 'suberi'})],
    '日-70': [('俺の名前つけたんか', {'hero': 'odoroki'}), ('何が入ってるんや', {'hero': 'base'}), ('赤字やぞ', {'hero': 'odoroki'}), ('それ、出てるんか', {'hero': 'base'})],
    '日-71': [('腹立つわ', {'hero': 'tsukkomi'}), ('難しいですね', {'ogura': 'suberi'}), ('とっくに行き詰まっとった', {'hero': 'relax', 'ogura': 'odoroki'})],
    '日-72': [('えっ、いえ', {'ogura': 'odoroki'}), ('すみません!', {'ogura': 'suberi'}), ('でしたら立つ位置', {'ogura': 'base'}), ('明日も見に来い', {'ogura': 'warai'}), ('いらんかったな', {'hero': 'suberi'})],
    '日-73': [('なんかしました', {'hero': 'odoroki'}), ('関係あります', {'hero': 'base'}), ('ええ苦情やないっすか', {'hero': 'tsukkomi'}), ('怒ってはりました', {'hero': 'suberi'}), ('来てくれはるんすか', {'hero': 'relax'})],
    '日-74': [('縁起ええっすね', {'hero': 'warai'}), ('なんで嫌そうなんすか', {'hero': 'base'}), ('「よし!」', {'shinbashi': 'warai'}), ('言い方!', {'hero': 'tsukkomi'}), ('これで、六本目や', {'hero': 'suberi'}), ('堪忍してください', {'hero': 'odoroki'})],
    '日-76': [('食べてるて', {'hero': 'suberi'}), ('かなわんなぁ', {'hero': 'relax'}), ('似すぎやろ', {'hero': 'odoroki'}), ('だまされへんぞ', {'hero': 'base'}), ('「……オカン?」', {'hero': 'odoroki'})],
    '日-77': [('照れるな', {'hero': 'warai'}), ('……ほかは', {'hero': 'base'}), ('もっとええこと', {'hero': 'tsukkomi'}), ('いつ言うた', {'hero': 'odoroki'}), ('聞いとったんか', {'hero': 'suberi'}), ('忘れとったわ', {'hero': 'relax'}), ('書くな', {'hero': 'tsukkomi'})],
    '日-79': [('耳が痛いな', {'hero': 'suberi'}), ('たぶんな', {'hero': 'relax'}), ('昨日は、言いすぎた', {'hero': 'shinken'}), ('覚えてへんのかい', {'hero': 'tsukkomi'}), ('あかんのか、それ', {'hero': 'odoroki'}), ('俺が悪かった', {'hero': 'suberi'})],
    '日-81': [('その間が', {'hero': 'suberi'}), ('急に、どないしたんすか', {'hero': 'base'}), ('ちょっと照れるな', {'hero': 'relax'}), ('いや、今のっす', {'hero': 'warai'}), ('子ども、泣きました', {'hero': 'base'})],
    '日-82': [('お子さまメニューやないか', {'hero': 'tsukkomi'}), ('二時間やって九個', {'ogura': 'suberi'}), ('貸してみ', {'hero': 'base'}), ('印刷ミスなんです', {'hero': 'odoroki', 'ogura': 'odoroki'}), ('それが十個目や', {'hero': 'tsukkomi'}), ('美しい', {'ogura': 'warai'})],
    '日-83': [('出番でスベってん', {'hero': 'suberi'}), ('元気出しや', {'hero': 'odoroki'}), ('勢ぞろいやないか', {'hero': 'tsukkomi'}), ('……何をや', {'hero': 'base'}), ('うちの店のソース', {'hero': 'tsukkomi'})],
    '日-84': [('鍵、なくしました', {'hero': 'suberi'}), ('なんでも言うてください', {'hero': 'base'}), ('任しといてください', {'hero': 'warai'}), ('芸人に頼むこと', {'hero': 'odoroki'}), ('……すんません', {'hero': 'suberi'}), ('久しぶりなのよ', {'hero': 'relax'}), ('オチまで半分', {'hero': 'suberi'})],
    '日-85': [('お前、それ、勝ちたいか', {'hero': 'katamayu'}), ('俺もや', {'hero': 'suberi'}), ('いらねえのかと思った', {'hero': 'odoroki'}), ('食べたかったんすよ', {'hero': 'tsukkomi'}), ('遠慮したやつから順に', {'hero': 'suberi'}), ('こっちの台詞や', {'hero': 'warai'})],
    '日-86': [('「は?」', {'hero': 'odoroki'}), ('もう、ええやろ', {'hero': 'base'}), ('焦げるて', {'hero': 'odoroki'}), ('店のやつや', {'hero': 'warai'})],
    '日-87': [('わかります?', {'hero': 'warai'}), ('定価やないか', {'hero': 'tsukkomi'}), ('……百円', {'hero': 'shinken'}), ('ええんかい', {'hero': 'odoroki'}), ('まだのせとったんか', {'hero': 'tsukkomi'})],
    '日-89': [('もう一周いくか', {'hero': 'suberi'}), ('小倉? お前', {'hero': 'odoroki'}), ('読むとこから入るんか', {'hero': 'katamayu'}), ('決着つけえ', {'hero': 'tsukkomi'}), ('……決めました', {'ogura': 'shinken'}), ('歩くんかい', {'hero': 'tsukkomi'}), ('迷いがありません', {'ogura': 'warai'})],
    '日-91': [('ええ夢やないか', {'hero': 'warai'}), ('感じ悪いな', {'hero': 'katamayu'}), ('関係ないやんけ', {'hero': 'tsukkomi'}), ('どっちやねん', {'hero': 'tsukkomi'}), ('すっとしたわ', {'hero': 'relax'}), ('きつめに頼むわ', {'hero': 'base'})],
    '日-92': [('……ラーメンっす', {'hero': 'suberi'}), ('混ざってました', {'hero': 'odoroki'}), ('……後輩っす', {'hero': 'suberi'})],
    '日-97': [('びっくりするぞ', {'hero': 'warai'}), ('全員、豆腐かい', {'hero': 'tsukkomi'})],
    '日-98': [('いちばん難しいやつ', {'hero': 'shinken'}), ('見えへんっす', {'hero': 'odoroki'}), ('言いたかっただけ', {'hero': 'katamayu'}), ('当たったんすか', {'hero': 'odoroki'}), ('やり直しましょ', {'hero': 'suberi'})],
    '日-99': [('……猫舌っすか', {'hero': 'katamayu'}), ('ええやないっすか', {'hero': 'base'}), ('一生アイス', {'hero': 'suberi'})],
    '日-102': [('任しといて', {'hero': 'warai'}), ('植木に、っすか', {'hero': 'katamayu'}), ('毎晩、ネタを', {'hero': 'warai'}), ('新ネタを聞かせた鉢', {'hero': 'suberi'})],
    '日-104': [('買い物メモや', {'hero': 'tsukkomi'}), ('途中で気づけ', {'hero': 'tsukkomi'}), ('紙ごと渡して', {'hero': 'suberi'})],
    '日-106': [('張り切っていけ', {'hero': 'warai'}), ('なんて言うてるんや', {'hero': 'base'}), ('遠いわ', {'hero': 'tsukkomi'}), ('ええとこ見せて来い', {'hero': 'tsukkomi'}), ('なんでバレたんや', {'hero': 'odoroki'})],
    '日-94': [('出番、次やぞ', {'hero': 'tsukkomi'}), ('俺も左右ちゃうんか', {'hero': 'odoroki'}), ('おそろいでげす', {'partner': 'warai'}), ('俺、両方右や', {'hero': 'suberi'}), ('堂々としとったら', {'hero': 'shinken'}), ('ぶかぶかやと思た', {'hero': 'suberi'}), ('楽屋に残ってた', {'partner': 'suberi'})],
    '日-107': [('ほな、ちょっとだけ', {'hero': 'base'}), ('あと何人おるんや', {'hero': 'tsukkomi'}), ('日本一や', {'hero': 'warai'}), ('横で全部聞いてる', {'hero': 'odoroki'})],
    '日-109': [('わかりました', {'hero': 'warai'}), ('早い!', {'hero': 'odoroki'}), ('あきません', {'hero': 'tsukkomi'}), ('いただきます', {'hero': 'suberi'}), ('食べづらいっす', {'hero': 'tsukkomi'}), ('もう食べてはる', {'hero': 'tsukkomi'}), ('皮だけっすよ', {'hero': 'suberi'})],
    '日-111': [('そこのお茶取ってくれて', {'hero': 'base', 'partner': 'base'}), ('俺のプリンを食うた', {'hero': 'tsukkomi'}), ('食べてないでげす', {'partner': 'tsukkomi'}), ('なんで知っとるんや', {'hero': 'odoroki', 'partner': 'odoroki'}), ('三日も疑われた', {'hero': 'suberi', 'partner': 'tsukkomi'})],
    # S-25 コンビ名を確かめる場面と、書き直した読み上げ(2027-01-01)
    'S-25-duo-new': [('何番でげしたっけ', {'hero': 'base', 'partner': 'suberi'}), ('さっきも聞いたやろ', {'hero': 'katamayu'}), ('何でげしたっけ', {'hero': 'base', 'partner': 'base'}),
                     ('それは忘れるな', {'hero': 'tsukkomi', 'partner': 'base'}), ('{コンビ名}', {'hero': 'shinken', 'partner': 'base'}),
                     ('誰がつけたんでげすか', {'hero': 'base', 'partner': 'relax'}), ('お前や', {'hero': 'tsukkomi', 'partner': 'odoroki'})],
    'S-25-duo-again': [('何番でげしたっけ', {'hero': 'base', 'partner': 'suberi'}), ('番や', {'hero': 'base', 'partner': 'suberi'}), ('コンビ名は……', {'hero': 'base', 'partner': 'suberi'}),
                       ('去年も聞いたな', {'hero': 'relax', 'partner': 'base'}), ('聞き納め', {'hero': 'relax', 'partner': 'warai'})],
    'S-25-read-player': [('（ワァァ…！）', {'hero': 'odoroki', 'partner': 'odoroki'}), ('やったでげす', {'hero': 'odoroki', 'partner': 'warai'}), ('よっしゃあ', {'hero': 'warai', 'partner': 'warai'})],
    'S-26-pass': [('（ワァァ…！）', {'hero': 'odoroki', 'partner': 'odoroki'}), ('上がったで', {'hero': 'warai', 'partner': 'warai'})],   # 2027-01-02 書き直し
    '01': [('……ついて来い', {'hero': 'odoroki', 'partner': 'odoroki'}), ('お説教でげすか', {'hero': 'suberi', 'partner': 'suberi'}), ('飯だよ', {'hero': 'odoroki', 'partner': 'warai'}),
           ('いいとこ、自分で', {'hero': 'base', 'partner': 'base'}), ('いいとこ、っすか', {'hero': 'katamayu'}), ('もっと尖らせろ', {'hero': 'shinken', 'partner': 'shinken'}), ('絶対、モノにします', {'hero': 'shinken', 'partner': 'warai'}),
           ('煮詰まってんだろ', {'hero': 'suberi', 'partner': 'base'}), ('机にかじりついて', {'hero': 'odoroki'}), ('難しいこと忘れて', {'hero': 'relax', 'partner': 'warai'}), ('肩の力抜けました', {'hero': 'relax'}),
           ('まだ伸びる', {'hero': 'shinken', 'partner': 'shinken'}), ('いい人でげすね', {'hero': 'relax', 'partner': 'relax'})],
    # 2026-12-25 追加した台詞(表情は Claude の案)
    'S-04': [('直してみるわ', {'hero': 'suberi', 'partner': 'suberi', 'hirakata': 'base', 'takeda': 'base'})],   # モノローグを台詞に替えた(2026-12-26)
    'S-10-offer': [('そういう仕事だけは早いな', {'hero': 'base'}), ('誰に刺しにいくか', {'hero': 'shinken'})],
    # 2026-12-26 演芸グランプリの本番前・優勝・締め(優勝なのに矢田がふつうの顔のままだった。表情は Claude の案)
    'S-10': [('五人目、新橋さん', {'hero': 'odoroki', 'partner': 'odoroki'}), ('心強いな', {'hero': 'warai', 'partner': 'base'}),
             ('甘くはつけねえぞ', {'hero': 'odoroki'}), ('見せてみろよ', {'shinbashi': 'warai'})],
    'S-10-win': [('優勝でげす', {'hero': 'odoroki', 'partner': 'warai'}), ('仕上げてきやがったか', {'shinbashi': 'warai'})],
    'S-10-end': [('五人のうちの一人', {'shinbashi': 'base'}), ('活きるでげすね', {'partner': 'warai'}), ('次は、MIグランプリや', {'hero': 'shinken'})],
    '12': [('あの、島本伸一さんっすか', {'hero': 'odoroki'}), ('浮かれてんじゃねえよ', {'hero': 'base'})],
    '12-win': [('ほんまっすか', {'hero': 'warai'})],
    '12-lose': [('すんません', {'hero': 'suberi'})],
    # 2026-12-24 ユーザー「OK」: コンボ発見のシステム表示で2人とも笑顔
    '劇-06': [(NEW3, {'hero': 'warai', 'partner': 'warai'}), (KNOWN3, {'hero': 'warai', 'partner': 'warai'})],
    '多-3': [(NEW3, {'hero': 'warai', 'partner': 'warai'}), (KNOWN3, {'hero': 'warai', 'partner': 'warai'})],
    '北-3': [(NEW3, {'hero': 'warai', 'partner': 'warai'}), (KNOWN3, {'hero': 'warai', 'partner': 'warai'})],
    '朝-3': [(NEW3, {'hero': 'warai', 'partner': 'warai'}), (KNOWN3, {'hero': 'warai', 'partner': 'warai'}), ('モチモチやで', {'hero': 'warai', 'partner': 'warai'})],
    'コ-01': [('を発見した', {'hero': 'warai', 'partner': 'warai'})],
    'コ-02': [('を発見した', {'hero': 'warai', 'ogura': 'warai'})],
}
MA_TEXT = '《・・・》'   # 【間】の表示(名前札なし)
FX = '#fx'   # 演出文字の行の目印(parse_say→lines_to_steps)
# 特殊能力が身につく行(2026-12-25・03_NETA §2.3 ④): 「> システム表示(50%・身についたとき): **◯天丼を身につけた!**」など。
#   かっこの「50%」=その確率 / 「必ず・汎用の青」=汎用から1つ / かっこ無し=必ず(金特のイベント)。名前は js/tokusyu.js にあるものだけ
TOK_LINE = re.compile(r'^> システム表示(?:\(([^)]*)\))?: \*\*(.+?)(を身につけた!|が身についてしまった…)\*\*$')
TOK_NAMES = set(re.findall(r'^\s*\["([◯◎✕][^"]+)"', open(os.path.join(ROOT, 'js', 'tokusyu.js'), encoding='utf-8').read(), re.M))
SKIP_TOGAKI = ('演出', 'テレビ画面', 'ステージ中央', '審査員', 'テキストウィンドウ', 'プレイヤーへ', '遠目に')


# ---- 腕のポーズ(2026-12-18ユーザー承認。パワポケRの画面に倣い、腕は「ここ一番」だけ) ----
# say の step に pose={キャラ: up/banzai/reach/low} を付ける。その台詞の間だけ体の絵を差し替え、次の台詞で base に戻る。
# 左右(upL/upR など)は画面側(success-play の scApplyPoses)が相手のいる側に決める。絵の無いポーズは画面側で斜め上に代える
SAY_CHARA = {'{player}': 'hero', '矢田': 'partner', '枚方': 'hirakata', '竹田': 'takeda', '新橋': 'shinbashi'}
POSE_SAY = [   # 話す人のポーズ。上から順に見て最初に当たったもの
    ('up', re.compile(r'^(よっしゃ|よーし|よし[、。!！ ]|やったる|やるで|燃えてきた)')),   # 決意・気合(台詞の頭)
    ('banzai', re.compile(r'やった[!！〜ー]|やったでげす')),                              # 自分たちの成果への「やった!」
    ('reach', re.compile(r'見てください|これ見る|見てみ|おーい')),                        # 呼びかけ・見せる(相手に腕を伸ばす)
    ('low', re.compile(r'なんでやねん')),                                                  # ツッコミの手
]
# 言葉では当たるが、腕を上げるとおかしい台詞(台本ID → 台詞の一部)。2026-12-24 ユーザー指摘「新橋の練習が挙動がおかしい」: 新橋が主人公に腕を振り上げて見えた
POSE_NONE = {k: '俺が島本さんの役だ' for k in ('12', '12-2', '12-ren')}
POSE_TOGAKI = [('up', ('拳を振り上げ', '手を上げ', '手を振'))]   # 立ち絵のト書き → 次の台詞の間のポーズ
# 言葉では拾えないもの(台本ID → [(台詞の一部, {キャラ: ポーズ})])。台本が変わって当たらなくなったら止まる
_OCHO = lambda *frags: [(f, {'partner': 'banzai'}) for f in frags]
POSE_PICK = {
    'S-07-2': [('二人で事務所をつくることに', {'hirakata': 'side'})], 'S-16-D': [('連覇します』って言っちゃった', {'hirakata': 'reach'})],   # 2027-01-01 表情と同じく Claude の案
    # 矢田のお調子者な発言 → バンザイ(2026-12-18ユーザー指示)
    'S-00': _OCHO('や〜だ』。……矢田だけに'),
    'S-07': _OCHO('ゲスゲス! こういうの、断ったら失礼', 'ゲスゲス! ……じゃ、お先でげす'),
    'S-07-3': _OCHO('お茶くみくらいしか能がない'),
    'S-14-mid': _OCHO('オイラは『や〜だ』', '十年スベってるでげす'),
    'S-16-A-mid': _OCHO('オイラは『や〜だ』'),
    'S-16-C-win': _OCHO('ゲスゲス! 今すぐするでげす', '勝ったでげす!!'),   # 後者は優勝の歓喜(「やった!」と同じ扱い)
    'S-25-read-player': [('やったでげす', {'partner': 'banzai'}), ('よっしゃあ', {'hero': 'banzai'})],   # 2027-01-02 Claude の案
    'S-23-R-1': [('まだ決勝に上がってへんぞ', {'hero': 'side'}), ('今しかないんです', {'ogura': 'side'}), ('どうやねん、今年の顔ぶれは', {'hero': 'side'})],   # 2027-01-02 Claude の案
    'S-26-pass': _OCHO('オイラたちでげす!!') + [('上がったで', {'hero': 'up'})],   # 敗者復活の歓喜(同上)
    'TV-2': _OCHO('三つもでげすか', 'ゲスゲス! そうこなくっちゃ'),           # 前者は驚き
    'N-06': _OCHO('運勢ランキング堂々', 'でも１位は１位でげす'),
    '20': _OCHO('現役バリバリでげすよ'),
    '05': _OCHO('景気よく行くでげす'),
    '10': _OCHO('すっごい儲け話を掴んだ', '大当たりでげす〜!!'),
    '日-04': _OCHO('褒められたでげす! ゲスゲス'),
    '日-19': _OCHO('仕事は取れるでげす。ゲスゲス'),
    '日-27': _OCHO('読まれたでげす!! ゲスゲス'),
    '日-29': _OCHO('これから知られるってことでげす'),
    'S-27': _OCHO('語尾以外は、完璧でげす'),
    '倉-4': _OCHO('今のは小倉さんの一番のボケでげす'),
    'N-22': _OCHO('オイラのせいにされたでげす'),
    '遊-10': _OCHO('のど自慢、二人でエントリー'),
    '24': _OCHO('姉さんの手作りカレーでげす'),
    '07': _OCHO('で、出るに決まってるでげす'),
    '日-13': _OCHO('今夜はもやし祭りでげす'),
    'S-21': _OCHO('動きやすいでげす! これなら', '家賃、大丈夫でげすか'),   # 後者は驚き
    '19': _OCHO('さっきのオイラの投稿', 'ピンチをチャンスに変えた'),   # 前者は驚き
    # コミカルな場での驚き → バンザイ(主人公・矢田。2026-12-18ユーザー指示)
    'TV-1': _OCHO('バ、バラエティでげすか'),
    '03': _OCHO('オイラたちにでげすか'),
    '09': _OCHO('オイラたちのこと知ってくれてる'),
    '13': _OCHO('ネタ帳でげすか!?'),
    '18': _OCHO('あの大御所がいたらしい'),
    '劇-01': _OCHO('スーツのボタン、取れてる'),
    '日-18': [('今ですか!?', {'hero': 'banzai'})],
    'S-29-A': [('言えや! 電話で!', {'hero': 'low'})], 'S-29-C-call': [('行ってくるわ', {'hero': 'up'})],   # 2026-12-26(Claude の案)
}

# 2026-12-26 S-29(3年目の12/25)の表情。台詞の順に「主人公/美咲」(Claude の案)。美咲の泣き顔の絵は無いので、泣く所は伏し目(relax)
FACE_ROWS = {
    'S-29-A': 'relax/warai warai/warai warai/warai odoroki/warai odoroki/relax tsukkomi/relax tsukkomi/warai tsukkomi/warai '
              'shinken/base shinken/base shinken/relax suberi/relax suberi/base suberi/base suberi/shinken shinken/base '
              'shinken/base shinken/base shinken/base odoroki/warai suberi/warai',
    'S-29-B': 'odoroki/base odoroki/relax suberi/relax suberi/warai suberi/base shinken/base shinken/base katamayu/base katamayu/shinken suberi/shinken '
              'suberi/relax shinken/base '
              'shinken/base relax/relax suberi/relax relax/warai warai/relax warai/warai '
              'shinken/base warai/relax warai/relax warai/warai relax/warai relax/warai',
    'S-29-C': 'base/relax suberi/relax suberi/base suberi/base suberi/base kuyashii/base kuyashii/base shinken/base',
    'S-29-C-call': 'odoroki/base base/base odoroki/base odoroki/base suberi/base suberi/warai suberi/relax shinken/shinken '
                   'shinken/base shinken/warai relax/warai relax/warai shinken/base',
    # 2027-01-01 美咲の涙顔(ユーザーの原画「これで」): 「なんで、お前が先に泣くねん」から泣く、「世界一や」から泣き笑い
    'S-29-C-end': 'shinken/warai suberi/warai suberi/base suberi/base suberi/relax suberi/relax odoroki/namida kuyashii/namida kuyashii/namida kuyashii/nakiwarai relax/nakiwarai relax/nakiwarai warai/nakiwarai',
}


def exit_after_last_word(out):
    """「【立ち絵:〇〇、去っていく】」のすぐ後に〇〇本人の台詞があるとき(去り際の一言)は、その台詞を言い終えてから消す。
    2026-12-19: 18 の梅田「……精進せえ。次に会う時は、テレビでな」が、立ち絵が消えた後に出ていたため"""
    who = {v: k for k, v in NAMES.items()}
    for sc in out.values():
        st = sc.get('steps', []) if isinstance(sc, dict) else []
        for i in range(len(st) - 1):
            h, nx = st[i], st[i + 1]
            if set(h) == {'hide'} and 'say' in nx and re.split(r'[(（]', nx['say'])[0] == who.get(h['hide']):
                st[i], st[i + 1] = nx, h


def add_phone(out):
    """電話の相手の最初の台詞に phone:{chara, bg} を付ける(画面を左6:右4に分ける。success-play の onPhone)。
    step は増やさない(表情・ポーズ決めページの記録は台詞の step の位置で引くため)"""
    for sid, sc in out.items():
        st = sc.get('steps', []) if isinstance(sc, dict) else []
        x = next((x for x in st if x.get('say') in PHONE), None)
        if x is not None:
            c, bg = PHONE[x['say']]
            x['phone'] = {'chara': c, 'bg': bg}
            # 電話のあとで場所が変わる台本(日-40「頼んでみる」→ 劇場の楽屋)は、変わった後の最初の台詞で分割を閉じる
            for i in range(st.index(x) + 1, len(st)):
                if 'bg' in st[i]:
                    next(y for y in st[i:] if 'say' in y)['phone'] = None
            if sid in PHONE_OFF:
                hit = [y for y in st if PHONE_OFF[sid] in y.get('text', '')]
                assert len(hit) == 1, (sid, '電話を閉じる台詞が1つに決まらない')
                hit[0]['phone'] = None


def apply_acts(out):
    for sid, (match, act) in ACTS.items():
        hits = [x for x in out[sid]['steps'] if match(x)]
        assert len(hits) == 1, (sid, '動きを付ける step が1つに決まらない')
        hits[0]['act'] = act


def apply_scenes(out):
    """SCENES の場面の差し替えを台詞の step に付ける・POS_EVENT の立ち位置に置き換える(どちらも step の数は変えない)"""
    for sid, lst in SCENES.items():
        for frag, sc in lst:
            hits = [x for x in out[sid]['steps'] if 'say' in x and frag in x.get('text', '')]
            assert len(hits) == 1, (sid, frag, '場面を差し替える台詞が1つに決まらない')
            stage = {k: v for k, v in sc.items() if k not in ('panel', 'phone')}
            if stage:
                hits[0]['scene'] = stage
            for k in ('panel', 'phone'):   # 審査員パネル・電話の分割画面(None=閉じる)
                if k in sc:
                    hits[0][k] = sc[k]
    for sid, d in MOBS.items():
        says = [x for x in out[sid]['steps'] if 'say' in x]
        def one(frag):
            hits = [x for x in says if frag in x['text']]
            assert len(hits) == 1, (sid, frag, 'モブを出し入れする台詞が1つに決まらない')
            assert 'scene' not in hits[0], (sid, frag, '場面の差し替えと重なる')
            return hits[0]
        for frag, ids in d['at']:
            one(frag)['scene'] = {'show': [[c, p] for c, p in zip(ids, ('C', 'RC'))]}
        for frag in d.get('off', []):
            one(frag)['scene'] = {'hide': sorted(set(d['who'].values()))}
        for x in says:   # だれがしゃべっているか(コンビの重ねで手前に出す)
            c = d['who'].get(x['say'].replace('(モブ)', ''))
            if c:
                x['who'] = c
    for sid, m in POS_EVENT.items():
        hit = 0
        for x in out[sid]['steps']:
            if x.get('chara') in m:
                x['pos'] = m[x['chara']]; hit += 1
        assert hit, (sid, '立ち位置を置き換える立ち絵がない')


def apply_bg_event(out):
    """BG_EVENT の背景に置き換える(step の数は変えない)"""
    for sid, m in BG_EVENT.items():
        hit = 0
        for x in out[sid]['steps']:
            if x.get('bg') in m:
                to = m[x['bg']]
                x['bg'] = to[hit] if isinstance(to, list) else to   # 並び=出てくる順に別の背景
                hit += 1
        assert hit, (sid, '置き換える背景がない')


def known_combo(st, combo, new, idea):
    """「コンボ「…」を教わった！」の2行(初めて / もう知っている)を分ける。new=初めてのときの条件。知っていれば代わりに発想力が上がる"""
    i = next(k for k, x in enumerate(st) if x.get('text') == 'コンボ「%s」を教わった！' % combo)
    assert '（発想力 ' in st[i + 1]['text']
    st[i:i + 2] = [{'when': new, 'goto': 'NEW'}, {'jump': 'KNOWN'}, {'label': 'NEW'}, st[i], {'jump': 'NEXT'},
                   {'label': 'KNOWN'}, {'eff': {'idea': idea}}, st[i + 1], {'label': 'NEXT'}]


def apply_face_pick(data):
    """FACE_PICK を台詞の step に付ける(確定記録の前に呼ぶ=確定した記録が勝つ)。探す文字の $ は台詞の終わり"""
    for sid, picks in FACE_PICK.items():
        for frag, faces in picks:
            hit = [st for st in data[sid]['steps'] if 'say' in st and frag in st['text'] + '$']
            if len(hit) != 1:
                raise SystemExit('FACE_PICK: %s「%s」に当たる台詞が %d 件' % (sid, frag, len(hit)))
            hit[0].setdefault('faces', {}).update(faces)
    for sid, row in FACE_ROWS.items():
        says, row = [st for st in data[sid]['steps'] if 'say' in st], [r.split('/') for r in row.split()]
        if len(says) != len(row):
            raise SystemExit('FACE_ROWS: %s の台詞は %d 件、表情は %d 件' % (sid, len(says), len(row)))
        for st, (h, m) in zip(says, row):
            st['faces'] = {'hero': h, 'misaki': m}


REC_KEY = re.compile(r'(\d+)(?:t(\d+))?([ab])?')
MA_LEN = {1: '《・・・》', 2: '《・・・・・・》'}   # 編集ページの「間」の長さ(1=台本の【間】と同じ0.9秒 / 2=1.8秒)


def clear_faces(data):
    """前回の変換で付けた表情・間・背景の変更を消す(この変換で作らない S-00 などは、前回の結果を読み込んでいるため)"""
    for sc in data.values():
        for st in (sc.get('steps', []) if isinstance(sc, dict) else []):
            for k in ('faces', 'pre', 'post', 'bgTo', 'bgOnce', 'off', 'place'):
                st.pop(k, None)


def apply_face_records(data):
    """表情・ポーズ決めページで確定した記録(data/face_records.json)を台詞の step に付ける。
    faces={キャラ: 表情}(その台詞から変える。次に記録のある台詞まで続く)/pose={キャラ: ポーズ}(その台詞の間だけ。記録では「なし」も決めたもの)。
    記録の話す人と台本の話す人が違うときは付けない(台本を直して行がずれた記録を別の台詞に当てないため)。文だけ違うのは承認済みの台詞の直しなので付ける。
    2026-12-20 ユーザー指示「表情・ポーズ案も八割近く確定しました。いったんプッシュで」
    2026-12-31 ユーザー指示「背景の変更と、「間」を挿入する調整もできるようにして」:
      bg → bgTo(この台詞から背景を変える)/ ma → 間のページを、台詞の前(pre)か直後(post)に足す。どちらも step の番号は動かさない。
    2027-01-01 ユーザー指示「背景のみや暗転を入れたいので、キャラOFFのボタンも作って。それとキャラの配置も変えられるように」:
      bg1 → bgOnce(背景はこの台詞の間だけ)/ off → キャラOFF(この台詞の間だけ)/ place={キャラ: 横位置%}(次に動かすか、人が出入りするまで。空なら自動の並びに戻す)
    記録の番号: 12=step 12 / 12t0=step 12 の then の0番目 / 12b=step 12 の前の間 / 12a=step 12 の直後の間(js/face-pages.js と同じ)"""
    path = os.path.join(os.path.dirname(OUT), 'face_records.json')
    if not os.path.exists(path):
        return
    recs = json.load(open(path, encoding='utf-8'))
    ok, ma, bg, off, place, bad, edited = 0, 0, 0, 0, 0, [], []
    for key, r in recs.items():
        if key.startswith('_'):
            continue
        sid, i = key.rsplit('|', 1)
        i, t, side = REC_KEY.fullmatch(i).groups()
        st = data.get(sid, {}).get('steps', [])
        x = st[int(i)] if int(i) < len(st) else None
        if x and t is not None:
            th = x.get('then', [])
            x = th[int(t)] if int(t) < len(th) else None
        if not x or 'say' not in x:
            bad.append(key); continue
        look = {'faces': {c: v['face'] for c, v in r['chars'].items()}}
        pose = {c: v['pose'] for c, v in r['chars'].items() if v['pose']}
        if pose:
            look['pose'] = pose
        if r.get('bg'):
            look['bgTo'] = r['bg']; bg += 1
            if r.get('bg1'):
                look['bgOnce'] = True
        if r.get('off'):
            look['off'] = True; off += 1
        if r.get('place') is not None:
            look['place'] = r['place']; place += 1
        if side:   # 台詞の前・直後に足した間
            x['pre' if side == 'b' else 'post'] = [{'say': '', 'text': MA_LEN[r['ma']], **look}]
            ma += 1; continue
        spk = r['speaker'].replace('母(', 'オカン(')   # 2026-12-19 名前札「母」→「オカン」(記録はその前に確定したもの)
        if x['say'].replace('(モブ)', '') != spk.replace('(モブ)', ''):   # 「(モブ)」は台本の中だけの目印。編集ページの名前札には出ない
            bad.append(key); continue
        if (x.get('text') or '')[:80] != r['text']:
            edited.append(key)   # 同じ行・同じ話す人で、文だけ直したもの(承認済みの台詞の直し)。記録はそのまま使う
        x.pop('pose', None)
        x.update(look)
        ok += 1
    print('表情・ポーズの確定記録: %d 件を反映(うち文を直した台詞 %d 件・背景の変更 %d 件・キャラOFF %d 件・配置 %d 件) / 足した間 %d 件 / 話す人が合わず外した記録 %d 件%s' % (ok, len(edited), bg, off, place, ma, len(bad), (' ' + ' '.join(bad[:20])) if bad else ''))


def add_poses(out):
    """全台本の say に pose を付ける(ト書き由来は lines_to_steps で付いている)。
    舞台にいないキャラの分は画面側が無視する(S-25 の読み上げなど、立ち絵を別の台本で出して実行時につなぐ場面があるため)"""
    used = set()
    for sid, sc in out.items():
        for st in (sc.get('steps', []) if isinstance(sc, dict) else []):
            if 'say' in st and not st.get('fx'):
                pose = dict(st.get('pose', {}))
                c = SAY_CHARA.get(st['say'])
                if c and not (sid in POSE_NONE and POSE_NONE[sid] in st['text']):
                    t = st['text'].strip('「」').lstrip('…・ 　')
                    for p, rx in POSE_SAY:
                        if rx.search(t):
                            pose[c] = p
                            break
                for k, (frag, pz) in enumerate(POSE_PICK.get(sid, [])):
                    if frag in st['text']:
                        pose.update(pz); used.add((sid, k))
                if pose:
                    st['pose'] = pose
                else:
                    st.pop('pose', None)
    miss = [(sid, f) for sid, lst in POSE_PICK.items() for k, (f, _) in enumerate(lst) if (sid, k) not in used]
    if miss:
        raise SystemExit('POSE_PICK が当たらない: %s' % miss)


NEG_SMILE = [('笑顔が消', 'suberi'), ('笑みが', 'shinken'),   # 「笑」を含むが笑っていない言い方(先に見る)
             ('笑顔とは、少し違う', 'base'), ('目は笑っていない', 'base')]
KYO = re.compile(r'はらへん|まへん|らはる|居はる|やし、|やろね|ほな|ましょか|できませんわ')   # 竹田の京言葉(この台詞の間は「いけず」の顔)
SAY_FACE = [('shinbashi', 'warai', re.compile(r'^ふっ'))]   # 台詞の頭の言葉 → その台詞の間だけの表情(新橋の「ふっ」=笑顔。2026-12-18ユーザー承認)


def face_of(text, faces=None):
    """ト書きの言葉 → 表情。faces=そのキャラにある表情(無い表情は飛ばして次を見る)"""
    ok = lambda f: faces is None or f == 'base' or f in faces
    for k, f in NEG_SMILE:
        if k in text:
            return f if ok(f) else 'base'
    if 'ではなく' in text:   # 「いつもの余裕の笑みではなく、引き締まった表情」=後ろが今の表情
        text = text.split('ではなく')[-1]
    for face, keys in FACE_KEYS:
        hit = [text.find(k) for k in keys if k in text]
        if not hit or not ok(face):
            continue
        if face == 'odoroki':   # 驚いたあとに別の表情が続くとき(「ハッとして、気を引き締める」「驚き、照れる」)は後ろの表情
            for part in re.split(r'、|それから', text[min(hit):])[1:]:
                g = face_of(part, faces)
                if g and g != 'odoroki':
                    return g
        return face
    return None


def bg_of(text):
    text = re.split(r'または| or ', text)[0]   # 「居酒屋、または劇場の楽屋」は先に書いた場所
    for bg, keys in BG_KEYS:
        if any(k in text for k in keys):
            if bg in ('black', 'sepia_flashback'):
                return bg
            for t, words in BG_TIME:
                if any(w in text for w in words):
                    return bg + '_' + t
            return bg
    return None


def conv_text(t):
    t = t.replace('〇〇〇〇', '\u0000')        # 別コンビ名の伏せ字は残す
    t = t.replace('〇〇', '{player}')
    return t.replace('\u0000', '〇〇〇〇')


def parse_say(line):
    """> 話者: 「…」 / > モノローグ(主人公): … / > システム表示: **…** を (say, text) に。台詞でなければ None"""
    m = re.match(r'^>\s?([^「:：]+?)[:：]\s*(.*)$', line)
    if not m:
        return None
    sp, body = m.group(1).strip(), m.group(2)
    if sp in ('補足',) or sp.startswith('▼'):
        return None
    if sp.startswith('システム表示'):   # 「システム表示(パターン1)」等の注記付きも表示扱い
        return ('', conv_text(body.replace('**', '')))
    if sp.startswith('モノローグ'):
        return ('', conv_text(body))
    if sp.startswith('演出文字'):       # 効果音・場の空気を文字で見せる行(2026-12-16)。名前札なし・色を変える
        return (FX, conv_text(body))
    sp = '{player}' + sp[3:] if sp.startswith('主人公') else sp
    return (sp, conv_text(body))


def split_outside(s, sep):
    """かっこ()の外にある sep で分ける(「竹田スモーク(小綺麗な御曹司、穏やかな笑み)」を1つに保つ)"""
    out, cur, depth = [], '', 0
    for ch in s:
        if ch in '(（':
            depth += 1
        elif ch in ')）':
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [t for t in out if t.strip()]


def pos_of(chara, members):
    """立ち位置。members=その場にいる全員(並び替えはこの関数だけで決める)"""
    if set(QUAD) <= members:
        return QUAD.get(chara, 'C')
    if chara == 'partner' and 'takeda' in members:
        return 'C' if 'hero' in members else 'L'   # 主人公がいない(祝勝会の矢田・枚方・竹田)ときは矢田が左
    if chara == 'hirakata' and not members & {'hero', 'partner'}:
        return 'L'   # 平成レトロの二人だけの場面(S-15)は枚方が左・竹田が右(中央と右では重なる)
    return POS.get(chara, 'C')


class Conv:
    def __init__(self):
        self.on = {}    # chara -> pos
        self.face = {}  # chara -> 今の表情(表情の絵があるキャラだけ)
        self.pose_next = {}  # chara -> 次の台詞の間のポーズ(立ち絵のト書きから)
        self.pose_hold = {}  # chara -> 次のト書きまで続くポーズ(「〜たまま」)

    def show(self, steps, chara, face=None, members=None):
        members = set(members if members is not None else self.on) | {chara}
        pos = pos_of(chara, members)
        for c, p in list(self.on.items()):   # 同じ位置の別キャラは置き換わる(並び替えで動くだけの人は残す)
            if p == pos and c != chara and (c not in members or pos_of(c, members) == pos):
                del self.on[c]; self.face.pop(c, None)
        st = {'chara': chara, 'pos': pos}
        if chara in SPRITE:
            st['face'] = face or 'base'
            self.face[chara] = st['face']
        steps.append(st)
        self.on[chara] = pos

    def relayout(self, steps):
        """顔ぶれが変わって立ち位置が変わる人を、今の表情のまま動かす(4人並び⇔2人並び)"""
        members = set(self.on)
        for c, p in list(self.on.items()):
            if c in self.on and pos_of(c, members) != p:
                self.show(steps, c, self.face.get(c), members)

    def hide(self, steps, chara):
        if chara == 'all':
            if self.on:
                self.last = dict(self.on)   # 暗転・場面転換の前の顔ぶれ(場所だけ変わるときに戻す)
            steps.append({'hide': 'all'}); self.on.clear(); self.face.clear(); return
        if chara in self.on:
            steps.append({'hide': chara}); del self.on[chara]; self.face.pop(chara, None)

    def kyo(self, steps, text):
        """竹田の台詞: 京言葉なら「いけず」の顔に、標準語に戻ったら元の顔に(2026-12-18ユーザー指示)"""
        if 'takeda' not in self.on:
            return
        cur = self.face.get('takeda', 'base')
        if KYO.search(text):
            if cur != 'ikezu':
                self.before_ikezu = cur
                self.show(steps, 'takeda', 'ikezu')
        elif cur == 'ikezu':
            self.show(steps, 'takeda', getattr(self, 'before_ikezu', 'base'))

    def say_face(self, steps, chara, text):
        """SAY_FACE に当たる台詞の前に表情を変える。台詞のあとで戻すための (キャラ, 元の表情) を返す"""
        t = text.strip('「」').lstrip('…・ 　')
        for c, f, rx in SAY_FACE:
            # 分岐の中(新しい Conv で舞台の顔ぶれを知らない)では、話している本人がいるとみなす
            if c == chara and (c in self.on or not self.on) and f in FACES.get(c, ()) and rx.search(t):
                prev = self.face.get(c, 'base')
                if prev != f:
                    self.show(steps, c, f)
                    return (c, prev)
        return None

    def togaki(self, steps, inner):
        if inner.startswith('→'):
            return
        if inner.startswith('SE'):
            raise SystemExit('【SE:…】は使わない。音は「> 演出文字: （…）」で書く(CAST): %s' % inner)
        if inner == '間':   # 【間】=「・・・」を一字ずつゆっくり出して間を作る(2026-12-17ユーザー指示。《》=1文字0.3秒)
            steps.append({'say': '', 'text': MA_TEXT}); return
        if inner.startswith('入力:コンビ名'):   # プレイヤーがコンビ名を決める画面(S-25・2027-01-01)
            steps.append({'ask': 'コンビ名'}); return
        if inner.startswith('時間経過'):
            steps.append({'wait': 700})
            rest = inner[len('時間経過'):].lstrip('。、 ')
            if rest: self.togaki(steps, rest)   # 「時間経過。立ち絵登場:矢田」の立ち絵も読む(劇-03・2026-12-19)
            return
        if inner.startswith('暗転'):
            steps.append({'bg': 'black'}); self.hide(steps, 'all'); self.bg = 'black'; return
        if inner.startswith(SKIP_TOGAKI):
            return
        loc, chara_part = inner, ''
        if '立ち絵' in inner:
            i = inner.index('立ち絵')
            loc, chara_part = inner[:i], inner[i:]
        if loc.strip('。、 '):
            bg = bg_of(loc)
            if bg and bg == getattr(self, 'bg', None) and not chara_part:
                bg = None   # 同じ場所の言い直し(「オーディションで、…」等)は背景を出し直さない
            if bg:
                self.bg = bg
                before = dict(self.on) or dict(getattr(self, 'last', {}))
                steps.append({'bg': bg}); self.hide(steps, 'all')
                if not chara_part and bg != 'black':   # 場所だけ変わる=同じ顔ぶれのまま続く
                    for c in before:
                        self.show(steps, c, None, set(before))
        if chara_part:
            self.charas(steps, chara_part)

    def group_of(self, word):
        """ト書きの主語 → キャラの並び(キャラでなければ None)"""
        base = re.split(r'[(（。]', word)[0].strip()
        if base.endswith('さん') and base[:-2] in NAMES: base = base[:-2]   # 「立ち絵登場:新橋さん」(TV-3B・2026-12-19)
        for sn in STAGE_NAMES:
            if base.endswith(sn) and base[:-len(sn)] in NAMES:
                base = base[:-len(sn)]
        if base in NAMES: return [NAMES[base]]
        if base == '先輩' and 'senpai' in self.on: return ['senpai']   # 06 の「先輩、軽く手を上げて去っていく」
        if base == '作家' and 'sakka' in self.on: return ['sakka']   # 02 の「作家、去る」(稽古の作家など、ほかの作家は別人)
        if base.startswith('平成レトロの二人') or base == '枚方と竹田': return ['hirakata', 'takeda']
        if base.startswith('主人公と矢田'): return ['hero', 'partner']
        if base == '二人':   # 平成レトロがいる場面の「二人、去る」は平成レトロの二人
            return ['hirakata', 'takeda'] if {'hirakata', 'takeda'} <= set(self.on) else ['hero', 'partner']
        if base == '四人': return ['hero', 'partner', 'hirakata', 'takeda']
        return None

    def charas(self, steps, part):
        entering = part.startswith('立ち絵登場')
        body = part.split(':', 1)[1] if ':' in part else part.split('：', 1)[-1]
        # 文(。)ごとに読む。1文目=「名前、名前(説明)、説明」。2文目からは
        #   「名前は…」「名前、…」 → その人の説明(主人公、見送る / 枚方は…悪気ゼロの笑顔)
        #   ほかの物が主語の文(テレビの中の平成レトロは…) → 読まない。表情・目・顔などが主語の文と主語のない文 → 前の説明に足す
        clauses = []   # [names=[(group, own)], shared] … shared=名前以外の説明(その文の全員に掛かる)
        for k, sen in enumerate(split_outside(body, '。')):
            if k == 0:
                names, hints = [], []
                for tok in split_outside(sen, '、'):
                    g = self.group_of(tok)
                    if g: names.append((g, tok))
                    else: hints.append(tok)
                clauses.append([names, '、'.join(hints)])
                continue
            m = re.match(r'^([^、。はが]+?)[は、](.*)$', sen)
            g = self.group_of(m.group(1)) if m else None
            if g:
                clauses.append([[(g, '')], m.group(2)])   # 2文目からの「名前、…」は、その文がその人の説明
                continue
            subj = re.match(r'^([^、。]{1,14}?)は', sen)
            if subj and not any(w in subj.group(1) for w in ('表情', '目', '顔', '拳', '手', '声')):
                continue
            clauses[-1][1] += '。' + sen
        for names, shared in clauses:
            leave = any(k in shared for k in ('去っていく', '去る', '去り', '出ていく', '奥へ', '戻っていく'))
            alone = 'ひとり' in shared
            if alone and names:
                self.hide(steps, 'all')
            members = set(self.on) if leave else set(self.on) | {c for g, _ in names for c in g}
            for group, own in names:
                for c in group:
                    if leave:
                        self.hide(steps, c); continue
                    for p, keys in POSE_TOGAKI:   # 「拳を振り上げ」「手を上げ」→ 次の台詞の間だけそのポーズ
                        if any(k in own + shared for k in keys):
                            self.pose_next[c] = p
                            if 'まま' in own + shared:   # 「拳を振り上げたまま止まる」= 次のト書きまで上げたまま
                                self.pose_hold[c] = p
                    f = (face_of(own, FACES[c]) or face_of(shared, FACES[c])) if c in SPRITE else None
                    if c in self.on and not entering and (f is None or f == self.face.get(c)):
                        continue           # 表情の変化なし=そのまま
                    self.show(steps, c, f, members)
            self.relayout(steps)


def tok_steps(steps, m):
    """特殊能力が身につく行。身につかなければ何も表示しない。文は実行時に入る({特殊能力}・{消えた特殊能力}=success-play の tokEff)。
    抽選つきの行は、直前の台詞の step の then に入れる(step の番号を変えない=表情・ポーズ決めの記録の位置をずらさない)。必ず身につく行は1つの step にする"""
    note, name, tail = m.group(1) or '', m.group(2), m.group(3)
    p, pool = re.search(r'(\d+)%', note), re.search(r'必ず・汎用の([青赤])', note)
    if pool:
        eff = {'pool': {'青': 'blue', '赤': 'red'}[pool.group(1)]}
        red = pool.group(1) == '赤'
    else:
        if name not in TOK_NAMES:
            raise SystemExit('js/tokusyu.js に無い特殊能力: ' + name)
        eff = {'name': name, **({'p': int(p.group(1))} if p else {})}
        red = name[0] == '✕'
        if not p and name[0] != '◎':
            raise SystemExit('確率の書かれていない特殊能力: ' + name)
    if red != (tail != 'を身につけた!'):
        raise SystemExit('身についたときの文が色と合わない: ' + name)
    end = 'TOK-' + (name if name in TOK_NAMES else eff['pool'])
    miss = lambda k: {'when': {'noVar': k}, 'goto': end}
    got = {'say': '', 'text': '{特殊能力}'}
    tail_steps = [miss('消えた特殊能力'), {'say': '', 'text': '{消えた特殊能力}が消えた!'}, {'label': end}]
    prev = next(x for x in reversed(steps) if 'say' in x)
    if p:
        prev['then'] = [{'eff': {'tok': eff}}, miss('特殊能力'), got] + tail_steps
    else:
        prev['then'] = [{'eff': {'tok': eff}}, miss('特殊能力')]
        steps.append({**got, 'tok': 1, 'then': tail_steps})


def lines_to_steps(lines, conv=None, eff_at=None):
    """eff_at: {システム表示の本文の一部: eff dict} — その表示の直前に効果を入れる"""
    conv = conv or Conv()
    steps, says = [], []
    mark = None
    for raw in lines:
        line = raw.rstrip()
        if not line or line.startswith('---') or line.startswith('#') or line.startswith('**'):
            continue
        if line.startswith('◆ここから(採点ボードの後は飛ばす)'):   # 採点ボード(審-02)で見せた台詞に board の印を付ける(S-16 C)
            mark = len(steps); continue
        if line.startswith('◆ここまで') and mark is not None:
            for st in steps[mark:]:
                if 'say' in st: st['board'] = 1
            mark = None; continue
        if line.startswith('【'):
            conv.pose_hold = {}   # 「〜たまま」のポーズは次のト書きで下ろす
            segs = re.findall(r'【([^】]*)】', line) or [line[1:]]   # 1行に【…】が複数あるときは1つずつ(07の「立ち絵:主人公、矢田】【立ち絵登場:…」)
            for inner in segs:
                if '早口' in inner:   # 「スイッチが入って早口に」=次の台詞だけ文字送りを速くする(2026-12-17ユーザー指示)
                    conv.fast = True
                n = len(steps)
                conv.togaki(steps, inner)
                if any('say' in st for st in steps[n:]):   # 【間】の「・・・」も台詞の突き合わせ(verify)に入れる
                    says.append((line, '', MA_TEXT))
            continue
        if line.startswith('→'):          # 「→信頼度小ダウン」等の注記(表示しない。効果は eff_at で入れる)
            continue
        if line.startswith('>'):
            tk = TOK_LINE.match(line)
            if tk:
                tok_steps(steps, tk); continue
            sv = parse_say(line)
            if sv is None:
                continue
            say, text = sv
            if eff_at:
                for key, eff in eff_at.items():
                    if key in text:
                        steps.append({'eff': eff})
            if say.startswith('竹田'):
                conv.kyo(steps, text)
            back = conv.say_face(steps, SAY_CHARA.get(say), text)
            st = {'say': '', 'text': text, 'fx': 1} if say == FX else {'say': say, 'text': text}
            if getattr(conv, 'fast', False) and say != FX:
                st['fast'] = 1; conv.fast = False
            if (conv.pose_next or conv.pose_hold) and say != FX:
                st['pose'] = {**conv.pose_hold, **conv.pose_next}; conv.pose_next = {}
            steps.append(st)
            if back:   # その台詞の間だけの表情を元に戻す(次のタップで)
                conv.show(steps, back[0], back[1])
            says.append((line, '' if say == FX else say, text))
            continue
        # 上記以外の行(説明文)は台本ではないので無視
    return steps, says


def read(path):
    return open(path, encoding='utf-8').read().split('\n')


def block(lines, start_prefix, stop_prefixes=('# ',)):
    """start_prefix で始まる見出し行の次から、stop_prefixes のいずれかで始まる行の手前まで"""
    for i, l in enumerate(lines):
        if l.startswith(start_prefix):
            out = []
            for l2 in lines[i + 1:]:
                if any(l2.startswith(p) for p in stop_prefixes):
                    break
                out.append(l2)
            return out
    raise SystemExit('見出しが見つからない: ' + start_prefix)


def until(lines, marker):
    for i, l in enumerate(lines):
        if l.startswith(marker):
            return lines[:i]
    raise SystemExit('区切りが見つからない: ' + marker)


def after(lines, marker):
    for i, l in enumerate(lines):
        if l.startswith(marker):
            return lines[i + 1:]
    raise SystemExit('区切りが見つからない: ' + marker)


def build():
    S = read(SCRIPTS_MD)
    E = [l for f in sorted(glob.glob(os.path.join(EVENTS_DIR, '*.md'))) for l in read(f)]
    out, srcs = {}, {}

    def add(sid, title, lines, eff_at=None, pre=None, post=None, conv=None):
        steps, says = lines_to_steps(lines, conv, eff_at)
        out[sid] = {'title': title, 'steps': (pre or []) + steps + (post or [])}
        srcs[sid] = says

    sec = lambda h: block(S, h)
    # 平成レトロ遭遇・観戦・連覇宣言
    add('S-01', '遭遇「旧友」', sec('# S-01.'))
    tuck(out['S-01']['steps'], '(小声)', 1, {0: {'hero': 'suberi', 'partner': 'suberi', 'hirakata': 'warai', 'takeda': 'base'}})   # 2026-12-25 に足したモノローグ
    add('S-02', '遭遇「上京」', sec('# S-02.'))
    add('S-03', '遭遇「余裕」', sec('# S-03.'))
    add('S-04', '遭遇「善意」', sec('# S-04.'))
    tuck(out['S-04']['steps'], '頼まれてもいないのに', 1, {0: {'hero': 'suberi', 'partner': 'suberi', 'hirakata': 'warai', 'takeda': 'base'}})   # 2026-12-26 に足した枚方の返し
    add('S-05', '1年目 MIグランプリ決勝観戦', sec('# S-05.'))
    s06 = sec('# S-06.')
    add('S-06A', '2年目 連覇宣言(A)', block(s06, '## ◆パターンA', ('## ',)))
    add('S-06B', '2年目 連覇宣言(B)', block(s06, '## ◆パターンB', ('## ',)))
    add('S-06C', '2年目 連覇宣言(共通)', block(s06, '## ◆共通パート', ('## ',)))
    s07 = sec('# S-07.')
    add('S-07', '伏線「優勝祝い」', until(s07, '## 分岐1'))
    add('S-07-2', '優勝祝い(独立発表をテレビで)', block(s07, '## 分岐2', ('## ',)))
    tuck(out['S-07-2']['steps'], 2, 1, {0: {'hero': 'base'}})   # 最初の「（――次の日の夜）」(2026-12-26)。立ち絵の step に付ける
    add('S-07-3', '優勝祝い(祝勝会)', block(s07, '## 分岐3', ('## ',)))
    add('S-08', '【隠し】遭遇「好敵手」', sec('# S-08.'))
    tuck(out['S-08']['steps'], 'あれは、嫌味でした', 2, {0: {'hero': 'base', 'partner': 'shinken', 'hirakata': 'shinken', 'takeda': 'shinken'},
                                                      1: {'hero': 'shinken', 'partner': 'shinken', 'hirakata': 'shinken', 'takeda': 'shinken'}})   # 2026-12-26: S-03 のいけずを本心で言い直す
    tuck(out['S-08']['steps'], '認めさせたんでげすよ', 1, {0: {'hero': 'warai', 'partner': 'odoroki'}})   # 2026-12-26 に足した「……俺らが、や」
    add('S-09', '相棒・小倉', sec('# S-09.'), post=[{'unlock': 'neta'}])
    s09 = out['S-09']['steps']   # 2026-12-26: 割引の説明の行を消した。後ろの step の番号を動かさないように、何もしない step(label)を置く
    s09.insert(next(k for k, x in enumerate(s09) if '相棒になった' in x.get('text', '')) + 1, {'label': 'OGURA'})
    s10 = sec('# S-10.')
    add('S-10-offer', '演芸グランプリの打診', block(s10, '## ① 打診', ('## ',)))   # 本番の1か月前(2年目第23週)
    add('S-10', '演芸グランプリ(本番前)', block(s10, '## ② 本番前', ('## ',)))
    add('S-10-win', '演芸グランプリ(優勝)', block(s10, '### ▷ 優勝の場合', ('## ', '### ')),
        eff_at={'演芸グランプリ、優勝': {'money': 50000, 'pop': 10, 'abil.all': 2}})   # 2026-12-16ユーザー決定(PARAMS §11)・資金は2026-12-17
    add('S-10-lose', '演芸グランプリ(優勝を逃す)', block(s10, '### ▷ 優勝を逃した場合', ('## ', '### ')),
        eff_at={'演芸グランプリは優勝を逃した': {'abil.all': 1}})
    add('S-10-end', '演芸グランプリ(締め)', block(s10, '## ◆共通の締め', ('## ',)))
    # 解散危機
    add('S-12', '解散危機「口論」', sec('# S-12.'))
    s13 = sec('# S-13.')
    add('S-13-pre', '沈黙中の劇場出番(出番前)', block(s13, '## 出番前', ('## ',)))
    add('S-13-post', '沈黙中の劇場出番(出番後)', block(s13, '## 出番後', ('## ',)))
    s14 = sec('# S-14.')
    add('S-14', '和解「答え」(共通)', block(s14, '## 共通(5ルート)', ('## ',)))
    add('S-14-min', '和解(最低ルート)', block(s14, '## 最低ルート', ('## ',)))
    s14low = block(s14, '## 低ルート', ('## ',))
    add('S-14-low', '和解(低ルート)', s14low, post=[{'eff': {'trust': -3}}])
    add('S-14-mid', '和解(中ルート)', block(s14, '## 中ルート', ('## ',)), post=[{'eff': {'trust': 3}}])
    add('S-14-high', '和解(高・最高ルート)', block(s14, '## 高ルート・最高ルート', ('## ',)),
        eff_at={'殴り合いの末': {'trust': 10}, '一心同体': {'tok': {'name': '◎一心同体'}}})   # 高ルートは信頼度90以上なので、◯あうん(70で身につく)が必ず金に変わる
    s15 = sec('# S-15.')
    add('S-15', '平成レトロ「断ったんだって」(共通版)', block(s15, '## 共通版', ('## ',)))
    add('S-15-max', '平成レトロ(最高ルート版)', block(s15, '## 最高ルート専用版', ('## ',)))
    # 3年目決勝
    s16 = sec('# S-16.')
    a = block(s16, '## A. 楽屋', ('## ',))
    add('S-16-A-low', '決勝・楽屋(低)', block(a, '### 低ルート', ('### ',)))
    add('S-16-A-mid', '決勝・楽屋(中・高)', block(a, '### 中・高ルート', ('### ',)))
    add('S-16-A-max', '決勝・楽屋(最高)', block(a, '### 最高ルート', ('### ',)))
    b = block(s16, '## B. 平成レトロとの対面', ('## ',))
    add('S-16-B', '最終決戦前の対面', block(b, '### 好敵手(S-08)を見ていない', ('### ',)))
    add('S-16-B-rival', '最終決戦前の対面(好敵手)', block(b, '### 好敵手(S-08)を見た', ('### ',)))
    add('S-16-B2', '最終決戦の前のネタの調整', block(s16, '## B2.', ('## ',)))   # 2026-12-17
    add("S-16-B'", '最終決戦に残れなかった', block(s16, "## B'.", ('## ',)))
    c = block(s16, '## C. 最終決戦の結果', ('## ',))
    add('S-16-C-win', '最終決戦(勝った)', block(c, '### 勝った', ('### ',)))
    add('S-16-C-lose', '最終決戦(負けた)', block(c, '### 負けた', ('### ',)))
    add('S-16-D', '決勝に届かなかった', block(s16, '## D. 決勝に届かなかった', ('## ',)))
    # 美咲
    add('S-17', '12/25 美咲とのデート(1年目)', sec('# S-17.'), eff_at={'美咲と過ごして': {'hp': 20}})
    add('S-18', '12/25 美咲とのデート(2年目)', sec('# S-18.'), eff_at={'美咲と過ごして': {'hp': 20}})
    add('S-19', '美咲からの電話', sec('# S-19.'))
    add('S-27', '小倉「二本目の形」', sec('# S-27.'))   # 2026-12-17
    # S-28 ダイナミック関西(2026-12-23): ミニゲームの前・成功・失敗の3本。間のミニゲームは js/story.js の MINI
    s28 = sec('# S-28.')
    add('S-28', 'ダイナミック関西', block(s28, '## ▷ ミニゲームの前', ('## ',)))
    add('S-28-win', 'ダイナミック関西(成功)', block(s28, '## ▷ 成功', ('## ',)), {'大喜利の鬼に、名前を': {'abil.大喜利': 3, 'pop': 2}})
    add('S-28-lose', 'ダイナミック関西(失敗)', block(s28, '## ▷ 失敗', ('## ',)), {'悔しさが、次の': {'idea': 10, 'hp': -20}})
    # チュートリアルイベント(01 §5.1.2・2026-12-14確定)
    for sid, title in [('チ-01', '相方・矢田(ネタ合わせ)'), ('チ-02', '新橋さん(インプット)'), ('チ-03', '腕を磨く'),
                       ('チ-04', 'ネタ構成'), ('チ-05', '息抜き(遊び)'), ('チ-06', '家賃(バイト)'), ('チ-07', '体が資本(休む)')]:
        add(sid, title, sec('# %s.' % sid))
    # テレビ初出演チェーン(events/chain.md)
    ev = lambda h: block(E, h)
    add('TV-1', '初めてのテレビ', ev('# TV-1.'), eff_at={'初めてのテレビで': {'pop': 3}})
    tv2 = ev('# TV-2.')
    pre = until(tv2, '【プレイヤーへ:選択】')
    c1 = block(tv2, '## ◆選択1', ('## ',))
    c2 = block(tv2, '## ◆選択2', ('## ',))
    tv2c = Conv()
    st_pre, says_pre = lines_to_steps(pre, tv2c)
    st1, says1 = lines_to_steps(c1, copy.deepcopy(tv2c))
    st2, says2 = lines_to_steps(c2, copy.deepcopy(tv2c))
    out['TV-2'] = {'title': '舞い込む仕事', 'steps': st_pre + [
        {'choice': [{'label': '全部受ける', 'goto': 'ALL'}, {'label': '劇場とネタを優先する', 'goto': 'STAGE'}]},
        {'label': 'ALL'}] + st1 + [{'eff': {'flag.tvChoice': 'A'}}, {'jump': 'END'}, {'label': 'STAGE'}] + st2 +
        [{'eff': {'flag.tvChoice': 'B'}}, {'label': 'END'}]}
    srcs['TV-2'] = says_pre + says1 + says2
    add('TV-3A', '天狗', ev('# TV-3A.'), eff_at={'テレビで名前は売れたが': {'pop': 5, 'money': 10000, 'trust': -3, 'idea': -3}})
    add('TV-3B', '潰れる', ev('# TV-3B.'), eff_at={'テレビの話は途切れたが': {'abil.random': 2}})
    # 審査員に教わるチェーン(2026-12-24)
    add('多-1', '割り箸', ev('# 多-1.'), eff_at={'妙なひとことが': {'idea': 10}})
    add('多-2', '割り箸の答え', ev('# 多-2.'), eff_at={'少しやわらかくなった': {'idea': 10}})
    add('多-3', '意味のないもの', ev('# 多-3.'))
    add('朝-1', '弟子はとらない', ev('# 朝-1.'), eff_at={'火がついた': {'abil.トーク': 1}})
    add('朝-2', 'となり', ev('# 朝-2.'), eff_at={'眠れなかった': {'hp': -10}})
    add('朝-3', 'ただの雑談', ev('# 朝-3.'))
    add('北-1', 'コントの極意', ev('# 北-1.'), eff_at={'元気が出た': {'hp': 10}})
    add('北-2', 'すり足', ev('# 北-2.'), eff_at={'一日が終わった': {'abil.演技': 1, 'hp': -10}})
    add('北-3', '思てたんと違う', ev('# 北-3.'))
    # 3話目: コンボの名前がもう開いていれば、代わりに発想力+50(2026-12-31ユーザー決定)
    for sid, combo in (('多-3', '奇想天外'), ('朝-3', '本格しゃべくり'), ('北-3', '演技派コント')):
        known_combo(out[sid]['steps'], combo, {'comboLeft': combo}, 50)
    add('小-01', '半拍の間', ev('# 小-01.'), eff_at={'間の取り方': {'abil.トーク': 2}})
    add('小-02', '理屈の沼', ev('# 小-02.'), eff_at={'ボケが鈍った': {'abil.ボケ': -2}})
    add('小-03', '新喜劇の稽古場', ev('# 小-03.'), eff_at={'演技の勘': {'abil.演技': 2}})
    add('小-04', '朝までネタ会議', ev('# 小-04.'), eff_at={'発想が枯れた': {'abil.大喜利': -2}})
    build_events(out, srcs, S, E)   # 2026-12-13: 全イベント・S-20・S-21・スランプ(PARAMS §12〜§14)
    return out, srcs


# =====================================================================
# 2026-12-13 次の実機テスト版: イベント台本(events/*.md)・S-20・S-21・スランプ(SCRIPTS ス-01〜03)
# 効果の数値は PARAMS §13 の換算表と割り当て(各台本の「数値」行と同じ)。台詞は一字一句そのまま。
# 分岐の語彙: choice(選択肢・cond付き可)/ roll(重み付きの乱数)/ when(条件で分岐)。ARCHITECTURE §4.1
# =====================================================================
def _sys_key(lines, idx):
    """idx番目のシステム表示の本文(eff_at のキーに使う)"""
    n = 0
    for l in lines:
        if l.startswith('> システム表示'):
            if n == idx:
                sv = parse_say(l)
                return sv[1]
            n += 1
    raise SystemExit('システム表示が見つからない: %d' % idx)


def _seg(lines, effs=None, conv=None):
    """lines を steps にする。effs={システム表示の番号: eff}"""
    eff_at = {_sys_key(lines, i): e for i, e in (effs or {}).items()}
    return lines_to_steps(lines, conv, eff_at)


def _between(lines, a, b=None):
    """a で始まる行の次から、b で始まる行の手前まで(b=None なら最後まで)"""
    out, on = [], False
    for l in lines:
        if on and b is not None and l.startswith(b):
            break
        if on:
            out.append(l)
        if not on and l.startswith(a):
            on = True
    if not on:
        raise SystemExit('区切りが見つからない: ' + a)
    return out


def sync_hand(data, md, sid):
    """S-00・S-11 は場面の step を手で組んである(この変換では作らない)。台詞の文と選択肢の文だけ SCRIPTS.md から写す。話す人や行の数が違えば止める"""
    i = md.index('# %s. ' % sid); lines, labels = [], []
    for l in md[i:md.index('\n---', i)].split('\n'):
        c = re.match(r'^>[ 　]*\d\.(「.*」)\s*$', l)   # 選択肢「> 　1.「…」」
        if c:
            labels.append(c.group(1))
        m = re.match(r'^> ([^:>▼]+?): (.*)$', l)
        if l.startswith('【間】'):
            lines.append(('', MA_TEXT))
        elif m:
            who = '' if m.group(1).startswith('モノローグ') or m.group(1) in ('演出文字', 'システム表示') else m.group(1).replace('主人公', '{player}')
            lines.append((who, m.group(2).strip('*').replace('〇〇', '{player}')))
    says = [y for x in data[sid]['steps'] for y in [x] + x.get('then', []) if 'say' in y]
    if [x['say'] for x in says] != [w for w, _ in lines]:
        raise SystemExit(sid + ': 台本とゲーム側のデータで、行の並びか話す人が違う')
    for x, (_, t) in zip(says, lines):
        x['text'] = t
    opts = [o for x in data[sid]['steps'] for o in x.get('choice', [])]
    if len(opts) != len(labels):
        raise SystemExit(sid + ': 台本とゲーム側のデータで、選択肢の数が違う')
    for o, t in zip(opts, labels):
        o['label'] = t


def tuck(steps, frag, n, faces=None):
    """frag を含む step(数字なら、その番号の step)の後ろの n 行を、その step の then に移す(あとから足した台詞で step の番号を動かさない=ARCHITECTURE §4.1)。
    faces={移した行の中の番号: 表情}(表情・ポーズ決めページには出ない行なので、ここで決める)"""
    i = frag if isinstance(frag, int) else next(k for k, x in enumerate(steps) if frag in x.get('text', x.get('label', '')))
    mv = steps[i + 1:i + 1 + n]
    assert len(mv) == n and all('say' in x and 'then' not in x for x in mv), (frag, mv)
    for k, f in (faces or {}).items():
        mv[k]['faces'] = f
    steps[i]['then'] = mv
    del steps[i + 1:i + 1 + n]


def build_events(out, srcs, S, E):
    ev = lambda eid: block(E, '# %s. ' % eid)
    title_of = {}
    for l in E:
        m = re.match(r'^# (\S+?)\. (.*)$', l)
        if m:
            title_of[m.group(1)] = m.group(2)

    # 1本の台本の区切り(選択肢の後の分岐)は、最初の区切り(選択肢の前)を読み終えた時点の顔ぶれから読む
    # =分岐の中でも誰が立っているか分かる(場所が変わっても消さない)。兄弟の分岐どうしは影響し合わない
    seg_conv = [None]

    def put(sid, steps, says, title=None):
        out[sid] = {'title': title or title_of.get(sid, sid), 'steps': steps}
        srcs[sid] = says
        seg_conv[0] = None   # 次の台本は新しく

    def linear(sid, effs=None):
        st, sa = _seg(ev(sid), effs)
        put(sid, st, sa)

    # ---- 一本道のイベント(効果はn番目のシステム表示の直前) ----
    # 資金の額は2026-12-17に家賃に合わせてイベントごとに見直し(PARAMS §13「イベントの資金の額」。換算表は据え置き)
    LINEAR = {
        # 劇場イベント
        '28': {1: {'stage.temp': 25, 'stage.pop': 50}}, '劇-01': {0: {'money': -2000}}, '劇-03': {0: {'trust': 2, 'hp': -10}},
        '03': {0: {'pop': 1, 'hp': 10}}, '05': {0: {'abil.random': 1}, 1: {'money': -5000}}, '17': {0: {'pop': -1}},
        '18': {0: {'parts.max9': 1}}, '24': {0: {'hp': 10}}, '25': {0: {'parts.lose': 1}},
        '劇-02': {0: {'trust': 1}}, '劇-04': {0: {'idea': 10}},
        '劇-06': {},   # 新橋がコンボを教える(2026-12-24)。{コンボ} は実行時に入る(js/story.js の comboTeach)
        'コ-01': {}, 'コ-02': {},   # コンボ発見(2026-12-24)。抽選には入れない(js/story.js の comboFind が出す)。{コンボ} などは実行時に入る
        # ランダムイベント
        '日-02': {0: {'idea': 10}}, '日-03': {0: {'trust': 1, 'hp': 10}}, '日-05': {1: {'trust': 2, 'hp': 10}},
        'N-05': {0: {'hp': 10, 'money': 5000}}, 'N-06': {0: {'idea': 10}}, 'N-38': {0: {'hp': 20}},
        '06': {0: {'hp': -20}}, '20': {0: {'hp': 10, 'abil.random': 1}, 1: {'idea': -10}},
        '21': {0: {'hp': -40, 'mark.sick': 1}}, '30': {0: {'idea': 20, 'hp': 20}},
        '26': {0: {'money': 5000}, 1: {'idea': -10, 'hp': -20}},
        # 何度も起きるランダムイベントの追加分(2026-12-14確定。日-08・日-18は選択制で下に別書き)
        '日-06': {0: {'idea': 10}}, '日-07': {0: {'abil.ツッコミ': 1}}, '日-11': {0: {'abil.トーク': 1}},
        '日-12': {0: {'hp': 10}}, '日-13': {0: {'hp': 10, 'trust': 1}}, '日-14': {0: {'pop': 1, 'hp': -10}},
        '日-15': {0: {'idea': 10}}, '日-16': {0: {'money': -2000, 'hp': -10}}, '日-17': {0: {'abil.random': 1, 'hp': -10}},
        '日-19': {0: {'money': 5000, 'hp': -10}}, '日-20': {0: {'trust': 1, 'hp': -10}},
        '日-21': {0: {'hp': 10}}, '日-22': {0: {'abil.ツッコミ': 1}}, '日-23': {0: {'idea': 10}}, '日-24': {0: {'abil.大喜利': 1}},
        '日-25': {0: {'hp': 10}}, '日-26': {0: {'idea': 10}},
        '日-27': {0: {'pop': 1}}, '日-29': {0: {'pop': 2}}, '日-30': {0: {'pop': -1}},   # 2026-12-17確定(日-28・日-31は欠番)
        '日-32': {0: {'abil.大喜利': 1}}, '日-34': {0: {'trust': 1}}, '日-35': {0: {'hp': 10}}, '日-36': {0: {'abil.ボケ': 1}},   # 2026-12-21確定(日-33・日-37は選択制で下に別書き)
        '日-38': {0: {'hp': 10}}, '日-41': {0: {'abil.演技': 1}},   # 2026-12-21確定(日-40・日-42は選択制で下に別書き。日-39は欠番)
        # コマンド派生
        'B-01': {0: {'idea': 10}}, 'B-02': {0: {'money': 3000, 'hp': -20}},
        '稽-01': {0: {'idea': 10, 'trust': 1}}, '稽-02': {0: {'trust': 1, 'idea': 10}}, 'N-22': {0: {'idea': 10, 'trust': 1}},
        '29': {0: {'abil.random': 2, 'trust': 2}}, '休-01': {0: {'hp': 40}}, 'N-19': {0: {'hp': 40}},
        '休-02': {0: {'hp': 10}}, '休-03': {0: {'idea': 10}}, '入-01': {0: {'abil.演技': 1}},   # 2026-12-22確定(稽-03は選択制で下に別書き)
        '入-02': {0: {'idea': 10}}, '入-03': {0: {'abil.ボケ': 1}}, '入-04': {0: {'hp': 10}},   # 2026-12-22確定
        '入-05': {0: {'idea': 10}}, '入-06': {0: {'idea': 10}}, '入-07': {0: {'hp': 10}},
        '入-08': {0: {'hp': -10}}, '入-09': {0: {'idea': 10}}, '入-10': {0: {'idea': 10}},   # 2026-12-30確定(能力はつけない)
        '日-56': {0: {'idea': 10}}, '日-57': {0: {'idea': 10}}, '日-58': {0: {'idea': 10}}, '日-59': {0: {'idea': 10}},
        '日-61': {0: {'hp': -10}}, '日-62': {0: {'hp': 10}}, '日-64': {0: {'hp': -10}}, '日-65': {0: {'idea': 10}},   # 2026-12-30確定
        '日-68': {0: {'hp': 10}}, '日-70': {0: {'idea': 10}}, '日-71': {0: {'hp': 10}}, '日-72': {0: {'idea': 10}},   # 2026-12-30確定(日-66・日-69は選択制で下に別書き)
        '日-73': {0: {'hp': 10}}, '日-76': {0: {'hp': 10}}, '日-77': {0: {'idea': 10}},   # 2026-12-30確定(日-74・日-79は選択制で下に別書き)
        '日-82': {0: {'idea': -10, 'hp': -10}}, '日-83': {0: {'hp': 10}}, '日-85': {0: {'idea': 10, 'hp': -10}}, '日-86': {0: {'idea': 10}},   # 2026-12-30確定(日-81・日-84は選択制で下に別書き)
        '日-87': {0: {'idea': 10}}, '日-89': {0: {'idea': 10, 'hp': -10}}, '日-92': {0: {'idea': 10, 'hp': -10}}, '日-97': {0: {'hp': 10}},
        '日-99': {0: {'idea': 10, 'hp': -10}}, '日-102': {0: {'idea': -10}}, '日-104': {0: {'idea': 10}}, '日-106': {0: {'idea': 10}}, '日-107': {0: {'hp': 10}}, '日-111': {0: {'trust': -1}},   # 2026-12-31確定(日-111は2027-01-01。日-91・日-94・日-98・日-109は選択制で下に別書き)
        '09': {0: {'pop': 1, 'hp': 10}}, '14': {0: {'idea': 20}},
        '遊-01': {0: {'idea': 10}}, '遊-02': {0: {'idea': 10}}, '遊-03': {0: {'abil.トーク': 1}}, '遊-04': {0: {'idea': 10}},
        '遊-06': {0: {'hp': 10}}, '遊-07': {0: {'trust': 1}}, '遊-08': {0: {'abil.大喜利': 1}}, '遊-09': {0: {'hp': 10}},
        '遊-10': {0: {'abil.演技': 1}}, '遊-11': {0: {'abil.ボケ': 1}}, '遊-12': {0: {'abil.ツッコミ': 1}},
        '補': {0: {'abil.トーク': 1}},   # 師匠の背中(2026-12-25)。特殊能力は台本の「身についたとき」の行(tok_steps)
        # チェーン(最終話の見返り=金の特殊能力)
        '倉-1': {0: {'idea': 10}}, '倉-2': {0: {'abil.演技': 1}}, '倉-3': {0: {'hp': -10}, 1: {'parts.gain': 1}}, '倉-4': {},
        '橋-1': {0: {'hp': -10}}, '橋-2': {0: {'abil.ツッコミ': 1}}, '橋-3': {0: {'idea': -10}}, '橋-4': {},
        '鵠-1': {0: {'hp': -10}}, '鵠-2': {0: {'abil.トーク': 1}}, '鵠-3': {}, '島-1': {0: {'idea': 10}}, '島-2': {0: {'abil.ボケ': 1}}, '島-3': {},
        '綿-1': {0: {'idea': 10}}, '綿-2': {0: {'abil.トーク': 1}}, '綿-3': {}, '梅-1': {0: {'hp': -10}}, '梅-2': {0: {'idea': 10}}, '梅-3': {},
    }
    for sid, effs in LINEAR.items():
        linear(sid, effs)

    known_combo(out['劇-06']['steps'], '{コンボ}', {'noVar': '知っているコンボ'}, 30)   # 新橋の型(2026-12-31ユーザー決定)。目印は js/story.js の comboTeach

    def seq(*parts):
        """parts: ('steps', steps, says) か ('raw', [step...])。steps と says を順につなぐ"""
        st, sa = [], []
        for p in parts:
            if p[0] == 'raw':
                st += p[1]
            else:
                st += p[1]; sa += p[2]
        return st, sa

    def S_(lines, effs=None):
        first = seg_conv[0] is None
        conv = Conv() if first else copy.deepcopy(seg_conv[0])
        st, sa = _seg(lines, effs, conv)
        if first:
            seg_conv[0] = conv
        return ('steps', st, sa)

    R = lambda *x: ('raw', list(x))

    # 02 放送作家の説教
    put('02', *seq(S_(ev('02'), {0: {'abil.random': 2}, 1: {'idea': -10, 'hp': -10}})))
    # 04 酔っ払い客(5%でパーツ)
    b = ev('04'); main = until(b, '## ◆低確率'); bonus = block(b, '## ◆低確率', ('## ',))
    put('04', *seq(S_(main, {0: {'hp': -20, 'idea': -10}}), R({'roll': [{'w': 5, 'goto': 'BONUS'}, {'w': 95, 'goto': 'END'}]}, {'label': 'BONUS'}),
                   S_(bonus, {0: {'parts.gain': 1}}), R({'label': 'END'})))
    # 07 マネージャーとの面談(人気50以上で出演料×1.3を重ねる/10%でひな壇)
    b = ev('07'); main = block(b, '## ◆通常パターン', ('## ',)); bonus = block(b, '## ◆低確率', ('## ',))
    pre = until(main, '＜人気が高い場合＞'); hi = _between(main, '＜人気が高い場合＞', '＜人気が低い場合＞')
    lo = _between(main, '＜人気が低い場合＞', '【共通】'); com = _between(main, '【共通】')
    com_say = [l for l in com if not l.startswith('> システム表示')]
    sys_hi = [l for l in com if l.startswith('> システム表示(人気高)')]
    sys_lo = [l for l in com if l.startswith('> システム表示(人気低)')]
    put('07', *seq(S_(pre), R({'when': {'minPop': 50}, 'goto': 'HI'}), S_(lo), R({'jump': 'COM'}, {'label': 'HI'}), S_(hi),
                   R({'label': 'COM'}), S_(com_say), R({'when': {'minPop': 50}, 'goto': 'UP'}), S_(sys_lo),
                   R({'jump': 'NEXT'}, {'label': 'UP'}, {'eff': {'payMult': 1.3}}), S_(sys_hi),
                   R({'label': 'NEXT'}, {'roll': [{'w': 1, 'goto': 'HINA'}, {'w': 9, 'goto': 'END'}]}, {'label': 'HINA'}),
                   S_(bonus, {0: {'money': 5000, 'idea': 20, 'abil.random': 2}}), R({'label': 'END'})))
    # 10 儲け話(選択→1:3:6)
    b = ev('10'); pre = until(b, '【プレイヤーへ:選択】'); no = block(b, '## ◆選択2', ('## ',))
    yes = block(b, '## ◆選択1', ('## ',)); ypre = until(yes, '### ▷ 大当たり')
    big = block(yes, '### ▷ 大当たり', ('### ', '## ')); small = block(yes, '### ▷ 当たり', ('### ', '## ')); miss = block(yes, '### ▷ 外れ', ('### ', '## '))
    put('10', *seq(S_(pre), R({'choice': [{'label': '乗ってみる', 'goto': 'YES'}, {'label': 'やめておく', 'goto': 'NO'}]}, {'label': 'YES'}),
                   S_(ypre), R({'roll': [{'w': 1, 'goto': 'BIG'}, {'w': 3, 'goto': 'SMALL'}, {'w': 6, 'goto': 'MISS'}]}, {'label': 'BIG'}),
                   S_(big, {0: {'money': 20000}}), R({'jump': 'END'}, {'label': 'SMALL'}), S_(small, {0: {'money': 10000}}),   # 2026-12-14変更
                   R({'jump': 'END'}, {'label': 'MISS'}), S_(miss, {0: {'money': -5000}}), R({'jump': 'END'}, {'label': 'NO'}),
                   S_(no), R({'label': 'END'})))
    # 11 オーディション(選択→合格3:不合格7)
    b = ev('11'); pre = until(b, '【プレイヤーへ:選択】'); no = block(b, '## ◆選択2', ('## ',))
    yes = block(b, '## ◆選択1', ('## ',)); ypre = until(yes, '### ▷ 合格')
    ok = block(yes, '### ▷ 合格', ('### ', '## ')); ng = block(yes, '### ▷ 不合格', ('### ', '## '))
    put('11', *seq(S_(pre), R({'choice': [{'label': '受けてみる', 'goto': 'YES'}, {'label': '今は劇場に専念する', 'goto': 'NO'}]}, {'label': 'YES'}),
                   S_(ypre), R({'roll': [{'w': 3, 'goto': 'OK'}, {'w': 7, 'goto': 'NG'}]}, {'label': 'OK'}),
                   S_(ok, {0: {'abil.random': 2}}), R({'jump': 'END'}, {'label': 'NG'}), S_(ng, {0: {'idea': -20}}),
                   R({'jump': 'END'}, {'label': 'NO'}), S_(no, {0: {'hp': 10}}), R({'label': 'END'})))
    # 2026-12-25 に足した行(受けてから結果までの間)。表情は Claude の案
    tuck(out['11']['steps'], 'やったるか', 3, {0: {'hero': 'shinken', 'partner': 'shinken'}, 2: {'hero': 'suberi', 'partner': 'suberi'}})
    tuck(out['11']['steps'], 'OK', 1, {0: {'hero': 'odoroki', 'partner': 'odoroki'}})
    # 12 島本さんの番組(2026-12-24): ミニゲーム(ひな壇ガヤ)の前3本(初めて・2回目から・練習のあと)と、収録のあと3本。
    # はい・いいえは3本とも同じ。答えは flag.gayaRen(1=練習)に残し、行き先と報酬(ウケた回数しだい)は js/story.js の MINI が決める
    b = ev('12'); sec12 = lambda h: block(b, '## ▷ ' + h, ('## ',))
    yn = sec12('はい・いいえ'); yes = _between(yn, '**はい**', '**いいえ**'); no = _between(yn, '**いいえ**')
    for sid, h, t in (('12', '初めて起きたとき', None), ('12-2', '2回目から', '島本さんの番組(2回目から)'), ('12-ren', '練習が終わったとき', '島本さんの番組(練習のあと)')):
        st, sa = seq(S_(until(sec12(h), '【選択肢】')), R({'choice': [{'label': 'はい', 'goto': 'YES'}, {'label': 'いいえ', 'goto': 'NO'}]}, {'label': 'YES'}, {'eff': {'flag.gayaRen': 1}}),
                     S_(yes), R({'jump': 'END'}, {'label': 'NO'}, {'eff': {'flag.gayaRen': 0}}), S_(no), R({'label': 'END'}))
        put(sid, st, sa, *([t] if t else []))
    for sid, h in (('12-win', 'ウケ6〜10回'), ('12-mid', 'ウケ1〜5回'), ('12-lose', 'ウケ0回')):
        st, sa = _seg(sec12('収録のあと・' + h)); put(sid, st, sa, '島本さんの番組(%s)' % h)
    # 13 ネタ帳紛失(見つかる3:見つからない7)
    b = ev('13'); pre = until(b, '## ◆見つかる'); f = block(b, '## ◆見つかる', ('## ',)); l = block(b, '## ◆見つからない', ('## ',))
    put('13', *seq(S_(pre), R({'roll': [{'w': 3, 'goto': 'FOUND'}, {'w': 7, 'goto': 'LOST'}]}, {'label': 'FOUND'}), S_(f),
                   R({'jump': 'END'}, {'label': 'LOST'}), S_(l, {0: {'parts.lose': 1}}), R({'label': 'END'})))
    # 15 後輩コンビの台頭(マイナス7:プラス3)
    b = ev('15'); pre = until(b, '## ◆マイナス'); mi = block(b, '## ◆マイナス', ('## ',)); pl = block(b, '## ◆プラス', ('## ',))
    put('15', *seq(S_(pre), R({'roll': [{'w': 7, 'goto': 'MINUS'}, {'w': 3, 'goto': 'PLUS'}]}, {'label': 'MINUS'}), S_(mi, {0: {'idea': -40}}),
                   R({'jump': 'END'}, {'label': 'PLUS'}), S_(pl, {0: {'idea': 20}}), R({'label': 'END'})))
    # 19 SNSプチ炎上(選択3つ・ネタにするは成功50%)
    b = ev('19'); pre = until(b, '【プレイヤーへ:選択】')
    c1 = block(b, '## ◆選択1', ('## ',)); c2 = block(b, '## ◆選択2', ('## ',)); c3 = block(b, '## ◆選択3', ('## ',))
    c2pre = until(c2, '### ▷ 成功'); suc = block(c2, '### ▷ 成功', ('### ', '## ')); fail = block(c2, '### ▷ 失敗', ('### ', '## '))
    put('19', *seq(S_(pre), R({'choice': [{'label': 'すぐに謝罪する', 'goto': 'C1'}, {'label': 'ネタにして笑いに変える', 'goto': 'C2'},
                                          {'label': '気にせず放っておく', 'goto': 'C3'}]}, {'label': 'C1'}),
                   S_(c1, {0: {'pop': -1}}), R({'jump': 'END'}, {'label': 'C2'}), S_(c2pre),
                   R({'roll': [{'w': 1, 'goto': 'SUC'}, {'w': 1, 'goto': 'FAIL'}]}, {'label': 'SUC'}), S_(suc, {0: {'pop': 2, 'abil.random': 2}}),
                   R({'jump': 'END'}, {'label': 'FAIL'}), S_(fail, {0: {'pop': -2}}), R({'jump': 'END'}, {'label': 'C3'}),
                   S_(c3, {0: {'pop': -2}}), R({'label': 'END'})))
    # B-03 「テレビ、出てへんの?」(凹む/励まし 50:50)
    b = ev('B-03'); pre = until(b, '## ◆A'); a = block(b, '## ◆A', ('## ',)); c = block(b, '## ◆B', ('## ',))
    put('B-03', *seq(S_(pre), R({'roll': [{'w': 1, 'goto': 'A'}, {'w': 1, 'goto': 'B'}]}, {'label': 'A'}), S_(a, {0: {'idea': -10}}),
                     R({'jump': 'END'}, {'label': 'B'}), S_(c, {0: {'hp': 10}}), R({'label': 'END'})))
    # 日-04 相方の新ギャグ(選択)
    b = ev('日-04'); pre = until(b, '【選択肢】')
    a = _between(b, '**「……ええやん」を選んだ場合**', '**「スベっとる」を選んだ場合**'); c = _between(b, '**「スベっとる」を選んだ場合**')
    put('日-04', *seq(S_(pre), R({'choice': [{'label': '「……ええやん」', 'goto': 'A'}, {'label': '「スベっとる」', 'goto': 'B'}]}, {'label': 'A'}),
                      S_(a, {0: {'trust': 1}}), R({'jump': 'END'}, {'label': 'B'}), S_(c, {0: {'idea': 10}}), R({'label': 'END'})))
    # 日-08 後輩の相談(選択)
    b = ev('日-08'); pre = until(b, '【選択肢】')
    a = _between(b, '**「今日は俺が出したる」を選んだ場合**', '**「割り勘な」を選んだ場合**'); c = _between(b, '**「割り勘な」を選んだ場合**')
    put('日-08', *seq(S_(pre), R({'choice': [{'label': '「今日は俺が出したる」', 'goto': 'A'}, {'label': '「割り勘な」', 'goto': 'B'}]}, {'label': 'A'}),
                      S_(a, {0: {'money': -3000, 'pop': 1}}), R({'jump': 'END'}, {'label': 'B'}), S_(c, {0: {'hp': 10}}), R({'label': 'END'})))
    # 日-18 廊下の無茶ぶり(選択→やるは成功5:失敗5)
    b = ev('日-18'); pre = until(b, '【選択肢】')
    suc = _between(b, '**やる→成功**', '**やる→失敗**'); fail = _between(b, '**やる→失敗**', '**逃げる**'); run = _between(b, '**逃げる**')
    put('日-18', *seq(S_(pre), R({'choice': [{'label': 'やる', 'goto': 'YES'}, {'label': '逃げる', 'goto': 'NO'}]}, {'label': 'YES'},
                                {'roll': [{'w': 1, 'goto': 'SUC'}, {'w': 1, 'goto': 'FAIL'}]}, {'label': 'SUC'}),
                      S_(suc, {0: {'abil.大喜利': 1}}), R({'jump': 'END'}, {'label': 'FAIL'}), S_(fail, {0: {'hp': -10}}),
                      R({'jump': 'END'}, {'label': 'NO'}), S_(run), R({'label': 'END'})))
    # 日-33 新橋の頭(選択→思いきりは成功5:失敗5・2026-12-21確定)
    b = ev('日-33'); pre = until(b, '【選択肢】')
    suc = _between(b, '**思いきり→成功**', '**思いきり→失敗**'); fail = _between(b, '**思いきり→失敗**', '**軽め**'); soft = _between(b, '**軽め**')
    put('日-33', *seq(S_(pre), R({'choice': [{'label': '思いきりはたく', 'goto': 'YES'}, {'label': '軽めにはたく', 'goto': 'NO'}]}, {'label': 'YES'},
                                {'roll': [{'w': 1, 'goto': 'SUC'}, {'w': 1, 'goto': 'FAIL'}]}, {'label': 'SUC'}),
                      S_(suc, {0: {'abil.ツッコミ': 1}}), R({'jump': 'END'}, {'label': 'FAIL'}), S_(fail, {0: {'hp': -10}}),
                      R({'jump': 'END'}, {'label': 'NO'}), S_(soft), R({'label': 'END'})))
    # 日-37 財布がない(選択→店長と話すは成功5:失敗5・2026-12-21確定)
    b = ev('日-37'); pre = until(b, '【選択肢】')
    pay = _between(b, '**おごったる**', '**店長と話してこい→成功**')
    suc = _between(b, '**店長と話してこい→成功**', '**店長と話してこい→失敗**'); fail = _between(b, '**店長と話してこい→失敗**')
    put('日-37', *seq(S_(pre), R({'choice': [{'label': 'おごったる', 'goto': 'PAY'}, {'label': '店長と話してこい', 'goto': 'TALK'}]}, {'label': 'PAY'}),
                      S_(pay, {0: {'money': -3000, 'trust': 1}}), R({'jump': 'END'}, {'label': 'TALK'},
                      {'roll': [{'w': 1, 'goto': 'SUC'}, {'w': 1, 'goto': 'FAIL'}]}, {'label': 'SUC'}),
                      S_(suc, {0: {'hp': 10}}), R({'jump': 'END'}, {'label': 'FAIL'}), S_(fail, {0: {'hp': -10}}), R({'label': 'END'})))
    def two(sid, a, c):
        """【選択肢】が2択で、どちらも一本道で終わるイベント。a・c=(選択肢の文字, 効果)。分岐の見出しは「**選択肢の文字**」"""
        b = ev(sid)
        labels = [l[2:].strip() for l in b if l.startswith('- ')]
        if labels != [a[0], c[0]]:
            raise SystemExit('%s の選択肢が台本と違う: %s' % (sid, labels))
        put(sid, *seq(S_(until(b, '【選択肢】')), R({'choice': [{'label': a[0], 'goto': 'A'}, {'label': c[0], 'goto': 'B'}]}, {'label': 'A'}),
                      S_(_between(b, '**%s**' % a[0], '**%s**' % c[0]), a[1]), R({'jump': 'END'}, {'label': 'B'}),
                      S_(_between(b, '**%s**' % c[0]), c[1]), R({'label': 'END'})))
    # 2026-12-21・22確定の選択制
    two('日-40', ('頼んでみる', {0: {'hp': 10}}), ('「自分で頼め」', {0: {'idea': 10}}))   # 頼んでみる=電話から劇場の楽屋へ(分割を閉じるのは add_phone)
    two('日-42', ('ありがたく使わせてもらう', {0: {'money': 3000}}), ('「お前が持っとけ」', {0: {'trust': 1}}))
    two('稽-03', ('パーを出す', {0: {'idea': 10}}), ('チョキを出す', {0: {'trust': 1}}))
    two('日-66', ('「行きます」', {0: {'hp': 10}}), ('「明日は、ちょっと……」', {0: {'hp': -10}}))   # 2026-12-30確定
    two('日-69', ('ごちそうになる', {0: {'hp': 10}}), ('「祝いは先輩が出すもんや」', {0: {'idea': 10}}))
    two('日-74', ('「俺が押します」', {0: {'hp': 10}}), ('「もう、置いて帰りましょう」', {0: {'hp': -10}}))
    two('日-79', ('「先に謝る」', {0: {'hp': 10}}), ('「何もなかった顔をする」', {0: {'idea': 10}}))
    two('日-81', ('「名前を『くん』付けで呼んでください」', {0: {'hp': 10}}), ('「もう、そのままで行きましょう」', {0: {'idea': 10}}))
    two('日-84', ('全力で笑かす', {0: {'hp': 10}}), ('静かに話す', {0: {'idea': 10, 'hp': -10}}))
    two('日-91', ('「……すまん」', {0: {'hp': -10}}), ('「夢の俺に言うてくれ」', {0: {'idea': -10}}))
    two('日-98', ('「三万円!」', {0: {'hp': 10}}), ('「……五百円?」', {0: {'idea': 10, 'hp': -10}}))
    two('日-94', ('急いで履き替える', {0: {'idea': 10, 'hp': -10}}), ('「このまま行くぞ」', {0: {'hp': -10}}))
    two('日-109', ('心を鬼にして止める', {0: {'idea': 10, 'hp': -10}}), ('見なかったことにする', {0: {'hp': 10}}))
    # 日-51〜55 特殊能力のイベント(2026-12-25確定)。成功5:失敗5
    for sid, suc, fail in (('日-51', {'abil.トーク': 1}, {'hp': -10}), ('日-52', {'abil.演技': 1}, {'hp': -10}),
                           ('日-53', {'abil.トーク': 1}, {'hp': -10}), ('日-54', None, None), ('日-55', None, None)):
        b = ev(sid)
        put(sid, *seq(S_(until(b, '◆成功')), R({'roll': [{'w': 1, 'goto': 'SUC'}, {'w': 1, 'goto': 'FAIL'}]}, {'label': 'SUC'}),
                      S_(_between(b, '◆成功', '◆失敗'), suc and {0: suc}), R({'jump': 'END'}, {'label': 'FAIL'}),
                      S_(_between(b, '◆失敗'), fail and {0: fail}), R({'label': 'END'})))
    # 日-47 小倉と大喜利(2026-12-23): ミニゲームの前・成功・失敗の3本。間のミニゲームは js/story.js の MINI
    b = ev('日-47')
    st, sa = _seg(until(b, '**成功**')); put('日-47', st, sa)
    st, sa = _seg(_between(b, '**成功**', '**失敗**'), {0: {'abil.大喜利': 1}}); put('日-47-win', st, sa, '小倉と大喜利(成功)')
    st, sa = _seg(_between(b, '**失敗**'), {0: {'hp': -20}}); put('日-47-lose', st, sa, '小倉と大喜利(失敗)')
    # N-30 実家の店が経営難(選択)
    b = ev('N-30'); pre = until(b, '【プレイヤーへ:選択】'); a = block(b, '## ◆選択1', ('## ',)); c = block(b, '## ◆選択2', ('## ',))
    put('N-30', *seq(S_(pre), R({'choice': [{'label': 'なけなしの仕送りをする', 'goto': 'A'}, {'label': '「今は送れへん」と心の中で詫びる', 'goto': 'B'}]},
                                {'label': 'A'}), S_(a, {0: {'money': -10000}}), R({'jump': 'END'}, {'label': 'B'}), S_(c, {0: {'hp': -10}}), R({'label': 'END'})))
    # 劇-05 新橋のダメ出し(3パターン等確率。共通の締めは各パターンに付ける)
    b = ev('劇-05'); pre = until(b, '**パターン1')
    p1 = _between(b, '**パターン1', '**パターン2'); p2 = _between(b, '**パターン2', '**パターン3'); p3 = _between(b, '**パターン3', '**共通の締め**')
    com = _between(b, '**共通の締め**'); com_say = [l for l in com if not l.startswith('> システム表示')]
    sysl = {i: [l for l in com if l.startswith('> システム表示(パターン%d' % i)] for i in (1, 2, 3)}
    effp = {1: {'abil.トーク': 1}, 2: {'abil.ボケ': 1}, 3: {'abil.大喜利': 1}}
    parts = [S_(pre), R({'roll': [{'w': 1, 'goto': 'P1'}, {'w': 1, 'goto': 'P2'}, {'w': 1, 'goto': 'P3'}]})]
    for i, pl in ((1, p1), (2, p2), (3, p3)):
        parts += [R({'label': 'P%d' % i}), S_(pl), S_(com_say), S_(sysl[i], {0: effp[i]}), R({'jump': 'END'})]
    parts += [R({'label': 'END'})]
    put('劇-05', *seq(*parts))
    # 01 先輩芸人のアドバイス(A=特殊能力3:B=発想力7。締めは共通)
    b = ev('01'); pre = until(b, '**パターンA**')
    put('01', *seq(S_(pre), R({'roll': [{'w': 3, 'goto': 'A'}, {'w': 7, 'goto': 'B'}]}, {'label': 'A'}), S_(_between(b, '**パターンA**', '**パターンB**')),
                   R({'jump': 'COM'}, {'label': 'B'}), S_(_between(b, '**パターンB**', '**共通の締め**'), {0: {'idea': 40}}), R({'label': 'COM'}), S_(_between(b, '**共通の締め**'))))
    # 遊-05 商店街の福引き(当たり3:外れ7)
    b = ev('遊-05'); pre = until(b, '**当たり**'); hit = _between(b, '**当たり**', '**外れ**'); miss = _between(b, '**外れ**')
    put('遊-05', *seq(S_(pre), R({'roll': [{'w': 3, 'goto': 'HIT'}, {'w': 7, 'goto': 'MISS'}]}, {'label': 'HIT'}), S_(hit, {0: {'money': 2000}}),
                      R({'jump': 'END'}, {'label': 'MISS'}), S_(miss), R({'label': 'END'})))

    # ---- 固定シナリオ S-20・S-21、スランプ ス-01〜03(SCRIPTS.md) ----
    sec = lambda h: block(S, h)
    st, sa = _seg(sec('# S-20.')); put('S-20', st, sa, '新橋「落ちたやつにしか」')
    b = sec('# S-21.'); pre = until(b, '【選択肢】')
    a1 = _between(b, '**吊るしのスーツ**', '**セミオーダー**'); a2 = _between(b, '**セミオーダー**', '**最高級オーダー**')
    a3 = _between(b, '**最高級オーダー**', '**今のスーツで行く**'); a4 = _between(b, '**今のスーツで行く**')
    put('S-21', *seq(S_(pre), R({'choice': [
        {'label': '吊るしのスーツ(20,000円)', 'goto': 'T1', 'cond': {'minMoney': 20000}},
        {'label': 'セミオーダー(60,000円)', 'goto': 'T2', 'cond': {'minMoney': 60000}},
        {'label': '最高級オーダー(150,000円)', 'goto': 'T3', 'cond': {'minMoney': 150000}},
        {'label': '今のスーツで行く', 'goto': 'T0', 'cond': {'maxMoney': 19999}}]}, {'label': 'T1'}, {'eff': {'money': -20000, 'flag.suit': 1}}),
        S_(a1), R({'jump': 'END'}, {'label': 'T2'}, {'eff': {'money': -60000, 'flag.suit': 2}}), S_(a2),
        R({'jump': 'END'}, {'label': 'T3'}, {'eff': {'money': -150000, 'flag.suit': 3}}), S_(a3),
        R({'jump': 'END'}, {'label': 'T0'}), S_(a4), R({'label': 'END'})), '勝負服')
    # S-29 12/25 美咲とのデート(3年目・2026-12-26)。A=優勝 / B=決勝で敗れた(選択) / C=決勝に届かず(共通・電話と選択・引退)。
    # どれを流すかは js/story.js の storyDate。選んだ道は S.story.road(go=芸人を続ける / quit=大阪に帰る)
    s29 = sec('# S-29.'); part = lambda k: block(s29, '## ' + k, ('## ',)); GO, HOME = '**芸人を続ける**', '**大阪に帰る**'
    road = R({'choice': [{'label': '芸人を続ける', 'goto': 'GO'}, {'label': '大阪に帰る', 'goto': 'HOME'}]}, {'label': 'GO'}, {'eff': {'flag.road': 'go'}})
    fork = lambda b: seq(S_(until(b, '【選択肢】')), road, S_(_between(b, GO, HOME)),
                         R({'jump': 'END'}, {'label': 'HOME'}, {'eff': {'flag.road': 'quit'}}), S_(_between(b, HOME)), R({'label': 'END'}))
    st, sa = _seg(part('A.')); put('S-29-A', st, sa, '12/25 美咲とのデート(3年目・優勝)')
    put('S-29-B', *fork(part('B.')), '12/25 美咲とのデート(3年目・決勝で敗れた)')
    c29 = part('C.'); cpart = lambda k: block(c29, '### ' + k, ('### ',))
    st, sa = _seg(cpart('C-1.')); put('S-29-C', st, sa, '12/25 美咲とのデート(3年目・決勝に届かず)')
    put('S-29-C-call', *fork(cpart('C-2.')), '12/25 美咲とのデート(3年目・電話と選択)')
    st, sa = _seg(cpart('C-3.')); put('S-29-C-end', st, sa, '12/25 美咲とのデート(3年目・引退)')
    # 終-xx エンディング(セピアの一枚絵+ストーリーログ・2026-12-26)。名前の付いた行=台詞、付いていない「> 」の行=語り。絵は tools/ending/build_ending.py
    for sid, title, img in (('終-01', '引退エンド', 'intai'), ('終-02', '小倉のサブエンディング', 'ogura'), ('終-03', '新橋のサブエンディング', 'shinbashi'),
                            ('終-04', '優勝エンド「王道スター」', 'oudou'), ('終-05', '優勝できず続けたエンド「バラエティ」', 'variety'),
                            ('終-06', '優勝エンド「大物MC」', 'oomono'), ('終-07', '優勝エンド「唯一無二」', 'yuiitsu'),
                            ('終-08', '優勝エンド「二刀流」', 'nitoryu'), ('終-09', '優勝できず続けたエンド「名脇役」', 'waki'),
                            ('終-10', '優勝できず続けたエンド「養成所講師」', 'koushi'),
                            ('終-11', '優勝できず続けたエンド「カルト人気」', 'cult'), ('終-12', '解散エンド', 'kaisan')):
        st, sa = [], []
        for l in sec('# %s.' % sid):
            if l.startswith('> '):
                sp, tx = parse_say(l) if re.match(r'^> [^「:]+: 「', l) else ('', conv_text(l[2:]))
                st.append({'say': sp, 'text': tx}); sa.append((l, sp, tx))
        put(sid, st, sa, title); out[sid]['still'] = 'images/ending/%s.png' % img
    st, sa = _seg(sec('# S-22.'), {0: {'flag.debtOk': 1}}); put('S-22', st, sa, '新橋のツケ')   # 2026-12-15
    # ---- 2026-12-16 審査員発表・敗者復活・決勝進出者発表(S-23〜S-26)・審査員の一言(審-01) ----
    # 分岐(選ばれた審査員・年・合否)と読み上げの組み立ては実行時に js/story.js が行う。ここでは部品だけ作る
    b = sec('# S-23.')
    # 審査員のドット絵(2026-12-19ユーザー決定): ①【演出:今年の審査員5人のドット絵が並ぶ】=5人を小さく横一列(絵の無い人は影)、
    # ②【演出:〇〇のドット絵(アップ)】=中央の写真パネル。③の頭でパネルを消す。5人の顔ぶれは実行時に composeS23 が入れる。
    # パネルは step を増やさず、その場面の最初の台詞に付ける(表情・ポーズ決めページの記録は台詞の step の位置で引くため。位置をずらさない)
    first_say = lambda st: next(x for x in st if 'say' in x)
    # 敗者復活戦を待つ年は、①③④だけ「-復」の台本(S-23-R-…)に替える(2027-01-02ユーザー承認)
    for sid, head, title in (('S-23-1', '## ① 共通', '審査員発表(共通)'), ('S-23-R-1', '## ①-復', '審査員発表・敗者復活待ち(共通)')):
        st, sa = _seg(block(b, head, ('## ',)))
        next(x for x in st if x.get('text', '').startswith('今年のMIグランプリ決勝の審査員が発表された'))['panel'] = {'row': []}
        put(sid, st, sa, title)
    jb = block(b, '## ②', ('## ',))
    JID = {'梅田一志': 'umeda', 'オールド阪急・朝日': 'asahi', '島本伸一': 'shimamoto', '多摩川気らく': 'tamagawa',
           '鵠沼美代子': 'kugenuma', '綿貫正義': 'watanuki', '北村清彦': 'kitamura', '景品': 'keihin',
           '萬田ジュリア': 'manda', '中津連二': 'nakatsu'}
    for name, jid in JID.items():
        seg = _between(jb, next(l for l in jb if l.startswith('**%s**' % name)), '**')
        if '【橋-3を見たときだけ】' in seg:   # 中津: 橋-3を見たときだけの一行
            i = seg.index('【橋-3を見たときだけ】'); k = seg.index('【ここまで】')
            put('S-23-J-' + jid, *seq(S_(seg[:i]), R({'when': {'seen': '橋-3'}, 'goto': 'H3'}, {'jump': 'H3END'}, {'label': 'H3'}),
                                      S_(seg[i + 1:k]), R({'label': 'H3END'}), S_(seg[k + 1:])), '審査員発表(%s)' % name)
        else:
            st, sa = _seg(seg); put('S-23-J-' + jid, st, sa, '審査員発表(%s)' % name)
        if not any(l.startswith('【演出:') and 'ドット絵(アップ)' in l for l in seg):
            raise SystemExit('S-23 %s のアップの演出が見つからない' % name)
        first_say(out['S-23-J-' + jid]['steps'])['panel'] = {'up': jid}
    LEAN = {'shab': '**しゃべくり寄りの審査員が多い**', 'konto': '**コント寄りの審査員が多い**', 'even': '**形式の好みは五分**'}
    for pre, mark, keys, title in (('S-23-3-', '## ③ ', ('shab', 'konto', 'even'), '審査員発表(傾向)'),
                                   ('S-23-R-3-', '## ③-復', ('shab', 'konto'), '審査員発表・敗者復活待ち(傾向)')):
        tb = block(b, mark, ('## ',))
        for key in keys:
            st, sa = _seg(_between(tb, LEAN[key], '**')); put(pre + key, st, sa, title)
            first_say(out[pre + key]['steps'])['panel'] = None
    st, sa = _seg(block(b, '## ④ 共通の締め', ('## ',))); put('S-23-4', st, sa, '審査員発表(締め)')
    st, sa = _seg(block(b, '## ④-復', ('## ',))); put('S-23-R-4', st, sa, '審査員発表・敗者復活待ち(締め)')
    # 審-01: 表をそのまま(台詞は一字一句)。行=審査員×軸
    jl = []
    for l in block(S, '# 審-01.'):
        m = re.match(r'^\| ([^|]+?) \| ([^|]+?) \| (「[^|]*」) \| (「[^|]*」) \|$', l)
        if m: jl.append({'judge': m.group(1), 'axis': m.group(2), 'plus': m.group(3), 'minus': m.group(4)})
    if len(jl) != 17: raise SystemExit('審-01の行数がおかしい: %d' % len(jl))
    out['審-01'] = {'title': '審査員の一言', 'lines': jl, 'steps': []}
    # 審-02: 採点ボードの司会(js/final-board.js が場面の名前で引く)。表をそのまま
    ml = {m.group(1): m.group(2) for m in (re.match(r'^\| ([^|]+?) \| (「[^|]*」) \|$', l) for l in block(S, '# 審-02.')) if m}
    if len(ml) != 18: raise SystemExit('審-02の行数がおかしい: %d' % len(ml))
    out['審-02'] = {'title': '採点ボードの司会', 'mc': ml, 'steps': []}
    # 結果発表(2026-12-25ユーザー承認): 審査員の札と一言の表・司会・優勝を逃したときの歓声。並べるのは実行時の js/story.js composeGp
    gb = block(sec('# S-10.'), '## ◆漫才プレイ後', ('### ',))
    st, sa = _seg(until(gb, '**審査員の一言**')); put('S-10-J', st, sa, '演芸グランプリ(審査員の札)')
    out['S-10-J']['lines'] = [{'judge': m.group(1), 'plus': m.group(2), 'minus': m.group(3)}
                              for m in (re.match(r'^\| ([^|]+?) \| (「[^|]*」) \| (「[^|]*」) \|$', l) for l in gb) if m]
    if len(out['S-10-J']['lines']) != 5: raise SystemExit('S-10 審査員の一言の行数がおかしい')
    st, sa = _seg(_between(gb, '**優勝の発表**', '**')); put('S-10-J-ann', st, sa, '演芸グランプリ(優勝の発表)')
    st, sa = _seg(_between(gb, '**優勝を逃したときの歓声**')); put('S-10-J-lose', st, sa, '演芸グランプリ(ほかの組への歓声)')
    # S-24 敗者復活の一行
    b = sec('# S-24.')
    st, sa = _seg(_between(b, '**2年目(短い場面)**', '**3年目')); put('S-24-y2', st, sa, '敗者復活の一行(2年目)')
    y3 = ['【MIグランプリ決勝会場の楽屋。12月24日。立ち絵:主人公、矢田】'] + _between(b, '**3年目')   # S-16 A の最初のト書きの直後に入る一行
    st, sa = _seg(y3); put('S-24-y3', st, sa, '敗者復活の一行(3年目)')
    # S-25 決勝進出者発表
    b = sec('# S-25.')
    cb = block(b, '## ① 共通', ('## ',))   # コンビ名を決める/確かめる場面は、どちらか1つを実行時につなぐ(js/story.js composeS25・2027-01-01)
    st, sa = _seg(until(cb, '**コンビ名を決める')); put('S-25-1', st, sa, '決勝進出者発表(共通)')
    for key, head, t in (('duo-new', '**コンビ名を決める', 'コンビ名を決める'), ('duo-again', '**コンビ名を確かめる', 'コンビ名を確かめる'), ('2', '**発表の始まり**', '発表の始まり')):
        st, sa = _seg(_between(cb, head, '**')); put('S-25-' + key, st, sa, '決勝進出者発表(%s)' % t)
    rb = block(b, '## ②', ('## ',))
    for key, head in (('mob', '**ふつうの組**'), ('retro', '**平成レトロ**'), ('player', '**主人公たち')):
        st, sa = _seg(_between(rb, head, '**')); put('S-25-read-' + key, st, sa, '決勝進出者発表(読み上げ)')
    xb = block(b, '## ③', ('## ',))
    for key, head in (('2-pass', '**2年目・合格**'), ('2-fail', '**2年目・不合格**'), ('3-pass', '**3年目・合格**'), ('3-fail', '**3年目・不合格**')):
        st, sa = _seg(_between(xb, head, '**')); put('S-25-r' + key, st, sa, '決勝進出者発表(リアクション)')
    # S-26 敗者復活戦
    b = sec('# S-26.')
    st, sa = _seg(block(b, '## ① 本番前', ('## ',))); put('S-26-1', st, sa, '敗者復活戦(本番前)')
    rb = block(b, '## ② 結果発表', ('## ',))
    st, sa = _seg(until(rb, '**合格')); put('S-26-2', st, sa, '敗者復活戦(結果発表)')
    for key, head in (('pass', '**合格(3年目だけ)**'), ('fail-3', '**不合格(3年目)**'), ('fail-2', '**不合格(2年目)**')):
        st, sa = _seg(_between(rb, head, '**')); put('S-26-' + key, st, sa, '敗者復活戦(結果発表)')
    xb = block(b, '## ③ リアクション', ('## ',))
    for key, head in (('3-pass', '**3年目・合格**'), ('2-fail', '**2年目・不合格**'), ('3-fail', '**3年目・不合格**')):
        st, sa = _seg(_between(xb, head, '**')); put('S-26-r' + key, st, sa, '敗者復活戦(リアクション)')
    sl = sec('# ス-01〜04.')
    st, sa = _seg(block(sl, '## ス-01.', ('## ',))); put('ス-01', st, sa, 'スランプに陥る')
    st, sa = _seg(block(sl, '## ス-02.', ('## ',)), {0: {'slump.end': 1}}); put('ス-02', st, sa, '生地を寝かせる(美咲の電話)')
    st, sa = _seg(block(sl, '## ス-03.', ('## ',)), {0: {'slump.end': 1}}); put('ス-03', st, sa, '笑ってるやつのとこに(新橋の叱咤激励)')


def verify(out, srcs):
    """変換後の say を元の台詞行と1行ずつ突き合わせる(順番・本文とも)"""
    bad = 0
    for sid, says in srcs.items():
        flat = [y for x in out[sid]['steps'] for y in [x] + [z for z in x.get('then', []) if not z.get('text', '{').startswith('{')]]   # then に移した台詞も数える(tuck)
        got = [(s['say'], s['text']) for s in flat if 'say' in s and not s.get('tok')]   # 特殊能力の行は実行時に文が入る(名前と文の形は tok_steps が確かめる)
        exp = [(sp, tx) for _, sp, tx in says]
        if got != exp:
            bad += 1; print('NG', sid)
        for line, sp, tx in says:   # 書式の変換を戻すと元の行に一致すること
            if tx == MA_TEXT and '【間】' in line:
                continue
            body = tx.replace('{player}', '〇〇')
            if body not in line.replace('**', '') and tx not in line.replace('**', ''):   # 台本に{player}と直接書いた行(S-25)も可
                bad += 1; print('本文不一致', sid, line[:60])
        if not got and 'lines' not in out[sid]:   # 台詞が表だけの台本(S-10-J)は除く
            bad += 1; print('台詞なし', sid)
    return bad


if __name__ == '__main__':
    out, srcs = build()
    bad = verify(out, srcs)
    n = sum(len(v) for v in srcs.values())
    print('台本 %d 本 / 台詞 %d 行 / 不一致 %d' % (len(out), n, bad))
    if bad:
        sys.exit(1)
    data = json.load(open(OUT, encoding='utf-8'))
    for k, sc in data.items():   # この変換で作らない台本(S-00 など手書き)は前回の pose を消してから付け直す
        if k not in out and isinstance(sc, dict):
            for st in sc.get('steps', []):
                st.pop('pose', None)
    for sid in ('S-00', 'S-11'):
        sync_hand(data, open('SCRIPTS.md', encoding='utf-8').read(), sid)
    data.update(out)
    exit_after_last_word(out)   # 去り際の一言は、言い終えてから立ち絵を消す
    add_phone(out)   # 2026-12-19: 電話の相手を右4割に
    apply_bg_event(out)   # 2026-12-20: イベントごとの背景の指定
    apply_acts(out)   # 2026-12-20: 短い動き(日-18 の一発ギャグ)
    apply_scenes(out)   # 2026-12-20: 場面の差し替え・立ち位置(S-06 連覇宣言)
    add_poses(data)   # 2026-12-18: 腕のポーズ(全台本)
    clear_faces(data)
    apply_face_pick(data)   # 2026-12-24: 台詞ごとに決めた表情(12「島本さんの番組」)
    apply_face_records(data)   # 2026-12-20: 表情・ポーズ決めページの確定記録(自動の付け方・FACE_PICK より優先)
    for sc in data.values():   # 名前札に「(モブ)」は出さない(台本の中だけの目印)
        for st in ([y for x in sc.get('steps', []) for y in [x] + x.get('then', [])] if isinstance(sc, dict) else []):
            if st.get('say', '').endswith('(モブ)'):
                st['say'] = st['say'][:-len('(モブ)')]
    if '--check' not in sys.argv:
        json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('書き込み:', OUT)
