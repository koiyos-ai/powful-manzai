# ARCHITECTURE ─ パワフル漫才 技術設計図

> **今後の実装の技術的な正本**。画面構成・データスキーマ・新規エンジンの仕様を定義する。
> 工程は [`ROADMAP.md`](ROADMAP.md)、ゲーム仕様は `00〜05_*.md` / `SCORING.md`、UIは `DESIGN.md` を参照。
> 新しい技術要素(エンジン・スキーマ)は**実装前に本書へ追記**する。

最終更新: 2026-07-04(§9 エンジン移行対応方針を追加)

---

## 1. 技術方針(確定)

- **二段構え(2026-07-04確定)**: 現行HTML版は**試作(v1.0)=遊べる仕様書**。最終完全版(v2.0)はゲームエンジン(Godot 4.x推奨/Unity対案)へ移植する(`ROADMAP §2.0` / 本書§9)。以下の方針はHTML版(v1.0)のもの。
- **スタック**: HTML / CSS / Vanilla JS / WebAudio。ビルド工程なし・フレームワークなし。
- **画面 = 1HTML**。画面間の状態共有は localStorage(`pm_*`)のみ。サーバ不要・完全静的。
- **対象**: iPhone Safari 優先(縦持ち・100dvh・タッチ)。PC ブラウザは開発用。
- **共有コードの扱い**: 現状は各HTMLに必要関数をコピーして自己完結(単一HTML主義)。
  Phase 1 でシナリオ/イベントエンジンを追加する際、**データとエンジンのみ `js/` に切り出して `<script src>` で共有**する(下記 §4)。UI/ゲームロジックは引き続き各HTML内。
  - 理由: 台本・イベントは全画面から量が大きく共有されるため、コピー同期は破綻する。逆にUIまで共通化すると単一HTMLの見通しの良さを失う。

## 2. 画面構成と遷移

```
index.html(タイトル)
 ├─→ success-play.html(育成・ハブ画面)
 │     ├─→ neta-builder.html(ネタ構成)     … enterKousei() / 戻りは history.back()
 │     └─→ manzai-play.html(本番モード)    … pm_honban を積んで遷移
 │           └─→ success-play.html         … pm_result を積んで自動帰還
 ├─→ manzai-play.html(単体・フリープレイ)
 └─→ neta-builder.html(単体)
```

- **本番往復プロトコル**(実装済み・変更時は両側を同時改修):
  1. 育成側: `pm_honban = {kind:"theater"|"award", round?, ...}` を set → `location.href="manzai-play.html"`
  2. 漫才側: 起動時に `pm_honban` を読む。終演時 `pm_result = {kind, acc, score, ...}` を set → 育成へ戻る
  3. 育成側: 起動時 `maybeApplyHonbanResult()` が `pm_result` を消費(読んだら即削除)
- 新画面を足す場合もこの「**行きはリクエスト、帰りはリザルト、受信側が消費削除**」の形を踏襲する。

## 3. データスキーマ(localStorage)

### 3.1 現行キー

| キー | 書き手 | 読み手 | 内容 |
|------|--------|--------|------|
| `pm_save` | success | success | 育成状態一式(§3.2) |
| `pm_parts` | success | neta-builder | 所持パーツ配列。各パーツは`{kind,tag,pow,fmt?}`。`fmt`="shab"/"konto"(フリ/ボケ/ツッコミのみ。ツカミ/オチは共有=fmt無し。03_NETA §3.3.1) |
| `pm_abil` | success | neta-builder | 実効能力`{ボケ,ツッコミ,大喜利,トーク,演技}`(表示値+特殊能力のマスク加算。`pm_honban.abil`と同じ値)。ネタ構成へ移るとき(enterKousei)に置く。ネタ構成画面で役満の能力条件を見るため(2026-12-14・`03 §3.5.6`)。無いとき(ネタ構成を単体で開いたとき)は能力条件を問わない。新しいキーなので既存セーブの移行は不要 |
| `pm_lineup` | neta-builder | manzai-play | **v2(2026-07-12)**: `{v:2, shab:{slots,parts}, konto:{slots,parts}}` の2打線。旧v1`{slots,parts}`はしゃべくり打線として両読み側が互換読み。**同じパーツ(ツカミ/オチを含む)を2つの打線に同時に入れない**(2026-12-14・`03 §3.3.1`。neta-builderで置けなくし、success-playは起動時に重なりをコント側から外す) |
| `pm_honban` | success | manzai-play | 本番リクエスト(消費削除)。`{kind,turn,startTemp,abil,trust,round?,stage?,forceStyle?,perfectRef?,freezeTemp?,forceSuberi?}`。`stage`=M-1の"final1"(決勝ファーストラウンド)/"final2"(最終決戦)/"revival"(敗者復活戦。2026-12-16)。`startTemp` は敗者復活から上がった年の final1 だけ +10(01 §6.5)。`abil`=実効能力(採点の基礎能力倍率と役満の能力条件に使う)・`trust`=信頼度(2026-07-25方式変更で同梱)。`startTemp`=人気連動の開始温度(round(pop×0.25)、P2-01。EVENTS 28で25固定・3年目M-1はスーツS-21の加算)。`perfectRef`=満点基準(劇場・M-1は人気の★で108/113/118。PARAMS §12-1。無ければ118)。`forceSuberi`=手応えを「スベった」に固定(3年目第14週の沈黙中の出番。PARAMS §12-2)。形式は漫才プレイ側でプレイヤーが選ぶ |
| `pm_result` | manzai-play | success | 本番リザルト(消費削除)。`style`=使った形式(採点の能力重み用)、`netaFp`=ネタ指紋(M-1ネタバレ減点用、01_SUCCESS §6.1)、`forceSuberi`・`stage`(pm_honbanの写し)を含む。`detail={parts:[{kind,tag,pow}×9], comboN}`=審査員の材料(打線の札と成立コンボ数。2026-12-16・§4.3)。`counts`(Perfect等の数)は審査員の技術軸に使う |

### 3.2 `pm_save` 中核フィールド(現行)

```js
{ turn, hp, hpMax, idea, money, pop, trust, m1Alive,
  m1Best,         // M-1で突破した最高ラウンドidx(3年間通し・-1=未突破)。人気ボーナスは更新時のみ(01_SUCCESS §6.1)
  m1Fps,          // {year, fps:{roundIdx:形式}} その年のM-1ラウンドで使った形式(準決のネタバレ減点判定=形式ベース)
  kontoUnlocked,  // コント形式解禁済みか(1年目M-1敗退の固定イベントS-11で解禁。03_NETA §3.3.1)
  honbanPending,  // 出番日に行動済み・タップ待ちで舞台へ出発前(リロードで再開。01_SUCCESS §5.4)
  abil:{ボケ,ツッコミ,大喜利,トーク,演技},  // 0..100(03 §2.1・コードの ABILS と同じ)
  parts:[{kind,pow,tag,rare?}...], lineup, combos:[...],
  // v4(2026-12-13 実機テスト版)
  payMult,        // 劇場出番の出演料の倍率(初期1。EVENTS 07で人気50以上なら×1.3を重ねる。PARAMS §13)
  slump,          // 状態異常スランプ(01 §5.7)。null / {start,end,rollTurn,rolled}=陥った週・抜ける週・途中脱出の判定の週・判定済み
  rentPaid,       // 家賃を払った月(年×100+月。同じ月に二重に払わない。PARAMS §14)
  evWeek,         // {turn,on} その週が「イベントあり」か(週の始まりに85%。§4.2)
  story:{ ...,    // 物語・イベントの記録(js/story.js が主に使う。欠けていれば未発生扱い)
    lastVerdict, suberiStreak,  // その日の劇場評価("suberi"/"ok")・「スべった…」の連続回数(劇-02・劇-04の条件)
    lastStyle,                  // 直前の劇場出番で使った形式(EVENTS 18「今の打線」)
    thEv,                       // その出番の劇場イベント {turn,id,side:"pre"/"post",played?}
    stageTemp,                  // {turn,v} その出番の開始温度の固定(EVENTS 28)
    sickNext,                   // 「体調を崩す」(21)の週。次の週の始まりに日-05
    s20Pending, suit,           // S-20待ち(1年目のM-1敗退後)・スーツ(S-21: 1/2/3)
    debtOk,                     // 新橋のツケ(S-22)を見た=資金マイナスでもコマンドを止めない(2026-12-15)
    // M-1決勝まわり(2026-12-16・js/judges.js / js/story.js)
    judges,                     // {年: [審査員id×5]} その年の審査員(発表順。S-23で発表・決勝の採点に使う)
    finalRun,                   // {year,playerTotal,retroTotal,top3,rank,deki} 決勝ファーストラウンドの結果(最終決戦の同点判定に使う。deki=1本目の出来。2026-12-17: 最終決戦を戦えなかったときのエンディング表示用)
    pendingHb,                  // 再開する出番(最終決戦の前にネタ構成画面へ行くときも先に保存する。2026-12-17)
    revival,                    // {year, state:"pending"/"won"/"lost"} 準決勝で落ちた年の敗者復活戦
    revived }                   // {年: true} 敗者復活から決勝に上がった年(1Rの開始温度+10・S-24を出さない・決勝のモブの顔ぶれ)
}
```
- **v3→v4 の移行**(`migrate()`): `payMult=1`・`slump=null` を足すだけ。ほかは欠けていれば未発生扱い。`pm_flags.seen` の旧イベントID(`EV_MISAKI_01`→`N-38`・`EV_JIKKA_01`→`N-30`)は `loadFlags()` で新IDにも付ける(1周1回の判定を引き継ぐ)。
- **v4→v5 の移行**(`migrate()`・2026-12-17): 最大体力 `hpMax` を100→150にする(ユーザー決定。`HP_MAX`)。今の体力 `hp` はそのまま。

### 3.3 スキーマ拡張の規約(Phase 1 で導入)

- `pm_save` に **`v`(スキーマ版数, int)** を追加。ロード時 `migrate(save)` で旧版を順送り変換。フィールド追加は「デフォルト値を与えるだけ」の後方互換を基本とする。
- **`pm_flags`**(新設): シナリオ・イベントの発火記録。`{seen:{"S-00":1,...}, vars:{playerName:"", ...}}`
  周回で消えてよいもの。`newGame()` でクリア。
- **`pm_meta`**(新設): **周回をまたいで永続**する図鑑類。`{endings:{E01:1,...}, combos:{...}, runs:3}`
  `clearSave()` でも**消さない**。
- 消費削除キー(`pm_honban`/`pm_result`)は versioning 不要(揮発)。

## 4. 新規エンジン仕様(Phase 1 の中核)

### 4.1 シナリオエンジン(紙芝居)

台本(SCRIPTS.md)・イベント台本(EVENTS.md)を**データ駆動**で再生する共通再生機。

- **ファイル**: `js/scenario.js`(再生機) + `data/scripts.json`(台本。`tools/scenario/build_scripts.py` が SCRIPTS.md・`events/*.md` から作る) + `data/events.json`(イベントの抽選データ。§4.2)
- **画面**: 育成画面内のオーバーレイとして実装(専用HTMLは作らない)。背景暗転+立ち絵+台詞窓。
- **操作ボタン(2026-07-26ユーザー指示・実装済み)**: 台詞窓の直下に**ログ/自動/スキップ**の3ボタン(意匠は本編コマンドと同じドット絵風)。窓の子要素として `top:100%` で配置するため、台詞の長さで窓が伸縮しても常に直下に付く(JS計測に依存しない)。
  - **ログ**: 表示した台詞の履歴を遡って読む窓。**スキップで飛ばした台詞も記録**する(`view.onLog`)。
  - **自動**: 全文表示後に一定時間待って自動的に次へ(タップと同じ `onTap` 経路を通す)。トグル式で、ON中はボタンの色が反転。※待ち時間の具体値(現在1200ms)は**AIの仮置きで未承認**(【提案】`PARAMS.md §3`)。
  - **スキップ**: `handle.skip()` が `say`/`wait` を飛ばし、`eff`/`unlock`/`bg`/`chara` は通常どおり適用しながら最後まで走る。**選択肢に当たると必ず停止**(プレイヤーの決定を代行しない)。終了後、適用された効果だけを「イベント結果」モーダルにまとめて表示する。
- **台本データ形式**(1シーン = コマンド配列):

```js
{ id:"S-00", title:"約束",
  steps:[
    {bg:"street_night"},                       // 背景切替(なければ黒)
    {chara:"hero", face:"base", pos:"L"},      // 立ち絵表示(L/R/C。4人並びは L/LC/RC/R)
    {say:"美咲", text:"ほんまに行くん?", face:"base"},   // 話者名+文字送り
    {say:"{player}", text:"10年で決めてくる。約束や。"},  // {player}=主人公名を展開
    {choice:[ {label:"頷く", goto:"A"}, {label:"茶化す", goto:"B"} ]},
    {label:"A"}, {eff:{trust:+5}},             // 効果適用(能力/資源/フラグ)
    {jump:"END"}, {label:"B"}, {eff:{idea:+3}},
    {label:"END"}, {unlock:"cmd_netazukuri"},  // アンロック等の特殊効果
  ] }
```

- **step語彙(初期セット)**: `bg / chara / hide / say / choice / label / jump / eff / unlock / se / wait`。
  足りない演出はまず既存語彙の組合せで表現し、増やすときは本書に追記。
- **追加した語彙(2026-12-13・イベントの実装)**:
  - `{roll:[{w:3, goto:"FOUND"}, {w:7, goto:"LOST"}]}` … 重みつきの抽選で分岐(EVENTS 13 見つかる3:見つからない7 など)。スキップ中も同じく抽選する。
  - `{when:{minPop:50}, goto:"HI"}` … 条件が真ならラベルへ、偽なら次のstepへ(EVENTS 07 人気50以上 など)。
  - 選択肢の `cond` … `{label:"最高級オーダー(150,000円)", goto:"T3", cond:{minMoney:150000}}` のように、偽の選択肢は出さない(S-21)。
  - 条件の判定は `ctx.cond`(育成画面では `EventEngine.condOk`)。無ければエンジン内の簡易判定(minPop/maxPop/minMoney/maxMoney/minTrust/maxTrust)。
  - `{player}` 以外の `{名前}` は `pm_flags.vars[名前]` で展開する(ス-01 の `{能力名}`)。
- **効果(`eff`)の追加キー(2026-12-13)**: `stage.temp`(その出番の開始温度)/ `payMult`(出演料の倍率を掛ける)/ `parts.gain`・`parts.lose`(パーツを得る・失う。打線のパーツも対象で、`pm_lineup` も合わせる)/ `parts.max9`(今の打線のパーツ1つの威力を9に)/ `mark.sick`(次の週に日-05)/ `slump.end`(スランプを抜ける)/ `flag.X`(物語の記録)/ `abil.random`・`abil.all`。スランプ中は `idea` の増加を1/2にする。
- **効果(`eff`)の適用先**は `pm_save` のフィールド名と一致させる(`{pop:+3, money:-2000}`)。
- 文字送り・話者名表示・SEは既存の `typeText`/`blip` 系を再利用。
- **表情指定は表情差分の実アセット名と一致**(`data/charas.json` の `sprite.faces`。2026-12-18時点: 主人公 `warai/relax/suberi/tsukkomi/odoroki/shinken/kuyashii`・矢田 `warai/relax/suberi/tsukkomi/odoroki/shinken`・枚方 `warai/relax/shinken`・竹田 `warai/relax/shinken/ikezu`・新橋 `warai`(‿型)。`base` はプレートなし=体の顔)。
- **腕のポーズ**(2026-12-18): `say` の step に `pose: {キャラID: "up"|"banzai"|"reach"|"low"}` を付けると、その台詞の間だけ体の絵を差し替える(pose の無い台詞で全員 base に戻る)。左右(`upL`/`upR` など)は画面側が決める(左半分に立つ人は右腕=中央側)。使える絵は `data/charas.json` の `sprite.poses`・`sprite.posePrefix`。無い絵は banzai→up→reach、up→reach の順に代える。舞台にいないキャラの pose は無視する。付け方の規則は `CAST`。
- **立ち位置**: 1つの pos に1人。同じキャラを別の pos で出すと元の pos からは消える(並び替え)。L・C・R がそろうと3等分、LC/RC があると4等分、L と C だけのときは C を右へ寄せる(立ち絵はバストアップ。`DESIGN` Layout)。pos は `tools/scenario/build_scripts.py` の `pos_of` が顔ぶれから決める。

### 4.2 イベントエンジン(抽選)

> **2026-12-13 ユーザー決定(整理し直し・同日の実機テスト版で実装)**: イベントを次のように定義し直す(方式Bの記述は置き換え)。
> - **劇場イベント**: 劇場出番の週に、劇場出番の前後で起きるイベント。
> - **ランダムイベント**: **劇場出番がない週**に起きる普通のイベント。**発生確率85%**(実機プレイで見直す可能性あり)。
> - **劇場出番がない週の流れ(2026-12-13確定)**:
>   1. 85%で「今週はイベントあり」を内部で決める(プレイヤーには見えない)。
>   2. イベントありの週は、まず**そのコマンドに結びつくイベントを30%で抽選**。当たればそれが起きる。
>   3. 外れたら、**そのコマンドの通常の結果**(遊ぶ=一行の結果5種/バイト=体力低下と資金獲得/休む=体力増加 など)を出し、**その後にランダムイベント**を起こす。
>   4. イベントなしの週(15%)は通常の結果だけ。
>   - 結びつくイベントが当たった週も、コマンドの通常の結果は出す(例: バイト代はもらえる)。
>   - 遊ぶに結びつくイベントは遊-01の1本しかないので、**増やす**(2026-12-13)。
>   - 以前の「遊ぶ=50%で一行の結果・50%でランダムイベント」はこの流れで置き換え。
>   - **M-1予選の週**も、コマンドの後は上と同じ流れ(2026-12-13)。
> - **劇場イベント(2026-12-13確定)**:
>   1. 劇場出番のたびに**100%**何かが起きる。
>   2. **固定シナリオ(S-xx・テレビ初出演など)が最優先**。その回は劇場イベントを起こさない。
>   3. 次に**条件つきのもの(劇-04など)を優先**して起こす。
>   4. それ以外は、**出番の前と後の候補をまとめた中から完全ランダムに1本**選び、そのイベントの場面(前か後)で起こす(先に前後を50:50で決めることはしない。前の候補が少ないため偏るので)。
>   5. **劇場出番の週も、コマンドの後のイベント(上の流れ)は起きる**。劇場イベントは「1週1回」の数に入れない別枠。
> - 同じ週は1回まで。固定シナリオ(S-xx・TV・スランプ等)はこの枠の外。細部は確認中(PARAMS §7)。
> - **例外: 1年目第1〜8週(2026-12-14ユーザー決定)**: 上の週の流れ(結びつくイベント・ランダムイベント)は**起きない**。この期間の**チュートリアルイベント**の週は、**週の開始 → イベント発生 → コマンド選択 → 効果表示**の順(`01 §5.1.2`)。

- **実装(2026-12-13)**: 抽選のプール(`data/events.json` の `pool`)と、呼ぶ場所(`success-play.html`)。
  1. `cmd:baito` / `cmd:awase` / `cmd:rest` / `cmd:input` / `cmd:asobi` … コマンドに結びつくイベント。`weekEventFlow()` がコマンドの通常の結果の後に30%で抽選。
  2. `random` … ランダムイベント。結びつくイベントが外れた(または候補が無い)ときに抽選。
  3. `theater-pre` / `theater-post` … 劇場イベント。舞台へのタップの後に `theaterPreEvent()` が両方をまとめて1本選び、前のものはその場で、後のものは結果の後に `theaterPostEvent()` が再生。
  4. `theater-cond` … 条件つきの劇場イベント(劇-04→劇-02の順に `prio`・`chance` で判定)。出番の後に、決めておいた1本より優先する。出番の前のイベントが起きた回は起きない(1回の出番に1本)。
  5. `linked` … 抽選しないもの(日-05=「体調を崩す」の次の週の始まりに必ず)。
  - 週の始まり: 家賃 → スランプの自然回復 → 固定シナリオ(js/story.js)→ 日-05 → スランプの途中脱出の判定、の順。週の始まりのランダムイベント(旧「週送り」)は廃止。
- **基本画面の表示の順(2026-12-14ユーザー指示・同日実装)**: 数値の増減が続くとき、前の結果が次の表示で上書きされないようにする。
  - **結びつくイベント**: コマンド → イベント → 数値の増減(コマンドの結果のメッセージの後ろにイベントの結果を足す)。タップ待ちはしない(ユーザー了承の流れ)。
  - **ランダムイベント**: コマンド → **数値の増減(タップ待ち)** → イベント → 数値の増減(イベントの結果のメッセージ)。スランプに陥るとき(ス-01)も同じ。
  - **家賃の週**: 前の週のコマンドやイベントの結果を読んで(タップ待ち)から週を進め、家賃を引く。家賃のメッセージの後に週の始まりの場面があれば、それもタップ待ちの後。
  - **イベント中の効果の表示(2026-12-14ユーザー指示)**: 効果(eff)が入った後の最初のシステム表示(話し手なし)の下に、具体的な数値を基本画面と同じ色(増=緑・減=赤)で添える(`_scEffPending`)。ログにも残す。
  - 実装: `_msgUnread`(読まれていない結果の種類 cmd/ev/rent)・`waitTap()`(全画面の透明シールド+メッセージ窓の「▼」)。`playScenario()` は読まれていない結果があればタップを待ってから始める(`opt.noGate` で省略)。イベントの結果は `evResultMsg()` が台本の `_scEffLog` から作る。出番のタップ待ち・プレイヤーの次の操作で読んだ扱い。
- **イベント定義**:

```js
"07": { id:"07", pool:"random",   // 抽選プール(上の1〜5)
  script:"07",                    // §4.1の台本ID(EVENTS.md のIDと同じ)
  once:false,                     // true=1周1回(pm_flags.seenで管理)
  weight:6.7,                     // 重み(普通=10・当たり/レア=2・チェーンの1話目=1)
  cond:{} }                       // 条件(minPop/maxPop/minMoney/maxMoney/flag/seen/noHonban/verdict/minSuberiStreak 等。js/events.js condOk)
// 追加の項目: weightHp(体力が低いほど重く。今は使っていない)/ chance・prio(theater-cond)/ after・chance(linked: 日-05は50%)
// 生成: python3 tools/scenario/make_events.py data/scripts.json data/events.json
```

- 抽選器は「条件を満たすものから重み付きで1件」。`once` 済みは除外。解散危機の沈黙中は矢田が出る台本を候補から外す。
- **メインシナリオ(S-xx)は抽選しない**。年間カレンダー(§4.4)に固定配置し、該当週の `advanceTurn()` で強制再生。

### 4.3 審査員システム(決勝・SCORING §7 の実装)

- `js/judges.js`(2026-12-16実装)に10名を定義: `{id, name, short, lean?, axes:[{k, w, label, ...}]}`(軸の種類 k = form/color/combo/pow/abil/tech/rand。SCORING §7.2・§7.4)。演芸GPの5人(`GP_JUDGES`)・決勝のライバルの値(`FINAL_VALUES`)・モブの組(`M1_FINAL_MOBS`)も同じファイル。
- その年の5名は最初に必要になったとき(第51週のS-23か決勝)にランダム選出し `pm_save.story.judges[年]` に持つ。**漫才プレイには渡さない**(舞台は審査員を知らなくてよい)。
- 漫才プレイ側はプレイ結果の内訳を `pm_result.detail`(打線の札 kind/tag/pow・成立コンボ数)と `counts` で返し、**採点計算は育成側**で行う(SCORING の式の実装箇所を1箇所に保つ)。
- 流れ(js/story.js): 準決勝の後に決勝進出者発表(S-25・台本を組み立てて再生)→ 第51週に審査員発表(S-23)→ 第52週に決勝(S-24→舞台→`finalFirstRound`→`showFirstRound`)/ 敗者復活戦(S-26)。3年目は最終決戦(`finalVote`→`showFinalVote`)。

### 4.4 年間カレンダー

- 3年×53ターン(52週+12/25特別ターン。`01_SUCCESS §5.1`)のうち、固定イベント(メインシナリオ・劇場出番・M-1ラウンド)を `js/data/calendar.js` の一表で管理する。骨格は確定済み(2026-07-11)。
- 現行の `isTheaterTurn()`/`m1RoundAt()` のハードコードはこの表へ吸収。

### 4.5 エンディング判定(04_STORY §3.2)

- `js/data/endings.js`: `[{id, cond:(S,result)=>bool, priority, title, script}]` を**上から評価**(優先度順・最初にマッチ)。
- 判定結果は `pm_meta.endings[id]=1` で永続化 → 図鑑UIはこれを表示。
- 現行 `openEnding()` の5分岐は初期データとして移植し、以後はデータ追加のみで拡充。

## 5. 得点計算の実装配置

| 計算 | 実装箇所 | 根拠 |
|------|----------|------|
| リズム判定(Perfect〜Miss) | manzai-play | 演奏そのもの |
| 笑い量(威力×リズム×タグ) | manzai-play | フレーム内演出に必要 |
| 出来(acc)・内部得点 | manzai-play → `pm_result` | 演奏の要約 |
| ネタコンボの判定(どのコンボが成り立つか) | `js/combos.js`(neta-builder・manzai-play が同じものを読み込む) | 表示(ネタ構成の手応え)と採点(舞台の加点)で同じ判定を使うため。加点そのものは manzai-play だけが行う。2026-12-14、2か所に別々にあった判定の食い違いを解消(`03 §3.5.6`) |
| 人気/発想力/出演料への換算・M-1突破判定・審査員採点 | success-play | 育成状態(能力/人気/信頼)を参照するため |

> 原則: **「舞台の上」は漫才側、「舞台の外」は育成側**。同じ式を両側に書かない。
>
> **【2026-07-25採点方式変更・実装待ち】** 品質計算(威力×判定×能力×信頼×温度)は舞台側に一本化し、
> 育成側の perf 再計算(acc×fPow×fAbil×fTrust)は廃止。育成側は「ウケ量→出来%」の受け取りと
> 人気ゲート(popCap)・評価発表のみ担当する。能力・信頼度のスナップショットは `pm_honban` で舞台へ渡す。
> 詳細は `02_MANZAI_PLAY §4.5`、値は `PARAMS.md §3`。

## 6. アセット規約

### 6.1 キャラ絵(確定パイプライン)

- 制作は `tools/PXART_PROCESS.md`(64×96テキストマップ・決定論・生成AI不要)に完全準拠。**鼻・口は描かない**。
- マスター: `_pxmap_<char>[_<expr>].txt`(git管理)。PNGは `tools/pxrender.ps1` で再生成可能な派生物。
- **表情セット**: キャラごとに `data/charas.json` の `sprite.faces`(§4.1)。※当初は5種固定(`base / warai / odoroki / suberi / tsukkomi`)。2026-12-01 真剣・悔しい、2026-12-18 リラックス(relax=‿型。それまでの warai の絵)と∩型の笑顔(warai)・竹田のいけず(ikezu)を追加。
- ゲーム組込み時の配置: `images/px/<char>_<expr>.png`(Phase 4 で旧 `images/hero*.png` 等を置換)。
  `image-rendering: pixelated` で拡大表示。論理サイズは各画面のレイアウトに従う。

### 6.2 その他

- アイコンSVG: `images/icons/`。UIトークン(色・角丸・文字)は `DESIGN.md` が一次情報源。
- 音: BGMはWebAudio合成 or mp3(要fetch=静的サーバ必須)。SEは全てWebAudio合成(ファイル追加しない)。

### 6.3 背景(シナリオエンジンの`bg`) ─ 2026-07-06追加

- ~~当面は色替えのみ~~ → 2026-12-18 一般的な場所は絵を出すようにした(下記)。
- **bg ID = 場所[_時間帯]**。場所は13か所にまとめた(2026-12-18): 一般的な場所9 = room(自室)/apartment(アパートの外)/street(街・駅)/shopping(商店街)/river(河川敷・公園)/izakaya(居酒屋・料理店)/famires(ファミレス・喫茶店)/office(事務所)/conbini(コンビニ)、このゲーム固有4 = backstage(楽屋・予選会場)/stage(舞台袖・舞台)/keiko(稽古場)/studio(テレビ局)。ほかに black(暗転)/sepia_flashback(回想)。時間帯は _evening(夕方。旧 _dusk も同じ)/_night(夜・深夜・明け方)、無ければ昼。
- 台本の場所のト書き → bg ID は `tools/scenario/build_scripts.py` の `BG_KEYS`(上から順に見て最初に当たった言葉)と `BG_TIME`。同じ場所の言い直しは背景を出し直さない。場所だけ変わるト書き(立ち絵の指定なし)は同じ顔ぶれのまま続く。選択肢・乱数の分岐の中も、分岐の前の顔ぶれから読む(場所が変わっても立ち絵を消さない)。
- **絵**: `data/backgrounds.json`(`{pixel, images:{場所:{day,evening,night: パス}}}`)を起動時に読む。作るのは `tools/bg/build_bg.py`(みんちりえ https://min-chi.material.jp/ の原画を取得→`images/bg/mc/<場所>_<時間帯>.png`)。**ドット化は試作**(2026-12-18ユーザー指示「一度試しにドット絵加工してみて。合わなければそのまま使う」: 555×312に縮小・48色・`image-rendering:pixelated`。`--raw` で原画のjpgに戻せる)。
- **みんちりえの規約で素材の再配布は禁止**のため、リポジトリが公開のあいだは `images/bg/mc/` を git に入れない(`.gitignore`。`build_bg.py` を回せば手元に作れる)。
- 表示: 絵は**立ち絵レイヤーと同じ上の領域だけ**(上端〜台詞窓の上端 `--sc-msg-top`)に `cover` で出す。色(`BG_COLORS`)は全面の下地=暗転・回想・絵の無い場所は今まで通り全面の色。無い時間帯は昼の絵、絵が読めないときは色だけ。イベントの始めに前の場所をリセットする。
- **ホーム画面(コマンド選択)も room の昼の絵を背景にする**(2026-12-19ユーザー決定・`DESIGN.md` Layout。`homeBgApply()`。絵が読めたときだけ `#stage.room` に切り替える)。
- みんちりえに無い場所(楽屋・劇場・決勝会場。主人公の部屋も候補)はユーザーが Gemini で原画を作る。プロンプトは `tools/bg/GEMINI_PROMPTS.md`(2026-12-19)。
- **背景画像もエンジン非依存アセット**(§9.3の持ち越し対象)としてv2.0へそのまま渡す(みんちりえの絵は規約の範囲で)。
- レイヤー順(最背面→前面): 背景 → 立ち絵 → 台詞窓/選択肢。P1-02でユーザー確認済みの立ち絵・台詞窓の座標配置を壊さないこと。

## 7. 開発・検証の運用

- ローカル: `.serve.ps1` 等の静的サーバ(mp3 fetchのため `file://` 不可)。
- 実機確認: サーバ+cloudflaredトンネルでURL共有(毎回の確認フロー)。
- 確認用HTML(`*-check.html`等)は使い捨て。世代遅れになったら `_archive/` へ移す(gitignore済み)。
- 一時生成物は `_*` 接頭辞(gitignore済み)。例外: `_pxmap_*.txt` はマスターとしてgit管理。
- コミット単位は「1機能1コミット」。設計変更は md 更新 → 実装の順。

## 8. 既知の技術的リスク・宿題

- **localStorage容量**(5MB目安): セーブは小さいがドット絵をbase64で持たない(必ずPNGファイル参照)。
- **iOS Safariのオーディオ解禁**: 初回タップで `ensureAudio()` 必須(実装済みパターンを踏襲)。
- **Service Worker**(Phase 6): キャッシュ戦略は「プリキャッシュ+バージョン付け」。導入時に本書へ追記。
- **改行コード**: リポジトリはCRLF混在警告あり。`.gitattributes` 導入を Phase 5 で検討。

## 9. エンジン移行(完全版v2.0)対応方針 ─ 2026-07-04追加

最終完全版は **Godot 4.x(推奨)または Unity**(正式選定はROADMAP Phase 7-1)。移植コストを最小化するため、**Phase 1以降のHTML実装は以下の規約に従う**。移植時に書き直すのは「画面とエンジン層」だけにする。

### 9.1 データはJSON(コードにしない)
- §4 で `js/data/*.js` としていたデータファイルは **`data/*.json` に読み替える**(scripts/events/combos/judges/endings/tokusyu/calendar)。HTML側は起動時に `fetch` で読み、エンジン側も**同じファイルをそのまま読む**=データは移植不要。
- JSONには関数を書けないため、**発生条件は宣言的DSL**で書く:
  ```json
  "cond": { "year_gte": 2, "pop_gte": 30, "flag_not": "S-09", "trust_lt": 40 }
  ```
  評価器 `evalCond(cond, S, flags)` をJS(v1.0)とGDScript/C#(v2.0)の双方に実装する。**キーの語彙は本節が正本**(必要になったら追記: `<field>_gte / <field>_lte / <field>_lt / flag / flag_not` から開始)。
- 効果(`eff`)は既存の宣言形式(`{"idea": 5, "money": -2000}`)を維持。

### 9.2 ロジックは「mdの式+テストベクタ」で固定
- 得点計算・ガチャ分布・成長コスト・会場温度・リズム判定窓は、**設計md(SCORING等)の式を唯一の正**とし、`data/testvectors/*.json`(入力→期待出力の表)を用意する。
- **パリティの定義**: HTML版とエンジン版の両方がこのテストベクタを全通過すること(Phase 8-5のQA基準)。

### 9.3 アセットの中立性
- キャラ絵の正本は `_pxmap_*.txt`(テキストマップ)。PNG実寸書き出しはどのエンジンでも使用可(Godotはテクスチャのフィルタ無効=`image-rendering:pixelated`相当)。
- 背景画像(`images/bg/`, §6.3, Phase 4で作成)もエンジン非依存アセットとしてそのまま持ち越す。
- BGM/SE: HTML版はWebAudio合成。エンジン版は (a)合成ロジックを移植 (b)wav書き出しして素材化 のどちらかをPhase 7-4で決定。**譜面のタイミング定義(BPM・拍位置)はJSONで持ち**、音源実装に依存させない。

### 9.4 書き直す層/持ち越す層
| 層 | v2.0での扱い |
|---|---|
| DOM/CSSのUI・WebAudio実装・localStorage | **書き直し**(エンジンのUI/Audio/保存APIへ) |
| `data/*.json`・テストベクタ・ドット絵・設計md | **そのまま持ち越し** |
| セーブスキーマ(`pm_save`等, §3) | JSON構造は維持し**保存先だけ差し替え**(Godot: `user://save.json`) |
