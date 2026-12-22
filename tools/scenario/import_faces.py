# -*- coding: utf-8 -*-
"""表情・ポーズ決めページ(face-editor.html)の確定記録 → data/face_records.json

  python3 tools/scenario/import_faces.py <書き出したフォルダ>/pages

- 記録は編集ページのデータベース(collection "pages")にある。Claude が ArtifactData の list で 1件1ファイルに書き出し、このスクリプトで1つにまとめる。
- 2026-12-20 ユーザー指示「表情・ポーズ案も八割近く確定しました。いったんプッシュで」で初めて取り込んだ。
- 台本への反映は build_scripts.py(apply_face_records)。台詞の step に faces / pose を付ける(step の数は変えない)。
- 確定したページの Claude の案(data/face_suggest.json)は、役目が終わったので消す。残るのは、まだ確定していないページの案だけ。
"""
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'face_records.json')
SUGGEST = os.path.join(ROOT, 'data', 'face_suggest.json')


def main():
    src = sys.argv[1]
    out = {}
    for f in sorted(glob.glob(os.path.join(src, '*.json'))):
        r = json.load(open(f, encoding='utf-8'))
        r = r.get('data', r)
        key = '%s|%d' % (r['script'], r['step'])
        out[key] = {'speaker': r.get('speaker', ''), 'text': r.get('text', ''),
                    'chars': {c: {'face': v.get('face') or 'base', 'pose': v.get('pose') or ''} for c, v in sorted(r['chars'].items())}}
    keys = sorted(out, key=lambda k: (k.split('|')[0], int(k.split('|')[1])))
    with open(OUT, 'w', encoding='utf-8') as fp:
        fp.write('{"_note":"表情・ポーズ決めページで確定した記録(台本ID|step番号)。tools/scenario/import_faces.py が書く。台本への反映は build_scripts.py",\n')
        fp.write(',\n'.join(json.dumps(k, ensure_ascii=False) + ':' + json.dumps(out[k], ensure_ascii=False, separators=(',', ':')) for k in keys))
        fp.write('\n}\n')
    print('確定記録 %d 件 → %s' % (len(out), OUT))

    sug = json.load(open(SUGGEST, encoding='utf-8'))
    rest = {k: v for k, v in sug.items() if '%s|%d' % (v['script'], v['step']) not in out}
    with open(SUGGEST, 'w', encoding='utf-8') as fp:
        json.dump(rest, fp, ensure_ascii=False, separators=(',', ':'))
    print('Claudeの案 %d 件 → 残り %d 件(確定したページの分を消した)' % (len(sug), len(rest)))


if __name__ == '__main__':
    main()
