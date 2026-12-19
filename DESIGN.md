---
name: パワフル漫才 (Powerful Manzai)
version: alpha
description: パワプロ「サクセス」オマージュのポップでレトロな芸人育成ゲームUI。ネイビーの太い縁取り・クリームの面・原色ポップ・日本語ドット文字・ハードな3Dドロップシャドウ・自作ピクセルアイコンが核。
colors:
  ink: "#16234f"          # 主線・文字・縁取り(ネイビー)。ほぼ全ての境界線とドロップシャドウに使う
  ink-deep: "#0a1130"     # アプリ最外周・レターボックス・暗い舞台背景
  cream: "#fff8e6"        # パネルの面(明るい)
  panel: "#fbf2dc"        # パネルの面(やや沈んだ)
  white: "#ffffff"
  yellow: "#ffce2b"
  red: "#ff5252"
  blue: "#34a6ff"
  green: "#3ccf6e"
  orange: "#ff9a3c"
  purple: "#b06bff"
  # ネタパーツの種別カラー(育成・ネタ構成・本番ノーツで共通)
  kind-tsukami: "#b06bff"
  kind-furi: "#34a6ff"
  kind-boke: "#ffce2b"
  kind-tsukkomi: "#ff7a5c"
  kind-ochi: "#3ccf6e"
  # 能力グレードのヒート配色(パワプロ準拠: 金→桃→赤→橙→黄→緑→水→灰)
  grade-s: "#f3b500"
  grade-a: "#ff5e9c"
  grade-b: "#ff2d2d"
  grade-c: "#ff8a1f"
  grade-d: "#ffd60a"
  grade-e: "#3ccf6e"
  grade-f: "#39c5e0"
  grade-g: "#8a93a8"
typography:
  logo:                   # タイトルロゴ・大見出し(ドット文字＋太いネイビー縁取り)
    fontFamily: DotGothic16
    fontWeight: 400
    letterSpacing: "0.02em"
  heading:                # 画面見出し・モーダル見出し
    fontFamily: DotGothic16
    fontWeight: 400
  number:                 # 手応え・スコア・能力値などの大きな数字(等幅)
    fontFamily: DotGothic16
    fontWeight: 400
    fontFeature: "tabular-nums"
  label:                  # ボタン・チップ・コマンド名などUIラベル
    fontFamily: DotGothic16
    fontWeight: 400
  body:                   # 流れる文字・本文。可読性最優先(ドット文字を使わない)。※イベントの台詞はドット文字(2026-12-14)
    fontFamily: "Hiragino Maru Gothic ProN, BIZ UDGothic, Yu Gothic"
    fontWeight: 800
    lineHeight: 1.5
  caption:                # 注釈・補足
    fontFamily: "Hiragino Maru Gothic ProN, Yu Gothic"
    fontWeight: 700
    fontSize: 11px
rounded:
  pill: 999px             # 主要ボタン・チップ・バッジ
  lg: 18px                # 大パネル
  md: 14px                # 中パネル・アイコンタイル
  sm: 10px                # 小要素・スロット
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
components:
  appFrame:               # 全画面共通の外枠
    backgroundColor: "{colors.ink-deep}"
    width: 520px
    height: 100dvh
  button:                 # ポップなピル型ボタン(3D影＋押下沈み)
    backgroundColor: "{colors.red}"
    textColor: "{colors.white}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "14px 32px"
  panel:                  # クリーム面＋ネイビー太縁＋ハード3D影
    backgroundColor: "{colors.cream}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "{spacing.md}"
  commandIcon:            # コマンドの丸み四角タイル(フラット単色＋白ピクセルアイコン)
    rounded: "{rounded.md}"
    size: "56px"
  numberHero:             # 手応え/スコア等のヒーロー数字バッジ
    backgroundColor: "{colors.cream}"
    textColor: "{colors.red}"
    typography: "{typography.number}"
    rounded: "{rounded.md}"
---

# パワフル漫才 — DESIGN.md

> 本ファイルは UI の一次情報源。新しい画面・部品を作るとき、色・文字・余白・部品はここのトークンに従う。
> 既存実装は各 HTML の `:root` CSS 変数に同等のトークンを持つ（順次このファイルへ集約・統一する）。

## Overview
- **コンセプト**: 「パワプロ・ポップ × レトロゲーム」。明るく親しみやすい原色ポップに、日本語ドット文字（GBA/パワポケ世代）と、ハードな立体感（太いネイビー縁＋下方向のベタ影）を重ねる。
- **トーン**: 子供っぽくなりすぎない。グラデや影で適度な厚みを出すが、ベースはフラットでクッキリ。
- **対象**: モバイル縦持ち（iPhone/Safari 優先）。最大幅 520px のアプリ枠を中央寄せ、外側は `ink-deep` のレターボックス。

## Colors
- **ink（ネイビー #16234f）が主役**。境界線・文字・3D影のほぼ全てに使う「ゲームの骨格色」。
- **面はクリーム**（`cream`/`panel`）。原色ポップ（`red`/`blue`/`yellow`/`green`/`orange`/`purple`）はアクセント・カテゴリ識別に。
- **種別カラー**（ツカミ=紫 / フリ=青 / ボケ=黄 / ツッコミ=朱 / オチ=緑）は、育成・ネタ構成・本番ノーツで**必ず同じ色**を使い、横断で意味が通るようにする。
- **能力グレード**は金(S)→桃(A)→赤(B)→橙(C)→黄(D)→緑(E)→水(F)→灰(G)のヒートスケール（パワプロ準拠）。
- コントラスト: 文字・アイコンは原色面の上では `ink` または `white`。暗背景（舞台・status）では `white`。

## Typography
- **2系統を使い分ける**:
  - **ドット文字（DotGothic16）= 表示用**: ロゴ・見出し・数字・UIラベル。レトロ感の核。等幅数字（`tabular-nums`）でスコア類が安定。
  - **可読フォント（丸ゴシック）= 本文用**: **流れる文字（漫才プレイのノーツ等）**。ドット文字は動く・小さい文字で視認性が落ちるため、流れる文字には使わない。
  - **イベントの台詞(シナリオの台詞窓・ログ)はドット文字**(2026-12-14ユーザー指示: サクセス画面のメッセージ窓と統一)。
  - **台詞窓の文字色(2026-12-16ユーザー指示)**: 台詞・システム表示=`ink` / **演出文字**(（ざわ…ざわ…）など効果音や空気を文字で見せる行)=**青 #2f6fd0** / **人名とコンビ名=オレンジ #e06a00**(2026-12-16ユーザー承認) / 効果の上がる・下がるは従来どおり緑・赤。
- 大きな数字は「白縁＋ネイビーの段差影」で立体化（手応え・スコア）。
- ドット文字は `-webkit-font-smoothing: none` でくっきり表示してよい。

## Layout
- 全画面 **`appFrame`**: `position:fixed; inset:0; max-width:520px; margin:0 auto; height:100dvh`（`100vh` は使わない＝アドレスバーで見切れる）。viewport は `viewport-fit=cover, maximum-scale=1, user-scalable=no`。`env(safe-area-inset-*)` を考慮。
- 縦積みが基本。スクロールは極力避け、1画面に収める設計（収まらない時のみ内部スクロール）。
- PWA: `display:standalone` のマニフェストで「ホーム画面に追加」→全画面起動。
- **ホーム画面(コマンド選択)の背景は主人公の部屋**(2026-12-19ユーザー決定)。上の段(`#stage`)に、イベントの自室と同じ絵(`data/backgrounds.json` の room・昼)を敷き、主人公(と相方)が全身で中央に立つ。舞台の小道具(緞帳・スポットライト・床・センターマイク)は出さない。絵が読めないときは今まで通りの舞台の見た目。**ネタ合わせの後(矢田が並んでいる間)は、公園・河川敷・喫茶店のどれかがランダムで出る**(2026-12-19ユーザー指示)。**イベントの場所の絵も同じ枠**(上端=ホーム画面の絵の上端、下端=台詞窓の上端。上のシステム欄の高さの帯は場所の色。2026-12-19ユーザー指示「ホーム画面のサイズに合わせてイベント時も上部カットして」)。
- **イベント(紙芝居)の立ち絵はバストアップ**(2026-12-18ユーザー指示「イベント中はフルサイズではなくバストアップでいい」)。ドット絵は体の画像の頭〜胸(上から136行。窓の幅は横42〜150。**横は切らない**ので、腕のポーズ(2026-12-18・`CAST`)で伸ばした腕は窓の外へ出て、隣の人より手前に描く)を見せ、窓の高さは育成画面の全身(clamp(150px,25dvh,224px))の0.8倍(2026-12-18ユーザー指示「0.8倍くらいにズームアウト」。顔は全身のときの約1.1倍)。シルエットのキャラも同じ大きさの頭と肩。並びは 1人=中央か左右 / 2人=画面の1/4と3/4(左と中央の2人のときも中央の人を3/4へ)/ 3人=3等分 / 4人=4等分で小さく。下端は台詞窓の上端。

## Elevation & Depth
- **署名となる立体表現**: `box-shadow: 0 <N>px 0 var(--ink)`（下方向に**ベタなネイビーの段差**）＋必要に応じて柔らかい影 `0 <N>px <M>px rgba(0,0,0,.3)`。ガラスのような光沢（白いハイライト）は**多用しない**（コマンドアイコンは光沢なしのフラット）。
- 押下: `:active{ transform: translateY(<段差>px); box-shadow: 0 1px 0 var(--ink); }` で「物理的に沈む」感触。
- 縁取り: 2〜4px の `ink` ソリッド。要素が大きいほど太く。

## Shapes
- ボタン・チップ・バッジは **ピル（`rounded.pill`）**。
- パネル・モーダル・アイコンタイルは **角丸四角**（`lg`/`md`）。**真円は避ける**（コマンドアイコンは角丸四角に統一）。
- スロット等の小要素は `sm`。

## Components
- **button**: ポップなピル。原色グラデ面＋`ink`縁＋3D影、押下で沈む。テキストは白・ドット文字。
- **panel**: クリーム面＋`ink`太縁＋ハード3D影。モーダル/ボードの基本。
- **commandIcon**: 56px の**角丸四角タイル**。フラット単色（コマンド毎の識別色）＋**白の自作ピクセルアイコン（32×32, crispEdges）**。光沢・グラデ・真円は使わない。
- **numberHero**: クリーム/金のバッジに大きな赤い等幅数字（白縁＋段差影）。手応え・スコアに。
- **アイコン全般**: 絵文字ではなく**自作ピクセルアート（32×32, 1px自動アウトライン）**を基本とする。`images/icons/*.svg`。

## Do's and Don'ts
- **Do**: ink を骨格に据える / 種別・グレードの配色を横断で統一 / 表示=ドット文字・本文=可読フォントの使い分け / 3D影＋押下沈みで手触りを出す / 1画面に収める。
- **Don't**: `100vh` を使う（→`100dvh`） / 真円のアイコンタイル / ガラス光沢の多用 / 流れる/長い文章にドット文字 / 種別色をバラバラに使う / 絵文字をそのままUIアイコンにする。
