// 大喜利ライブ(ogiri-proto.html)の難しさを、仮のプレイヤーに遊ばせて試算する。
// 使い方: node tools/ogiri_sim.js [回数=400] [秒=60] [ボーナス=ページの値] [難しさ]
// ルールと値は ogiri-proto.html の RULES の範囲をそのまま読む(ここには書かない)。人の速さは仮の値なので、出てくる数は目安【試算】。
const fs=require('fs'),path=require('path'),h=fs.readFileSync(path.join(__dirname,'../ogiri-proto.html'),'utf8');
const M={};new Function('M',h.slice(h.indexOf('/*RULES'),h.indexOf('/*RULES ここまで'))+';Object.assign(M,{LV,CAP,FIRST,WHITE,GRACE,RESCUE,BONUS,mix,pts,kinds,hit,solvable,topic,draw})')(M);
const vary=(m,s=.3)=>m*Math.exp(s*Math.sqrt(-2*Math.log(1-Math.random()))*Math.cos(6.283*Math.random())-s*s/2);
// goal=何個までつなぐか aim=お題の色をねらうか hand=手の遅さ(1.7=遅い 1.2=ふつう .8=速い)
function play(lv,T,goal,aim,hand,bonus){
  let B=[],t=0,next=0,score=0,over=0,hits=0,taps=0,first=true,od=M.topic(null,lv);const cnt=()=>B.reduce((a,b)=>a+b.n,0),has=b=>B.includes(b);
  const refill=()=>{B=[];for(let i=first?0:1;i<M.FIRST;i++)B.push(M.draw(B,t/T,lv,od));first=false;next=t+M.mix(lv.iv,t/T);};refill();
  const pass=d=>{const e=t+d;while(next<=e&&next<T){t=next;if(cnt()>=M.CAP&&M.solvable(B)){over++;t+=M.WHITE;refill();return true;}B.push(M.draw(B,t/T,lv,od));next=t+Math.max(M.mix(lv.iv,t/T),cnt()>=M.CAP?M.GRACE:0);}
    if(!M.solvable(B)&&next>t+M.RESCUE)next=t+M.RESCUE;t=e;return false;};
  const step=(a,z)=>{const S=M.kinds(lv,t/T),k=S.length,d=(S.indexOf(a.r)-S.indexOf(z.l)+k)%k;return Math.min(d,k-d);}; // どちらかを何回タップすれば合うか
  while(t<T){
    const done=B.find(b=>!b.l&&!b.r);if(done){B.splice(B.indexOf(done),1);score+=M.pts(done.n);if(M.hit(done,od)){score+=bonus;hits++;od=M.topic(od,lv);}pass(vary(.35*hand));continue;}
    if(pass(vary((.4+.03*B.length+(aim?.15:0))*hand)))continue; // 目で探す
    const L=B.filter(b=>!b.l&&b.r),R=B.filter(b=>!b.r&&b.l),Ms=B.filter(b=>b.l&&b.r),n=cnt();if(!L.length||!R.length){pass(.2);continue;}
    const near=(a,C)=>C.slice().sort((x,y)=>step(a,x)-step(a,y))[0],full=n>=M.CAP-1||T-t<4*hand;
    let a=L.slice().sort((x,y)=>(aim?(y.a===od.a)-(x.a===od.a):0)||y.n-x.n)[0],z=null;const good=aim?R.filter(b=>b.z===od.z):R;
    if(a.n+1<goal&&!full&&Ms.length)z=near(a,Ms);
    else if(aim&&a.a===od.a&&good.length)z=near(a,good);
    else if(aim&&!full){ // 色が足りない: 余りを片づけて待つ
      const o=L.filter(b=>b.a!==od.a),e=R.filter(b=>b.z!==od.z);if(n>=M.CAP-4&&(o.length||L.length>1)&&(e.length||R.length>1)){a=o[0]||L[1];z=near(a,e.length?e:R);}}
    else z=near(a,R);
    if(!z){pass(.3);continue;}
    const c=step(a,z);if(pass(vary((.6+.22*c)*hand))||!has(a)||!has(z)||t>=T)continue;taps+=c;
    a.r=z.r;a.n+=z.n;a.z=z.z;B.splice(B.indexOf(z),1);
  }
  return {score,over,hits,taps};
}
if(require.main===module){const N=+process.argv[2]||400,T=+process.argv[3]||60,bo=process.argv[4]?+process.argv[4]:M.BONUS;
for(const [k,lv] of Object.entries(M.LV)){if(process.argv[5]&&process.argv[5]!==k)continue;console.log(`■ ${k} ${T}秒 ボーナス${bo} 成功ライン${lv.goal*T/60}`);
  for(const [name,hand] of [['遅い',1.7],['ふつう',1.2],['速い',.8]])for(const aim of [0,1])console.log(`  手が${name}・お題を${aim?'ねらう':'見ない'}: `+[2,3,4,6].map(g=>{const r=Array.from({length:N},()=>play(lv,T,g,aim,hand,bo)),m=f=>(r.reduce((x,y)=>x+y[f],0)/N).toFixed(1);return `${g}個=${(+m('score')).toFixed(0)}(成功${(100*r.filter(x=>x.score>=lv.goal*T/60).length/N).toFixed(0)}% 的中${m('hits')} 白${m('over')} タップ${(+m('taps')).toFixed(0)})`;}).join(' / '));}}
module.exports={M,play};
