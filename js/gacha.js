/* =========================================================================
   ネタ作り(ガチャ)の画面: 回数を選ぶ札 → ノートの光の演出 → 出てきたパーツ
   ・success-play.html から Gacha.open({cost, idea, draw, label, done, audio}) で開く。閉じると done(札を開いてから引いた全部)
   ・発想力を引くのもパーツを足すのも draw(回数) の中(呼ぶ側)。ここは見せるだけで、数には触れない
   ・絵: images/gacha/neta_make.webp = 216×384 の30コマを6列に並べたもの。31枚目は「光の無い部屋」(虹色の光の土台)
   ・動きの決定は 03_NETA §3.2。揺れや放射光は50ミリ秒刻み、カードの動きだけ毎フレーム
   ・音は js/gacha-sound.js(先に読んでおく)。audio() は、ゲームの AudioContext を起こして返す
   ========================================================================= */
const Gacha=(()=>{
"use strict";
const KEY="pm_gacha_fx";                      // 演出のスイッチ。端末ごとに覚え、新しく始めても消さない
const SHEET="images/gacha/neta_make.webp", W=216, H=384, NOTE=[106,284], BULB=[110,79];
const KIND={"ツカミ":["#b06bff","#e2b3f0","#8e4fd0"],"フリ":["#34a6ff","#a8d4f2","#1f7fc0"],"ボケ":["#ffce2b","#ffe680","#e0a800"],"ツッコミ":["#ff7a5c","#ffb3a0","#e0492c"],"オチ":["#3ccf6e","#b3e8a8","#2aa052"]};
const RANK=["","上物","レア!","激レア!!"], rank=p=>p>=9?3:p>=7?2:p>=5?1:0;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)), mix=(a,b,p)=>a+(b-a)*p, out=p=>1-(1-p)**3;

const CSS=`
.gx-own{font-size:14px!important;margin:0!important}.gx-own b{font-size:20px;color:var(--pop-purple);font-variant-numeric:tabular-nums}
.gx-pick{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0 16px}
.gx-n{font-family:inherit;color:#fff;background:linear-gradient(180deg,#6fc6ff,var(--pop-blue));border:4px solid var(--ink);border-radius:18px;padding:12px 4px 11px;box-shadow:0 6px 0 var(--ink);cursor:pointer;text-shadow:2px 2px 0 rgba(22,35,79,.35)}
.gx-n.ten{background:linear-gradient(180deg,#ff8a7a,var(--pop-red))}
.gx-n b{display:block;font-size:36px;line-height:1.1}
.gx-n span{display:inline-block;margin-top:7px;padding:3px 10px;border-radius:999px;background:var(--panel);color:var(--ink);font-size:13px;text-shadow:none;white-space:nowrap}
.gx-n:active{transform:translateY(5px);box-shadow:0 1px 0 var(--ink)}
.gx-n:disabled{background:#c3c9dd;color:#f4f6ff;transform:none;box-shadow:0 6px 0 var(--ink);cursor:default}.gx-n:disabled span{color:var(--pop-red)}
.gx-sw{display:flex;align-items:center;justify-content:center;gap:12px;width:100%;min-height:48px;margin:0 0 4px;padding:0;border:0;background:none;font:inherit;font-size:17px;color:var(--ink);cursor:pointer}
.gx-sw i{position:relative;width:96px;height:38px;border:4px solid var(--ink);border-radius:999px;background:#aab2cc;box-shadow:inset 0 3px 0 rgba(22,35,79,.18);transition:background .15s;font-style:normal;font-size:15px;line-height:30px;color:#fff;text-align:right;padding-right:11px}
.gx-sw i::before{content:"OFF"}
.gx-sw i::after{content:"";position:absolute;left:2px;top:2px;width:26px;height:26px;border-radius:50%;background:#fff;box-shadow:0 0 0 3px var(--ink);transition:transform .15s}
.gx-sw[aria-checked=true] i{background:var(--pop-green);text-align:left;padding:0 0 0 13px}
.gx-sw[aria-checked=true] i::before{content:"ON"}.gx-sw[aria-checked=true] i::after{transform:translateX(56px)}
#gacha{position:fixed;inset:0;z-index:45;overflow:hidden;display:none;background:#0a1130;color:var(--ink);touch-action:manipulation}
#gacha.show{display:block}
#gacha canvas{position:absolute;image-rendering:pixelated;pointer-events:none}
.gx-pic{position:absolute;inset:0;will-change:transform}
.gx-cards,.gx-top{position:absolute;inset:0;pointer-events:none}
.gx-card{position:absolute;left:0;top:0;width:calc(10*var(--u));height:calc(14*var(--u));border:calc(.24*var(--u)) solid var(--ink);border-radius:calc(.9*var(--u));box-shadow:0 calc(.4*var(--u)) 0 var(--ink);background:var(--c);text-align:center;line-height:1;visibility:hidden;will-change:transform}
.gx-card>*{position:absolute;left:0;right:0}
.gx-card .b{inset:0;border-radius:calc(.64*var(--u));background:linear-gradient(180deg,var(--l),var(--c) 30%)}
.gx-card .k{top:calc(.42*var(--u));font-size:calc(1.62*var(--u));letter-spacing:.04em}
.gx-card .p{left:calc(.5*var(--u));right:calc(.5*var(--u));top:calc(2.5*var(--u));bottom:calc(.5*var(--u));border-radius:calc(.5*var(--u));border:calc(.14*var(--u)) solid var(--d);background:repeating-linear-gradient(180deg,#fffdf3 0 calc(1.18*var(--u)),#d3e2f6 calc(1.18*var(--u)) calc(1.26*var(--u)))}
.gx-card .n{top:calc(2.9*var(--u));font-size:calc(5.6*var(--u));color:var(--pop-red);-webkit-text-stroke:calc(.42*var(--u)) #fff;paint-order:stroke fill}
.gx-card .t{top:calc(8.75*var(--u));font-size:calc(1.86*var(--u));white-space:nowrap}
.gx-card .f{left:50%;right:auto;transform:translateX(-50%);bottom:calc(1.02*var(--u));padding:calc(.24*var(--u)) calc(.6*var(--u));border-radius:99px;font-size:calc(1.16*var(--u));color:#fff;background:#9a7ac0;white-space:nowrap}
.gx-card.f-shab .f{background:#1f7fc0}.gx-card.f-konto .f{background:#e0731c}
.gx-card .s{left:calc(-.62*var(--u));right:auto;top:calc(5.7*var(--u));writing-mode:vertical-rl;padding:calc(.38*var(--u)) calc(.2*var(--u));transform:translateY(-50%) rotate(-5deg) scale(var(--sc,1));border:calc(.18*var(--u)) solid var(--ink);border-radius:calc(.3*var(--u));background:#fff;color:var(--ink);font-size:calc(1.3*var(--u));letter-spacing:.04em;white-space:nowrap}
.gx-card .s b{--q:linear-gradient(currentColor,currentColor);display:inline-block;width:1em;height:.92em;background:var(--q) var(--a,50%) 8%/.17em .54em no-repeat,var(--q) var(--a,50%) 96%/.17em .17em no-repeat,var(--q) 72% 8%/var(--w,0) .54em no-repeat,var(--q) 72% 96%/var(--w,0) .17em no-repeat}
.gx-card .s b.x2{--a:28%;--w:.17em}
.gx-card.sm{height:calc(12.8*var(--u))}
.gx-card.sm .k{top:calc(.36*var(--u));font-size:calc(1.72*var(--u))}.gx-card.sm .p{top:calc(2.4*var(--u))}
.gx-card.sm .n{top:calc(2.7*var(--u));font-size:calc(4.9*var(--u))}.gx-card.sm .t{top:calc(7.72*var(--u));font-size:calc(1.96*var(--u))}
.gx-card.sm .f{bottom:calc(.76*var(--u));font-size:calc(1.42*var(--u));padding:calc(.17*var(--u)) calc(.62*var(--u))}.gx-card.sm .s{top:calc(5.15*var(--u));font-size:calc(1.42*var(--u))}
.gx-card .v{inset:calc(-.24*var(--u)) calc(-.24*var(--u)) calc(-.64*var(--u));border-radius:calc(.9*var(--u));background:#fff;box-shadow:0 0 0 calc(.3*var(--u)) #ffe08a,0 0 calc(2.4*var(--u)) calc(1*var(--u)) #ffc93a;opacity:var(--v,0)}
.gx-card.r2{box-shadow:0 0 0 calc(.32*var(--u)) #ffce2b,0 0 0 calc(.52*var(--u)) var(--ink),0 calc(.85*var(--u)) 0 var(--ink)}
.gx-card.r2 .s{background:#ffce2b}.gx-card.r2 .p{background:repeating-linear-gradient(180deg,#fff8d8 0 calc(1.18*var(--u)),#ffe08a calc(1.18*var(--u)) calc(1.26*var(--u)))}
.gx-card.r3::before{content:"";position:absolute;inset:calc(-.98*var(--u));border-radius:calc(1.6*var(--u));border:calc(.2*var(--u)) solid var(--ink);background:conic-gradient(from var(--h,0deg),#ff5252,#ff9a3c,#ffce2b,#3ccf6e,#34a6ff,#b06bff,#ff5252);box-shadow:0 calc(.45*var(--u)) 0 var(--ink)}
.gx-card.r3{border-color:transparent;background:none;box-shadow:none}.gx-card.r3 .b{box-shadow:0 0 0 calc(.24*var(--u)) #fff}
.gx-card.r3 .p{border-color:#fff;background:linear-gradient(180deg,#fffbe0,#ffe680 55%,#ffc93a)}
.gx-card.r3 .n{color:#ff3d3d;-webkit-text-stroke-color:#fff}
.gx-card.r3 .s{background:#ff3d3d;color:#fff;left:calc(-.95*var(--u))}.gx-card.r3 .v{inset:calc(-.9*var(--u)) calc(-.9*var(--u)) calc(-1.2*var(--u));border-radius:calc(1.5*var(--u));box-shadow:0 0 0 calc(.3*var(--u)) #ffefb0,0 0 calc(2.4*var(--u)) calc(.8*var(--u)) #ffdc80}
.gx-ttl{position:absolute;left:0;right:0;text-align:center;font-size:calc(30*var(--k,1px));line-height:1.1;color:var(--pop-red);-webkit-text-stroke:calc(7*var(--k,1px)) #fff;paint-order:stroke fill;opacity:0}
.gx-hint{position:absolute;right:0;left:0;bottom:calc(14*var(--k,1px) + env(safe-area-inset-bottom,0px));text-align:center;font-size:calc(14*var(--k,1px));color:#fff;-webkit-text-stroke:calc(4*var(--k,1px)) #16234fc0;paint-order:stroke fill;pointer-events:none}
.gx-dock{position:absolute;left:0;right:0;bottom:0;padding:calc(10*var(--k,1px)) calc(12*var(--k,1px)) calc(14*var(--k,1px) + env(safe-area-inset-bottom,0px));background:linear-gradient(180deg,#22326f,#16234f);border-top:4px solid #0a1130;color:#fff;text-align:center;visibility:hidden}
.gx-dock p{font-size:calc(14*var(--k,1px));margin:0 0 calc(2*var(--k,1px))}.gx-dock p b{color:var(--pop-yellow);font-size:calc(18*var(--k,1px));font-variant-numeric:tabular-nums}
.gx-dock div{display:flex;justify-content:center;gap:calc(12*var(--k,1px))}
.gx-dock .modal-btn{font-size:calc(17*var(--k,1px));padding:calc(10*var(--k,1px)) calc(26*var(--k,1px));border-color:#0a1130;box-shadow:0 calc(5*var(--k,1px)) 0 #0a1130}.gx-dock .modal-btn:active{box-shadow:0 calc(1*var(--k,1px)) 0 #0a1130}
.gx-dock .modal-btn.ghost{font-size:calc(16*var(--k,1px))}
@media(max-height:699px){.gx-dock{padding:calc(6*var(--k,1px)) calc(12*var(--k,1px)) calc(11*var(--k,1px) + env(safe-area-inset-bottom,0px))}.gx-dock p{margin:0}.gx-dock .modal-btn{padding:calc(7*var(--k,1px)) calc(24*var(--k,1px));margin-top:calc(4*var(--k,1px))}.gx-ttl{font-size:calc(26*var(--k,1px))}}
.gx-dock .modal-btn:focus{outline:none}.gx-dock .modal-btn:focus-visible{outline:3px solid #fff;outline-offset:2px}
.gx-dock .modal-btn:disabled{background:#8d97bb;opacity:.75;transform:none}`;

let o=null, root=null, ui={}, sheet=null, sheetOk=null, sounds=null;
let parts=[], all=[], cards=[], ten=false, best=0, big=null;   // parts=いま見せている回 all=札を開いてから引いた全部
let vw,vh,R,D,fw,fh,mw,ANG,RAD,img,px;      // R=絵の1ドット D=効果の1ドット(どちらも画面の長さ) fw×fh=効果の画面(ドット)
let scene=null, st=0, skip=null, lastK=-1, raf=0, prev=0, clock=0;

/* ---------- 演出スイッチ ---------- */
let fxMem=null;                               // 保存できない端末でも、開いている間は覚えておく
const calm=matchMedia("(prefers-reduced-motion: reduce)");   // 動きを減らす設定の端末
function fxOn(){
  if(fxMem!==null) return fxMem;
  let v=null; try{ v=localStorage.getItem(KEY); }catch(e){}
  return fxMem = v!==null ? v==="1" : !calm.matches;
}
function fxSet(v){ fxMem=v; try{ localStorage.setItem(KEY, v?"1":"0"); }catch(e){} }

/* ---------- 回数を選ぶ札 ---------- */
function open(opt){
  o=opt; all=[]; build(); const pic=load(); sounds=fxOn()?pic.then(GachaSound.load):GachaSound.load();   // 音は絵のあとに読む(回線が遅いときも、絵を待たせない)
  setTimeout(()=>{ if(!raf) fit(); MASK=MASK||[shade(),shade(106,88,17),shade(110,79,36)]; },350);   // 重い下ごしらえは、札を見ている間に
  const have=o.idea(), b=(n,c)=>{ const need=o.cost*n, lack=need-have;
    return `<button class="gx-n ${c}" data-n="${n}" ${lack>0?"disabled":""}><b>${n}回</b><span>${lack>0?`あと${lack}たりない`:`発想力 ${need}`}</span></button>`; };
  openModal(`<h2>ネタ作り</h2><p class="gx-own">いまの発想力 <b>${have}</b></p>
    <div class="gx-pick">${b(1,"")}${b(10,"ten")}</div>
    <button class="gx-sw" id="gx-sw" role="switch" aria-checked="${fxOn()}">演出<i></i></button>
    <button class="modal-btn ghost" id="gx-x">とじる</button>`);
  const m=document.getElementById("modal");
  m.querySelectorAll(".gx-n").forEach(e=>e.addEventListener("click",()=>{ closeModal(); pull(+e.dataset.n); }));
  m.querySelector("#gx-sw").addEventListener("click",e=>{ fxSet(!fxOn()); e.currentTarget.setAttribute("aria-checked", fxOn()); });
  m.querySelector("#gx-x").addEventListener("click",closeModal);
}
function pull(n){ const got=o.draw(n); if(got&&got.length) show(got); }

/* ---------- 画面の用意 ---------- */
function load(){
  if(sheetOk) return sheetOk;
  const im=new Image(); im.src=SHEET;
  return sheetOk=(im.decode?im.decode():new Promise((y,n)=>{ im.onload=y; im.onerror=n; })).then(()=>{ sheet=im; return true; },()=>{ sheetOk=null; return false; });
}
function build(){
  if(root) return;
  document.head.appendChild(Object.assign(document.createElement("style"),{textContent:CSS}));
  root=document.createElement("div"); root.id="gacha"; root.setAttribute("role","dialog"); root.setAttribute("aria-modal","true"); root.setAttribute("aria-label","ネタ作り");
  root.innerHTML=`<div class="gx-pic"><canvas width="${W}" height="${H}"></canvas></div><canvas class="gx-bg"></canvas><div class="gx-cards"></div>
    <div class="gx-top"><div class="gx-ttl">パーツ入手!</div></div><canvas class="gx-fg"></canvas><div class="gx-hint"></div>
    <div class="gx-dock"><p>のこりの発想力 <b></b></p><div><button class="modal-btn" id="gx-more"></button><button class="modal-btn ghost" id="gx-end">とじる</button></div></div>`;
  document.body.appendChild(root);
  const q=s=>root.querySelector(s);
  ui={pic:q(".gx-pic"),low:q(".gx-pic canvas"),bg:q(".gx-bg"),fg:q(".gx-fg"),cards:q(".gx-cards"),ttl:q(".gx-ttl"),hint:q(".gx-hint"),dock:q(".gx-dock"),left:q(".gx-dock b"),more:q("#gx-more"),end:q("#gx-end")};
  ui.lx=ui.low.getContext("2d",{willReadFrequently:true}); ui.bx=ui.bg.getContext("2d"); ui.fx=pen=ui.fg.getContext("2d");
  root.addEventListener("pointerdown",()=>{ if(skip){ const f=skip; skip=null; GachaSound.skip(scene===wait); f(); } else if(!quick&&!ready()) ui.at=clock+350; });
  ui.more.addEventListener("click",()=>{ if(ready()) pull(parts.length); });
  ui.end.addEventListener("click",()=>{ if(ready()) close(); });
  addEventListener("resize",()=>{ if(!root.classList.contains("show")) return; fit(); dockH=ui.dock.offsetHeight; seat(); lastK=-1; if(scene===rest) cards.forEach((e,i)=>put(e,...slots[i])); });
}
const ready=()=>clock>=ui.at;                 // 早送りの連打が、出てきた「もう◯回」に当たらないように、連打が止まってから効く
function fit(){
  vw=root.clientWidth||innerWidth; vh=root.clientHeight||innerHeight;
  R=Math.min(vh/H, vw/W*1.1);                 // 縦いっぱい。縦長の画面では左右を合わせて1割まで切る
  const s=ui.low.style; s.width=W*R+"px"; s.height=H*R+"px"; s.left=(vw-W*R)/2+"px"; s.top=(vh-H*R)/2+"px";
  D=Math.max(R,Math.sqrt(vw*vh/130000));      // 広い画面でも点の数を13万までにする
  const w=Math.ceil(vw/D)+1, h=Math.ceil(vh/D)+1;
  if(w!==fw||h!==fh){
    fw=w; fh=h; mw=2*fw+2; ANG=new Uint16Array(mw*(2*fh+2)); RAD=new Uint8Array(ANG.length);
    for(let y=0,n=0;y<2*fh+2;y++) for(let x=0;x<mw;x++,n++){ const a=y-fh-1,b=x-fw-1; ANG[n]=((Math.atan2(a,b)/(2*Math.PI)+1)*1024|0)&1023; RAD[n]=Math.min(255,Math.hypot(a,b)); }
    [ui.bg,ui.fg].forEach(c=>{ c.width=fw; c.height=fh; }); img=ui.bx.createImageData(fw,fh); px=new Uint32Array(img.data.buffer);
  }
  [ui.bg,ui.fg].forEach(c=>{ c.style.width=fw*D+"px"; c.style.height=fh*D+"px"; c.style.left=(vw-fw*D)/2+"px"; c.style.top=(vh-fh*D)/2+"px"; });
}
const toDot=(x,y)=>[(x-(vw-fw*D)/2)/D,(y-(vh-fh*D)/2)/D], fromPic=([x,y])=>[vw/2+(x-W/2)*R, vh/2+(y-H/2)*R];

/* ---------- 放射光(中心から広がる光のすじ)。角度の表をずらして色を引くだけなので軽い ---------- */
const BAY=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5];
const spokes=(seed,n,duty)=>{ const a=new Uint8Array(1024); let r=seed,x=0; const rnd=()=>(r=(r*16807)%2147483647)/2147483647, cut=[];
  for(let i=0;i<n;i++) cut.push(.5+rnd()); const sum=cut.reduce((s,v)=>s+v,0); for(const c of cut){ const w=c/sum*1024; a.fill(1,Math.round(x),Math.round(x+w*duty)); x+=w; } return a; };
const RA=spokes(71,15,.46), RB=spokes(1213,22,.34);
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)), u32=c=>(255<<24|Math.round(c[2])<<16|Math.round(c[1])<<8|Math.round(c[0]))>>>0;
const ramp=(...s)=>{ s=s.map(hex); return Array.from({length:17},(_,i)=>{ const p=i/16*(s.length-1),k=Math.min(s.length-2,p|0); return u32(s[k].map((v,j)=>mix(v,s[k+1][j],p-k))); }); };
const PAL={
  soft:[["#ffffff","#fff1c2","#ffd978","#ffc24d"],["#ffffff","#fff5d3","#ffe194","#ffcd62"],["#ffffff","#fff9e6","#ffedb8","#ffdc85"],["#ffffff","#ffffff","#fff6dc","#ffeab4"]].map(s=>ramp(...s)),
  gold:[["#ffffff","#ffd95a","#ffab1f","#d9760a"],["#ffffff","#ffe479","#ffbe2b","#ee8f14"],["#ffffff","#fff0a8","#ffd449","#ffae26"],["#ffffff","#fffbe0","#ffea8f","#ffd049"]].map(s=>ramp(...s)),
};
const hue=h=>{ h=(h%1+1)%1*6; return [Math.abs(h-3)-1,2-Math.abs(h-2),2-Math.abs(h-4)].map(v=>clamp(v)); };
const toHex=c=>"#"+c.map(v=>Math.round(clamp(v,0,255)).toString(16).padStart(2,"0")).join("");
const NIJI=Array.from({length:24},(_,i)=>{ const c=hue(i/24).map(v=>v*255), m=(q,w)=>toHex(c.map((v,j)=>mix(mix([10,17,48][j],v,q),255,w)));
  return [["#ffffff",m(.62,0),m(.4,0),m(.2,0)],["#ffffff",m(.85,.1),m(.62,0),m(.38,0)],["#ffffff",m(1,.5),m(1,.12),m(.8,0)],["#ffffff","#ffffff",m(1,.55),m(1,.25)]].map(s=>ramp(...s)); });
function rays(cx,cy,g,pal,k){                 // 中心(ドット) / 白く光る半径 / 色 / 時刻の番号
  const ox=fw+1-Math.round(cx), oy=fh+1-Math.round(cy), r1=k*3&1023, r2=1023-(k*4&1023), niji=pal==="niji", P=PAL[pal]; let n=0;
  for(let y=0;y<fh;y++){ let m=(y+oy)*mw+ox; const b=(y&3)<<2;
    for(let x=0;x<fw;x++,m++,n++){ const a=ANG[m], r=RAD[m]*1.15-g+BAY[b|x&3], lv=RA[a+r1&1023]*2+RB[a+r2&1023], T=niji?NIJI[((a+k*6&1023)*3>>7)%24]:P; px[n]=T[lv][r<0?0:r>271?16:r>>4]; } }
  ui.bx.putImageData(img,0,0);
}

/* ---------- 手前の効果: 輪・きらめき・紙吹雪・白い光 ---------- */
let bits=[], seed=1;
const rnd=()=>(seed=seed*16807%2147483647)/2147483647;
const TAPE=["#ffce2b","#ffe680","#ffffff","#ff5252","#34a6ff","#3ccf6e","#b06bff","#ffce2b"];
let pen=null;                                 // 描く先(手前=fx / カードの後ろ=bx)
const at=(x,y,w,h,c)=>{ pen.fillStyle=c; pen.fillRect(Math.round(x),Math.round(y),w,h); };
function ring(x,y,r,th,c){ if(r<1||th<=0) return; for(let i=0,n=Math.ceil(r*5);i<n;i++){ const a=i/n*2*Math.PI; at(x+Math.cos(a)*r-th/2,y+Math.sin(a)*r-th/2,th,th,typeof c==="function"?c(i/n):c); } }
function star(x,y,n,c){ at(x-n,y,2*n+1,1,c); at(x,y-n,1,2*n+1,c); if(n>2){ const m=n>>1; at(x-m,y-1,2*m+1,3,c); at(x-1,y-m,3,2*m+1,c); } }
function burst(x,y,n,pow){ for(let i=0;i<n;i++){ const a=rnd()*2*Math.PI, v=pow*(.35+rnd()*.65); bits.push({x,y,vx:Math.cos(a)*v,vy:Math.sin(a)*v-pow*.35,c:TAPE[rnd()*TAPE.length|0],p:rnd()*6,s:1+rnd()*2|0}); } }
function fall(n){ for(let i=0;i<n;i++) bits.push({x:rnd()*fw,y:-4-rnd()*30,vx:0,vy:22+rnd()*20,c:TAPE[rnd()*TAPE.length|0],p:rnd()*6,s:1+rnd()*2|0}); }
function tape(k,dt){ bits=bits.filter(b=>b.y<fh+6); for(const b of bits){ b.vx*=.93; b.vy=mix(b.vy,30+b.s*7,.07); b.x+=b.vx*dt+Math.sin(k*.25+b.p)*.5; b.y+=b.vy*dt; const w=Math.abs(Math.sin(k*.3+b.p)); at(b.x,b.y,1+Math.round(w*(b.s+1)),2+b.s-(w>.7?1:0),b.c); } }
const glow=a=>{ if(a>0){ ui.fx.globalAlpha=clamp(a); at(0,0,fw,fh,"#fff"); ui.fx.globalAlpha=1; } };
const wipe=()=>ui.fx.clearRect(0,0,fw,fh);

/* ---------- 机に向かう場面(03_NETA §3.2 で決まった動き) ---------- */
const SEQ=[...[0,1,2,3,4,5,6,0,1,2,3,4,5,6,7].map(i=>[100,i]),[200,7],[100,8],[100,9],[100,10],[250,11],...Array.from({length:18},(_,i)=>[100,12+i]),[500,29]];
const GATA=700,TAME=1500,DON=2000,GLOW=2650,WHITE=4050, TILT=1.1,DARK=.28,ZOOM=1.2,KICK=.12;
const JUMP=[1,-.65,.42,-.25,.12],TWIST=[-1.3,.85,-.5,.25],POP=[.05,.02],FLASH=[.85,.45,.2];
const frameAt=t=>{ let i=0,a=0; while(i<SEQ.length-1&&t>=a+SEQ[i][0]) a+=SEQ[i++][0]; return SEQ[i][1]; };
const shade=(x,y,r)=>{ const c=document.createElement("canvas"); c.width=W; c.height=H; const g=c.getContext("2d"),d=g.createImageData(W,H); for(let j=0,n=0;j<H;j++) for(let i=0;i<W;i++,n+=4){ const q=r?Math.hypot(i-x,j-y)/r:9; d.data.set([10,17,48,Math.round(clamp((q-.9)/2.1)*10)*25.5],n); } g.putImageData(d,0,0); return c; };
let MASK=null;
function pose(t){
  const k=t/50|0,p={a:0,ox:.5,oy:.5,x:0,y:0,s:1,zoom:1,fy:.25,dark:0,hole:0,flash:0};
  const rock=v=>{ p.a=v*TILT; p.ox=v>0?1:0; p.oy=1; };
  if(t<GATA){ if(t>=400&&t<500) rock(k%2?-.3:.45); }
  else if(t<TAME){ const n=t<1100?(t-GATA)/100|0:4+((t-1100)/50|0); rock((n%2?-1:1)*Math.min(1,.3+n*.07)); p.dark=DARK*(((t-GATA)/200|0)+1)/4; }
  else if(t<DON){ p.dark=DARK; if(t>=1800){ p.hole=t<1900?1:2; p.s=1-(t<1900?.012:.025); } }
  else don(p,t-DON,clamp((t-GLOW)/(WHITE-GLOW)),k,1);
  if(t>=3950) p.flash=clamp((t-3950)/100);
  return p;
}
function don(p,u,q,k,f){                       // ズドンの揺れと、ノートの光への寄り。f=強さ
  const j=u/50|0; p.flash=FLASH[j]||0; p.y=(JUMP[j]||0)*.05*f; p.a=(TWIST[j]||0)*f; p.s=1+(POP[j]||0)*f;
  p.zoom=(1+(ZOOM-1)*f+KICK*f*Math.exp(-u/60))*(1+.12*q*q); p.fy=.25+.35*q*q;
  if(q>0&&q<.8928){ const v=(k%2?-1:1)*q; p.a+=.225*v; p.x+=.0045*v; p.y-=.0025*v; }
}
function photo(p,paint){                       // 1コマ描いて(paintが無ければ前の絵のまま)、傾きと寄りをかける
  const x=ui.lx; if(paint) paint(x);
  if(p.dark){ x.globalAlpha=p.dark; x.drawImage(MASK[p.hole],0,0); x.globalAlpha=1; }
  if(p.flash){ x.globalAlpha=p.flash; x.fillStyle="#fff"; x.fillRect(0,0,W,H); x.globalAlpha=1; }
  const a=(vw-W*R)/2,b=(vh-H*R)/2;
  ui.pic.style.transformOrigin=`${a+W*R*p.ox}px ${b+H*R*p.oy}px`; ui.pic.style.transform=`translate(${p.x*W*R}px,${p.y*W*R}px) rotate(${p.a}deg) scale(${p.s})`;
  ui.low.style.transformOrigin=`50% ${p.fy*100}%`; ui.low.style.transform=`scale(${p.zoom})`;
}
const cell=i=>x=>x.drawImage(sheet,i%6*W,(i/6|0)*H,W,H,0,0,W,H);
/* 虹色のコマ: いまのコマと「光の無い部屋」の差=光の量。その分だけ虹の色に置きかえる(絵は足していない) */
const DIM=.34;                                 // 光の届かない所の部屋の明るさ
let niji=null;
function nijiMake(){                           // 下ごしらえ(まっ暗な間に1回だけ)
  if(niji) return; const x=ui.lx, n=W*H; cell(30)(x);
  const B=x.getImageData(0,0,W,H).data, T=Array.from({length:18},(_,j)=>hue(j/18)), m={sum:new Uint16Array(n),inv:new Float32Array(n),h:new Uint8Array(n),sh:new Uint8Array(n),sw:new Float32Array(n),v:new Uint8Array(n),room:new Uint8Array(n*3),light:new Uint8Array(18*9*3),bulb:new Float32Array(18*3)};
  for(let j=0,k=0;j<H;j++) for(let c=0;c<W;c++,k++){
    const q=k*4, r=Math.hypot(c-NOTE[0],j-NOTE[1]), a=Math.atan2(j-NOTE[1],c-NOTE[0])/(2*Math.PI)+1, d=Math.hypot(c-BULB[0],j-BULB[1]), e=Math.atan2(j-BULB[1],c-BULB[0])/(2*Math.PI)+1, l=clamp(1.15-d/130,DIM,1), near=clamp((105-d)/25)*clamp((152-j)/24);   // 電球の明かりは、ふちに境目が出ないように、だんだん弱くする
    m.sum[k]=B[q]+B[q+1]+B[q+2]; m.inv[k]=8/(766-m.sum[k]); m.h[k]=(a*54-r/220*18+36)%18; m.sh[k]=(e*36-d/160*18+36)%18;
    m.sw[k]=near*clamp((Math.min(B[q],B[q+1])-B[q+2]-18)/90); m.v[k]=Math.max(B[q],B[q+1],B[q+2])*l; for(let i=0;i<3;i++) m.room[k*3+i]=B[q+i]*l;
  }
  T.forEach((C,j)=>C.forEach((v,i)=>{ m.bulb[j*3+i]=.25+.75*v; for(let a=0;a<9;a++){ const w=clamp(a/8*2.2-1.2); m.light[(j*9+a)*3+i]=255*v*(1-w)+255*w; } }));
  niji=m;
}
function nijiCell(i,ph){
  return x=>{
    nijiMake(); cell(i)(x); const im=x.getImageData(0,0,W,H), d=im.data, {sum,inv,h,sh,sw,v,room,light,bulb}=niji, s=Math.round(ph*18), s2=s*2;
    for(let k=0,q=0,c=0,n=W*H;k<n;k++,q+=4,c+=3){
      const a=Math.min(8,(d[q]+d[q+1]+d[q+2]-sum[k])*inv[k]+.5|0), z=sw[k]; let r=room[c],g=room[c+1],b=room[c+2];
      if(z>0){ const t=(sh[k]+s2)%18*3, y=v[k]*z, o=1-z; r=r*o+y*bulb[t]; g=g*o+y*bulb[t+1]; b=b*o+y*bulb[t+2]; }
      if(a>0){ const t=((h[k]+s)%18*9+a)*3, f=a/8; r+=(light[t]-r)*f; g+=(light[t+1]-g)*f; b+=(light[t+2]-b)*f; }
      d[q]=r; d[q+1]=g; d[q+2]=b;
    }
    x.putImageData(im,0,0); };
}

/* ---------- パーツのカード ---------- */
function card(p,sm){
  const e=document.createElement("div"),c=KIND[p.kind]||KIND["ボケ"],r=rank(p.pow);
  e.className=`gx-card r${r} f-${p.fmt||"both"}${sm?" sm":""}`; e.style.cssText=`--c:${c[0]};--l:${c[1]};--d:${c[2]}`;
  [["b",""],["k",p.kind],["p",""],["n",p.pow],["t",p.tag],["f",sm&&p.fmt?o.label(p).replace(/用$/,""):o.label(p)],["s",RANK[r]],["v",""]].forEach(([n,t])=>{ if(n==="s"&&!t) return; const d=document.createElement("div"); d.className=n; d.textContent=t; if(n==="s"){ d.innerHTML=t.replace(/!+/,m=>`<b class="x${m.length}"></b>`); d.setAttribute("aria-label",t); }   // 「!」は書体のままだと伸ばし棒に見えるので、形を描く
    if(n==="n") d.setAttribute("aria-label","威力"+t); e.appendChild(d); });
  ui.cards.appendChild(e); return e;
}
const hide=e=>{ e.style.visibility="hidden"; };
const put=(e,x,y,s=1,rot=0,v=0,sx=1)=>{ e.style.visibility=s>0?"visible":"hidden"; e.style.setProperty("--v",v); e.style.setProperty("--sc",clamp((.4-v)*2.5)); e.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%) rotate(${rot}deg) scale(${s*sx},${s})`; };
let slots=[], bigU=20, mid=[0,0], dockH=96;
function seat(){                               // 置き場所を決める。10枚は 2-3-3-2 / 3-4-3 / 5-5 のうち、画面に大きく出せる並び
  const k=typeof scK==="function"?scK():1, low=vh<700, top=(low?46:58)*k, a=Math.min(vw,900*k)-28*k, b=vh-dockH-top-14*k, g=10*k, hu=13.7;   // hu=1枚の高さ(影と間を含む)
  bigU=Math.min(26*k,(vh-dockH-150*k)/14.9,vw*.66/10); mid=[vw/2,(vh-dockH+top)/2-2];
  if(ten){
    const fits=r=>{ const m=Math.max(...r); return Math.min((a-(m-1)*g)/(m*10.6),(b-(r.length-1)*g)/(r.length*hu)); };
    const rows=[[2,3,3,2],[3,4,3],[5,5]].sort((x,y)=>fits(y)-fits(x))[0], u=smallU=Math.min(fits(rows),15*k);
    slots=rows.flatMap((n,r)=>Array.from({length:n},(_,i)=>[vw/2+(i-(n-1)/2)*(u*10.6+g), top+b/2+(r-(rows.length-1)/2)*(u*hu+g)]));
  } else { smallU=bigU; slots=[mid]; }
  cards.forEach(e=>e.style.setProperty("--u",smallU+"px")); if(big) big.style.setProperty("--u",bigU+"px");
  ui.ttl.style.top=Math.max(6,ten?slots[0][1]-smallU*6.9-(low?38:48)*k:mid[1]-bigU*7.5-(best>=9?66:54)*k)+"px";
}

/* ---------- 流れ ---------- */
let smallU=10;
function go(f){ GachaSound.scene(f.name,ten); scene=f; st=0; lastK=0; skip=null; f(0,true); }   // 場面の1枚目はその場で描く(切れ目に前の絵や地の色を見せない)
function step(d){ clock+=d; st+=d; const k=st/50|0, beat=k!==lastK; lastK=k; if(scene) scene(st,beat); GachaSound.tick(st); }
function tick(now){ raf=requestAnimationFrame(tick); const d=prev?Math.min(now-prev,100):0; prev=now; step(d); }
async function show(got){
  build(); parts=got; all.push(...got); ten=got.length>1; best=Math.max(...got.map(p=>p.pow)); GachaSound.begin(best,o.audio&&o.audio());
  scene=skip=null; root.classList.add("show"); ui.cards.innerHTML=""; big=null; bits=[]; seed=got.length*7919+best*31+1; ui.at=Infinity;
  ui.dock.style.visibility="hidden"; ui.hint.textContent=""; ui.ttl.style.opacity=0;
  ui.left.textContent=o.idea(); ui.more.textContent=`もう${got.length}回`; ui.more.disabled=o.idea()<o.cost*got.length;
  fit(); MASK=MASK||[shade(),shade(106,88,17),shade(110,79,36)]; dockH=ui.dock.offsetHeight; cards=got.map(p=>card(p,ten)); seat(); [ui.bg,ui.fg,ui.pic].forEach(e=>e.style.display="none");
  const ok=fxOn()&&await Promise.race([Promise.all([load(),sounds]),new Promise(r=>setTimeout(r,2500))]).then(()=>!!sheet); sounds=null;   // 絵が届かないときは、すぐ結果を出す。音だけ届かないときは、音なしで始める
  if(ok){ ui.pic.style.display=""; ui.hint.textContent="タップで早送り"; go(best>=9?introGod:intro); } else finish(true);
  if(!raf){ prev=0; raf=requestAnimationFrame(tick); }
}
function close(){ GachaSound.stop(); cancelAnimationFrame(raf); raf=0; scene=skip=null; root.classList.remove("show"); if(o.done) o.done(all); }
const light=()=>{ ui.pic.style.display="none"; [ui.bg,ui.fg].forEach(c=>c.style.display=""); };   // 机の場面から、光の場面へ
const tone=()=>best>=9?"niji":best>=7?"gold":"soft";
const born=()=>{ light(); ten?startDeal(0):best>=9?startGod(0):go(rise); };

function intro(t,beat){                        // いつもの4秒
  if(t>=WHITE) return born();
  skip=born; if(beat||t>=DON) photo(pose(t),cell(frameAt(t)));
}
/* 威力9が入っているとき: いつもの所で光らず、もっと大きくガタガタ → まっ暗 → 虹色の大きなズドン */
const G2=1900,KURA=2800,DON2=3300,NIJ=3700,END2=5500;
let p0=false;                                  // 虹のコマをもう描いたか
function introGod(t,beat){
  if(t>=END2) return born();
  skip=born; const k=t/50|0, p={a:0,ox:.5,oy:.5,x:0,y:0,s:1,zoom:1,fy:.25,dark:0,hole:0,flash:0};
  if(t<TAME){ if(beat) photo(pose(t),cell(frameAt(t))); }
  else if(t<G2){ p.dark=t<1700?.36:.5; if(beat) photo(p,cell(7)); }
  else if(t<KURA){ const n=(t-G2)/50|0, v=(n%2?-1:1)*(1.2+n*.1); p.a=v; p.ox=v>0?1:0; p.oy=1; p.y=(n%3-1)*.006; p.dark=mix(.44,.7,n/18); if(beat) photo(p,cell(n>>1&7)); }
  else if(t<DON2){                             // まっ暗な中で、電球のところが一度だけ光る
    if(!beat) return; ui.fg.style.display=""; wipe(); at(0,0,fw,fh,"#000"); p0=false; if(t>=KURA+100) nijiMake(); const q=[0,0,0,0,0,1,3,6,3,1][(t-KURA)/50|0]; if(q) star(...toDot(...fromPic(BULB)),q*2,"#fff");
  } else {
    const u=t-DON2, q=clamp((t-NIJ)/(END2-NIJ)); don(p,u,q,k,1.7); if(t>=END2-150) p.flash=clamp((t-END2+150)/120);
    if(beat){ ui.fg.style.display=""; wipe(); const [x,y]=toDot(...fromPic([BULB[0],BULB[1]*.8]));
      if(u<600) [0,130].forEach(s=>ring(x,y,(u-s)*.42,Math.ceil(5-(u-s)/120),spectrum(k,200)));
      if(q>0){ if(k%4===0) burst(...toDot(...fromPic(NOTE)),5+q*10|0,120+q*110); tape(k,.05); }
      photo(p,k%2===0||u<250||p.flash||!p0?nijiCell(t<NIJ?11:Math.min(29,12+((t-NIJ)/100|0)),t/900):null); p0=true; }
  }
}
const spectrum=(k,v)=>a=>toHex(hue(a*2+k*.05).map(c=>c*v+255-v));

function rise(t,beat){                         // 1回: 白い光の中から、カードが上がってくる
  const p=out(clamp((t-150)/750)), a=fromPic(NOTE), x=mix(a[0],mid[0],p), y=mix(a[1],mid[1],p), c=t-930;
  if(c>420) return finish();
  skip=finish;
  if(beat){ rays(...toDot(x,y),mix(320,58,clamp((t-250)/900)),tone(),lastK); wipe(); if(c>0){ ring(...toDot(...mid),c*.5,Math.ceil(5-c/110),"#fff"); glow(.8-c/200); if(best>=7) twinkle(lastK); } }
  put(cards[0],x,y,t<150?0:c<0?mix(.06,1,p):1+.12*Math.exp(-c/90)*Math.cos(c/45),mix(-14,0,p),clamp(1-c/260));
}
/* 10回: ノートの光から1枚ずつ飛び出して並ぶ。威力9の番になったら止めて、特別な演出をはさむ */
let flown=[], nx=0, from=0;                    // 飛び出した時刻(まだなら null) / つぎに出すカード / それを出す時刻
function startDeal(i){ nx=i; from=i?60:330; flown=parts.map((_,j)=>j<i?-1e4:null); go(deal); }
function deal(t,beat){
  const isGod=()=>nx<parts.length&&parts[nx].pow>=9;
  if(nx<parts.length&&t>=from){ if(isGod()) return startGod(nx); flown[nx++]=t; GachaSound.card(nx-1,t,parts[nx-1].pow,nx===parts.length); from=t+(isGod()?640:170); }   // 威力9の前は、出たカードが席に着くまで待つ
  if(nx>=parts.length&&t>from+300) return finish();
  skip=()=>{ while(nx<parts.length&&!isGod()) flown[nx++]=-1e4; isGod()?startGod(nx):finish(); };
  const a=fromPic(NOTE), hot=[];
  cards.forEach((e,i)=>{ if(flown[i]===null) return hide(e); const u=t-flown[i], c=u-420, p=out(clamp(u/420)), [x,y]=slots[i]; if(c>=0&&c<300) hot.push([i,c]);
    put(e,mix(a[0],x,p),mix(a[1],y,p)-Math.sin(p*Math.PI)*vh*.05,c<0?mix(.1,1.12,p):1+.12*Math.exp(-c/70)*Math.cos(c/40),mix(i%2?24:-24,0,p),clamp(1-c/200)); });
  if(beat){ rays(...toDot(...a),nx&&flown[0]<0?70:mix(320,70,clamp((t-150)/900)),tone(),lastK); wipe(); hot.forEach(([i,c])=>{ if(parts[i].pow>=7) ring(...toDot(...slots[i]),14+c*.22,Math.ceil(4-c/90),"#fff"); }); if(best>=9) tape(lastK,.05); }
}
/* 威力9: 虹色の光と紙吹雪の中、光の柱をカードが回りながら降りてくる */
const HIT=1300;                                // カードが着く時刻
let godI=0, godWait=0;
function startGod(i){                          // 10回の途中では、先に短く暗転する
  godI=i; godWait=ten?450:0; if(big) big.remove(); big=card(parts[i]); seat(); hide(big);
  if(!ten) cards.forEach(hide); go(god);
}
function god(t,beat){
  const T=t-godWait, k=lastK, c=T-HIT;
  if(c>620) return godDone();
  skip=godDone; if(ten&&t>200) cards.forEach(hide);
  if(beat){                                    // 光を回す速さ・カードの回る数は、同じ所の明暗が1秒に3回を超えないように(光の点滅の基準)
    if(T>=0){ rays(...toDot(...mid),mix(200,64,clamp(T/400)),"niji",k); if(c<500) pillar(clamp(T/220)*(c>0?1-c/500:1)); }
    wipe();
    if(T<0){ ui.fx.globalAlpha=clamp((t+60)/200); at(0,0,fw,fh,"#000"); ui.fx.globalAlpha=1; }
    else{
      if(k%2===0) fall(1); if(c>=0&&c<50) burst(...toDot(...mid),70,230); tape(k,.05);
      if(c>0) [0,140].forEach(s=>ring(...toDot(...mid),(c-s)*.45,Math.ceil(6-(c-s)/110),spectrum(k,170)));
      glow(T<160?1-T/160:c>=0&&c<260?1-c/260:0);
    }
  }
  const q=c>=0&&c<330?7*Math.exp(-c/90):0, v=q>1?(k%2?-q:q):0;   // 着いた瞬間に画面が揺れる
  [ui.cards,ui.bg].forEach(e=>e.style.transform=v?`translate(${v*.6}px,${v}px)`:"");
  if(T<150) return hide(big);
  const p=clamp((T-150)/(HIT-150)), cs=Math.cos((1-p)**1.7*Math.PI*3);
  put(big,mid[0],mix(-bigU*9,mid[1],out(p)),c<0?1:1+.16*Math.exp(-c/90)*Math.cos(c/45),0,c<0?1:clamp(1-c/300),c<0?Math.max(.06,Math.abs(cs)):1); spin();
}
function pillar(p){                            // 上から差す光の柱(ふちは市松)
  const w=Math.round(bigU*4.4/D*p), x=ui.bx, cx=Math.round(toDot(...mid)[0]); if(w<1) return;
  [["#ffe680",1],["#fff3c0",.82],["#ffffff",.62]].forEach(([c,s])=>{ const v=Math.round(w*s); x.fillStyle=c; x.fillRect(cx-v,0,v*2,fh); for(let y=0;y<fh;y+=2){ x.fillRect(cx-v-2,y,1,1); x.fillRect(cx-v-1,y+1,1,1); x.fillRect(cx+v+1,y,1,1); x.fillRect(cx+v,y+1,1,1); } });
}
function godDone(){ godClean(); if(ten){ cards.forEach(hide); go(wait); } else finish(); }
function wait(t,beat){                         // 10回の途中の威力9は、タップされるまで見せておく
  ui.hint.textContent=t>250?"タップで次へ":""; skip=t>250?()=>go(back):null;
  if(beat) shine(mid[1],t); put(big,...mid); spin();
}
function back(t,beat){                         // 大きなカードが自分の席へ戻る → 続きを出す
  const p=out(clamp(t/300)), [x,y]=slots[godI]; ui.hint.textContent="タップで早送り";
  if(p>=1){ big.remove(); big=null; return startDeal(godI+1); }
  cards.forEach((e,i)=>i<godI?put(e,...slots[i]):hide(e)); put(big,mix(mid[0],x,p),mix(mid[1],y,p),mix(1,smallU/bigU,p));
  if(beat){ rays(...toDot(...fromPic(NOTE)),70,tone(),lastK); wipe(); tape(lastK,.05); }
}
const spin=()=>ui.cards.querySelectorAll(".r3").forEach(e=>e.style.setProperty("--h",(clock/50|0)*18%360+"deg"));   // 虹のふちを回す
function twinkle(k){                           // 威力7以上のカードのまわりのきらめき
  cards.forEach((e,j)=>{ if(parts[j].pow<7) return; const [x,y]=slots[j]; for(let i=0;i<(ten?2:7);i++){ const c=k+i*9+j*5, s=[0,1,2,4,2,1][c%26]||0; if(!s) continue; const r=((c/26|0)*7+i*13+j*3)*2.399, [a,b]=toDot(x+Math.cos(r)*smallU*5.6,y+Math.sin(r)*smallU*7.6); star(a,b,ten?Math.ceil(s/2):s,"#fff"); } });
}
function shine(y,t){ rays(...toDot(vw/2,y),mix(120,58,clamp(t/500)),tone(),lastK); wipe(); if(best>=9){ if(lastK%3===0) fall(1); pen=ui.bx; tape(lastK,.05); pen=ui.fx; } }
let quick=false;
function finish(q){                            // 結果の画面へ(早送りも、演出オフもここに来る)
  quick=q===true; if(big){ big.remove(); big=null; } light(); godClean();
  cards.forEach((e,i)=>put(e,...slots[i])); ui.hint.textContent="";
  ui.dock.style.visibility="visible"; ui.at=clock+(quick?120:350); ui.end.focus({preventScroll:true}); go(rest);
}
const godClean=()=>[ui.cards,ui.bg].forEach(e=>e.style.transform="");
function rest(t,beat){
  if(beat&&!(calm.matches&&quick&&t)){ shine(ten?mix(quick?vh*.44:fromPic(NOTE)[1],vh*.44,out(clamp(t/600))):mid[1],t+500); twinkle(lastK); }
  const p=out(clamp(t/160)); ui.ttl.style.opacity=p; ui.ttl.style.transform=`scale(${mix(1.6,1,p)})`; spin();
  if(quick) cards.forEach((e,i)=>{ const u=t-(ten?i*22:0); if(u<200) put(e,...slots[i],mix(.6,1,out(clamp(u/150))),0,clamp(1-u/150)); });
}
return {open, show, step, hold(){ cancelAnimationFrame(raf); raf=1; }, set(v){ o=v; }};
})();
