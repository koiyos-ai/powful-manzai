/* =========================================================================
   タイトル画面の音(2026-12-30 ユーザー決定「Bで確定」= 決勝の生中継)
   ・title.html が呼ぶ: load(読みこむ) at(動きが始まった時刻を知らせる) tap(指が触れた) jump(最後の絵へ飛んだ) go(札をタップした)。鳴らすだけで、動きの流れには触れない
   ・song.mp3 = はじまり(せり上がり〜題字)+くり返す曲。0秒=動きの始まりなので、動きの時刻と同じ所を鳴らす。作り方は tools/audio/build_title.py
   ・タップを待たずに自動で始まり、音を出せる環境(アプリ版など)では最初から鳴る(2026-12-30 ユーザー決定)。スマホのブラウザは、画面に一度触れるまで音を止める決まりなので、その間は無音で動きを見せ、音を出せるようになった時に、動きと同じ所から鳴らす
   ・読めない音や、音を出せない端末では、鳴らないだけで動きは止まらない
   ========================================================================= */
const TitleSound=(()=>{
"use strict";
const LOOP=[7.2548,37.7310];                  // くり返す所(秒)。build_title.py が表示する値
const LEAD=.15, MARK=.05;                     // mp3 の頭の前置きの長さと、その中の目印の音の位置(秒)。目印を探して、機種による頭のずれを直す
const VOL=.8;                                 // 全体の大きさ
const AC=window.AudioContext||window.webkitAudioContext, OC=window.OfflineAudioContext||window.webkitOfflineAudioContext;
const buf={}; let ctx=null, on=null, from0=null, hold=false;   // on=鳴っている曲 from0=動きが始まった時刻(performance.now の値) hold=動きに合わせて鳴らすのを止めている(飛ぶ途中・札をタップしたあと)

const file=n=>fetch(`audio/title/${n}.mp3`).then(r=>{ if(!r.ok) throw Error(r.status); return r.arrayBuffer(); })
  .then(b=>new Promise((y,x)=>{ const q=new OC(2,1,44100).decodeAudioData(b,y,x); if(q&&q.catch) q.catch(x); }))
  .then(a=>{ const c=a.getChannelData(0); let i=0; while(i<c.length&&Math.abs(c[i])<.15) i++; if(i<a.sampleRate*.3) buf[n]={a,z:i/a.sampleRate-MARK+LEAD}; }).catch(()=>{});
const live=()=>ctx&&ctx.state==="running", late=()=>Math.min(.3,ctx.outputLatency||ctx.baseLatency||0);
const wake=()=>{ try{ ctx=ctx||new AC(); if(!live()) return ctx.resume().catch(()=>{}); }catch(e){} return Promise.resolve(); };
function play(n,from,w=0){
  const b=buf[n], s=ctx.createBufferSource(), g=ctx.createGain(); s.buffer=b.a; g.gain.value=VOL; s.connect(g); g.connect(ctx.destination); s.start(ctx.currentTime+w,b.z+from); return {s,g:g.gain,z:b.z};
}
function hush(v,d,w=0){ if(!v) return; const t=ctx.currentTime+w; v.g.cancelScheduledValues(t); v.g.setValueAtTime(VOL,t); v.g.linearRampToValueAtTime(0,t+d); v.s.stop(t+d+.05); }
function song(from,fade){                     // 曲を from 秒の所から鳴らす。くり返しの終わりより後なら、くり返しの中の同じ所
  hush(on,.06); const L=LOOP[1]-LOOP[0]; if(from>=LOOP[1]) from=LOOP[0]+(from-LOOP[0])%L;
  on=play("song",from,.02); on.s.loop=true; on.s.loopStart=on.z+LOOP[0]; on.s.loopEnd=on.z+LOOP[1];
  if(fade){ on.g.setValueAtTime(0,ctx.currentTime); on.g.linearRampToValueAtTime(VOL,ctx.currentTime+.08); }
}
function follow(){                            // まだ鳴っていなければ、動きと同じ所から鳴らす
  if(hold||on||from0===null||!buf.song||!live()||document.hidden) return;
  const t=(performance.now()-from0)/1000+late()+.02; song(Math.max(0,t),t>.3);
}
document.addEventListener("visibilitychange",()=>{ if(!ctx) return; if(document.hidden){ hush(on,.05); on=null; } else wake().then(follow); });   // ほかのアプリへ移ったら消し、戻ったら動きに合わせて続ける
return {
  load(){                                     // 読みこむ。返す約束は「動きを始めてよい」の合図: 音を出せる環境なら曲がそろうまで待ち(長くて3秒)、最初から鳴らす。出せない環境では待たない
    if(!AC||!OC) return Promise.resolve();
    const wait=ms=>new Promise(y=>setTimeout(y,ms)), up=wake(), all=Promise.all(["song","start"].map(file)).then(follow);
    up.then(()=>wait(120)).then(follow);       // 触れて音の出口が開いた時は、すぐあとの jump・go に任せる(少し待つ)
    return Promise.race([up,wait(300)]).then(()=>live()?Promise.race([all,wait(3000)]):0);
  },
  at(t){ from0=t; hold=false; follow(); },
  tap(){ return wake().then(follow); },
  jump(t,sec){ from0=t; if(!AC) return; hold=true; const f=()=>{ if(from0!==t||!hold) return; hold=false; if(buf.song&&live()) song(sec); }; live()?f():wake().then(f); },   // sec=題字がぶつかる所(秒)。そこから鳴らす
  go(){                                       // 札の音。鳴らせたら true になる約束を返す(最初に触れたのが札だった時は、音の出口が開くまで少し待つ)
    from0=null; hold=true; if(!AC) return Promise.resolve(false);
    const f=()=>{ if(!live()) return false; hush(on,.35); on=null; if(!buf.start) return false; hush(play("start",0),.25,.75); return true; };
    return live()?Promise.resolve(f()):Promise.race([wake(),new Promise(y=>setTimeout(y,200))]).then(f); },
};
})();
