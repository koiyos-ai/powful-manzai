/* 漫才プレイ: 進行・札・二人の振り付け・最初と結果の画面。
   採点と判定の土台は core.js(前の漫才プレイと同じ文)、足した叩き方は waza.js。舞台の絵は stage.js、音は sound.js。
   決めたことは 02_MANZAI_PLAY §4.11 */
const $=id=>document.getElementById(id);
const sec=()=>performance.now()/1000;
if(HONBAN && typeof HONBAN.debugSkip==="number") location.replace("../manzai-play.html");   // 【デバッグ】出番スキップは、前の漫才プレイが受け持つ

/* =========================================================================
   だれの札か・振り付け
   ========================================================================= */
// ツッコミは主人公、ボケは矢田(2026-12-26ユーザー決定)。フリ=主人公 / オチ・ツカミのギャグ=矢田 / 自己紹介=二人 / 締めの「もうええわ！」=主人公
function ownerOf(nt){
  if(nt.partIdx<0) return "hero";
  if(nt.kind==="ツカミ"&&nt.tag!=="ギャグ") return "both";
  if(nt.rally>=0) return (nt.rally%2===1)===(nt.kind==="ボケ")?"hero":"yada";   // 言い合い: 交互に言う。フリは主人公から、ボケは矢田から
  return nt.kind==="ツッコミ"||nt.kind==="フリ" ? "hero" : "yada";
}
/* 札1枚ごとの [主人公, 矢田, 動きの大きさ]。1つの書き方は「ポーズ 顔 動き」(stage.js の act)。
   ポーズの最後の I=相方のほうの手 / O=外がわの手。顔の - は立ち姿の顔のまま */
const CHO={
  "ツカミ/自己紹介":[["upO warai hop","base relax nod"],["base relax nod","upO warai hop"],["banzai warai jump","banzai warai jump"]],
  "ツカミ/ギャグ":  [["base odoroki lean","reachI warai hop"],["base katamayu still","base relax still"],["base warai lean","banzai odoroki jump"]],
  "フリ/日常":      [["base relax nod","base - nod"],["up relax shake","base relax nod"],["lowO warai talk","base warai nod"]],
  "フリ/説明":      [["sideO relax talk","base - nod"],["reachI shinken grow","base - nod"],["lowI relax talk","base relax nod"]],
  "フリ/持論":      [["lowI shinken talk","base - nod"],["sideI shinken talk","base odoroki lean",.8],["upI tsukkomi chop","base odoroki lean",1.2]],
  "フリ/妄想":      [["upO relax hop","base - nod"],["upI relax spin","base relax nod"],["banzai warai jump","base odoroki lean"]],
  "ボケ/あるある":  [["base - nod","lowI - talk"],["lowI relax talk","base relax nod"],["base katamayu lean","sideI shinken talk",.8],["upI warai hop","reachO warai hop",1.2]],
  "ボケ/誇張":      [["base - nod","lowI - talk"],["base katamayu still","sideI shinken talk"],["base katamayu lean","reachI shinken hop"],["base odoroki lean","banzai odoroki grow"]],
  "ボケ/裏切り":    [["base - nod","lowI - talk"],["base - nod","lowO - talk"],["base odoroki lean","upI warai spin",1.2]],
  "ボケ/動き":      [["base - nod","sideI - hop"],["base katamayu still","up warai shake"],["base odoroki lean","banzai warai jump"]],
  "ボケ/ひねり":    [["base - nod","lowI shinken talk"],["base katamayu still","base relax spin"],["base katamayu lean","upO warai hop"]],
  "ツッコミ/直球":  [["sideI tsukkomi chop","base odoroki hit",.7],["sideI tsukkomi chop","base odoroki hit",1],["sideI tsukkomi chop","base suberi hit",1.4]],
  "ツッコミ/例え":  [["upO shinken talk","base - nod"],["reachI shinken grow","base odoroki lean"],["sideI tsukkomi chop","base odoroki hit",1.4]],
  "ツッコミ/ノリ":  [["upO warai hop","upO warai hop"],["up warai shake","up warai shake"],["sideI tsukkomi chop","base odoroki hit",1.6]],
  "ツッコミ/説明":  [["sideI shinken talk","base relax nod"],["base katamayu still","base - still"],["sideI tsukkomi chop","base odoroki hit",1.3]],
  "ツッコミ/スカシ":[["lowI relax talk","base relax nod"],["base relax away","upI odoroki still"],["lowI katamayu talk","base suberi koke",1.1]],
  "オチ/裏切り":    [["base - nod","lowI - talk"],["base katamayu nod","lowO shinken talk"],["base odoroki hit","upI warai spin",1.5]],
  "オチ/回収":      [["base - nod","lowI - talk"],["base katamayu still","sideI shinken talk"],["base odoroki lean","reachI shinken hop"],["base odoroki lean","banzai odoroki grow"]],
  // 足した叩き方(waza.js)のとき
  "言い合い/フリ":  [["sideI shinken talk","base - nod"],["base odoroki lean","reachI shinken talk"],["sideI tsukkomi chop","base odoroki lean",.8],["base odoroki lean","upI tsukkomi hop",1.2]],
  // 4つ目=離したとき。無い札は react の「ドン」(矢田のばんざい)
  "ため/フリ":      [["sideO relax talk","base - nod"],["lowI relax talk","base relax nod"],["reachI shinken grow","base - nod"],["upI warai hop","base warai nod",1.1]],
  "ため/ツッコミ":  [["upO shinken talk","base - nod"],["lowI shinken talk","base relax nod"],["reachI shinken grow","base odoroki lean"],["sideI tsukkomi chop","base odoroki hit",1.6]],
  "ため":           [["base - nod","lowI - talk"],["base katamayu still","sideI shinken talk"],["base odoroki lean","reachI shinken grow"]],
};
const FINALE=["sideI tsukkomi chop","base odoroki hit",1.9];
const choOf=nt=>nt.partIdx<0 ? FINALE : ((CHO[nt.waza+"/"+nt.kind]||CHO[nt.waza]||CHO[nt.kind+"/"+nt.tag]||CHO[nt.kind+"/"+TAG_FALLBACK[nt.kind]]||[])[nt.k]||["base - nod","base - nod"]);
const swing=(spec,n)=>spec.replace(/^up /,n%2?"upI ":"upO ");   // 連打: 叩くたびに左右の手を入れかえる

/* =========================================================================
   core.js が呼ぶ名前。前の漫才プレイでは1つずつの演出。ここでは react() がまとめて受け持つ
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
  puff(nt.kind,"",nt.d); kick(.006,.8);
  if(nt.cnt) nt.cnt.textContent=n<nt.rollNeed?n+"/"+nt.rollNeed:n+"!";
}
// ためを押し始めた: 押しているあいだ、だんだん大きくなる
function holdStartEffect(nt,j){
  Sound.tap(nt.kind,j||nt.holdStartJudge); pair(nt,1,3); puff(nt.kind,j,nt.d); (nt.rel||nt).els.forEach(e=>{ e.classList.remove("lost"); e.classList.add("busy"); });
  Stage.zoom(nt.kind==="オチ"?1.26:1.12,ownerOf(nt)==="hero"?.38:.62,.5,3); if(nt.rel) Sound.charge(Math.max(.1,G.t0+nt.rel.beat*G.spb-Sound.now()));
}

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
  const now=sec(), who=ownerOf(nt), fin=nt.partIdx<0, last=nt.k===nt.n-1, rel=nt.type==="release", held=nt.type==="hold"||nt.type==="roll"||rel;
  nt.t=now; nt.j=j;
  (nt.charge?j==="miss"?nt.rel.els:[]:nt.els).forEach(e=>e.classList.add(j==="miss"?"lost":fin?"stay":"got"));   // 押す札は「離す札」と1枚の長い札なので、離すまで残す
  if(rel) Sound.chargeEnd();
  showStamp(nt.type==="wait"&&j==="perfect"?"both":who);
  if(j==="miss"){ sceen(nt,who,now); return; }
  if(!fin&&nt.type!=="wait") cueAbil(nt.partIdx);
  if(nt.type==="wait"){ if(j==="perfect"){ G.waited=true; return; } Sound.hush(); }   // 間: 待てた。静けさはそのままで、次の札へ
  const boom=G.waited&&j==="perfect"&&!quiet(); G.waited=false;
  if(fin){ finale(nt,j,now); return; }
  if(nt.charge){ nt.rel.held=true; holdStartEffect(nt,j); return; }
  if(!held) Sound.tap(nt.kind,j);
  puff(nt.kind,j,nt.d);
  if(j==="bad"){   // ズレた: 言った方がつまずく。相方は「ん?」
    const w=who==="both"?"yada":who, o=other(w);
    Stage.act(w,"base suberi stumble",1,now,.6); Stage.act(o,"base "+(o==="hero"?"katamayu":"odoroki")+" still",1,now,.6);
    if(nt.type==="hold"||rel) Stage.act(w,"base suberi koke",1,now,.7);
    if(rel) Sound.tap(nt.kind,j);
    return;
  }
  const good=j==="good";
  if(nt.type==="hold"||rel){   // 押しきった・離した: 大きくなった体を、ドンと決める
    if(who==="yada"){ Stage.act("yada","banzai warai jump",good?.7:1.25,now,.8); Stage.act("hero","base odoroki hit",good?.5:1,now,.8); }
    else pair(nt,good?.6:1,.8);
    if(!good&&nt.kind!=="フリ"){ const x=Stage.pt(who); lines(now,x,Stage.FY-110,96,.3); Stage.bits(now,x,Stage.FY-150,18,["#ffce2b","#ff7a5c","#fff"]); }
    Sound.tap(nt.kind,j); kick(good?.02:.05,good?1:3.5);
  }
  else if(nt.type!=="roll") pair(nt,good?.6:1,last?.75:.62);
  if(!good && last && !held && nt.kind!=="フリ"){ const x=who==="both"?Stage.V.W/2:Stage.pt(who); Stage.bits(now,x,Stage.FY-150,10,["#ffce2b","#fff"]); }
  if(boom){ const x=Stage.V.W/2; kick(.05,3.5); lines(now,x,Stage.FY-100,92,.3); Stage.bits(now,x,Stage.FY-150,14,["#ffce2b","#fff"]); }   // 間のあと: 光と紙吹雪(笑い声の大きさは、ふつうの札と同じ。2026-12-30ユーザー決定)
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
// 締め: 「もうええわ！」で主人公が矢田にツッコむ → おじぎで「どうもー！ありがとうございました！」(2026-12-27ユーザー決定)
function finale(nt,j,now){
  const ok=j==="perfect", k=ok?1:j==="good"?.75:.4;
  nt.els.forEach((e,i)=>{ e.style.transform=`translate(${i?0:-nt.w/2}px,0)`; });   // 札は1枚にくっついて、最後まで残る(2026-12-27ユーザー決定)
  Sound.finale(); pair(nt,k>.7?1:.6,.85); say("もうええわ！","now"); puff("オチ",j,nt.d);
  if(!RM) Stage.flash(ok?.75:.35);
  kick(.06*k,5*k); lines(now,Stage.V.W/2,Stage.FY-100,100,.4);
  G.fin=true;
  at(FIN+.5,()=>{ const t=sec(); if(quiet()||j==="bad") return;   // 口もきかない舞台と、ズレたときは、紙吹雪なし
    for(let i=0;i<4;i++) Stage.bits(t,Stage.V.W*(.14+.24*i),Stage.FY-170,12,["#ffce2b","#ff5252","#34a6ff","#fff","#3ccf6e"]);
  });
  laughFor(nt,ok?1:j==="good"?.75:.35,true);
}
// 舞台の下のほうに出すセリフ。顔とツッコミの手にかからない高さ
function say(text,cls){ const e=$("say"); e.className=cls||""; e.textContent=text; void e.offsetWidth; if(text) e.classList.add("on"); }
const evs=[];
const at=(beat,f)=>evs.push({beat,f});   // その拍になったら1回だけ動かす

/* =========================================================================
   文字と小さな光
   ========================================================================= */
// 判定の文字は、しゃべっている方の頭の上に出す
function showStamp(who){
  const e=$("judge"), h=$("heat"), v=Stage.V, dx=who==="both"?0:(who==="hero"?-1:1)*Stage.CX*v.k*.82;
  e.className=stamp.cls; e.textContent=stamp.txt; if(stamp.n>1){ const s=document.createElement("small"); s.textContent=stamp.n+" れんぞく!"; e.append(s); }
  const w=e.offsetWidth, x=Math.max(6,Math.min(v.w-w-6,v.w/2+dx-w/2)), y=Math.max(h.offsetTop+h.offsetHeight+8,(Stage.FY-196)*v.k-e.offsetHeight);   // 会場温度のバーには重ねない(切り欠きのあるスマホでは、バーごと下がっている)
  e.style.left=x+"px"; e.style.top=y+"px"; e.classList.add("on");
}
const KC={"ツカミ":"#b06bff","フリ":"#34a6ff","ボケ":"#ffce2b","ツッコミ":"#ff7a5c","オチ":"#3ccf6e"};
function add(box,tag,cls,ms){ const e=document.createElement(tag); e.className=cls; $(box).append(e); setTimeout(()=>e.remove(),ms); return e; }
function puff(kind,j,d){
  const c=j==="bad"?"#8fa3d8":KC[kind], o=add("lane","div","pop",300).style; o.setProperty("--c",c); o.setProperty("--d",d+"px");
  if(j==="perfect"&&!quiet()) for(let i=0;i<8;i++){ const a=i*Math.PI/4+Math.random()*.5, r=d*.62+Math.random()*30, e=add("lane","div","chip",360); e.style.setProperty("--c",i%2?"#fff":c); e.style.setProperty("--x",Math.cos(a)*r+"px"); e.style.setProperty("--y",Math.sin(a)*r+"px"); }
}
// 客席の「ワハハ」。横に5つの置き場所を順番に使い、文字どうしが重ならないようにする
let wahaI=0, wahaT=0;
function waha(n,all){
  const now=sec(), W=["ワハハ","アハハ","ハハッ","ドッ"], h=$("waha").clientHeight; if(!all&&now<wahaT) return; wahaT=now+.38;
  for(let i=0;i<n;i++){ const k=(wahaI+=2)%5, e=add("waha","span","",900); e.textContent=W[Math.random()*W.length|0]; e.style.left=(2+k*19.5+Math.random()*3)+"%"; e.style.top=(.10+(k%2)*.22+Math.random()*.08)*h+"px"; e.style.setProperty("--r",(Math.random()*20-10)+"deg"); }
}
/* カットイン。左=特殊能力 / 右=コンボ / 役満だけは横いっぱい(02 §4.11「文字と演出の置き場所」)。
   舞台の下の角に出し、顔と、まん中のマイクの前は空けておく。同じ側に続けて出たら、前のものを上へ押し上げる(順番待ちはしない。3枚まで) */
const CUT={gap:130, stay:1400, gold:1900, yaku:1250, rows:3};   // ミリ秒。gap=同時に出たときの間
const cutAt={L:0,R:0}; let cutRun=0;
function cutIn(side,cls,parts,stay){
  const run=cutRun, now=performance.now(), t=cutAt[side]=Math.max(now,cutAt[side]+CUT.gap);
  setTimeout(()=>{ if(run!==cutRun||!G||G.finished) return;
    const box=$("cut"+side), e=document.createElement("div"); e.className="ct "+cls; e.append(...parts); box.append(e);
    const live=[...box.children].filter(x=>!x.classList.contains("out")); if(live.length>CUT.rows) cutOut(live[0]);
    setTimeout(()=>cutOut(e),stay);
  },t-now);
}
function cutOut(e){ if(e.classList.contains("out")) return; e.classList.add("out"); setTimeout(()=>e.remove(),170); }
function cutClear(now){ cutRun++; cutAt.L=cutAt.R=0; document.querySelectorAll("#cutL .ct,#cutR .ct,#yaku .yk").forEach(e=>now?e.remove():cutOut(e)); }
const word=(s,max,room)=>{ const b=document.createElement("b"); b.textContent=s; b.style.fontSize=Math.min(max,Math.floor(room/s.length*2)/2)+"px"; return b; };
const cutK=()=>Math.max(.74,Math.min(1.1,Stage.V.top/455));     // 舞台の大きさに合わせる
function showComboBanner(c){
  if(!quiet()&&G&&!G.finished){ Stage.laugh(c.tier==="役満"?.6:.25); if(c.tier==="役満") kick(.03,2.5); }
  if(!G||G.finished) return;
  const name=ComboBook.label(c.name), s=document.createElement("small"), W=Stage.V.w, k=cutK();
  if(c.tier!=="役満"){ s.textContent=c.tier+"コンボ"; cutIn("R",c.tier==="中"?"m":"s",[s,word(name,(c.tier==="中"?24:21)*k,W*.4-34)],CUT.stay); return; }
  // 役満: 全部のパーツを終えたあとにだけ成立する=叩く札のない所なので、二人の顔ごと大きく出す
  const e=document.createElement("div"), p=document.createElement("p"); e.className="yk"; s.textContent="役満";
  p.append(s,word(name,46*k,W*.86)); e.append(Stage.face("hero","tsukkomi",57,50,76,62),Stage.face("yada","warai",60,50,76,62),p); $("yaku").replaceChildren(e); setTimeout(()=>cutOut(e),CUT.yaku);
}
// 特殊能力: 1つの出番で、1つの能力につき1回だけ。その能力がいちばん効く札を叩けたときに出す(人気に効くものは、二人が出てくるとき)
function cueAbil(p){
  if(!G.cues) return; const n=G.cues.length;
  G.cues=G.cues.filter(c=>{ if(p<0?c.from>=0:c.from>p||!c.hits(p)||!c.live({temp:G.temp,n:p+1})) return true;
    const t=Tokusyu.T[c.name], gold=t.color==="gold", k=cutK(), W=Stage.V.w;
    cutIn("L",t.color,[...(gold?[Stage.face("hero","tsukkomi",50,30,88,66)]:[]),word(c.name,(gold?23:19)*k,gold?W*.6-44-66*k:W*.48-36)],gold?CUT.gold:CUT.stay); return false; });
  if(p<0&&n>G.cues.length) renderHeat(true);   // 会場温度のことだと分かるように、バーも弾ませる
}
const cueWeight=(card,name)=>{ const d=(TAG_ABIL[card.kind]||{})[card.tag]||{}, f=G.songKey==="konto"?"演技":"トーク"; return (d[name]||0)+(name===f?d.f||0:0)+(name==="トーク"||name==="演技"?(d.ta||0)/2:0); };
function heatColor(t){ return t<30?"#34a6ff":t<55?"#ffce2b":t<75?"#ff9a3c":"#ff5252"; }
function renderHeat(up){
  const t=G?G.temp:0, on=Math.round(t/10), m=$("meter"); m.style.setProperty("--c",heatColor(t));
  [...m.children].forEach((s,i)=>s.classList.toggle("on",i<on)); Stage.heat=t;
  if(up){ const h=$("heat"); h.classList.remove("up"); void h.offsetWidth; h.classList.add("up"); }
}

/* =========================================================================
   札。話す方の側から流れてきて、まん中の丸に重なる(二人の札は、左右から半分ずつ来て1枚になる)
   ========================================================================= */
// 札の幅・高さ・叩く丸の大きさの比。強いネタほど小さい(02 §4.2)。F=フィナーレ。画面では fz 倍にする(通り道の高さに合わせる)
const SIZES={L:[80,94,108],M:[64,72,88],S:[48,50,64],F:[120,80,108]};
const RING=150;                                // 合図の輪が縮み始める大きさ(同じ比)
// d拍前の札の位置(px)と大きさ。遠くでは小さく詰まり、叩く所に近づくほど間が空いて大きくなる(着く拍は変わらない)
const X=d=>bl*(1.437*d-.1254*d*d), SC=d=>1-.28*Math.min(1,Math.max(0,d)/2);
const SWAP=2.2;                                // 入れかわりの札が、反対側に現れる所(×bl)
let bl=60, fz=1, rallies=[], hitD=0, hitWait=false;  // bl=1拍で進む距離(px)
function buildCards(){
  document.querySelectorAll("#lane .card").forEach(e=>e.remove()); if(!G.all) wazaSplit();
  const W=Stage.V.w, SZ=SIZES, N=G.all; fz=Math.min(1.2,(Stage.V.lane-38)/112); bl=(W/2+34)/LANE_TRAVEL_BEATS; rallies=[]; hitD=0;
  N.forEach((nt,i)=>{
    const prev=N[i-1], next=N[i+1], same=N.filter(n=>n.partIdx===nt.partIdx), fin=nt.partIdx<0, who=ownerOf(nt), wait=nt.type==="wait", rel=nt.type==="release";
    nt.k=same.indexOf(nt); nt.n=same.length; nt.side=who==="hero"?-1:1; nt.els=[];
    // 半拍しか離れていない裏の札は、上へずらして重ねる
    const gap=Math.min(prev?nt.beat-prev.beat:9,next?next.beat-nt.beat:9), long=nt.type==="roll"||nt.type==="hold"||rel, back=nt.isBack&&!nt.swap, up=back&&gap<1;
    let [w,h,d]=SZ[fin?"F":nt.size];
    if(up) h=44; if(wait){ w=Math.min(w,60); h=Math.min(h,78); } if(nt.cut) w=w*.9+22; if(nt.swap) w=w*.9+30;   // 矢印の形は、とがる分だけ長い
    w*=fz; h*=fz; nt.w=w; nt.y=up?-24*fz:0; nt.d=d*fz;
    if(nt.charge) return;                                        // 押す札は「離す札」と1枚の長い札にする
    if(nt.rally>0){ rallies[rallies.length-1].P.push(nt); return; }   // 言い合いの2回目からは、1回目と同じ札
    const cls="card sz-"+nt.size+" "+KIND_CLASS[nt.kind]+(wait||nt.type==="rest"?" rest":"")+(wait?" wait":"")+(back?" back":"")+(nt.cut?" cut":"")+(nt.swap?" swap":"")+(rel?" charge":"")+(nt.rally===0?" rally":"");
    const mark=wait?"待つ":nt.type==="rest"?"間":back?"裏":nt.type==="roll"?"連打!!":nt.type==="hold"?"長押し":rel?"ためる":nt.cut?"食い気味":nt.swap?"入れかわり":nt.rally===0?"言い合い":"";
    const tag=wait?"間":fin?"もうええわ！":nt.tag, two=nt.size==="S"&&!fin&&tag.length===4;   // 小さい札の4文字は2行にする
    const f=wait?30*fz:two?15*fz:Math.min((fin?21:nt.size==="L"?22:nt.size==="M"?19:18)*fz,Math.floor((w-(nt.cut?26:nt.swap?34:10)*(nt.cut||nt.swap?fz:1))/tag.length)), face=`<small>${fin||wait?"":nt.kind}</small><b>${two?tag.slice(0,2)+"<br>"+tag.slice(2):tag}</b>`;
    const mk=(c,html)=>{ const e=document.createElement("div"); e.className=c; e.innerHTML=html; e.style.setProperty("--w",w+"px"); e.style.setProperty("--h",h+"px"); e.style.setProperty("--f",Math.max(9,f)+"px"); e.style.zIndex=60-i; $("lane").append(e); return e; };
    if((fin||who==="both")&&!long) nt.els=["l","r"].map(s=>mk(cls+" half "+s,`<div>${face}</div>`));
    else{
      nt.els=[mk(cls+(long?" long "+(rel?"hold":nt.type):"")+(nt.side<0?" l":" r"),(mark?`<i>${mark}</i>`:"")+`<div>${long?`<p>${face}</p>`:face}${rel?"<em>離す</em>":""}</div>`)];
      if(long){ nt.head=rel?nt.press.beat:nt.beat; nt.len=nt.type==="roll"?nt.rollBeats:rel?nt.beat-nt.head:nt.holdBeats; nt.pad=!rel&&next&&next.beat-nt.beat<=nt.len?SZ[next.size][0]*fz*.43+5:0; }
      if(nt.type==="roll") nt.cnt=nt.els[0].querySelector("small");
      if(nt.rally===0){ rallies.push({el:nt.els[0],w,P:[nt]}); nt.els=[]; }
    }
  });
}
// 言い合いの札の横の位置。まん中(マイクの前)を通るときが、叩くとき
function rallyX(P,beat){
  const s=P[0].side, n=P.length-1; if(beat<P[0].beat) return s*X(P[0].beat-beat);
  for(let i=0;i<n;i++){ const a=P[i].beat, b=P[i+1].beat; if(beat<b) return (i%2?s:-s)*Math.sin(Math.PI*(beat-a)/(b-a))*Stage.V.w*(b-a<1?.27:.35); }
  return (n%2?s:-s)*(beat-P[n].beat)*bl*3.2;
}
function drawCards(beat,now){
  let next=null, cur=null;
  G.all.forEach(nt=>{
    const d=nt.beat-beat, long=nt.len>0, hd=long?nt.head-beat:d;   // hd=札の頭がまん中に着くまでの拍(長い札だけ d とちがう)
    if(!nt.judged){ cur=cur||nt; if(d>0&&!next&&nt.type!=="release") next=nt; }
    if(!nt.els.length) return;
    const show=nt.judged?(now-nt.t<.15||nt.partIdx<0&&nt.j!=="miss")&&!(nt.type==="release"&&!nt.held):hd<=LANE_TRAVEL_BEATS/(nt.cut?2:1)+.05&&!(nt.type==="release"&&!nt.held&&d<0);   // 押さなかった「ため」は、離す時刻を過ぎたら消す
    if(show!==nt.on){ nt.on=show; nt.els.forEach(e=>{ e.style.visibility=show?"visible":"hidden"; }); }
    if(!show||nt.judged&&!long) return;                          // 当たった札は、その場で消える
    const e=nt.els[0];
    if(nt.swap){                                                 // 入れかわり: 半拍早く着くように見せておいて、丸の手前で消え、反対側から来る
      e.style.transform=`translate(${(d>1?nt.side*X(d-.5):-nt.side*(1-Math.pow(1-Math.max(0,d),1.4))*SWAP*bl)-nt.w/2}px,0) scale(${SC(d>1?d-.5:d*.7)})`; return;
    }
    const q=hd*(nt.cut?2:1), x=X(Math.max(long||nt.type==="wait"||nt.els.length===2?0:-1,q)), sc=SC(q);   // 長い札の頭・間・左右から来る札は、まん中で止まる
    if(nt.els.length===2){ nt.els[0].style.transform=`translate(${-x-nt.w/2}px,0) scale(${sc})`; nt.els[1].style.transform=`translate(${x}px,0) scale(${sc})`; return; }
    if(long){ const w=nt.w/2+Math.max(nt.type==="release"?0:nt.w/2,X(hd+nt.len)-x-nt.pad)+(nt.type==="release"?22*fz:0); e.style.width=w+"px"; e.style.transform=`translate(${nt.side>0?x-nt.w/2:-x+nt.w/2-w}px,0)`; if(nt.type==="roll"&&hd<.1) e.classList.add("busy"); }
    else e.style.transform=`translate(${nt.side*x-nt.w/2}px,${nt.y}px) scale(${sc})`;
    if(nt.type==="rest") e.style.opacity=d<1&&d>0?.55+.45*Math.abs(Math.cos(d*Math.PI*2)):1;
  });
  rallies.forEach(r=>{ const z=r.P[r.P.length-1], hit=z.judged&&z.j!=="miss", on=beat>r.P[0].beat-LANE_TRAVEL_BEATS-.05&&(!z.judged||now-z.t<(hit?.15:.3));
    if(on!==r.on){ r.on=on; r.el.style.visibility=on?"visible":"hidden"; }
    if(z.judged&&!r.end){ r.end=true; r.el.classList.add(hit?"got":"lost"); }
    if(on&&!hit){ const n=r.P.findIndex(q=>beat<q.beat), d=r.P[0].beat-beat; r.el.classList.toggle("yada",ownerOf(r.P[n<0?r.P.length-1:n])==="yada");   // しっぽは、次に言う方へ向ける
      r.el.style.transform=`translate(${rallyX(r.P,beat)-r.w/2}px,0) rotate(${d<0?Math.sin(beat*9)*5:0}deg) scale(${SC(d)})`; } });
  // 叩く丸は、いま叩く札の大きさに合わせる。間のときは、叩かない印(点線)にする
  if(cur&&cur.d!==hitD){ hitD=cur.d; $("lane").style.setProperty("--d",hitD+"px"); }
  const wt=!!cur&&cur.type==="wait"&&cur.beat-beat<.75; if(wt!==hitWait){ hitWait=wt; $("hit").classList.toggle("wait",wt); }
  // 次の札までの合図: 輪が1拍かけて縮み、丸とぴったり重なったときが叩くとき。押しているあいだ(ため)は、丸のまわりの目盛りが1周したときが離すとき
  const c=G.rel.find(n=>n.held&&!n.judged)||G.notes.find(n=>n.holding&&!n.judged), g=$("gauge"), r=$("ring"), d=next&&!c&&next.type!=="wait"?next.beat-beat:9;
  if(d<1){ r.style.opacity=.15+.75*(1-d); r.style.transform=`scale(${(next.d+(RING*fz-next.d)*d)/hitD})`; } else r.style.opacity=0;
  g.style.opacity=c?1:0; if(c) g.style.setProperty("--p",Math.max(0,Math.min(1,(beat-c.head)/c.len))*360+"deg");
}
function smoke(x){ for(let i=0;i<7;i++){ const a=i*Math.PI*2/7, e=add("lane","div","smk",340).style; e.marginLeft=x-8+"px"; e.setProperty("--x",Math.cos(a)*40+"px"); e.setProperty("--y",Math.sin(a)*36+"px"); } }

/* =========================================================================
   カメラと光。だれが話しているかで、少しだけ寄る
   ========================================================================= */
const OCHI=11*4-4, TAME=11*4;      // オチの小節の頭(拍40)・そのあとの、何もない小節の頭(拍44)
function direct(beat,now){
  const Z=Stage.zoom, cut=G.notes.find(n=>n.cut&&beat>n.beat-.3&&beat<n.beat+.5), part=cut?cut.partIdx:Math.floor(beat/4)-INTRO_MEASURES;   // 食い気味は、前の小節の終わりから次の話
  const wait=G.wait.find(n=>beat>n.beat-.12&&beat<n.until&&n.j!=="bad"); Stage.frozen=!!wait&&!G.finished;
  Stage.dark=now<hushTill?.34:wait?.42:beat>=TAME&&beat<FIN?.10+.11*(beat-TAME):0;
  if(beat<8||G.finished){ Stage.talk(null); Z(1); return; }
  if(beat>=FIN){ if(G.fin){ Stage.talk("both"); Z(1,.5,.5,14); } else { Stage.talk(null); Z(1,.5,.5,3); } return; }
  if(beat>=TAME){ Stage.talk("both"); Z(1.16+.05*(beat-TAME),.5,.56,4); return; }
  const nt=G.all.find(n=>n.partIdx===part); if(!nt) return;
  const who=nt.rally>=0?"both":ownerOf(nt), x=who==="hero"?.34:who==="yada"?.66:.5; Stage.talk(who);
  if(holding()) return;                                 // ためのあいだは holdStartEffect の寄りのまま
  if(wait){ Z(1.10,.5,.56,9); return; }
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
  const neta=getNeta(songKey), chart=wazaChart(neta), song=SONGS[songKey];
  G=newGState(songKey,neta,chart,stageStartTemp(),partNotesOf(chart)); wazaSplit();
  const playStart=actx.currentTime+.3;
  Object.assign(G,{song,spb:60/song.bpm,playStart,t0:Sound.play(songKey,playStart),songDuration:Sound.dur(songKey)});
  G.end=Math.max(G.playStart+G.songDuration+.2,G.t0+(FIN+4.4)*G.spb);   // 曲が終わったあと、笑いとおじぎの分だけ待って結果へ
  $("title").hidden=$("result").hidden=true; $("heat").hidden=$("lane").hidden=false; cutClear(true); say("");
  G.cues=quiet()?null:Tokusyu.cues(TOK,G.tokEnv,cueWeight);
  Stage.reset(); Stage.silent=quiet(); renderHeat(); buildCards(); evs.length=0; hushTill=0; holdPtr=null; clockAt=0;
  // 出てくる: 矢田が先、主人公が後。袖から走ってマイクの前へ
  Stage.D.yada.run={b0:-1,b1:2.6,from:Stage.V.W+70}; Stage.D.hero.run={b0:0,b1:3.4,from:-70}; Stage.D.yada.hide=Stage.D.hero.hide=false;
  if(!quiet()) at(3.5,()=>["hero","yada"].forEach(w=>Stage.act(w,"upO warai hop",1,sec(),.7)));
  at(1.2,()=>cueAbil(-1));                                    // 開始温度に効くもの
  at(FIN-.3,()=>cutClear());                                  // 締めの「もうええわ！」に重ねない
  [["3",4],["2",5],["1",6],["いくで!",7]].forEach(([s,b])=>at(b,()=>count(s,b===7)));
  // 間: 札が着く直前に、曲・客席・二人を止める
  G.wait.forEach(n=>at(n.beat-.12,()=>{ Sound.still(actx.currentTime,G.t0+(n.until+.2)*G.spb); Stage.calm(); Stage.keep(sec()+(n.until-n.beat+.12)*G.spb); }));
  // 入れかわり: 丸の手前でドロン
  G.notes.filter(n=>n.swap).forEach(n=>at(n.beat-1,()=>{ smoke(n.side*X(.5)); smoke(-n.side*SWAP*bl); const t=sec(); if(t<hushTill) return; Stage.act("hero","base odoroki lean",1,t,.5); Stage.act("yada","upI warai spin",1,t,.7); }));
  at(FIN+2,()=>{ const t=sec(); say("どうもー！\nありがとうございました！","bow"); ["hero","yada"].forEach(w=>Stage.act(w,"base "+(G.fin?"relax":"suberi")+" bow",1,t,2.2)); });
}
function count(s,go){ const e=$("count"); e.textContent=s; e.className=go?"go":""; void e.offsetWidth; e.classList.add("on"); }
function step(){
  const now=Sound.now(), p=sec();
  // 絵の時計: 音の時刻を追いかけながら、なめらかに進める(判定には使わない)
  if(!clockAt||Math.abs(clock+(p-clockAt)-now)>.06) clock=now; else { clock+=p-clockAt; clock+=(now-clock)*.12; } clockAt=p;
  const beat=beatOf(clock);
  G.all.forEach(nt=>{ if(nt.stabbed||nt.type==="wait") return; const t=G.t0+nt.beat*G.spb; if(t<actx.currentTime+.25){ nt.stabbed=true; if(t>actx.currentTime) Sound.guide(t); } });   // 合図の「コッ」。間には鳴らさない
  wazaSettle(now-LAG);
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
  const t=Sound.now(e.timeStamp), had=holding();
  wazaSettle(t); wazaTap(t);
  if(!had&&holding()) holdPtr=e.pointerId===undefined?"key":e.pointerId;
}
function release(e){ if(!G||G.finished) return; const id=e.pointerId===undefined?"key":e.pointerId; if(id===holdPtr) wazaRelease(Sound.now(e.timeStamp)); }   // ためは、押し始めた指を離したときだけ
$("tap").addEventListener("pointerdown",press); $("tap").addEventListener("pointerup",release); $("tap").addEventListener("pointercancel",release);
$("tap").addEventListener("contextmenu",e=>e.preventDefault());
addEventListener("keydown",e=>{ if(e.key===" "&&!e.repeat&&G&&!G.finished) press(e); });
addEventListener("keyup",e=>{ if(e.key===" ") release(e); });

/* ---- 最初の画面 ---- */
function showTitle(msg){
  $("title").hidden=false; $("result").hidden=$("heat").hidden=$("lane").hidden=true; $("msg").textContent=msg||""; say(""); cutClear(true);
  Stage.reset(); Stage.silent=quiet(); Stage.heat=stageStartTemp(); Stage.D.hero.hide=Stage.D.yada.hide=false; Stage.talk(null); Stage.dark=0; Stage.zoom(1);
}
(function(){
  if(HONBAN) $("back").hidden=true;   // 本番は戻れない
  else $("back").addEventListener("click",()=>{ if(history.length>1) history.back(); else location.href="../index.html#menu"; });
  const info=$("info"), off=(k,t)=>{ const b=document.querySelector(".song."+k); b.disabled=true; b.querySelector("span").textContent=t; };
  if(HONBAN){
    if(HONBAN.kind==="award") info.textContent="MIグランプリ「"+((HONBAN.round&&HONBAN.round.name)||"本選")+(HONBAN.stage==="final2"?" 最終決戦":HONBAN.stage==="final1"?" ファーストラウンド":"")+"」─ "+(HONBAN.forceStyle?"1本目と別の形式で勝負!":"形式を選んで全力でいけ!");
    else if(HONBAN.kind==="gp") info.textContent="演芸グランプリ ─ 審査員の前で勝負!";
    else{ info.textContent="本番: 劇場出番 ─ 形式は自由。打線で勝負!"; if(HONBAN.freezeTemp){ const s=document.createElement("div"); s.style.color="#9aa6d8"; s.textContent="(相方と口もきかないまま、舞台に立つ……)"; info.append(s); } }
    if(HONBAN.forceStyle) off(HONBAN.forceStyle==="konto"?"shab":"konto","1本目で使用済み");   // 最終決戦の2本目は、1本目と別の形式(01 §6.1)
    if(!hasLineup("konto")) off("konto","コント打線が未編成");
  }else info.textContent=hasLineup("shab")?"育成の打線で本番 ─ "+getNeta("shab").length+"枚":"(サンプルネタで試遊)";
  document.querySelectorAll(".song").forEach(b=>b.addEventListener("click",()=>start(b.dataset.song)));
  // 音ズレ調整は端末が覚える(2026-12-30ユーザー承認)
  const ofs=()=>{ $("ofs").textContent=(userOffsetMs>0?"+":"")+userOffsetMs+" ms"; };
  try{ userOffsetMs=Math.max(-990,Math.min(990,Math.round(+localStorage.getItem("pm_ofs"))||0)); }catch(e){}
  ofs();
  document.querySelectorAll("[data-ofs]").forEach(b=>b.addEventListener("click",()=>{ userOffsetMs+=+b.dataset.ofs; ofs(); try{ localStorage.setItem("pm_ofs",userOffsetMs); }catch(e){} }));
  // 叩き方の一覧。見本は、本番の札と同じ形・同じ「ふだ」で出す
  const HOW=[["","t-tsukami","自己紹介","","タップ","丸に重なったら叩く"],
    ["rest wait","","間","待つ","間","叩かずに待つ"],
    ["back","t-boke","ひねり","裏","裏","半拍おくれて叩く"],
    ["roll","t-boke","動き","連打!!","連打","丸にいるあいだに6回叩く"],
    ["hold charge","t-furi","説明","ためる","ためる","押したまま、目盛りが1周したら離す"],
    ["rally","t-furi","持論","言い合い","言い合い","行き来する札が、丸を通るたびに叩く"],
    ["cut r","t-tsukkomi","直球","食い気味","食い気味","半拍早く、2倍の速さで来る"],
    ["swap","t-boke","裏切り","入れかわり","入れかわり","丸の手前で消えて、反対側から来る"]];
  $("howList").innerHTML=HOW.map(([c,k,tag,mark,name,text])=>`<li><span class="card sz-M ${c} ${k}">${mark?`<i>${mark}</i>`:""}<div><b>${tag}</b></div></span><p><b>${name}</b>${text}</p></li>`).join("");
  $("howBtn").addEventListener("click",()=>{ $("how").hidden=false; }); $("howClose").addEventListener("click",()=>{ $("how").hidden=true; });
})();

/* ---- 結果 ---- */
function finish(){
  if(G.finished) return; G.finished=true; $("lane").hidden=true;
  const r=pmResult(), c=G.counts, acc=r.acc, t=G.temp;
  // 文言は前の漫才プレイと同じ。手ごたえ(二人の気持ち)だけを言い、客の反応は決めつけない(02 §4.7)
  const flop=HONBAN&&HONBAN.forceSuberi, k=flop?3:acc>=85?0:acc>=65?1:acc>=40?2:3;
  $("rank").textContent=flop?"スベった":["カンペキや!","ええ感じ!","ビミョー…","ガタガタや…"][k]; $("rank").style.color=["#ffce2b","#3ccf6e","#34a6ff","#b4bcd6"][k];
  const chips=(id,list)=>$(id).replaceChildren(...list.map(([s,n,col])=>{ const e=document.createElement("span"); e.style.setProperty("--c",col); e.append(s); if(n!==""){ const b=document.createElement("b"); b.textContent=" "+n; e.append(b); } return e; }));
  const s=document.createElement("small"); s.textContent="えんぎの できばえ"; $("acc").replaceChildren(s,acc+"%");
  chips("counts",[["ピタッ!",c.perfect,"#ffce2b"],["まずまず",c.good,"#3ccf6e"],["ズレた",c.bad,"#34a6ff"],["シーン",c.miss,"#b4bcd6"],["最大",G.maxCombo+" れんぞく","#fff"]]);
  const cb=firedComboGroups(); chips("combos",cb.length?cb.map(x=>[ComboBook.label(x.name),"",x.tier==="役満"?"#ff8ac2":"#ffb060"]):[["コンボ成立なし","","#8d98c4"]]);
  $("heatWord").textContent=(t>=75?"めっちゃ沸いてた……と思う! 手応えバッチリや!":t>=55?"ええ空気やった……はずや!":t>=30?"まずまず……いや、どうやったんやろな。":"……あかん、空気重かった気ぃする……。");
  if(HONBAN){ const e=document.createElement("small"); e.textContent="※結果発表は戻ってから!"; $("heatWord").append(e); }
  if(HONBAN){
    try{ localStorage.setItem("pm_result",JSON.stringify(r)); if(localStorage.getItem("_bal_mode")==="1") localStorage.setItem("_bal_last",JSON.stringify(r)); localStorage.removeItem("pm_honban"); }catch(e){}
    $("done").textContent="育成へ戻る"; $("again").hidden=true;
  }
  setTimeout(()=>{
    $("result").hidden=false; $("heat").hidden=true; say(""); Stage.talk(null); Stage.zoom(1); Stage.dark=0;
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
