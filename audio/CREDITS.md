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
