/* 漫才プレイ: 音(曲・効果音・笑い声)と時計。
   時刻はどれも actx の時刻(秒)。画面と判定は、曲が「耳に聞こえている時刻」(Sound.now)に合わせる。
   時計と音の出口の開き方は、ひな壇ガヤ(gaya-play.html)で直した方式と同じ */
const Sound=(function(){
  const AND=/Android/.test(navigator.userAgent);
  const mem=(k,v)=>{ try{ return v?localStorage.setItem(k,v):localStorage.getItem(k); }catch(e){ return null; } };
  // 音量。曲を前の漫才プレイ(0.9)より下げて、笑い声が聞こえるすき間を作る
  const LV={bgm:.55, duck:.38, still:.28, sfx:.8, laugh:.85};
  const TAKES={room:3, hall:3, few:1};
  const buf={}, job={};
  let bus=null, bgm=null, voices=[], last={t:-9, lv:0, take:-1};

  /* ---- 出口 ---- */
  function shut(){ if(actx){ try{ actx.close(); }catch(e){} actx=null; } bus=null; bgm=null; voices=[]; }
  function stop(){ chargeEnd(); if(bgm){ try{ bgm.s.stop(); }catch(e){} } bgm=null; voices.forEach(v=>{ try{ v.s.stop(); }catch(e){} }); voices=[]; last={t:-9, lv:0, take:-1}; }
  // 指で押した処理の中で呼ぶ。Androidは、動いている出口を作り直すと、音が遅れて出ることがあり、その遅れをページに教えない。動いていれば使い回す
  function open(){
    stop();
    if(!(AND && actx && actx.state==="running")) shut();
    if(!actx){
      let o; if(AND){ const k=mem("pm_snd")==="1.5"?2.5:1.5; mem("pm_snd",k); o={latencyHint:(+mem("pm_snd0")||.009)*k}; }
      actx=new (window.AudioContext||window.webkitAudioContext)(o);
      if(AND && actx.createConstantSource){ const k=actx.createConstantSource(); k.offset.value=1e-6; k.connect(actx.destination); k.start(); }
    }
    if(actx.state!=="running") actx.resume();
    wire(actx);
  }
  // 曲・効果音・笑い声が重なって大きくなりすぎた所だけを、なめらかに抑える(音は遅れない)
  function wire(c){
    if(bus) bus.disconnect();
    bus=c.createGain(); bus.gain.value=.5;
    const w=c.createWaveShaper(), n=2048, a=new Float32Array(n);
    for(let i=0;i<n;i++){ const x=(i/(n-1)*2-1)*2, m=Math.abs(x); a[i]=m<.75?x:Math.sign(x)*(.75+.25*Math.tanh((m-.75)/.25)); }
    w.curve=a; bus.connect(w); w.connect(c.destination);
  }

  /* ---- ファイル ---- */
  function load(name, url){
    return job[name]||(job[name]=(async()=>{
      const q=await fetch(url); if(!q.ok) throw new Error("音源ファイルが見つかりません: "+url);
      const a=await q.arrayBuffer(), c=new (window.OfflineAudioContext||window.webkitOfflineAudioContext)(2,1,44100);
      return buf[name]=await new Promise((ok,ng)=>{ const p=c.decodeAudioData(a,ok,ng); if(p&&p.catch) p.catch(ng); });
    })().catch(e=>{ delete job[name]; throw e; }));
  }
  const song=k=>load("song_"+k, "../"+SONGS[k].file);
  // 笑い声は、ガヤと同じ録音(audio/gaya)。劇場=客席 / MIグランプリ=大ホール
  const HALL = STAGE_KEY==="m1"||STAGE_KEY==="revival"||STAGE_KEY==="final" ? "hall" : "room";
  const laughs=()=>Promise.all([HALL,"few"].flatMap(k=>Array.from({length:TAKES[k]},(_,i)=>load(`laugh_${k}_${i+1}`,`../audio/gaya/laugh_${k}_${i+1}.mp3`).catch(()=>{}))));   // 読めなくても、笑い声なしで続ける
  function preload(){ Object.keys(SONGS).forEach(k=>song(k).catch(()=>{})); laughs(); }

  /* ---- 曲 ---- */
  // 曲を鳴らし始め、曲の1拍目(譜面の拍0)の時刻を返す
  function play(k, at){
    const s=actx.createBufferSource(), g=actx.createGain(); s.buffer=buf["song_"+k]; g.gain.value=LV.bgm;
    s.connect(g); g.connect(bus); s.start(at); bgm={s,g};
    return at+SONGS[k].introOffset;
  }
  // 聞こえている音の時刻。端末の答える出力の遅れを差し引く。ありえない答え(0.6秒を超える)のときは、作った音の先頭の0.045秒前とみなす
  function now(perf){
    const pn=performance.now(); if(perf===undefined||perf>pn||perf<pn-1000) perf=pn;
    const ts=actx.getOutputTimestamp?actx.getOutputTimestamp():null, c=actx.currentTime;
    let t=ts&&ts.contextTime>0&&ts.performanceTime>0 ? ts.contextTime+(pn-ts.performanceTime)/1000 : c-(actx.outputLatency||actx.baseLatency||0);
    if(c-t>.6) t=c-.045;
    return Math.min(t,c+.02)-(pn-perf)/1000;
  }

  /* ---- 効果音(前の漫才プレイと同じ部品: 手拍子の芯と、木の音) ---- */
  function clap(t,fc,q,vol,dur){
    const n=actx.sampleRate*dur|0, b=actx.createBuffer(1,n,actx.sampleRate), d=b.getChannelData(0);
    for(let i=0;i<n;i++) d[i]=(Math.random()*2-1)*Math.pow(1-i/n,2.2);
    const s=actx.createBufferSource(), f=actx.createBiquadFilter(), g=actx.createGain(); s.buffer=b;
    f.type="bandpass"; f.frequency.value=fc; f.Q.value=q;
    g.gain.setValueAtTime(vol*LV.sfx,t); g.gain.exponentialRampToValueAtTime(.0001,t+dur);
    s.connect(f); f.connect(g); g.connect(bus); s.start(t); s.stop(t+dur+.01);
  }
  function wood(t,f0,f1,vol,dur,type){
    const o=actx.createOscillator(), g=actx.createGain(); o.type=type||"sine";
    o.frequency.setValueAtTime(f0,t); o.frequency.exponentialRampToValueAtTime(f1,t+dur*.7);
    g.gain.setValueAtTime(vol*LV.sfx,t); g.gain.exponentialRampToValueAtTime(.0001,t+dur);
    o.connect(g); g.connect(bus); o.start(t); o.stop(t+dur+.02);
  }
  function guide(t){ wood(t,1500,900,.10,.05); clap(t,3200,2.5,.05,.03); }   // 合図の「コッ」
  // 叩いた音。札の種類ごとに手ごたえを変える
  const TAP={
    // ツッコミ: 平手の「バシッ」。高いパチッと、低いドンを同時に
    "ツッコミ":t=>{ clap(t,1900,.7,.62,.06); clap(t+.003,3400,1.1,.42,.045); wood(t,210,95,.34,.10); },
    // ボケ: 跳ねる「ポコッ」。音が上へはね上がる
    "ボケ":t=>{ wood(t,430,900,.30,.09); wood(t+.045,860,1500,.15,.08); clap(t,1200,1,.24,.045); },
    // フリ: 話しはじめの軽い「パン」
    "フリ":t=>{ clap(t,1500,.9,.34,.06); wood(t,740,880,.16,.08); },
    // ツカミ: 明るい手拍子
    "ツカミ":t=>{ clap(t,1500,.9,.5,.07); clap(t+.004,2600,1.4,.3,.05); wood(t,880,1320,.22,.09); wood(t+.015,1760,2200,.10,.12); },
    // オチ: 手拍子に、のびる和音
    "オチ":t=>{ clap(t,1500,.9,.5,.07); clap(t+.004,2600,1.4,.3,.05); [523,659,784].forEach(f=>wood(t,f,f,.11,.34,"triangle")); wood(t+.02,1568,1568,.07,.3); },
  };
  function tap(kind,q,t){
    if(!actx) return; t=t===undefined?actx.currentTime:t;
    if(q==="perfect") (TAP[kind]||TAP["ツカミ"])(t);
    else if(q==="good"){ clap(t,1200,1,.38,.06); wood(t,660,820,.16,.08); }
    else{ clap(t,700,1.2,.26,.05); wood(t,300,240,.16,.09); }
  }
  // 締めの一撃
  function finale(t){ if(!actx) return; t=t===undefined?actx.currentTime:t; TAP["ツッコミ"](t); clap(t,900,.6,.5,.16); wood(t,130,60,.5,.28); [523,659,784,1047].forEach(f=>wood(t+.03,f,f,.11,.7,"triangle")); }
  function miss(t){
    if(!actx) return; t=t===undefined?actx.currentTime:t;   // 「ドテッ」
    wood(t,240,70,.3,.3,"triangle"); clap(t,300,1.5,.18,.12);
  }

  /* ---- 笑い声 ----
     lv=0〜1。笑いが続いている間に次がウケたら、鳴らし直さずに音量を持ち上げて長くする(0.4秒おきに「ワッ」を重ねない)。
     big=ひとつのパーツが決まったとき。新しい「ドッ」を重ねる */
  function laugh(lv,big,t){
    if(!actx||lv<=.01) return; t=t===undefined?actx.currentTime+.02:t;
    voices=voices.filter(v=>v.end>t);
    const cur=voices[voices.length-1], hold=.55+.6*lv;
    if(cur && !big && t-cur.t0<1.5 && lv<=cur.lv+.12){ ride(cur,Math.max(lv,cur.lv*.85),t,hold); duck(t,hold); return; }
    let i; do{ i=Math.random()*TAKES[HALL]|0; }while(i===last.take); last.take=i;
    const few=lv<.3&&buf.laugh_few_1, b=few?buf.laugh_few_1:buf[`laugh_${HALL}_${i+1}`]; if(!b) return;
    voices.forEach(v=>fade(v,t,.22));
    const s=actx.createBufferSource(), g=actx.createGain(); s.buffer=b; s.playbackRate.value=.96+Math.random()*.08;
    g.gain.setValueAtTime(.0001,t); s.connect(g); g.connect(bus); s.start(t);
    const v={s,g,t0:t,lv,end:t+b.duration/s.playbackRate.value}; voices.push(v); ride(v,lv,t,hold); duck(t,hold);
  }
  function ride(v,lv,t,hold){ v.lv=lv; const p=v.g.gain; p.cancelScheduledValues(t); p.setTargetAtTime(lv*LV.laugh,t,.03); p.setTargetAtTime(.0001,t+hold,.28); }
  function fade(v,t,k){ const p=v.g.gain; p.cancelScheduledValues(t); p.setTargetAtTime(.0001,t,k); }
  function duck(t,hold){ if(!bgm) return; const p=bgm.g.gain; p.cancelScheduledValues(t); p.setTargetAtTime(LV.duck,t,.04); p.setTargetAtTime(LV.bgm,t+hold*.7,.2); }
  // 間: 次の札まで、曲と笑い声を引っこめる
  function still(t0,t1){ if(!actx) return; voices.forEach(v=>fade(v,t0,.06)); if(bgm){ const p=bgm.g.gain; p.cancelScheduledValues(t0); p.setTargetAtTime(LV.still,t0,.03); p.setTargetAtTime(LV.bgm,t1,.03); } }
  // ため: 押しているあいだ、音がせり上がる。離したら止まる
  let up=null;
  function charge(dur){
    if(!actx) return; chargeEnd(); const t=actx.currentTime, o=actx.createOscillator(), g=actx.createGain(); o.type="triangle";
    o.frequency.setValueAtTime(196,t); o.frequency.exponentialRampToValueAtTime(587,t+dur);
    g.gain.setValueAtTime(.0001,t); g.gain.linearRampToValueAtTime(.16*LV.sfx,t+dur); o.connect(g); g.connect(bus); o.start(t); o.stop(t+dur+.6); up={o,g};
  }
  function chargeEnd(){ if(!up) return; try{ const t=actx.currentTime, p=up.g.gain; p.cancelScheduledValues(t); p.setTargetAtTime(.0001,t,.012); up.o.stop(t+.1); }catch(e){} up=null; }
  // シーン: 笑い声をすっと消す
  function hush(t){ if(!actx) return; t=t===undefined?actx.currentTime:t; voices.forEach(v=>fade(v,t,.05)); if(bgm){ const p=bgm.g.gain; p.cancelScheduledValues(t); p.setTargetAtTime(LV.bgm,t,.05); } }

  return {open, shut, stop, wire, song, laughs, preload, play, now, guide, tap, finale, miss, laugh, hush, still, charge, chargeEnd, buf, load, LV, dur:k=>buf["song_"+k].duration};
})();
