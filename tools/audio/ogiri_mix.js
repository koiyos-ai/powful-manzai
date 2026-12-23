// 大喜利ライブの音量を測る(1/2): ogiri-play.html が鳴らす音を、ゲームと同じ経路で1つずつ WAV に書き出す
// 使い方(ポート8090の静的サーバを立てて): node tools/audio/ogiri_mix.js 出力フォルダ → python3 tools/audio/ogiri_mix.py 出力フォルダ
const {chromium}=require('playwright');const fs=require('fs');const dir=process.argv[2];fs.mkdirSync(dir,{recursive:true});
(async()=>{const b=await chromium.launch();const p=await b.newPage();const er=[];p.on('pageerror',e=>er.push(e.message));
await p.addInitScript(()=>{window.__len=3;const O=window.OfflineAudioContext;window.AudioContext=function(){const c=new O(2,48000*window.__len,48000);c.resume=()=>Promise.resolve();c.close=()=>{};window.__c=c;return c;};});
await p.goto('http://localhost:8090/ogiri-play.html');await p.waitForFunction(()=>window.__ogiri);
const names=await p.evaluate(async()=>{const o=__ogiri;o.audio();for(const n of ['laugh_few_1','laugh_room_1','laugh_room_2','laugh_room_3','laugh_hall_1','laugh_hall_2','laugh_hall_3','shin_bell','bgm_pop_100','bgm_pop_120','bgm_pop_140'])await o.load(n);return Object.keys(o.SE);});
const wav=a=>{const n=a.length,h=Buffer.alloc(44+n*2);h.write('RIFF',0);h.writeUInt32LE(36+n*2,4);h.write('WAVEfmt ',8);h.writeUInt32LE(16,16);h.writeUInt16LE(1,20);h.writeUInt16LE(2,22);h.writeUInt32LE(48000,24);h.writeUInt32LE(192000,28);h.writeUInt16LE(4,32);h.writeUInt16LE(16,34);h.write('data',36);h.writeUInt32LE(n*2,40);for(let i=0;i<n;i++)h.writeInt16LE(Math.max(-32768,Math.min(32767,Math.round(a[i]*32767))),44+i*2);return h;};
const go=async(name,len,code)=>{const s=await p.evaluate(async([len,code])=>{window.__len=len;const o=__ogiri;o.audio();await eval('(async o=>{'+code+'})')(o);const r=await window.__c.startRendering();const L=r.getChannelData(0),Rr=r.getChannelData(1),d=new Float32Array(L.length*2);for(let i=0;i<L.length;i++){d[2*i]=L[i];d[2*i+1]=Rr[i];}let t='';const u=new Uint8Array(new Float32Array(d).buffer);for(let i=0;i<u.length;i+=32768)t+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(t);},[len,code]);const B=Buffer.from(s,'base64');fs.writeFileSync(`${dir}/${name}.wav`,wav(new Float32Array(B.buffer,B.byteOffset,B.length/4)));};
for(const n of names)await go('se_'+n,3,n==='join'?'o.SE.join(4)':`o.SE.${n}()`);
for(const q of [2,3,4,5])await go('laugh_'+q,3,`o.laugh(${q})`);
await go('bgm',19,"o.SET.bgm='on';o.bgmStage(0);");
fs.writeFileSync(dir+'/names.json',JSON.stringify(names));console.log(names.join(),er);await b.close();})();
