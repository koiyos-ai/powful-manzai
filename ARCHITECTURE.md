# ARCHITECTURE ─ パワフル漫才 技術設計図

> **実装の技術的な正本**。画面構成・保存データ・エンジンの仕様を定義する。
> 工程は [`ROADMAP.md`](ROADMAP.md)、ゲーム仕様は `00〜04_*.md` / `SCORING.md`、数値は `PARAMS.md`、UIは `DESIGN.md` を参照。
> 新しい技術要素(エンジン・スキーマ)は**実装前に本書へ追記**する。

最終更新: 2026-12-22

---

## 1. 技術方針(確定)

- **二段構え(2026-07-04確定)**: 現行HTML版は**試作(v1.0)=遊べる仕様書**。最終完全版(v2.0)はゲームエンジン(Godot 4.x推奨/Unity対案)へ移植する(`ROADMAP §2.0` / 本書§9)。以下の方針はHTML版(v1.0)のもの。
- **スタック**: HTML / CSS / Vanilla JS / WebAudio。ビルド工程なし・フレームワークなし。
- **画面 = 1HTML**。画面間の状態共有は localStorage(`pm_*`)のみ。サーバ側の処理は無い(完全静的)。
- **対象**: iPhone Safari 優先(縦持ち・100dvh・タッチ)。PC ブラウザは開発用。
- **共有コード**: UIとゲームの流れは各HTMLの中に書く。複数の画面で同じ判定を使うものと、台本・イベントのように量が大きいものだけ `js/` に切り出して `<script src>` で読む。データは `data/*.json`(§9.1)。

| ファイル | 中身 | 読む画面 |
|---------|------|---------|
| `js/scenario.js` | 台本の再生機(§4.1) | success-play |
| `js/events.js` | イベントの抽選器(§4.2) | success-play |
| `js/judges.js` | 審査員・決勝の採点(§4.3) | success-play |
| `js/story.js` | 固定シナリオの発生と分岐(§4.4) | success-play |
| `js/gacha.js` | ネタ作りの画面: 回数を選ぶ札・演出・結果(`03 §3.2`)。見せるだけで、発想力を引くのもパーツを足すのも success-play の `drawParts()`(演出の前に確定して保存) | success-play |
| `js/gacha-sound.js` | ネタ作りの演出の音を、演出の時刻に合わせて鳴らす(§6.2)。`js/gacha.js` が呼ぶので、先に読む | success-play |
| `js/combos.js` | ネタコンボの判定(`03 §3.5`) | neta-builder・manzai-play |

## 2. 画面構成と遷移

```
index.html(タイトル)
 ├─→ success-play.html(育成・ハブ画面)
 │     ├─→ neta-builder.html(ネタ構成)     … enterKousei() / 戻りは history.back()
 │     ├─→ manzai-play.html(本番モード)    … pm_honban を積んで遷移
 │     │     └─→ success-play.html         … pm_result を積んで戻る
 │     └─→ ogiri-play.html(大喜利のミニゲーム) … pm_ogiri を積んで遷移
 │           └─→ success-play.html         … pm_ogiri_result を積んで戻る
 ├─→ manzai-play.html(単体・フリープレイ)
 ├─→ neta-builder.html(単体)
 └─→ credits.html(素材の権利の表記)
```

- **本番往復プロトコル**(変更時は両側を同時改修):
  1. 育成側: `startHonban()` が `pm_honban` を set → `manzai-play.html` へ
  2. 漫才側: 起動時に `pm_honban` を読む。終演時に `pm_result` を set → 育成へ戻る
  3. 育成側: 起動時に `maybeApplyHonbanResult()` が `pm_result` を消費(読んだら即削除)
- 新画面を足す場合もこの「**行きはリクエスト、帰りはリザルト、受信側が消費削除**」の形を踏襲する。
- **大喜利のミニゲーム**(2026-12-23): 育成側の `OGIRI`(`js/story.js`)に、台本ID → 場面・難しさを書く。台本 `ID` を読み終えると `ogiriGo()` で移り、戻ると `ogiriResume()` が `ID-win` か `ID-lose` の台本を流して、元の週の流れ(週の始まりの残り、またはコマンドの後)に戻す。待っているあいだは `story.ogiri` に持つので、途中で閉じても再開できる。結果が出た後に読み直しても、やり直しはできない。

## 3. データスキーマ(localStorage)

### 3.1 キーの一覧

| キー | 書き手 | 読み手 | 内容 |
|------|--------|--------|------|
| `pm_save` | success | success | 育成状態一式(§3.2) |
| `pm_flags` | success | success | シナリオ・イベントの記録 `{seen:{"S-00":1,...}, vars:{playerName:"", ...}}`。周回で消えてよいもの。`newGame()` でクリア |
| `pm_meta` | success | success | **周回をまたいで残す**図鑑類 `{endings:{}, combos:{}, runs:回数}`。`clearSave()` でも**消さない**。いま書いているのは `runs` だけで、`endings`・`combos` は図鑑(PLAYBOOK P3-04・P1-09)で使う |
| `pm_parts` | success | neta-builder | 所持パーツの配列。各パーツは `{kind,tag,pow,fmt?}`。`fmt`="shab"/"konto"(フリ/ボケ/ツッコミのみ。ツカミ/オチは共有=fmt無し。`03 §3.3.1`) |
| `pm_abil` | success | neta-builder | 実効能力 `{ボケ,ツッコミ,大喜利,トーク,演技}`(表示値+特殊能力のマスク加算。`pm_honban.abil` と同じ値)。`enterKousei()` で置く。ネタ構成画面で役満の能力条件を見るため(`03 §3.5.6`)。無いとき(ネタ構成を単体で開いたとき)は能力条件を問わない |
| `pm_lineup` | neta-builder(開始時の打線は success) | manzai-play・success | 2つの打線 `{v:2, shab:{slots,parts}, konto:{slots,parts}}`。**同じパーツ(ツカミ/オチを含む)を2つの打線に同時に入れない**(2026-12-14・`03 §3.3.1`。neta-builder で置けなくし、success-play は起動時に重なりをコント側から外す) |
| `pm_honban` | success | manzai-play | 本番リクエスト(消費削除)。中身は下の表 |
| `pm_result` | manzai-play | success | 本番リザルト(消費削除)。中身は下の表 |
| `pm_ogiri` | success | ogiri-play | 大喜利のミニゲームのリクエスト `{id, ba:"kansai"/"kissa", lv:"easy"/"normal"}`。戻ったときに success が消す |
| `pm_ogiri_result` | ogiri-play | success | 結果 `{id, ok, score}`(消費削除) |
| `pm_gacha_fx` | success | success | ネタ作りの演出のスイッチ `"1"`=オン / `"0"`=オフ(2026-12-22)。端末ごとの好みなので、`clearSave()` でも `?newgame=1` でも**消さない**。まだ無いときはオン(端末が「動きを減らす」の設定ならオフ) |

**`pm_honban`**

| 項目 | 中身 |
|------|------|
| `kind` | "theater"(劇場出番)/ "award"(M-1)/ "gp"(演芸グランプリ) |
| `turn` | その週 |
| `startTemp` | 開始温度=round(人気×0.25)。EVENTS 28 の日は25で固定、3年目のM-1はスーツ(S-21)の加算、敗者復活から上がった年の final1 は+10(`01 §6.5`) |
| `abil`・`trust` | 実効能力(採点の基礎能力倍率と役満の能力条件)・信頼度 |
| `perfectRef` | 満点基準。劇場とM-1は人気の★で 108/113/118(`PARAMS §12-1`)。無ければ118 |
| `round`・`stage` | M-1のラウンド。`stage`="final1"(決勝ファーストラウンド)/"final2"(最終決戦)/"revival"(敗者復活戦) |
| `forceStyle` | 形式の指定(最終決戦は1本目と別の形式)。無ければ漫才プレイ側でプレイヤーが選ぶ |
| `freezeTemp`・`forceSuberi` | 温度を上げない・手応えを「スベった」に固定(3年目第14週の沈黙中の出番。`PARAMS §12-2`) |
| `debugSkip` | デバッグの出番スキップ(§5) |

**`pm_result`**: `kind`・`turn`・`round`・`stage`・`forceSuberi`(`pm_honban` の写し)/ `style`(使った形式。能力の重みとM-1のネタバレ減点に使う。`01 §6.1`)/ `deki`(出来%)/ `acc`・`netaPow`(診断ヒント用)/ `counts`(判定ごとの数。審査員の技術軸)/ `combos`(成立したコンボの名前)/ `detail={parts:[{kind,tag,pow}×9], comboN}`(審査員の材料。§4.3)/ `score`・`finalTemp`(バランス確認機 `tools/balance_check.html` 用)。

### 3.2 `pm_save` の主なフィールド(v5)

```js
{ v,              // スキーマ版数(§3.3)
  turn, hp, hpMax, idea, money, pop, trust,
  abil:{ボケ,ツッコミ,大喜利,トーク,演技},  // 0..100(03 §2.1・コードの ABILS と同じ)
  parts:[{kind,pow,tag,fmt?}...],           // 所持パーツ
  combos:[], tokusyu:[],                    // 習得コンボ・特殊能力の入れ物(まだ増える所が無い。PLAYBOOK P1-08・P1-09)
  kontoUnlocked,  // コント形式解禁済みか(S-11 で解禁。03_NETA §3.3.1)
  honbanPending,  // 出番日に行動済み・タップ待ちで舞台へ出発前(リロードで再開。01_SUCCESS §5.4)
  m1Alive,        // その年のM-1で勝ち残っている年(落ちたら0)
  m1Best,         // M-1で突破した最高ラウンドidx(3年間通し・-1=未突破)。人気ボーナスは更新時のみ(01_SUCCESS §6.1)
  m1Fps,          // {year, fps:{roundIdx:形式}} その年のM-1ラウンドで使った形式(準決勝のネタバレ減点)
  payMult,        // 劇場出番の出演料の倍率(初期1。EVENTS 07で人気50以上なら×1.3を重ねる。PARAMS §13)
  slump,          // 状態異常スランプ(01 §5.7)。null / {start,end,rollTurn,rolled}=陥った週・抜ける週・途中脱出の判定の週・判定済み
  rentPaid,       // 家賃を払った月(年×100+月。同じ月に二重に払わない。PARAMS §14)
  evWeek,         // {turn,on} その週が「イベントあり」か(週の始まりに85%。§4.2)
  story:{         // 物語・イベントの記録(js/story.js が主に使う。欠けていれば未発生扱い)
    m1Reach,                    // {年: 到達ラウンドidx} その年のM-1の結果(S-07・S-06 などの分岐)
    netaUnlocked,               // ネタ作りの解放(S-09)
    fixedTurn,                  // 週の始まりに固定シナリオを再生した週(その週はランダムイベントもコマンドに結びつくイベントも起こさない。§4.2)
    crisisTrust, silence, route,// 解散危機: 口論直前(第13週)の信頼度・沈黙中か・和解のルート
    tvStage, tv1Turn, tv2Turn, tvChoice,  // テレビ初出演チェーン(04 §2.11)
    lastVerdict, suberiStreak,  // その日の劇場評価("suberi"/"ok")・「スべった…」の連続回数(劇-02・劇-04の条件)
    lastStyle,                  // 直前の劇場出番で使った形式(EVENTS 18「今の打線」)
    thEv,                       // その出番の劇場イベント {turn,id,side:"pre"/"post",played?}
    stageTemp,                  // {turn,v} その出番の開始温度の固定(EVENTS 28)
    stagePop,                   // {turn,v} その出番の評価(客入りの上限・ウケない…・出演料)に足す人気(EVENTS 28=+50)
    sickNext,                   // 「体調を崩す」(21)の週。次の週の始まりに日-05
    s20Pending, suit,           // S-20待ち(1年目のM-1敗退後)・スーツ(S-21: 1/2/3)
    debtOk,                     // 新橋のツケ(S-22)を見た=資金マイナスでもコマンドを止めない
    // M-1決勝まわり(js/judges.js・js/story.js)
    judges,                     // {年: [審査員id×5]} その年の審査員(発表順。S-23で発表・決勝の採点に使う)
    finalRun,                   // {year,playerTotal,retroTotal,top3,rank,deki} 決勝ファーストラウンドの結果(最終決戦の同点判定。deki=1本目の出来)
    pendingHb,                  // 再開する出番(最終決戦・敗者復活戦。最終決戦の前にネタ構成画面へ行くときも先に保存する)
    revival,                    // {year, state:"pending"/"won"/"lost"} 準決勝で落ちた年の敗者復活戦
    revived,                    // {年: true} 敗者復活から決勝に上がった年(1Rの開始温度+10・S-24を出さない・決勝のモブの顔ぶれ)
    ogiri,                      // {id, after, turn} 大喜利のミニゲームの途中(戻るか再開すると null。after=戻った後の続き)
    s08Seen }                   // 好敵手(S-08)を見た(決勝の会話が変わる)
}
```

### 3.3 スキーマを変えるときの決まり

- 版数 `v` を上げ、`migrate(save)` に1つ前の版からの変換を足す(旧版は順送りで今の版になる)。フィールドの追加は「デフォルト値を与えるだけ」の後方互換を基本とする。
- `story` の中の記録を足すだけなら版数は上げない(欠けていれば未発生扱い)。
- 消費削除キー(`pm_honban`/`pm_result`)は揮発なので版数は不要。
- **これまでの版**: v2=`tokusyu` を追加 / v3=1年を53ターンに(同じ年・週へ付け替え)・`story` を追加 / v4=`payMult`・`slump` を追加 / v5=最大体力 `hpMax` を150に(2026-12-17ユーザー決定。今の体力 `hp` はそのまま)。`pm_flags.seen` の古いイベントID(`EV_MISAKI_01`・`EV_JIKKA_01`)は、`loadFlags()` が今のID(N-38・N-30)にも付ける(1周1回の判定を引き継ぐ)。

## 4. エンジンの仕様

### 4.1 シナリオエンジン(紙芝居)

台本(`SCRIPTS.md`・`events/*.md`)を**データ駆動**で再生する共通の再生機。

- **ファイル**: `js/scenario.js`(再生機) + `data/scripts.json`(台本。`tools/scenario/build_scripts.py` が台本mdから作る) + `data/events.json`(イベントの抽選データ。§4.2)
- **画面**: 育成画面内のオーバーレイ(専用HTMLは作らない)。背景+立ち絵+台詞窓。エンジンは画面を直接触らず、`view.on〇〇` のコールバックを呼ぶだけ(描くのは success-play の `makeScenarioView()`)。
- **操作ボタン(2026-07-26ユーザー指示)**: 台詞窓の直下に**ログ/自動/スキップ**の3ボタン(意匠は本編コマンドと同じドット絵風)。窓の子要素として `top:100%` で配置するため、台詞の長さで窓が伸縮しても常に直下に付く。
  - **ログ**: 表示した台詞の履歴を遡って読む窓。**スキップで飛ばした台詞も記録**する(`view.onLog`)。
  - **自動**: 全文表示後に一定時間待って自動的に次へ(タップと同じ `onTap` 経路を通す)。トグル式で、ON中はボタンの色が反転。※待ち時間の具体値(現在1200ms)は**AIの仮置きで未承認**(【提案】`PARAMS.md §3`)。
  - **スキップ**: `handle.skip()` が `say`/`wait` を飛ばし、`eff`/`unlock`/`bg`/`chara` は通常どおり適用しながら最後まで走る。**選択肢に当たると必ず停止**(プレイヤーの決定を代行しない)。終了後、適用された効果だけを「イベント結果」モーダルにまとめて表示する。
- **台本データ形式**(1シーン = step の配列):

```js
{ id:"S-00", title:"約束",
  steps:[
    {bg:"river_dusk"},                          // 背景切替(§6.3)
    {chara:"hero", face:"base", pos:"L"},       // 立ち絵表示
    {say:"美咲", text:"ほんまに行くん?"},          // 話者名+文字送り
    {say:"{player}", text:"約束や。"},            // {player}=主人公名を展開
    {choice:[ {label:"頷く", goto:"A"}, {label:"茶化す", goto:"B"} ]},
    {label:"A"}, {eff:{trust:5}},               // 効果適用(能力/資源/フラグ)
    {jump:"END"}, {label:"B"}, {eff:{idea:3}},
    {label:"END"}, {unlock:"neta"},             // 解放の記録(pm_flags.vars.unlock_neta)
  ] }
```

**step の語彙**(増やすときは本書に追記)

| step | 意味 |
|------|------|
| `bg` | 背景を替える(ID は §6.3) |
| `chara`+`face`+`pos` | 立ち絵を出す・差し替える。1つの pos に1人。同じキャラを別の pos で出すと元の pos からは消える |
| `hide` | 立ち絵を下げる(キャラID か "all") |
| `say`+`text` | 台詞。`fx:1`=演出文字の行、`fast:1`=早口(3倍速)。文の中の《 》は一字ずつゆっくり。`{player}` は主人公名、ほかの `{名前}` は `pm_flags.vars[名前]` で展開(ス-01 の `{能力名}`) |
| `choice` | 選択肢。`{label, goto, cond?}` の配列。`cond` が偽のものは出さない(S-21 の所持金など) |
| `label` / `jump` | 行き先の目印 / そこへ飛ぶ |
| `roll` | `[{w, goto}…]` 重みつきの抽選で分岐(EVENTS 13 の見つかる3:見つからない7 など)。スキップ中も同じく抽選する |
| `when`+`goto` | 条件が真ならラベルへ、偽なら次のstepへ(EVENTS 07 の人気50以上 など) |
| `eff` | 効果を適用する(下) |
| `unlock` | 解放の記録だけ。実際の解放は S-09・S-11 の後にコードが行う |
| `wait` | 指定ミリ秒待つ |

**台詞の step に付けるキー**(step を増やさない。理由は下)

| キー | 意味 |
|------|------|
| `faces` | `{キャラ: 表情}`。表情・ポーズ決めページで確定した表情。いる人の表情プレートを差し替える(次に記録のある台詞まで続く。スキップ中も) |
| `pose` | `{キャラ: "up"/"banzai"/"reach"/"side"/"low"}`。その台詞の間だけ体の絵を差し替える。左右は画面側が決める(左半分に立つ人は右腕=中央側)。無い絵は banzai→up→reach、up→reach の順に代える。舞台にいないキャラの指定は無視。付け方の規則は `CAST` |
| `scene` | `{bg, hide, show:[[キャラ, 位置, 表情?]…]}` 台詞の前に場面を替える(背景→下げる→出す の順)。S-06 連覇宣言(2026-12-20ユーザー指示)で使う |
| `panel` | 画面上部の審査員パネル(S-23)。`{row:[id…]}`=小さく横一列 / `{up:id}`=1人を中央の写真パネルで / `null`=消す。絵は `sprite.body`、無い人は影。見た目は `DESIGN` Layout |
| `phone` | `{chara, bg, face?}` 電話の相手を画面の右4割に出す / `null`=戻す(§6.3) |
| `act` | `{solo, face, poses:[体の絵…], ms}` 短い動き。その step を実行する前に、ほかの人を下げてひとりを中央に出し、体の絵を順に替えてから元の並びに戻す(日-18 の一発ギャグ・日-33。`PARAMS §13`)。`say` 以外の step(`roll` など)にも付けられる。スキップされたら打ち切り、同じ step から続ける |

- **step の番号を動かさない**: 表情・ポーズの確定記録(`data/face_records.json`)と Claude の案(`data/face_suggest.json`)は `台本ID|step番号` で引く。step が増減すると、後ろの台詞の記録が別の台詞を指す。だから上の表のものは台詞に付くキーにしてある。**台本の作り方を変えて番号が動くときは、記録と案の番号も合わせて移す**。
- **条件の判定**(`choice` の `cond`・`when`)は `ctx.cond`(育成画面では `EventEngine.condOk`。§4.2)。無ければエンジン内の簡易判定(minPop/maxPop/minMoney/maxMoney/minTrust/maxTrust)。
- **効果(`eff`)**: `pm_save` のフィールド名と同じキーに増減を書く(`{pop:3, money:-2000}`・`"abil.ボケ"`)。そのほかのキー:
  - `stage.temp`(その出番の開始温度)/ `stage.pop`(その出番の評価だけに足す人気)/ `payMult`(出演料の倍率を掛ける)/ `parts.gain`・`parts.lose`(パーツを得る・失う。打線のパーツも対象で、`pm_lineup` も合わせる)/ `parts.max9`(今の打線のパーツ1つの威力を9に)/ `mark.sick`(次の週に日-05の抽選)/ `slump.end`(スランプを抜ける)/ `flag.X`(物語の記録)/ `abil.random`・`abil.all`。
  - スランプ中は `idea` の増加を1/2にする。
- **表情**: `data/charas.json` の `sprite.faces` にある名前。`base` はプレートなし=体の顔。

| キャラ | 表情 |
|--------|------|
| 主人公 `hero` | `warai/relax/suberi/tsukkomi/odoroki/shinken/kuyashii/katamayu`(片眉=右の眉を上げる) |
| 矢田 `partner` | `warai/relax/suberi/tsukkomi/odoroki/shinken` |
| 枚方 `hirakata` | `warai/relax/shinken` |
| 竹田 `takeda` | `warai/relax/shinken/ikezu`(いけず) |
| 新橋 `shinbashi` | `warai` |
| 小倉 `ogura` | `warai/relax/shinken/suberi/odoroki` |
| 美咲 `misaki` | `warai/relax/shinken`(腕のポーズは無い) |

- **表情・ポーズ決めページ**(`face-editor.html`)**の記録の反映**(2026-12-20ユーザー指示): 編集ページのデータベースの記録を `tools/scenario/import_faces.py` で `data/face_records.json` にまとめ、台本変換(`apply_face_records`)が台詞の step に `faces` と `pose` を付ける。記録のある台詞は、自動で付けたポーズより記録が勝つ(「なし」も記録どおり)。話す人が合わない記録は付けない(行がずれた記録を別の台詞に当てない)。文だけ違うのは承認済みの台詞の直しなので付ける。まだ確定していない台詞は台本の表情・自動のポーズのまま。Claude の案はゲームに入れない(確定したページの案は `import_faces.py` が消す)。記録が増えたら書き出し→`import_faces.py`→台本変換をやり直す。
- **続きの台本**(2026-12-19): `playStory(ids)` で続けて流す2本目からは、前の台本の終わりの背景と立ち絵(表情・位置)から始める(`{carry:true}`・`_scLastScene`)。S-10-win/lose→S-10-end、S-06A→S-06C など。編集ページも同じ続き(`contOf`)と、S-23/S-25/S-26 の部品をつないだ形で読む。
- **立ち位置**: `L/C/R`、4人並びは `L/LC/RC/R`。L・C・R がそろうと3等分、LC/RC があると4等分、L と C だけのときは C を右へ寄せる(立ち絵はバストアップ。`DESIGN` Layout)。pos は `build_scripts.py` の `pos_of` が顔ぶれから決める。
  - **コンビの重ね**(2026-12-19ユーザー指示): 3人以上の場面でコンビ(主人公+矢田 / 枚方+竹田)がそろい、組が2つになるときは、コンビを1か所に重ねる(`scTrioLayout()`・`scPairGroups()`)。手前はしゃべった人(`scPairSpeaker()`)、イベントの始めは主人公・枚方。
  - **手前と奥の並び**(2026-12-20・S-06B): `CL/CR`=中央の2人(しゃべった人が手前)、`BL/BR`=奥の2人(全身を小さく)。これらがあるとほかの並べ方より優先する。奥の大きさ・足の高さ・横位置は【提案・未承認】(全身の高さ=バストアップの窓×0.85、足の高さ=窓×0.18、横位置=画面の20%/80%)。
- **台本変換**(`build_scripts.py`)の表: `BG_KEYS`・`BG_TIME`(場所→背景)、`BG_EVENT`(イベントごとの背景の指定)、`PHONE`(電話の相手)、`ACTS`(短い動き)、`SCENES`(場面の差し替え)、`POS_EVENT`(立ち位置の置き換え)、`POSE_*`(自動で付ける腕のポーズ)。`--check` を付けると照合だけ行う。

### 4.2 イベントエンジン(抽選)

**起き方(2026-12-13 ユーザー決定)**

- **劇場イベント**: 劇場出番の前後で起きるイベント。**ランダムイベント**: 週を使うコマンドの後に起きる普通のイベント。
- **週の流れ**:
  1. 週の始まりに85%で「今週はイベントあり」を内部で決める(プレイヤーには見えない。実機プレイで見直す可能性あり)。
  2. コマンドを選ぶと、まず**そのコマンドの通常の結果**(バイト代・体力など)が入る。イベントありの週は、**そのコマンドに結びつくイベントを30%で抽選**し、当たればそれが起きる。
  3. 外れたら(または候補が無ければ)、**ランダムイベント**を起こす。**固定シナリオがある週は、2と3の抽選をしない**(下)。
  4. イベントなしの週(15%)は通常の結果だけ。
  - 同じ週は1回まで。劇場出番の週・M-1の週も、コマンドの後は同じ流れ。
- **劇場イベント**:
  1. 劇場出番のたびに**100%**何かが起きる。週の1回の数には入れない別枠。
  2. **固定シナリオ(S-xx・テレビ初出演など)が最優先**。その回は劇場イベントを起こさない。
  3. 次に**条件つきのもの(劇-04)を優先**して起こす。**劇-02(スべった…の日)は優先しない**(2026-12-19ユーザー決定): スべった…(ウケない…を含む)の日だけ出番の後の候補に入り、ほかと同じ重みで抽選する。
  4. それ以外は、**出番の前と後の候補をまとめた中から完全ランダムに1本**選び、そのイベントの場面(前か後)で起こす。
- 固定シナリオ・TV・スランプ・家賃はこの枠の外。
- **例外: 1年目第1〜8週(2026-12-14ユーザー決定)**: コマンドの後のイベントは**起きない**。この期間の**チュートリアルイベント**の週は、**週の開始 → イベント発生 → コマンド選択 → 効果表示**の順(`01 §5.1.2`)。
- **固定シナリオがある週は、ランダムイベントもコマンドに結びつくイベントも起こさない**(ランダム=2026-12-21・コマンドに結びつくもの=2026-12-22ユーザー決定)。その週はコマンドの通常の結果だけ。固定シナリオ=S-xx と、テレビ初出演(TV-1〜3)。判定は `js/story.js` の `storyFixedWeek()` で、コマンドの後(出番・本番の前)に見る。
  - 週の始まりに再生した週(`story.fixedTurn`)と、出番・本番の前後に再生が決まっている週は「ある」。
  - 本番の結果しだいで起きるものは、起きうる週をまるごと「ある」とみなす: 1年目のM-1の本番の週(落ちるとその日に S-11)・3年目の3回戦と準々決勝(最高ルートで好敵手 S-08 をまだ見ていないとき)。
  - 先に分からないのは、その出番で初めて人気が35に届いて起きる TV-1 だけ。その週は、ランダムイベントやコマンドに結びつくイベントの後に TV-1 が続くことがある。
- 解散危機の沈黙中(3年目第14〜15週)は、矢田が出る台本を候補から外す(`04 §2.6`)。
- 決まっていてまだ実装していないものは `ROADMAP §1.2`。

**実装**: 抽選のプール(`data/events.json` の `pool`)と、呼ぶ場所(`success-play.html`)

| プール | 中身 | 呼ぶ場所 |
|--------|------|---------|
| `cmd:baito` / `cmd:awase` / `cmd:rest` / `cmd:input` / `cmd:asobi` | コマンドに結びつくイベント | `weekEventFlow()` |
| `random` | ランダムイベント | `weekEventFlow()`(結びつくイベントが外れたとき) |
| `theater-pre` / `theater-post` | 劇場イベント(出番の前/後) | `theaterPreEvent()` が両方をまとめて1本選び、前のものはその場で、後のものは結果の後に `theaterPostEvent()` が再生。劇-02 は `theater-post` に `cond:{verdict:"suberi"}` で入り、スべった日だけ `theater-post` から引き直す |
| `theater-cond` | 条件つきの劇場イベント(劇-04。`prio`・`chance` で判定) | `theaterPostEvent()`。出番の前のイベントが起きた回は起きない |
| `linked` | 前のイベントに続くもの(日-05=「21 体調を崩す」の次の週の始まりに50%) | `sickFollowUp()` |

- **週の始まりの順**: 家賃 → スランプの自然回復 → 固定シナリオ(`js/story.js`)→ 日-05 → スランプの途中脱出の判定 → 主人公の部屋に戻る。
- **基本画面の表示の順(2026-12-14ユーザー指示)**: 数値の増減が続くとき、前の結果が次の表示で上書きされないようにする。
  - **結びつくイベント**: コマンド → イベント → 数値の増減(コマンドの結果のメッセージの後ろにイベントの結果を足す)。タップ待ちはしない(ユーザー了承の流れ)。
  - **ランダムイベント**: コマンド → **数値の増減(タップ待ち)** → イベント → 数値の増減(イベントの結果のメッセージ)。スランプに陥るとき(ス-01)も同じ。
  - **家賃の週**: 前の週のコマンドやイベントの結果を読んで(タップ待ち)から週を進め、家賃を引く。家賃のメッセージの後に週の始まりの場面があれば、それもタップ待ちの後。
  - **週の始まりの最後(2026-12-19ユーザー指示)**: コマンド・イベント・家賃の結果が出ていればタップを待ち、主人公の部屋と「今週はなにをしようかな」に戻す(`weekIdle()`。チュートリアルの週は案内文を残す)。
  - **イベント中の効果の表示**: 効果(eff)が入った後の最初のシステム表示(話し手なし)の下に、具体的な数値を基本画面と同じ色(増=緑・減=赤)で添える(`_scEffPending`)。ログにも残す。
  - 実装: `_msgUnread`(読まれていない結果の種類 cmd/ev/rent)・`waitTap()`(全画面の透明シールド+メッセージ窓の「▼」)。`playScenario()` は読まれていない結果があればタップを待ってから始める(`opt.noGate` で省略)。イベントの結果は `evResultMsg()` が台本の `_scEffLog` から作る。
- **イベント定義**:

```js
"07": { id:"07", pool:"random",   // 抽選プール(上の表)
  script:"07",                    // §4.1の台本ID(EVENTS.md のIDと同じ)
  once:false,                     // true=1周1回(pm_flags.seenで管理)
  weight:6.7,                     // 重み(普通=10・当たり/レア=2・チェーンの1話目=1。PARAMS §13)
  cond:{} }                       // 条件(§9.1 の語彙)
// ほかの項目: chance・prio(theater-cond)/ after・chance(linked)
// 生成: python3 tools/scenario/make_events.py data/scripts.json data/events.json
```

- 抽選器(`js/events.js`)は「条件を満たすものから重み付きで1件」を返すだけ。`once` 済みは除外。台本の再生・記録・効果の適用は育成画面が行う。
- 確認用: `success-play.html?ev=always`(毎週イベントあり)/ `linked`(結びつくイベントを必ず)/ `random`(ランダムイベントを必ず)、`?script=ID`(その台本だけ再生)。

### 4.3 審査員システム(決勝・SCORING §7 の実装)

- `js/judges.js` に審査員10名(`JUDGE_POOL`)を定義: `{id, name, short, lean?, axes:[{k, w, label, ...}]}`(軸の種類 k = form/color/combo/pow/abil/tech/rand。`SCORING §7.2`・`§7.4`)。演芸グランプリの5人(`GP_JUDGES`)・決勝のライバルの値(`FINAL_VALUES`)・モブの組(`M1_FINAL_MOBS`)も同じファイル。
- その年の5名は最初に必要になったとき(第51週のS-23か決勝)にランダムに選び、`pm_save.story.judges[年]` に持つ。**漫才プレイには渡さない**(舞台は審査員を知らなくてよい)。
- 漫才プレイ側はプレイ結果の内訳を `pm_result.detail`(打線の札 kind/tag/pow・成立コンボ数)と `counts` で返し、**採点計算は育成側**で行う(SCORING の式の実装箇所を1箇所に保つ)。
- 流れ(`js/story.js`): 準決勝の後に決勝進出者発表(S-25・`composeS25()` が台本を組み立てる)→ 第51週に審査員発表(S-23・`composeS23()`)→ 第52週に決勝(S-24→舞台→`finalFirstRound`→`showFirstRound`)/ 敗者復活戦(S-26)。3年目は最終決戦(`finalVote`→`showFinalVote`)。

### 4.4 年間カレンダーと固定シナリオ

- 3年×53ターン(52週+12/25の特別ターン。`01 §5.1`・`§5.1.1`)。
- **メインシナリオ(S-xx)は抽選しない**。`js/story.js` が年・週・進行の記録(`S.story`)から決める:

| 関数 | タイミング |
|------|-----------|
| `storyOnTurnStart()` | 週の始まり(チ-01〜07・S-10の打診・S-12・S-14・S-15・S-19・S-22・S-23・S-28・決勝をテレビで見る S-05・S-06A・S-16-D・TV-2) |
| `storyBeforeStage()` | 舞台に上がる直前(S-10・S-13の前半・S-16の楽屋・S-24・S-26の前半) |
| `storyTheaterPlan()` / `storyAfterTheater()` | 劇場出番の結果の後(S-01〜04・S-07・S-09・S-13の後半・S-20・S-21・S-27・TV-1・TV-3) |
| `storyAfterAward()` / `storySemiAnnounce()` / `storyFinalResult()` / `storyRevivalResult()` | M-1の結果の後(S-08/S-25/決勝の採点とS-06B・S-16/S-26の後半) |
| `storyDate()` | 12/25のデート(S-17・S-18) |

- 劇場出番の週は `isTheaterTurn()`、M-1のラウンドの週は `M1_ROUNDS` と `m1RoundAt()`(どちらも success-play)。
- **エンジンへ移植するとき**は、この表を1つのデータファイルにまとめる(PLAYBOOK P7-02)。

### 4.5 エンディング判定(`04 §3.2`)

- **いま**: `openEnding()` の仮の5種(優勝・準優勝など)と、解散の仮の表示だけ。
- **計画(PLAYBOOK P3-03)**: `data/endings.json` に `[{id, cond, priority, title, script}]` を置き、**上から評価**(優先度順・最初に当たったもの)。判定結果は `pm_meta.endings[id]=1` で残し、図鑑UI(P3-04)がこれを表示する。以後はデータの追加だけで増やす。

## 5. 得点計算の実装配置

| 計算 | 実装箇所 | 根拠 |
|------|----------|------|
| リズム判定(ピタッ!〜シーン) | manzai-play | 演奏そのもの |
| 笑い量・出来%(威力×判定×能力×信頼×温度) | manzai-play → `pm_result.deki` | 舞台の上の計算は1か所(2026-07-25確定・`02 §4.5`) |
| ネタコンボの判定(どのコンボが成り立つか) | `js/combos.js`(neta-builder・manzai-play が同じものを読み込む) | 表示(ネタ構成の手応え)と採点(舞台の加点)で同じ判定を使うため。加点そのものは manzai-play だけが行う(`03 §3.5.6`) |
| 客入りの上限(popCap)・劇場評価・人気/発想力/出演料への換算 | success-play | 育成状態(人気)を参照するため |
| M-1の突破判定・ネタバレ減点 | success-play | 同上 |
| 審査員採点(決勝・演芸グランプリ) | `js/judges.js`(success-play が読む) | §4.3 |

> 原則: **「舞台の上」は漫才側、「舞台の外」は育成側**。同じ式を両側に書かない。育成側は出来%を受け取るだけで、計算し直さない。
>
> **【デバッグ・一時的】劇場出番スキップ(2026-12-19ユーザー指示)**: 劇場出番のタップ待ちに「DEBUG 出番スキップ(90%)」ボタン(`success-play` の `#dbg-skip`)。押すと `pm_honban.debugSkip=0.9` を付けて manzai-play へ行き、`debugSkipStage()` が今の打線(しゃべくり/コントの良い方)を**ふだんと同じ `judgeNote()` で全部ピタッ!**で演じたウケ量の90%を出来として返し、すぐ育成へ戻る(採点は舞台側の1か所のまま)。出番の前後のイベントはふだんどおり。ゲームを仕上げるときに両方を消す。

## 6. アセット規約

### 6.1 キャラ絵

- 絵の決まりは `ART_RULES.md`、大きさの規格は `docs/SPRITE_SPEC.md`、作り方は `tools/dotart/README.md`。**鼻・口は描かない**。原画はユーザーが Gemini で作り、`tools/dotart/` のスクリプトで決定論的にドット絵にする(Claude は生成AIを呼ばない・2026-12-17ユーザー決定)。
- **置き場所**: 原画 `images/parts/<キャラ>_source.*` → ゲームで使う絵 `images/px2/`。
  - `<キャラ>_base.png`(体)・`<キャラ>_<ポーズ>.png`(腕のポーズ)・`face_<キャラ>_<表情>.png`(表情プレート)・`judge_<id>.png`(審査員のバストアップ)。すべて **192×192・同じ基準点**なので、体に表情プレートを同じ座標で重ねるだけで合う。
- **一覧**: `data/charas.json`(`name`・`sprite.body`・`facePrefix`・`faces`・`posePrefix`・`poses`)。絵が無いキャラは影(頭と肩)で出す。
- 表示は `image-rendering: pixelated`。大きさは各画面のレイアウトに従う。
- **ネタ作りの演出の絵**: 原画 `images/parts/neta_make_source.gif`(ユーザーが用意した30コマ)→ `images/gacha/neta_make.webp`(216×384 の30コマを6列に並べた1枚。31枚目は、虹色の光の土台にする「光の無い部屋」)。作るのは `tools/dotart/build_neta_make.py`。劣化なしの圧縮なので、元のドットと1点も変わらない。

### 6.2 アイコン・音

- アイコンSVG: `images/icons/`。UIトークン(色・角丸・文字)は `DESIGN.md` が一次情報源。
- 音: 漫才プレイのBGMは mp3 2曲(しゃべくり=`racing_the_high_noon_1.mp3`・コント=`against_the_curb.mp3`。fetch で読むので静的サーバが必要)。SEは全てWebAudio合成(ファイル追加しない)。
- 例外(2026-12-22 ユーザー決定): **ネタ作りの演出の音**は、商用利用できる素材から作った13個のmp3(`audio/gacha/`・合わせて約530KB)を使う(どの場面で何を鳴らすかは `03 §3.2`)。作るのは `tools/audio/build_gacha.py`、出典とライセンスは `audio/CREDITS.md`。素材の1つ(FluidR3 GM)は作者名と許諾の文を載せる決まりなので、タイトル画面から開く `credits.html` に載せている。
  - 音の出口は、文字送りの音と同じ AudioContext(success-play の `ensureAudio()`)。iPhoneは電話などで止められたあと `"interrupted"` になるので、`"running"` でなければ起こす。
  - 読みこむのは、1回/10回の札を開いたとき(絵が先、音はそのあと)。読めない音・音を出せない端末では、その音が鳴らないだけで、演出は止めない。
  - mp3は機種によって頭に短い無音が付くので、鳴り始めを探して、ずれた分だけ飛ばす。
- 例外(2026-12-22 ユーザー決定): ミニゲーム「ひな壇ガヤ」のBGM・笑い声・「し〜ん」は、商用利用できるフリー音源のmp3(`audio/gaya/`)を使う。出典とライセンスは `audio/CREDITS.md`、作るのは `tools/audio/build_gaya.py`。ファイルが読めないときは合成音で代わりに鳴らす。BGMのmp3は、頭の0.05秒の所に目印の音を入れてあり、ページ側がその位置から拍の頭を求める(mp3は読み方によって頭が最大0.05秒ほどずれるため)。大喜利ライブ `ogiri-play.html` も、このBGM・笑い声・「チーン」を使う(2026-12-23 ユーザー「BGM効果音もオーケー」)。

### 6.3 背景

**bg ID = 場所[_時間帯]**。時間帯は `_evening`(夕方。`_dusk` も同じ)/`_night`(夜・深夜・明け方)、無ければ昼。無い時間帯は昼の絵、絵が無い場所は色だけ(success-play の `BG_COLORS`)。

| bg ID | 場所 | 絵 |
|-------|------|----|
| `room` | 主人公の部屋 | 自前(昼/夕方/夜) |
| `backstage` | 楽屋・予選会場 | 自前(昼) |
| `wings` | いつもの劇場の舞台袖 | 自前(昼) |
| `stage` | 劇場の客席・舞台上。漫才プレイの劇場出番の舞台にも使う | 自前(昼) |
| `theater_front` | 劇場の前 | 自前(昼) |
| `osaka` | 大阪(S-17・美咲との電話の相手側) | 自前(昼。夕方・夜は作らない=2026-12-20ユーザー判断) |
| `announce` | M-1決勝進出者発表(S-25) | 自前(昼) |
| `m1_yosen` | 漫才プレイのM-1予選・敗者復活戦の舞台 | 自前(昼) |
| `m1_final` | 漫才プレイのM-1決勝の舞台・S-06 連覇宣言 | 自前(昼) |
| `yada_room` | 矢田の部屋 | みんちりえ(昼/夕方/夜) |
| `apartment` / `street` / `shopping` / `river` / `park` / `cafe` / `famires` | アパートの外/街・駅/商店街/河川敷・土手/公園/喫茶店/ファミレス | みんちりえ(昼/夕方/夜) |
| `izakaya` / `office` / `conbini` | 居酒屋・料理店/事務所/コンビニ | みんちりえ(昼) |
| `ogiri` | 大喜利ライブの会場(S-28) | ユーザーの原画(ミニゲームの会場と同じ絵の、舞台のところ) |
| `studio` / `final` / `sento` | テレビ局/賞レースの決勝会場・演芸グランプリ/銭湯 | **まだ無い**(色だけ。PLAYBOOK P4-02) |
| `awase` | その週のネタ合わせの場所(公園・河川敷・喫茶店のどれか) | 上の3か所の絵(稽-01・N-22・チ-01) |
| `black` / `sepia_flashback` | 暗転/回想 | 色だけ |

- 台本の場所のト書き → bg ID は `tools/scenario/build_scripts.py` の `BG_KEYS`(上から順に見て最初に当たった言葉)と `BG_TIME`。同じ場所の言い直しは背景を出し直さない。場所だけ変わるト書き(立ち絵の指定なし)は同じ顔ぶれのまま続く。
- **イベントごとの指定**(`BG_EVENT`。ト書きの場所より優先・すべて2026-12-20ユーザー指示): 日-22=backstage / 小-03=wings / 稽-01・N-22・チ-01=awase / S-27・倉-3=backstage / 03=theater_front / S-06B=m1_final。
- **絵の作り方**: `tools/bg/build_bg.py` が `data/backgrounds.json`(`{pixel, images:{場所:{day,evening,night: パス}}}`)と一緒に作る。原画を高さ312px・48色のドット絵にして `image-rendering:pixelated` で出す(画面での点の大きさがキャラとそろう。`--raw` で加工なしにもできる)。
  - **自前の絵**: ユーザーが Gemini で作った原画 `images/bg/src/`(`OWN`)→ `images/bg/own/`。プロンプトは `tools/bg/GEMINI_PROMPTS.md`。
  - **みんちりえ**(https://min-chi.material.jp/): `images/bg/mc/`。**規約で素材の再配布が禁止**のため、リポジトリが公開のあいだは git に入れない(`.gitignore`。`build_bg.py` を回せば手元に作れる)。一部だけ使うときは `BG` の3つ目に切り抜き(割合)を書く(喫茶店は手前の丸テーブルを外してカウンター側を切り抜き)。
- **表示の枠**: イベントの絵は**ホーム画面の絵(`#stage`)と同じ枠**(上端 `--sc-bg-top`、下端=台詞窓の上端 `--sc-msg-top`)に `cover` で出す(2026-12-19ユーザー指示)。イベントの始めに前の場所をリセットする(続きの台本は §4.1 のとおり前の場面から)。
- **ホーム画面(コマンド選択)の背景**(`homeBgApply()`):
  - いつも主人公の部屋(room の昼)。主人公は左手前(`#stage.at-room`)。週の始まりの最後に毎回戻る(§4.2 `weekIdle()`)。
  - **ネタ合わせの後**(矢田が並んでいる間)だけ、park / river / cafe からくじで1つ(ネタ合わせのたびに引き直す。保存はしない)。その週にイベントが起きたら、イベントの終わりの場所と時間帯にそろえる(`homeFollowScene()`・2026-12-20ユーザー指示)。絵の無い場所・暗転・回想ならくじの場所のまま。
  - `awase` の台本がコマンドを選ぶ前に出たとき(チ-01)は先にくじを引き、その週のネタ合わせで同じ場所を使う(`awasePlace()`・`_awaseNext`)。編集ページでは awase を河川敷で見せる。
- **電話の場面**(2026-12-19ユーザー指示): 絵の枠を左6割(今の場所と主人公)と右4割(`#sc-bg-split`=相手の場所と相手。左と同じ時間帯の絵、無ければ昼)に分ける(`view.onPhone`)。台本変換の `PHONE`(話者名 → 立ち絵・背景。`美咲(電話)` → misaki・osaka)が、その話者の最初の台詞に付ける(S-19・ス-02・日-35)。台本の終わりで戻す。留守電(日-25)・文面だけ(日-26)は立ち絵を出さない。
- レイヤー順(最背面→前面): 背景 → 立ち絵 → 台詞窓/選択肢。
- 背景画像もエンジン非依存アセット(§9.3)としてv2.0へそのまま渡す(みんちりえの絵は規約の範囲で)。

## 7. 開発・検証の運用

- ローカル: 静的サーバ(`python3 -m http.server 8090` など。mp3 と JSON を fetch するため `file://` 不可)。`README`「動かし方」。
- 実機確認: テスト版のアーティファクト、またはサーバ+cloudflaredトンネルでURL共有。
- 確認用HTML(`*-check.html`等)は使い捨て。一時生成物は `_*` 接頭辞(gitignore済み)。
- コミット単位は「1機能1コミット」。設計変更は md 更新 → 実装の順。

## 8. 既知の技術的リスク・宿題

- **localStorage容量**(5MB目安): セーブは小さいがドット絵をbase64で持たない(必ずPNGファイル参照)。
- **iOS Safariのオーディオ解禁**: 初回タップで `ensureAudio()` 必須(実装済みパターンを踏襲)。
- **Service Worker**(Phase 6・まだ無い): キャッシュ戦略は「プリキャッシュ+バージョン付け」。導入時に本書へ追記。
- **改行コード**: リポジトリの中はLFにそろっている。Windowsの手元でCRLFに変わることがあるので、`.gitattributes` の導入を Phase 5 で検討。

## 9. エンジン移行(完全版v2.0)対応方針

最終完全版は **Godot 4.x(推奨)または Unity**(正式選定はPLAYBOOK P7-01)。移植コストを最小化するため、**HTML版の実装は以下の規約に従う**。移植時に書き直すのは「画面とエンジン層」だけにする。

### 9.1 データはJSON(コードにしない)
- 台本・イベント・キャラ・背景の一覧は `data/*.json`(scripts / events / charas / backgrounds / face_records)。HTML側は起動時に `fetch` で読み、エンジン側も**同じファイルをそのまま読む**=データは移植不要。まだJSの中にある表(審査員・コンボの定義・固定シナリオの週)は、P7-02 の棚卸しでJSONにする。
- JSONには関数を書けないため、**発生条件は宣言で書く**:
  ```json
  "cond": { "minPop": 50, "noHonban": true }
  ```
  評価器は `js/events.js` の `condOk(cond, S, env)`。v2.0 では同じものを GDScript/C# で書く。**キーの語彙は本節が正本**(足すときは追記):

| キー | 真になる条件 |
|------|-------------|
| `minPop`/`maxPop`・`minTrust`/`maxTrust`・`minMoney`/`maxMoney`・`minTurn`/`maxTurn` | 人気・信頼度・資金・週が、その値以上/以下 |
| `kontoUnlocked` | コントが解禁済み(true)か |
| `seen` | そのIDのイベントを見た後 |
| `noHonban` | 劇場出番・M-1のない週 |
| `verdict` | その日の劇場評価(`"suberi"`) |
| `minSuberiStreak` | 「スべった…」の連続回数がその値以上 |

- 効果(`eff`)は §4.1 の宣言形式(`{"idea": 5, "money": -2000}`)。

### 9.2 ロジックは「mdの式+テストベクタ」で固定
- 得点計算・ガチャ分布・成長コスト・会場温度・リズム判定窓は、**設計md(SCORING等)の式を唯一の正**とし、`data/testvectors/*.json`(入力→期待出力の表)を用意する(PLAYBOOK P7-03)。
- **パリティの定義**: HTML版とエンジン版の両方がこのテストベクタを全通過すること(Phase 8-5のQA基準)。

### 9.3 アセットの中立性
- キャラ絵(`images/px2/`)・背景(`images/bg/`)はPNG。どのエンジンでもそのまま使える(Godotはテクスチャのフィルタ無効=`image-rendering:pixelated`相当)。
- BGM/SE: HTML版のSEはWebAudio合成、BGMとネタ作りの演出の音はmp3(§6.2。そのまま渡せる)。エンジン版のSEは (a)合成ロジックを移植 (b)wav書き出しして素材化 のどちらかをPhase 7-4で決定。**譜面のタイミング定義(BPM・拍位置)はJSONで持ち**、音源実装に依存させない。

### 9.4 書き直す層/持ち越す層
| 層 | v2.0での扱い |
|---|---|
| DOM/CSSのUI・WebAudio実装・localStorage | **書き直し**(エンジンのUI/Audio/保存APIへ) |
| `data/*.json`・テストベクタ・ドット絵・設計md | **そのまま持ち越し** |
| セーブスキーマ(`pm_save`等, §3) | JSON構造は維持し**保存先だけ差し替え**(Godot: `user://save.json`) |
