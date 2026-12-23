/* =========================================================================
   パワフル漫才 ─ 閉じた場面から再開する仕組み(2026-12-23ユーザー決定・ARCHITECTURE §3.4)
   コマンド・舞台の結果・週の始まりなどの「流れ」は、台本・タップ待ち・結果の札が何段もつながっている。途中で閉じても、
   開き直すと閉じた場面(その台本の頭・その札)から始まるようにする。

   やり方: 流れの始まりに、保存データの控え(snap)・乱数の種(seed)・何の流れか(kind/arg)を pm_flow に置き、
   場面を1つ終えるたびに記録(log)を足す。開き直したら控えに戻し、同じ種で同じ流れをもう一度実行して、記録にある場面を画面に出さずに
   早送りする。記録が尽きた所=閉じた場面で、ふつうの表示に戻る。乱数が同じなので、効果も抽選の結果も変わらない(二重にも入らない)。
   流れが終わる(コマンドを選ぶ画面・出番のタップ待ち・別の画面へ移る)と pm_flow を消す。

   記録の種類: {s:台本ID, c:[選んだ先], k:スキップしたか} / {t:1}=タップ待ち / {m:ボタンのid}=札のボタン
   流れの中身は FLOW_RUN(success-play.html)。success-play の本体より前に読み込む(控えを戻してからセーブを読むため)
   ========================================================================= */
const RND0 = Math.random;   // 見た目だけの乱数(文字送りの音・浮き出る文字)はこれを使う。流れの種を進めないため
const Flow = (() => {
  const KEY = "pm_flow", V = 1;
  const SNAP = ["pm_save", "pm_flags", "pm_meta", "pm_lineup", "pm_parts", "pm_abil", "pm_result", "pm_honban", "pm_ogiri", "pm_ogiri_result"];
  const BTN = new Set(["th-ok", "aw-ok", "sa-ok", "rv-ok", "fin-ok", "f1-ok", "fb-next", "slump-ok", "gp-ok", "skipres-ok", "op-play", "op-skip"]);   // 流れを進める札のボタン
  const WATCH_MS = 8000;    // 早送りがこの時間で終わらなければ打ち切る(進めなくなるのを防ぐ)
  let cur = null, idx = 0, replay = false;

  const get = k => { try{ return localStorage.getItem(k); }catch(e){ return null; } };
  const put = (k, v) => { try{ if(v === null || v === undefined) localStorage.removeItem(k); else localStorage.setItem(k, v); }catch(e){} };
  const store = () => put(KEY, JSON.stringify(cur));
  function rng(a){ a >>>= 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const stream = n => rng((cur.seed ^ Math.imul(idx + 1, 0x9E3779B1) ^ Math.imul(n, 0x85EBCA6B)) >>> 0);
  function withRnd(r, fn){ const p = Math.random; Math.random = r; try{ return fn(); } finally{ Math.random = p; } }
  const seg = fn => cur ? withRnd(stream(1), fn) : fn();   // 場面と場面の間の計算(抽選・効果)
  const live = () => document.body.classList.remove("trip");
  const upcoming = () => replay ? cur.log[idx] : null;
  function diverge(){ if(replay){ cur.log.length = idx; replay = false; store(); } }   // 記録と違う場面に来た(台本を直した後など): ここから先はふつうに進める
  function step(e){ if(replay){ idx++; if(idx >= cur.log.length) replay = false; } else { cur.log.push(e); idx++; store(); } }

  // 起動時: 途中の流れがあれば、保存データを控えに戻しておく(続きは resume)
  let pending = null;
  const qs = new URLSearchParams(location.search);
  if(qs.get("newgame") === "1") put(KEY, null);
  else if(!qs.get("script")){
    try{ const o = JSON.parse(get(KEY) || "null"); if(o && o.v === V && o.snap && Array.isArray(o.log)) pending = o; }catch(e){}
    if(pending) SNAP.forEach(k => put(k, pending.snap[k])); else put(KEY, null);
  }
  // 札のボタン: 押した記録を残し、その処理を種つきの乱数で動かす
  let clickOff = null;
  window.addEventListener("click", e => {
    const b = cur && e.target.closest && e.target.closest("#modal button[id]");
    if(!b || !BTN.has(b.id)) return;
    step({m: b.id});
    const p = Math.random; Math.random = stream(1);
    clickOff = () => { Math.random = p; clickOff = null; };
    setTimeout(() => { if(clickOff) clickOff(); }, 0);
  }, true);
  window.addEventListener("click", () => { if(clickOff) clickOff(); });

  return {
    pending: () => !!pending,
    replaying: () => replay,
    // 流れを始める。流れの中から呼ばれたら、その続きとして動かすだけ。fresh=まだ始まっていない周(S を保存しない)
    begin(kind, arg, fresh){
      if(cur){ FLOW_RUN[kind](arg || {}); return; }
      if(!fresh){ saveGame(); saveFlags(); }
      const snap = {}; SNAP.forEach(k => { snap[k] = get(k); });
      cur = {v: V, kind, arg: arg || {}, seed: Math.floor(RND0() * 4294967296), ui: flowUi(), snap, log: []}; idx = 0; replay = false;
      store(); seg(() => FLOW_RUN[kind](cur.arg));
    },
    // 起動時(台本などを読み込んだ後): 閉じた場面まで早送りする。続きがあれば true
    resume(){
      if(!pending) return false;
      cur = pending; pending = null; idx = 0; replay = cur.log.length > 0;
      if(!FLOW_RUN[cur.kind]){ cur = null; replay = false; put(KEY, null); live(); return false; }
      flowUi(cur.ui);
      const me = cur;
      setTimeout(() => { if(cur === me && replay){ diverge(); live(); Flow.end(); S.busy = false; render(); } }, WATCH_MS);
      seg(() => FLOW_RUN[cur.kind](cur.arg));
      return true;
    },
    // 流れの終わり: ここまでを保存して控えを消す
    end(){ if(!cur){ return; } saveGame(); saveFlags(); cur = null; replay = false; put(KEY, null); live(); },
    drop(){ cur = null; pending = null; replay = false; put(KEY, null); },   // 周をやめるとき(保存しない)
    // 台本: 早送りするなら、その記録を返す
    script(id){ const e = upcoming(); if(e && e.s === id) return e; diverge(); live(); return null; },
    scriptRnd(){ return cur ? stream(2) : RND0; },                            // 台本の中の抽選と効果に使う乱数
    withRnd,
    // タップ待ち: 早送りするなら true
    tap(){ const e = upcoming(); if(e && e.t) return true; diverge(); live(); return false; },
    point(e, fn){ if(!cur){ fn(); return; } step(e); seg(fn); },              // 場面を1つ終えて次へ
    // 札を出した直後
    modal(){
      const e = upcoming();
      if(!e || !e.m){ diverge(); live(); return; }
      setTimeout(() => { const n = upcoming(), b = n && n.m && document.querySelector("#modal #" + n.m); if(b) b.click(); }, 0);
    },
  };
})();
