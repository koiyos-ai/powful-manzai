// 足した叩き方(manzai2/waza.js)が、決めたとおりに判定されるか確かめる。
//   ①どのタグの並びでも、全部ぴったりなら全部ピタッ!になる(札どうしがぶつからない) ②間・ため・食い気味・言い合いの、ずれたときの判定
//   ③叩き方を元に戻しても①が成り立つ
// 使い方: リポジトリの一番上で  python3 -m http.server 8090  を動かしておき、
//   NODE_PATH=$(npm root -g) node tools/manzai2/check_waza.js      (Playwright が要る。約3秒)
const {chromium}=require("playwright");
const TAGS=[["ツカミ","自己紹介"],["ツカミ","ギャグ"],["フリ","日常"],["フリ","説明"],["フリ","持論"],["フリ","妄想"],["ボケ","あるある"],["ボケ","誇張"],["ボケ","裏切り"],["ボケ","動き"],["ボケ","ひねり"],["ツッコミ","直球"],["ツッコミ","例え"],["ツッコミ","ノリ"],["ツッコミ","説明"],["ツッコミ","スカシ"],["オチ","裏切り"],["オチ","回収"]];
// ページの中で動く。cases=[{parts, off:切るスイッチ, act:{札の番号:動き}}]。動き: 数=そのずれ(秒)で叩く・離す / null=叩かない / 間の札は数があるときだけ叩く
function run(cases){
  window.requestAnimationFrame=()=>0; userOffsetMs=0; actx={currentTime:0}; const none=()=>{};
  ["showStamp","puff","waha","renderHeat","cutIn","showComboBanner","cueAbil"].forEach(k=>{ window[k]=none; }); [Sound,Stage].forEach(o=>Object.keys(o).forEach(k=>{ if(typeof o[k]==="function"&&k!=="now"&&k!=="pt") o[k]=none; }));   // 音と飾りと舞台の絵は出さない(遅くなるため)
  return cases.map(q=>{
    WAZA.on=!q.off;
    const neta=q.parts.map(([kind,tag,pow])=>({kind,tag,pow})), chart=wazaChart(neta), spb=.4, t0=2, ev=[];
    G=Object.assign(newGState("shab",neta,chart,0,partNotesOf(chart)),{song:SONGS.shab,spb,t0,playStart:0,songDuration:30}); G.all=null; buildCards();
    G.all.forEach((n,i)=>{ const has=q.act&&i in q.act, a=has?q.act[i]:0, t=n.beat*spb+(a||0); if(has&&a===null) return;
      if(n.type==="wait"){ if(has) ev.push([t,1],[t+.03,0]); }
      else if(n.type==="release") ev.push([t,0]);
      else if(n.charge) ev.push([t,1]);
      else if(n.type==="roll") for(let k=0;k<7;k++) ev.push([t+k*.1,1],[t+k*.1+.03,0]);
      else if(n.type==="hold") ev.push([t,1],[(n.beat+n.holdBeats)*spb+.01,0]);
      else ev.push([t,1],[t+.03,0]); });
    ev.sort((x,y)=>x[0]-y[0]);
    for(let f=0,k=0;f<660;f++){ const t=f/30; for(;k<ev.length&&t0+ev[k][0]<=t;k++){ const u=t0+ev[k][0]; wazaSettle(u); ev[k][1]?wazaTap(u):wazaRelease(u); } wazaSettle(t); }
    let gap=9; G.all.forEach((n,i)=>{ if(i) gap=Math.min(gap,n.beat-G.all[i-1].beat); });
    return {n:G.totalNotes, sum:Object.values(G.counts).reduce((a,b)=>a+b), acc:pmResult().acc, gap, j:G.all.map(n=>n.j), kinds:G.all.map(n=>n.type+(n.cut?"/cut":n.rally>=0?"/rally":n.swap?"/swap":n.charge?"/charge":n.partIdx<0?"/fin":""))};
  });
}
(async()=>{
  const b=await chromium.launch(), p=await b.newPage(); p.on("pageerror",e=>{ console.log("エラー",e.message); process.exitCode=1; });
  await p.goto("http://127.0.0.1:8090/manzai2/index.html"); await p.waitForSelector("body.ready");
  const ng=[], ok=(name,c)=>{ if(!c) ng.push(name); };
  // ①③ 18種類のタグの「前と次」324通りが全部出るように、一筆書きで並べて9つずつに切る(威力3段階)
  const left=TAGS.map(()=>TAGS.map((_,j)=>j)), stack=[0], path=[]; while(stack.length){ const v=stack[stack.length-1]; left[v].length?stack.push(left[v].pop()):path.push(stack.pop()); }
  const decks=[]; for(let i=0;i<path.length-1;i+=8) [2,5,8].forEach(w=>decks.push(Array.from({length:9},(_,k)=>[...TAGS[path[(i+k)%(path.length-1)]],w])));
  const seen=new Set(); decks.forEach(d=>d.forEach((x,k)=>{ if(k) seen.add(d[k-1].join()+">"+x.join()); })); ok("324通り×威力3段階が出ていない "+seen.size, seen.size===324*3);
  let gap=9;
  for(const off of [false,true]){
    const r=await p.evaluate(run,decks.map(parts=>({parts,off})));
    r.forEach((x,i)=>{ if(!off) gap=Math.min(gap,x.gap); ok("全部ぴったり 切="+off+" "+decks[i].map(d=>d[1]+d[2])+" "+x.j, x.acc===100&&x.sum===x.n&&x.j.every(j=>j==="perfect")); });
  }
  // ② 1枚だけ動きを変える
  const deck=w=>[["ツカミ","ギャグ",w],["フリ","日常",w],["フリ","持論",w],["ボケ","誇張",w],["ツッコミ","直球",w],["フリ","説明",w],["ツッコミ","スカシ",w],["ボケ","裏切り",w],["オチ","回収",w]];
  const W={2:[.075,.138,.207],5:[.065,.12,.18],8:[.052,.096,.144]}, one=async(w,act,off)=>(await p.evaluate(run,[{parts:deck(w),act,off}]))[0];
  for(const w of [2,5,8]){
    const k=(await one(w,{})).kinds, at=s=>k.indexOf(s), [P,Gd,B]=W[w], [LP,LG,LB]=W[2], T=async(name,i,a,want,others)=>{ const r=await one(w,Object.assign({[i]:a},others)); ok(`${name} 威力${w} ${a}→${r.j[i]}(${want})`, r.j[i]===want&&r.sum===r.n&&r.j.every((j,x)=>x===i||others&&x in others||j==="perfect")); };
    const wait=at("wait"), rel=at("release"), ch=at("tap/charge"), cut=at("tap/cut"), hold=at("hold"), ra=at("tap/rally");
    for(const s of [-1,1]){ await T("間を叩いた",wait,s*.05,"bad"); await T("ため・離す",rel,s*(LP-.01),"perfect"); await T("ため・離す",rel,s*(LG-.01),"good"); await T("ため・離す",rel,s*(LB-.01),"bad"); await T("食い気味",cut,s*(P-.005),"perfect"); await T("食い気味",cut,s*(Gd-.005),"good"); await T("言い合い",ra+2,s*(P-.005),"perfect"); await T("ため・押す",ch,s*(Gd-.005),"good"); }
    await T("間の前のほう",wait,-(B-.01),"bad"); await T("間のあと(次の札には早すぎる)",wait,Gd+.02,"perfect"); await T("離すのが早すぎ",rel,-.33,"bad"); await T("離さない",rel,null,"bad"); for(const s of [-1,1]) await T("長押し・押す",hold,s*(Gd-.005),"good"); await T("長押しを押さない",hold,null,"miss"); await T("食い気味をのがす",cut,null,"miss"); await T("言い合いの2回目をのがす",ra+1,null,"miss");
    await T("押さない",ch,null,"miss",{[rel]:null}); { const r=await one(w,{[ch]:null,[rel]:null}); ok("押さない→離すもシーン 威力"+w,r.j[rel]==="miss"&&r.sum===r.n); }
    { const r=await one(w,{[ch]:.25}); ok(`押すのが遅れても、離すのは間に合う 威力${w} ${r.j[ch]},${r.j[rel]}`,r.j[ch]==="miss"&&r.j[rel]==="perfect"); }
  }
  console.log(`いちばん近い札どうし ${gap}拍 / NG ${ng.length}`); ng.slice(0,20).forEach(x=>console.log("NG",x)); if(ng.length) process.exitCode=1;
  await b.close();
})();
