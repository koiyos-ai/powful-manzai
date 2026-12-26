#!/usr/bin/env python3
"""新しい漫才プレイ(manzai2/)の「譜面・判定・採点」を、今の漫才プレイ(manzai-play.html)から取り出して manzai2/core.js を作る。

譜面・判定・温度・採点・コンボの式は manzai-play.html にだけ書く(採点は1か所の原則・ARCHITECTURE §5)。
manzai2/core.js は手で直さない。manzai-play.html を直したら、これをもう一度動かす。
  python3 tools/manzai2/make_core.py          → manzai2/core.js を作る
  python3 tools/manzai2/make_core.py --check  → 今の core.js が manzai-play.html と同じ中身か確かめる(ちがえば終了コード1)
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "manzai-play.html")
OUT = os.path.join(ROOT, "manzai2/core.js")
src = open(SRC, encoding="utf-8").read()


def block(head):
    """行の頭にある宣言を、かっこが閉じるところまで取り出す(文字列・コメントの中のかっこは数えない)"""
    m = re.search(r"^" + re.escape(head), src, re.M)
    if not m:
        sys.exit(f"manzai-play.html に見つからない: {head}")
    i, depth, seen = m.start(), 0, False
    while i < len(src):
        c, two = src[i], src[i:i+2]
        if two == "//":
            i = src.index("\n", i); continue
        if two == "/*":
            i = src.index("*/", i) + 2; continue
        if c in "\"'`":
            j = i + 1
            while src[j] != c:
                j += 2 if src[j] == "\\" else 1
            i = j + 1; continue
        if c in "([{":
            depth += 1; seen = True
        elif c in ")]}":
            depth -= 1
            if depth == 0 and head.startswith("function") and c == "}":
                return src[m.start():i+1]
        elif c == ";" and depth == 0:
            return src[m.start():i+1]
        i += 1
    sys.exit(f"閉じていない: {head}")


def line(pat):
    m = re.search(pat, src, re.M)
    if not m:
        sys.exit(f"manzai-play.html に見つからない: {pat}")
    return m.group(1)


def sub(text, old, new):
    if text.count(old) != 1:
        sys.exit(f"差し込む場所が1つに決まらない({text.count(old)}か所): {old}")
    return text.replace(old, new)


out = ["""/* 自動で作ったファイル。手で直さない(tools/manzai2/make_core.py が manzai-play.html から取り出す)。
   新しい漫才プレイの「譜面・判定・会場温度・採点・コンボ」。中身は今の漫才プレイと同じ文。
   ちがうのは次の3つだけ: ①時刻を引数で受け取る(tapAt / releaseAt / settle) ②判定のあとに react(札, 判定) を呼ぶ
   ③終わったときの記録(pm_result)を pmResult() で返す。画面と音は play.js・stage.js・sound.js が受け持つ */
"""]
add = out.append

# 本番の受け取りと、舞台の絵
add('let HONBAN=null;\ntry{ HONBAN=JSON.parse(localStorage.getItem("pm_honban")||"null"); }catch(e){}')
add(block("const STAGES="))
add(block("const STAGE_KEY ="))
for h in ["const SONGS=", "const TAG_RHYTHM=", "const KIND_CLASS=", "function sizeFromPower", "const SAMPLE_NETA=", "function getNeta", "function hasLineup",
          "const PERFECT_REF =", "const TAG_ABIL=", "const TAG_FALLBACK=", "function baseAbil", "const TOK=", "function tokEnvOf", "function effAbil", "function abilMultOf",
          "const TEMP_A=", "const TEMP_B=", "function tempMult", "function trustMult",
          "const MEASURE_BEATS=", "const INTRO_MEASURES=", "function buildChart", "function stageAbils", "function analyzeCombos",
          "let actx=null", "let G=null", "const LANE_TRAVEL_BEATS=", "let userOffsetMs=",
          "function stageStartTemp", "function partNotesOf", "function newGState",
          "const WIN=", "const WIN_SIZE_MULT=", "function noteWin"]:
    add(block(h))

# 叩いたとき(時刻は引数)
t = block("function handleTap()")
t = sub(t, "function handleTap()", "function tapAt(now)")
t = sub(t, "  const now=actx.currentTime;\n", "")
add(t)
t = block("function handleRelease()")
t = sub(t, "function handleRelease()", "function releaseAt(now)")
t = sub(t, "  const now=actx.currentTime;\n", "")
add(t)
# 見のがし・連打の終わり・長押しの終わり(今は描画の中にある)
loop = block("function renderLoop()")
a, b = loop.index("  // 各種終了判定"), loop.index("  requestAnimationFrame(renderLoop);\n}")
add("function settle(now){\n  if(!G||G.finished) return;\n" + loop[a:b].rstrip() + "\n}")
# 判定
t = block("function judgeNote(nt, j)")
add(sub(t, "  trackPart(nt, j, gain);", "  trackPart(nt, j, gain);\n  react(nt, j);"))
for h in ["function trackPart", "function checkCombos", "function updateTemp", "function firedComboGroups"]:
    add(block(h))
# 育成へ返す記録
fin = block("function finishGame()")
acc = line(r"^(  const acc=.*;)$")
deki = line(r"^(  const deki=.*;)$")
neta = line(r"^    (const _neta=.*;)$")
i = fin.index('localStorage.setItem("pm_result", JSON.stringify(') + len('localStorage.setItem("pm_result", JSON.stringify(')
j = fin.index("})); }catch(e){}", i) + 1
add(f"""function pmResult(){{
  const c=G.counts;
{acc}
{deki}
  {neta}
  return HONBAN ? {fin[i:j]} : {{deki, acc, counts:c}};
}}""")
text = "\n".join(out) + "\n"

if "--check" in sys.argv:
    same = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == text
    print("core.js は manzai-play.html と同じ" if same else "core.js が古い。make_core.py を動かし直す")
    sys.exit(0 if same else 1)
open(OUT, "w", encoding="utf-8").write(text)
print("core.js", len(text.splitlines()), "行")
