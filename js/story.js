/* =========================================================================
   パワフル漫才 ─ メインシナリオの固定発生・分岐(2026-12-08 実機テスト版)
   正本: 01_SUCCESS §5.1.1(3年間のカレンダー)・§6.5 / 04_STORY §9.2〜9.7 /
         SCRIPTS.md S-01〜S-19 / EVENTS.md TV-1〜3B・小-01〜04 /
         PARAMS §11(2026-12-08 ユーザー承認のテスト用の仮の値)
   success-play.html のグローバル(S, FLAGS, SCRIPTS_DATA, playScenario, advanceTurn,
   beginHonbanWait, openEnding, openModal, ...)を実行時に使う。読み込み順は success-play の本体より前でよい
   (関数は呼ばれた時点で解決される)。
   ========================================================================= */

// PARAMS §11 テスト用の仮の値(2026-12-08 ユーザー承認)。テスト後に見直す
const STORY_VALUES = {
  tvPop: 35,       // テレビ初出演(TV-1)の発生: 人気35以上
  tvGap: 4,        // TV-2 は TV-1 の4週後
  s08Margin: 12,   // S-08好敵手: 突破ライン+12以上
  gpWin: 70,       // 演芸GP(S-10): 出来70以上で優勝
  final1: 80,      // 3年目決勝: 最終決戦進出=出来80以上
  final2: 85,      // 3年目決勝: 優勝=最終決戦の出来85以上
};

function storyState(){
  if(!S.story) S.story = {};
  if(!S.story.m1Reach) S.story.m1Reach = {};
  return S.story;
}
function storyOnce(id){ return !(FLAGS.seen && FLAGS.seen[id]); }

// 台本を順に再生する。データの読込が終わっていなければ待つ。再生中は操作を止める
function playStory(ids, done){
  const list = (Array.isArray(ids) ? ids : [ids]).filter(Boolean);
  S.busy = true; render();
  const next = () => {
    if(!list.length){ S.busy = false; saveGame(); render(); if(done) done(); return; }
    if(!SCRIPTS_DATA){ setTimeout(next, 120); return; }
    const id = list.shift();
    if(!SCRIPTS_DATA[id]){ console.warn("[story] 台本が見つからない:", id); next(); return; }
    FLAGS.seen[id] = 1; saveFlags();
    playScenario(id, next);
  };
  next();
}

// 矢田が出る台本か(解散危機の沈黙中は矢田のランダムイベントを止める。04 §9.3.3)
function scriptHasPartner(id){
  const sc = SCRIPTS_DATA && SCRIPTS_DATA[id];
  if(!sc || !sc.steps) return false;
  return sc.steps.some(st => st.chara === "partner" || st.say === "矢田");
}

// 解散危機の分岐(04 §9.3.4): 口論直前(第13週)の信頼度で判定。最低(30未満)は50%で最低ルート、残りは低ルート
function crisisRoute(tr){
  if(tr < 30) return Math.random() < 0.5 ? "min" : "low";
  if(tr < 70) return "low";
  if(tr < 90) return "mid";
  if(tr < 100) return "high";
  return "max";
}

/* ---- 週の始まりに起きる固定シナリオ。再生したら true ---- */
function storyOnTurnStart(t){
  const y = yearOf(t), w = weekInYear(t), s = storyState();
  let ids = null, after = null;
  if(y === 1 && w === 38 && storyOnce("S-19")) ids = ["S-19"];                       // 美咲からの電話
  else if(w === 52 && !m1ParticipationAt(t)){                                          // 決勝の日に出場していない
    if(y === 1 && storyOnce("S-05")) ids = ["S-05"];
    else if(y === 2 && storyOnce("S-06A")) ids = ["S-06A", "S-06C"];
    else if(y === 3 && storyOnce("S-16-D")){ ids = ["S-16-D"]; after = () => openEnding(undefined, false); }
  }
  else if(y === 3 && w === 13 && storyOnce("S-12")){                                   // 解散危機: 口論
    s.crisisTrust = S.trust; ids = ["S-12"]; after = () => { s.silence = true; };
  }
  else if(y === 3 && w === 16 && storyOnce("S-14")){                                   // 解散危機: 和解
    s.silence = false;
    const route = crisisRoute(typeof s.crisisTrust === "number" ? s.crisisTrust : S.trust);
    s.route = route;
    ids = ["S-14", {min:"S-14-min", low:"S-14-low", mid:"S-14-mid", high:"S-14-high", max:"S-14-high"}[route]];
    if(route === "min") after = () => openEnding(undefined, false, {bad:true});
    else ids.push(route === "max" ? "S-15-max" : "S-15");
  }
  else if(s.tvStage === 1 && t >= (s.tv1Turn || 0) + STORY_VALUES.tvGap && !honbanAt(t) && w !== 53 && storyOnce("TV-2")){
    ids = ["TV-2"]; after = () => { s.tvStage = 2; s.tv2Turn = t; };                  // テレビ初出演チェーン2話目
  }
  if(!ids) return false;
  playStory(ids, () => { if(after) after(); saveGame(); render(); });
  return true;
}

/* ---- 劇場出番の結果の後に起きる固定シナリオ。再生したら true(終わったら done) ---- */
function storyAfterTheater(done){
  const t = S.turn, y = yearOf(t), w = weekInYear(t), s = storyState();
  let ids = null, after = null;
  if(y === 1 && w === 8 && storyOnce("S-09")){ ids = ["S-09"]; after = () => { s.netaUnlocked = true; s.oguraJoined = true; }; }
  else if(y === 1 && w === 24 && storyOnce("S-01")) ids = ["S-01"];
  else if(y === 1 && w === 32 && storyOnce("S-02")) ids = ["S-02"];
  else if(y === 2 && w === 11 && storyOnce("S-03")) ids = ["S-03"];
  else if(y === 2 && w === 19 && storyOnce("S-04")) ids = ["S-04"];
  else if(y === 3 && w === 6 && storyOnce("S-07")){                                   // 優勝祝い: 2年目のM-1結果で分岐
    const r = s.m1Reach[2] || 0;
    ids = ["S-07"]; if(r >= 5) ids.push("S-07-3"); else if(r >= 3) ids.push("S-07-2");
  }
  else if(y === 3 && w === 14 && storyOnce("S-13-post")) ids = ["S-13-post"];
  else if(!s.tvStage && S.pop >= STORY_VALUES.tvPop){
    ids = ["TV-1"]; after = () => { s.tvStage = 1; s.tv1Turn = t; };
  }
  // テレビ初出演チェーン3話目は「TV-2の後の、次の劇場出番の後」(EVENTS TV-3A/3B)。
  // 同じ出番に固定シナリオがあっても先送りせず、その後に続けて再生する
  if(s.tvStage === 2 && t > (s.tv2Turn || 0) && s.tvChoice){
    const a0 = after;
    ids = (ids || []).concat([s.tvChoice === "A" ? "TV-3A" : "TV-3B"]);
    after = () => { if(a0) a0(); s.tvStage = 3; };
  }
  if(!ids) return false;
  playStory(ids, () => { if(after) after(); saveGame(); if(done) done(); });
  return true;
}

/* ---- 舞台に上がる直前(タップ後)。必要なら台本を挟んでから go(extra) ---- */
function storyBeforeStage(hb, go){
  const t = S.turn, y = yearOf(t), w = weekInYear(t), s = storyState();
  const ex = Object.assign({}, hb.extra || {});
  if(hb.kind === "theater" && y === 3 && w === 14){                                   // 沈黙中の出番(特殊採点)
    playStory(["S-13-pre"], () => go(Object.assign(ex, {freezeTemp:true}))); return;
  }
  if(hb.kind === "gp"){ playStory(["S-10"], () => go(ex)); return; }                   // 演芸グランプリ
  if(hb.kind === "award" && ex.round && ex.round.idx === M1_ROUNDS.length - 1 && y === 3 && !ex.stage){
    const a = {low:"S-16-A-low", mid:"S-16-A-mid", high:"S-16-A-mid", max:"S-16-A-max"}[s.route] || "S-16-A-mid";
    playStory([a], () => go(Object.assign(ex, {stage:"final1"}))); return;             // 3年目決勝・楽屋
  }
  go(ex);
}

/* ---- M-1の予選突破の後(モーダルを閉じた後)。好敵手S-08 ---- */
function storyAfterAward(r, year, pass, gap, done){
  const s = storyState();
  if(year === 3 && pass && (r.idx === 2 || r.idx === 3) && s.route === "max" && !s.s08Seen && gap >= STORY_VALUES.s08Margin){
    playStory(["S-08"], () => { s.s08Seen = true; if(done) done(); });
    return true;
  }
  return false;
}

// 指定形式の打線が組まれているか(決勝の最終決戦=1本目と別形式。01 §6.1)
function lineupReady(fmt){
  try{ const o = JSON.parse(localStorage.getItem("pm_lineup") || "null");
    return !!(o && o.v === 2 && o[fmt] && o[fmt].parts && o[fmt].parts.length); }catch(e){ return false; }
}

/* ---- 決勝の結果(1・2年目は優勝できない / 3年目は2本立て) ---- */
function storyFinalResult(res, r, year, score){
  const s = storyState();
  S.m1Alive = 0; S.busy = true; render();
  if(year < 3){                                                                         // 01 §6.5(2026-12-07確定)
    s.pendingHb = null;
    playStory(year === 2 ? ["S-06B", "S-06C"] : [], () => { advanceTurn(); });
    return;
  }
  const stage = res.stage || "final1";
  if(stage === "final1"){
    if(score >= STORY_VALUES.final1){
      const other = (res.style === "konto") ? "shab" : "konto";
      playStory([s.s08Seen ? "S-16-B-rival" : "S-16-B"], () => {
        if(lineupReady(other)){
          const hb = {kind:"award", extra:{round:r, stage:"final2", forceStyle:other}};
          s.pendingHb = hb; S.honbanPending = true; saveGame(); beginHonbanWait(hb);
        } else {
          S.busy = true; render();
          openModal(`<div class="m-emoji">😣</div><h2>最終決戦</h2>
            <div class="m-detail">${other === "konto" ? "コント" : "しゃべくり"}の打線がないため、最終決戦は戦えなかった。<br>(決勝は2本目が1本目と別の形式)</div>
            <button class="modal-btn" id="fin-ok">続ける</button>`);
          document.getElementById("fin-ok").addEventListener("click", () => {
            closeModal(); playStory(["S-16-C-lose"], () => openEnding(score, false)); });
        }
      });
    } else {
      playStory(["S-16-B'"], () => openEnding(score, false));
    }
    return;
  }
  s.pendingHb = null;
  const won = score >= STORY_VALUES.final2;
  playStory([won ? "S-16-C-win" : "S-16-C-lose"], () => openEnding(score, won));
}

/* ---- 演芸グランプリ(S-10)の結果 ---- */
function storyGpResult(res){
  const d = honbanPerf(res);
  const win = d >= STORY_VALUES.gpWin;
  playStory([win ? "S-10-win" : "S-10-lose", "S-10-end"], () => { advanceTurn(true); });
}

/* ---- 12/25(第53ターン): 「遊ぶ」で美咲とのデート ---- */
function storyDate(){
  const y = yearOf(S.turn);
  if(y >= 3){ openEnding(undefined, false); return; }   // 3年目は決勝の後にエンディング(12/25の脚本は未作成)
  playStory([y === 1 ? "S-17" : "S-18"], () => { advanceTurn(true); });
}

/* =========================================================================
   テスト用ジャンプ(実機テスト版のみ)。画面右下の🧪から開く。
   遠い週のイベントをすぐ確かめるため、週と状態を直接書き換える
   ========================================================================= */
const STORY_JUMPS = [
  {label:"1年目 第8週(初出番→小倉 S-09)", y:1, w:8},
  {label:"1年目 第24週(旧友 S-01)", y:1, w:24},
  {label:"1年目 第38週(美咲の電話 S-19)", y:1, w:38},
  {label:"1年目 第49週(準決勝=負けイベント)", y:1, w:49, prep:s=>{ S.m1Alive = 1; s.m1Reach[1] = 4; }},
  {label:"1年目 第52週(決勝観戦 S-05)→12/25(S-17)", y:1, w:52},
  {label:"2年目 第27週(演芸GP S-10)", y:2, w:27},
  {label:"2年目 第52週 決勝に出場(S-06B)", y:2, w:52, prep:s=>{ S.m1Alive = 2; s.m1Reach[2] = 5; }},
  {label:"2年目 第52週 決勝に届かず(S-06A)→12/25(S-18)", y:2, w:52, prep:s=>{ S.m1Alive = 0; s.m1Reach[2] = 2; }},
  {label:"3年目 第6週(優勝祝い S-07)", y:3, w:6, reach:true},
  {label:"3年目 第13週(解散危機 S-12〜S-15)", y:3, w:13, trust:true},
  {label:"3年目 第45週(3回戦=好敵手S-08の確認)", y:3, w:45, prep:s=>{ S.m1Alive = 3; s.m1Reach[3] = 2; s.route = "max"; }},
  {label:"3年目 第52週(決勝 S-16)", y:3, w:52, route:true, prep:s=>{ S.m1Alive = 3; s.m1Reach[3] = 5; }},
  {label:"3年目 第52週 決勝に届かず(S-16-D)", y:3, w:52, prep:s=>{ S.m1Alive = 0; }},
];
const STORY_IDS_ALL = () => Object.keys(SCRIPTS_DATA || {}).filter(k => /^(S-|TV-)/.test(k) && k !== "S-00" && k !== "S-11");

function storyDebugOpen(){
  const s = storyState();
  openModal(`<h2>🧪 テスト用ジャンプ</h2>
    <p style="font-size:12px;color:#8a93c0;margin:0 0 6px">実機テスト版だけの機能です。選んだ週の始まりに移動します。</p>
    <div style="display:flex;flex-direction:column;gap:6px;max-height:46vh;overflow:auto">
      ${STORY_JUMPS.map((j,i)=>`<button class="modal-btn" style="margin:0;font-size:13px" data-j="${i}">${j.label}</button>`).join("")}
    </div>
    <div class="m-detail" style="text-align:left;font-size:12px;margin-top:8px">
      2年目のM-1結果(優勝祝いの分岐) <select id="dbg-reach"><option value="2">3回戦以下で敗退</option><option value="4">準々・準決で敗退</option><option value="5">決勝進出</option></select><br>
      解散危機の直前の信頼度 <input id="dbg-trust" type="number" value="${Math.round(S.trust)}" style="width:56px"><br>
      決勝のルート <select id="dbg-route"><option value="low">低</option><option value="mid" selected>中</option><option value="high">高</option><option value="max">最高</option></select>
      好敵手を見た <input id="dbg-s08" type="checkbox"><br>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-boost">能力+20・人気+20・体力全快・発想力+100</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-konto">コント解禁+コント打線を自動で組む</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-tv">人気を35にする(次の劇場出番でテレビ初出演)</button>
    </div>
    <button class="modal-btn" id="dbg-close">閉じる</button>`);
  document.querySelectorAll("[data-j]").forEach(b => b.addEventListener("click", () => {
    const j = STORY_JUMPS[+b.dataset.j];
    STORY_IDS_ALL().forEach(id => { delete FLAGS.seen[id]; }); saveFlags();
    s.pendingHb = null; S.honbanPending = false;
    if(j.reach) s.m1Reach[2] = +document.getElementById("dbg-reach").value;
    if(j.trust) S.trust = Math.max(0, Math.min(100, +document.getElementById("dbg-trust").value || 0));
    if(j.route) s.route = document.getElementById("dbg-route").value;
    if(j.w > 13 && j.y === 3 && !s.route) s.route = "mid";
    s.s08Seen = !!document.getElementById("dbg-s08").checked;
    if(j.y >= 1 && (j.w > 8 || j.y > 1)){ s.netaUnlocked = true; s.oguraJoined = true; }
    if(j.y >= 2) S.kontoUnlocked = true;
    s.silence = false;
    if(j.prep) j.prep(s);
    closeModal(); S.busy = false;
    const t = (j.y - 1) * 53 + j.w;
    S.turn = t - 1; goToTurn(t, true);
  }));
  document.getElementById("dbg-boost").addEventListener("click", () => {
    ABILS.forEach(a => { S.abil[a] = Math.min(100, S.abil[a] + 20); });
    S.pop = Math.min(100, S.pop + 20); S.hp = S.hpMax; S.idea += 100; saveGame(); render();
    floatPop("ブースト!", "#ff9a3c");
  });
  document.getElementById("dbg-konto").addEventListener("click", () => { storyDebugKonto(); floatPop("コント打線OK", "#ff9a3c"); });
  document.getElementById("dbg-tv").addEventListener("click", () => { S.pop = Math.max(S.pop, 35); saveGame(); render(); floatPop("人気35", "#ff9a3c"); });
  document.getElementById("dbg-close").addEventListener("click", () => { closeModal(); });
}
function storyDebugKonto(){
  if(!S.kontoUnlocked) grantKontoUnlock();
  try{
    const o = JSON.parse(localStorage.getItem("pm_lineup") || "null") || {v:2, shab:{slots:{},parts:[]}, konto:{slots:{},parts:[]}};
    const sh = (o.shab && o.shab.parts) || [];
    const tsukami = sh.find(p => p.kind === "ツカミ") || {kind:"ツカミ", tag:"自己紹介", pow:1};
    const ochi = sh.find(p => p.kind === "オチ") || {kind:"オチ", tag:"回収", pow:2};
    const k = STARTER_KONTO_PARTS;
    const parts = [tsukami, k[0], k[2], k[5], k[3], k[1], k[4], k[6], ochi].map(partCopy);
    const slots = {}; parts.forEach((p, i) => { slots[i + 1] = p; });
    o.v = 2; o.konto = {slots, parts};
    localStorage.setItem("pm_lineup", JSON.stringify(o));
  }catch(e){}
  saveGame(); render();
}
(function(){
  const b = document.createElement("button");
  b.id = "dbg-fab"; b.textContent = "🧪"; b.title = "テスト用ジャンプ";
  b.style.cssText = "position:fixed;right:calc(8px + env(safe-area-inset-right,0px));bottom:calc(8px + env(safe-area-inset-bottom,0px));z-index:35;width:40px;height:40px;border-radius:50%;border:2px solid #16234f;background:#fff;font-size:20px;box-shadow:0 3px 0 #16234f;opacity:.85";
  b.addEventListener("click", () => { if(typeof S === "undefined" || !S || S.busy || (typeof _scHandle !== "undefined" && _scHandle)) return; storyDebugOpen(); });
  const add = () => document.body.appendChild(b);
  if(document.body) add(); else document.addEventListener("DOMContentLoaded", add);
})();
