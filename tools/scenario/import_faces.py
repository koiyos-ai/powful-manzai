# -*- coding: utf-8 -*-
"""表情・ポーズ決めページ(face-editor.html)の確定記録 → data/face_records.json

  python3 tools/scenario/import_faces.py <書き出したファイルかフォルダ>…

- 記録は編集ページのデータベース(collection "pages")にある。Claude が db_list(as_file)で書き出し、このスクリプトで今の記録に重ねる。
  1行1件の JSON(db_list の書き出し)と、1件1ファイルのフォルダのどちらも読める。
- **前に取り込んだ記録(at が _imported 以前)は読まない**。データベースには古い番号のままの記録が残っていて、
  台本に行を足したときの番号の直しは data/face_records.json の側だけにしてあるため(2026-12-31)。
- 記録の中身: chars={キャラ:{face,pose}} / bg=この台詞から変える背景(bg1=この台詞だけ) / ma=足した「間」(1=0.9秒 2=1.8秒) / off=キャラOFF / place={キャラ: 横位置%} / del=確定の取り消し。
  番号(step)の書き方は js/face-pages.js の頭にある。
- 台本への反映は build_scripts.py(apply_face_records)。step の数は変えない。
- 確定したページの Claude の案(data/face_suggest.json)は、役目が終わったので消す。残るのは、まだ確定していないページの案だけ。
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'face_records.json')
SUGGEST = os.path.join(ROOT, 'data', 'face_suggest.json')
NOTE = '表情・ポーズ決めページで確定した記録(台本ID|step番号)。tools/scenario/import_faces.py が書く。台本への反映は build_scripts.py'


def order(key):
    sid, k = key.rsplit('|', 1)
    i, t, s = re.fullmatch(r'(\d+)(?:t(\d+))?([ab])?', k).groups()
    return sid, int(i), {'b': -2}.get(s, -1) if t is None else int(t), s or ''


def save(recs, since):
    """data/face_records.json を書く(1行に1件)"""
    keys = sorted((k for k in recs if not k.startswith('_')), key=order)
    with open(OUT, 'w', encoding='utf-8') as fp:
        fp.write('{"_note":%s,\n"_imported":%s,\n' % (json.dumps(NOTE, ensure_ascii=False), json.dumps(since)))
        fp.write(',\n'.join(json.dumps(k, ensure_ascii=False) + ':' + json.dumps(recs[k], ensure_ascii=False, separators=(',', ':')) for k in keys))
        fp.write('\n}\n')
    return len(keys)


def read(paths):
    for p in paths:
        for f in (sorted(glob.glob(os.path.join(p, '*.json'))) if os.path.isdir(p) else [p]):
            text = open(f, encoding='utf-8').read()
            try:
                rows = [json.loads(text)]
            except ValueError:
                rows = [json.loads(x) for x in text.splitlines() if x.strip()]
            for r in rows:
                yield r.get('data', r)


def main():
    recs = json.load(open(OUT, encoding='utf-8'))
    since = recs.get('_imported', '')
    new, gone, last = 0, 0, since
    for r in sorted(read(sys.argv[1:]), key=lambda r: r['at']):
        if r['at'] <= since:
            continue
        last = max(last, r['at'])
        key = '%s|%s' % (r['script'], r['step'])
        order(key)   # 番号の書き方の確認
        if r.get('del'):
            gone += recs.pop(key, None) is not None
            continue
        recs[key] = {'speaker': r.get('speaker', ''), 'text': r.get('text', ''),
                     'chars': {c: {'face': v.get('face') or 'base', 'pose': v.get('pose') or ''} for c, v in sorted(r['chars'].items())}}
        for k in ('bg', 'bg1', 'ma', 'off'):
            if r.get(k):
                recs[key][k] = r[k]
        if r.get('place') is not None:   # 空 {} =自動の並びに戻す
            recs[key]['place'] = dict(sorted(r['place'].items()))
        new += 1
    n = save(recs, last)
    print('新しい記録 %d 件・取り消し %d 件 → 確定記録 %d 件(%s まで取り込み済み)' % (new, gone, n, last))

    sug = json.load(open(SUGGEST, encoding='utf-8'))
    rest = {k: v for k, v in sug.items() if '%s|%s' % (v['script'], v['step']) not in recs}
    with open(SUGGEST, 'w', encoding='utf-8') as fp:
        json.dump(rest, fp, ensure_ascii=False, separators=(',', ':'))
    print('Claudeの案 %d 件 → 残り %d 件(確定したページの分を消した)' % (len(sug), len(rest)))


if __name__ == '__main__':
    main()
