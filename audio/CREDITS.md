# 音の素材の出典とライセンス

`audio/gaya/` = ひな壇ガヤ(試作 `gaya-proto.html`)のBGM・笑い声・「し〜ん」。2026-12-22 ユーザー指示「商業利用可能なフリー音源から使う」。**どの音を使うかは【提案・未承認】**(候補。選ばれなかった音はあとで消す)。

- すべて [Freesound](https://freesound.org/) の **[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.ja)**。商用利用・改変・再配布ができ、作者名の表示は要らない(2026-12-22に各ページのライセンス欄で確認)。
- 作り直し: `python3 -I tools/audio/build_gaya.py <原音のフォルダ>`(切り出す位置・大きさはこのスクリプトが正本)。
- 原音は各ページの試聴用mp3。本採用のときは、Freesoundにログインして元のファイルを手で落とせば、もっと良い音で作り直せる。

| ファイル | 画面の名前 | 原音 | 作者 | 加工 |
|---------|-----------|------|------|------|
| `bgm_funk_100/120/140` | ファンク | [Disco funk loops 001 remix 1 long loop with drums 120 bpm](https://freesound.org/people/josefpres/sounds/567959/) | josefpres | 8小節をくり返し用に切り出し、3つのテンポに直した(音の高さはそのまま) |
| `bgm_pop_100/120/140` | 明るいポップ | [Upbeat loop](https://freesound.org/people/mistermender/sounds/512340/) | mistermender | 同上(8小節・元は125) |
| `bgm_game_100/120/140` | ゲーム音楽風 | [Some Game Music [120bpm]](https://freesound.org/people/Seth_Makes_Sounds/sounds/713035/) | Seth_Makes_Sounds | 同上(16小節) |
| `laugh_room_1〜3` | 客席 | [Audience laughing](https://freesound.org/people/Soundeffects4You/sounds/231258/) | Soundeffects4You | 笑い始めを3か所、2.4秒ずつ |
| `laugh_hall_1〜3` | 大ホール | [Crowd Laughing](https://freesound.org/people/MDRivet/sounds/269461/)(3600人の劇場) | MDRivet | 同上 |
| `laugh_few_1` | 少人数 | [Small Crowd Laughing](https://freesound.org/people/snakebarney/sounds/138112/) | snakebarney | 2.4秒 |
| `shin_wind` | 風 | [wind whistling spooky haunted howling](https://freesound.org/people/squashy555/sounds/331892/) | squashy555 | 音が上がって下がる一吹きを2.2秒 |
| `shin_cricket` | 虫の声 | [synth-cricket](https://freesound.org/people/guitarguy1985/sounds/69439/) | guitarguy1985 | 1.9秒 |
| `shin_bell` | おりん(チーン) | [Small bowl](https://freesound.org/people/airtaxi/sounds/76888/) | airtaxi | 1打を2.4秒 |

## 候補から外したもの(2026-12-22)

- **効果音ラボ**(「寒いギャグで突風が吹く」など): 規約では商用利用・ゲームへの組み込み・GitHubでの公開ともできる。ただしサイトが音声ファイルの自動取得を断っている(AI向けの拒否設定・403)ので、使うときは人がブラウザで落とす。
- **OtoLogic**: サイトが自動取得を断った(403)ため、規約も音も未確認。
- **Freesound 438402**(昔のラジオ番組の客席の笑い声): 表示はCC0だが、番組の録音の権利がはっきりしないので使わない。
- Freesoundも自動の巡回を断る設定がある。音を足すときは、人がログインして落とす。

## ネタ作り(ガチャ)の演出の音の候補【提案・未承認】

2026-12-22 ユーザー指示「効果音の候補を探して、試し見で聴けるようにして」で集めた。**音のファイルは試し見のページ(ネタ作りガチャ演出)にだけあり、ゲームには入れていない。** 4つの組(A ソシャゲ風 / B 番組風 / C 寄席風 / D ピコピコ風)×12場面と、威力9のカードが降りる音で、52個。

- どの素材も、商用利用・改変・再配布ができる。作者名と許諾の文を載せる必要があるのは FluidR3 GM だけ(下の文をゲームのどこかに載せる)。
- 作り直し: `python3 -I tools/audio/build_gacha.py <素材のフォルダ> <書き出し先>`(素材の置き方はスクリプトの頭に書いてある。切り方・重ね方・大きさもスクリプトが正本)。
- SFX Kit は、配布元の説明では、録音や他の音源を使わずプログラムだけで合成した音で、そのプログラムはAI(Claude)で作り、人が全部聴いて承認したもの。AIの利用を申告する販売先では、申告の対象になりうる(Steamは2026年1月に申告の書式を直し、プレイヤーが触れる絵・音・物語・翻訳を対象にしている。報道による)。

| 素材 | ライセンス | 使った音 | 確かめた所(2026-12-22) |
|------|-----------|---------|------------------------|
| [SFX Kit by Wyzowl](https://github.com/wyzowl/sfx-kit) 1.0.0 | CC0 1.0 | A の全部(13個)、B の4個(考える・10枚がならぶ・威力7・8のレア・激レア) | 配布元の `LICENSE` と `README.md` |
| [FluidR3 GM](https://packages.debian.org/source/stable/fluid-soundfont)(楽器の音) | MIT(© 2000-2002, 2008 Frank Wen / © 2008 Toby Smithe) | B と C の全部(26個)、A の10個(考える・ガタガタ・大きなガタガタ以外) | Debian のパッケージの `copyright` |
| [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE)(大太鼓の1打)・[VCSL](https://github.com/sgossner/VCSL)(拍子木にした木の音の1打) | CC0 1.0 | C の11個(考える・光が広がる以外) | それぞれの配布元の `LICENSE` |
| おりん `audio/gaya/shin_bell.mp3` | CC0 1.0 | C の2個(ズドン・10枚がならぶ) | 上の表 |
| [Kenney](https://kenney.nl/) の爆発音 `explosion1` | CC0 1.0 | D のズドン | 音が入っている PyPI の `arcade` 3.3.3 の `License.txt` |
| 計算だけで作った音 | 自作 | D の全部(13個)、A の大きなガタガタ、C の考える | — |

FluidR3 GM の許諾の文:

```
Copyright (c) 2000-2002, 2008 Frank Wen
Copyright (c) 2008 Toby Smithe

Permission is hereby granted, free of charge, to any person
obtaining a copy of this software and associated documentation
files (the "Software"), to deal in the Software without
restriction, including without limitation the rights to use,
copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following
conditions:

The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
OTHER DEALINGS IN THE SOFTWARE.
```
