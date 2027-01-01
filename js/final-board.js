/* =========================================================================
   決勝の採点ボード(SCORING §7.6「点が開く演出」・2027-01-01ユーザー承認)
   ・審査員5人が横に並び、その上に大きなモニターが1枚。
   ・ファーストラウンド showFirstRound(fr, done): 点がモニターの中央にドンと出て、縮みながらその審査員の頭の上へ → 一言(アップ)。
     5人そろったら合計 → 順位(下に順位表)。fr は js/judges.js の finalFirstRound()
   ・最終決戦 showFinalVote(vr, done): 審査員の名前の札が裏返ると、票を入れた組の名前。vr は finalVote()
   ・司会の台詞は SCRIPTS 審-02(data/scripts.json)。自動で進む。タップで進めるのは、審査員の一言・2年目のモノローグ・最後の画面だけ
   ・絵: images/final/(tools/bg/build_final_board.py)と審査員の images/px2/judge_*.png
   ・途中で閉じたときの再開(js/flow.js): ボードの後ろに札(#modal)のボタン fb-next を1つ置き、最後のタップでそれを押す。早送りのときはボードを出さない
   success-play.html のグローバル(SCRIPTS_DATA, duoName, rankGroups, openModal, closeModal, Flow, scDeco, scDecoHtml, scEsc, SC_NM_ON/OFF)を実行時に使う。
   ========================================================================= */
const FinalBoard = (() => {
"use strict";
const IMG = "images/final/";
// 間合い(ミリ秒)。open・sum・mid は【提案・未承認】、ほかは承認された試作の値(PARAMS「採点ボードの間合い」)
const T = {open:2200, sum:1500, mid:1600,
  call:900, don:800, move:460, set:260, next:320, sumWait:1200, rankWait:1300, cue:500,
  winWait:1300, key:1900, flip:480, gap:560, gapAfter:300, cheer:1500};

const CSS = `
&{position:fixed;inset:0;z-index:45;background:#0b0f22;color:#fff6dc;display:grid;place-items:center;overflow:hidden;user-select:none;-webkit-user-select:none;cursor:pointer;touch-action:manipulation;padding:env(safe-area-inset-top,0px) 0 env(safe-area-inset-bottom,0px);
 --h:calc(100vh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px));--b:calc(min(var(--fw),var(--h)*.57)/390);--jp:"Zen Kaku Gothic New","Hiragino Sans",sans-serif}
@supports(height:1dvh){&{--h:calc(100dvh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px))}}
& *{box-sizing:border-box;min-width:0}
& .w{width:calc(390*var(--b))}
/* 場面: 背景(300x324)の前に、大モニターの中身 → 枠 → 審査員 の順に重ねる */
& .scene{font-synthesis:none;height:calc(421*var(--b));position:relative;overflow:hidden;background:#0b0807}
& .cam{position:absolute;inset:0;transform-origin:0 0;transition:transform .32s cubic-bezier(.3,.8,.3,1)}
& .cam2{position:absolute;inset:0}
& .bg{position:absolute;inset:0;width:100%;height:100%;image-rendering:pixelated;transition:filter .3s}
& .ttl{height:calc(18*var(--b));position:absolute;left:0;right:0;top:calc(3*var(--b))}
& .big{position:absolute;left:calc(27*var(--b));width:calc(336*var(--b));top:calc(44*var(--b));height:calc(177*var(--b));background:#04040a;overflow:hidden}
& .sky,& .star{position:absolute;left:-12%;top:-20%;width:124%;height:140%;object-fit:cover;transition:filter .3s}
& .sky{animation:fbSky 46s ease-in-out infinite alternate}& .star{animation:fbStar 34s ease-in-out infinite alternate}
@keyframes fbSky{from{transform:translate(-4%,3%)}to{transform:translate(5%,-4%) scale(1.12)}}
@keyframes fbStar{from{transform:translate(4%,-2%)}to{transform:translate(-5%,3%) scale(1.06)}}
& .hit .sky{filter:brightness(1.75) saturate(1.2)}
/* ドンと出た瞬間だけ、奥から光が走る */
& .ray{position:absolute;left:-15%;width:130%;aspect-ratio:1;top:50%;margin-top:-65%;opacity:0;background:repeating-conic-gradient(from 3deg,transparent 0 5deg,rgba(190,205,255,.5) 5.5deg 6deg,transparent 7deg 11deg,rgba(255,222,150,.55) 11.4deg 12deg,transparent 13deg 19deg);-webkit-mask:radial-gradient(transparent 22%,#000 60%);mask:radial-gradient(transparent 22%,#000 60%)}
& .hit .ray{animation:fbRay .6s cubic-bezier(.1,.7,.3,1)}
@keyframes fbRay{0%{opacity:1;transform:scale(.35)}100%{opacity:0;transform:scale(1.5)}}
& .frame{position:absolute;left:calc(4*var(--b));top:calc(22*var(--b));width:calc(382*var(--b));height:calc(221*var(--b));image-rendering:pixelated;pointer-events:none}
& .hit .frame{animation:fbFlash .5s steps(4)}
@keyframes fbFlash{0%,60%{filter:brightness(1.9) drop-shadow(0 0 8px #ffd36b)}30%,100%{filter:none}}
& .hit .cam2{animation:fbQuake .28s steps(4)}
@keyframes fbQuake{25%{transform:translate(calc(-4*var(--b)),calc(3*var(--b)))}50%{transform:translate(calc(4*var(--b)),calc(-3*var(--b)))}75%{transform:translate(calc(-2*var(--b)),calc(-2*var(--b)))}}
/* 点の枠: 1em=枠の高さ。大きい点も頭の上の点も同じ作りなので、縮むとそのまま収まる */
& .sc{position:relative;display:grid;place-items:center;width:1.43em;height:1em;border:.055em solid transparent;border-radius:.05em;
 background:linear-gradient(#0b0b10,#000) padding-box,linear-gradient(160deg,#fff3b8,#e9b53c 22%,#8a5a12 46%,#ffe08a 60%,#b67a1c 82%,#fff0b0) border-box;
 box-shadow:inset 0 0 0 .012em #6b4610,0 .03em .09em rgba(0,0,0,.7)}
& .sc.t{width:1.92em}
& .o{position:absolute;inset:0;width:100%;height:100%;overflow:visible;text-anchor:middle;writing-mode:horizontal-tb;font-family:var(--jp);font-weight:700}
& .o text{stroke-linejoin:round;stroke-linecap:round}
& .slot{position:absolute;bottom:calc(8*var(--b));left:calc((4 + 67*var(--i))*var(--b));font-size:calc(42*var(--b));transition:opacity .12s}
& .don .slot{opacity:0}
& .slot.in .sc{animation:fbPop .22s}
@keyframes fbPop{0%{transform:scale(1.18)}100%{transform:none}}
& .fly{position:absolute;left:calc(195*var(--b));top:calc(132*var(--b));width:0;height:0}
& .fly>*{position:absolute;left:0;top:0;translate:-50% -50%;will-change:transform}
& .fly .sc{font-size:calc(146*var(--b))}
& .fly.sum{top:calc(105*var(--b))}& .fly.sum .sc{font-size:calc(108*var(--b))}
& .j{position:absolute;top:0;width:calc(71.25*var(--b));height:100%;left:calc((16.4 + 71.25*var(--i))*var(--b));transition:filter .3s}
& .who{position:absolute;left:50%;top:calc(230*var(--b));width:calc(143*var(--b));height:calc(104*var(--b));margin-left:calc(-71*var(--b));overflow:hidden}
& .who img{display:block;width:100%;image-rendering:pixelated}
& .sp .who img{animation:fbBob .5s steps(2) 2}
@keyframes fbBob{50%{transform:translateY(calc(-4*var(--b)))}}
& .pl{position:absolute;top:calc(332*var(--b));left:calc(8.6*var(--b));width:calc(54*var(--b));height:calc(21*var(--b));display:grid;place-items:center;color:#2a1410;font:700 calc(13.5*var(--b))/1 var(--jp);white-space:nowrap;background:url(${IMG}plate.png) center/100% 100%;image-rendering:pixelated}
& .talk .j:not(.sp){filter:brightness(.5)}
/* 最終決戦の札: 表=審査員の名前 / 裏=組の名前 */
& .cards{position:absolute;inset:calc(6*var(--b)) calc(5*var(--b));display:grid;grid-template-columns:repeat(5,1fr);gap:calc(5*var(--b))}
& .card{position:relative;perspective:calc(420*var(--b));transition:filter .3s}
& .in2{position:absolute;inset:0;transform-style:preserve-3d;transition:transform .55s cubic-bezier(.5,0,.3,1.2)}
& .in2>div{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;border:calc(5*var(--b)) solid transparent;border-radius:calc(2.5*var(--b));
 background:var(--in) padding-box,linear-gradient(155deg,#fff3b8,#e9b53c 14%,#8a5a12 30%,#ffe08a 44%,#c08524 58%,#fff0b0 70%,#9a6616 84%,#ffe9a0) border-box;box-shadow:0 calc(2*var(--b)) calc(5*var(--b)) rgba(0,0,0,.75)}
& .in2>div::before{content:"";position:absolute;inset:0;border:calc(1.2*var(--b)) solid #4a2c08;box-shadow:inset 0 0 calc(9*var(--b)) rgba(0,0,0,var(--dp)),inset 0 0 0 calc(1.3*var(--b)) #e7b84c}
& .bk{--in:radial-gradient(120% 70% at 50% 38%,#b3202b,#6d0d16 62%,#3d060c);--dp:.55}
& .fr{--in:radial-gradient(120% 70% at 50% 38%,#fffef6,#f7e9c4 70%,#dcc28a);--dp:.22;transform:rotateY(180deg)}
& .op .in2{transform:rotateY(180deg)}
& .wait .in2{animation:fbShake .24s steps(2) infinite}
@keyframes fbShake{50%{transform:translateX(calc(1.5*var(--b))) rotate(.6deg)}}
& .hush .bg,& .hush .frame{filter:brightness(.34)}& .hush .j:not(.cur),& .hush .card:not(.wait){filter:brightness(.38)}
& .wait{filter:drop-shadow(0 0 calc(7*var(--b)) #ffe27a)}
& .paper i{position:absolute;top:-4%;width:calc(6*var(--b));height:calc(9*var(--b));animation:fbFall linear infinite}
@keyframes fbFall{to{transform:translateY(calc(450*var(--b))) rotate(540deg)}}
/* 台詞窓 */
& .box{position:relative;height:calc(104*var(--b));background:linear-gradient(#fffdf4,#fff1cf);border-block:3px solid var(--ink);color:var(--ink);padding:calc(7*var(--b)) calc(14*var(--b));font-size:calc(16*var(--b));line-height:1.45;text-align:left}
& .box .n{display:inline-block;background:var(--pop-red);color:#fff;border:2px solid var(--ink);border-radius:calc(7*var(--b));font-size:calc(13*var(--b));padding:0 calc(8*var(--b));margin-bottom:calc(3*var(--b))}
& .box p{margin:0;white-space:pre-line}& .box .fx{text-align:center;font-size:calc(21*var(--b));padding-top:calc(24*var(--b));color:#2f6fd0}& .box .mono{padding-top:calc(25*var(--b))}
& .cue{position:absolute;right:calc(12*var(--b));bottom:calc(5*var(--b));font-size:calc(12*var(--b));color:#6f79a8}
/* 順位表 */
& .rank{margin:0;padding:calc(7*var(--b)) calc(10*var(--b));list-style:none;display:grid;grid-template:repeat(5,auto)/1fr 1fr;grid-auto-flow:column;align-content:start;gap:calc(3*var(--b)) calc(8*var(--b));height:calc(152*var(--b));font-size:calc(13*var(--b))}
& .rank li{display:flex;gap:calc(6*var(--b));padding:calc(2*var(--b)) calc(7*var(--b));background:#1c2759;line-height:1.5}
& .rank em{font-style:normal;color:#9aa8e0;width:calc(28*var(--b));flex:none}& .rank span{flex:1;white-space:nowrap;overflow:hidden}
& .rank .t{background:#6a3b0c}& .rank .t em{color:#ffe08a}& .rank .me{background:#c9252b;animation:fbPop .4s steps(5)}& .rank .me em{color:#fff}
@media(prefers-reduced-motion:reduce){& *{animation:none!important;transition:none!important}}
`.replace(/&/g, "#fboard");

// 縁取り文字の色: 塗り[グラデーション] / 内の縁 / 外の縁。g・s・b=点(金・銀・青) / k=審査員の名札 / p・r=主人公たち・平成レトロ / t=題
const INK = {g:["#fff8d0 18%,#ffd648 47%,#c98512 53%,#ffe48a 84%","#4a2a04","#fff4cf"], s:["#ffffff 18%,#d3dae3 47%,#8c96a5 53%,#f2f5f9 84%","#232a36","#ffffff"], b:["#d8efff 18%,#55aaff 47%,#1a5ed2 53%,#8fcbff 84%","#06225c","#e6f3ff"],
  k:["#fffdf0 10%,#ffe08a 90%","#3b0508","#e3ad3e"], p:["#ff3a44 10%,#b3000c 92%","#ffffff","#7c0008"], r:["#3c6cf0 10%,#0f2a8a 92%","#ffffff","#0a1c5e"], t:["#fff6d2 10%,#ffd873 90%","#3a1c04","#3a1c04"]};
const DEFS = `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>${Object.entries(INK).map(([k, v]) =>
  `<linearGradient id="fb-ink-${k}" x1="0" y1="0" x2="0" y2="1">${v[0].split(",").map(c => { const [a, b] = c.split(" "); return `<stop offset="${b}" stop-color="${a}"/>`; }).join("")}</linearGradient>`).join("")}</defs></svg>`;
const esc = t => String(t).replace(/[&<>"]/g, c => `&#${c.charCodeAt()};`);
// 縁取り文字: 外の縁 → 内の縁 → 塗り の順に3重に描く。parts=[[文字, x, y, 向き]]。w1・w2=縁の太さ(字の大きさに対する割合)
function draw(k, W, H, fs, parts, label, ls = 0, w1 = .17, w2 = .085){
  const one = a => parts.map(([t, x, y, q]) => `<text x="${x}" y="${y}" ${q || ""} ${a}>${esc(t)}</text>`).join("");
  return `<svg class="o" viewBox="0 0 ${W} ${H}" font-size="${fs}" letter-spacing="${ls}" role="img" aria-label="${esc(label)}">${one(`fill="${INK[k][2]}" stroke="${INK[k][2]}" stroke-width="${fs * w1}"`)}${one(`fill="${INK[k][1]}" stroke="${INK[k][1]}" stroke-width="${fs * w2}"`)}${one(`fill="url(#fb-ink-${k})"`)}</svg>`;
}
// 90点以上=金 / 80〜89点=銀 / 79点以下=青。合計は5人の平均で同じ色分け(450以上 / 400〜449 / 399以下)
const tone = n => n >= 90 ? "g" : n >= 80 ? "s" : "b";
function box(n, sum){ const W = sum ? 181 : 132, fs = sum ? 82 : 87;   // 枠の高さ=100(縁を除いて89)
  return `<div class="sc ${sum ? "t" : ""}">${draw(tone(sum ? n / 5 : n), W, 89, fs, [[n, (W + 1) / 2, 44.5 + fs * .365]], n, 1)}</div>`; }
// 札の縦書き。長音などは寝かせ、小さいかなは右上へ寄せる。字数が多いときは縦に少しつぶして横幅を保つ
function tate(t, k, fs){
  const c = [...t], n = c.length, st = Math.min(fs * 1.14, 150 / n), h = Math.min(fs, st / 1.05) * 1.04, w = Math.min(fs * 1.04, Math.max(h, Math.min(27, h * 1.35))), sx = (w / h).toFixed(3), y0 = 77.5 - st * n / 2;
  return draw(k, 51, 155, h, c.map((ch, i) => {
    const cy = y0 + st * (i + .5), lie = /[ー〜~\-−–—…=＝()（）]/.test(ch), sm = /[ぁぃぅぇぉっゃゅょァィゥェォッャュョ]/.test(ch) ? h * .11 : 0;
    return [ch, 0, h * .38, `transform="translate(${25.5 + sm} ${cy - sm}) ${lie ? "rotate(90)" : `scale(${sx} 1)`}"`]; }), t, 0, .19, .1);
}

// 書体は、ボードを出すときに初めて読む(ほかの画面では使わない)
const FACE = '700 20px "Zen Kaku Gothic New"';
let fontAsked = false;
function font(){
  if(fontAsked) return; fontAsked = true;
  const l = document.createElement("link"); l.rel = "stylesheet"; l.href = "https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@700&display=swap";
  document.head.appendChild(l);
  return new Promise(r => { l.onload = l.onerror = r; });
}
const calm = () => matchMedia("(prefers-reduced-motion:reduce)").matches;

// ボードを1枚出す。閉じた後に残っていた時計は、そこで止まる(closed)
function open(judges, round){
  if(!document.getElementById("fb-css")){ const s = document.createElement("style"); s.id = "fb-css"; s.textContent = CSS; document.head.appendChild(s); }
  const el = document.createElement("div"), title = "MIグランプリ決勝 " + round; el.id = "fboard";
  el.innerHTML = `${DEFS}<div class="w"><div class="scene"><div class="cam"><div class="cam2"><img class="bg" src="${IMG}seats.png" alt="">
    <div class="ttl">${draw("t", 390, 18, 12, [[title, 195, 13.5]], title, .5, .26, .26)}</div>
    <div class="big"><img class="sky" src="${IMG}sky.webp" alt=""><img class="star" src="${IMG}stars.webp" alt=""><div class="ray"></div><div class="in"></div></div>
    <img class="frame" src="${IMG}frame.png" alt=""><div class="fly"></div>
    ${judges.map((j, i) => `<div class="j" style="--i:${i}"><div class="who"><img src="images/px2/judge_${j.id}.png" alt="${esc(j.name)}"></div><div class="pl">${esc(j.short)}</div></div>`).join("")}</div></div><div class="paper"></div></div>
    <div class="box"><div class="msg" aria-live="polite"></div><div class="cue" hidden>▼タップ</div></div></div>`;
  document.body.appendChild(el);
  const $ = q => el.querySelector(q), scene = $(".scene"), msg = $(".msg"), cue = $(".cue");
  let closed = false, tapped = null;
  el.addEventListener("click", () => { if(tapped){ const f = tapped; tapped = null; cue.hidden = true; f(); } });
  const live = ms => new Promise(r => setTimeout(() => { if(!closed) r(); }, ms));
  const html = raw => scDecoHtml(scDeco(raw, false).cs);   // 人名とコンビ名はオレンジ(CAST 9)
  const b = {
    el, $, scene, sleep: live, js: [...el.querySelectorAll(".j")],
    close(){ closed = true; el.remove(); },
    // 絵と書体がそろうのを少しだけ待つ(遅いときは待ちきらずに始める)
    ready(words){
      const im = [...el.querySelectorAll("img")].map(x => x.decode().catch(() => {}));
      const fo = Promise.resolve(font()).then(() => document.fonts && document.fonts.load(FACE, words + title + "0123456789")).catch(() => {});
      return Promise.race([Promise.all([fo, ...im]), new Promise(r => setTimeout(r, 1500))]).then(() => live(0));
    },
    tap(){ cue.hidden = false; return new Promise(r => { tapped = r; }); },
    say(who, raw){ msg.innerHTML = `<span class="n">${esc(who)}</span><p>${html(raw)}</p>`; },
    mono(raw){ msg.innerHTML = `<p class="mono">${html(raw)}</p>`; },
    fx(t){ msg.innerHTML = `<p class="fx">${esc(t)}</p>`; },
    clear(){ msg.innerHTML = ""; },
    // 司会の台詞(SCRIPTS 審-02)。長いときは「！」の後で改行する
    mc(key, v = {}){
      const t = Object.entries(Object.assign({"コンビ名": duoName()}, v)).reduce((s, [k, x]) => s.split(`{${k}}`).join(k === "コンビ名" || k === "組" || k === "審査員" ? SC_NM_ON + x + SC_NM_OFF : x), SCRIPTS_DATA["審-02"].mc[key]);
      b.say("司会", [...t].length > 20 ? t.replace(/！ /g, "！\n") : t);
    },
    hit(){ scene.classList.remove("hit"); void scene.offsetWidth; scene.classList.add("hit"); },
    cam(i){
      const c = $(".cam"); if(i == null){ c.style.transform = ""; return; }
      const s = 1.6, w = scene.clientWidth, h = scene.clientHeight, u = w / 390, px = (52 + 71.25 * i) * u, cy = 258 * u;
      c.style.transform = `translate(${Math.min(0, Math.max(w - w * s, w / 2 - px * s))}px,${Math.min(0, Math.max(h - h * s, h / 2 - cy * s))}px) scale(${s})`;
    },
  };
  return b;
}
// 札(#modal)のボタンを後ろに置いて、ボードの進行 run(b) を動かす。終わったらボタンを押す=流れの記録に1回分が残る
function board(done, make, run){
  openModal('<button class="modal-btn" id="fb-next">続ける</button>');
  let b = null;
  const next = document.getElementById("fb-next");
  next.addEventListener("click", () => { if(b) b.close(); closeModal(); if(done) done(); });
  if(Flow.replaying()) return;
  b = make();
  run(b).then(() => next.click());
}

function firstRound(fr, done){
  const P = fr.player, J = P.judges;
  board(done, () => open(J, "ファーストラウンド"), async b => {
    b.$(".in").innerHTML = J.map((_, i) => `<div class="slot" style="--i:${i}"><div class="sc" style="visibility:hidden"></div></div>`).join("");
    b.$(".w").insertAdjacentHTML("beforeend", '<ol class="rank"></ol>');
    const slots = [...b.el.querySelectorAll(".slot")], fly = b.$(".fly"), cl = b.scene.classList;
    const don = async h => { fly.innerHTML = h; b.hit();
      if(!calm()) await fly.firstChild.animate([{transform:"scale(2.6)", opacity:0}, {transform:"scale(.94)", opacity:1, offset:.75}, {transform:"scale(1)", opacity:1}], {duration:240, easing:"cubic-bezier(.4,0,.8,.6)"}).finished.catch(() => {}); };
    // 縮みながら、i番目の審査員の頭の上へ
    const toHead = async i => { const e = fly.firstChild, a = e.getBoundingClientRect(), t = slots[i].getBoundingClientRect();
      if(!calm()) await e.animate([{transform:"none"}, {transform:`translate(${t.left + t.width / 2 - a.left - a.width / 2}px,${t.top + t.height / 2 - a.top - a.height / 2}px) scale(${42 / 146})`}], {duration:T.move, easing:"cubic-bezier(.5,0,.2,1)", fill:"forwards"}).finished.catch(() => {}); };
    // 順位表。groups=そこまでに点の出た組。主人公たちの順位を返す
    const rank = groups => { const g = rankGroups(groups);
      b.$(".rank").innerHTML = g.map((x, i) => `<li class="${x.player ? "me" : i < 3 ? "t" : ""}"><em>${i + 1}位</em><span>${esc(x.name)}</span>${x.total}</li>`).join("");
      return g.indexOf(P) + 1; };

    await b.ready(J.map(j => j.short).join("") + P.name);
    b.mc("始まり"); await b.sleep(T.open);
    for(let i = 0; i < J.length; i++){
      if(i) await b.sleep(T.next);
      b.mc(`${i + 1}人目`, {"審査員": J[i].short}); await b.sleep(T.call);
      cl.add("don"); await don(box(J[i].pts)); await b.sleep(T.don);
      cl.remove("hit", "don"); await toHead(i);
      fly.innerHTML = ""; slots[i].innerHTML = box(J[i].pts); slots[i].classList.add("in"); await b.sleep(T.set);
      if(!J[i].line) continue;
      b.js[i].classList.add("sp"); cl.add("talk"); b.cam(i); b.say(J[i].name, J[i].line); await b.sleep(T.next);
      await b.tap();
      b.js[i].classList.remove("sp"); cl.remove("talk"); b.cam(null); b.clear();
    }
    await b.sleep(T.next); b.mc("合計の前"); await b.sleep(T.sumWait);
    fly.className = "fly sum"; await don(box(P.total, true)); b.mc("合計", {"点": P.total}); await b.sleep(T.sum);
    b.mc("順位の前"); await b.sleep(T.rankWait);
    if(fr.year === 2){   // 2番手。今のところの順位 → モノローグ → 全組が終わった後の順位
      b.mc("2年目の途中", {"順位": rank([fr.retro, P])}); await b.sleep(T.mid);
      b.mono(`（平成レトロは${fr.retro.total}点…届かなかった…）`); await b.sleep(T.cue); await b.tap();   // ユーザー指定の文言(SCORING §7.6)
    }
    const r = rank(fr.order); b.mc(r <= 3 ? "3位以内" : "4位以下", {"順位": r}); await b.sleep(T.cue);
    await b.tap();
  });
}

function vote(vr, done){
  const V = vr.votes, NAME = {player: duoName(), retro: "平成レトロ"};
  board(done, () => open(V, "最終決戦"), async b => {
    b.$(".in").innerHTML = `<div class="cards">${V.map(v => `<div class="card"><div class="in2"><div class="bk">${tate(v.short, "k", 33)}</div><div class="fr">${tate(NAME[v.to], v.to[0], 30)}</div></div></div>`).join("")}</div>`;
    const cards = [...b.el.querySelectorAll(".card")], cl = b.scene.classList, n = {player: 0, retro: 0};
    let win = null, said = "";
    await b.ready(V.map(v => v.short).join("") + NAME.player + NAME.retro);
    b.mc("最終決戦の始まり"); await b.sleep(T.open);
    b.mc("優勝の前"); await b.sleep(T.winWait);
    for(let i = 0; i < V.length; i++){
      const c = cards[i], lead = n.player === 2 && n.retro === 2 ? "both" : n.player === 2 ? "player" : n.retro === 2 ? "retro" : null;
      if(!win && lead){   // 決まるかもしれない札。台詞は、そのとき開いている票の数で選ぶ(SCRIPTS 審-02)
        b.js.forEach(x => x.classList.remove("cur")); b.js[i].classList.add("cur"); cl.add("hush"); c.classList.add("wait");
        if(said !== lead){ said = lead; if(lead === "both") b.mc("2票ずつ"); else b.mc("あと1票", {"組": NAME[lead]}); }
        await b.sleep(T.key); c.classList.remove("wait"); cl.remove("hush");
      }
      c.classList.add("op"); await b.sleep(T.flip);
      if(++n[V[i].to] === 3){
        win = V[i].to; b.hit();
        b.$(".paper").innerHTML = Array.from({length: 44}, (_, k) => `<i style="left:${(k * 37) % 100}%;background:${["#ffd84a", "#ff5252", "#fff6dc", "#5fb4ff"][k % 4]};animation-duration:${2.2 + (k * 7 % 16) / 10}s;animation-delay:-${(k * 13 % 30) / 10}s"></i>`).join("");
        b.mc(win === "player" ? "優勝" : "平成レトロの優勝");
      }
      await b.sleep(win ? T.gapAfter : T.gap);
    }
    if(win === "player"){ await b.sleep(T.cheer); b.fx("（ワァァァ…！！）"); }
    await b.sleep(T.cue); await b.tap();
  });
}
return {firstRound, vote, font};
})();
const showFirstRound = FinalBoard.firstRound, showFinalVote = FinalBoard.vote;
