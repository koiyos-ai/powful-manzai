/* =========================================================================
   漫才の頂き ─ シナリオエンジン(紙芝居再生機)
   参照: ARCHITECTURE.md §4.1(データ形式・step語彙が正本) / PLAYBOOK.md P1-02

   設計方針(重要・Godot移植を見据える):
   - このファイルは localStorage / pm_save / グローバル S に一切直接触れない。
     状態は必ず呼び出し側(success-play.html等)が ctx 経由で渡す。
     ctx = { S, flags, applyEff(effObj), unlock(key), cond(condObj)? }
       - S:      画面側の状態オブジェクト(読み取り専用の想定。書き換えは applyEff 経由)
       - flags:  { seen:{}, vars:{} } 相当(pm_flags)。{player}展開に vars.playerName を使う
       - applyEff(effObj): eff stepの中身をそのまま渡す。適用は呼び出し側の責務
       - unlock(key): unlock stepのkeyをそのまま渡す。記録方法は呼び出し側の責務
       - cond(condObj): (任意)when step・選択肢のcondの判定。無ければエンジン内の簡易判定を使う
   - 呼び出し側は charas(キャラ画像レジストリ)・DOM描画・演出タイミングも本エンジンには持ち込まず、
     本エンジンが提供する「今どのstepで何を表示すべきか」というコールバックに従って描画する。
   ========================================================================= */

(function(global){
  "use strict";

  // ---- step語彙(ARCHITECTURE §4.1): bg / chara / hide / say / choice / label / jump / eff / unlock / wait / roll / when / panel / phone / faces / act / ask ----
  //   roll : {roll:[{w,goto},...]}         重みつきの抽選で goto のラベルへ(イベントの確率分岐。2026-12-13)
  //   when : {when:{条件}, goto}            条件が真なら goto へ、偽なら次のstepへ
  //   choice の各選択肢に cond:{条件} があれば、偽のものは出さない(例: 手持ちの資金が足りない)
  //   条件は ctx.cond(cond) があればそれで判定、無ければ下の簡易判定(minPop/maxPop/minMoney/maxMoney/minTrust/maxTrust)

  function condTrue(cond, ctx){
    if(!cond) return true;
    if(ctx && typeof ctx.cond==="function") return !!ctx.cond(cond);
    const S = (ctx && ctx.S) || {};
    for(const k in cond){
      const v = cond[k];
      if(k==="minPop"   && !((S.pop||0)   >= v)) return false;
      if(k==="maxPop"   && !((S.pop||0)   <= v)) return false;
      if(k==="minMoney" && !((S.money||0) >= v)) return false;
      if(k==="maxMoney" && !((S.money||0) <= v)) return false;
      if(k==="minTrust" && !((S.trust||0) >= v)) return false;
      if(k==="maxTrust" && !((S.trust||0) <= v)) return false;
    }
    return true;
  }

  // {player} 等のプレースホルダをctx.flags.vars展開する。playerNameが無ければ「主人公」既定値。
  // {player} 以外の {名前} は ctx.flags.vars[名前] があれば展開する(例: ス-01の {能力名}。2026-12-13)。無ければそのまま
  function expandPlaceholders(text, ctx){
    if(typeof text!=="string") return text;
    const vars = (ctx && ctx.flags && ctx.flags.vars) || {};
    return text.replace(/\{player\}/g, vars.playerName || "主人公")
      .replace(/\{([^{}\s]+)\}/g, (m, k)=> (vars[k]!==undefined && vars[k]!==null) ? String(vars[k]) : m);
  }

  // labelの位置indexを事前に索引化(jump/choiceのgoto解決用)
  function buildLabelIndex(steps){
    const idx={};
    steps.forEach((st,i)=>{ if(st.label!==undefined) idx[st.label]=i; });
    return idx;
  }

  /**
   * 台本を再生する。
   * @param {string} id           - scripts.json のトップレベルキー
   * @param {object} scriptData   - fetch済みの scripts.json 全体(id→台本)、または単一台本オブジェクト
   * @param {object} ctx          - {S, flags, applyEff, unlock, cond}
   * @param {function} onEnd      - 再生終了時に呼ばれる(引数なし)
   * @param {object} view         - 描画コールバック群(呼び出し側=UI実装)
   *   view.onBg(bgId, once)                  背景切替。once=この台詞の間だけ(次の台詞の onPage で元の背景に戻す)
   *   view.onPage()                          台詞のページが変わる合図(1ページだけの背景とキャラOFFを戻す。台詞の前に呼ぶ・2027-01-01)
   *   view.onLook({off, place})              表情・ポーズ決めページで決めたキャラOFF(この台詞の間だけ)と配置({キャラ: 横位置%}。次に動かすか、人が出入りするまで)。立ち絵がそろった後に呼ぶ
   *   view.onChara(charaId, face, pos)       立ち絵表示/差替
   *   view.onHide(charaId|"all")             立ち絵を隠す
   *   view.onPanel(panel|null)               画面上部のパネル(S-23 審査員: {row:[id…]}=横一列 / {up:id}=アップ / null=消す)
   *   view.onPhone({chara,bg,face?}|null)    電話の相手を画面の右4割に、その場所の背景で出す(左6割は今の背景と立ち絵)/ null=戻す
   *     panel / phone は台詞の step のキーとして付く(step を増やさない=表情・ポーズ決めの記録の位置をずらさない)。台詞の前に呼ぶ
   *   view.onAct(act, done) / onActCancel()  step に付いた短い動き(act={solo,face,poses,ms})。done() で step の実行へ進む(2026-12-20)
   *   view.onFaces({キャラ: 表情})            表情・ポーズ決めページで確定した表情(台詞の step.faces。台詞の前に呼ぶ・2026-12-20)
   *   view.onSay(speakerName, text, face, done, step) 台詞窓表示。文字送り完了でdone()を呼ぶこと(step.fx=演出文字の行)
   *   view.onChoice(options, choose)         選択肢表示。optionsは[{label,goto}]。選んだら choose(goto) を呼ぶ
   *   view.onAsk(key, done)                  プレイヤーに名前を決めてもらう(ask step。S-25 のコンビ名)。決まったら done()
   *   view.onWait(ms, done)                  待機。doneで再開
   *   view.onEnd()                           オーバーレイを閉じる等の後始末(onEndと別に呼ばれる)
   *
   * タップ仕様(ユーザー確定・厳守・2段階):
   *   1. 文字送り中に画面をタップ → 即全文表示のみ行い、stepは進めない
   *   2. 全文表示済みで画面をタップ → 次のstepへ進む
   *   3. 選択肢表示中は選択肢ボタンのみが反応し、画面タップでは進めない
   * 実装は本関数が返すハンドルの handle.onTap() で表現する。文字送りの実体(タイマー等)はUI側の
   * typeText相当が持つため、エンジンは内部状態(tapState)に応じて「即全文表示させる(view.onSkip)」か
   * 「次stepへ進む」かを振り分けるだけに留める。全文表示完了の通知は view.onSay の done 引数で受け取る。
   */
  function playScript(id, scriptData, ctx, onEnd, view){
    // scriptDataが「id→台本のマップ」なら該当キーを取り出す。単一台本が直接渡された場合はそのまま使う。
    const script = (scriptData && scriptData[id]) ? scriptData[id] : scriptData;
    if(!script || !Array.isArray(script.steps)){
      console.warn("[scenario] script not found or invalid:", id);
      if(onEnd) onEnd();
      return null;
    }
    // then(2026-12-25): step の直後に続ける小さな step の並び。元の step の番号を変えずに足せる(表情・ポーズ決めの記録は番号で引くため)
    // pre / post(2026-12-31): 表情・ポーズ決めページで、台詞の前・直後に足した「間」(「・・・」のページ)。build_scripts.py が確定記録から付ける
    const open = st => [].concat((st.pre||[]).flatMap(open), [st], (st.post||[]).flatMap(open), (st.then||[]).flatMap(open));
    const steps = script.steps.flatMap(open);
    const labelIdx = buildLabelIndex(steps);

    let pc = 0;              // program counter(現stepのindex)
    // スキップ(2026-07-26): trueの間は say/wait を飛ばして eff/unlock/bg等だけを適用しながら進む。
    // 選択肢に当たると必ず false に戻す(プレイヤーの決定を勝手に代行しないため)。
    // ctx.fast=閉じた場面へ戻る早送り(js/flow.js): 始めから飛ばし、選択肢も view が前と同じものを選ぶ
    let fast = !!(ctx && ctx.fast);
    let ended = false;
    // tapState: 画面全体タップの解釈を決める状態。
    //   "typing"  … say文字送り中。タップ=onSkipで即全文表示を促す(stepは進めない)
    //   "waiting" … 全文表示済み。タップ=次stepへ進む
    //   "choice"  … 選択肢待ち。全画面タップは無視(選択肢ボタンのみ反応)
    //   "busy"    … 上記以外(wait中・eff処理中等)。全画面タップは無視
    let tapState = "busy";

    function finish(){
      if(ended) return;
      ended=true;
      if(view && view.onEnd) view.onEnd();
      if(onEnd) onEnd();
    }

    // 次のstepへ進む(pcをインクリメントしてrunStepへ)。jump/labelはgotoで直接pcを差し替える。
    function gotoIndex(i){
      pc = i;
      runStep();
    }

    function stageExtras(st){
      // scene(2026-12-20): 台詞の前に背景・立ち絵を入れ替える({bg, hide, show:[[キャラ, 位置, 表情?]]})。step を増やさずに場面を変える(S-06)
      if(st.say!==undefined && view && view.onPage) view.onPage();
      if(st.scene!==undefined && view && view.onScene) view.onScene(st.scene);
      if(st.bgTo && view && view.onBg) view.onBg(st.bgTo, !!st.bgOnce);   // 表情・ポーズ決めページで変えた背景(この台詞から次に変わるまで・2026-12-31)
      if(st.panel!==undefined && view && view.onPanel) view.onPanel(st.panel);
      if(st.phone!==undefined && view && view.onPhone) view.onPhone(st.phone);
      if(st.say!==undefined && view && view.onLook) view.onLook(st);
      if(st.faces && view && view.onFaces) view.onFaces(st.faces);   // 表情・ポーズ決めページで確定した表情(2026-12-20)
    }

    // act(2026-12-20): step に付いた短い動き(日-18 の一発ギャグ)。step を実行する前に流し、終わったらその step を実行する。
    // スキップされたら動きを打ち切って同じ step から続ける(pc を進めない=抽選などを飛ばさない)
    let actDone=false, actRunning=0;
    function runStep(){
      if(pc>=steps.length){ finish(); return; }
      const st = steps[pc];
      if(st.act!==undefined && view && view.onAct){
        if(!actDone && !fast){
          tapState="busy";
          const token=++actRunning;
          view.onAct(st.act, ()=>{ if(token!==actRunning || ended) return; actRunning=0; actDone=true; runStep(); });
          return;
        }
        actDone=false;
      }

      // label自体は何もしない通過点
      if(st.label!==undefined){ pc++; runStep(); return; }

      if(st.jump!==undefined){
        const t = labelIdx[st.jump];
        if(t===undefined){ console.warn("[scenario] jump先が見つかりません:", st.jump); pc++; runStep(); return; }
        gotoIndex(t);
        return;
      }

      if(st.roll!==undefined){
        // 重みつき抽選(スキップ中も同じく抽選する=結果は台詞を読んだときと変わらない)
        const opts = (st.roll||[]).filter(o=>o && o.w>0);
        let total = 0; opts.forEach(o=>{ total += o.w; });
        let r = (ctx && ctx.random ? ctx.random() : Math.random())*total, pick = opts[opts.length-1];
        for(let i=0;i<opts.length;i++){ r -= opts[i].w; if(r<0){ pick = opts[i]; break; } }
        const t = pick ? labelIdx[pick.goto] : undefined;
        if(t===undefined){ console.warn("[scenario] roll先が見つかりません:", pick && pick.goto); pc++; runStep(); return; }
        gotoIndex(t);
        return;
      }

      if(st.when!==undefined){
        if(condTrue(st.when, ctx)){
          const t = labelIdx[st.goto];
          if(t===undefined){ console.warn("[scenario] when先が見つかりません:", st.goto); pc++; runStep(); return; }
          gotoIndex(t);
        } else { pc++; runStep(); }
        return;
      }

      if(st.bg!==undefined){
        if(view && view.onBg) view.onBg(st.bg);
        pc++; runStep(); return;
      }

      if(st.chara!==undefined){
        if(view && view.onChara) view.onChara(st.chara, st.face||"base", st.pos||"C");
        pc++; runStep(); return;
      }

      if(st.hide!==undefined){
        if(view && view.onHide) view.onHide(st.hide);
        pc++; runStep(); return;
      }

      // panel / phone は台詞の step に付いてくる(台詞の前に画面を整える)。台詞の無い step 単独でも使える
      if(st.say===undefined && (st.panel!==undefined || st.phone!==undefined)){
        stageExtras(st);
        pc++; runStep(); return;
      }

      if(st.eff!==undefined){
        if(ctx && ctx.applyEff) ctx.applyEff(st.eff);
        pc++; runStep(); return;
      }

      if(st.unlock!==undefined){
        if(ctx && ctx.unlock) ctx.unlock(st.unlock);
        pc++; runStep(); return;
      }

      if(st.wait!==undefined){
        if(fast){ pc++; runStep(); return; }   // スキップ中は待ち時間を消化しない
        tapState = "busy";
        if(view && view.onWait){ view.onWait(st.wait, ()=>{ pc++; runStep(); }); }
        else { pc++; runStep(); }
        return;
      }

      if(st.say!==undefined){
        stageExtras(st);   // 台詞に付いたパネル・電話(スキップ中も画面の状態は合わせる)
        // スキップ中は台詞を飛ばす。ログには残す(あとで読み返せるように)
        if(fast){
          if(view && view.onLog){
            view.onLog(expandPlaceholders(st.say, ctx), expandPlaceholders(st.text||"", ctx), st);
          }
          pc++; runStep(); return;
        }
        tapState = "typing"; // 文字送り開始 = タップで即全文表示させたい状態
        const speaker = expandPlaceholders(st.say, ctx);
        const text = expandPlaceholders(st.text||"", ctx);
        if(view && view.onSay){
          // done()はUI側の文字送りが完了した(=全文表示された)瞬間に呼ぶ。
          // これで初めてtapStateが"waiting"になり、次の画面タップでstepが進む。
          view.onSay(speaker, text, st.face, ()=>{ tapState = "waiting"; }, st);   // 5番目=step本体(演出文字fx・{player}の位置をUIが見るため・2026-12-16)
        } else {
          tapState = "waiting";
        }
        return; // 次stepへは進まない。onTap()からのみ進む
      }

      if(st.choice!==undefined){
        fast = !!(ctx && ctx.fast);   // 選択肢はプレイヤーの決定なのでスキップ中でも必ず止まる
        tapState = "choice"; // 選択肢待ち。全画面タップは無視、ボタンのみ反応
        const options = st.choice.filter(o=>condTrue(o.cond, ctx))
          .map(o=>({ label: expandPlaceholders(o.label, ctx), goto:o.goto }));
        const choose = (goto)=>{
          const t = labelIdx[goto];
          if(t===undefined){ console.warn("[scenario] choice先が見つかりません:", goto); pc++; runStep(); return; }
          gotoIndex(t);
        };
        if(!options.length){ console.warn("[scenario] 出せる選択肢がありません"); tapState="busy"; pc++; runStep(); return; }
        if(view && view.onChoice){
          view.onChoice(options, choose);
        } else {
          // viewが無い場合は先頭の選択肢を自動選択(デバッグ用フォールバック)
          if(options[0]) choose(options[0].goto); else { pc++; runStep(); }
        }
        return;
      }

      if(st.ask!==undefined){
        fast = !!(ctx && ctx.fast);   // 選択肢と同じ: プレイヤーが決めるので、スキップ中でも必ず止まる
        tapState = "choice";
        const next = ()=>{ tapState="busy"; pc++; runStep(); };
        if(view && view.onAsk) view.onAsk(st.ask, next); else next();
        return;
      }

      // 未知のstep語彙はスキップ(将来拡張のため落とさない)
      console.warn("[scenario] 未知のstep語彙をスキップ:", st);
      pc++; runStep();
    }

    // 画面全体タップ時にUI側が毎回呼ぶ。tapStateに応じて「即全文表示」か「次stepへ」かを振り分ける。
    //   typing  → view.onSkip()を呼び、UI側の文字送りを打ち切らせる(打ち切り完了でtextDone()相当=onSayのdone()が呼ばれ"waiting"になる想定)
    //   waiting → 次stepへ進む
    //   choice/busy → 何もしない(選択肢はview.onChoiceのchooseコールバック、waitはonWaitのdoneが専用の進行経路)
    function onTap(){
      if(ended) return;
      if(tapState==="typing"){
        if(view && view.onSkip) view.onSkip();
      } else if(tapState==="waiting"){
        tapState = "busy";
        pc++; runStep();
      }
      // "choice" / "busy" は無視
    }

    // 再生開始
    runStep();

    // スキップ開始(2026-07-26): 現在の台詞を打ち切り、以降は say/wait を飛ばして最後まで走る。
    // eff/unlock は通常どおり適用されるので、イベントの結果はスキップしても正しく反映される。
    // 選択肢に当たった場合はそこで停止し、プレイヤーが選んだあと通常再生に戻る。
    function skip(){
      if(ended) return;
      if(tapState==="choice") return;                  // 選択肢中は不可(選ばせる)
      if(actRunning){                                  // 動きの最中: 打ち切って同じ step から(pc は進めない)
        actRunning=0; fast=true;
        if(view && view.onActCancel) view.onActCancel();
        runStep(); return;
      }
      if(view && view.onSkip) view.onSkip(true);       // 文字送り中なら打ち切る(true=残りのページもめくらない)
      fast = true;
      tapState = "busy";
      pc++;                                            // 表示中のstepを消費して次へ
      runStep();
    }

    return {
      onTap: onTap,
      skip: skip,
      isChoiceActive: ()=> tapState==="choice"
    };
  }

  global.ScenarioEngine = { playScript: playScript };

})(typeof window!=="undefined" ? window : this);
