/* 自動で作ったファイル。手で直さない(tools/manzai2/make_core.py が manzai-play.html から取り出す)。
   漫才プレイの「譜面・判定・会場温度・採点・コンボ」。中身は前の漫才プレイと同じ文。
   ちがうのは次の3つだけ: ①時刻を引数で受け取る(tapAt / releaseAt / settle) ②判定のあとに react(札, 判定) を呼ぶ
   ③終わったときの記録(pm_result)を pmResult() で返す。画面と音は play.js・stage.js・sound.js が受け持つ */

let HONBAN=null;
try{ HONBAN=JSON.parse(localStorage.getItem("pm_honban")||"null"); }catch(e){}
const STAGES={
  theater:{bg:"images/bg/own/stage_day.png",    front:"images/bg/own/stage_day_mic.png"},     // 劇場出番
  m1:     {bg:"images/bg/own/m1_yosen_day.png", mic:"images/bg/own/m1_mic.png"},              // MIグランプリ予選(1回戦〜準決勝)
  revival:{bg:"images/bg/own/m1_revival_day.png", mic:"images/bg/own/m1_mic.png"},            // MIグランプリ敗者復活戦(屋外の仮設ステージ。2027-01-01ユーザーの原画)
  final:  {bg:"images/bg/own/m1_final_day.png", front:"images/bg/own/m1_final_day_mic.png"},  // MIグランプリ決勝(ファーストラウンド・最終決戦)
  gp:     {bg:"images/bg/own/gp_stage_day.png", mic:"images/bg/own/m1_mic.png"},              // 演芸グランプリ(緑のスタジオ。2027-01-01ユーザーの原画)
};
const STAGE_KEY = (!HONBAN || HONBAN.kind==="theater") ? "theater"   // フリープレイは劇場出番と同じ舞台(2026-12-22ユーザー決定)
  : HONBAN.kind==="award" ? (/^final/.test(HONBAN.stage||"") ? "final" : HONBAN.stage==="revival" ? "revival" : "m1")
  : "gp";
const SONGS={
  shab:{ // しゃべくり: メロコアパンク(MP3) BPM150
    name:"しゃべくり",
    file:"racing_the_high_noon_1.mp3",
    bpm:150,
    introOffset:0.890, // 曲頭から1拍目まで(中盤キックから逆算した正確な値)
    totalBeats:52,     // 13小節×4拍(導入2小節+パーツ9小節+フィナーレ2小節)
    buffer:null,       // デコード済みAudioBufferを保持
  },
  konto:{ // コント: Fマイナーメロコア(2026-07-11ユーザー採用曲)。BPM実測150.04・頭は即バンドイン
    name:"コント",
    file:"against_the_curb.mp3",
    bpm:150,
    introOffset:0.492, // キック帯域グリッド解析: 表拍グリッド0.092+1拍(スネア2・4拍/キック最強の位相から小節頭を判定)
    totalBeats:52,     // 原曲30.8sを784フレーム(20.48s)にカット済み: フィナーレ(48拍)+余韻2拍で終端(2026-07-12ユーザー指摘で1小節短縮)
    buffer:null,
  }
};
const TAG_RHYTHM={
  "自己紹介":["tap","tap","tap"],
  "ギャグ":["tap","rest","tap"],
  "日常":["rest","tap","tap"],
  "説明":["tap","rest","tap"],
  "持論":["tap","tap","tap"],
  "妄想":["tap","rest","tap"],
  "あるある":["tap","tap","tap"],
  "誇張":["tap","tap","tap","hold"],
  "裏切り":["tap","tap","back"],
  "動き":["tap","roll","tap"],     // rollは長尺1本の連打
  "ひねり":["tap","back","tap"],
  "直球":["tap","tap","tap"],
  "例え":["tap","tap","tap"],
  "ノリ":["tap","roll","tap"],
  "スカシ":["rest","back"],        // タメてから裏拍でスカす
  "回収":["tap","tap","tap","hold"],
};
const KIND_CLASS={"ツカミ":"t-tsukami","フリ":"t-furi","ボケ":"t-boke","ツッコミ":"t-tsukkomi","オチ":"t-ochi"};
function sizeFromPower(p){ return p<=3?"L":(p<=6?"M":"S"); }
const SAMPLE_NETA=[
  {kind:"ツカミ",tag:"自己紹介",pow:5},{kind:"フリ",tag:"日常",pow:6},{kind:"ボケ",tag:"あるある",pow:6},{kind:"ツッコミ",tag:"直球",pow:7},
  {kind:"ボケ",tag:"誇張",pow:8},{kind:"ツッコミ",tag:"直球",pow:5},{kind:"ボケ",tag:"動き",pow:6},{kind:"ツッコミ",tag:"ノリ",pow:6},{kind:"オチ",tag:"回収",pow:8},
];
function getNeta(style){
  const st=(style==="konto")?"konto":"shab";
  try{ const raw=localStorage.getItem("pm_lineup"); if(raw){ const o=JSON.parse(raw);
    const l=(o&&o.v===2)?o[st]:null; if(l&&l.parts&&l.parts.length) return l.parts;
  } }catch(e){}
  return SAMPLE_NETA;
}
function hasLineup(style){ return getNeta(style)!==SAMPLE_NETA; }
const PERFECT_REF = (function(){
  try{ const v=parseFloat(localStorage.getItem("_bal_ref")); if(v>0) return v; }catch(e){}
  if(HONBAN && typeof HONBAN.perfectRef==="number" && HONBAN.perfectRef>0) return HONBAN.perfectRef;
  return 118;
})();
const TAG_ABIL={
  "ツカミ":{
    "自己紹介":{ta:7,"ボケ":3},
    "ギャグ":{"ボケ":7,"大喜利":3},
  },
  "フリ":{
    "日常":{f:5,"ボケ":3,"大喜利":2},
    "説明":{"大喜利":4,f:4,"ボケ":2},
    "持論":{"大喜利":5,f:4,"ツッコミ":1},
    "妄想":{"大喜利":7,f:2,"ボケ":1},
  },
  "ボケ":{
    "あるある":{"ボケ":5,f:3,"大喜利":2},
    "誇張":{"ボケ":7,f:3},
    "裏切り":{"ボケ":6,"大喜利":2,f:2},
    "動き":{"ボケ":4,f:6},
    "ひねり":{"ボケ":4,"大喜利":4,f:2},
  },
  "ツッコミ":{
    "直球":{"ツッコミ":7,f:3},
    "例え":{"ツッコミ":5,"大喜利":4,f:1},
    "ノリ":{"ツッコミ":4,f:4,"ボケ":2},
    "説明":{"ツッコミ":5,"大喜利":4,f:1},
    "スカシ":{"ツッコミ":5,"大喜利":2,f:3},
  },
  "オチ":{
    "回収":{"大喜利":6,"ボケ":4},
    "裏切り":{"ボケ":6,"大喜利":2,ta:2},
  },
};
const TAG_FALLBACK={"ツカミ":"自己紹介","フリ":"日常","ボケ":"あるある","ツッコミ":"直球","オチ":"回収"};
function baseAbil(name){ const v=HONBAN&&HONBAN.abil&&HONBAN.abil[name]; return (typeof v==="number")?v:50; }
const TOK=(HONBAN&&HONBAN.tok)||[];
function tokEnvOf(songKey, neta){ return Object.assign({}, HONBAN&&HONBAN.tokEnv, {form:songKey, neta}); }
function effAbil(name, live){ return baseAbil(name)+Tokusyu.abil(TOK, name, G.tokEnv, live); }
function abilMultOf(kind, tag, songKey, live){
  const byKind=TAG_ABIL[kind]||TAG_ABIL["ボケ"];
  const dist=byKind[tag]||byKind[TAG_FALLBACK[kind]];
  const fName=(songKey==="konto")?"演技":"トーク";
  let score=0;
  Object.keys(dist).forEach(k=>{
    let v;
    if(k==="f")       v=effAbil(fName, live);
    else if(k==="ta") v=(effAbil("トーク", live)+effAbil("演技", live))/2;
    else              v=effAbil(k, live);
    score += v*dist[k]/10;
  });
  return 0.80 + (score/100)*0.40;   // クランプなし(実効100超がそのまま効く)
}
const TEMP_A=(function(){ try{ const v=parseFloat(localStorage.getItem("_bal_tempA")); if(v>0) return v; }catch(e){} return 0.7; })();
const TEMP_B=(function(){ try{ const v=parseFloat(localStorage.getItem("_bal_tempB")); if(v>0) return v; }catch(e){} return 200; })();
function tempMult(){ return TEMP_A + G.temp/TEMP_B; }
function trustMult(){
  const t=(HONBAN&&typeof HONBAN.trust==="number")?HONBAN.trust:50;
  if(t>=90) return 1.08;
  if(t>=70) return 1.05;
  if(t<30)  return 0.95;
  return 1.0;
}
const MEASURE_BEATS=4;
const INTRO_MEASURES=2;
function buildChart(neta){
  const notes=[];
  neta.forEach((part,pi)=>{
    const measureBeat = (INTRO_MEASURES+pi)*MEASURE_BEATS; // このパーツの小節の頭拍
    const measureNo = INTRO_MEASURES+pi+1; // 1-indexedの小節番号(盛り上がり小節=4の判定用)
    const accent = measureNo===4; // 曲解析で盛り上がる小節
    // 叩き方はタグごと、種別はパーツが持つもの(説明=フリ/ツッコミ、裏切り=ボケ/オチ のように、同じタグが2つの種別にある)
    const pat=TAG_RHYTHM[part.tag]||["tap","tap","tap"], kind=part.kind;
    const size=sizeFromPower(part.pow);
    let slot=0; // 0〜3: 小節内の拍位置(表拍グリッド)
    pat.forEach((type)=>{
      if(slot>=MEASURE_BEATS) return; // 小節を超えるパターンは末尾を捨てる(安全策)
      const beat=measureBeat+slot;
      if(type==="rest"){
        // 間: その拍は休符(タメ)として表示。次の拍からまた叩ける
        notes.push({beat, type:"rest", isBack:false, kind, size, tag:part.tag, pow:part.pow, partIdx:pi, accent});
        slot+=1;
      }else if(type==="roll"){
        // 連打: 小節内に収まる長さ(最大2拍)
        const rollBeats=Math.min(2, MEASURE_BEATS-slot);
        notes.push({beat, type:"roll", isBack:false, kind, size, tag:part.tag, pow:part.pow, partIdx:pi, accent,
                    rollBeats, rollNeed:6, rollCount:0});
        slot+=rollBeats;
      }else if(type==="hold"){
        // 長押し: 1拍ぶん押し続ける
        notes.push({beat, type:"hold", isBack:false, kind, size, tag:part.tag, pow:part.pow, partIdx:pi, accent, holdBeats:1});
        slot+=1;
      }else if(type==="back"){
        // 裏拍アクセント: 表拍の半拍後ろにずらして配置(曲のリズムでは裏拍はここだけ)
        notes.push({beat:beat+0.5, type:"tap", isBack:true, kind, size, tag:part.tag, pow:part.pow, partIdx:pi, accent});
        slot+=1;
      }else{
        // 単純タップ: 表拍そのまま
        notes.push({beat, type:"tap", isBack:false, kind, size, tag:part.tag, pow:part.pow, partIdx:pi, accent});
        slot+=1;
      }
    });
  });
  // フィナーレ: 小節13(盛り上がり)に、ネタとは独立した締めの一撃を配置
  const finaleMeasureBeat=(INTRO_MEASURES+neta.length)*MEASURE_BEATS + MEASURE_BEATS; // 小節13の頭拍
  notes.push({beat:finaleMeasureBeat, type:"tap", isBack:false, kind:"オチ", size:"L", tag:"フィナーレ!", pow:9, partIdx:-1, accent:true});
  return notes;
}
function stageAbils(neta, songKey){ const A={}; ["ボケ","ツッコミ","大喜利","トーク","演技"].forEach(k=>{ A[k]=baseAbil(k); }); return Tokusyu.abils(A, TOK, tokEnvOf(songKey, neta)); }
function analyzeCombos(neta, songKey){ return NetaCombos.detect(neta, {form:songKey, abil:stageAbils(neta, songKey)}); }
let actx=null, masterGain=null;
let G=null;
const LANE_TRAVEL_BEATS=3.5;
let userOffsetMs=0;
function stageStartTemp(){ return (HONBAN&&HONBAN.freezeTemp)?0:(HONBAN&&typeof HONBAN.startTemp==="number")?Math.max(0,Math.min(100,HONBAN.startTemp)):0; }
function partNotesOf(chart){ const pn={}; chart.forEach(c=>{ if(c.partIdx>=0) pn[c.partIdx]=(pn[c.partIdx]||0)+1; }); return pn; }
function newGState(songKey, neta, chart, startTemp, partNotes){
  return {
      songKey, chart, tokEnv: tokEnvOf(songKey, neta),
      notes: chart.map((c,i)=>({...c, id:i, dom:null, judged:false, rollCount:0, holding:false})),
      score:0, combo:0, maxCombo:0,
      counts:{perfect:0,good:0,bad:0,miss:0},
      totalNotes: chart.length,
      finished:false,
      // 会場温度。基本0(ユーザー決定・ツカミで温める設計)だが、本番は客入り(人気)で開始温度が変わる(pm_honban.startTemp, P2-01)
      temp:startTemp, tsukamiHit:false, maxTemp:startTemp,
      // 温度の1枚あたり単位: ネタ構成で総ノーツ数が変わっても
      // 「全ピタッ!で110%相当(MAX100で頭打ち)」が常に成り立つよう自動スケール(2026-07-11傾斜変更)
      tempUnit: 110/chart.length,
      countShown:{},
      // ネタコンボ(03_NETA §3.5): 候補・パーツ進行・成立記録
      comboCands: analyzeCombos(neta, songKey),
      partNotes, partJudged:{}, partAlive:{}, partEarned:{}, partMult:{}, partYaku:{},
      partAll: Object.keys(partNotes).map(Number),
      firedCombos:[],
  };
}
const WIN={perfect:0.065, good:0.120, bad:0.180};
const WIN_SIZE_MULT={S:0.8, M:1.0, L:1.15};
function noteWin(nt){
  const m=WIN_SIZE_MULT[nt.size]||1;
  return {perfect:WIN.perfect*m, good:WIN.good*m, bad:WIN.bad*m};
}
function tapAt(now){
  if(!G||G.finished) return;

  // (A) 連打ノーツが判定範囲内にあれば、連打カウント（最優先）
  let rollActive=null, rollEnd=0;
  G.notes.forEach(nt=>{
    if(nt.type!=="roll" || nt.judged) return;
    const startTime=G.t0+nt.beat*G.spb + userOffsetMs/1000;
    const endTime=G.t0+(nt.beat+nt.rollBeats)*G.spb + userOffsetMs/1000;
    // 連打受付: 開始の少し前〜終了まで
    const rw=noteWin(nt).bad;
    if(now>=startTime-rw && now<=endTime+rw){ rollActive=nt; rollEnd=endTime; }
  });
  // 連打の終わり際: 連打のあとの札(判定時刻が連打の終わり以降)のピタッ!の範囲に入ったタップは、
  // 連打に数えず、その札として判定する(2026-12-14ユーザー決定・02 §4.2)。
  // 「タップ→連打→タップ」(動きボケ・ノリツッコミ)の最後のタップが連打に吸われないように
  if(rollActive && G.notes.some(nt=>{
    if(nt.judged || nt.type==="roll") return false;
    const t=G.t0+nt.beat*G.spb + userOffsetMs/1000;
    return t>=rollEnd-1e-6 && Math.abs(now-t)<=noteWin(nt).perfect;
  })) rollActive=null;
  if(rollActive){
    rollActive.rollCount=(rollActive.rollCount||0)+1;
    rollActive.rollActivated=true;
    sfxTap(rollActive.rollCount>=rollActive.rollNeed?"perfect":"good");
    flashTarget();
    bounceAudience(1);
    rollHitEffect(rollActive); // 連打アニメーション
    return;
  }

  // (B) 通常ノーツ（tap/back/rest/hold）: 判定時刻が最も近いもの
  let target=null, bestDiff=Infinity;
  G.notes.forEach(nt=>{
    if(nt.judged || nt.type==="roll") return;
    const noteTime=G.t0+nt.beat*G.spb + userOffsetMs/1000;
    const diff=Math.abs(now-noteTime);
    if(diff<bestDiff){ bestDiff=diff; target=nt; }
  });
  if(!target) return;
  const tw=noteWin(target); // サイズ別判定窓(S=シビア/L=緩め)
  if(bestDiff>tw.bad+0.05){ return; } // 空打ち

  // 長押し: 押し始めの判定（離しは renderLoop で処理）
  if(target.type==="hold"){
    let j;
    if(bestDiff<=tw.perfect) j="perfect";
    else if(bestDiff<=tw.good) j="good";
    else if(bestDiff<=tw.bad) j="bad";
    else return;
    target.holdStartJudge=j;
    target.holding=true;
    sfxTap(j);
    flashTarget();
    holdStartEffect(target);
    return;
  }

  // 単純/裏拍/間: 即判定
  let j;
  if(bestDiff<=tw.perfect) j="perfect";
  else if(bestDiff<=tw.good) j="good";
  else if(bestDiff<=tw.bad) j="bad";
  else return;
  judgeNote(target, j);
}
function releaseAt(now){
  if(!G||G.finished) return;
  G.notes.forEach(nt=>{
    if(nt.type==="hold" && nt.holding && !nt.judged){
      const endTime=G.t0+(nt.beat+nt.holdBeats)*G.spb + userOffsetMs/1000;
      if(now < endTime - 0.10){
        // 早く離した: 判定を下げる
        nt.holding=false;
        judgeNote(nt, "bad");
      }
      // 十分押していたら renderLoop 側で成功判定される
    }
  });
}
function settle(now){
  if(!G||G.finished) return;
  // 各種終了判定
  G.notes.forEach(nt=>{
    if(nt.judged) return;
    const noteTime=G.t0+nt.beat*G.spb + userOffsetMs/1000;
    if(nt.type==="roll"){
      // 連打の終了: 末尾が判定ラインを抜けたら、回数で判定
      const endTime=G.t0+(nt.beat+nt.rollBeats)*G.spb + userOffsetMs/1000;
      if(now > endTime){
        const c=nt.rollCount||0;
        let j = c>=nt.rollNeed?"perfect" : c>=Math.ceil(nt.rollNeed/2)?"good" : c>0?"bad":"miss";
        judgeNote(nt, j);
      }
    }else if(nt.type==="hold"){
      // 長押しの終了: holdBeats拍ぶん押し続けたら成功。離すのが早い/遅いで判定
      const endTime=G.t0+(nt.beat+nt.holdBeats)*G.spb + userOffsetMs/1000;
      if(nt.holding){
        // ゲージ更新
        const gauge=nt.dom?nt.dom.querySelector(".holdgauge"):null;
        if(gauge){const p=Math.min(1,(now-noteTime)/(nt.holdBeats*G.spb));gauge.style.width=(p*100)+"%";}
        if(now>=endTime){ judgeNote(nt, nt.holdStartJudge||"good"); }
      }else if(now>noteTime+noteWin(nt).bad && !nt.holding){
        judgeNote(nt,"miss"); // 押し始めなかった
      }
    }else{
      if(now > noteTime + noteWin(nt).bad){ judgeNote(nt, "miss"); }
    }
    // 連打カウント表示更新
    if(nt.type==="roll" && nt.dom){
      const rc=nt.dom.querySelector(".rollcount");
      if(rc) rc.textContent=(nt.rollCount||0)+"/"+nt.rollNeed;
    }
  });
}
function judgeNote(nt, j){
  if(nt.judged) return;
  nt.judged=true;
  nt.judgedAt = actx.currentTime; // 削除タイミングの基準
  G.counts[j]++;
  updateTemp(nt, j); // 会場温度(02_MANZAI_PLAY §4.4)
  let gain=0;
  if(j==="miss"){
    G.combo=0;
    sfxMiss();
    if(nt.dom) nt.dom.classList.add("missed");
    showJudge("…シーン","j-miss");
  }else{
    // ウケ量(SCORING §0 / 02 §4.5):
    //   威力×10 × 判定倍率 × 基礎能力倍率 × 信頼度係数 × 温度倍率。オチは温度フィナーレ補正。
    // 基礎能力倍率はタグ別配分(SCORING §3.2)=タグ選びが育成方針と噛み合う。
    // 特殊能力の威力の±は採点だけに入れる(札の表示・コンボの判定・手応えは元の威力のまま)。フィナーレ(partIdx=-1)はネタの札ではないので対象外
    const pow=nt.pow+(nt.partIdx>=0 ? Tokusyu.pow(TOK, nt, G.tokEnv) : 0);
    gain=pow*10*({perfect:1,good:0.6,bad:0.25}[j])
        *abilMultOf(nt.kind, nt.tag, G.songKey, {temp:G.temp, n:nt.partIdx+1})*trustMult()*tempMult();
    if(nt.kind==="オチ") gain*=(1+G.temp/200);   // フィナーレ補正
    gain=Math.round(gain);
    G.score+=gain;
    G.combo++;
    if(G.combo>G.maxCombo)G.maxCombo=G.combo;
    // 連打・長押しは判定確定前に既に音を鳴らしているので、ここでは鳴らさない
    if(nt.type!=="roll" && nt.type!=="hold") sfxTap(j);
    if(nt.dom) nt.dom.classList.add("hit");
    flashTarget();
    if(j==="perfect") spawnSparks();
    bounceAudience(j==="perfect"?2:1);
    actBoke(nt.kind);
    showJudge({perfect:"ピタッ!",good:"まずまず",bad:"ズレた"}[j], "j-"+j);
    if(j==="perfect"){ showBurst(); sfxLaugh(G.temp); spawnLaughPops(); }
    if(G.combo>1){ showCombo(G.combo); }
  }
  trackPart(nt, j, gain);
  react(nt, j);
}
function trackPart(nt, j, gain){
  if(nt.partIdx<0 || !G.partNotes) return;
  const p=nt.partIdx;
  G.partEarned[p]=(G.partEarned[p]||0)+gain;
  if(j==="bad"||j==="miss") G.partAlive[p]=false; // Bad消滅
  G.partJudged[p]=(G.partJudged[p]||0)+1;
  if(G.partJudged[p]>=G.partNotes[p]) checkCombos();
}
function checkCombos(){
  const done=p=>(G.partJudged[p]||0)>=(G.partNotes[p]||1);
  G.comboCands.forEach(c=>{
    if(c.dead) return;
    // 同じコンボを作れる組(関与パーツの組)は、組ごとに判定して加点する(2026-12-14ユーザー決定・03 §3.5.6)。
    // 中コンボ(c.once)だけは、最初に決まった1組で終わり。同じ中コンボは重ならない(2026-12-28ユーザー決定)。
    // Bad/シーンの出た組は消滅(SCORING §6)。残る組がすべて済めばこのコンボの判定は終わり
    c.instState=c.instState||c.inst.map(()=>null);   // null=未完 / "dead" / "done"
    c.inst.forEach((ps,k)=>{
      if(c.instState[k]) return;
      if(c.once&&c.fired){ c.instState[k]="done"; return; }
      if(ps.some(p=>G.partAlive[p]===false)){ c.instState[k]="dead"; return; }
      if(!ps.every(done)) return;
      if(c.all && !G.partAll.every(done)) return;     // 役満はネタ全体に掛かるので、全パーツを演じ終えてから
      c.instState[k]="done";
      let bonus=0;
      if(c.all){
        // 役満: 全パーツに掛け算で重ねる(小中とも両立。03 §3.5.1 例: 役満×中=1.15×1.25)
        G.partAll.forEach(p=>{
          const y=G.partYaku[p]||1;
          bonus+=(G.partEarned[p]||0)*(G.partMult[p]||1)*y*(c.mult-1);
          G.partYaku[p]=y*c.mult;
        });
      }else{
        // 小・中: その組のパーツに、各パーツ最上位の倍率だけ(差分を加点。役満が先に掛かっていればそれも掛ける)。
        // 別の組と重なるパーツには二重に掛からない
        ps.forEach(p=>{
          const cur=G.partMult[p]||1;
          if(c.mult>cur){ bonus+=(G.partEarned[p]||0)*(c.mult-cur)*(G.partYaku[p]||1); G.partMult[p]=c.mult; }
        });
      }
      bonus=Math.round(bonus);
      // 初めて成立した組、または新しく倍率が掛かったパーツがある組だけを「成立」として数える
      // (先に成立した組とパーツが丸ごと重なる組は、加点も表示もしない)
      const first=!c.fired;
      if(!first && bonus<=0) return;
      c.fired=true;
      G.score+=bonus;
      G.firedCombos.push({name:c.name,tier:c.tier,mult:c.mult,bonus});
      showComboBanner(c);
    });
    if(c.instState.every(x=>x)) c.dead=true;
  });
}
function updateTemp(nt, j){
  // 温度カーブ(2026-07-11ユーザー決定で傾斜強化・※値は仮でP5-01最終調整):
  //   初期0 / ピタッ!+1u / まずまず+0.5u / ズレた-1u(減点) / シーン-4u / ツカミ成功+6
  //   u=110/総ノーツ数。全ピタッ!で110%相当(MAX100)=1割の貯金しかなく、シーン1回で満点圏から脱落する。
  //   (例: 30枚構成なら u≈3.7 → ピタッ!+3.7 / ズレた-3.7 / シーン-14.7)
  const u=G.tempUnit||4;
  const delta={perfect:u, good:u*0.5, bad:-u, miss:-u*4}[j]||0;
  let d=delta;
  if(!G.tsukamiHit && nt.kind==="ツカミ" && j!=="miss"){ d+=6; G.tsukamiHit=true; } // ツカミボーナス
  // 特殊採点(解散危機の沈黙中の劇場出番・02 §4.4・2026-12-06確定): 開始温度0固定・タップ成功でも上げない
  if(HONBAN && HONBAN.freezeTemp) d=Math.min(0,d);
  G.temp=Math.max(0,Math.min(100,G.temp+d));
  if(G.temp>G.maxTemp)G.maxTemp=G.temp;
  renderHeat(true);
}
function firedComboGroups(){
  const m=new Map();
  G.firedCombos.forEach(c=>{ const g=m.get(c.name); if(g) g.n++; else m.set(c.name,{name:c.name,tier:c.tier,mult:c.mult,n:1}); });
  return [...m.values()];
}
function pmResult(){
  const c=G.counts;
  const acc=G.totalNotes>0 ? Math.round((c.perfect+c.good*0.6+c.bad*0.25)/G.totalNotes*100):0;
  const deki=Math.max(0, Math.min(100, Math.round(G.score/(G.totalNotes*PERFECT_REF)*100)));
  const _neta=getNeta(G.songKey); const _np=_neta.length? _neta.reduce((s,p)=>s+(p.pow||0),0)/_neta.length : 0;
  return HONBAN ? {kind:HONBAN.kind, turn:HONBAN.turn, round:HONBAN.round, stage:HONBAN.stage||null, forceSuberi:!!HONBAN.forceSuberi, style:G.songKey, deki, acc, netaPow:_np, score:G.score, finalTemp:Math.round(G.temp), counts:c, combos:firedComboGroups().map(x=>x.name),
      // detail=審査員の加減点の材料(ARCHITECTURE §4.3: 採点計算は育成側)。parts=使った9枚 / comboN=成立したコンボの数(同じ小コンボが複数の組なら組ごと。中は1回だけ)
      // abil=この舞台の実効能力(特殊能力こみ。審査員の能力の好みに使う)
      detail:{parts:_neta.map(p=>({kind:p.kind, tag:p.tag, pow:p.pow||0})), comboN:G.firedCombos.length, abil:stageAbils(_neta, G.songKey)}} : {deki, acc, counts:c};
}
