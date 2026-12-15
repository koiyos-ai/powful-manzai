/* =========================================================================
   パワフル漫才 ─ ネタのコンボ判定(ネタ構成画面と舞台で共通の、ただ1つの判定)
   正本: 03_NETA §3.5(コンボの種類と発動条件)・SCORING §6(得点への掛け方)

   2026-12-14(ユーザー指示「不具合を正本に合わせて直す。舞台側を変える」):
     以前はネタ構成画面(neta-builder の detectCombos)と舞台(manzai-play の analyzeCombos)が
     別々に判定を持っていて、次の点で食い違っていた。
       1. 舞台は種別をタグ名だけで決めていた(説明ツッコミ→フリ扱い、裏切りオチ→ボケ扱い)
       2. 緩急: ネタ構成画面は位置を問わず、舞台は「隣り合うフリ→ボケ」だけを見ていた
          (→ 2026-12-14ユーザー決定で「隣り合うフリ→ボケ」にそろえた。正本 03 §3.5.3 も変更)
       3. 起承転結: 舞台は2枚目のボケに裏切りボケを数えなかった。正本は「任意ボケ」
       4. 役満: 本格しゃべくり・演技派コント・奇想天外が舞台に無く、能力条件もどちらにも無かった
       (ほかに、舞台に「二段オチ」が無かった)
     判定をこのファイル1つにまとめ、両画面がこれを使う。もう食い違わない。

   使い方:
     const combos = NetaCombos.detect(neta, {form:"shab"|"konto", abil:{トーク:..,演技:..,大喜利:..}|null});
       neta = 演じる順のパーツ配列(空き枠は詰める)。各要素 {kind, tag, pow}
       abil = 役満の能力条件に使う能力(舞台で採点に使うのと同じ実効値)。null は「分からない」= 条件を問わない(デモ用)
     戻り値: [{name, tier:"小"|"中"|"役満", mult, inst:[[i,...],...], all}]
       inst = そのコンボの成り立たせ方(関与パーツの組)。完成が早い順。
              舞台では組ごとに判定し、Bad/シーンの出ていない組を演じ切るたびにその組のパーツへ倍率を掛ける
              (SCORING §6 Bad消滅は組ごと。各パーツは最上位の倍率だけなので、重なる組で二重には掛からない。2026-12-14ユーザー決定)。
       all  = 役満(倍率はネタ全体の全パーツに掛かる。小・中とは掛け算で両立)
   ========================================================================= */
(function(root){
  "use strict";
  // 倍率(SCORING §6・03 §3.5.1)
  const MULT = {"小": 1.10, "中": 1.25, "役満": 1.15};

  // 役満の能力条件「グレードB以上」= 70以上(03 §3.5.5。2026-12-14ユーザー決定。グレード表 03 §2.1・§3.2 の B=70 と同じ。
  // 表の旧表記「B(80)」は誤記だった)
  const YAKUMAN_ABIL_MIN = 70;

  // 種別(kind)を持たない古いデータ(舞台のサンプルネタなど)だけに使う補い。
  // タグ名が2つの種別にあるもの(説明=フリ/ツッコミ、裏切り=ボケ/オチ)は、データの kind を必ず優先する。
  const TAG_KIND = {
    "自己紹介": "ツカミ", "ギャグ": "ツカミ",
    "日常": "フリ", "説明": "フリ", "持論": "フリ", "妄想": "フリ",
    "あるある": "ボケ", "誇張": "ボケ", "裏切り": "ボケ", "動き": "ボケ", "ひねり": "ボケ",
    "直球": "ツッコミ", "例え": "ツッコミ", "ノリ": "ツッコミ", "スカシ": "ツッコミ",
    "回収": "オチ",
  };
  function kindOf(p){ return (p && (p.kind || TAG_KIND[p.tag])) || ""; }

  // 小コンボのうち「A→B」(03 §3.5.3 の1〜9)。→ は隣り合って並ぶこと(以前から両画面ともこの解釈。
  // 03 §3.5.4 で起承転結が肩透かしを「配置次第」で内包するとしているのも、→ が隣り合いであることを前提にしている)
  const PAIRS = [
    ["あるあるネタ", "フリ", "日常",     "ボケ",     "あるある"],
    ["熱弁",         "フリ", "持論",     "ボケ",     "誇張"],
    ["肩透かし",     "フリ", "説明",     "ボケ",     "裏切り"],
    ["ど真ん中",     "ボケ", "あるある", "ツッコミ", "直球"],
    ["一刀両断",     "ボケ", "誇張",     "ツッコミ", "直球"],
    ["柳に風",       "ボケ", "裏切り",   "ツッコミ", "スカシ"],
    ["言い得て妙",   "ボケ", "誇張",     "ツッコミ", "例え"],
    ["あるあるノリ", "ボケ", "あるある", "ツッコミ", "ノリ"],
    ["悪乗り",       "ボケ", "動き",     "ツッコミ", "ノリ"],
  ];
  // 役満の該当タグ(03 §3.5.5)。中間7枠(2〜8番)がすべてこのタグ
  const YAKUMAN_SETS = [
    {name: "本格しゃべくり", form: "shab",  abil: "トーク",
      tags: {"フリ": ["日常", "説明"], "ボケ": ["あるある", "誇張"], "ツッコミ": ["直球", "ノリ"]}},
    {name: "演技派コント",   form: "konto", abil: "演技",
      tags: {"フリ": ["説明", "持論"], "ボケ": ["動き", "あるある"], "ツッコミ": ["ノリ", "スカシ"]}},
    {name: "奇想天外",       form: null,    abil: "大喜利",
      tags: {"フリ": ["妄想", "持論"], "ボケ": ["ひねり", "裏切り"], "ツッコミ": ["例え", "スカシ"]}},
  ];
  const MID_KINDS = {"フリ": 1, "ボケ": 1, "ツッコミ": 1};

  // 配列 a から k 個を選ぶ組み合わせ(添字の昇順)
  function choose(a, k){
    const out = [], cur = [];
    (function rec(s){
      if(cur.length === k){ out.push(cur.slice()); return; }
      for(let i = s; i < a.length; i++){ cur.push(a[i]); rec(i + 1); cur.pop(); }
    })(0);
    return out;
  }
  // 2つの添字集合の組(それぞれ1つずつ)
  function cross(a, b){ const out = []; a.forEach(x => b.forEach(y => out.push([x, y]))); return out; }
  // 組を「完成が早い順」(最後の札が早い順。同じなら先頭が早い順)に並べ、添字は昇順にそろえる
  function sortInst(list){
    return list.map(ps => ps.slice().sort((x, y) => x - y))
      .sort((p, q) => (p[p.length - 1] - q[q.length - 1]) || cmpLex(p, q));
  }
  function cmpLex(p, q){ for(let i = 0; i < Math.min(p.length, q.length); i++){ if(p[i] !== q[i]) return p[i] - q[i]; } return p.length - q.length; }

  function detect(neta, opt){
    opt = opt || {};
    const list = (neta || []).filter(Boolean);
    const n = list.length;
    const K = i => kindOf(list[i]), T = i => list[i].tag, P = i => +list[i].pow || 0;
    const is = (i, kind, tag) => K(i) === kind && T(i) === tag;
    const idx = (kind, tag) => { const a = []; for(let i = 0; i < n; i++) if(is(i, kind, tag)) a.push(i); return a; };
    const ofKind = kind => { const a = []; for(let i = 0; i < n; i++) if(K(i) === kind) a.push(i); return a; };
    const form = opt.form === "konto" ? "konto" : "shab";
    const abilOk = name => !opt.abil || (+opt.abil[name] || 0) >= YAKUMAN_ABIL_MIN;
    const out = [];
    const add = (name, tier, inst, all) => {
      if(inst.length) out.push({name, tier, mult: MULT[tier], inst: sortInst(inst), all: !!all});
    };

    /* ---- 小コンボ(14) 03 §3.5.3 ---- */
    PAIRS.forEach(([name, k1, t1, k2, t2]) => {
      const inst = [];
      for(let i = 0; i < n - 1; i++) if(is(i, k1, t1) && is(i + 1, k2, t2)) inst.push([i, i + 1]);
      add(name, "小", inst);
    });
    // 天丼: 威力もタグも同じボケが2つ(存在型)
    { const b = ofKind("ボケ"), inst = [];
      choose(b, 2).forEach(([x, y]) => { if(T(x) === T(y) && P(x) === P(y)) inst.push([x, y]); });
      add("天丼", "小", inst); }
    // 先手必勝: ギャグツカミで、2番(ツカミの次に演じる札)がボケ
    if(n >= 2 && is(0, "ツカミ", "ギャグ") && K(1) === "ボケ") add("先手必勝", "小", [[0, 1]]);
    // 伏線回収: 説明フリ＋回収オチ(存在型)
    add("伏線回収", "小", cross(idx("フリ", "説明"), idx("オチ", "回収")));
    // 二段オチ: 裏切りボケ＋裏切りオチ(存在型)
    add("二段オチ", "小", cross(idx("ボケ", "裏切り"), idx("オチ", "裏切り")));
    // 緩急: 隣り合うフリ→ボケの威力差が5以上(2026-12-14ユーザー決定で隣り合いに。03 §3.5.3)。
    // ボケ→フリの順や、離れた位置のフリとボケは数えない。威力差は大小どちら向きでもよい
    { const inst = [];
      for(let i = 0; i < n - 1; i++) if(K(i) === "フリ" && K(i + 1) === "ボケ" && Math.abs(P(i) - P(i + 1)) >= 5) inst.push([i, i + 1]);
      add("緩急", "小", inst); }

    /* ---- 中コンボ(9) 03 §3.5.4 ---- */
    // 教科書: 日常フリ→あるあるボケ→直球ツッコミ(3枚連続)
    { const inst = [];
      for(let i = 0; i < n - 2; i++) if(is(i, "フリ", "日常") && is(i + 1, "ボケ", "あるある") && is(i + 2, "ツッコミ", "直球")) inst.push([i, i + 1, i + 2]);
      add("教科書", "中", inst); }
    // 起承転結: 説明フリ→任意ボケ→裏切りボケ→回収オチ(この順。間に別の札が入ってもよい。任意ボケは裏切りボケでもよい)
    { const inst = [], s = idx("フリ", "説明"), b = ofKind("ボケ"), u = idx("ボケ", "裏切り"), o = idx("オチ", "回収");
      s.forEach(a => b.forEach(x => { if(x <= a) return;
        u.forEach(c => { if(c <= x) return; o.forEach(d => { if(d > c) inst.push([a, x, c, d]); }); }); }));
      add("起承転結", "中", inst); }
    // 波状攻撃: 誇張ボケ→直球ツッコミ の組が2つ
    { const pr = []; for(let i = 0; i < n - 1; i++) if(is(i, "ボケ", "誇張") && is(i + 1, "ツッコミ", "直球")) pr.push([i, i + 1]);
      add("波状攻撃", "中", choose(pr, 2).map(([p, q]) => p.concat(q))); }
    // マシンガン: ボケが4枚続く
    { const inst = [];
      for(let i = 0; i <= n - 4; i++) if([0, 1, 2, 3].every(d => K(i + d) === "ボケ")) inst.push([i, i + 1, i + 2, i + 3]);
      add("マシンガン", "中", inst); }
    // 熱演(コント): 動きボケ2つ＋ノリツッコミ2つ
    if(form === "konto"){
      const inst = [];
      choose(idx("ボケ", "動き"), 2).forEach(d => choose(idx("ツッコミ", "ノリ"), 2).forEach(r => inst.push(d.concat(r))));
      add("熱演", "中", inst);
    }
    // 伏線過多: 説明フリ2つ＋回収オチ
    { const inst = [];
      choose(idx("フリ", "説明"), 2).forEach(s2 => idx("オチ", "回収").forEach(o => inst.push(s2.concat([o]))));
      add("伏線過多", "中", inst); }
    // 名人芸(しゃべくり): 例えツッコミ＋スカシツッコミ
    if(form === "shab") add("名人芸", "中", cross(idx("ツッコミ", "例え"), idx("ツッコミ", "スカシ")));
    // 掛け合い: ボケとツッコミが交互に4枚続く
    { const inst = [], bt = i => K(i) === "ボケ" || K(i) === "ツッコミ";
      for(let i = 0; i <= n - 4; i++){
        if([0, 1, 2, 3].every(d => bt(i + d)) && K(i) !== K(i + 1) && K(i + 1) !== K(i + 2) && K(i + 2) !== K(i + 3)) inst.push([i, i + 1, i + 2, i + 3]);
      }
      add("掛け合い", "中", inst); }
    // 七変化: タグの違うボケが4種類以上(成り立たせる最小の組=タグの違うボケ4枚)
    { const inst = [];
      choose(ofKind("ボケ"), 4).forEach(c => { if(new Set(c.map(T)).size === 4) inst.push(c); });
      add("七変化", "中", inst); }

    /* ---- 役満(4) 03 §3.5.5。倍率はネタ全体に掛かる ---- */
    // 尻上がり: 1番→9番の威力が完全に右肩上がり(9枚すべて)
    if(n >= 9){
      let up = true; for(let i = 1; i < n; i++) if(!(P(i) > P(i - 1))) { up = false; break; }
      if(up) add("尻上がり", "役満", [list.map((_, i) => i)], true);
    }
    // 本格しゃべくり / 演技派コント / 奇想天外: 中間7枠(2〜8番)がすべて該当タグ+能力がグレードB以上
    { const mid = []; for(let i = 0; i < n; i++) if(MID_KINDS[K(i)]) mid.push(i);
      if(mid.length === 7){
        YAKUMAN_SETS.forEach(y => {
          if(y.form && y.form !== form) return;
          if(!mid.every(i => (y.tags[K(i)] || []).includes(T(i)))) return;
          if(!abilOk(y.abil)) return;
          add(y.name, "役満", [mid], true);
        });
      } }

    return out;
  }

  // 手応え(ネタ構成画面の表示用。03 §3.3「威力の合計+コンボボーナス」・SCORING §6)
  // 各パーツの 威力 × 小中の最上位倍率(すべての組に掛ける=組ごとに加点。2026-12-14ユーザー決定) × 役満倍率(全パーツ・掛け算)。
  // リズム・能力は平均1.0とみなす
  function tegotae(neta, combos){
    const list = (neta || []).filter(Boolean);
    const local = list.map(() => 1);
    let yaku = 1;
    (combos || []).forEach(c => {
      if(c.all){ yaku *= c.mult; return; }
      c.inst.forEach(ps => ps.forEach(i => { if(c.mult > local[i]) local[i] = c.mult; }));
    });
    let t = 0;
    list.forEach((p, i) => { t += (+p.pow || 0) * local[i] * yaku; });
    return t;
  }

  const api = {detect, tegotae, kindOf, MULT, YAKUMAN_ABIL_MIN};
  root.NetaCombos = api;
  if(typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
