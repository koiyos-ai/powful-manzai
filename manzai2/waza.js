/* 新しい漫才プレイ: 叩き方を増やす(02_MANZAI_PLAY §4.11「叩き方」)。
   2026-12-26 ユーザー「いったん作ってみて。よくなければ戻します」。
   戻すときは、下の表のその行を false にする。全部 false なら、第1段と同じ譜面・同じ札になる。
   譜面と判定の土台は core.js(今の漫才プレイと同じ文)。ここは、その譜面をタグごとに書きかえ、
   「叩かない札(間)」と「離す札(ため)」の判定だけを足す。点の式は書かない(どの札も core.js の judgeNote に渡す) */
const WAZA={
  size:true,    // 札の大きさ: 大・中・小の差をはっきりさせ、叩く丸も札に合わせて変える
  ma:true,      // 間: 叩かずに待つ
  iiai:true,    // 言い合い(持論フリ): 1枚の札が二人の間を行き来する
  kuike:true,   // 食い気味(例えツッコミ): 1枚目が半拍早く割り込む
  swap:true,    // 入れかわり(裏切りのボケ・オチ): 最後の札が、直前で消えて反対側から来る
  tame:true,    // ため(誇張ボケ・回収オチ): 押してためて、離すタイミングで決める
};

/* ---- 譜面 ----
   足した印: waza=叩き方の名前(振り付けの表の名前) / rally=言い合いの何回目か / cut=食い気味 / swap=入れかわり / charge=ためるために押す札
   足した種類: type "wait"=叩かない札 / "release"=離す札 */
function wazaChart(neta){
  const base=buildChart(neta), out=[];
  neta.forEach((part,pi)=>{
    const m=base.filter(n=>n.partIdx===pi), b=(INTRO_MEASURES+pi)*MEASURE_BEATS, put=(beat,o)=>out.push(Object.assign({},m[0],{beat:b+beat,type:"tap",isBack:false},o));
    const busy=!WAZA.tame&&base.some(n=>n.partIdx===pi-1&&n.type==="hold");   // 前の小節の終わりまで長押しがあるときは、割り込めない(「ため」は3拍目で離すので割り込める)
    if(WAZA.iiai&&part.tag==="持論") [0,1,1.5,2].forEach((t,i)=>put(t,{waza:"言い合い",rally:i}));
    else if(WAZA.kuike&&part.tag==="例え"&&!busy) [-.5,1,2].forEach((t,i)=>put(t,{waza:"食い気味",cut:i===0}));
    else if(WAZA.tame&&m.some(n=>n.type==="hold")){ put(0,{waza:"ため"}); put(1,{waza:"ため"}); put(2,{waza:"ため",charge:true}); put(3,{waza:"ため",type:"release"}); }
    else m.forEach(n=>{ if(WAZA.ma&&n.type==="rest") n.type="wait"; if(WAZA.swap&&n.isBack&&part.tag==="裏切り") n.swap=true; out.push(n); });
  });
  return out.concat(base.filter(n=>n.partIdx<0)).sort((x,y)=>x.beat-y.beat);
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
