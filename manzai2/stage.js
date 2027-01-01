/* 漫才プレイ: 舞台の絵(背景・二人・マイク・光・客席)。
   舞台の絵(高さ312点)・キャラ(192点の枠)・客席を、どれも同じ大きさの点でキャンバスに描き、そのまま拡大する。
   絵はすべて今のゲームにあるもの。客席だけは、今の客席の絵から人を切り抜いたもの(tools/manzai2/build_aud.py) */
const Stage=(function(){
  const U=p=>"../"+p, SH=312, CX=54;             // CX=マイクから二人の体の中心まで
  const FEET={theater:45, m1:31, revival:31, final:31, yose:14}[STAGE_KEY];   // 足の下端(舞台の絵の下から)
  const FY=SH-FEET, SHOW=SH-Math.max(0,FEET-20);          // SHOW=見せる高さ。足より手前の床は隠して、その分を札の通り道に回す
  const WARM={theater:1, revival:.8, final:.6, m1:.5, yose:.35}[STAGE_KEY];   // 温まったときの明るさ。もとから明るい舞台ほど弱くする(白く飛ばさない)
  // 客席の部品(aud.png の中の x,y,幅,高さ, 置く x,y(, 手の持ち主))
  const AUD={"p":[[0,0,44,66,0,42],[45,0,63,70,40,38],[109,0,46,56,102,52],[156,0,52,63,148,45],[0,71,72,67,197,41],[73,71,50,57,266,51],[124,71,60,64,314,44]],"h":[[185,71,16,27,37,56,0],[202,71,13,26,139,69,2],[216,71,9,13,260,80,5],[226,71,9,9,317,77,6]],"s":[[0,139,28,25,0,90],[29,139,46,24,36,91],[76,139,55,25,88,90],[132,139,50,23,150,92],[183,139,54,23,208,92],[0,165,52,24,269,91],[53,165,48,23,327,92]]};
  const AUD_W=374, AUD_TOP=38;
  const V={k:1.6, W:250, FH:200, LH:66};         // 画面の割り付け。k=1点の大きさ(CSSのpx) W=横の点の数 FH=下の段の高さ LH=札の通り道の高さ(点)
  const cam={z:1, x:.5, y:.5, tz:1, tx:.5, ty:.5, sp:5, kick:0, shake:0};
  let cs, cf, S, F, el={};

  /* ---- 絵を読む ---- */
  const img={};
  const POSES=["base","lowL","lowR","sideL","sideR","reachL","reachR","upL","upR","banzai"];
  const FACES={hero:["shinken","tsukkomi","katamayu","odoroki","suberi","kuyashii","relax","warai"], yada:["shinken","tsukkomi","odoroki","suberi","relax","warai"]};
  // 読めなかった絵は1度だけ読み直す。それでも駄目なら、その絵が出ないだけで先へ進む
  function load(key,url,again){ return new Promise(ok=>{ const i=new Image(); i.onload=()=>{ img[key]=i; ok(); }; i.onerror=()=>{ if(again) ok(); else setTimeout(()=>load(key,url,true).then(ok),500); }; i.src=url; }); }
  function loadAll(){
    const st=STAGES[STAGE_KEY], L=[load("bg",U(st.bg)), load("aud","aud.png")];
    if(st.front) L.push(load("front",U(st.front)));
    if(st.mic&&STAGE_KEY!=="yose") L.push(load("mic",U(st.mic)));
    ["hero","yada"].forEach(w=>{ POSES.forEach(p=>L.push(load(w+"_"+p,U(`images/px2/${w}_${p}.png`)))); FACES[w].forEach(f=>L.push(load(w+"_f_"+f,U(`images/px2/face_${w}_${f}.png`)))); });
    return Promise.all(L).then(()=>{ const blank=mk(1,1)[0]; ["bg","aud","hero_base","yada_base"].forEach(k=>{ img[k]=img[k]||blank; }); bake(); });
  }
  const mk=(w,h)=>{ const c=document.createElement("canvas"); c.width=w; c.height=h; const x=c.getContext("2d"); x.imageSmoothingEnabled=false; return [c,x]; };
  let bg=null, mic=null, micLit=null, glow=null;
  function bake(){
    // 背景を高さ312点にそろえる(寄席の絵だけは大きさがちがう)
    const w=Math.round(img.bg.width*SH/img.bg.height); let x; [bg,x]=mk(w,SH);
    x.imageSmoothingEnabled=img.bg.height!==SH; x.drawImage(img.bg,0,0,w,SH);
    [mic,x]=mk(w,SH);
    if(img.front) x.drawImage(img.front,0,0);
    if(img.mic) x.drawImage(img.mic,Math.round((w-img.mic.width)/2),FY+9-img.mic.height);
    if(STAGE_KEY==="yose"){   // 演芸グランプリ(絵は仮): 舞台の絵に描いてあるマイクを、その形で切り抜いて使う。前の漫才プレイが手前に置いているマイクの絵は太く、この近さでは顔を隠す
      const k=SH/img.bg.height; x.save(); x.scale(k,k); x.beginPath(); x.ellipse(520,348,17,17,0,0,7); x.rect(514,362,12,154); x.moveTo(554,526); x.ellipse(520,526,34,15,0,0,7); x.clip(); x.setTransform(1,0,0,1,0,0); x.drawImage(bg,0,0); x.restore(); }
    [micLit,x]=mk(w,SH); x.drawImage(mic,0,0); x.globalCompositeOperation="source-atop"; x.fillStyle="rgba(255,240,190,.5)"; x.fillRect(0,0,w,SH);
  }
  // 劇場では、キャラを舞台の明かり(薄暗い暖色)に合わせる(02 §4.8。明るさ90%・セピア18%・彩度92%)。CSSのフィルタと同じ計算
  function warm(x,w,h){
    let d; try{ d=x.getImageData(0,0,w,h); }catch(e){ return; }
    const a=.82, s=.92, p=d.data;
    for(let i=0;i<p.length;i+=4){ if(!p[i+3]) continue;
      const r=p[i]*.9, g=p[i+1]*.9, b=p[i+2]*.9;
      const R=(.393+.607*a)*r+(.769-.769*a)*g+(.189-.189*a)*b, Gg=(.349-.349*a)*r+(.686+.314*a)*g+(.168-.168*a)*b, B=(.272-.272*a)*r+(.534-.534*a)*g+(.131+.869*a)*b;
      p[i]=(.213+.787*s)*R+(.715-.715*s)*Gg+(.072-.072*s)*B; p[i+1]=(.213-.213*s)*R+(.715+.285*s)*Gg+(.072-.072*s)*B; p[i+2]=(.213-.213*s)*R+(.715-.715*s)*Gg+(.072+.928*s)*B; }
    x.putImageData(d,0,0);
  }
  const sprites={};
  // 体に表情を重ねた1枚と、その影(暗くするとき用)
  function sprite(who,pose,face){
    const key=who+pose+(face||""); if(sprites[key]) return sprites[key];
    const [c,x]=mk(192,192), b=img[who+"_"+pose]||img[who+"_base"], f=face&&b.width>1&&img[who+"_f_"+face]; x.drawImage(b,0,0); if(f) x.drawImage(f,0,0);   // 体が読めていないときは、顔も出さない
    if(STAGE_KEY==="theater") warm(x,192,192);
    const [d,y]=mk(192,192); y.drawImage(c,0,0); y.globalCompositeOperation="source-in"; y.fillStyle="#0a0a24"; y.fillRect(0,0,192,192);
    return sprites[key]={c,d};
  }

  /* ---- 割り付け ---- */
  function layout(){
    const app=el.view, W=app.clientWidth, H=app.clientHeight, dpr=(window.devicePixelRatio||1)*Fit.z;
    const kMax=Math.min(W/244,(H-224)/SHOW), v=Math.floor(kMax*dpr)/dpr, k=v>kMax*.95?v:kMax;   // 横は244点まで入れる(外がわの手まで見える幅)。近くにあれば、1点が画面の点のちょうど何個分かになる大きさにする
    const top=Math.round(SHOW*k), rest=H-top, lane=Math.max(150,Math.min(236,rest*.72));   // 札が読めることを優先し、客席は残りに置く
    V.k=k; V.W=Math.ceil(W/k)+1; V.FH=Math.ceil(rest/k)+1; V.LH=Math.round(lane/k); V.w=W; V.h=H; V.top=top; V.lane=lane;
    if(V.W%2) V.W++;
    cs.width=V.W; cs.height=SH; cf.width=V.W; cf.height=V.FH; S.imageSmoothingEnabled=F.imageSmoothingEnabled=false;
    const px=v=>v+"px", off=(W-V.W*k)/2;
    el.cam.style.height=px(top); cs.style.width=cf.style.width=px(V.W*k); cs.style.height=px(SH*k); cf.style.height=px(V.FH*k); cs.style.left=cf.style.left=px(off); cf.style.top=px(top);
    app.style.setProperty("--top",px(top)); app.style.setProperty("--lane",px(lane)); app.style.setProperty("--k",k);
    [aud,A2]=mk(V.W,130);
    grads();
  }
  let aud,A2,gLane,gRed,gBlue,gPulse;
  function grads(){
    const g=(x,a,b,c,d,st)=>{ const r=x.createLinearGradient(a,b,c,d); st.forEach(([p,v])=>r.addColorStop(p,v)); return r; };
    gLane=g(F,0,4,0,V.LH+10,[[0,"#2a1c3e"],[.5,"#150f2b"],[1,"#070612"]]);
    gRed=g(F,0,0,V.W/2,0,[[0,"rgba(255,70,60,.20)"],[1,"rgba(255,70,60,0)"]]);
    gBlue=g(F,V.W/2,0,V.W,0,[[0,"rgba(60,120,255,0)"],[1,"rgba(60,120,255,.34)"]]);
    const [c,x]=mk(V.W,SH); const r=x.createRadialGradient(0,0,0,0,0,1); r.addColorStop(0,"rgba(255,240,190,.30)"); r.addColorStop(1,"rgba(255,240,190,0)");
    x.translate(V.W/2,SH*.3); x.scale(V.W*.62,SH*.55); x.fillStyle=r; x.fillRect(-1,-1,2,2); gPulse=c;
  }

  /* ---- 二人 ---- */
  const D={hero:{who:"hero",dir:-1}, yada:{who:"yada",dir:1}};
  function reset(){ ["hero","yada"].forEach(w=>Object.assign(D[w],{pose:"base",face:null,mo:"still",m:1,t:-9,till:-9,ready:0,focus:1,hide:true,run:null})); front="hero"; fx.length=0; light.x=null; energy=0; dark=0; flash=0; frozen=false; Object.assign(cam,{z:1,x:.5,y:.5,tz:1,tx:.5,ty:.5,sp:5,kick:0,shake:0}); }
  let front="hero", silent=false, energy=0, dark=0, tdark=0, flash=0, heat=0;
  const light={x:null,w:60,a:0,tx:0,tw:60,ta:0}, fx=[];
  // I=相方のほう / O=外がわ
  const side=(who,p)=>p.replace(/(low|side|reach|up)([IO])$/,(m,a,b)=>a+((who==="hero")===(b==="I")?"R":"L"));
  const mild=f=>f==="warai"?(silent?"shinken":f):f;        // 口もきかない舞台では笑わない
  // 動かす。spec="ポーズ 顔 動き"(顔の - は立ち姿のまま)。keep=ポーズを残す秒数
  function act(who,spec,m,now,keep){
    const [p,f,mo]=spec.split(" "), a=D[who];
    a.pose=side(who,p); a.face=f==="-"?null:mild(f); a.mo=mo; a.m=m; a.t=now; a.till=now+(keep||.62); a.hide=false;
  }
  const clamp=(v,a,b)=>v<a?a:v>b?b:v;
  const env=(p,a,h,r)=>p<0?0:p<a?1-(1-p/a)*(1-p/a):p<a+h?1:p<a+h+r?1-(p-a-h)/r:0;   // 立ち上がり a・そのまま h・もどり r 秒
  const arc=(p,d)=>p<0||p>d?0:4*(p/d)*(1-p/d);
  // 動き。p=始まってからの秒 / m=大きさ / 返り値 x(+は相方のほう) y up(上半身を沈める) rot(+は相方のほうへ傾く) flip s
  const MO={
    still:()=>({}),
    talk:(p,m)=>({x:3*m*env(p,.05,.08,.16), up:3*env(p,.0,.04,.10)}),
    nod:(p,m)=>({up:Math.round(4*Math.sin(Math.PI*clamp(p/.26,0,1)))}),
    hop:(p,m)=>({y:-13*m*arc(p,.30), up:4*env(p-.30,.01,.03,.08)}),
    jump:(p,m)=>({y:-24*m*arc(p,.38), up:6*env(p-.38,.01,.05,.10)}),
    chop:(p,m)=>{ const k=env(p,.045,.10,.18); return {x:14*m*k, rot:.07*m*k}; },
    hit:(p,m)=>{ const k=env(p-.03,.05,.05,.26); return {x:-8*m*k, rot:-.11*m*k}; },
    lean:(p,m)=>{ const k=env(p,.08,.30,.16); return {x:-4*m*k, rot:-.045*m*k}; },
    spin:(p,m)=>{ const q=clamp(p/.34,0,1); return {flip:Math.cos(2*Math.PI*q), y:-9*m*arc(p,.34)}; },
    grow:(p,m)=>({s:1+.15*m*clamp(p/.38,0,1), up:0}),
    shrink:(p,m)=>({s:1+.15*m*(1-clamp(p/.12,0,1))}),
    shake:(p,m)=>({x:(Math.floor(p*28)%2?2:-2)*(p<.3?1:0), y:-7*m*arc(p,.16)}),
    away:(p,m)=>({flip:p<.55?-1:1, x:-4*env(p,.05,.45,.1)}),
    koke:(p,m)=>{ const k=env(p,.12,.30,.18); return {rot:-.24*m*k, x:-5*m*k, up:4*k}; },
    stumble:(p,m)=>{ const k=env(p,.05,.10,.2); return {x:(Math.floor(p*24)%2?2:-2)*k, up:3*k}; },
    bow:(p,m)=>({up:Math.round(15*env(p,.16,.42,.22))}),
  };
  function drawOne(a,now,beat,live){
    if(a.hide) return;
    if(now>a.till && a.pose!=="base"&&!a.stay){ a.pose="base"; a.face=null; a.mo="still"; }
    else if(now>a.till&&!a.stay) a.face=null;
    let x=V.W/2+a.dir*CX, o=MO[a.mo](now-a.t,a.m), run=0;
    if(a.run){ const q=(beat-a.run.b0)/(a.run.b1-a.run.b0); if(q>=1) a.run=null; else { const e=q<0?0:q; x=(a.run.from)+(x-a.run.from)*(1-(1-e)*(1-e)*.35-(1-e)*.65); run=silent?0:-7*Math.abs(Math.sin(beat*Math.PI*2)); if(q<0) return; } }
    const inn=-a.dir, ph=beat-Math.floor(beat);
    const bob=live?(ph<.14?2:ph<.28?1:0):(Math.sin(now*2.4+(a.dir>0?1:0))>.2?1:0);
    const up=Math.round(Math.max(o.up||0, bob, 5*a.ready)), rot=(o.rot||0)*inn, s=o.s||1, flip=o.flip===undefined?1:o.flip;
    x+=(o.x||0)*inn-2*a.ready*inn; const y=FY+(o.y||0)+run;
    const sp=sprite(a.who,a.pose,a.face), dim=(1-a.focus)*.15;
    S.save(); S.translate(Math.round(x),Math.round(y));
    if(rot) S.rotate(rot); if(s!==1||flip!==1) S.scale(s*(Math.abs(flip)<.12?(flip<0?-.12:.12):flip),s);
    body(sp.c,up); if(dim>.01){ S.globalAlpha=dim; body(sp.d,up); S.globalAlpha=1; }
    S.restore();
  }
  // 脚は止めたまま、上半身だけを up 点沈める(ドットの大きさが崩れない弾み方)。上半身=151行目まで+両手(158行目まで)
  function body(c,up){
    if(!up){ S.drawImage(c,-96,-190); return; }
    S.drawImage(c,0,159,192,33,-96,-31,192,33); S.drawImage(c,71,152,51,7,-25,-38,51,7);
    S.drawImage(c,0,0,192,152,-96,-190+up,192,152); S.drawImage(c,0,152,71,7,-96,-38+up,71,7); S.drawImage(c,122,152,70,7,26,-38+up,70,7);
  }
  function shadow(a,now,beat){
    if(a.hide) return; const o=MO[a.mo](now-a.t,a.m); let x=V.W/2+a.dir*CX;
    if(a.run){ const q=(beat-a.run.b0)/(a.run.b1-a.run.b0); if(q<0) return; if(q<1){ const e=q; x=(a.run.from)+(x-a.run.from)*(1-(1-e)*(1-e)*.35-(1-e)*.65); } }
    x+=(o.x||0)*-a.dir; const h=1-clamp(-(o.y||0)/60,0,.4), white=STAGE_KEY==="m1"||STAGE_KEY==="revival"||STAGE_KEY==="final";
    S.save(); S.translate(Math.round(x),FY-2); S.scale(50*h,8*h);
    const g=S.createRadialGradient(0,0,0,0,0,1), c=white?"20,24,34":"18,9,3", d=white?[.5,.36]:[.78,.6];
    g.addColorStop(0,`rgba(${c},${d[0]})`); g.addColorStop(.6,`rgba(${c},${d[1]})`); g.addColorStop(1,`rgba(${c},0)`); S.fillStyle=g; S.fillRect(-1,-1,2,2); S.restore();
  }

  /* ---- 舞台を描く ---- */
  function drawStage(now,beat,live,dt){
    const W=V.W, ph=beat-Math.floor(beat), pulse=live?Math.max(0,.9-ph*2.2):0;
    const sh=cam.shake>.2?Math.round((Math.random()*2-1)*cam.shake):0; cam.shake*=Math.exp(-dt*11);
    S.setTransform(1,0,0,1,0,0); const bx=Math.round((bg.width-W)/2)+sh;
    if(W>bg.width){ S.fillStyle="#05040c"; S.fillRect(0,0,W,SH); }   // 横長の画面: 舞台の絵の外は黒
    S.drawImage(bg,bx,0,W,SH,0,0,W,SH);
    // 会場の空気: 冷えていると青く暗い、温まるほど明るい
    const cold=clamp(1-heat/40,0,1); if(cold>0){ S.fillStyle=`rgba(10,16,60,${.30*cold})`; S.fillRect(0,0,W,SH); }
    S.globalCompositeOperation="lighter"; S.globalAlpha=pulse*(.55+.45*heat/100)*(.4+.6*WARM); S.drawImage(gPulse,0,0); S.globalAlpha=1;
    if(heat>50){ S.fillStyle=`rgba(255,150,40,${(.10*(heat-50)/50+.05*energy)*WARM})`; S.fillRect(0,0,W,FY+10); }
    S.globalCompositeOperation="source-over";
    dark+=(tdark-dark)*(1-Math.exp(-dt*5)); if(dark>.01){ S.fillStyle=`rgba(4,4,20,${dark})`; S.fillRect(0,0,W,SH); }
    // しゃべっている方を照らす光
    if(light.x===null){ light.x=light.tx||W/2; light.w=light.tw; }
    const e=1-Math.exp(-dt*12); light.x+=(light.tx-light.x)*e; light.w+=(light.tw-light.w)*e; light.a+=(light.ta-light.a)*e;
    if(light.a>.01) spot(light.x+sh,light.w,light.a);
    if(flash>.01){ S.fillStyle=`rgba(255,250,230,${flash})`; S.fillRect(0,0,W,SH); flash*=Math.exp(-dt*6); }
    drawFx(now,true);   // 集中線は二人の後ろ(顔を隠さない)
    ["hero","yada"].forEach(w=>{ const a=D[w]; a.focus+=((a.tf===undefined?1:a.tf)-a.focus)*e; shadow(a,now,beat); });
    const back=front==="hero"?"yada":"hero";
    S.save(); S.translate(sh,0); drawOne(D[back],now,beat,live); drawOne(D[front],now,beat,live); S.restore();
    S.drawImage(mic,bx,0,W,SH,0,0,W,SH); if(pulse>.02){ S.globalAlpha=pulse*.6; S.drawImage(micLit,bx,0,W,SH,0,0,W,SH); S.globalAlpha=1; }
    drawFx(now,false);
  }
  function spot(x,w,a){
    S.save(); S.globalCompositeOperation="lighter";
    const g=S.createLinearGradient(0,0,0,FY); g.addColorStop(0,`rgba(255,236,180,${.30*a})`); g.addColorStop(1,`rgba(255,236,180,${.10*a})`);
    S.fillStyle=g; S.beginPath(); S.moveTo(x-10,0); S.lineTo(x+10,0); S.lineTo(x+w,FY); S.lineTo(x-w,FY); S.closePath(); S.fill();
    S.translate(x,FY-1); S.scale(w*1.08,11); const r=S.createRadialGradient(0,0,0,0,0,1); r.addColorStop(0,`rgba(255,240,190,${.42*a})`); r.addColorStop(.7,`rgba(255,236,180,${.26*a})`); r.addColorStop(1,"rgba(255,236,180,0)");
    S.fillStyle=r; S.fillRect(-1,-1,2,2); S.restore();
  }
  /* ---- 効果: 叩いた所の星・集中線・汗 ---- */
  function drawFx(now,back){
    for(let i=fx.length-1;i>=0;i--){ const f=fx[i], p=(now-f.t)/f.d; if((f.k==="lines")!==back) continue; if(p>=1||p<-1){ fx.splice(i,1); continue; } if(p<0) continue;
      if(f.k==="star"){ const r=f.r*(.55+.6*Math.min(1,p*3)); S.globalAlpha=p>.6?(1-p)/.4:1; star(f.x,f.y,r,r*.45,"#ff7a2b",f.a); star(f.x,f.y,r*.72,r*.34,"#fff6c8",f.a); S.globalAlpha=1; }
      else if(f.k==="lines"){ S.fillStyle=`rgba(255,255,255,${.62*(1-p)})`; for(let j=0;j<22;j++){ const a=f.a+j*Math.PI/11+Math.sin(j*7.3)*.09, r0=f.r*(.86+.28*Math.abs(Math.sin(j*3.7))), w=.018+.016*Math.abs(Math.sin(j*5.1)); S.beginPath(); S.moveTo(f.x+Math.cos(a)*r0,f.y+Math.sin(a)*r0*1.1); S.lineTo(f.x+Math.cos(a-w)*420,f.y+Math.sin(a-w)*420); S.lineTo(f.x+Math.cos(a+w)*420,f.y+Math.sin(a+w)*420); S.fill(); } }
      else if(f.k==="sweat"){ S.fillStyle="#9fdcff"; const y=f.y+p*16, x=f.x+f.vx*p; S.fillRect(Math.round(x),Math.round(y),3,4); S.fillRect(Math.round(x)+1,Math.round(y)-2,1,2); }
      else if(f.k==="bit"){ const x=f.x+f.vx*p*f.d, y=f.y+f.vy*p*f.d+90*(p*f.d)*(p*f.d); S.fillStyle=f.c; S.globalAlpha=1-p*p; S.fillRect(Math.round(x),Math.round(y),f.s,f.s); S.globalAlpha=1; }
    }
  }
  function star(x,y,r1,r2,c,rot){ S.fillStyle=c; S.beginPath(); for(let i=0;i<16;i++){ const r=i%2?r2:r1*(i%4?1:.78), a=rot+i*Math.PI/8; S.lineTo(x+Math.cos(a)*r,y+Math.sin(a)*r); } S.closePath(); S.fill(); }
  // 口もきかない舞台(silent)では、集中線・紙吹雪・光を出さない
  const impact=(now,x,y,r)=>fx.push({k:"star",t:now+.035,d:.20,x,y,r,a:Math.random()});
  const lines=(now,x,y,r,d)=>silent||fx.push({k:"lines",t:now+.03,d:d||.24,x,y,r:r||70,a:Math.random()});
  function sweat(now,who){ const a=D[who], x=V.W/2+a.dir*CX; [-1,1].forEach(s=>fx.push({k:"sweat",t:now,d:.5,x:x+s*44,y:FY-160,vx:s*9})); }
  function bits(now,x,y,n,cs){ if(silent) return; for(let i=0;i<n;i++) fx.push({k:"bit",t:now,d:.5+Math.random()*.25,x,y,vx:(Math.random()*2-1)*90,vy:-40-Math.random()*70,s:Math.random()<.4?3:2,c:cs[i%cs.length]}); }

  /* ---- 下の段: 舞台のへりと客席 ---- */
  const FQ=[3.6,3.1,4.0,3.4,2.9,4.2,3.3], PH=[0,1.7,.6,2.4,1.1,.3,2.0];
  function drawFront(now,beat,live,dt){
    const W=V.W, lh=V.LH, c=Math.round(W/2); energy*=Math.exp(-dt*1.35);
    F.fillStyle="#05040c"; F.fillRect(0,0,W,V.FH);
    F.fillStyle=gLane; F.fillRect(0,0,W,lh+14); F.fillStyle=gRed; F.fillRect(0,4,c,lh+4); F.fillStyle=gBlue; F.fillRect(c,4,W-c,lh+4);
    F.fillStyle="#120b1c"; F.fillRect(0,0,W,1); F.fillStyle="#ffd98a"; F.fillRect(0,1,W,1); F.fillStyle="#d99a35"; F.fillRect(0,2,W,2); F.fillStyle="#6d3f14"; F.fillRect(0,4,W,1);
    // 電球。拍に合わせて、両はしからまん中へ走る
    const st=live?Math.floor(beat*4):Math.floor(now*3);
    for(let i=0;i*11+6<W/2;i++){ const on=((i+st)%4+4)%4===0, y=8; [c+6+i*11,c-8-i*11].forEach(x=>{ F.fillStyle=on?"rgba(255,206,43,.30)":"rgba(0,0,0,0)"; F.fillRect(x-1,y-1,4,4); F.fillStyle=on?"#fff3b0":"#7a5520"; F.fillRect(x,y,2,2); }); }
    drawAudience(now,beat,live,lh-5);
  }
  function drawAudience(now,beat,live,y0){
    const W=V.W, x0=Math.round((W-AUD_W)/2), amp=energy*(1.6+2.6*heat/100), sway=live&&heat>=45?1:0;
    A2.globalCompositeOperation="source-over"; A2.clearRect(0,0,W,130);
    const copies=W>AUD_W?[-AUD_W,0,AUD_W]:[0];
    copies.forEach(cx=>{
      const X=x0+cx, up=i=>Math.round(Math.abs(Math.sin(now*FQ[i]*Math.PI+PH[i]))*amp), sx=i=>Math.round(Math.sin(beat*Math.PI+i*.8)*sway);
      AUD.p.forEach((r,i)=>A2.drawImage(img.aud,r[0],r[1],r[2],r[3],X+r[4]+sx(i),r[5]-up(i),r[2],r[3]));
      if(heat>=55&&energy>.12) AUD.h.forEach((r,j)=>{ const i=r[6], c=Math.floor(now*11+j)%2; A2.drawImage(img.aud,r[0],r[1],r[2],r[3],X+r[4]+sx(i)+c,r[5]-up(i)-c,r[2],r[3]); });
      AUD.s.forEach(r=>A2.drawImage(img.aud,r[0],r[1],r[2],r[3],X+r[4],r[5],r[2],r[3]));
    });
    // 客席は暗い。ウケるほど、舞台の明かりで色が見えてくる
    const m=clamp(.66-.26*heat/100-.14*energy,.2,.7);
    A2.globalCompositeOperation="source-atop"; A2.fillStyle=`rgba(${Math.round(8+26*heat/100)},${Math.round(10+4*heat/100)},${Math.round(38-8*heat/100)},${m})`; A2.fillRect(0,0,W,130);
    F.drawImage(aud,0,AUD_TOP-2,W,117-AUD_TOP,0,y0,W,117-AUD_TOP);
    const yb=y0+115-AUD_TOP; if(yb<V.FH) F.drawImage(aud,0,112,W,1,0,yb,W,V.FH-yb);   // 背の高い画面では、座席を下へ延ばす
  }

  /* ---- カメラ ---- */
  function camera(dt){
    const e=1-Math.exp(-dt*cam.sp); cam.z+=(cam.tz-cam.z)*e; cam.x+=(cam.tx-cam.x)*e; cam.y+=(cam.ty-cam.y)*e; cam.kick*=Math.exp(-dt*9);
    const z=cam.z+cam.kick, w=V.W*V.k, h=SH*V.k;
    cs.style.transform=z<1.002?"none":`translate(${(w*cam.x*(1-z)).toFixed(2)}px,${(h*cam.y*(1-z)).toFixed(2)}px) scale(${z.toFixed(4)})`;
  }

  function init(view){
    el.view=view; el.cam=view.querySelector("#cam"); cs=view.querySelector("#cv-stage"); cf=view.querySelector("#cv-front"); S=cs.getContext("2d"); F=cf.getContext("2d");
    layout(); reset(); window.addEventListener("resize",layout);
    return loadAll();
  }
  let lastT=0, frozen=false, beat0=null;
  function draw(now,beat,live){
    if(!bg) return; const dt=clamp(now-lastT,0,.1); lastT=now;
    if(frozen){ if(beat0===null) beat0=beat; beat=beat0; } else beat0=null;   // 間: 拍に合わせて動くもの(二人の弾み・光・電球・客席)を、まとめて止める
    drawStage(now,beat,live,dt); drawFront(now,beat,live,dt); camera(dt);
  }
  // だれがしゃべっているか(光・手前に出る・相手を少し暗く)。"hero" / "yada" / "both" / null
  function talk(who){
    const W=V.W; D.hero.tf=D.yada.tf=1;
    if(!who){ light.ta=0; return; }
    light.ta=1; if(who==="both"){ light.tx=W/2; light.tw=98; } else { light.tx=W/2+D[who].dir*CX; light.tw=52; D[who==="hero"?"yada":"hero"].tf=0; front=who; }
  }
  // カットイン用に、顔のまわりだけを切り出す(絵は舞台の二人と同じ)
  function face(who,f,x,y,w,h){ const [c,g]=mk(w,h); g.drawImage(sprite(who,"base",mild(f)).c,-x,-y); return c; }
  return {init, draw, act, face, talk, reset, layout, D, V, cam, impact, lines, sweat, bits, FY, CX,
    pt:who=>V.W/2+D[who].dir*CX, kick:(z,s)=>{ cam.kick=Math.max(cam.kick,z); cam.shake=Math.max(cam.shake,s||0); },
    zoom:(z,x,y,sp)=>{ cam.tz=z; cam.tx=x===undefined?.5:x; cam.ty=y===undefined?.5:y; cam.sp=sp||5; },
    set heat(v){ heat=v; }, get heat(){ return heat; }, laugh:v=>{ energy=Math.min(1,energy+v); }, calm:()=>{ energy*=.15; }, get energy(){ return energy; },
    set silent(v){ silent=v; }, set dark(v){ tdark=v; }, set frozen(v){ frozen=v; },
    keep:t=>{ ["hero","yada"].forEach(w=>{ if(D[w].pose!=="base"||D[w].face) D[w].till=Math.max(D[w].till,t); }); },   // いまの姿のまま、時刻 t まで動かない
    flash:v=>{ if(!silent) flash=v; }};
})();
