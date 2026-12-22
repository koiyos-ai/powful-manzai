// 大喜利ライブ(ogiri-proto.html)の難しさを、仮のプレイヤーに遊ばせて試算する。
// 使い方: node tools/ogiri_sim.js [回数=400] [秒=60]
// ルールと値は ogiri-proto.html の RULES の範囲をそのまま読む(ここには書かない)。人の速さは仮の値なので、出てくる数は目安【試算】。
const fs=require('fs'),path=require('path'),h=fs.readFileSync(path.join(__dirname,'../ogiri-proto.html'),'utf8');
const M={};new Function('M',h.slice(h.indexOf('/*RULES'),h.indexOf('/*RULES ここまで'))+';Object.assign(M,{LV,CAP,FIRST,WHITE,GRACE,RESCUE,mix,pts,solvable,draw})')(M);
const vary=(m,s=.3)=>m*Math.exp(s*Math.sqrt(-2*Math.log(1-Math.random()))*Math.cos(6.283*Math.random())-s*s/2);
// goal=何個までつなぐか hand=手の遅さ(1.7=遅い 1.2=ふつう .8=速い)。長い1本を育てつつ、余りを短く片づける
function play(lv,T,goal,hand){
  let B=[],t=0,next=0,score=0,over=0,first=true;const cnt=()=>B.reduce((a,b)=>a+b.n,0),has=b=>B.includes(b);
  const refill=()=>{B=[];for(let i=first?0:1;i<M.FIRST;i++)B.push(M.draw(B,t/T,lv));first=false;next=t+M.mix(lv.iv,t/T);};refill();
  const pass=d=>{const e=t+d;while(next<=e&&next<T){t=next;if(cnt()>=M.CAP&&M.solvable(B)){over++;t+=M.WHITE;refill();return true;}B.push(M.draw(B,t/T,lv));next=t+Math.max(M.mix(lv.iv,t/T),cnt()>=M.CAP?M.GRACE:0);}
    if(!M.solvable(B)&&next>t+M.RESCUE)next=t+M.RESCUE;t=e;return false;};
  while(t<T){
    const done=B.find(b=>!b.l&&!b.r);if(done){B.splice(B.indexOf(done),1);score+=M.pts(done.n);pass(vary(.35*hand));continue;}
    const S=B.filter(b=>!b.l).sort((a,b)=>b.n-a.n),top=S[0],n=cnt();
    if(pass(vary((.4+.03*B.length+.05*new Set(B.flatMap(b=>[b.l,b.r]).filter(Boolean)).size)*hand))||!top||!has(top))continue; // 目で探す
    const end=r=>B.find(b=>!b.r&&b.l===r),mid=r=>B.filter(b=>b.r&&b.l===r);let act=null;
    if((top.n+1>=goal||n>=M.CAP-1||T-t<4*hand)&&end(top.r))act=[top,end(top.r)];
    if(!act&&top.n+1<goal){const m=mid(top.r).sort((a,b)=>(!!end(b.r)+mid(b.r).length)-(!!end(a.r)+mid(a.r).length))[0];if(m&&Math.random()<.85)act=[top,m];}
    if(!act)for(const s of S.slice(1)){const e=end(s.r);if(e){act=[s,e];break;}}
    if(!act&&(n>=M.CAP-3||S.length<2)&&end(top.r))act=[top,end(top.r)];
    if(!act)for(const s of S.slice(1)){const m=mid(s.r)[0];if(m){act=[s,m];break;}}
    if(!act){pass(.3);continue;}
    if((Math.random()<.07&&pass(vary(.6*hand)))||pass(vary(.6*hand))||!act.every(has)||t>=T)continue; // 7%は形を見まちがえる
    act[0].r=act[1].r;act[0].n+=act[1].n;B.splice(B.indexOf(act[1]),1);
  }
  return {score,over};
}
const N=+process.argv[2]||400,T=+process.argv[3]||60;
for(const [k,lv] of Object.entries(M.LV)){console.log(`■ ${k} ${T}秒 成功ライン${lv.goal*T/60}`);
  for(const [name,hand] of [['遅い',1.7],['ふつう',1.2],['速い',.8]])console.log(`  手が${name}: `+[2,3,4,6].map(g=>{const r=Array.from({length:N},()=>play(lv,T,g,hand)),a=r.map(x=>x.score).sort((x,y)=>x-y),ok=a.filter(x=>x>=lv.goal*T/60).length/N;return `${g}個まで=平均${(a.reduce((x,y)=>x+y,0)/N).toFixed(0)}(${a[N*.1|0]}〜${a[N*.9|0]}) 成功${(ok*100).toFixed(0)}% 真っ白${(r.reduce((x,y)=>x+y.over,0)/N).toFixed(1)}回`;}).join(' / '));}
