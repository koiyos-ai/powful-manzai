/* 新しい漫才プレイ: パーツごとの叩き方(02_MANZAI_PLAY §4.11「叩き方」)。
   どのパーツに何を付けるかは、下の表 TATAKI だけで決まる(2026-12-27 ユーザー決定)。変えるときは、この表を直す。
   判定の土台は core.js(今の漫才プレイと同じ文)。ここは、譜面を作りかえ、「叩かない札(間)」と「離す札(ため)」の判定だけを足す。
   点の式は書かない(どの札も core.js の judgeNote に渡す) */
const TATAKI={
  "ツカミ/自己紹介":"タップ",   "ツカミ/ギャグ":"間",
  "フリ/日常":"連打",           "フリ/説明":"長押し",       "フリ/持論":"言い合い",   "フリ/妄想":"裏拍",
  "ボケ/あるある":"言い合い",   "ボケ/誇張":"ため",         "ボケ/裏切り":"入れかわり", "ボケ/動き":"連打",     "ボケ/ひねり":"裏拍",
  "ツッコミ/直球":"食い気味",   "ツッコミ/例え":"長押し",   "ツッコミ/ノリ":"連打",   "ツッコミ/説明":"間",   "ツッコミ/スカシ":"間と裏拍",
  "オチ/回収":"ため",           "オチ/裏切り":"入れかわり",
};
/* 叩き方ごとの1小節。[拍, 印]。
   印: rally=言い合いの何回目か / cut=食い気味 / swap=入れかわり / charge=ためるために押す札 / isBack=裏拍
   種類: type "tap" "roll"=連打 "hold"=長押し "wait"=叩かない札 / "release"=離す札 */
const PATTERN={
  "タップ":     [[0],[1],[2]],
  "間":         [[0],[1,{type:"wait"}],[2]],
  "間と裏拍":   [[0,{type:"wait"}],[1.5,{isBack:true}]],
  "裏拍":       [[0],[1.5,{isBack:true}],[2]],
  "連打":       [[0],[1,{type:"roll",rollBeats:2,rollNeed:6,rollCount:0}],[3]],
  "長押し":     [[0],[1,{type:"hold",holdBeats:1}],[3]],
  "言い合い":   [0,1,1.5,2].map((t,i)=>[t,{rally:i}]),
  "食い気味":   [[-.5,{cut:true}],[1],[2]],
  "入れかわり": [[0],[1],[2.5,{isBack:true,swap:true}]],
  "ため":       [[0],[1],[2,{charge:true}],[3,{type:"release"}]],
};
const FIN=46;           // 締めの札の拍。今の漫才プレイ(48)より2拍早い。次の48は曲の最後の一打で、おじぎが重なる
const WAZA={on:true};   // false にすると、今の漫才プレイと同じ譜面(tools/manzai2/check_same.js が、点が同じか比べるのに使う)
function wazaChart(neta){
  const base=buildChart(neta); if(!WAZA.on) return base;
  const out=base.filter(n=>n.partIdx<0).map(n=>({...n,beat:FIN}));   // 締め(もうええわ！)
  neta.forEach((part,pi)=>{
    const m=base.find(n=>n.partIdx===pi), way=TATAKI[part.kind+"/"+part.tag]||"タップ";
    PATTERN[way].forEach(([t,o])=>out.push({beat:(INTRO_MEASURES+pi)*MEASURE_BEATS+t,type:"tap",isBack:false,kind:m.kind,size:m.size,tag:m.tag,pow:m.pow,partIdx:pi,accent:m.accent,waza:way,...o}));
  });
  return out.sort((x,y)=>x.beat-y.beat);
}

/* ---- 札を分ける ----
   G.all=全部の札(絵に使う) / G.notes=core.js が判定する札 / G.wait=間 / G.rel=離す札 */
function wazaSplit(){
  G.all=G.notes; G.wait=G.all.filter(n=>n.type==="wait"); G.rel=G.all.filter(n=>n.type==="release");
  G.notes=G.all.filter(n=>n.type!=="wait"&&n.type!=="release");
  G.rel.forEach(r=>{ r.press=G.all.find(n=>n.charge&&n.partIdx===r.partIdx); r.press.rel=r; });
  G.wait.forEach(w=>{ const n=G.all[G.all.indexOf(w)+1]; w.until=n.beat-.3; });   // 次の札の少し前まで、舞台を止めておく
}

/* ---- 判定 ---- */
const timeOf=nt=>G.t0+nt.beat*G.spb+userOffsetMs/1000;
const relWin=()=>noteWin({size:"L"});                              // 離すのは叩くより合わせにくいので、幅はいつも大の札と同じにする
const holding=()=>G.notes.some(n=>n.holding&&!n.judged)||G.rel.some(r=>r.held&&!r.judged);

function wazaTap(now){
  if(!G||G.finished) return;
  // 間: いちばん近い札が「間」なら、待てずに叩いてしまった=ズレた
  const w=G.wait.find(n=>!n.judged&&Math.abs(now-timeOf(n))<=noteWin(n).bad);
  if(w){ const d=Math.abs(now-timeOf(w)); if(!G.notes.some(n=>!n.judged&&n.type!=="roll"&&Math.abs(now-timeOf(n))<=d)){ judgeNote(w,"bad"); return; } }
  // ため: 押しそこねても(シーンのあとでも)、離す所までに押せば、離すほうは間に合う
  const r=G.rel.find(n=>!n.judged&&!n.held&&n.press.judged&&now<timeOf(n)-.05&&now>timeOf(n.press));
  if(r){ r.held=true; holdStartEffect(r.press,"bad"); return; }
  tapAt(now);
}
function wazaRelease(now){
  if(!G||G.finished) return;
  releaseAt(now);
  G.rel.forEach(r=>{ if(r.judged||!r.held) return; const d=Math.abs(now-timeOf(r)), w=relWin(); judgeNote(r,d<=w.perfect?"perfect":d<=w.good?"good":"bad"); });   // 早すぎても「ズレた」
}
function wazaSettle(now){
  if(!G||G.finished) return;
  settle(now);
  G.wait.forEach(n=>{ if(!n.judged&&now>timeOf(n)+noteWin(n).good) judgeNote(n,"perfect"); });                     // 待てた
  G.rel.forEach(r=>{ if(!r.judged&&now>timeOf(r)+relWin().bad) judgeNote(r,r.held?"bad":"miss"); });                 // 離すのが遅すぎた / 押していない
}
