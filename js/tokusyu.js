/* =========================================================================
   パワフル漫才 ─ 特殊能力(03_NETA §2.3・値はすべて仮=PARAMS §8)
   能力の表と、「どれが効いているか」のただ1つの判定。育成・ネタ構成・舞台の3画面で同じものを使う。
   localStorage・セーブには触れない(持っている能力の配列=S.tokusyu は呼び出し側が渡す)。

   名前の頭の印: ◯=青 / ◎=金 / ✕=赤。効くのは漫才中だけで、育成画面の能力や威力の数字は変わらない。
   効果   abil:{能力:±}=基礎能力 / all:±=全能力 / pop:±=人気(開始温度にだけ効く) / pow:[±, 種別, 性質?]=その札の威力
   条件   on: form=形式 / boke2=同じ性質のボケ2つ以上 / tsu=ツッコミの数 / card=どれかの札がある / hot=温度がこれ以上 / cold=温度がこれ未満 /
              from=何番目の札から / place=場所(theater / m1=MIグランプリの予選・敗者復活・決勝 / final=MIグランプリ決勝) / trust=信頼度がこれ以上 /
              debt=資金がマイナス / tired=体力がこれ以下 / after=前の出番でスベった
   ========================================================================= */
(function(root){
  "use strict";
  // [名前, 効果, 条件, ステータス画面の説明]
  const LIST = [
    ["◯しゃべくり",       {abil:{"トーク":5}},     {form:"shab"},   "しゃべくりのとき、トークが上がる"],
    ["◯コント師",         {abil:{"演技":5}},       {form:"konto"},  "コントのとき、演技が上がる"],
    ["◯天丼",             {abil:{"ボケ":5}},       {boke2:1},       "同じ性質のボケを2つ以上入れると、ボケが上がる"],
    ["◯ツッコミ上手",     {abil:{"ツッコミ":5}},   {tsu:3},         "ツッコミを3つ以上入れると、ツッコミが上がる"],
    ["◯ひらめき",         {abil:{"大喜利":5}},     {card:[["フリ","妄想"],["ボケ","ひねり"]]}, "妄想のフリか、ひねりのボケを入れると、大喜利が上がる"],
    ["◯客いじり",         {abil:{"ボケ":5}},       {hot:75},        "会場が盛り上がっている間、ボケが上がる"],
    ["◯逆境",             {abil:{"大喜利":5}},     {cold:30},       "会場が冷えている間、大喜利が上がる"],
    ["◯つかみ",           {pop:5},                 {},              "会場が少し温まった状態から始まる"],
    ["◯ホーム",           {pop:5},                 {place:"theater"}, "劇場出番は、会場が少し温まった状態から始まる"],
    ["◯大舞台",           {pop:5},                 {place:"final"}, "MIグランプリの決勝は、会場が少し温まった状態から始まる"],
    ["◯本番に強い",       {abil:{"ボケ":5}},       {place:"m1"},    "MIグランプリの予選と決勝で、ボケが上がる"],
    ["◯あうん",           {all:3},                 {trust:70},      "相方信頼度が70以上のとき、全部の能力が少し上がる"],
    ["◯ハングリー",       {abil:{"大喜利":5}},     {debt:1},        "資金がマイナスのとき、大喜利が上がる"],
    ["◯スベリ耐性",       {abil:{"ボケ":5}},       {after:1},       "スベった次の舞台で、ボケが上がる"],
    ["◯第一声",           {pow:[0.3,"ツカミ"]},    {}, "ツカミの威力が上がる"],
    ["◯世間話",           {pow:[0.3,"フリ","日常"]},     {}, "日常のフリの威力が上がる"],
    ["◯段取り上手",       {pow:[0.3,"フリ","説明"]},     {}, "説明のフリの威力が上がる"],
    ["◯屁理屈",           {pow:[0.3,"フリ","持論"]},     {}, "持論のフリの威力が上がる"],
    ["◯妄想族",           {pow:[0.3,"フリ","妄想"]},     {}, "妄想のフリの威力が上がる"],
    ["◯あるあるハンター", {pow:[0.3,"ボケ","あるある"]}, {}, "あるあるのボケの威力が上がる"],
    ["◯大風呂敷",         {pow:[0.3,"ボケ","誇張"]},     {}, "誇張のボケの威力が上がる"],
    ["◯どんでん返し",     {pow:[0.3,"ボケ","裏切り"]},   {}, "裏切りのボケの威力が上がる"],
    ["◯体当たり",         {pow:[0.3,"ボケ","動き"]},     {}, "動きのボケの威力が上がる"],
    ["◯ひねくれ者",       {pow:[0.3,"ボケ","ひねり"]},   {}, "ひねりのボケの威力が上がる"],
    ["◯豪速球",           {pow:[0.3,"ツッコミ","直球"]}, {}, "直球のツッコミの威力が上がる"],
    ["◯例えの引き出し",   {pow:[0.3,"ツッコミ","例え"]}, {}, "例えのツッコミの威力が上がる"],
    ["◯ノリがいい",       {pow:[0.3,"ツッコミ","ノリ"]}, {}, "ノリのツッコミの威力が上がる"],
    ["◯解説者",           {pow:[0.3,"ツッコミ","説明"]}, {}, "説明のツッコミの威力が上がる"],
    ["◯塩対応",           {pow:[0.3,"ツッコミ","スカシ"]}, {}, "スカシのツッコミの威力が上がる"],
    ["◯オチ職人",         {pow:[0.3,"オチ"]},      {}, "オチの威力が上がる"],
    ["◎しゃべくりの神",   {abil:{"トーク":20}},    {form:"shab"},   "しゃべくりのとき、トークが大きく上がる"],
    ["◎憑依",             {abil:{"演技":20}},      {form:"konto"},  "コントのとき、演技が大きく上がる"],
    ["◎会場ジャック",     {pop:20},                {},              "会場が温まった状態から始まる"],
    ["◎伝説のネタ",       {pow:[1,"オチ"]},        {},              "オチの威力が大きく上がる"],
    ["◎ボケの怪物",       {pow:[0.5,"ボケ"]},      {},              "ボケ全部の威力が上がる"],
    ["◎ツッコミの鬼",     {pow:[0.5,"ツッコミ"]},  {},              "ツッコミ全部の威力が上がる"],
    ["◎一心同体",         {all:10},                {},              "全部の能力が大きく上がる"],
    ["✕テンパり",         {abil:{"ツッコミ":-5}},  {place:"m1"},    "MIグランプリの予選と決勝で、ツッコミが下がる"],
    ["✕スロースターター", {pop:-5},                {},              "会場が少し冷えた状態から始まる"],
    ["✕二日酔い",         {abil:{"大喜利":-5}},    {tired:30},      "体力が30以下のとき、大喜利が下がる"],
    ["✕時間オーバー",     {abil:{"ボケ":-5}},      {from:6},        "ネタの後半で、ボケが下がる"],
    ["✕棒読み",           {abil:{"演技":-5}},      {form:"konto"},  "コントのとき、演技が下がる"],
    ["✕入りが弱い",       {pow:[-0.3,"ツカミ"]},   {}, "ツカミの威力が下がる"],
    ["✕声が小さい",       {pow:[-0.3,"ツッコミ","直球"]}, {}, "直球のツッコミの威力が下がる"],
    ["✕尻すぼみ",         {pow:[-0.3,"オチ"]},     {}, "オチの威力が下がる"],
  ].map(([name, fx, on, desc]) => ({name, fx, on, desc, color: {"◯":"blue", "◎":"gold", "✕":"red"}[name[0]]}));
  const T = {}; LIST.forEach(t => { T[t.name] = t; });
  // 金 → 元になる青(金のイベントで、青を持っていれば金に変わる。持っていなければ青を習得)
  const BASE = {"◎しゃべくりの神":"◯しゃべくり", "◎憑依":"◯コント師", "◎会場ジャック":"◯つかみ", "◎伝説のネタ":"◯オチ職人",
                "◎ボケの怪物":"◯天丼", "◎ツッコミの鬼":"◯ツッコミ上手", "◎一心同体":"◯あうん"};
  // 赤 → 逆の青(青を取ると赤が消える。青かその金を持っていれば、赤は身につかない)
  const OPP = {"✕テンパり":"◯本番に強い", "✕スロースターター":"◯つかみ", "✕棒読み":"◯コント師", "✕入りが弱い":"◯第一声",
               "✕声が小さい":"◯豪速球", "✕尻すぼみ":"◯オチ職人", "✕時間オーバー":"◯段取り上手", "✕二日酔い":"◯逆境"};
  // 汎用イベント(日-54・日-55)でもらえるもの
  const POOL = {blue: ["◯屁理屈", "◯ノリがいい", "◯例えの引き出し", "◯大舞台", "◯塩対応", "◯客いじり"],
                red: ["✕スロースターター", "✕入りが弱い", "✕尻すぼみ"]};
  const AUN = "◯あうん";   // 信頼度が初めて70に届いたときだけ身につく(汎用の「ほかの能力」には入れない)

  const goldOf = blue => Object.keys(BASE).find(g => BASE[g] === blue);
  // 青を(その金の形でも)持っているか
  const hasBlue = (have, blue) => have.includes(blue) || have.includes(goldOf(blue));
  // いま身につけられるか
  function can(have, name){
    const c = T[name].color;
    if(c === "blue") return !hasBlue(have, name);
    return !have.includes(name) && !(c === "red" && hasBlue(have, OPP[name]));
  }
  // name を身につける。have(配列)を書きかえて {got:身についた名前|null, lost:消えた赤|null} を返す
  function gain(have, name){
    const base = BASE[name];
    if(base && !have.includes(name)){
      const i = have.indexOf(base);
      if(i >= 0){ have[i] = name; return {got: name, lost: null}; }
      return gain(have, base);
    }
    if(!can(have, name)) return {got: null, lost: null};
    have.push(name);
    const r = have.findIndex(n => OPP[n] === name);
    return {got: name, lost: r >= 0 ? have.splice(r, 1)[0] : null};
  }
  // 汎用イベントで選ぶ1つ(color = blue / red)。取り尽くしていたら、同じ色の、まだ持っていないほかの能力から
  function pick(have, color){
    let l = POOL[color].filter(n => can(have, n));
    if(!l.length) l = LIST.filter(t => t.color === color && t.name !== AUN && can(have, t.name)).map(t => t.name);
    return l.length ? l[Math.floor(Math.random() * l.length)] : null;
  }

  // 条件。env = {form, neta, place, trust, hp, debt, after}。live = {temp, n(何番目の札か)} … 演じている途中だけ。
  // live を渡さないとき(役満の能力条件・審査員の好み)は、途中で効いたり切れたりするもの(客いじり・逆境・時間オーバー)は入れない
  function on(t, env, live){
    const c = t.on, neta = env.neta || [], kind = k => neta.filter(p => p.kind === k);
    if((c.hot || c.cold || c.from) && !live) return false;
    return (!c.form || env.form === c.form)
      && (!c.boke2 || kind("ボケ").some((p, i, a) => a.findIndex(q => q.tag === p.tag) < i))
      && (!c.tsu || kind("ツッコミ").length >= c.tsu)
      && (!c.card || neta.some(p => c.card.some(([k, g]) => p.kind === k && p.tag === g)))
      && (!c.hot || live.temp >= c.hot) && (!c.cold || live.temp < c.cold) && (!c.from || live.n >= c.from)
      && (!c.place || env.place === c.place || (c.place === "m1" && env.place === "final"))
      && (!c.trust || env.trust >= c.trust) && (!c.debt || !!env.debt) && (!c.tired || env.hp <= c.tired) && (!c.after || !!env.after);
  }
  const sum = (have, env, live, f) => (have || []).reduce((s, n) => s + (T[n] && on(T[n], env, live) ? f(T[n].fx) : 0), 0);
  // 基礎能力の増減
  const abil = (have, name, env, live) => sum(have, env, live, fx => ((fx.abil && fx.abil[name]) || 0) + (fx.all || 0));
  // 5つの能力の実効値(表示値 + 特殊能力。100を超えてよい)
  function abils(base, have, env){ const o = {}; ["ボケ","ツッコミ","大喜利","トーク","演技"].forEach(k => { o[k] = (base[k] || 0) + abil(have, k, env); }); return o; }
  // 人気の増減(開始温度の計算だけに使う)
  const pop = (have, env) => sum(have, env, null, fx => fx.pop || 0);
  // 札の威力の増減(採点だけ。画面の威力・コンボの判定・手応えには入れない)
  const pow = (have, card, env) => sum(have, env, null, fx => fx.pow && fx.pow[1] === card.kind && (!fx.pow[2] || fx.pow[2] === card.tag) ? fx.pow[0] : 0);

  // 舞台で名前を出す所(カットイン・02 §4.11)。have のうち、この舞台で効くものを [{name, from, hits(何番目の札か), live}] で返す。
  // from=名前を出す札(0から。-1=出てきたとき)。いちばん強く効く札の1枚目。w(札, 能力名)=その能力がその札の点に効く重み
  function cues(have, env, w){
    const neta = env.neta || [];
    return (have || []).map(n => T[n]).filter(t => t && on(t, env, {temp: t.on.hot || 0, n: 99})).map(t => {
      const {fx, on: c} = t;
      if(fx.pop) return {name: t.name, from: -1, hits: () => false};
      const v = neta.map((p, i) => c.from && i + 1 < c.from ? 0 : fx.pow ? +(fx.pow[1] === p.kind && (!fx.pow[2] || fx.pow[2] === p.tag)) : fx.all ? 1 : Math.max(...Object.keys(fx.abil).map(k => w(p, k)), 0));
      const main = neta.map((p, i) => v[i] && (c.boke2 ? p.kind === "ボケ" && neta.slice(0, i).some(q => q.kind === "ボケ" && q.tag === p.tag)   // 天丼は、同じ性質の2つ目
        : c.tsu ? p.kind === "ツッコミ" : c.card ? c.card.some(([k, g]) => p.kind === k && p.tag === g) : c.hot || c.cold || v[i] === Math.max(...v)));
      const from = main.findIndex(x => x);
      return {name: t.name, from, hits: i => v[i] > 0, live: l => on(t, env, l)};
    }).filter(x => x.from >= 0 || !!T[x.name].fx.pop);
  }

  root.Tokusyu = {LIST, T, BASE, OPP, POOL, AUN, can, gain, pick, abil, abils, pop, pow, cues};
})(typeof window !== "undefined" ? window : globalThis);
