# 漫才の頂き【芸人育成ゲーム】

> パワプロ「サクセス」をお笑い芸人に置き換えた **育成シミュレーション × リズムゲーム × ハクスラ的ネタ収集** のハイブリッド。
> スマホ（iPhone/Safari優先）のブラウザで動く HTML / CSS / Vanilla JS（ビルド不要）。最終目標は、漫才の賞レース「MIグランプリ」での優勝。

このREADMEはリポジトリの**地図**です。設計の全体像は [`00_OVERVIEW.md`](00_OVERVIEW.md)（司令塔）、いまの進み具合と残りの作業は [`ROADMAP.md`](ROADMAP.md) §1 を参照してください。

---

## 📁 リポジトリ構成

### 設計仕様書（Markdown）
| ファイル | 内容 |
|----------|------|
| [CLAUDE.md](CLAUDE.md) | AIセッション共通の掟（毎回自動で読まれる）と、ドメイン別の正本の一覧 |
| [ROADMAP.md](ROADMAP.md) | **製品完成までの工程表**。現状の棚卸し（完成/仕掛かり/未着手）とフェーズ別の残り作業 |
| [PLAYBOOK.md](PLAYBOOK.md) | **実装チケット集**と作業ログ（運用プロトコル付き） |
| [ARCHITECTURE.md](ARCHITECTURE.md) | **技術設計図**。画面遷移・localStorageスキーマ・シナリオ/イベントエンジン仕様・アセット規約 |
| [PARAMS.md](PARAMS.md) | **確定パラメータの一覧**（数値・確率・閾値の索引。正本は各設計md） |
| [00_OVERVIEW.md](00_OVERVIEW.md) | **目次・司令塔**。概要/世界観/周回設計/設計判断の記録 |
| [01_SUCCESS.md](01_SUCCESS.md) | 育成パート（育成ループ）・賞レース |
| [02_MANZAI_PLAY.md](02_MANZAI_PLAY.md) | 漫才プレイ＝リズムゲーム |
| [03_NETA.md](03_NETA.md) | 育成パラメータ・ネタ構成（打線）・コンボ |
| [04_STORY.md](04_STORY.md) | 物語の骨格・メインシナリオの設計・エンディング図鑑 |
| [CHARACTERS.md](CHARACTERS.md) | 登場人物の設定の正本（人物像・関係・過去・話し方・見た目・登場場面） |
| [CAST.md](CAST.md) | 台本の書き方ガイド（書式・演出方針・編集テイスト指針） |
| [SCORING.md](SCORING.md) | 得点計算（威力×リズム×能力×コンボ）・審査員システム |
| [EVENTS.md](EVENTS.md) | イベントの索引（起き方のルール・全イベント一覧）。台本の本体は [`events/`](events/) の分類ごとのファイル |
| [SCRIPTS.md](SCRIPTS.md) | 固定シナリオ（S-00〜S-28）・チュートリアル（チ-01〜07）・審査員コメント（審-01）・スランプ（ス-01〜04）の台本の全文 |
| [DESIGN.md](DESIGN.md) | **UIデザインシステムの一次情報源**（色/文字/余白/部品トークン＋指針）。全画面のUIはこれに従う |
| [ART_RULES.md](ART_RULES.md) | キャラ絵の決まり・新しい原画を作る手順（Geminiのプロンプトの型） |
| [docs/SPRITE_SPEC.md](docs/SPRITE_SPEC.md) | キャラのドット絵の規格（大きさ・体の中心・ファイル名） |

### ゲーム画面（HTML）
| ファイル | 内容 |
|----------|------|
| `title.html` | タイトル画面（せり上がりの動く絵。ゲームを開くと最初に出る。タップで育成へ、左の端の「システム」でメニューへ進む） |
| `index.html` | 入口（タイトル画面へ移るだけ） |
| `menu.html` | メニュー（3画面・エンディング図鑑・クレジット・遊び方への入口） |
| `credits.html` | クレジット（素材の権利の表記。メニューの下から開く） |
| `success-play.html` | **育成画面**。コマンド・イベント・劇場出番・賞レース・エンディング |
| `manzai-play.html` | 前の漫才プレイ（控え）。譜面・判定・採点の式の置き場所でもある。出番スキップ（デバッグ）はこちらが受け持つ |
| `manzai2/` | 漫才プレイ（リズムゲーム・`02 §4.11`）。2026-12-30に、育成とメニューの漫才プレイをこちらに切り替えた |
| `neta-builder.html` | ネタ構成（しゃべくり・コントの9枠の打線を組む）画面 |
| `js/` | 画面で共有するコード（`scenario` 台本の再生 / `events` イベント抽選 / `story` メインシナリオ / `judges` 審査員 / `gacha` ネタ作りの画面 / `gacha-sound` その演出の音 / `title-sound` タイトル画面の音 / `combos` コンボ判定） |
| `data/` | 台本・イベント・キャラの絵・背景の一覧（JSON。`scripts.json` と `events.json` は設計mdから `tools/scenario/` で作る） |

### 制作用のページ・道具
| 場所 | 内容 |
|------|------|
| `face-editor.html` | イベントの台詞ごとに表情・ポーズ・背景・「間」・キャラOFF・人の配置を決めるページ |
| `gaya-play.html` | ミニゲーム「ひな壇ガヤ」。育成画面から開く（直接開くと、収録と楽屋の練習を選んで試せる） |
| `ogiri-play.html` | ミニゲーム「大喜利ライブ」。育成画面から開く（直接開くと、場面と難しさを選んで試せる）。難しさの試算は `tools/ogiri_sim.js` |
| `tools/scenario/` | 台本md → `data/*.json` の変換 |
| `tools/dotart/` | キャラの原画 → ドット絵の変換と検品（[README](tools/dotart/README.md)） |
| `tools/bg/` | 背景・マイクのドット化と、Gemini用プロンプト |
| `tools/minigame/` | ミニゲーム2つの絵の、Gemini用プロンプト |
| `tools/manzai2/` | 漫才プレイ（`manzai2/`）の道具: 前の漫才プレイから採点を取り出す（`make_core.py`）・点が同じか確かめる（`check_same.js`）・足した叩き方の判定を確かめる（`check_waza.js`）・客席の絵の切り抜き（`build_aud.py`） |
| `tools/ending/` | エンディングの一枚絵の、Gemini用プロンプトと、セピアのドット絵への変換(`build_ending.py`) |
| `tools/title/` | タイトル画面の動く絵の、Gemini用プロンプトと、ドット絵への変換（`build_title.py`）・筆文字の題字を作る道具（`build_logo.py`） |
| `tools/audio/` | ネタ作りの演出の音・タイトル画面の音を作る道具と、ひな壇ガヤの音の切り出し、大喜利ライブの音量の測定 |
| `tools/balance_check.html` | 満点基準・温度倍率を切り替えて舞台を見比べる確認用ページ |
| `tools/check_params.ps1` | PARAMS.md の出典・状態の書き方を機械で点検（PowerShell） |
| `tools/PXFEEDBACK.md` | ドット絵へのフィードバックと、そこから決まったルール |

### 素材・リサーチ
| 場所 | 内容 |
|------|------|
| `images/px2/` | ゲームで使うキャラのドット絵（体・表情プレート・審査員） |
| `images/gacha/` | ネタ作りの演出の絵（30コマ） |
| `images/parts/` | キャラとネタ作りの演出の原画（[README](images/parts/README.md)） |
| `images/bg/` | 背景・舞台・客席・マイク |
| `racing_the_high_noon_1.mp3` / `against_the_curb.mp3` | 舞台の曲（しゃべくり / コント。どちらもBPM150） |
| `audio/` | ネタ作りの演出の音（`gacha/`）・タイトル画面の音（`title/`）・ひな壇ガヤの音（`gaya/`。笑い声は大喜利ライブと漫才プレイでも使う）と、出典・ライセンス（[CREDITS](audio/CREDITS.md)） |
| [research/gacha-tuner.html](research/gacha-tuner.html) | ネタガチャの傾斜と発想力の収支の**調整ツール** |
| [research/neta-gacha-design.md](research/neta-gacha-design.md) | ネタガチャ／発想力サイクルの**設計メモ**（確定値の計算の根拠） |
| [research/powerpro-success-ux.md](research/powerpro-success-ux.md) | パワプロ／パワポケ サクセスUXの**リサーチ** |

---

## ▶ 動かし方

音楽（mp3）と台本（JSON）を読み込むため、`file://` で直接開いても動きません。このフォルダを簡易HTTPサーバーで配信して開きます。

```
python3 -m http.server 8090
```

ブラウザで `http://localhost:8090/` を開くとタイトル画面が出ます。確認用のURL:

| URL | 内容 |
|-----|------|
| `success-play.html?newgame=1` | セーブをすべて消して、最初から始める |
| `success-play.html?script=S-05` | 台本を1本だけ再生する |
| `success-play.html?ev=always` | 毎週イベントを起こす（`linked`=コマンドに結びつくイベントだけ / `random`=ランダムイベントだけ） |
