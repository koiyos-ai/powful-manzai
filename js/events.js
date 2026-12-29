/* =========================================================================
   パワフル漫才 ─ イベントエンジン(抽選器) P1-04
   参照: ARCHITECTURE.md §4.2(起き方の正本) / PARAMS.md §7・§13 / EVENTS.md(イベント索引)

   設計方針(scenario.jsと同じ):
   - localStorage / pm_save / グローバルS には一切直接触れない。
     イベント定義(data/events.json)と状態(S, flags)は呼び出し側が渡す。
   - 本エンジンは「候補の絞り込み+重み付き抽選」だけを行う。台本再生・seen記録・
     効果適用・週ごとの流れはすべて呼び出し側(success-play.html)の責務。

   起き方(2026-12-13 ユーザー決定。ARCHITECTURE §4.2・PARAMS §7):
   - 毎週、週の始まりに85%で「今週はイベントあり」(EVENT_WEEK)。
   - イベントありの週は、週を使うコマンドの後に、まずそのコマンドに結びつくイベント(cmd:*)を
     30%(LINKED)で抽選。外れたら、コマンドの通常の結果の後にランダムイベント(random)。
     固定シナリオ(S-xx・テレビ初出演)がある週は、どちらも起こさない(2026-12-21・22ユーザー決定)。
   - 劇場イベントは劇場出番のたびに100%(theater-pre / theater-post から完全ランダムに1本。
     条件つき theater-cond は優先。劇-02は2026-12-19から theater-post に入り、スべった日だけ同じ重みで抽選)。
     固定シナリオがある回は起きない。同じ週の数には入れない。
   ========================================================================= */
(function(global){
  "use strict";

  var RATES = {
    EVENT_WEEK: 0.85,   // 今週はイベントあり(実機プレイで見直す可能性あり)
    LINKED:     0.30    // コマンドに結びつくイベントの抽選
  };

  // cond評価。env = { flags:{seen,vars}, honbanToday:bool } (呼び出し側が渡す)
  //   minPop/maxPop, minTrust/maxTrust, minMoney/maxMoney, minTurn/maxTurn, kontoUnlocked(bool),
  //   seen(このイベントIDを見たあと), noHonban(劇場出番・MIグランプリのない週),
  //   verdict(その日の劇場評価。"suberi"), minSuberiStreak(「スべった…」の連続回数),
  //   comboLeft(まだ名前の開いていないコンボがある。"中" などの段か、コンボの名前),
  //   judged(2年目の決勝に進出し、その審査員にこの人がいた3年目。審査員のID),
  //   noVar(台本に入れる言葉がまだ無い。例: 特殊能力が身につかなかったときに、その1行を飛ばす)
  function condOk(cond, S, env){
    if(!cond) return true;
    env = env || {};
    var st = (S && S.story) || {};
    for(var k in cond){
      var v=cond[k];
      switch(k){
        case "minPop":   if(!S || (S.pop|0)   < v) return false; break;
        case "maxPop":   if(!S || (S.pop|0)   > v) return false; break;
        case "minTrust": if(!S || (S.trust|0) < v) return false; break;
        case "maxTrust": if(!S || (S.trust|0) > v) return false; break;
        case "minMoney": if(!S || (S.money||0) < v) return false; break;
        case "maxMoney": if(!S || (S.money||0) > v) return false; break;
        case "minTurn":  if(!S || (S.turn|0)  < v) return false; break;
        case "maxTurn":  if(!S || (S.turn|0)  > v) return false; break;
        case "kontoUnlocked": if(!S || !!S.kontoUnlocked !== !!v) return false; break;
        case "seen": { var seen=(env.flags&&env.flags.seen)||{}; if(!seen[v]) return false; break; }
        case "noHonban": if(!!env.honbanToday === !!v) return false; break;
        case "verdict": if(st.lastVerdict !== v) return false; break;
        case "judged": if(!env.judgedBy || !env.judgedBy(v)) return false; break;
        case "comboLeft": if(!env.comboLeft || !env.comboLeft(v)) return false; break;
        case "noVar": { var vars=(env.flags&&env.flags.vars)||{}; if(vars[v]) return false; break; }
        case "minSuberiStreak": if((st.suberiStreak|0) < v) return false; break;
        default:
          console.warn("[events] 未知のcondキー(真扱い):", k);
      }
    }
    return true;
  }

  // 候補の一覧(重みつき)。pools は1つの名前か配列。env.exclude(ev) が真のものは除く
  function candidates(pools, S, flags, events, env){
    if(!events) return [];
    if(!Array.isArray(pools)) pools=[pools];
    env = env || {}; if(!env.flags) env.flags = flags;
    var seen=(flags&&flags.seen)||{};
    var out=[];
    for(var id in events){
      var ev=events[id];
      if(!ev || pools.indexOf(ev.pool)<0) continue;
      if(ev.once && seen[ev.id||id]) continue;
      if(!condOk(ev.cond, S, env)) continue;
      if(env.exclude && env.exclude(ev)) continue;
      var w=(typeof ev.weight==="number" && ev.weight>0)?ev.weight:10;
      out.push({ev:ev,w:w});
    }
    return out;
  }

  /**
   * プール一致→cond真→once未消化 の候補から重み付き抽選で1件返す。候補が無ければnull。
   * @param {string|string[]} pool - "random" / "cmd:asobi" / ["theater-pre","theater-post"] 等
   * @param {object} S       - 育成状態(読み取りのみ)
   * @param {object} flags   - pm_flags相当 { seen:{}, vars:{} }。onceの消化判定に seen[イベントid] を使う
   * @param {object} events  - data/events.json の中身(id→定義)
   * @param {object} env     - { honbanToday, exclude(ev) }(任意)
   * @returns {object|null}  - 当選したイベント定義
   */
  function pickEvent(pool, S, flags, events, env){
    var cands=candidates(pool, S, flags, events, env), total=0;
    for(var i=0;i<cands.length;i++) total+=cands[i].w;
    if(!cands.length) return null;
    var r=Math.random()*total;
    for(var j=0;j<cands.length;j++){
      r-=cands[j].w;
      if(r<0) return cands[j].ev;
    }
    return cands[cands.length-1].ev;
  }

  // 条件つきの劇場イベント(theater-cond): prio の小さい順に条件と確率(chance)を見て、最初に当たった1本
  function pickConditional(pool, S, flags, events, env){
    var cands=candidates(pool, S, flags, events, env).map(function(c){ return c.ev; });
    cands.sort(function(a,b){ return (a.prio||0)-(b.prio||0); });
    for(var i=0;i<cands.length;i++){
      var ch=(typeof cands[i].chance==="number")?cands[i].chance:1;
      if(Math.random()<ch) return cands[i];
    }
    return null;
  }

  global.EventEngine = { RATES:RATES, condOk:condOk, candidates:candidates, pickEvent:pickEvent, pickConditional:pickConditional };
})(this);
