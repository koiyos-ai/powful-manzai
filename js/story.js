/* =========================================================================
   漫才の頂き ─ メインシナリオの固定発生・分岐
   正本: 01_SUCCESS §5.1.1(3年間のカレンダー)・§6.5 / 04_STORY §2 /
         SCRIPTS.md(S-xx・チ-xx・ス-xx)/ events/chain.md(TV-1〜3B)/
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
  roadAbil: 300,   // 3年目12/25(S-29 C): 準決勝まで進み、5能力の合計がこれを超えていれば「続ける/帰る」を選べる。300以下は引退(2026-12-26ユーザー決定・04 §2.10)
  endWin: 85, endLose: 90, endPop: 90,   // 主人公の「その後」の分岐: 優勝=能力85以上 / 優勝できず=能力90以上 / 二刀流だけ人気90以上も(同日決定・04 §3.4)
};
// 敗者復活戦は視聴者投票(演出)。投票点 = 出来 + min(上積みの上限, (人気 − 基準) × 係数) が準決勝の突破ライン以上で勝ち上がり
// (2026-12-16ユーザー決定・01 §6.5)。人気が低いと圧倒的な出来でないと通らない / 人気が高くても救済はギリギリの組まで
const REVIVAL_VOTE = {base: 50, k: 0.5, up: 5};
const REVIVAL_TEMP = 10;   // 敗者復活から上がった決勝ファーストラウンドの開始温度+ゲージ1つ分(2026-12-16ユーザー決定・01 §6.5)

function storyState(){
  if(!S.story) S.story = {};
  if(!S.story.m1Reach) S.story.m1Reach = {};
  return S.story;
}
function storyOnce(id){ return !(FLAGS.seen && FLAGS.seen[id]); }

// 審査員に教わるチェーンの発生条件(03 §3.6・2026-12-24ユーザー決定): 2年目のMIグランプリで決勝に進み、その審査員5人の中に本人がいた3年目。
// 起こすのはランダムイベントの抽選(events.json の cond "judged")。記録は S.story にあるので周回では持ち越さない
function judgedBy(id){
  const s = storyState();
  return yearOf(S.turn) === 3 && (s.m1Reach[2] || 0) >= M1_ROUNDS.length - 1 && ((s.judges || {})[2] || []).includes(id);
}

// 台本を順に再生する。データの読込が終わっていなければ待つ。再生中は操作を止める
function playStory(ids, done){
  const list = (Array.isArray(ids) ? ids : [ids]).filter(Boolean);
  let first = true;
  S.busy = true; render();
  const next = () => {
    if(!list.length){ S.busy = false; saveGame(); render(); if(done) done(); return; }
    if(!SCRIPTS_DATA){ setTimeout(next, 120); return; }
    let id = list.shift();
    if(typeof id === "function") id = id();                                             // 前の台本で選んだ道で次を決めるとき(S-29)。無ければ飛ばす
    if(!id){ next(); return; }
    if(!SCRIPTS_DATA[id]){ console.warn("[story] 台本が見つからない:", id); next(); return; }
    FLAGS.seen[id] = 1; saveFlags();
    playScenario(id, next, first ? undefined : {carry: true});   // 2本目からは前の台本の場面の続き(場所と立ち絵を引き継ぐ)
    first = false;
  };
  next();
}

// 矢田が出る台本か(解散危機の沈黙中は矢田のランダムイベントを止める。04 §2.6)
function scriptHasPartner(id){
  const sc = SCRIPTS_DATA && SCRIPTS_DATA[id];
  if(!sc || !sc.steps) return false;
  return sc.steps.some(st => st.chara === "partner" || st.say === "矢田");
}

// 解散危機の分岐(04 §2.7): 口論直前(第13週)の信頼度で判定。最低(30未満)は50%で最低ルート、残りは低ルート
function crisisRoute(tr){
  if(tr < 30) return Math.random() < 0.5 ? "min" : "low";
  if(tr < 70) return "low";
  if(tr < 90) return "mid";
  if(tr < 100) return "high";
  return "max";
}

/* ---- チュートリアルイベント(01 §5.1.2・SCRIPTS チ-01〜07・2026-12-14ユーザー確定) ----
   1年目第1〜7週の初めに固定で起きる。例外処理=週の開始 → イベント発生 → コマンド選択 → 効果表示。
   その週は、週を使うコマンドのうち cmds だけが押せる(週を使わない操作はいつでも押せる)。
   第1〜8週は、コマンドの後のイベント(結びつくイベント・ランダムイベント)が起きない。
   新橋(登場はチ-02・第2週)と小倉(登場はS-09・第8週の出番の後)が出るイベントは第9週以降にしか起きないので、
   「登場の後だけ」の条件は付けていない(2026-12-21ユーザー決定)。
   msg はイベントの後に基本画面に残す促し(台本の最後のシステム表示と同じ文言) */
const TUTORIAL = {
  1: {id: "チ-01", cmds: ["awase"],          msg: "今週は「ネタ合わせ」を選ぼう。"},
  2: {id: "チ-02", cmds: ["input"],          msg: "今週は「インプット」を選ぼう。"},
  3: {id: "チ-03", cmds: ["awase", "input"], msg: "「腕を磨く」で能力を上げてみよう。"},
  4: {id: "チ-04", cmds: ["awase", "input"], msg: "「ネタ構成」でネタを組んでみよう。"},
  5: {id: "チ-05", cmds: ["asobi"],          msg: "今週は「遊び」を選ぼう。"},
  6: {id: "チ-06", cmds: ["baito"],          msg: "今週は「バイト」を選ぼう。"},
  7: {id: "チ-07", cmds: ["rest"],           msg: "今週は「休む」を選ぼう。"},
};
const TUTORIAL_QUIET_WEEKS = 8;                                    // 第1〜8週はランダムイベントなし
const WEEK_CMDS = {awase: 1, input: 1, baito: 1, asobi: 1, rest: 1}; // 週を使うコマンド
function tutorialAt(t){ return yearOf(t) === 1 ? (TUTORIAL[weekInYear(t)] || null) : null; }
function tutorialQuiet(t){ return yearOf(t) === 1 && weekInYear(t) <= TUTORIAL_QUIET_WEEKS; }
function tutorialDue(t){ const tu = tutorialAt(t); return !!(tu && storyOnce(tu.id)); }
// このコマンドはチュートリアルで押せないか。押せるコマンドが体力・資金で全部押せないときは「休む」を開ける(詰み防止)
function tutorialCmdLocked(cmd, t){
  const tu = tutorialAt(t);
  if(!tu || !WEEK_CMDS[cmd]) return false;
  if(tu.cmds.includes(cmd)) return false;
  const usable = c => S.hp >= (CMD_HP_NEED[c] || 0) && !(brokeLocked() && BROKE_LOCK[c]);
  return !(cmd === "rest" && !tu.cmds.some(usable));
}
function tutorialOnTurnStart(t, next){
  if(!tutorialDue(t)) return false;
  const tu = tutorialAt(t);
  playStory([tu.id], () => { setMsg(tu.msg); saveGame(); render(); if(next) next(); });
  return true;
}

/* ---- ミニゲームに行って戻る(EVENTS §4・PARAMS §15) ----
   大喜利ライブ(ogiri-play.html・2026-12-23ユーザー決定): 台本(id) → ミニゲーム → 成功なら id-win、失敗なら id-lose の台本 → 元の週の流れ。
   ひな壇ガヤ(gaya-play.html・2026-12-24ユーザー決定): 台本 → (練習 → id-ren の台本)を何度でも → 収録 → ウケた回数で3つの台本 → 元の週の流れ。
   行きは pm_mini、帰りは pm_mini_result(ARCHITECTURE §2 の往復と同じ形)。待っているあいだは S.story.mini に持つ。
   ba=場面 lv=難しさ(値はミニゲーム側の LV) */
const MINI = {
  "S-28": {page: "ogiri-play.html", ba: "kansai", lv: "normal"},    // 固定イベント「ダイナミック関西」
  "日-47": {page: "ogiri-play.html", ba: "kissa", lv: "easy"},      // ランダムイベント「小倉と大喜利」
  "12": {page: "gaya-play.html"},                                   // ランダムイベント「島本さんの番組」。ba は直前の「はい・いいえ」で決まる(ren=練習 / hon=収録)
};
// この台本の後にミニゲームが続くか(12-2=2回目から / 12-ren=練習のあと)
function miniBefore(id){ return !!MINI[id.replace(/^12-(2|ren)$/, "12")]; }
// 起こすイベントの台本(12 は、2回目から遊び方の説明を省いた台本。1回目に「はい・いいえ」を選ぶと S.story.gayaRen が残る)
function eventScriptId(ev){ return ev.id === "12" && storyState().gayaRen !== undefined ? "12-2" : ev.script; }
// S.story.mini = {id, after, turn, req}。ミニゲームの途中で閉じても、開き直すとそのままミニゲームに出る(前後の台本は js/flow.js の仕組みで再開)
//   after: 戻ってからの続き。"start"=週の始まりの残り / "week"=コマンドの後(出番か週送り) / "none"=何もしない(テスト用の再生)
//   req: ミニゲームに渡す場面と難しさ
function miniGo(id, after, req){
  const {page, ...def} = MINI[id], s = storyState(), resume = !!req;
  if(!req) req = def.ba ? def : {ba: s.gayaRen ? "ren" : "hon"};
  s.mini = {id, after, turn: S.turn, req};
  S.busy = true; Flow.end(); saveGame(); document.body.classList.add("trip");
  try{ localStorage.removeItem("pm_mini_result"); localStorage.setItem("pm_mini", JSON.stringify(Object.assign({id}, req))); }catch(e){}
  if(resume) location.replace(page); else location.href = page;
}
function miniResult(){
  const g = S && S.story && S.story.mini;
  let r = null; try{ r = JSON.parse(localStorage.getItem("pm_mini_result") || "null"); }catch(e){}
  return g && r && r.id === g.id ? r : null;
}
// 起動してすぐ(画面を描く前): ミニゲームの途中で閉じていたら、そのままミニゲームへ。移るなら true
function miniBoot(){
  const s = S.story;
  if(s && s.ogiri){ const {id, after, turn} = s.ogiri, {page, ...req} = MINI[id]; s.mini = {id, after, turn, req}; delete s.ogiri; }   // 2026-12-24 より前の名前で保存されたもの
  const g = s && s.mini;
  if(!g || miniResult()) return false;
  miniGo(g.id, g.after, g.req); return true;
}
// ミニゲームから戻った: 結果の台本 → 元の週の流れ(練習なら、もう一度 はい・いいえ)
function miniEnd(){
  const s = storyState(), g = s.mini, r = miniResult();
  if(!g || !r){ miniClear(); Flow.end(); return; }
  S.busy = true; s.mini = null; miniClear(); render();
  if(g.req.ba === "ren"){ playScenario("12-ren", () => miniGo(g.id, g.after), {noGate: true}); return; }
  const fixed = /^S-/.test(g.id);
  playScenario(g.id === "12" ? composeGaya(r.uke) : g.id + (r.ok ? "-win" : "-lose"), () => {
    S.busy = false;
    if(!fixed) evResultMsg(false, _scLastSkipped);                                 // ランダムイベントは、変わった数値を基本画面にも出す
    render();
    if(g.after === "week") afterCommand(); else if(g.after === "start") weekStartRest(g.turn); else Flow.end();
  }, {noGate: true});
}
function miniClear(){ try{ localStorage.removeItem("pm_mini"); localStorage.removeItem("pm_mini_result"); }catch(e){} }
// ひな壇ガヤの報酬(PARAMS §15・2026-12-24ユーザー決定): 10回のうちウケた回数 k で決まる
function gayaReward(k){
  const e = {hp: Math.min(0, -30 + 5*k), idea: 3*k, "abil.トーク": Math.floor(3*k/10), pop: Math.floor(2*k/10)};
  Object.keys(e).forEach(x => { if(!e[x]) delete e[x]; });
  return e;
}
// ウケた回数に合う台本の、システム表示の前に報酬を入れ、文の後ろに変わったものだけを添える
function composeGaya(k){
  const src = SCRIPTS_DATA[k >= 6 ? "12-win" : k >= 1 ? "12-mid" : "12-lose"], steps = src.steps.slice(), e = gayaReward(k);
  const i = steps.findIndex(x => x.say === ""), t = [["pop", "人気"], ["abil.トーク", "トーク"], ["idea", "発想力"], ["hp", "体力"]].filter(x => e[x[0]]).map(x => x[1] + (e[x[0]] > 0 ? "アップ" : "ダウン"));
  steps.splice(i, 1, {eff: e}, Object.assign({}, steps[i], {text: steps[i].text + "（" + t.join("・") + "）"}));
  SCRIPTS_DATA["12-run"] = {title: src.title, steps};
  return "12-run";
}

/* ---- 週の始まりに起きる固定シナリオ。再生したら true(続けてよいときは終わった後に next) ---- */
function storyOnTurnStart(t, next){
  if(tutorialOnTurnStart(t, next)) return true;
  const y = yearOf(t), w = weekInYear(t), s = storyState();
  let ids = null, after = null, end = false;
  if(y === 1 && w === 38 && storyOnce("S-19")) ids = ["S-19"];                       // 美咲からの電話
  else if(y === 2 && w === 23 && storyOnce("S-10-offer")) ids = ["S-10-offer"];       // 演芸GPの打診(本番の1か月前・2026-12-16)
  else if((y === 2 || y === 3) && w === 51 && storyOnce("S-23-" + y) && (finalistAt(y) || revivalPending(y))){
    ids = [composeS23(y)]; FLAGS.seen["S-23-" + y] = 1;                                // 審査員発表(決勝の1週間前・SCRIPTS S-23)
  }
  else if(w === 52 && !m1ParticipationAt(t) && !revivalAt(t)){                         // 決勝の日に出場していない(敗者復活に出る年は敗者復活の後)
    if(y === 1 && storyOnce("S-05")) ids = ["S-05"];
    else if(y === 2 && storyOnce("S-06A")) ids = ["S-06A", "S-06C"];
    else if(y === 3 && storyOnce("S-16-D")){ ids = ["S-16-D"]; after = () => toLastDate("out"); end = true; }
  }
  else if(y === 3 && w === 13 && storyOnce("S-12")){                                   // 解散危機: 口論
    s.crisisTrust = S.trust; ids = ["S-12"]; after = () => { s.silence = true; };
  }
  else if(y === 3 && w === 16 && storyOnce("S-14")){                                   // 解散危機: 和解
    s.silence = false;
    const route = crisisRoute(typeof s.crisisTrust === "number" ? s.crisisTrust : S.trust);
    s.route = route;
    ids = ["S-14", {min:"S-14-min", low:"S-14-low", mid:"S-14-mid", high:"S-14-high", max:"S-14-high"}[route]];
    if(route === "min"){ after = () => playEndings(false, {bad:true}); end = true; }
    else ids.push(route === "max" ? "S-15-max" : "S-15");
  }
  else if(y === 3 && w === 26 && storyOnce("S-28")){                                   // ダイナミック関西(大喜利のミニゲーム・2026-12-23)
    s.fixedTurn = t; playStory(["S-28"], () => miniGo("S-28", "start")); return true;
  }
  else if(y === 3 && w >= M1_ROUNDS[0].week && S.money < 0 && !s.debtOk && storyOnce("S-22")){
    ids = ["S-22"];                                                                    // 新橋のツケ: 以後は金欠でもコマンド制限なし(01 §5.3.1・2026-12-15)
  }
  else if(s.tvStage === 1 && t >= (s.tv1Turn || 0) + STORY_VALUES.tvGap && !honbanAt(t) && w !== 53 && storyOnce("TV-2")){
    ids = ["TV-2"]; after = () => { s.tvStage = 2; s.tv2Turn = t; };                  // テレビ初出演チェーン2話目
  }
  if(!ids) return false;
  s.fixedTurn = t;                                                                     // この週はランダムイベントもコマンドに結びつくイベントも起こさない(storyFixedWeek)
  playStory(ids, () => { if(after) after(); saveGame(); render(); if(!end && next) next(); });
  return true;
}

/* ---- 劇場出番の結果の後に起きる固定シナリオの予定(副作用なし)。無ければ null ---- */
function storyTheaterPlan(t){
  const y = yearOf(t), w = weekInYear(t), s = storyState();
  let ids = null, after = null;
  if(y === 1 && w === 8 && storyOnce("S-09")){ ids = ["S-09"]; after = () => { s.netaUnlocked = true; }; }
  else if(y === 1 && w === 24 && storyOnce("S-01")) ids = ["S-01"];
  else if(y === 1 && w === 32 && storyOnce("S-02")) ids = ["S-02"];
  else if(y === 2 && w === 11 && storyOnce("S-03")) ids = ["S-03"];
  else if(y === 2 && w === 19 && storyOnce("S-04")) ids = ["S-04"];
  else if(y === 2 && w === 35 && storyOnce("S-27")) ids = ["S-27"];                  // 小倉「二本目の形」(MIグランプリ 1回戦の前の最後の劇場出番・2026-12-17)
  else if(y === 3 && w === 6 && storyOnce("S-07")){                                   // 優勝祝い: 2年目のMIグランプリ結果で分岐
    const r = s.m1Reach[2] || 0;
    ids = ["S-07"]; if(r >= 5) ids.push("S-07-3"); else if(r >= 3) ids.push("S-07-2");
  }
  else if(y === 3 && w === 14 && storyOnce("S-13-post")) ids = ["S-13-post"];
  else if(y === 3 && w === 38 && storyOnce("S-21")) ids = ["S-21"];                  // 勝負服(スーツ購入・01 §5.3.1)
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
  // 新橋「落ちたやつにしか」(S-20): 1年目のMIグランプリで敗退した後の、最初の劇場出番の後(どのラウンドで負けても・1周1回)
  if(s.s20Pending && storyOnce("S-20")){
    const a1 = after;
    ids = ["S-20"].concat(ids || []);
    after = () => { s.s20Pending = false; if(a1) a1(); };
  }
  return ids ? {ids, after} : null;
}
// この劇場出番に固定シナリオがあるか(劇場イベントを起こさない回。3年目第14週=沈黙中の出番 S-13 を含む)
function storyTheaterPlanned(t){
  return !!storyTheaterPlan(t) || (yearOf(t) === 3 && weekInYear(t) === 14);
}
// その週に固定シナリオ(S-xx・テレビ初出演)があるか=ランダムイベントもコマンドに結びつくイベントも起こさない週(2026-12-21・22ユーザー決定・ARCHITECTURE §4.2)。
// コマンドの後(出番・本番の前)に聞く。本番の結果しだいのもの(S-11・S-08)は、起きうる週をまるごと「ある」とみなす。
// 先に分からないのは、その出番で人気が届いて初めて起きる TV-1 だけ
function storyFixedWeek(t){
  const s = storyState(), y = yearOf(t), hb = honbanAt(t);
  if(s.fixedTurn === t) return true;                                                    // 週の始まりに再生した
  if(!hb) return false;
  if(hb.kind === "theater") return storyTheaterPlanned(t);
  if(hb.kind === "gp") return true;                                                    // 演芸グランプリ(S-10)
  const r = hb.extra.round;
  return r.idx >= M1_ROUNDS.length - 2                                                 // 準決勝(S-25)・敗者復活戦(S-26)・決勝(S-24・S-16・S-06)
      || (y === 1 && !S.kontoUnlocked)                                                 // 1年目は負けた回の後に S-11
      || (y === 3 && s.route === "max" && !s.s08Seen && r.idx >= 2);                   // 好敵手(S-08)
}
/* ---- 劇場出番の結果の後に起きる固定シナリオ。再生したら true(終わったら done) ---- */
function storyAfterTheater(done){
  const s = storyState();
  if(s.s20Pending && !storyOnce("S-20")) s.s20Pending = false;
  const p = storyTheaterPlan(S.turn);
  if(!p) return false;
  playStory(p.ids, () => { if(p.after) p.after(); saveGame(); if(done) done(); });
  return true;
}

/* ---- コンボ発見イベント(03 §3.6・2026-12-24ユーザー決定) ----
   劇場出番のあとに強制で起きる。固定シナリオ・劇場イベントとは別枠で、その後ろに重ねて起きる。
   本番で成立したのに名前が開いていないコンボ(MIグランプリ・演芸グランプリのぶんも含む)のうち、図鑑のいちばん上の1個だけを開く。残りは次の劇場出番のあと。無ければ起きない(2026-12-31ユーザー決定) */
function comboFind(done){
  const row = ComboBook.LIST.find(c => S.combos.includes(c[1]) && !META.combos[c[1]]), name = row && row[1];   // LIST=図鑑の並び順
  if(!name){ done(); return; }
  const feel = ComboBook.feel(name), v = FLAGS.vars;
  v["コンボ"] = feel; v["まるでコンボ"] = (/みたい$/.test(feel) ? "まるで" : "") + feel; v["発見コンボ"] = "「" + name + "」";
  const id = storyState().silence || Math.random() < 0.5 ? "コ-02" : "コ-01";   // 矢田と小倉は半々。解散危機の沈黙中は小倉
  playStory([id], () => {
    META.combos[name] = 1; saveMeta();
    ["コンボ", "まるでコンボ", "発見コンボ"].forEach(k => delete v[k]); saveFlags();
    done();
  });
}

/* ---- コンボを教わるイベント(03 §3.6・2026-12-24ユーザー決定) ----
   1つ選んで台詞の {コンボ} に入れ、台本が終わったら名前を開く(返す関数)。k は段かコンボの名前。
   もう知っているコンボを教わることもある(2026-12-31ユーザー決定。まだのものだけに絞るときは events.json の cond "comboLeft") */
function comboTeach(k){
  const all = ComboBook.LIST.filter(c => c[0] === k || c[1] === k).map(c => c[1]), name = all[Math.floor(Math.random() * all.length)];
  if(!name) return null;
  const v = FLAGS.vars; v["コンボ"] = name;
  if(META.combos[name]) v["知っているコンボ"] = 1; else delete v["知っているコンボ"];   // 台本の分かれ道(新橋の型。知っていれば発想力+30)
  return () => { META.combos[name] = 1; saveMeta(); delete v["コンボ"]; delete v["知っているコンボ"]; };
}

/* ---- 舞台に上がる直前(タップ後)。必要なら台本を挟んでから go(extra) ---- */
function storyBeforeStage(hb, go){
  const t = S.turn, y = yearOf(t), w = weekInYear(t), s = storyState();
  const ex = Object.assign({}, hb.extra || {});
  if(hb.kind === "theater" && y === 3 && w === 14){                                   // 沈黙中の出番(特殊採点)
    // 温度0固定(04 §2.6)・手応えも劇場評価も「スベった」に固定(PARAMS §12-2)
    playStory(["S-13-pre"], () => go(Object.assign(ex, {freezeTemp:true, forceSuberi:true}))); return;
  }
  if(hb.kind === "gp"){ playStory(["S-10"], () => go(ex)); return; }                   // 演芸グランプリ
  if(hb.kind === "award" && ex.stage === "revival"){ playStory(["S-26-1"], () => go(ex)); return; }   // 敗者復活戦(本番前)
  if(hb.kind === "award" && ex.stage === "final2" && !lineupReady(ex.forceStyle)){                  // 最終決戦は1本目と別形式。その打線が無ければ戦えない(01 §6.1)
    s.pendingHb = null; S.honbanPending = false; saveGame();
    S.busy = true; render();
    openModal(`<div class="m-emoji">😣</div><h2>最終決戦</h2>
      <div class="m-detail">${ex.forceStyle === "konto" ? "コント" : "しゃべくり"}の打線がないため、最終決戦は戦えなかった。<br>(決勝は2本目が1本目と別の形式)</div>
      <button class="modal-btn" id="fin-ok">続ける</button>`);
    document.getElementById("fin-ok").addEventListener("click", () => {
      closeModal(); playStory(["S-16-C-lose"], () => toLastDate("final")); });
    return;
  }
  if(hb.kind === "award" && ex.round && ex.round.idx === M1_ROUNDS.length - 1 && !ex.stage){
    if(y === 2){ playStory(["S-24-y2"], () => go(Object.assign(ex, {stage:"final1"}))); return; }   // 2年目決勝・敗者復活の一行(S-24)
    if(y === 3){
      const a = {low:"S-16-A-low", mid:"S-16-A-mid", high:"S-16-A-mid", max:"S-16-A-max"}[s.route] || "S-16-A-mid";
      const ids = (s.revived && s.revived[3]) ? [a] : ["S-24-y3", a];                   // 敗者復活から上がった年は S-24 を出さない
      playStory(ids, () => go(Object.assign(ex, {stage:"final1"}))); return;            // 3年目決勝・楽屋
    }
  }
  go(ex);
}

/* ---- MIグランプリの予選突破の後(モーダルを閉じた後)。好敵手S-08 ---- */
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

/* ---- 決勝の結果(SCORING §7.6・2026-12-16から審査員の採点)。1・2年目は優勝できない / 3年目は2本立て ---- */
function storyFinalResult(res, r, year, score){
  if(!SCRIPTS_DATA){ setTimeout(() => storyFinalResult(res, r, year, score), 120); return; }   // 舞台から戻った直後は台本(審査員の一言)の読み込みを待つ
  const s = storyState();
  S.m1Alive = 0; S.busy = true; render();
  const stage = res.stage || "final1";
  if(stage === "final1"){
    const fr = finalFirstRound(year, score, judgeFeatures(res));
    s.finalRun = {year, playerTotal: fr.player.total, retroTotal: fr.retro.total, rank: fr.player.rank, deki: score};
    saveGame();
    showFirstRound(fr, () => {
      if(year < 3){                                                                     // 01 §6.5(2026-12-07確定)
        s.pendingHb = null;
        playStory(year === 2 ? ["S-06B", "S-06C"] : [], () => { advanceTurn(); });
        return;
      }
      if(fr.player.rank > 3){ playStory(["S-16-B'"], () => toLastDate("final")); return; }
      const other = (res.style === "konto") ? "shab" : "konto";
      const abilLine = abilGainLine(m1AbilGain(M1_ROUNDS.length - 1));   // 決勝ファーストラウンド突破の能力ポイント(01 §6.1・2026-12-15)
      saveGame();
      playStory([s.s08Seen ? "S-16-B-rival" : "S-16-B"], () => {
        // 最終決戦の前にネタ構成画面を挟む(2026-12-17ユーザー指示・SCRIPTS S-16 B2)。
        // 出番(final2)を先に保存してから行くので、戻ると(再読み込みでも)最終決戦の出番のタップ待ちになる。
        // 別形式の打線があるかは出番の直前に見る(storyBeforeStage)
        const hb = {kind:"award", extra:{round:r, stage:"final2", forceStyle:other}};
        const go = () => { s.pendingHb = hb; S.honbanPending = true; saveGame();
          playStory(["S-16-B2"], () => { beginHonbanWait(hb); enterKousei(); }); };
        if(!abilLine){ go(); return; }
        S.busy = true; render();
        openModal(`<div class="m-emoji">🔥</div><h2>決勝ファーストラウンド</h2>
          <div class="m-big" style="color:#1f9e54">突破!</div>
          <div class="m-detail">${abilLine}</div>
          <button class="modal-btn" id="f1-ok">最終決戦へ</button>`);
        document.getElementById("f1-ok").addEventListener("click", () => { closeModal(); S.busy = false; go(); });
      });
    });
    return;
  }
  s.pendingHb = null;
  const fr = s.finalRun || {playerTotal: 0, retroTotal: 0};
  const vr = finalVote(year, score, judgeFeatures(res), {player: {total: fr.playerTotal}, retro: {total: fr.retroTotal}});
  if(vr.won) m1PopLine(M1_ROUNDS.length - 1);   // 決勝の人気ボーナス+20(01 §6.1・2026-12-22ユーザー決定)。結果画面の「人気」に入る
  saveGame();
  showFinalVote(vr, () => playStory([afterBoard(vr.won ? "S-16-C-win" : "S-16-C-lose")], () => toLastDate(vr.won ? "win" : "final", !vr.won)));
}
// 採点ボードで見せた所(SCRIPTS S-16 C の「◆」の行=step.board)を抜いた台本。同じ台詞を2回言わない
function afterBoard(id){
  FLAGS.seen[id] = 1;
  SCRIPTS_DATA[id + "-run"] = {title: SCRIPTS_DATA[id].title, steps: SCRIPTS_DATA[id].steps.filter(st => !st.board)};
  return id + "-run";
}

/* ---- 演芸グランプリ(S-10)の結果: 審査員5人(新橋+審査員A〜D)のうち3人が○なら優勝(SCORING §7.6) ----
   発表の流れ(SCRIPTS S-10・2026-12-25ユーザー承認。絵は2027-01-01): 審査員席の絵に切り替え、1人ずつ机のモニターに○△が出て一言 → 舞台に戻って 司会「優勝は……」 → 優勝 / 優勝を逃す。
   ○△は持ち点(出来+好み)で決まり、一言は○△と好みの組み合わせで4通り(2027-01-02ユーザー決定)。点は見せない(数値を開示するのはMIグランプリ決勝の審査員採点だけ=PARAMS「マスキングの例外」) */
const GP_ORDER = ["gpA", "gpB", "gpC", "gpD", "shinbashi"];   // 打診で矢田が言う「一人目〜五人目」の順
function composeGp(g){
  const tbl = SCRIPTS_DATA["S-10-J"].lines, marks = {};
  const id = composeScript("S-10-run", "演芸グランプリ(結果発表)", ["S-10-J"]), steps = SCRIPTS_DATA[id].steps;
  GP_ORDER.forEach((jid, i) => {
    const j = g.judges.find(x => x.id === jid), r = tbl.find(x => x.judge === j.name && x.axis === j.axis);
    marks[jid] = j.ok ? "○" : "△";
    steps.push({say: j.name, text: r[(j.ok ? "ok" : "ng") + (j.fit ? "Fit" : "Off")], scene: i ? undefined : {bg: "gp_judges", hide: "all"}, panel: {seats: GP_ORDER, marks: Object.assign({}, marks)}});
  });
  const n = steps.length;
  ["S-10-J-ann"].concat(g.win ? [] : ["S-10-J-lose"]).forEach(p => SCRIPTS_DATA[p].steps.forEach(st => steps.push(Object.assign({}, st))));
  Object.assign(steps[n], {scene: {bg: "gp_stage", show: [["hero", "L", "shinken"], ["partner", "R", "suberi"]]}, panel: null});   // 司会「優勝は……」で舞台の二人に戻る
  return id;
}
function storyGpResult(res){
  if(!SCRIPTS_DATA){ S.busy = true; setTimeout(() => storyGpResult(res), 120); return; }   // 舞台から戻った直後は台本の読み込みを待つ
  const g = gpJudge(honbanPerf(res), judgeFeatures(res));
  playStory([composeGp(g), g.win ? "S-10-win" : "S-10-lose", "S-10-end"], () => { advanceTurn(true); });
}

/* ---- MIグランプリ決勝の週の判定(js/judges.js・SCRIPTS S-23〜S-26) ---- */
function finalistAt(y){ const s = storyState(); return S.m1Alive === y && (s.m1Reach[y] || 0) >= M1_ROUNDS.length - 1; }
function revivalPending(y){ const s = storyState(); return !!(s.revival && s.revival.year === y && s.revival.state === "pending"); }
// 敗者復活戦の本番(2・3年目の第52週・準決勝で落ちた年)。無ければ null
function revivalAt(t){
  const y = yearOf(t);
  if(weekInYear(t) !== M1_ROUNDS[M1_ROUNDS.length - 1].week || !revivalPending(y)) return null;
  const semi = M1_ROUNDS[M1_ROUNDS.length - 2];
  return {year: y, idx: M1_ROUNDS.length - 2, name: "敗者復活戦", thr: semi.thr, lose: ""};
}
// 台本の部品をつないで1本にする(場面の切れ目で立ち絵が消えないように)。rep=本文の置き換え
function composeScript(id, title, parts, rep){
  const steps = [];
  parts.forEach(p => { const sc = SCRIPTS_DATA[p]; if(sc && sc.steps) sc.steps.forEach(st => steps.push(Object.assign({}, st))); });
  if(rep) steps.forEach(st => { if(typeof st.text === "string") rep.forEach(([a, b]) => { st.text = st.text.split(a).join(b); }); });
  SCRIPTS_DATA[id] = {title, steps};
  return id;
}
// S-23 審査員発表: ①共通 → 選ばれた5人の分だけ(発表順) → ③傾向(3分岐) → ④締め
// 敗者復活戦を待つ年は、①③④を敗者復活待ちの台本(S-23-R-…)に替える。③の「五分」は共通(2027-01-02ユーザー承認)
function composeS23(y){
  const js = ensureJudges(y), rv = revivalPending(y), part = k => rv && SCRIPTS_DATA["S-23-R-" + k] ? "S-23-R-" + k : "S-23-" + k;
  const id = composeScript("S-23-run", "審査員発表",
    [part("1")].concat(js.map(j => "S-23-J-" + j.id), [part("3-" + judgesLean(js)), part("4")]),
    [["（今年の審査員5人の名前を表示）", "（" + js.map(j => j.name).join("／") + "）"]]);
  // ①の「5人のドット絵が並ぶ」: 今年の5人(発表順)を入れる
  SCRIPTS_DATA[id].steps.forEach(st => { if(st.panel && st.panel.row) st.panel = {row: js.map(j => j.id)}; });
  return id;
}
// S-25 決勝進出者発表: コンビ名を決める(決めてあれば確かめる) → エントリーナンバー(1〜9999の完全乱数)の小さい順に9組を読み上げ → 年×合否のリアクション
function composeS25(y, pass){
  const used = new Set(), num = () => { let n; do{ n = rint(1, 9999); } while(used.has(n)); used.add(n); return n; };
  const me = num();
  const groups = (pass ? [{name: null, kind: "player", no: me}] : [])
    .concat([{name: "平成レトロ", kind: "retro", no: num()}], semiFinalMobs(y, pass).map(n => ({name: n, kind: "mob", no: num()})))
    .sort((a, b) => a.no - b.no);
  const steps = [];
  const push = (id, rep) => SCRIPTS_DATA[id].steps.forEach(st => {
    const c = Object.assign({}, st);
    if(typeof c.text === "string") rep.forEach(([a, b]) => { c.text = c.text.split(a).join(b); });
    steps.push(c);
  });
  ["S-25-1", FLAGS.vars["コンビ名"] ? "S-25-duo-again" : "S-25-duo-new", "S-25-2"].forEach(id => push(id, [["◯◯◯◯", String(me)]]));
  groups.forEach(g => push("S-25-read-" + g.kind, [["◯◯◯◯", String(g.no)], ["(コンビ名)", g.name || ""]]));
  push("S-25-r" + y + "-" + (pass ? "pass" : "fail"), []);
  SCRIPTS_DATA["S-25-run"] = {title: "決勝進出者発表", steps};
  return "S-25-run";
}
// 準決勝の後(2・3年目): 決勝進出者発表 → 合格なら報酬だけを短く出す(「突破!/敗退」の画面は出さない)
function storySemiAnnounce(y, pass, rewardHtml, done){
  if(!SCRIPTS_DATA){ setTimeout(() => storySemiAnnounce(y, pass, rewardHtml, done), 120); return; }   // 舞台から戻った直後は台本の読み込みを待つ
  FLAGS.seen["S-25"] = 1;
  playStory([composeS25(y, pass)], () => {
    if(!pass || !rewardHtml){ if(done) done(); return; }
    S.busy = true; render();
    openModal(`<div class="m-emoji">🎉</div><h2>${y}年目 MIグランプリ「準決勝」</h2>
      <div class="m-detail">${rewardHtml}</div>
      <button class="modal-btn" id="sa-ok">続ける</button>`);
    document.getElementById("sa-ok").addEventListener("click", () => { closeModal(); S.busy = false; if(done) done(); });
  });
}
/* ---- 敗者復活戦の結果(01 §6.5・SCORING §7.6・2026-12-16): ラインは準決勝と同じ。2年目は負けイベント ---- */
function storyRevivalResult(res){
  if(!SCRIPTS_DATA){ S.busy = true; setTimeout(() => storyRevivalResult(res), 120); return; }   // 舞台から戻った直後は台本の読み込みを待つ
  const r = res.round, y = r.year, s = storyState();
  let score = honbanPerf(res);
  // ネタバレ減点: 準決勝まで全部同じ形式で、敗者復活も同じ形式なら×0.5(準決勝と同じ決まりを延ばす)
  const fps = (S.m1Fps && S.m1Fps.year === y) ? S.m1Fps.fps : {};
  const prev = [0, 1, 2, 3, 4].map(i => fps[i]);
  if(res.style && prev.every(x => x && x === res.style)) score = Math.round(score * 0.5);
  // 視聴者投票(2026-12-16ユーザー決定): 出来に人気の補正を足した投票点で決まる
  const vote = score + Math.min(REVIVAL_VOTE.up, (S.pop - REVIVAL_VOTE.base) * REVIVAL_VOTE.k);
  const gap = vote - r.thr;
  let pass = vote >= r.thr;
  let verdict = gap >= -8 ? "あと一歩やったのに…。" : "まるで歯が立たんかった。";
  const popShort = score >= r.thr && !pass;   // 出来は足りたのに人気で落ちた
  if(popShort) verdict = "あと一歩やったのに…。";   // 出来はラインに届いている=「歯が立たん」とは言わない(言葉は1年目の準決勝と同じ決まり)
  if(y === 2){ if(pass) verdict = "あと一歩やったのに…。"; pass = false; }   // 2年目は負けイベント(1年目の準決勝と同じ扱い)
  s.revival.state = pass ? "won" : "lost";
  S.busy = true; saveGame();
  const ids = ["S-26-2", pass ? "S-26-pass" : "S-26-fail-" + y, pass ? "S-26-r3-pass" : "S-26-r" + y + "-fail"];
  FLAGS.seen["S-26"] = 1;
  playStory([composeScript("S-26-run", "敗者復活戦", ids)], () => {
    if(pass){
      // 報酬は準決勝突破と同じ(人気ボーナスは自己ベスト更新時のみ・能力ポイント)
      const idx = M1_ROUNDS.length - 2, pop = m1PopLine(idx), ab = abilGainLine(m1AbilGain(idx));
      S.m1Alive = y; s.m1Reach[y] = M1_ROUNDS.length - 1;
      if(!s.revived) s.revived = {}; s.revived[y] = true;
      const fin = M1_ROUNDS[M1_ROUNDS.length - 1];
      const hb = {kind: "award", extra: {round: {year: y, idx: M1_ROUNDS.length - 1, name: fin.name}}};
      const go = () => { s.pendingHb = hb; S.honbanPending = true; saveGame(); beginHonbanWait(hb); };
      render();
      openModal(`<div class="m-emoji">🎉</div><h2>${y}年目 MIグランプリ「敗者復活戦」</h2>
        <div class="m-detail">${[pop, ab].filter(Boolean).join("<br>") || "—"}</div>
        <button class="modal-btn" id="rv-ok">決勝へ</button>`);
      document.getElementById("rv-ok").addEventListener("click", () => { closeModal(); S.busy = false; go(); });
      return;
    }
    openModal(`<div class="m-emoji">😢</div><h2>${y}年目 MIグランプリ「敗者復活戦」</h2>
      <div class="m-detail">${verdict}${popShort ? '<br><span style="color:#8a93c0">人気が足りず、票が集まらなかった…</span>' : ""}</div>
      <button class="modal-btn" id="rv-ok">続ける</button>`);
    document.getElementById("rv-ok").addEventListener("click", () => {
      closeModal();
      if(y === 2) playStory(["S-06A", "S-06C"], () => { S.busy = false; advanceTurn(); });
      else playStory(["S-16-D"], () => toLastDate("out"));
    });
  });
}

/* ---- 12/25(第53ターン): 「遊ぶ」で美咲とのデート ---- */
function storyDate(){
  const y = yearOf(S.turn);
  if(y >= 3){ lastDate(); return; }
  playStory([y === 1 ? "S-17" : "S-18"], () => { advanceTurn(true); });
}
/* ---- 3年目の12/25(S-29・04 §2.10・2026-12-26ユーザー決定) ----
   決勝の日(12/24)が終わったら結果を S.story.finale に残して12/25へ進み、「遊ぶ」のデートのあとにエンディング。
   kind: win=優勝 / final=決勝で敗れた(runnerUp=最終決戦で負けた) / out=決勝に届かず */
function toLastDate(kind, runnerUp){
  const s = storyState();
  s.finale = {kind, runnerUp: !!runnerUp}; s.pendingHb = null; delete s.road;
  S.busy = false; advanceTurn();
}
function lastDate(){
  const s = storyState(), f = s.finale || {kind: "out"};
  const semi = (s.m1Reach[3] || 0) >= M1_ROUNDS.length - 2;                              // 準決勝まで進んだ(敗者復活戦で届かなかったときも)
  let ids;
  if(f.kind === "win"){ ids = ["S-29-A"]; s.road = "go"; }
  else if(f.kind === "final") ids = ["S-29-B"];
  else{
    s.road = "quit";                                                                     // 選べない人は約束どおり引退。選べる人は台本の選択で上書きする
    ids = ["S-29-C", semi && abilTotal() > STORY_VALUES.roadAbil ? "S-29-C-call" : null, () => s.road === "quit" ? "S-29-C-end" : null];
  }
  playStory(ids, () => playEndings(f.kind === "win", {runnerUp: f.runnerUp, quit: storyState().road === "quit"}));
}
/* ---- セピアの一枚絵のエンディング(04 §3.1〜3.2・2026-12-26ユーザー決定) ----
   正史エンド(S-29)のあとに、条件を満たしたものを並び順に全部流す。見たものは図鑑(pm_meta.endings)に残す。
   主人公の「その後」は1周に1本だけ(epilogueId)。小倉・新橋などはそこに足す。opts は openEnding と同じ */
const SUB_ENDINGS = [
  {id:"終-02", on: () => !storyOnce("倉-4")},            // 小倉のチェーンを最後まで見た
  {id:"終-03", on: () => !storyOnce("橋-4")},            // 新橋のチェーンを最後まで見た
];
// 主人公の「その後」(04 §3.4)。上から見て最初に当てはまった1本
function epilogueId(won, opts){
  const o = opts || {}, v = STORY_VALUES, hi = k => S.abil[k] >= (won ? v.endWin : v.endLose);
  if(o.quit) return "終-01";                                               // 引退
  if(o.bad) return "終-12";                                                // 解散
  if(won) return hi("ツッコミ") && hi("トーク") ? "終-06"                  // 大物MC
    : hi("ボケ") && hi("大喜利") ? "終-07"                                 // 唯一無二
    : hi("演技") && S.pop >= v.endPop ? "終-08" : "終-04";                 // 二刀流 / 王道スター
  return hi("演技") ? "終-09" : hi("ツッコミ") || hi("トーク") ? "終-10"   // 名脇役 / 養成所講師
    : hi("ボケ") || hi("大喜利") ? "終-11" : "終-05";                      // カルト人気 / バラエティ
}
function playEndings(won, opts){
  const subs = opts && opts.bad ? [] : SUB_ENDINGS;                      // 解散した人には、ほかのエンディングは流さない
  const ids = [epilogueId(won, opts), ...subs.filter(e => e.on()).map(e => e.id)].filter(id => SCRIPTS_DATA && SCRIPTS_DATA[id]);
  ids.forEach(id => { new Image().src = SCRIPTS_DATA[id].still; });
  const fresh = ids.filter(id => !META.endings[id]);                      // はじめて見るもの(結果画面で「NEW」を付ける)
  const list = []; ids.forEach(id => { list.push(id, () => { META.endings[id] = 1; saveMeta(); return null; }); });   // 流し終えたら図鑑に残す
  playStory(list, () => openEnding(won, opts, ids, fresh));
}

/* =========================================================================
   テスト用ジャンプ(実機テスト版のみ)。画面右下の🧪から開く。
   遠い週のイベントをすぐ確かめるため、週と状態を直接書き換える
   ========================================================================= */
// 審査員に教わるチェーンの条件をそろえる(2年目の決勝に進出・審査員に多摩川・朝日・北村・教わるコンボは未発見)
const jumpJudges = s => { s.m1Reach[2] = 5; s.judges = Object.assign({}, s.judges, {2: ["tamagawa", "asahi", "kitamura", "keihin", "nakatsu"]});
  ["奇想天外", "本格しゃべくり", "演技派コント"].forEach(n => { delete META.combos[n]; }); saveMeta(); ["多-1", "多-2", "多-3", "朝-1", "朝-2", "朝-3", "北-1", "北-2", "北-3"].forEach(id => { delete FLAGS.seen[id]; }); saveFlags(); };
const STORY_JUMPS = [
  {label:"1年目 第8週(初出番→小倉 S-09)", y:1, w:8},
  {label:"1年目 第24週(旧友 S-01)", y:1, w:24},
  {label:"1年目 第38週(美咲の電話 S-19)", y:1, w:38},
  {label:"1年目 第40週(MIグランプリ 1回戦敗退後の出番→新橋 S-20)", y:1, w:40, prep:s=>{ S.m1Alive = 0; s.s20Pending = true; }},
  {label:"1年目 第49週(準決勝=負けイベント)", y:1, w:49, prep:s=>{ S.m1Alive = 1; s.m1Reach[1] = 4; }},
  {label:"1年目 第52週(決勝観戦 S-05)→12/25(S-17)", y:1, w:52},
  {label:"2年目 第23週(演芸GPの打診 S-10①)", y:2, w:23},
  {label:"2年目 第27週(演芸GP S-10②)", y:2, w:27},
  {label:"2年目 第35週(劇場出番→小倉 S-27)", y:2, w:35},
  {label:"2年目 第49週(準決勝→決勝進出者発表 S-25)", y:2, w:49, prep:s=>{ S.m1Alive = 2; s.m1Reach[2] = 4; }},
  {label:"2年目 第51週(審査員発表 S-23)→決勝", y:2, w:51, prep:s=>{ S.m1Alive = 2; s.m1Reach[2] = 5; }},
  {label:"2年目 第52週 決勝に出場(S-24→審査員採点→S-06B)", y:2, w:52, prep:s=>{ S.m1Alive = 2; s.m1Reach[2] = 5; }},
  {label:"2年目 第51週(審査員発表 S-23・敗者復活待ち)→敗者復活戦", y:2, w:51, prep:s=>{ S.m1Alive = 0; s.m1Reach[2] = 4; s.revival = {year:2, state:"pending"}; }},
  {label:"2年目 第52週 敗者復活戦(S-26=負けイベント)", y:2, w:52, prep:s=>{ S.m1Alive = 0; s.m1Reach[2] = 4; s.revival = {year:2, state:"pending"}; }},
  {label:"2年目 第52週 決勝に届かず(S-06A)→12/25(S-18)", y:2, w:52, prep:s=>{ S.m1Alive = 0; s.m1Reach[2] = 2; }},
  {label:"3年目 第3週(2年目の決勝の審査員に多摩川・朝日・北村=多-1・朝-1・北-1がランダムの候補に入る)", y:3, w:3, prep:jumpJudges},
  {label:"3年目 第6週(優勝祝い S-07)", y:3, w:6, reach:true},
  {label:"3年目 第13週(解散危機 S-12〜S-15)", y:3, w:13, trust:true},
  {label:"3年目 第26週(ダイナミック関西 S-28→大喜利のミニゲーム)", y:3, w:26},
  {label:"3年目 第38週(出番の後にスーツ S-21)", y:3, w:38},
  {label:"3年目 第40週・金欠(週の始まりに新橋のツケ S-22)", y:3, w:40, prep:s=>{ S.m1Alive = 3; S.money = -5000; }},
  {label:"3年目 第45週(3回戦=好敵手S-08の確認)", y:3, w:45, prep:s=>{ S.m1Alive = 3; s.m1Reach[3] = 2; s.route = "max"; }},
  {label:"3年目 第49週(準決勝→決勝進出者発表 S-25)", y:3, w:49, route:true, prep:s=>{ S.m1Alive = 3; s.m1Reach[3] = 4; }},
  {label:"3年目 第51週(審査員発表 S-23)→決勝", y:3, w:51, route:true, prep:s=>{ S.m1Alive = 3; s.m1Reach[3] = 5; }},
  {label:"3年目 第52週(決勝 S-24→S-16→審査員採点)", y:3, w:52, route:true, prep:s=>{ S.m1Alive = 3; s.m1Reach[3] = 5; }},
  {label:"3年目 第52週 敗者復活戦(S-26)→決勝", y:3, w:52, route:true, prep:s=>{ S.m1Alive = 0; s.m1Reach[3] = 4; s.revival = {year:3, state:"pending"}; }},
  {label:"3年目 第52週 決勝に届かず(S-16-D)→12/25(S-29 C)", y:3, w:52, prep:s=>{ S.m1Alive = 0; s.m1Reach[3] = 2; }},
  {label:"3年目 12/25 優勝(S-29 A)", y:3, w:53, prep:s=>{ S.m1Alive = 0; s.m1Reach[3] = 5; s.finale = {kind:"win"}; }},
  {label:"3年目 12/25 決勝で敗れた(S-29 B・選択あり)", y:3, w:53, prep:s=>{ S.m1Alive = 0; s.m1Reach[3] = 5; s.finale = {kind:"final", runnerUp:true}; }},
  {label:"3年目 12/25 準決勝まで(S-29 C・能力の合計が300を超えていれば選択あり)", y:3, w:53, prep:s=>{ S.m1Alive = 0; s.m1Reach[3] = 4; s.finale = {kind:"out"}; }},
];
const STORY_IDS_ALL = () => Object.keys(SCRIPTS_DATA || {}).filter(k => /^(S-|TV-)/.test(k) && k !== "S-00" && k !== "S-11");

function storyDebugOpen(){
  const s = storyState();
  openModal(`<h2>🧪 テスト用ジャンプ</h2>
    <div style="display:flex;gap:6px;margin:0 0 8px">${[["manzai2/index.html","今のほう"],["manzai-play.html","前のほう(控え)"]].map(([u,n])=>
      `<button class="modal-btn" style="margin:0;flex:1;font-size:12px;padding:7px 4px;line-height:1.35" data-play="${u}">漫才プレイを試す<br>${n}</button>`).join("")}</div>
    <p style="font-size:12px;color:#8a93c0;margin:0 0 6px">実機テスト版だけの機能です。選んだ週の始まりに移動します。</p>
    <div style="display:flex;flex-direction:column;gap:6px;max-height:calc(46vh / var(--z,1));overflow:auto">
      ${STORY_JUMPS.map((j,i)=>`<button class="modal-btn" style="margin:0;font-size:13px" data-j="${i}">${j.label}</button>`).join("")}
    </div>
    <div class="m-detail" style="text-align:left;font-size:12px;margin-top:8px">
      2年目のMIグランプリ結果(優勝祝いの分岐) <select id="dbg-reach"><option value="2">3回戦以下で敗退</option><option value="4">準々・準決で敗退</option><option value="5">決勝進出</option></select><br>
      解散危機の直前の信頼度 <input id="dbg-trust" type="number" value="${Math.round(S.trust)}" style="width:56px"><br>
      決勝のルート <select id="dbg-route"><option value="low">低</option><option value="mid" selected>中</option><option value="high">高</option><option value="max">最高</option></select>
      好敵手を見た <input id="dbg-s08" type="checkbox"><br>
      小倉・新橋のチェーンを最後まで見た(サブエンディング) <input id="dbg-chain" type="checkbox"><br>
      <div style="margin:6px 0 0;padding:6px;border:1px dashed #8a93c0;border-radius:6px">能力を直接変える(0〜100)<br>
        ${ABILS.map(a => `<label style="display:inline-block;margin:2px 4px 0 0">${a}<input class="dbg-abil" data-a="${a}" type="number" min="0" max="100" value="${S.abil[a]}" style="width:46px"></label>`).join("")}<br>
        <div style="display:flex;gap:4px;margin-top:6px">
          <button class="modal-btn" style="margin:0;flex:1;font-size:11px;padding:6px 2px" id="dbg-abil-set">この値にする</button>
          <button class="modal-btn" style="margin:0;flex:1;font-size:11px;padding:6px 2px" id="dbg-abil-dn">全能力−10</button>
          <button class="modal-btn" style="margin:0;flex:1;font-size:11px;padding:6px 2px" id="dbg-abil-up">全能力+10</button></div></div>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-boost">能力+20・人気+20・体力全快・発想力+100</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-konto">コント解禁+コント打線を自動で組む</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-tv">人気を35にする(次の劇場出番でテレビ初出演)</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-pop">人気を 0 / 30 / 50 に切り替える(満点基準の確認)</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-slump">いますぐスランプにする</button>
      <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-broke">資金を −1,000円にする(金欠の確認)</button>
      <div style="margin-top:8px">イベントを再生(効果も入る):<br>
        <select id="dbg-ev" style="max-width:100%">${storyDebugEventOptions()}</select>
        <button class="modal-btn" style="margin:6px 0 0;font-size:12px" id="dbg-ev-go">再生する</button></div>
    </div>
    <button class="modal-btn" id="dbg-close">閉じる</button>`);
  document.querySelectorAll("[data-play]").forEach(b => b.addEventListener("click", () => { closeModal(); location.href = b.dataset.play; }));   // 育成の進み具合は変わらない(フリープレイ)
  document.querySelectorAll("[data-j]").forEach(b => b.addEventListener("click", () => {
    const j = STORY_JUMPS[+b.dataset.j];
    STORY_IDS_ALL().forEach(id => { delete FLAGS.seen[id]; }); saveFlags();
    s.pendingHb = null; S.honbanPending = false;
    s.revival = null; s.revived = {}; s.finalRun = null; if(s.judges) delete s.judges[j.y];   // MIグランプリ決勝まわり(2026-12-16)
    if(j.reach) s.m1Reach[2] = +document.getElementById("dbg-reach").value;
    if(j.trust){ S.trust = Math.max(0, Math.min(100, +document.getElementById("dbg-trust").value || 0)); tokTrust(); }
    if(j.route) s.route = document.getElementById("dbg-route").value;
    if(j.w > 13 && j.y === 3 && !s.route) s.route = "mid";
    s.s08Seen = !!document.getElementById("dbg-s08").checked;
    if(document.getElementById("dbg-chain").checked){ FLAGS.seen["倉-4"] = FLAGS.seen["橋-4"] = 1; saveFlags(); }
    if(j.y >= 1 && (j.w > 8 || j.y > 1)) s.netaUnlocked = true;
    if(j.y >= 2) S.kontoUnlocked = true;
    s.silence = false;
    if(j.prep) j.prep(s);
    closeModal(); S.busy = false;
    const t = (j.y - 1) * 53 + j.w;
    S.turn = t - 1; Flow.drop(); Flow.begin("jump", {turn: t});
  }));
  document.getElementById("dbg-boost").addEventListener("click", () => {
    ABILS.forEach(a => { S.abil[a] = Math.min(100, S.abil[a] + 20); });
    S.pop = Math.min(100, S.pop + 20); S.hp = S.hpMax; S.idea += 100; saveGame(); render();
    floatPop("ブースト!", "#ff9a3c");
  });
  // 能力の直接変更(テスト用・2026-12-15)
  const abilInputs = () => Array.from(document.querySelectorAll(".dbg-abil"));
  const abilShow = () => { abilInputs().forEach(el => { el.value = S.abil[el.dataset.a]; }); saveGame(); render(); };
  document.getElementById("dbg-abil-set").addEventListener("click", () => {
    abilInputs().forEach(el => { S.abil[el.dataset.a] = Math.max(0, Math.min(100, Math.round(+el.value || 0))); });
    abilShow(); floatPop("能力を変更", "#ff9a3c"); });
  const abilAll = d => { ABILS.forEach(a => { S.abil[a] = Math.max(0, Math.min(100, S.abil[a] + d)); }); abilShow(); floatPop("全能力" + (d > 0 ? "+" : "") + d, "#ff9a3c"); };
  document.getElementById("dbg-abil-dn").addEventListener("click", () => abilAll(-10));
  document.getElementById("dbg-abil-up").addEventListener("click", () => abilAll(10));
  document.getElementById("dbg-konto").addEventListener("click", () => { storyDebugKonto(); floatPop("コント打線OK", "#ff9a3c"); });
  document.getElementById("dbg-tv").addEventListener("click", () => { S.pop = Math.max(S.pop, 35); saveGame(); render(); floatPop("人気35", "#ff9a3c"); });
  document.getElementById("dbg-pop").addEventListener("click", () => {
    S.pop = S.pop < 30 ? 30 : S.pop < 50 ? 50 : 0; saveGame(); render(); floatPop("人気" + S.pop + "(満点基準" + perfectRefFor(S.pop) + ")", "#ff9a3c"); });
  document.getElementById("dbg-slump").addEventListener("click", () => {
    if(S.slump){ floatPop("もうスランプ中", "#ff9a3c"); return; }
    closeModal(); Flow.drop(); Flow.begin("slump"); });
  document.getElementById("dbg-broke").addEventListener("click", () => { S.money = -1000; saveGame(); render(); floatPop("金欠", "#ff9a3c"); });
  document.getElementById("dbg-ev-go").addEventListener("click", () => {
    const id = document.getElementById("dbg-ev").value; if(!id || !SCRIPTS_DATA || !SCRIPTS_DATA[id]) return;
    closeModal(); Flow.drop(); Flow.begin("ev", {id});
  });
  document.getElementById("dbg-close").addEventListener("click", () => { closeModal(); });
}
// イベント再生の一覧(data/events.json の順。スランプの台本も入れる)
function storyDebugEventOptions(){
  const ids = Object.keys(EVENTS_DATA || {}).concat(["ス-01", "ス-02", "ス-03", "S-20", "S-21", "S-22", "終-01", "終-02", "終-03"]);
  return ids.filter(id => SCRIPTS_DATA && SCRIPTS_DATA[id]).map(id => {
    const ev = EVENTS_DATA && EVENTS_DATA[id];
    return `<option value="${id}">${id}${ev ? "(" + ev.pool + ")" : ""}</option>`;
  }).join("");
}
function storyDebugKonto(){
  if(!S.kontoUnlocked) grantKontoUnlock();
  try{
    const o = JSON.parse(localStorage.getItem("pm_lineup") || "null") || {v:2, shab:{slots:{},parts:[]}, konto:{slots:{},parts:[]}};
    // ツカミ/オチはしゃべくり打線と別のものを用意する(同じパーツは両方の打線に入れられない・2026-12-14)
    const tsukami = {kind:"ツカミ", tag:"自己紹介", pow:1}, ochi = {kind:"オチ", tag:"回収", pow:2};
    S.parts.push(partCopy(tsukami), partCopy(ochi));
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
  b.style.cssText = "position:absolute;right:8px;bottom:8px;z-index:7;width:calc(40 * var(--k));height:calc(40 * var(--k));border-radius:50%;border:2px solid #16234f;background:#fff;font-size:calc(20 * var(--k));box-shadow:0 3px 0 #16234f;opacity:.85";
  b.addEventListener("click", () => { if(typeof S === "undefined" || !S || S.busy || (typeof _scHandle !== "undefined" && _scHandle)) return; storyDebugOpen(); });
  const add = () => document.getElementById("stage").appendChild(b);   // コマンドのボタンに重ならないよう、部屋の絵の右下に置く
  if(document.body) add(); else document.addEventListener("DOMContentLoaded", add);
})();
