# data/events.json を新しい起き方(ARCHITECTURE §4.2・PARAMS §7/§13・2026-12-13)で作り直す
# 使い方: python3 tools/scenario/make_events.py data/scripts.json data/events.json
import json, sys
N=10            # 普通の重み
RARE=2          # 当たり・レア(劇-06)=普通の1/5(PARAMS §13)
W01=5           # 01 先輩芸人のアドバイス=普通の1/2(PARAMS §13・2027-01-01)
W18=1           # 18 超大物の来場=普通の1/10(PARAMS §13・2026-12-31に1/5から変更)
CHAIN_NEXT = 80   # チェーンの続きの話=普通の8倍(審査員=PARAMS §11 / 小倉・新橋=§12-8・2026-12-31に5倍から変更)
JUDGE1 = 16       # 審査員のチェーンの1話目=普通の1.6倍(PARAMS §11・2026-12-31に普通から変更)
WUP=20          # 07・12・日-47=普通の2倍(PARAMS §13・§15・2026-12-31。07はそれまで約2/3、12・日-47は普通)
CH1=2           # 掘り下げチェーンの1話目=1/5(PARAMS §12-8・2026-12-31に1/10から変更)
# 新橋(チ-02・第2週)・小倉(S-09・第8週の出番の後)が出るものに「登場の後だけ」の条件は付けない: ランダム・結びつくイベントは第9週から、
# 劇場イベントは第8週の出番(S-09 がある回)には起きないので、いつも登場の後になる(2026-12-21ユーザー決定)
ev={}
def add(i,pool,w=N,once=False,cond=None,**kw):
    d={"id":i,"pool":pool,"script":i,"once":once,"weight":w,"cond":cond or {}}
    d.update(kw); ev[i]=d
# ---- 劇場イベント(出番の前) ----
for i in ["28","劇-01"]: add(i,"theater-pre")
add("劇-03","theater-pre",once=True)
# ---- 劇場イベント(出番の後) ----
for i in ["02","03","04","05","17","24","25","劇-05","小-01","小-02"]: add(i,"theater-post")
add("01","theater-post",w=W01)   # 先輩芸人のアドバイス(2027-01-01)
add("18","theater-post",w=W18,once=True)
add("劇-06","theater-post",w=RARE,teach="中")   # 新橋が中コンボを1つ教える(2026-12-24。もう知っているものも教わる=2026-12-31)
# 劇-02はスべった…(ウケない…を含む)の日だけ出番の後の候補に入り、ほかと同じ重みで抽選(優先しない・2026-12-19ユーザー決定)
add("劇-02","theater-post",cond={"verdict":"suberi"})
# ---- 劇場イベント(条件つき=優先。prioの小さい順に判定) ----
add("劇-04","theater-cond",cond={"minSuberiStreak":4},chance=0.3,prio=1)
# ---- ランダムイベント ----
for i in ["日-02","日-03","日-04","N-05","N-06","13","19","20","10","11","26","14"]: add(i,"random")   # 14はインプットから移した(2026-12-14)
for i in ["日-06","日-07","日-08","日-11","日-12","日-13","日-14","日-15","日-16","日-17","日-18","日-19","日-20"]: add(i,"random")   # 2026-12-14確定の追加分(日-09・日-10は欠番)
for i in ["N-38","N-30","06","15","30"]: add(i,"random",once=True)
add("21","random")                   # 普通の重み(2026-12-14ユーザー決定)
add("07","random",w=WUP)
add("12","random",w=WUP,cond={"minPop":50})   # 島本さんの番組(2026-12-24)。台本の後にミニゲーム(js/story.js の MINI)
for i in ["小-03","小-04"]: add(i,"random")
for i in ["日-21","日-22","日-23","日-24","日-25","日-26"]: add(i,"random")   # 新橋・小倉・美咲(2026-12-14確定)
for i in ["日-27","日-29","日-30"]: add(i,"random")   # 人気が増減するもの(2026-12-17確定。日-28・日-31は欠番)
for i in ["日-32","日-33","日-34","日-35","日-36","日-37"]: add(i,"random")   # 既存の素材だけで作ったもの(2026-12-21確定)
for i in ["日-38","日-40","日-41","日-42"]: add(i,"random")   # 2026-12-21確定(日-39は欠番)
add("日-47","random",w=WUP)   # 小倉と大喜利(2026-12-23確定。日-43〜日-46は欠番)。台本の後にミニゲーム(js/story.js の MINI)
add("補","random",once=True)   # 師匠の背中(2026-12-25)
for i in ["日-51","日-52","日-53","日-54","日-55"]: add(i,"random")   # 特殊能力のイベント(2026-12-25確定。日-54・日-55=汎用)
for i in ["日-56","日-57","日-58","日-59","日-61","日-62","日-64","日-65",
          "日-66","日-68","日-69","日-70","日-71","日-72",
          "日-73","日-74","日-76","日-77","日-79",
          "日-81","日-82","日-83","日-84","日-85","日-86",
          "日-87","日-89","日-91","日-92","日-97","日-98","日-99","日-102","日-104","日-106","日-94","日-107","日-109","日-111"]: add(i,"random")   # 2026-12-30・31確定、日-111は2027-01-01確定(日-60・日-63・日-67・日-75・日-78・日-80は却下)
# 掘り下げチェーン(各話1回・前の話を見たあとだけ)
add("倉-1","random",w=CH1,once=True)
add("倉-2","random",w=CHAIN_NEXT,once=True,cond={"seen":"倉-1"})
add("倉-3","random",w=CHAIN_NEXT,once=True,cond={"seen":"倉-2"})
add("倉-4","random",w=CHAIN_NEXT,once=True,cond={"seen":"倉-3"})
add("橋-1","random",w=CH1,once=True,cond={"noHonban":True})
add("橋-2","random",w=CHAIN_NEXT,once=True,cond={"seen":"橋-1"})
add("橋-3","random",w=CHAIN_NEXT,once=True,cond={"seen":"橋-2"})
add("橋-4","random",w=CHAIN_NEXT,once=True,cond={"seen":"橋-3"})
# 審査員に教わるチェーン(各話1回・前の話を見たあとだけ・2026-12-24)。2年目の決勝の審査員に本人がいた3年目だけ候補に入る
add("多-1","random",w=JUDGE1,once=True,cond={"judged":"tamagawa"})
add("多-2","random",w=CHAIN_NEXT,once=True,cond={"seen":"多-1"})
add("多-3","random",w=CHAIN_NEXT,once=True,cond={"seen":"多-2"},teach="奇想天外")
add("朝-1","random",w=JUDGE1,once=True,cond={"judged":"asahi"})
add("朝-2","random",w=CHAIN_NEXT,once=True,cond={"seen":"朝-1"})
add("朝-3","random",w=CHAIN_NEXT,once=True,cond={"seen":"朝-2"},teach="本格しゃべくり")
add("北-1","random",w=JUDGE1,once=True,cond={"judged":"kitamura"})
add("北-2","random",w=CHAIN_NEXT,once=True,cond={"seen":"北-1"})
add("北-3","random",w=CHAIN_NEXT,once=True,cond={"seen":"北-2"},teach="演技派コント")
# 金の特殊能力をもらうチェーン(2026-12-25)。審査員に教わるチェーンと同じ形(各話1回・前の話を見たあとだけ・2年目の決勝の審査員に本人がいた3年目だけ)
for c,judge in (("鵠","kugenuma"),("島","shimamoto"),("綿","watanuki"),("梅","umeda")):
    add(c+"-1","random",w=JUDGE1,once=True,cond={"judged":judge})
    for k in (2,3): add("%s-%d"%(c,k),"random",w=CHAIN_NEXT,once=True,cond={"seen":"%s-%d"%(c,k-1)})
# ---- コマンドに結びつくイベント ----
for i in ["B-01","B-02","B-03"]: add(i,"cmd:baito")
for i in ["稽-01","稽-02","稽-03","N-22","休-03"]: add(i,"cmd:awase")   # 休-03 余白の落書き: 2027-01-01 ユーザー指示で「休む」から移した(番号はそのまま)
# 稽-03・休-02・休-03・入-01〜04 は2026-12-22確定
add("29","cmd:awase",once=True)
for i in ["休-01","休-02","N-19"]: add(i,"cmd:rest")
add("09","cmd:input",cond={"minPop":30})
for i in ["入-01","入-02","入-03","入-04","入-05","入-06","入-07","入-08","入-09","入-10"]: add(i,"cmd:input")
for n in range(1,13): add("遊-%02d"%n,"cmd:asobi")
# ---- 連動(抽選しない) ----
add("日-05","linked",after="21",chance=0.5)   # 21の次の週に50%(2026-12-14ユーザー決定)
scripts=json.load(open(sys.argv[1],encoding="utf-8"))
miss=[k for k in ev if k not in scripts]
assert not miss, miss
json.dump(ev,open(sys.argv[2],"w",encoding="utf-8"),ensure_ascii=False,indent=2)
open(sys.argv[2],"a",encoding="utf-8").write("\n")
from collections import Counter
print(len(ev), Counter(d["pool"] for d in ev.values()))
