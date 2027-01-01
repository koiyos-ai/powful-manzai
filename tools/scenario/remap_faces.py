# -*- coding: utf-8 -*-
"""台本を直して step の番号が動いたとき、表情・ポーズの確定記録と Claude の案の番号を合わせて移す。

  1. 先に import_faces.py で、編集ページの新しい記録を取り込む(取り込む前に番号が動くと、あとから直せない)
  2. 直す前の data/scripts.json を別の場所に写しておき、build_scripts.py で作り直す
  3. python3 tools/scenario/remap_faces.py <写しておいた scripts.json>
  4. もう一度 build_scripts.py(移した記録で表情を付け直す)

番号の書き方(12 / 12t0 / 12b / 12a)は js/face-pages.js の頭にある。動かすのは最初の数字だけ。
"""
import difflib
import json
import os
import re
import sys

import import_faces as F

LOOK = ('faces', 'pose', 'then', 'scene', 'act', 'pre', 'post', 'bgTo', 'bgOnce', 'off', 'place')   # 台詞に付くだけのキー(比べるときは外す)


def move_table(old, new):
    """直す前の番号 → 直した後の番号。文だけ直した行は、同じ話す人の中でいちばん似た行に移す"""
    key = lambda x: json.dumps({k: v for k, v in x.items() if k not in LOOK}, ensure_ascii=False, sort_keys=True)
    a, b = [key(x) for x in old], [key(x) for x in new]
    m = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            m.update((i1 + k, j1 + k) for k in range(i2 - i1))
        elif tag == 'replace':
            at = j1
            for i in range(i1, i2):
                c = [j for j in range(at, j2) if new[j].get('say') == old[i].get('say')]
                if c:
                    m[i] = max(c, key=lambda j: difflib.SequenceMatcher(None, a[i], b[j]).ratio())
                    at = m[i] + 1
    return m


def main():
    old, new = json.load(open(sys.argv[1], encoding='utf-8')), json.load(open(os.path.join(F.ROOT, 'data', 'scripts.json'), encoding='utf-8'))
    tables = {sid: move_table(old[sid]['steps'], new[sid]['steps']) for sid in old
              if isinstance(old[sid], dict) and sid in new and old[sid].get('steps') != new[sid].get('steps')}
    lost, moved = [], 0

    def to(sid, step):
        nonlocal moved
        if sid not in tables:
            return step
        n, tail = re.fullmatch(r'(\d+)(.*)', str(step)).groups()
        j = tables[sid].get(int(n))
        if j is None:
            lost.append('%s|%s' % (sid, step))
            return None
        moved += j != int(n)
        return '%d%s' % (j, tail) if tail else j

    recs, out = json.load(open(F.OUT, encoding='utf-8')), {}
    for k, r in recs.items():
        if k.startswith('_'):
            continue
        sid, step = k.rsplit('|', 1)
        j = to(sid, step)
        if j is not None:
            out['%s|%s' % (sid, j)] = r
    F.save(out, recs.get('_imported', ''))
    sug, keep = json.load(open(F.SUGGEST, encoding='utf-8')), {}
    for k, v in sug.items():
        j = to(v['script'], v['step'])
        if j is not None:
            keep[k[:-len(str(v['step']))] + str(j)] = dict(v, step=j)
    with open(F.SUGGEST, 'w', encoding='utf-8') as fp:
        json.dump(keep, fp, ensure_ascii=False, separators=(',', ':'))
    print('番号を移した %d 件 / 行き先の台詞がなくなった %d 件 %s' % (moved, len(lost), ' '.join(lost[:20])))


if __name__ == '__main__':
    main()
