// 新しい漫才プレイ(manzai2/)と今の漫才プレイ(manzai-play.html)が、同じ打線・能力・叩き方で同じ点になるか確かめる。
// 足した叩き方(manzai2/waza.js の WAZA)は、全部切ってから比べる。足した叩き方そのものは check_waza.js で確かめる。
// 打線・能力・特殊能力・叩くずれを乱数で作り、両方のページに同じ時刻のタップを入れて、育成へ返す記録(pm_result)を丸ごと比べる。
// 使い方: リポジトリの一番上で  python3 -m http.server 8090  を動かしておき、
//   NODE_PATH=$(npm root -g) node tools/manzai2/check_same.js [乱数の種] [回数]      (Playwright が要る。14回で約20秒)
const {chromium}=require("playwright");
const HOST="http://127.0.0.1:8090/";
let seed=+process.argv[2]||1; const N=+process.argv[3]||14;
const rnd=()=>(seed=(seed*1103515245+12345)&0x7fffffff)/0x7fffffff, pick=a=>a[Math.floor(rnd()*a.length)], int=(a,b)=>a+Math.floor(rnd()*(b-a+1));
const TAGS={"ツカミ":["自己紹介","ギャグ"],"フリ":["日常","説明","持論","妄想"],"ボケ":["あるある","誇張","裏切り","動き","ひねり"],"ツッコミ":["直球","例え","ノリ","説明","スカシ"],"オチ":["裏切り","回収"]};
const KIND=["ツカミ","フリ","ボケ","ツッコミ","ボケ","ツッコミ","ボケ","ツッコミ","オチ"], ABIL=["ボケ","ツッコミ","大喜利","トーク","演技"];
const GOLD=["◎しゃべくりの神","◎憑依","◎会場ジャック","◎伝説のネタ","◎ボケの怪物","◎ツッコミの鬼","◎一心同体"];

const lineup=()=>KIND.map((k,j)=>{ const kind=j>1&&j<8&&rnd()<.25?pick(["フリ","ボケ","ツッコミ"]):k; return {kind,tag:pick(TAGS[kind]),pow:int(1,9)}; });
function makeCase(i){
  const kind=pick(["theater","theater","award","gp"]), q=pick([.03,.06,.1,.16]);     // q=叩くずれの大きさ(秒)
  const hb=i%6===5?null:{kind, turn:10+i, trust:int(0,100), startTemp:int(0,69), abil:Object.fromEntries(ABIL.map(a=>[a,int(20,99)])),
    tok:rnd()<.6?[pick(GOLD),pick(GOLD)]:[], tokEnv:{pop:50,hp:60}, perfectRef:rnd()<.5?undefined:pick([108,113,118])};
  if(hb&&kind==="award"){ hb.round={name:"2回戦",id:1}; hb.stage=pick([null,"final1","final2"]); }
  if(hb&&kind==="theater"&&rnd()<.25) hb.freezeTemp=hb.forceSuberi=true;
  return {hb, style:pick(["shab","konto"]), lineup:{v:2,shab:{parts:lineup()},konto:{parts:lineup()}}, ofs:pick([0,0,0,30,-20]),
    r:Array.from({length:40},()=>[(rnd()+rnd()-1)*q*1.3,rnd(),rnd(),rnd(),rnd()]), stray:Array.from({length:6},()=>rnd()*48)};
}
// ページの中で動く。時計とタップを手で入れて、最後の状態と pm_result を返す
function perform({q,old}){
  const taps=[], down=t=>taps.push([t,1]), up=t=>taps.push([t,0]);
  window.requestAnimationFrame=()=>0; userOffsetMs=q.ofs; actx={currentTime:0};
  (old?["sfxMiss","sfxTap","sfxLaugh"]:[]).forEach(n=>{ window[n]=()=>{}; });
  if(!old){ Object.keys(WAZA).forEach(k=>{ WAZA[k]=false; }); ["guide","tap","finale","miss","laugh","hush"].forEach(n=>{ Sound[n]=()=>{}; }); }
  const song=SONGS[q.style], spb=60/song.bpm, neta=getNeta(q.style), base=buildChart(neta), chart=old?base:wazaChart(neta), t0=2;
  G=Object.assign(newGState(q.style,neta,chart,stageStartTemp(),partNotesOf(chart)),{song,spb,t0,playStart:0,songDuration:30});
  if(!old) buildCards();
  base.forEach((c,i)=>{ const [j,a,b,d,e]=q.r[i%40], t=c.beat*spb+j; if(a<.08) return;                         // たまに叩かない
    if(c.type==="roll"){ for(let k=0;k<1+Math.floor(b*9);k++){ down(t+k*(.07+.05*d)); up(t+k*(.07+.05*d)+.03); } }
    else if(c.type==="hold"){ down(t); up(t+(b<.3?.1+.25*d:.42+.1*d)); }
    else{ down(t); up(t+.05); if(e<.08){ down(t+.12); up(t+.15); } } });
  q.stray.forEach(x=>{ down(x*spb+.013); up(x*spb+.03); });                                                      // 札のない所でも叩く
  taps.sort((x,y)=>x[0]-y[0]);
  for(let f=0,k=0;f<1500;f++){
    const t=f/60;
    for(;k<taps.length&&t0+taps[k][0]<=t;k++){ const u=t0+taps[k][0];
      if(old){ actx.currentTime=u; renderLoop(); taps[k][1]?handleTap():handleRelease(); } else{ wazaSettle(u); taps[k][1]?wazaTap(u):wazaRelease(u); } }
    if(old){ actx.currentTime=t; renderLoop(); } else wazaSettle(t);
  }
  const state={score:G.score,temp:G.temp,counts:G.counts,max:G.maxCombo,combos:G.firedCombos,left:G.notes.filter(n=>!n.judged).length};
  old?finishGame():finish();
  return {state, result:localStorage.getItem("pm_result")};
}
(async()=>{
  const b=await chromium.launch(), page=async()=>{ const p=await (await b.newContext()).newPage(); p.on("pageerror",e=>{ console.log("エラー",e.message); process.exitCode=1; }); return p; };
  const pages=[[await page(),"manzai-play.html",true],[await page(),"manzai2/index.html",false]];
  let ng=0; const sum={};
  for(let i=0;i<N;i++){
    const q=makeCase(i);
    const [a,z]=await Promise.all(pages.map(async([p,url,old])=>{
      await p.goto(HOST+"credits.html");
      await p.evaluate(q=>{ localStorage.clear(); if(q.hb) localStorage.setItem("pm_honban",JSON.stringify(q.hb)); localStorage.setItem("pm_lineup",JSON.stringify(q.lineup)); },q);
      await p.goto(HOST+url); if(!old) await p.waitForSelector("body.ready");
      return p.evaluate(perform,{q,old});
    }));
    if(JSON.stringify(a)!==JSON.stringify(z)){ ng++; console.log("ちがう",i,q.style,JSON.stringify(q.hb),"\n  今:",JSON.stringify(a.state),"\n  新:",JSON.stringify(z.state)); }
    Object.entries(a.state.counts).forEach(([k,v])=>{ sum[k]=(sum[k]||0)+v; }); sum.combo=(sum.combo||0)+a.state.combos.length;
  }
  console.log(`同じ ${N-ng} / ちがう ${ng}  判定の数 ${JSON.stringify(sum)}`); if(ng) process.exitCode=1;
  await b.close();
})();
