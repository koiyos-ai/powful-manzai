// ひな壇ガヤの音量を測る(1/2): gaya-proto.html が鳴らす音を、ゲームと同じ経路で1つずつ WAV に書き出す(大喜利の ogiri_mix.js と同じ考え方)
// 使い方(ポート8090の静的サーバを立てて): node tools/audio/gaya_mix.js 出力フォルダ → python3 tools/audio/ogiri_mix.py 出力フォルダ
const {chromium}=require('playwright');const fs=require('fs');const dir=process.argv[2];fs.mkdirSync(dir,{recursive:true});
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.addInitScript(()=>{window.__len=3;const O=window.OfflineAudioContext;window.AudioContext=function(){const c=new O(2,48000*window.__len,48000);c.resume=()=>Promise.resolve();c.close=()=>{};window.__c=c;return c;};});
await p.goto('http://localhost:8090/gaya-proto.html');await p.waitForFunction(()=>window.__gaya);
await p.evaluate(async()=>{for(const l of ['room_1','room_2','room_3','hall_1','hall_2','hall_3','few_1'])await __gaya.load('laugh_'+l);for(const h of ['wind','cricket','bell'])await __gaya.load('shin_'+h);for(const m of ['funk','pop','game'])await __gaya.load('bgm_'+m+'_120');});
const wav=a=>{const n=a.length,h=Buffer.alloc(44+n*2);h.write('RIFF',0);h.writeUInt32LE(36+n*2,4);h.write('WAVEfmt ',8);h.writeUInt32LE(16,16);h.writeUInt16LE(1,20);h.writeUInt16LE(2,22);h.writeUInt32LE(48000,24);h.writeUInt32LE(192000,28);h.writeUInt16LE(4,32);h.writeUInt16LE(16,34);h.write('data',36);h.writeUInt32LE(n*2,40);for(let i=0;i<n;i++)h.writeInt16LE(Math.max(-32768,Math.min(32767,Math.round(a[i]*32767))),44+i*2);return h;};
const go=async(name,len,code)=>{const s=await p.evaluate(async([len,code])=>{window.__len=len;const o=__gaya;o.audio();o.bgmReset&&o.bgmReset();eval('(o=>{'+code+'})')(o);const r=await window.__c.startRendering();const L=r.getChannelData(0),R=r.getChannelData(1),d=new Float32Array(L.length*2);for(let i=0;i<L.length;i++){d[2*i]=L[i];d[2*i+1]=R[i];}let t='';const u=new Uint8Array(d.buffer);for(let i=0;i<u.length;i+=32768)t+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(t);},[len,code]);const B=Buffer.from(s,'base64');fs.writeFileSync(`${dir}/${name}.wav`,wav(new Float32Array(B.buffer,B.byteOffset,B.length/4)));};
for(const [n,c] of [['maru','◯'],['batsu','✕'],['sankaku','△'],['shikaku','□']]){await go('say_'+n,1,`o.tone('${c}',.1)`);await go('chat_'+n,1,`o.tone('${c}',.1,o.LV.chat)`);}
await go('count',1,'o.count(.1)');await go('count_turn',1,'o.count(.1,.6)');await go('tick_1',1,'o.tick(.1,true)');await go('tick_2',1,'o.tick(.1,false)');
for(const k of ['room','hall','few'])for(let i=0;i<(k==='few'?1:4);i++)await go(`laugh_${k}_${i}`,3,`o.SET.laugh='${k}';o.laugh(.05)`);
for(const k of ['wind','cricket','bell'])await go('hush_'+k,3,`o.SET.hush='${k}';o.hush(.05)`);
for(const m of ['pop','game'])await go('bgm_'+m,16.5,`o.SET.bgm='${m}';o.bgmStart(.05)`);
await go('bgm',16.5,"o.SET.bgm='funk';o.bgmStart(.05)");
await b.close();})();
