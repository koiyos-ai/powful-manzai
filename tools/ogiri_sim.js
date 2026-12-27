// 大喜利ライブ(ogiri-play.html)の難しさを、仮のプレイヤーに遊ばせて試算する。
// 使い方: node tools/ogiri_sim.js [回数=400] [秒=60] [難しさ]
// ルールと値は ogiri-play.html の RULES の範囲をそのまま読む(ここには書かない)。人の速さは仮の値なので、出てくる数は目安【試算】。
const fs=require('fs'),path=require('path'),h=fs.readFileSync(path.join(__dirname,'../ogiri-play.html'),'utf8');
const M={};new Function('M',h.slice(h.indexOf('/*RULES'),h.indexOf('/*RULES ここまで'))+';Object.assign(M,{LV,CAP,FIRST,WHITE,GRACE,TOPIC,mix,pts,hit,solvable,topic,draw,filling,wait,deal})')(M);
const vary=(m,s=.3)=>m*Math.exp(s*Math.sqrt(-2*Math.log(1-Math.random()))*Math.cos(6.283*Math.random())-s*s/2);
// goal=何個までつなぐか aim=お題の色をねらうか toss=何個たまったら捨てるか(99=捨てない・5=早めに捨てる) hand=手の遅さ(1.7=遅い 1.2=ふつう .8=速い) wait=この点に届かない答えは、余裕があるうちは完成させない(0=すぐ答える)
// 手を選ぶときの点は、得点を9で割った大きさで比べる(ほかの加点とつり合う大きさ)
function play(lv,T,goal,aim,toss,hand,wait=0){
  let B=[],fill=false,t=0,next=0,score=0,over=0,hits=0,tossed=0,full=0,log=[],first=true,la=0,ts=0,ln=0,rep=0,od=M.topic(null,lv),ot=0;const cnt=()=>B.reduce((a,b)=>a+b.n,0),has=b=>B.includes(b);
  const refill=()=>{B=[];for(let i=first?0:1;i<M.FIRST;i++)B.push(M.draw(B,t/T,lv,od));first=false;next=t+M.mix(lv.iv,t/T);};refill();
  const newOd=()=>{od=M.topic(od,lv);ot=t;};
  const pass=d=>{const e=t+d;fill=M.filling(cnt(),fill);if(fill)next=Math.min(next,t+M.wait(1,t/T,lv));while(next<=e&&next<T){t=next;if(cnt()>=M.CAP&&M.solvable(B)){over++;newOd();ot+=M.WHITE;t+=M.WHITE;fill=false;la=t;ts=0;refill();return true;}B.push(...M.deal(B,t/T,lv,od,fill));fill=M.filling(cnt(),fill);next=t+Math.max(M.wait(fill,t/T,lv),cnt()>=M.CAP?M.GRACE:0);}
    t=e;if(t-ot>=M.TOPIC)newOd();return false;};
  while(t<T){
    const done=B.find(b=>!b.l&&!b.r);if(done){B.splice(B.indexOf(done),1);const on=M.hit(done,od),p=M.pts({n:done.n,on,dt:t-la,toss:ts,rep:rep=done.n===ln?rep+1:0});la=t;ts=0;ln=done.n;log.push(p);score+=p;if(on)hits++;if(p===81)full++;pass(vary(.35*hand));continue;}
    if(pass(vary((.4+.03*B.length+.04*new Set(B.flatMap(b=>[b.l,b.r]).filter(Boolean)).size+(aim?.1:0))*hand)))continue; // 目で探す
    // できる手に点をつけて、いちばん得な手を選ぶ
    const n=cnt(),late=T-t<5*hand,room=M.CAP-n,on=(b,k)=>aim&&b[k]===od[k],L=B.filter(b=>!b.l&&b.r),R=B.filter(b=>!b.r&&b.l),Ms=B.filter(b=>b.l&&b.r);let act=null,best=0;
    const put=(v,a)=>{if(v>best){best=v;act=a;}};
    for(const a of L){
      for(const z of R)if(z.l===a.r){const A=on(a,'a'),Z=on(z,'z');const q=a.n+z.n,p=M.pts({n:q,on:A&&Z,dt:t-la,toss:ts,rep:q===ln?rep+1:0});if(p<wait&&!late&&room>3)continue;put(p/9+(late?1:0)+(room<4?1.5:0)-(A!==Z&&!late&&room>2?1.5:0),[a,z]);} // お題の色の片割れは、なるべくとっておく
      if(a.n+1<goal&&!late&&room>1)for(const m of Ms)if(m.l===a.r)put(a.n*(room<4?.5:1)+(on(a,'a')?1:0)+(R.some(r=>r.l===m.r&&(!aim||on(r,'z')))?(on(a,'a')?3:1.2):0),[a,m]);
    }
    if(toss<99&&n>=toss&&best<2){ // 捨てる: 色の合わない端か、つながる相手のいないパーツ
      const lone=b=>b.l&&!B.some(o=>o!==b&&o.r===b.l)||b.r&&!B.some(o=>o!==b&&o.l===b.r),off=b=>aim&&!b.l&&!on(b,'a')||aim&&!b.r&&!on(b,'z');
      const b=B.filter(b=>b.n===1).map(b=>[b,(lone(b)?1:0)+(off(b)?1.5:0)]).sort((x,y)=>y[1]-x[1])[0];
      if(b&&b[1]>=1&&!late){if(!pass(vary(.4*hand))&&has(b[0])){B.splice(B.indexOf(b[0]),1);tossed++;ts++;}continue;}}
    if(!act){pass(.3);continue;}
    if((Math.random()<.07&&pass(vary(.6*hand)))||pass(vary(.6*hand))||!act.every(has)||t>=T)continue; // 7%は形を見まちがえる
    const [a,z]=act;a.r=z.r;a.n+=z.n;a.z=z.z;B.splice(B.indexOf(z),1);
  }
  return {score,over,hits,tossed,full,log};
}
if(require.main===module){const N=+process.argv[2]||400,T=+process.argv[3]||60;
for(const [k,lv] of Object.entries(M.LV)){if(process.argv[4]&&process.argv[4]!==k)continue;console.log(`■ ${k} ${T}秒 成功ライン${lv.goal*T/60}`);
  for(const [name,hand] of [['遅い',1.7],['ふつう',1.2],['速い',.8]])for(const [w,aim,toss,wait=0] of [['色を見ない・捨てない',0,99],['色を見ない・9個で捨てる',0,9],['色をねらう・捨てない',1,99],['色をねらう・9個で捨てる',1,9],['色をねらう・早めに捨てる',1,5],['色をねらう・27点まで粘る',1,99,27],['色をねらう・54点まで粘る',1,99,54]])console.log(`  手が${name}・${w}: `+[2,4,6].map(g=>{const r=Array.from({length:N},()=>play(lv,T,g,aim,toss,hand,wait)),m=f=>(r.reduce((x,y)=>x+y[f],0)/N).toFixed(1);return `${g}個=${(+m('score')).toFixed(0)}(成功${(100*r.filter(x=>x.score>=lv.goal*T/60).length/N).toFixed(0)}% 的中${m('hits')} 満点${m('full')} 白${m('over')} 捨${(+m('tossed')).toFixed(0)})`;}).join(' / '));}}
module.exports={M,play};
