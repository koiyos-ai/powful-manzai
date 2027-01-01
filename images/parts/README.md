# images/parts ─ ドット絵のもとになる原画と部品

ここにある絵は `tools/dotart/` などがドット絵(`images/px2/`・`images/gacha/`・`images/final/`)を作るときに読む**原画**。ゲームは直接読まない。
**原画は消さない・上書きしない**(作り直せるように残す。`tools/PXFEEDBACK.md` R-05)。

## 新キャラの原画(ユーザーが Gemini で作ったもの)

| ファイル | キャラ | 読むスクリプト(`tools/dotart/`) |
|---|---|---|
| `hirakata_source.png` | 枚方 | `build_hirakata.py` |
| `takeda_source.png` | 竹田 | `build_takeda.py` |
| `shinbashi_source.jpg` | 新橋 | `build_shinbashi.py` |
| `ogura_source.jpg` | 小倉 | `build_ogura.py` |
| `misaki_source.jpg` | 美咲 | `build_misaki.py` |
| `misaki_namida_source.jpg` / `misaki_nakiwarai_source.jpg` | 美咲の表情「泣く」「泣き笑い」(2027-01-01 ユーザーの原画) | `build_misaki_namida.py` |
| `kawanishi_source.png` | 川西(真剣ですか) | `build_kawanishi.py` |
| `umeda_source.jpg` `kugenuma_source.jpg` `shimamoto_source.jpg` `asahi_source.png` `tamagawa_source.jpg` `kitamura_source.jpg` `watanuki_source.jpg` `nakatsu_source.jpg` `keihin_source.jpg` `manda_source.jpg` | MIグランプリ決勝の審査員(バストアップ) | `build_judges.py` |
| `hero_mayu_source.png` | 主人公の表情「片眉」 | `build_katamayu.py` |

## 場面の絵の原画(ユーザーが用意したもの)

| ファイル | 場面 | 読むスクリプト(`tools/dotart/`) |
|---|---|---|
| `neta_make_source.gif` | ネタ作り(ガチャ)の演出。机で考え込んで、ひらめくまで(360×640・30コマ・2026-12-22) | `build_neta_make.py` |
| `final_board_source.gif` | 決勝の採点ボード。空席の審査員席と大きなモニター(360×640・30コマ・2027-01-01。使うのは1コマ目だけ) | `tools/bg/build_final_board.py` |

## 主人公と矢田

全身の原画は1つ上のフォルダにある(`images/hero.png`=立ち姿 / `images/hero_up.png`=挙手 / `images/yada_source.png`=矢田)。
このフォルダにあるのは表情の部品。どれも全身の原画と同じキャンバスなので、(0,0) で重ねれば位置が合う。

| ファイル | 内容 | 使い道 |
|---|---|---|
| `hero_noeyes.png` / `yada_noeyes.png` | 目と眉を消した素顔の全身 | 表情を重ねる土台(`build_faces.py`) |
| `hero_eyes_<表情>.png` / `yada_eyes_<表情>.png` | 目と眉だけ。`warai`=閉じ目 / `suberi`=困り眉 / `tsukkomi`=吊り眉 / `odoroki`=見開き | 同上。`eyes_warai` は表情キー `relax`(リラックス・‿型)になる。笑顔 `warai`(∩型)はそれを上下に返して作る(`build_faces_dots.py`) |

## 新キャラを頼むときの見本

`gemini_ref_hero.png` … `images/hero.png` を白い背景にしたもの。Gemini に「この絵柄で」と渡す1枚目(`tools/dotart/GEMINI_PROMPTS.md`)。
