# -*- coding: utf-8 -*-
"""SCRIPTS.md / events/*.md(2026-12-13 に EVENTS.md から分割)の確定脚本を data/scripts.json の steps 形式に変換する。
  python3 tools/scenario/build_scripts.py          # 変換して data/scripts.json に書き込む
  python3 tools/scenario/build_scripts.py --check  # 書き込まずに検証だけ

方針(CLAUDE.md「台詞・脚本は一字一句コピー」):
- 台詞(> 名前: 「…」)・モノローグ・システム表示は**本文を一字一句そのまま**使う。
  変えるのは書式だけ: 話者「主人公」→{player}、本文の「〇〇」→{player}(「〇〇〇〇」は別コンビ名の伏せ字なので残す)、
  システム表示の ** を外す。
- ト書き【…】は表示しない。場所→背景、立ち絵→キャラの表示/退場/表情、SE→効果音、間→待ち、に置き換えるだけ。
- 最後に「元の台詞行」と「変換後の say」を突き合わせ、1文字でも違えば止まる。
- 効果(eff)の量は PARAMS §11(2026-12-08 ユーザー承認のテスト用の仮の値)。
"""
import glob
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_MD = os.path.join(ROOT, 'SCRIPTS.md')
EVENTS_DIR = os.path.join(ROOT, 'events')   # 分類ごとのイベント台本(索引は EVENTS.md)
OUT = os.path.join(ROOT, 'data', 'scripts.json')

NAMES = {'主人公': 'hero', '矢田': 'partner', '枚方': 'hirakata', '竹田': 'takeda', '小倉': 'ogura',
         '美咲': 'misaki', '新橋': 'shinbashi', '先輩芸人': 'senpai', 'マネージャー': 'manager'}
POS = {'hero': 'L', 'partner': 'R', 'hirakata': 'C', 'takeda': 'R', 'ogura': 'C', 'misaki': 'R',
       'shinbashi': 'C', 'senpai': 'C', 'manager': 'C'}
FACE_KEYS = [  # 立ち絵のト書きの言葉 → 表情(絵がある表情だけ: base/warai/suberi/tsukkomi)
    ('warai', ['笑', '吹き出', '高揚', '喜', '照れ', '胸を張', 'おどけ', 'にこやか', '拍手を送る', '感極ま']),
    ('suberi', ['伏せ', '詰まる', '固ま', '曇', '落ち込', '悔', '涙', '泣', 'うつむ', '硬い', '疲労', '震え',
                '答えない', '動かない', '無言', '止まる', '見送', 'ひとり', '目を細', '引く']),
    ('tsukkomi', ['真剣', '決意', 'まっすぐ', '引き締', '拳を握', '見返', '身構え', '見据え', '息を呑']),
]
BG_KEYS = [  # 場所のト書き → 背景ID(画像が無いので色。success-play の BG_COLORS と対応)
    ('black', ['暗転']), ('sepia_flashback', ['回想']),
    ('river_night', ['河川敷']), ('room', ['部屋']), ('studio', ['スタジオ', 'テレビ局']),
    ('stage', ['ステージ', '舞台袖', '舞台上', '最終決戦', '決勝会場のステージ']),
    ('office', ['事務所', '打ち合わせ']), ('restaurant', ['料理店', 'ファミレス', '居酒屋']),
    ('street', ['駅', '商店街', '陸橋', '劇場の前', '廊下']),
    ('backstage', ['楽屋', '稽古場', '予選会場', '会場']),
]
SKIP_TOGAKI = ('演出', 'テレビ画面', 'ステージ中央', '審査員', 'テキストウィンドウ', 'プレイヤーへ', '遠目に')


NEG_SMILE = ['笑顔が消', '笑みが', '笑顔とは、少し違う']   # 「笑」を含むが笑っていない言い方


def face_of(text):
    if any(k in text for k in NEG_SMILE):
        return 'suberi'
    for face, keys in FACE_KEYS:
        if any(k in text for k in keys):
            return face
    return None


def bg_of(text):
    for bg, keys in BG_KEYS:
        if any(k in text for k in keys):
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
    if sp == 'システム表示':
        return ('', conv_text(body.replace('**', '')))
    if sp.startswith('モノローグ'):
        return ('', conv_text(body))
    sp = '{player}' + sp[3:] if sp.startswith('主人公') else sp
    return (sp, conv_text(body))


class Conv:
    def __init__(self):
        self.on = {}    # chara -> pos

    def show(self, steps, chara, face=None):
        pos = POS.get(chara, 'C')
        if chara == 'partner' and 'takeda' in self.on:
            pos = 'C' if 'hirakata' not in self.on else 'R'
        for c, p in list(self.on.items()):   # 同じ位置の別キャラは置き換わる
            if p == pos and c != chara:
                del self.on[c]
        st = {'chara': chara, 'pos': pos}
        if chara in ('hero', 'partner'):
            st['face'] = face or 'base'
        steps.append(st)
        self.on[chara] = pos

    def hide(self, steps, chara):
        if chara == 'all':
            if self.on:
                self.last = dict(self.on)   # 暗転・場面転換の前の顔ぶれ(場所だけ変わるときに戻す)
            steps.append({'hide': 'all'}); self.on.clear(); return
        if chara in self.on:
            steps.append({'hide': chara}); del self.on[chara]

    def togaki(self, steps, inner):
        if inner.startswith('→'):
            return
        if inner.startswith('SE'):
            steps.append({'se': 'blip'}); return
        if inner.startswith('間') or inner.startswith('時間経過'):
            steps.append({'wait': 700}); return
        if inner.startswith('暗転'):
            steps.append({'bg': 'black'}); self.hide(steps, 'all'); return
        if inner.startswith(SKIP_TOGAKI):
            return
        loc, chara_part = inner, ''
        if '立ち絵' in inner:
            i = inner.index('立ち絵')
            loc, chara_part = inner[:i], inner[i:]
        if loc.strip('。、 '):
            bg = bg_of(loc)
            if bg:
                before = dict(self.on) or dict(getattr(self, 'last', {}))
                steps.append({'bg': bg}); self.hide(steps, 'all')
                if not chara_part and bg != 'black':   # 場所だけ変わる=同じ顔ぶれのまま続く
                    for c in before:
                        self.show(steps, c)
        if chara_part:
            self.charas(steps, chara_part)

    def charas(self, steps, part):
        entering = part.startswith('立ち絵登場')
        body = part.split(':', 1)[1] if ':' in part else part.split('：', 1)[-1]
        tokens = [t for t in re.split(r'、', body) if t]
        names, hints = [], []
        for tok in tokens:
            base = re.split(r'[(（]', tok)[0].strip()
            group = None
            if base in NAMES: group = [NAMES[base]]
            elif base.startswith('平成レトロの二人') or base == '枚方と竹田': group = ['hirakata', 'takeda']
            elif base.startswith('主人公と矢田') or base == '二人': group = ['hero', 'partner']
            elif base == '四人': group = ['hero', 'partner', 'hirakata', 'takeda']
            if group:
                names.append((group, tok))
            else:
                hints.append(tok)
        hint = '、'.join(hints)
        leave = any(k in hint for k in ('去っていく', '去る', '去り', '出ていく', '奥へ', '戻っていく'))
        alone = 'ひとり' in hint
        if alone and names:
            self.hide(steps, 'all')
        for group, tok in names:
            for c in group:
                if leave:
                    self.hide(steps, c); continue
                f = face_of(tok) or face_of(hint) if c in ('hero', 'partner') else None
                if c in self.on and not entering and f is None:
                    continue           # 表情の変化なし=そのまま
                self.show(steps, c, f)


def lines_to_steps(lines, conv=None, eff_at=None):
    """eff_at: {システム表示の本文の一部: eff dict} — その表示の直前に効果を入れる"""
    conv = conv or Conv()
    steps, says = [], []
    for raw in lines:
        line = raw.rstrip()
        if not line or line.startswith('---') or line.startswith('#') or line.startswith('**'):
            continue
        if line.startswith('【'):
            inner = line[1:line.rindex('】')] if '】' in line else line[1:]
            conv.togaki(steps, inner)
            continue
        if line.startswith('→'):          # 「→信頼度小ダウン」等の注記(表示しない。効果は eff_at で入れる)
            continue
        if line.startswith('>'):
            sv = parse_say(line)
            if sv is None:
                continue
            say, text = sv
            if eff_at:
                for key, eff in eff_at.items():
                    if key in text:
                        steps.append({'eff': eff})
            steps.append({'say': say, 'text': text})
            says.append((line, say, text))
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
    add('S-02', '遭遇「上京」', sec('# S-02.'))
    add('S-03', '遭遇「余裕」', sec('# S-03.'))
    add('S-04', '遭遇「善意」', sec('# S-04.'))
    add('S-05', '1年目 M-1決勝観戦', sec('# S-05.'))
    s06 = sec('# S-06.')
    add('S-06A', '2年目 連覇宣言(A)', block(s06, '## ◆パターンA', ('## ',)))
    add('S-06B', '2年目 連覇宣言(B)', block(s06, '## ◆パターンB', ('## ',)))
    add('S-06C', '2年目 連覇宣言(共通)', block(s06, '## ◆共通パート', ('## ',)))
    s07 = sec('# S-07.')
    add('S-07', '伏線「優勝祝い」', until(s07, '## 分岐1'))
    add('S-07-2', '優勝祝い(独立発表をテレビで)', block(s07, '## 分岐2', ('## ',)))
    add('S-07-3', '優勝祝い(祝勝会)', block(s07, '## 分岐3', ('## ',)))
    add('S-08', '【隠し】遭遇「好敵手」', sec('# S-08.'))
    add('S-09', '相棒・小倉', sec('# S-09.'), post=[{'unlock': 'neta'}, {'eff': {'flag.oguraJoined': 1}}])
    s10 = sec('# S-10.')
    add('S-10', '演芸グランプリ(本番前)', until(s10, '## ◆漫才プレイ後'))
    add('S-10-win', '演芸グランプリ(優勝)', block(s10, '### ▷ 優勝の場合', ('## ', '### ')),
        eff_at={'演芸グランプリ、優勝': {'money': 5000, 'pop': 5, 'abil.all': 1}})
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
        eff_at={'殴り合いの末': {'trust': 10}, '一心同体': {'flag.isshin': 1}})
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
    add("S-16-B'", '最終決戦に残れなかった', block(s16, "## B'.", ('## ',)))
    c = block(s16, '## C. 最終決戦の結果', ('## ',))
    add('S-16-C-win', '最終決戦(勝った)', block(c, '### 勝った', ('### ',)))
    add('S-16-C-lose', '最終決戦(負けた)', block(c, '### 負けた', ('### ',)))
    add('S-16-D', '決勝に届かなかった', block(s16, '## D. 決勝に届かなかった', ('## ',)))
    # 美咲
    add('S-17', '12/25 美咲とのデート(1年目)', sec('# S-17.'), eff_at={'美咲と過ごして': {'hp': 20}})
    add('S-18', '12/25 美咲とのデート(2年目)', sec('# S-18.'), eff_at={'美咲と過ごして': {'hp': 20}})
    add('S-19', '美咲からの電話', sec('# S-19.'))
    # テレビ初出演チェーン(events/chain.md)
    ev = lambda h: block(E, h)
    add('TV-1', '初めてのテレビ', ev('# TV-1.'), eff_at={'初めてのテレビで': {'pop': 3}})
    tv2 = ev('# TV-2.')
    pre = until(tv2, '【プレイヤーへ:選択】')
    c1 = block(tv2, '## ◆選択1', ('## ',))
    c2 = block(tv2, '## ◆選択2', ('## ',))
    st_pre, says_pre = lines_to_steps(pre)
    st1, says1 = lines_to_steps(c1)
    st2, says2 = lines_to_steps(c2)
    out['TV-2'] = {'title': '舞い込む仕事', 'steps': st_pre + [
        {'choice': [{'label': '全部受ける', 'goto': 'ALL'}, {'label': '劇場とネタを優先する', 'goto': 'STAGE'}]},
        {'label': 'ALL'}] + st1 + [{'eff': {'flag.tvChoice': 'A'}}, {'jump': 'END'}, {'label': 'STAGE'}] + st2 +
        [{'eff': {'flag.tvChoice': 'B'}}, {'label': 'END'}]}
    srcs['TV-2'] = says_pre + says1 + says2
    add('TV-3A', '天狗', ev('# TV-3A.'), eff_at={'テレビで名前は売れたが': {'pop': 5, 'money': 3000, 'trust': -3, 'idea': -3}})
    add('TV-3B', '潰れる', ev('# TV-3B.'), eff_at={'テレビの話は途切れたが': {'abil.random': 2}})
    add('小-01', '半拍の間', ev('# 小-01.'), eff_at={'間の取り方': {'abil.トーク': 2}})
    add('小-02', '理屈の沼', ev('# 小-02.'), eff_at={'ボケが鈍った': {'abil.ボケ': -2}})
    add('小-03', '新喜劇の稽古場', ev('# 小-03.'), eff_at={'演技の勘': {'abil.演技': 2}})
    add('小-04', '朝までネタ会議', ev('# 小-04.'), eff_at={'発想が枯れた': {'abil.大喜利': -2}})
    return out, srcs


def verify(out, srcs):
    """変換後の say を元の台詞行と1行ずつ突き合わせる(順番・本文とも)"""
    bad = 0
    for sid, says in srcs.items():
        got = [(s['say'], s['text']) for s in out[sid]['steps'] if 'say' in s]
        exp = [(sp, tx) for _, sp, tx in says]
        if got != exp:
            bad += 1; print('NG', sid)
        for line, sp, tx in says:   # 書式の変換を戻すと元の行に一致すること
            body = tx.replace('{player}', '〇〇')
            if body not in line.replace('**', ''):
                bad += 1; print('本文不一致', sid, line[:60])
        if not got:
            bad += 1; print('台詞なし', sid)
    return bad


if __name__ == '__main__':
    out, srcs = build()
    bad = verify(out, srcs)
    n = sum(len(v) for v in srcs.values())
    print('台本 %d 本 / 台詞 %d 行 / 不一致 %d' % (len(out), n, bad))
    if bad:
        sys.exit(1)
    if '--check' not in sys.argv:
        data = json.load(open(OUT, encoding='utf-8'))
        data.update(out)
        json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('書き込み:', OUT)
