/* 新しい漫才プレイ: 進行・札・二人の振り付け・最初と結果の画面。
   譜面・判定・採点は core.js(今の漫才プレイと同じ文)。舞台の絵は stage.js、音は sound.js。
   決めたことは 02_MANZAI_PLAY §4.11 */
const $=id=>document.getElementById(id);
const sec=()=>performance.now()/1000;
if(HONBAN && typeof HONBAN.debugSkip==="number") location.replace("../manzai-play.html");   // 【デバッグ】出番スキップは、今の漫才プレイが受け持つ

/* =========================================================================
   だれの札か・振り付け
   ========================================================================= */
// ツッコミは主人公、ボケは矢田(2026-12-26ユーザー決定)。フリ=主人公 / オチ・ツカミのギャグ=矢田 / 自己紹介とフィナーレ=二人
function ownerOf(nt){
  if(nt.partIdx<0 || (nt.kind==="ツカミ"&&nt.tag!=="ギャグ")) return "both";
  return nt.kind==="ツッコミ"||nt.kind==="フリ" ? "hero" : "yada";
}
/* 札1枚ごとの [主人公, 矢田, 動きの大きさ]。1つの書き方は「ポーズ 顔 動き」(stage.js の act)。
   ポーズの最後の I=相方のほうの手 / O=外がわの手。顔の - は立ち姿の顔のまま */
const CHO={
  "ツカミ/自己紹介":[["upO warai hop","base relax nod"],["base relax nod","upO warai hop"],["banzai warai jump","banzai warai jump"]],
  "ツカミ/ギャグ":  [["base odoroki lean","reachI warai hop"],["base katamayu still","base relax still"],["base warai lean","banzai odoroki jump"]],
  "フリ/日常":      [["base relax nod","base - nod"],["lowI relax talk","base - nod"],["lowO warai talk","base relax nod"]],
  "フリ/説明":      [["sideO relax talk","base - nod"],["base relax nod","base - still"],["reachI relax talk","base relax nod"]],
  "フリ/持論":      [["lowI shinken talk","base - nod"],["sideI shinken talk","base odoroki lean",.8],["upI tsukkomi chop","base odoroki lean",1.2]],
  "フリ/妄想":      [["upO relax hop","base - nod"],["base relax still","base relax nod"],["banzai warai jump","base odoroki lean"]],
  "ボケ/あるある":  [["base - nod","lowI - talk"],["base - nod","lowO - talk"],["base katamayu lean","reachO warai hop"]],
  "ボケ/誇張":      [["base - nod","lowI - talk"],["base katamayu still","sideI shinken talk"],["base katamayu lean","reachI shinken hop"],["base odoroki lean","banzai odoroki grow"]],
  "ボケ/裏切り":    [["base - nod","lowI - talk"],["base - nod","lowO - talk"],["base odoroki lean","upI warai spin",1.2]],
  "ボケ/動き":      [["base - nod","sideI - hop"],["base katamayu still","up warai shake"],["base odoroki lean","banzai warai jump"]],
  "ボケ/ひねり":    [["base - nod","lowI shinken talk"],["base katamayu still","base relax spin"],["base katamayu lean","upO warai hop"]],
  "ツッコミ/直球":  [["sideI tsukkomi chop","base odoroki hit",.7],["sideI tsukkomi chop","base odoroki hit",1],["sideI tsukkomi chop","base suberi hit",1.4]],
  "ツッコミ/例え":  [["upO shinken talk","base - nod"],["reachO katamayu talk","base relax nod"],["sideI tsukkomi chop","base odoroki hit",1.3]],
  "ツッコミ/ノリ":  [["upO warai hop","upO warai hop"],["up warai shake","up warai shake"],["sideI tsukkomi chop","base odoroki hit",1.6]],
  "ツッコミ/説明":  [["sideI shinken talk","base relax nod"],["base katamayu still","base - still"],["sideI tsukkomi chop","base odoroki hit",1.3]],
  "ツッコミ/スカシ":[["base relax away","upI odoroki still"],["lowI katamayu talk","base suberi koke",1.1]],
  "オチ/裏切り":    [["base - nod","lowI - talk"],["base katamayu nod","lowO shinken talk"],["base odoroki hit","upI warai spin",1.5]],
  "オチ/回収":      [["base - nod","lowI - talk"],["base katamayu still","sideI shinken talk"],["base odoroki lean","reachI shinken hop"],["base odoroki lean","banzai odoroki grow"]],
};
const FINALE=["sideI tsukkomi chop","base odoroki hit",1.9];
const choOf=nt=>nt.partIdx<0 ? FINALE : ((CHO[nt.kind+"/"+nt.tag]||CHO[nt.kind+"/"+TAG_FALLBACK[nt.kind]]||[])[nt.k]||["base - nod","base - nod"]);
const swing=(spec,n)=>spec.replace(/^up /,n%2?"upI ":"upO ");   // 連打: 叩くたびに左右の手を入れかえる

/* =========================================================================
   core.js が呼ぶ名前。今の漫才プレイでは1つずつの演出。ここでは react() がまとめて受け持つ
   ========================================================================= */
function sfxTap(){} function sfxMiss(){} function sfxLaugh(){} function spawnSparks(){} function bounceAudience(){}
function actBoke(){} function showBurst(){} function spawnLaughPops(){}
let stamp={txt:"",cls:"",n:0};
function showJudge(txt,cls){ stamp={txt,cls,n:0}; }
function showCombo(n){ stamp.n=n; }
let hitOff=0;
function flashTarget(){ $("hit").classList.add("on"); hitOff=sec()+.09; }

const RM=window.matchMedia&&matchMedia("(prefers-reduced-motion:reduce)").matches;   // 端末で「動きを減らす」を選んでいる人には、揺れと光を出さない
const kick=(z,s)=>{ if(!RM) Stage.kick(z,s); }, lines=(...a)=>{ if(!RM) Stage.lines(...a); };
const quiet=()=>!!(HONBAN&&(HONBAN.forceSuberi||HONBAN.freezeTemp));   // 解散危機の沈黙中の出番: 客は笑わない・二人も笑わない
const other=w=>w==="hero"?"yada":"hero";

// 二人を動かす。mul=大きさの倍率
function pair(nt,mul,keep,n){
  const c=choOf(nt), now=sec(), m=(c[2]||1)*mul;
  Stage.act("hero",swing(c[0],n||0),m,now,keep); Stage.act("yada",swing(c[1],(n||0)+1),m,now,keep);
  if(/ chop$/.test(c[0]) && mul>.8){   // ツッコミが当たった
    const x=Stage.V.W/2+18, y=Stage.FY-62;
    Stage.impact(now,x,y,13+7*m); kick(.012+.014*m,1.6*m);
    if(m>=1.25) lines(now,x,y,74,.22);
  }
}
// 連打を1回叩いた
function rollHitEffect(nt){
  const n=nt.rollCount, full=n>=nt.rollNeed;
  Sound.tap(nt.kind,full?"perfect":"good"); pair(nt,.8,.4,n); laughFor(nt,.55);
  puff(nt.kind); kick(.006,.8);
  if(nt.cnt) nt.cnt.textContent=n<nt.rollNeed?n+"/"+nt.rollNeed:n+"!";
}
// 長押しを押し始めた: 押しているあいだ、だんだん大きくなる
function holdStartEffect(nt){ Sound.tap(nt.kind,nt.holdStartJudge); pair(nt,1,3); puff(nt.kind); nt.els.forEach(e=>e.classList.add("busy")); Stage.zoom(nt.kind==="オチ"?1.26:1.12,.62,.5,3); }

/* =========================================================================
   判定が出たとき
   ========================================================================= */
const LAUGH={"フリ":.30,"ツカミ":.55,"ボケ":.62,"ツッコミ":.72,"オチ":.95};   // 笑いの大きさ(札の種類ごと)
function laughFor(nt,k,big){
  if(quiet()) return;
  const fin=nt.partIdx<0, lv=fin?k:Math.min(1,LAUGH[nt.kind]*(.6+.4*G.temp/100)*k);
  Sound.laugh(lv,big); Stage.laugh(lv*.9);
  if(lv>.3) waha(fin?5:lv>.6?3:2, fin);
}
function react(nt,j){
  const now=sec(), who=ownerOf(nt), fin=nt.partIdx<0, last=nt.k===nt.n-1, held=nt.type==="hold"||nt.type==="roll";
  nt.t=now;
  nt.els.forEach(e=>e.classList.add(j==="miss"?"lost":"got"));
  showStamp(who);
  if(j==="miss"){ sceen(nt,who,now); return; }
  if(fin){ finale(nt,j,now); return; }
  if(!held) Sound.tap(nt.kind,j);
  puff(nt.kind,j);
  if(j==="bad"){   // ズレた: 言った方がつまずく。相方は「ん?」
    const w=who==="both"?"yada":who, o=other(w);
    Stage.act(w,"base suberi stumble",1,now,.6); Stage.act(o,"base "+(o==="hero"?"katamayu":"odoroki")+" still",1,now,.6);
    if(nt.type==="hold") Stage.act(w,"base suberi koke",1,now,.7);
    return;
  }
  const good=j==="good";
  if(nt.type==="hold"){   // 押しきった: 大きくなった体を、ドンと決める
    Stage.act("yada","banzai warai jump",good?.7:1.25,now,.8); Stage.act("hero","base odoroki hit",good?.5:1,now,.8);
    if(!good){ const x=Stage.pt("yada"); lines(now,x,Stage.FY-110,96,.3); Stage.bits(now,x,Stage.FY-150,18,["#ffce2b","#ff7a5c","#fff"]); }
    Sound.tap(nt.kind,j); kick(good?.02:.05,good?1:3.5);
  }
  else if(nt.type!=="roll") pair(nt,good?.6:1,last?.75:.62);
  if(!good && last && !held && nt.kind!=="フリ"){ const x=who==="both"?Stage.V.W/2:Stage.pt(who); Stage.bits(now,x,Stage.FY-150,10,["#ffce2b","#fff"]); }
  laughFor(nt,(last?1:.62)*(good?.5:1),last&&!good);
}
// シーン: 二人とも固まる。明かりが落ちて、客席が静まる
function sceen(nt,who,now){
  Sound.miss(); Sound.hush(); Stage.calm();
  const w=who==="both"?"yada":who;
  Stage.act(w,"base suberi "+(nt.partIdx<0?"koke":"still"),1,now,.9); Stage.act(other(w),"base suberi still",1,now,.9);
  Stage.sweat(now,w); hushTill=now+.55;
}
let hushTill=0;
// 締めの一撃: 主人公のツッコミ → 半拍あとに二人でバンザイ → おじぎ
function finale(nt,j,now){
  const ok=j==="perfect", k=ok?1:j==="good"?.75:.4;
  Sound.finale(); pair(nt,k>.7?1:.6,.5); puff("オチ",j);
  if(!RM) Stage.flash(ok?.75:.35);
  kick(.06*k,5*k); lines(now,Stage.V.W/2,Stage.FY-100,100,.4);
  G.fin=true;
  at(48.5,()=>{ const t=sec(), sad=j==="bad"; if(quiet()) return;   // 口もきかない舞台では、二人で喜ばない
    if(sad){ Stage.act("hero","base katamayu still",1,t,1); Stage.act("yada","base suberi koke",1,t,1); return; }
    ["hero","yada"].forEach(w=>Stage.act(w,"banzai warai jump",1.2,t,1.1));
    for(let i=0;i<4;i++) Stage.bits(t,Stage.V.W*(.14+.24*i),Stage.FY-170,12,["#ffce2b","#ff5252","#34a6ff","#fff","#3ccf6e"]);
  });
  laughFor(nt,ok?1:j==="good"?.75:.35,true);
}
const evs=[];
const at=(beat,f)=>evs.push({beat,f});   // その拍になったら1回だけ動かす

/* =========================================================================
   文字と小さな光
   ========================================================================= */
// 判定の文字は、しゃべっている方の頭の上に出す
function showStamp(who){
  const e=$("judge"), v=Stage.V, dx=who==="both"?0:(who==="hero"?-1:1)*Stage.CX*v.k*.82;
  e.className=stamp.cls; e.textContent=stamp.txt; if(stamp.n>1){ const s=document.createElement("small"); s.textContent=stamp.n+" れんぞく!"; e.append(s); }
  const w=e.offsetWidth, x=Math.max(6,Math.min(v.w-w-6,v.w/2+dx-w/2)), y=Math.max(40,(Stage.FY-196)*v.k-e.offsetHeight);
  e.style.left=x+"px"; e.style.top=y+"px"; e.classList.add("on");
}
const KC={"ツカミ":"#b06bff","フリ":"#34a6ff","ボケ":"#ffce2b","ツッコミ":"#ff7a5c","オチ":"#3ccf6e"};
function add(box,tag,cls,ms){ const e=document.createElement(tag); e.className=cls; $(box).append(e); setTimeout(()=>e.remove(),ms); return e; }
function puff(kind,j){
  const c=j==="bad"?"#8fa3d8":KC[kind]; add("lane","div","pop",300).style.setProperty("--c",c);
  if(j==="perfect"&&!quiet()) for(let i=0;i<8;i++){ const a=i*Math.PI/4+Math.random()*.5, r=54+Math.random()*30, e=add("lane","div","chip",360); e.style.setProperty("--c",i%2?"#fff":c); e.style.setProperty("--x",Math.cos(a)*r+"px"); e.style.setProperty("--y",Math.sin(a)*r+"px"); }
}
// 客席の「ワハハ」。横に5つの置き場所を順番に使い、文字どうしが重ならないようにする
let wahaI=0, wahaT=0;
function waha(n,all){
  const now=sec(), W=["ワハハ","アハハ","ハハッ","ドッ"], h=$("waha").clientHeight; if(!all&&now<wahaT) return; wahaT=now+.38;
  for(let i=0;i<n;i++){ const k=(wahaI+=2)%5, e=add("waha","span","",900); e.textContent=W[Math.random()*W.length|0]; e.style.left=(2+k*19.5+Math.random()*3)+"%"; e.style.top=(.10+(k%2)*.22+Math.random()*.08)*h+"px"; e.style.setProperty("--r",(Math.random()*20-10)+"deg"); }
}
// コンボのテロップ。同時に成立したら1枚ずつ(1枚1.45秒。今の漫才プレイと同じ)
const tq=[]; let tbusy=false;
function showComboBanner(c){ tq.push(c); telop(); }
function telop(){
  if(tbusy||!tq.length) return; tbusy=true; const c=tq.shift(), e=document.createElement("div"), s=document.createElement("small");
  e.className="tl "+(c.tier==="役満"?"y":c.tier==="中"?"m":"s"); s.textContent=c.tier==="役満"?"役満":c.tier+"コンボ"; e.append(s,"「"+ComboBook.label(c.name)+"」");
  $("telop").replaceChildren(e);
  if(!quiet()&&G&&!G.finished){ Stage.laugh(c.tier==="役満"?.6:.25); if(c.tier==="役満") kick(.03,2.5); }
  setTimeout(()=>{ e.remove(); tbusy=false; telop(); },1450);
}
function heatColor(t){ return t<30?"#34a6ff":t<55?"#ffce2b":t<75?"#ff9a3c":"#ff5252"; }
function renderHeat(up){
  const t=G?G.temp:0, on=Math.round(t/10), m=$("meter"); m.style.setProperty("--c",heatColor(t));
  [...m.children].forEach((s,i)=>s.classList.toggle("on",i<on)); Stage.heat=t;
  if(up){ const h=$("heat"); h.classList.remove("up"); void h.offsetWidth; h.classList.add("up"); }
}

/* =========================================================================
   札。話す方の側から流れてきて、まん中の丸に重なる(二人の札は、左右から半分ずつ来て1枚になる)
   ========================================================================= */
const SIZE={L:[68,68],M:[60,60],S:[50,52]};   // 札の幅と高さの上限(px)
let bl=60;                                     // 1拍で進む距離(px)
function buildCards(){
  document.querySelectorAll(".card").forEach(e=>e.remove());
  const W=Stage.V.w, low=Math.min(1,Stage.V.lane/126); bl=(W/2+34)/LANE_TRAVEL_BEATS;
  G.notes.forEach((nt,i)=>{
    const prev=G.notes[i-1], next=G.notes[i+1], fin=nt.partIdx<0, who=ownerOf(nt);
    nt.k=prev&&prev.partIdx===nt.partIdx?prev.k+1:0; nt.n=fin?1:G.partNotes[nt.partIdx]; nt.side=who==="hero"?-1:1;
    // となりの札との間より広くしない(半拍しか離れていない裏の札は、上へずらして重ねる)
    const gap=Math.min(prev?nt.beat-prev.beat:9,next?next.beat-nt.beat:9), long=nt.type==="roll"||nt.type==="hold";
    let [w,h]=SIZE[nt.size]; if(fin){ w=104; h=78; }
    w=Math.min(w,Math.max(gap*bl-5,nt.isBack?46:40)); if(nt.isBack&&gap<1){ h=44; } h*=low;
    nt.w=w; nt.y=nt.isBack&&gap<1?-26*low:0;
    const cls="card "+KIND_CLASS[nt.kind]+(nt.type==="rest"?" rest":"")+(nt.isBack?" back":"")+(nt.accent?" gold":"");
    const mark=nt.type==="rest"?"間":nt.isBack?"裏":nt.type==="roll"?"連打!!":nt.type==="hold"?"押しっぱなし":"";
    const tag=nt.tag, f=Math.min(fin?21:nt.size==="L"?19:nt.size==="M"?17:15,Math.floor((w-9)/tag.length)), face=`<small>${fin?"":nt.kind}</small><b>${tag}</b>`;
    const mk=(c,html)=>{ const e=document.createElement("div"); e.className=c; e.innerHTML=html; e.style.setProperty("--w",w+"px"); e.style.setProperty("--h",h+"px"); e.style.setProperty("--f",Math.max(9,f)+"px"); $("lane").append(e); return e; };
    if(who==="both"&&!long) nt.els=["l","r"].map(s=>mk(cls+" half "+s,`<div>${face}</div>`));
    else{
      nt.els=[mk(cls+(long?" long "+nt.type+(nt.side<0?" l":" r"):""),(mark?`<i>${mark}</i>`:"")+`<div>${long?`<p>${face}</p>`:face}</div>`)];
      if(long){ nt.len=nt.type==="roll"?nt.rollBeats:nt.holdBeats; nt.pad=next&&next.beat-nt.beat<=nt.len?(SIZE[next.size]?Math.min(SIZE[next.size][0],bl-5):60)/2+5:0; }
      if(nt.type==="roll") nt.cnt=nt.els[0].querySelector("small");
    }
  });
}
function drawCards(beat,now){
  let next=null;
  G.notes.forEach(nt=>{
    const d=nt.beat-beat, show=nt.judged?now-nt.t<.15:d<=LANE_TRAVEL_BEATS+.05, long=nt.len>0;
    if(show!==nt.on){ nt.on=show; nt.els.forEach(e=>{ e.style.visibility=show?"visible":"hidden"; }); }
    if(!show) return;
    if(!nt.judged&&d>0&&(!next||nt.beat<next.beat)) next=nt;
    if(nt.judged&&!long) return;                       // 当たった札は、その場で消える
    const x=Math.max(long||nt.els.length===2?0:-99,d)*bl;   // 長い札の頭と、左右から来る札は、まん中で止まる
    if(nt.els.length===2){ nt.els[0].style.transform=`translate(${-x-nt.w/2}px,0)`; nt.els[1].style.transform=`translate(${x}px,0)`; return; }
    const e=nt.els[0];
    if(long){ const w=nt.w/2+Math.max(nt.w/2,(d+nt.len)*bl-x-nt.pad); e.style.width=w+"px"; e.style.transform=`translate(${nt.side>0?x-nt.w/2:-x+nt.w/2-w}px,0)`; if(nt.type==="roll"&&d<.1) e.classList.add("busy"); }
    else e.style.transform=`translate(${nt.side*x-nt.w/2}px,${nt.y}px)`;
    if(nt.type==="rest") e.style.opacity=d<1&&d>0?.55+.45*Math.abs(Math.cos(d*Math.PI*2)):1;
  });
  // 次の札までの合図: 輪が1拍かけて縮み、丸とぴったり重なったときが叩くとき
  const r=$("ring"), d=next?next.beat-beat:9;
  if(d<1){ r.style.opacity=.15+.75*(1-d); r.style.transform=`scale(${1+.85*d})`; } else r.style.opacity=0;
}

/* =========================================================================
   カメラと光。だれが話しているかで、少しだけ寄る
   ========================================================================= */
const OCHI=11*4-4, TAME=11*4;      // オチの小節の頭(拍40)・そのあとの、何もない小節の頭(拍44)
function direct(beat,now){
  const Z=Stage.zoom, part=Math.floor(beat/4)-INTRO_MEASURES;
  Stage.dark=now<hushTill?.34:beat>=TAME&&beat<48?.10+.11*(beat-TAME):0;
  if(beat<8||G.finished){ Stage.talk(null); Z(1); return; }
  if(beat>=48){ if(G.fin){ Stage.talk("both"); Z(1,.5,.5,14); } else { Stage.talk(null); Z(1,.5,.5,3); } return; }
  if(beat>=TAME){ Stage.talk("both"); Z(1.16+.05*(beat-TAME),.5,.56,4); return; }
  const nt=G.notes.find(n=>n.partIdx===part); if(!nt) return;
  const who=ownerOf(nt), x=who==="hero"?.34:who==="yada"?.66:.5; Stage.talk(who);
  if(G.notes.some(n=>n.holding&&!n.judged)) return;     // 長押しのあいだは holdStartEffect の寄りのまま
  if(beat>=OCHI) Z(1.03+.045*(beat-OCHI),.60,.52,4); else Z(1.035,x,.6,5);
}
// 札を叩く半拍前に、話す方が少ししゃがむ(二人を見ていてもタイミングが取れるように)
function ready(beat){
  const r={hero:0,yada:0};
  G.notes.forEach(nt=>{ if(nt.judged||nt.type==="rest") return; const d=nt.beat-beat; if(d>0&&d<.5){ const v=1-d/.5, w=ownerOf(nt); if(w!=="yada") r.hero=Math.max(r.hero,v); if(w!=="hero") r.yada=Math.max(r.yada,v); } });
  Stage.D.hero.ready=r.hero; Stage.D.yada.ready=r.yada;
}

/* =========================================================================
   進行
   ========================================================================= */
let busy=false, holdPtr=null, clock=0, clockAt=0;
const LAG=.07;                      // 指が触れたことは、少し遅れてページに届く。見のがしは、その分だけ待ってから決める(判定の幅は変わらない)
const beatOf=t=>(t-G.t0-userOffsetMs/1000)/G.spb;
async function start(songKey){
  if(busy) return; busy=true; $("msg").textContent=""; Sound.open();
  const c=actx, w=setTimeout(()=>{ $("msg").textContent="音を読み込み中…"; },300);
  try{ await Sound.song(songKey); await Promise.race([Sound.laughs(),new Promise(r=>setTimeout(r,4000))]); }
  catch(e){ $("msg").textContent="音源ファイルの読み込みに失敗しました。\n"+SONGS[songKey].file+" が同じ場所にあるか確認してください。\n"+e.message; clearTimeout(w); busy=false; return; }
  clearTimeout(w); busy=false; $("msg").textContent=""; if(actx!==c||document.hidden) return;
  const neta=getNeta(songKey), chart=buildChart(neta), song=SONGS[songKey];
  G=newGState(songKey,neta,chart,stageStartTemp(),partNotesOf(chart));
  const playStart=actx.currentTime+.3;
  Object.assign(G,{song,spb:60/song.bpm,playStart,t0:Sound.play(songKey,playStart),songDuration:Sound.dur(songKey)});
  G.end=Math.max(G.playStart+G.songDuration+.2,G.t0+52.4*G.spb);   // 曲が終わったあと、笑いとおじぎの分だけ待って結果へ
  $("title").hidden=$("result").hidden=true; $("heat").hidden=$("lane").hidden=false; $("telop").replaceChildren(); tq.length=0;
  Stage.reset(); Stage.silent=quiet(); renderHeat(); buildCards(); evs.length=0; hushTill=0; holdPtr=null; clockAt=0;
  // 出てくる: 矢田が先、主人公が後。袖から走ってマイクの前へ
  Stage.D.yada.run={b0:-1,b1:2.6,from:Stage.V.W+70}; Stage.D.hero.run={b0:0,b1:3.4,from:-70}; Stage.D.yada.hide=Stage.D.hero.hide=false;
  if(!quiet()) at(3.5,()=>["hero","yada"].forEach(w=>Stage.act(w,"upO warai hop",1,sec(),.7)));
  [["3",4],["2",5],["1",6],["いくで!",7]].forEach(([s,b])=>at(b,()=>count(s,b===7)));
  at(50.5,()=>{ const t=sec(); ["hero","yada"].forEach(w=>Stage.act(w,"base "+(G.fin?"relax":"suberi")+" bow",1,t,1.6)); });
}
function count(s,go){ const e=$("count"); e.textContent=s; e.className=go?"go":""; void e.offsetWidth; e.classList.add("on"); }
function step(){
  const now=Sound.now(), p=sec();
  // 絵の時計: 音の時刻を追いかけながら、なめらかに進める(判定には使わない)
  if(!clockAt||Math.abs(clock+(p-clockAt)-now)>.06) clock=now; else { clock+=p-clockAt; clock+=(now-clock)*.12; } clockAt=p;
  const beat=beatOf(clock);
  G.notes.forEach(nt=>{ if(nt.stabbed) return; const t=G.t0+nt.beat*G.spb; if(t<actx.currentTime+.25){ nt.stabbed=true; if(t>actx.currentTime) Sound.guide(t); } });   // 合図の「コッ」
  settle(now-LAG);
  for(let i=evs.length-1;i>=0;i--) if(evs[i].beat<=beat){ const e=evs.splice(i,1)[0]; e.f(); }
  drawCards(beat,p); direct(beat,p); ready(beat);
  Stage.draw(p,beat,true);
  if(now>G.end) finish();
}
function loop(){
  if(hitOff&&sec()>hitOff){ hitOff=0; $("hit").classList.remove("on"); }
  if(G&&!G.finished) step(); else { const p=sec(); Stage.draw(p,p*1.1,false); }
  requestAnimationFrame(loop);
}
/* ---- 入力 ---- */
function press(e){
  if(!G||G.finished) return; if(e.cancelable) e.preventDefault();
  const t=Sound.now(e.timeStamp), had=G.notes.some(n=>n.holding&&!n.judged);
  settle(t); tapAt(t);
  if(!had&&G.notes.some(n=>n.holding&&!n.judged)) holdPtr=e.pointerId===undefined?"key":e.pointerId;
}
function release(e){ if(!G||G.finished) return; const id=e.pointerId===undefined?"key":e.pointerId; if(id===holdPtr) releaseAt(Sound.now(e.timeStamp)); }   // 長押しは、押し始めた指を離したときだけ
$("tap").addEventListener("pointerdown",press); $("tap").addEventListener("pointerup",release); $("tap").addEventListener("pointercancel",release);
$("tap").addEventListener("contextmenu",e=>e.preventDefault());
addEventListener("keydown",e=>{ if(e.key===" "&&!e.repeat&&G&&!G.finished) press(e); });
addEventListener("keyup",e=>{ if(e.key===" ") release(e); });

/* ---- 最初の画面 ---- */
function showTitle(msg){
  $("title").hidden=false; $("result").hidden=$("heat").hidden=$("lane").hidden=true; $("msg").textContent=msg||"";
  Stage.reset(); Stage.silent=quiet(); Stage.heat=stageStartTemp(); Stage.D.hero.hide=Stage.D.yada.hide=false; Stage.talk(null); Stage.dark=0; Stage.zoom(1);
}
(function(){
  if(HONBAN) $("back").hidden=true;   // 本番は戻れない
  else $("back").addEventListener("click",()=>{ if(history.length>1) history.back(); else location.href="../index.html"; });
  const info=$("info"), off=(k,t)=>{ const b=document.querySelector(".song."+k); b.disabled=true; b.querySelector("span").textContent=t; };
  if(HONBAN){
    if(HONBAN.kind==="award") info.textContent="M-1「"+((HONBAN.round&&HONBAN.round.name)||"本選")+(HONBAN.stage==="final2"?" 最終決戦":HONBAN.stage==="final1"?" ファーストラウンド":"")+"」─ "+(HONBAN.forceStyle?"1本目と別の形式で勝負!":"形式を選んで全力でいけ!");
    else if(HONBAN.kind==="gp") info.textContent="演芸グランプリ ─ 審査員の前で勝負!";
    else{ info.textContent="本番: 劇場出番 ─ 形式は自由。打線で勝負!"; if(HONBAN.freezeTemp){ const s=document.createElement("div"); s.style.color="#9aa6d8"; s.textContent="(相方と口もきかないまま、舞台に立つ……)"; info.append(s); } }
    if(HONBAN.forceStyle) off(HONBAN.forceStyle==="konto"?"shab":"konto","1本目で使用済み");   // 最終決戦の2本目は、1本目と別の形式(01 §6.1)
    if(!hasLineup("konto")) off("konto","コント打線が未編成");
  }else info.textContent=hasLineup("shab")?"育成の打線で本番 ─ "+getNeta("shab").length+"枚":"(サンプルネタで試遊)";
  document.querySelectorAll(".song").forEach(b=>b.addEventListener("click",()=>start(b.dataset.song)));
  const ofs=()=>{ $("ofs").textContent=(userOffsetMs>0?"+":"")+userOffsetMs+" ms"; };
  document.querySelectorAll("[data-ofs]").forEach(b=>b.addEventListener("click",()=>{ userOffsetMs+=+b.dataset.ofs; ofs(); }));
})();

/* ---- 結果 ---- */
function finish(){
  if(G.finished) return; G.finished=true; $("lane").hidden=true;
  const r=pmResult(), c=G.counts, acc=r.acc, t=G.temp;
  // 文言は今の漫才プレイと同じ。手ごたえ(二人の気持ち)だけを言い、客の反応は決めつけない(02 §4.7)
  const flop=HONBAN&&HONBAN.forceSuberi, k=flop?3:acc>=85?0:acc>=65?1:acc>=40?2:3;
  $("rank").textContent=flop?"スベった":["カンペキや!","ええ感じ!","ビミョー…","ガタガタや…"][k]; $("rank").style.color=["#ffce2b","#3ccf6e","#34a6ff","#b4bcd6"][k];
  const chips=(id,list)=>$(id).replaceChildren(...list.map(([s,n,col])=>{ const e=document.createElement("span"); e.style.setProperty("--c",col); e.append(s); if(n!==""){ const b=document.createElement("b"); b.textContent=" "+n; e.append(b); } return e; }));
  const s=document.createElement("small"); s.textContent="えんぎの できばえ"; $("acc").replaceChildren(s,acc+"%");
  chips("counts",[["ピタッ!",c.perfect,"#ffce2b"],["まずまず",c.good,"#3ccf6e"],["ズレた",c.bad,"#34a6ff"],["シーン",c.miss,"#b4bcd6"],["最大",G.maxCombo+" れんぞく","#fff"]]);
  const cb=firedComboGroups(); chips("combos",cb.length?cb.map(x=>[(x.tier==="役満"?"役満 ":"")+ComboBook.label(x.name)+" ×"+x.mult+(x.n>1?"("+x.n+"組)":""),"",x.tier==="役満"?"#ff8ac2":"#ffb060"]):[["コンボ成立なし","","#8d98c4"]]);
  $("heatWord").textContent=(t>=75?"めっちゃ沸いてた……と思う! 手応えバッチリや!":t>=55?"ええ空気やった……はずや!":t>=30?"まずまず……いや、どうやったんやろな。":"……あかん、空気重かった気ぃする……。");
  if(HONBAN){ const e=document.createElement("small"); e.textContent="※結果発表は戻ってから!"; $("heatWord").append(e); }
  if(HONBAN){
    try{ localStorage.setItem("pm_result",JSON.stringify(r)); if(localStorage.getItem("_bal_mode")==="1") localStorage.setItem("_bal_last",JSON.stringify(r)); localStorage.removeItem("pm_honban"); }catch(e){}
    $("done").textContent="育成へ戻る"; $("again").hidden=true;
  }
  setTimeout(()=>{
    $("result").hidden=false; $("heat").hidden=true; Stage.talk(null); Stage.zoom(1); Stage.dark=0;
    const F=[["banzai warai","banzai warai"],["upO warai","upO warai"],["base katamayu","base odoroki"],["base kuyashii","base suberi"]][k];
    ["hero","yada"].forEach((w,i)=>{ Stage.act(w,F[i]+(k<2?" hop":" still"),1,sec(),1e9); });
  },600);
}
$("done").addEventListener("click",()=>{ if(HONBAN){ location.href="../success-play.html"; return; } showTitle(); });
$("again").addEventListener("click",()=>start(G.songKey));
// 画面を離れたら止める。本番はまだ終わっていないので、最初からやり直す(pm_honban は残っている)
document.addEventListener("visibilitychange",()=>{ if(!document.hidden) return; Sound.shut(); if(G&&!G.finished){ G=null; showTitle("中断しました。もう一度、形式を選んでください"); } });

Stage.init($("view")).then(()=>{ showTitle(); document.body.classList.add("ready"); requestAnimationFrame(loop); Sound.preload();
  try{ localStorage.removeItem("pm_stage2_miss"); }catch(e){}   // 無事に開けた(育成側の安全装置 stageURL)
});
