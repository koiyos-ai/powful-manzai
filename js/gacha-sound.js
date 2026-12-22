/* =========================================================================
   ネタ作り(ガチャ)の演出の音
   ・js/gacha.js が呼ぶ: load(読みこむ) begin(引き始め) scene(場面が変わった) tick(場面の時刻) card(10回の1枚) skip(早送り) stop(とじる)。鳴らすだけで、演出の流れには触れない
   ・どの場面で何を鳴らすかは 03_NETA §3.2(2026-12-22 ユーザー決定)。ファイルは audio/gacha/、作り方は tools/audio/build_gacha.py、出典は audio/CREDITS.md
   ・時刻は js/gacha.js と同じミリ秒。音は少し前に予約して、絵と同じ時刻に鳴らす
   ・読めない音や、音を出せない端末では、鳴らないだけで演出は止まらない
   ========================================================================= */
const GachaSound=(()=>{
"use strict";
const HEAD={think:0,gata:.0004,don:.0026,glow:.0042,deal:.0857,res:.003,rare:.0031,gata9:.0007,dark:.0402,don9:.0006,glow9:.0014,god:.0007,hit9:.0026};   // 音の名前 → 鳴り始めの秒(build_gacha.py が表示する値)
const RESULT=["res","rare","hit9"];           // 結果の音: 威力6まで / 7・8 / 9。早送りしても、演出オフでも鳴らす
const VOL=.85, LOOK=150;                      // 全体の大きさ / 何ミリ秒前に予約するか
const FLY=420, SLICE=.65, LAND=150;           // カードが飛び出して着くまで / deal.mp3 は1枚分0.65秒を11個つなげたもの / その中で着く所(11個目は、威力7・8に足すきらめき)
const OC=window.OfflineAudioContext||window.webkitOfflineAudioContext;
const buf={}, ask={};
let ctx=null, out=null, on=[], Q=[], owed=null, res="res";   // on=鳴っている音 Q=これからの合図 owed=まだ鳴らしていない結果の音

/* ---------- 読みこみ ---------- */
function file(n){
  return ask[n]=ask[n]||fetch(`audio/gacha/${n}.mp3`).then(r=>{ if(!r.ok) throw Error(r.status); return r.arrayBuffer(); })
    .then(b=>new Promise((y,x)=>{ const q=new OC(2,1,44100).decodeAudioData(b,y,x); if(q&&q.catch) q.catch(x); }))
    .then(a=>{ buf[n]={a,from:head(a,HEAD[n])}; }).catch(()=>{ ask[n]=null; });   // 読めなかった音は、つぎに札を開いたとき、もう一度読む
}
function head(a,h){                           // mp3 は機種によって頭に短い無音が付くので、鳴り始めを探して、ずれた分だけ飛ばす
  const x=a.getChannelData(0), y=a.getChannelData(a.numberOfChannels-1), v=i=>Math.max(Math.abs(x[i]),Math.abs(y[i])); let m=0,i=0;
  for(let j=0;j<x.length;j++) m=Math.max(m,v(j)); while(i<x.length&&v(i)<=m*.03) i++;
  return Math.min(.09,Math.max(0,i/a.sampleRate-h));
}
const load=()=>Promise.all(Object.keys(HEAD).map(file));

/* ---------- 鳴らす・消す(w=何秒後か) ---------- */
const live=()=>ctx&&ctx.state==="running";
const lag=()=>Math.min(LOOK/1000,Math.max(0,(ctx.outputLatency||ctx.baseLatency||0)-.02));   // 音の方が遅れて出る機種では、その分だけ早く鳴らす
function play(n,w=0,from=0,len=99){
  const b=buf[n]; if(!b||!live()) return;
  const s=ctx.createBufferSource(), g=ctx.createGain(), t=ctx.currentTime+Math.max(0,w-lag()), a=b.from+from, d=Math.max(.01,Math.min(len,b.a.duration-a));
  s.buffer=b.a; s.connect(g); g.connect(out); s.start(t,a,d); on.push({n,s,g:g.gain,end:t+d});
}
function fade(d,w=0,all=true){                // 鳴っている音を d 秒で消す。all=false なら、結果の音は残す
  if(!ctx) return; const now=ctx.currentTime, t=now+Math.max(0,w);
  on=on.filter(v=>{ if(v.end<=now) return false; if(!all&&RESULT.includes(v.n)) return true;
    v.g.cancelScheduledValues(t); v.g.setValueAtTime(v.g.value,t); v.g.linearRampToValueAtTime(0,t+d); try{ v.s.stop(t+d+.02); }catch(e){} return false; });
}
function say(n,w=0){ if(n===owed) owed=null; play(n,w); }
document.addEventListener("visibilitychange",()=>{ if(document.hidden) fade(.1); });   // ほかのアプリへ移ったら消す

/* ---------- 演出に合わせる(場面の名前と時刻は js/gacha.js と同じ) ---------- */
const at=(ms,f)=>{ Q.push([ms,f]); Q.sort((a,b)=>a[0]-b[0]); }, cue=(ms,n)=>at(ms,w=>say(n,w));
const settle=()=>{ if(owed&&buf[owed]&&live()) say(owed); };
const ending=()=>{ settle(); [150,350,600].forEach(t=>at(t+LOOK,settle)); };   // 結果の音がまだなら、すぐ鳴らす(早送り・演出オフ)。音の用意が遅れているときは、少しだけ待つ
const SCENE={
  intro(){ cue(0,"think"); cue(400,"gata"); cue(2000,"don"); cue(2650,"glow"); },
  introGod(){ cue(0,"think"); cue(400,"gata"); at(1500,w=>fade(.15,w)); cue(1900,"gata9"); cue(2800,"dark"); cue(3300,"don9"); cue(3700,"glow9"); },
  rise(){ cue(930,owed=res); },               // 1回: カードが着いた時
  deal(){ owed=res; },                        // 10回: 1枚ずつの音と、最後の1枚が着いた時の結果の音は card()
  god(ten){ owed="hit9"; if(ten){ fade(.12); cue(0,"dark"); } cue(ten?450:0,"god"); cue(ten?1750:1300,"hit9"); },
  wait:ending, rest:ending,
};
function begin(best,c){                       // 引き始め。best=いちばん高い威力 c=ゲームの AudioContext
  if(c&&c!==ctx){ ctx=c; out=c.createGain(); out.gain.value=VOL; out.connect(c.destination); }
  fade(.12); Q=[]; res=best>=7?"rare":"res"; owed=best>=9?"hit9":res;
}
function scene(n,ten){ Q=[]; if(SCENE[n]) SCENE[n](ten); }
function tick(ms){ while(Q.length&&ms>=Q[0][0]-LOOK){ const [t,f]=Q.shift(); f((t-ms)/1000); } }
function card(i,t,pow,last){                  // 10回: i枚目のカードが、場面の t ミリ秒に飛び出した
  const one=k=>at(t+FLY-LAND,w=>play("deal",w,k*SLICE,SLICE-.01));
  one(i); if(pow===7||pow===8) one(10); if(last) cue(t+FLY,res);
}
function skip(all){ Q=[]; fade(all?.3:.06,0,all); }
function stop(){ Q=[]; owed=null; fade(.2); }
return {load,begin,scene,tick,card,skip,stop};
})();
