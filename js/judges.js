/* =========================================================================
   漫才の頂き ─ 審査員システム(MIグランプリ決勝・演芸GP)
   正本: SCORING §7.1〜§7.4(式・軸・審査員プール)/ §7.6(決勝の流れ・値・モブの組)/
         SCRIPTS 審-01(審査員の一言・data/scripts.json の "審-01")/
         ARCHITECTURE §4.3(採点計算は育成側=success-play。舞台は pm_result.detail で材料を返すだけ)
   success-play.html のグローバル(S, FLAGS, SCRIPTS_DATA, clamp, rint, storyState)を実行時に使う。
   ========================================================================= */

// 質タグのカラー(SCORING §7.2)。[種別, タグ]。ひねりボケは意外性と発想の両方に入る
const JUDGE_COLOR_TAGS = {
  "王道":   [["ボケ","あるある"], ["ツッコミ","直球"], ["フリ","日常"]],
  "意外性": [["ボケ","裏切り"], ["ツッコミ","スカシ"], ["ボケ","ひねり"]],
  "勢い":   [["ボケ","誇張"], ["ボケ","動き"], ["ツッコミ","ノリ"]],
  "発想":   [["フリ","妄想"], ["ボケ","ひねり"], ["ツッコミ","例え"]],
};

// 審査員プール(SCORING §7.4)。axes の label は 審-01 の表の「軸」列と同じ文字(一言を引くのに使う)
// k: form=形式(二値) / color=質タグのカラー / combo=構成(コンボ数) / pow=構成(威力) / abil=基礎能力 / tech=技術 / rand=乱数
const JUDGE_POOL = [
  {id:"umeda",     name:"梅田一志", short:"梅田",           axes:[{k:"abil", a:"大喜利", w:2.5, label:"大喜利"}, {k:"rand", w:2.5, label:"(乱数)"}]},
  {id:"asahi",     name:"オールド阪急・朝日", short:"朝日", lean:"shab",  axes:[{k:"form", f:"shab", w:3, label:"形式(しゃべくり)"}, {k:"tech", w:2, label:"技術"}]},
  {id:"shimamoto", name:"島本伸一", short:"島本",           axes:[{k:"combo", w:2.5, label:"構成(仕掛けの数)"}, {k:"pow", w:2.5, label:"構成(強さ)"}]},
  {id:"tamagawa",  name:"多摩川気らく", short:"多摩川",       axes:[{k:"color", c:"意外性", w:5, label:"意外性"}]},
  {id:"kugenuma",  name:"鵠沼美代子", short:"鵠沼",         lean:"shab",  axes:[{k:"form", f:"shab", w:3, label:"形式(しゃべくり)"}, {k:"color", c:"勢い", w:2, label:"勢い"}]},
  {id:"watanuki",  name:"綿貫正義", short:"綿貫",           lean:"konto", axes:[{k:"form", f:"konto", w:3, label:"形式(コント)"}, {k:"color", c:"王道", w:2, label:"王道"}]},
  {id:"kitamura",  name:"北村清彦", short:"北村",           lean:"konto", axes:[{k:"form", f:"konto", w:3, label:"形式(コント)"}, {k:"color", c:"勢い", w:2, label:"勢い"}]},
  {id:"keihin",    name:"景品", short:"景品",               axes:[{k:"combo", w:2.5, label:"構成(仕掛けの数)"}, {k:"pow", w:2.5, label:"構成(強さ)"}]},
  {id:"manda",     name:"萬田ジュリア", short:"萬田",       axes:[{k:"abil", a:"大喜利", w:5, label:"大喜利"}]},
  {id:"nakatsu",   name:"中津連二", short:"中津",           axes:[{k:"tech", w:5, label:"技術"}]},
];
// 演芸GP(S-10)の審査員(SCORING §7.6・2026-12-15確定)。モブ4人は名前が未定のため「審査員A〜D」(2026-12-16ユーザー決定)
const GP_JUDGES = [
  {id:"shinbashi", name:"新橋",    axes:[{k:"abil", a:"ツッコミ", w:2.5, label:"ツッコミ"}, {k:"tech", w:2.5, label:"間"}]},   // label=一言の表(SCRIPTS S-10)の「見たところ」
  {id:"gpA",       name:"審査員A", axes:[{k:"form", f:"shab", w:3}, {k:"color", c:"王道", w:2}]},
  {id:"gpB",       name:"審査員B", axes:[{k:"form", f:"konto", w:3}, {k:"color", c:"勢い", w:2}]},
  {id:"gpC",       name:"審査員C", axes:[{k:"color", c:"意外性", w:5}]},
  {id:"gpD",       name:"審査員D", axes:[{k:"combo", w:2.5}, {k:"pow", w:2.5}]},
];
const GP_MARU = 33, GP_WIN = 3;   // 演芸GP: 持ち点(出来+好み)が33以上なら○、○が3つ以上で優勝(SCORING §7.6・2027-01-02ユーザー決定。それまでは5人の合計165点)

// 決勝のライバルの値(SCORING §7.6・2026-12-15確定。2年目も3年目と同じ)
const FINAL_VALUES = {
  mob: [72, 86],        // モブの組ごとの強さ
  retro1: [84, 90],     // 平成レトロ(ファーストラウンド)の強さ
  retro2: [82, 88],     // 平成レトロ(最終決戦)の強さ
  jitter: 3,            // 審査員ごとの点 = 強さ + (−3〜+3)
  cap: 99,              // 発表得点の天井(SCORING §7.1)
};
// MIグランプリ決勝のモブの組(SCORING §7.6・2026-12-16ユーザー決定)。revival=敗者復活で上がる組
const M1_FINAL_MOBS = {
  2: {list:["国産牛","スーパークリローナ","おまえたち","ジョリジョリ","まさ香","ぎゃらくしー","みどり藻","ハム・グラタン"],
      revival:"キサイチ", dropPass:["まさ香"], dropFail:[]},
  3: {list:["ドンキホーテ","ソーランズ","バッレリィナ","マルマルト","真剣ですか","コメダ8000","エバンス","まさ香","サナギカ"],
      revival:"要石", dropPass:["まさ香","サナギカ"], dropFail:["サナギカ"]},
};
// 準決勝の後に読み上げるモブ(主人公たちが合格=7組 / 不合格=8組)
function semiFinalMobs(year, pass){
  const m = M1_FINAL_MOBS[year]; if(!m) return [];
  const drop = pass ? m.dropPass : m.dropFail;
  return m.list.filter(n => !drop.includes(n));
}
// コンビ名に使えない名前(同じ画面に並ぶ組と見分けが付かなくなるため)
function duoNameTaken(v){
  return v === "平成レトロ" || Object.values(M1_FINAL_MOBS).some(m => m.revival === v || m.list.includes(v));
}
// 決勝のモブ8組(準決勝からのモブ+敗者復活の組。主人公たちが敗者復活から上がった年は敗者復活の組は出ない)
function finalMobs(year){
  const s = storyState(), m = M1_FINAL_MOBS[year]; if(!m) return [];
  const revived = !!(s.revived && s.revived[year]);
  const passed = !revived;   // 決勝に来ている=準決勝合格か敗者復活
  const mobs = semiFinalMobs(year, passed);
  return revived ? mobs : mobs.concat([m.revival]);
}

/* ---- 審査員の材料(舞台の結果から) ---- */
function judgeFeatures(res){
  const d = (res && res.detail) || {};
  const parts = d.parts || [];
  const mid = parts.filter(p => p.kind !== "ツカミ" && p.kind !== "オチ");   // 比率の分母はツカミとオチを除いた7枚(§7.2)
  const color = {};
  Object.keys(JUDGE_COLOR_TAGS).forEach(c => {
    const n = mid.filter(p => JUDGE_COLOR_TAGS[c].some(([k, t]) => p.kind === k && p.tag === t)).length;
    color[c] = mid.length ? n / mid.length : 0;
  });
  const c = (res && res.counts) || {};
  const tot = (c.perfect || 0) + (c.good || 0) + (c.bad || 0) + (c.miss || 0);
  return {
    style: (res && res.style) || "shab",
    color,
    comboN: typeof d.comboN === "number" ? d.comboN : ((res && res.combos) || []).length,
    tegotae: parts.reduce((s, p) => s + (p.pow || 0), 0),   // 手応え=9枚の威力の合計(SCORING §1)
    perfect: tot ? (c.perfect || 0) / tot : 0,              // 技術=Perfect率
    abil: d.abil || S.abil || {},                           // 能力=舞台で使った実効能力(特殊能力こみ)
    tsukkomi: parts.filter(p => p.kind === "ツッコミ").length,   // ツッコミの札の数(演芸GPの新橋の一言だけに使う。点には使わない)
  };
}
// 1軸の加減点(SCORING §7.2・構成の式は2026-12-16ユーザー承認)
function judgeAxisValue(ax, f){
  const c1 = v => clamp(v, -1, 1);
  switch(ax.k){
    case "form":  return (f.style === ax.f ? 1 : -1) * ax.w;
    case "color": return c1(((f.color[ax.c] || 0) - 0.5) * 2) * ax.w;
    case "combo": return c1((f.comboN - 2) / 2) * ax.w;
    case "pow":   return c1((f.tegotae - 55) / 25) * ax.w;
    case "abil":  return c1(((f.abil[ax.a] || 0) - 50) / 50) * ax.w;
    case "tech":  return c1((f.perfect - 0.5) * 2) * ax.w;
    case "rand":  return (Math.random() * 2 - 1) * ax.w;
  }
  return 0;
}
// 審査員の一言(審-01): 加減点の絶対値がいちばん大きい軸の向き。ほぼ0でもそのまま出す
function judgeLineFor(j, label, plus){
  const tbl = (SCRIPTS_DATA && SCRIPTS_DATA["審-01"] && SCRIPTS_DATA["審-01"].lines) || [];
  const row = tbl.find(r => r.judge === j.name && r.axis === label);
  return row ? (plus ? row.plus : row.minus) : "";
}
// 1人の審査員の採点: 持ち点 = 出来 + 加減点(SCORING §7.1)。raw=天井なしの値(最終決戦の比較用)
function judgeEval(j, deki, f){
  const axes = j.axes.map(ax => ({ax, v: judgeAxisValue(ax, f)}));
  const adj = axes.reduce((s, a) => s + a.v, 0);
  let top = axes[0];
  axes.forEach(a => { if(Math.abs(a.v) > Math.abs(top.v)) top = a; });
  return {id: j.id, name: j.name, short: j.short || j.name, adj, raw: deki + adj,
          pts: clamp(Math.round(deki + adj), 0, FINAL_VALUES.cap),
          line: top.ax.label ? judgeLineFor(j, top.ax.label, top.v >= 0) : ""};
}
function judgeById(id){ return JUDGE_POOL.find(j => j.id === id); }

/* ---- 今年の審査員5人(毎年プールからランダム。発表順=並び順) ---- */
function ensureJudges(year){
  const s = storyState();
  if(!s.judges) s.judges = {};
  if(!s.judges[year] || s.judges[year].length !== 5){
    const ids = JUDGE_POOL.map(j => j.id);
    for(let i = ids.length - 1; i > 0; i--){ const k = rint(0, i); [ids[i], ids[k]] = [ids[k], ids[i]]; }
    s.judges[year] = ids.slice(0, 5);
  }
  return s.judges[year].map(judgeById);
}
// S-23 ③ の分岐: しゃべくり寄り(朝日・鵠沼)とコント寄り(綿貫・北村)の人数
function judgesLean(judges){
  const sh = judges.filter(j => j.lean === "shab").length, ko = judges.filter(j => j.lean === "konto").length;
  return sh > ko ? "shab" : ko > sh ? "konto" : "even";
}

function shuffled(a){ const b = a.slice(); for(let i = b.length - 1; i > 0; i--){ const k = rint(0, i); [b[i], b[k]] = [b[k], b[i]]; } return b; }
function rivalTotal(lo, hi){
  const str = rint(lo, hi); let t = 0;
  for(let k = 0; k < 5; k++) t += Math.min(FINAL_VALUES.cap, str + rint(-FINAL_VALUES.jitter, FINAL_VALUES.jitter));
  return t;
}
// 順位(合計の高い順)。同点はファーストラウンドを作ったときに振った乱数で並べる(SCORING §7.6に定めがないため)
function rankGroups(groups){ return groups.slice().sort((a, b) => (b.total - a.total) || (b.tb - a.tb)); }

/* ---- 決勝ファーストラウンド(SCORING §7.6) ----
   プレイヤー=審査員5人の採点。ライバル=審査員の好みを通さず合計を乱数で直接作る(プレイヤーの点は見ない)。
   例外: 3年目=平成レトロが4位以下なら3位+1点まで足す / 2年目=平成レトロは必ずプレイヤーより上・プレイヤーは4位以下 */
function finalFirstRound(year, deki, f){
  const judges = ensureJudges(year);
  const pj = judges.map(j => judgeEval(j, deki, f));
  const player = {name: duoName(), player: true, judges: pj, total: pj.reduce((s, x) => s + x.pts, 0), tb: Math.random()};
  const retro = {name: "平成レトロ", retro: true, total: rivalTotal(FINAL_VALUES.retro1[0], FINAL_VALUES.retro1[1]), tb: Math.random()};
  const mobs = finalMobs(year).map(n => ({name: n, total: rivalTotal(FINAL_VALUES.mob[0], FINAL_VALUES.mob[1]), tb: Math.random()}));
  // 出順(01 §6.3): 平成レトロがトップバッター。主人公たちは3年目=ラスト・2年目=2番手。演出だけ
  const order = year === 2 ? [retro, player].concat(shuffled(mobs)) : [retro].concat(shuffled(mobs), [player]);
  if(year === 3){
    const r = rankGroups(order);
    if(r.indexOf(retro) >= 3) retro.total = r[2].total + 1;            // 必ず最終決戦に残る(04 §2.9)
  } else {
    // 合計の上限は5×99=495。主人公たちが495近くを取ったときは足した点も495で止め、同点は主人公たちが下・平成レトロが上に並べる
    const MAXT = 5 * FINAL_VALUES.cap;
    player.tb = -1; retro.tb = 2;
    if(retro.total <= player.total) retro.total = Math.min(MAXT, player.total + rint(1, 10));   // 平成レトロは必ず上
    const above = () => order.filter(g => g !== player && (g.total > player.total)).length;
    let need = 3 - above();
    if(need > 0){                                                       // 3位以内なら上の組(モブ)に点を足して4位にする
      const cand = rankGroups(mobs.filter(g => g.total <= player.total));
      for(let i = 0; i < need && i < cand.length; i++) cand[i].total = Math.min(MAXT, player.total + (need - i));
      const topMob = Math.max.apply(null, mobs.map(g => g.total));
      if(topMob >= retro.total) retro.total = Math.min(MAXT, topMob + 1);   // 平成レトロは1位のまま
    }
  }
  const ranked = rankGroups(order);
  ranked.forEach((g, i) => { g.rank = i + 1; });
  return {year, judges: judges.map(j => j.id), order, player, retro};
}

/* ---- 3年目 最終決戦(SCORING §7.6): 審査員ごとに点の高い組へ1票。3組目のモブは0票固定 ---- */
function finalVote(year, deki2, f2, fr){
  const judges = ensureJudges(year);
  const str = rint(FINAL_VALUES.retro2[0], FINAL_VALUES.retro2[1]);
  const votes = judges.map(j => {
    const p = judgeEval(j, deki2, f2).raw;
    const r = str + rint(-FINAL_VALUES.jitter, FINAL_VALUES.jitter);
    const toPlayer = p > r || (p === r && fr.player.total > fr.retro.total);   // 同点はファーストラウンドの合計が高い組へ
    return {id: j.id, name: j.name, short: j.short || j.name, to: toPlayer ? "player" : "retro"};
  });
  const n = votes.filter(v => v.to === "player").length;
  return {votes, playerVotes: n, won: n >= 3};
}

/* ---- 演芸GP(S-10): 1人ずつ ○(持ち点33以上)か△。○が3つ以上で優勝(ライバルの点は作らない) ----
   ok=○か / axis・fit=一言を選ぶ材料。好みの加減点がいちばん大きい軸と、それが好みどおりか。
   ツッコミの札が無いネタでは、ツッコミの一言にしない(点の付け方は同じ) */
function gpJudge(deki, f){
  const judges = GP_JUDGES.map(j => {
    const axes = j.axes.filter(ax => ax.a !== "ツッコミ" || f.tsukkomi).map(ax => ({label: ax.label || "", v: judgeAxisValue(ax, f)}));
    const top = axes.reduce((a, b) => Math.abs(b.v) > Math.abs(a.v) ? b : a), e = judgeEval(j, deki, f);
    return Object.assign(e, {ok: e.pts >= GP_MARU, axis: top.label, fit: top.v >= 0});
  });
  const maru = judges.filter(j => j.ok).length;
  return {judges, maru, win: maru >= GP_WIN};
}
