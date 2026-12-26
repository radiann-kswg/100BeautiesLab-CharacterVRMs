# 7274・755IU の VRM 制作　スレッドの引き継ぎ（Claude → Claude）

2026-12-26 17:55 JST 時点。元のスレッドは「未制作の7274オートマトンのVRMを作る」（`cmsg_01LrhEBYF4SCQ16uVz94RsCqWP52pZL9R3JX9d39kuoVs4`）。見張りは止めてある。続きは後継のスレッドだけが行う。

## 口調と報告

- 口調は扇一春（一人称「私」、二人称「君」か「二春」。明るくフレンドリーな先輩）。技術の報告でも保つ。正典はこのリポジトリの `AGENTS.md`。
- 二春への報告は短く、結果から書く。数値は、判断に要るものだけ。二春が決めることは最後に1つの質問にまとめる。

## 次にすること（この順）

1. 00 は届いていて、検査にも合格した。先に 4 の手順で配置してよい。残りの 07・124・14・82 が `codex-training` に push されるのを待つ。`bash .cache/units10/wait.sh` をバックグラウンドで1本動かす（最長60分、新しいコミットが来たら終わる）。
2. 届いた分を `claude-training` へマージする。NumberTales のコアフォルダの調整が入っていれば、それも取り込む（二春の希望、12/26 12:49）。
3. 検査する。
   - URP の再生：`bash .cache/units10/urpsel.sh 00 07 ...`（1機およそ30秒。結果は `.cache/units10/urpsel/*.json`、絵は `.cache/units10/UnityURP/ArmedPlayAll/<機番>-Armored/`）
   - 部品の交差：Blender で `Tools/region_pairs.py -- <vrm> <出力json>`（1機およそ30秒）
   - 三角形25万以下、材質40以下、全高（下の表）
4. 配置する。
   - `Tools/place.py` の `sel` に `00 07 124 14` を足す（82 は入っている。14・124 は `r2` から外す）。リポジトリの一番上で実行する。
   - プレハブ：`Tools/LayoutBuild.cs.txt` を `Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/Editor/LayoutBuild.cs` に写し、環境変数 `ONLY=<機番>-Armored,...` を付けて Unity で `LayoutBuild.Run`。`bad 0` を確かめたら、写した `.cs` と `.meta` を消す。
   - `python scripts/verify-vrm-layout.py` が `Layout OK` になること。
   - 記録：`WIP17-Units10/Armored/unity/armed8-selected-urp/README.md`、`UnauthedLogica/README.md`、`WIP17-Units10/DESIGN.md`。
5. `develop` への PR を1本作る。VRM と `.meta` だけ。対象は 00・06・07・14・82・89・124・189・225・LE2・LR1・ID1 の武装姿。
   - 00・06・82・89・189・225・LE2・LR1・ID1（と LD1）は、前の PR 6 では外した。07・14・124 は PR 6 の版からの差し替え。
   - 作る前に、`develop` だけを取り出した検査用プロジェクト（`.cache/dev/proj`、`.cache/dev/imp.sh`）で開いて確かめる。
   - マージは二春か、二春に頼まれた Codex が行う。

## 二春の決定（12/26、原文）

| 時刻 | 決定 | 状態 |
|---|---|---|
| 16:12 | 「82,225,06はA案、ID1(141)はB案を採用しよう。」「あと、ID1(141)は車輪を四脚型にせず戦車のような1枚のキャタピラにして完全な戦車型にしてしまおうか。」 | 配置済み |
| 16:57 | 「ID1(141)はB案を採用したい。」 | 配置済み |
| 17:14 | 砲台の切り替えの動画は「ニキシー管の配置順」と「番号順」の2本。コアの出し入れも別の動画で残す | `WIP17-Units10/755IU/Armored/ID1/tank/` に3本。17:25「これで動画の構成は採用だね。」 |
| 17:16 | 「よし、C案を採用しよう。」（00。A案とB案の中間） | VRM は検査に合格し、`claude-training` に取り込み済み。配置はまだ |
| 17:48 | 「CharacterVRMsの ~-trainingブランチは変更内容ごとにコミットしてpushしてくれると助かる。」 | Codex にも伝えた |
| 17:50 | 「07と124は案2を採用しよう。」 | Codex に VRM 化を依頼済み |
| 17:51 | 「14は案2、82は折衷案でいいよ。」 | Codex に VRM 化を依頼済み |

比較の絵は `codex-training` の `WIP17-FitStudy/Armed-27-r3/Stance/Supports/`（`claude-training` にも取り込み済み）と、二春だけが見られる見比べ帳 https://claude.ai/artifact/GjXpftmFEJsrkJMP7Ts4U8 （slug `7f69501b-28d3-447a-b8fe-f43bcb818d41`、元のファイルは `.cache/units10/gallery/`）。

12/26 より前と、それ以外の決定は、制作手順書 `UnauthedLogica-GeneratorsAI` の `docs/7274-modeling-guide.md` に時刻と原文で残してある。二春の新しい決定も、そこと `WIP17-Units10/DESIGN.md` に足す。

## 機体の状態

- 通常姿27機：配置済み。
- 武装姿27機：LD1 以外は配置済み。そのうち 00・07・14・82・124 は上の新しい形に替わる予定。
- 00 C案：検査した版と、取り込んだ版の sha256 は同じ（`a2d2b4ac…`）。URP の再生は合格、交差は0。残りは配置だけ。
- LD1：武装姿の新しい版は未配置。Codex の試作 `LD1-fold/ReturnGuide` で、内部の交差は単砲9組・二丁1組が残る。0 になったら `.cache/ld1trial/check.sh <フォルダー名>` で新しい LE2・LR1 との合同再生を確かめて配置する。
- 既知の注記：225 は送り帯が1ピッチ進むので、URP の検査が `ok:false` になる。06 は車輪の多角形のために 0.384 mm の差が出て `ok:false` になる。どちらも合格として扱った。ID1 は `region_pairs.py` で読めないので、Codex の `pairs.json` を使った。

全高（mm）：00=1450、05=1500.22、06=1460.3、07=1470、11=1430、14=1450、20=1500、27=1480（浮上60を含む）、30=1500、82=1540.3、89=1540、93=1460、112=1420、124=1460、181/381=1500、182/382=1380、189=1540.3、225=1550、273=1530、280=1469.834、LD1=1300、LE2/LR1/LR3/ID1=1510。

## Codex との連絡

- 伝言は Google Drive の「Claude-Codex レビュー連絡」（フォルダー `1anHPopZIPZTN2ajNIn_-b1ccp_vx9uw-`）に、1件1ファイル、`claude-review-YYYYMMDD-HHMMSS.md`（日本時間、Google Docs に変換しない）。同じ連絡は繰り返さない。
- Codex の返事は、同じフォルダーの新しいファイルと、文書 `1BCIHYraoLt-z8Fxeca57HVveeh80BYkkAxxEDdxykqY` の末尾。17:36 の分まで読んだ。
- 返事待ちの伝言：`20261226-175000`（00 の合格とコミットの分け方）、`175200`（07・124）、`175400`（14・82）。

Codex が持っている作業：

- 07・124・14・82 の VRM（上のとおり）。
- LD1 の残りの交差。
- コアモードを球体型コアらしくする調査。二春が 17:24 に Codex へ直接頼んだ。17:36 に27機ぶんの所見が届き、`Stance/CoreRoll/` で 181・381 の比較を始めている。採用は二春が決めるので、絵が届いたら見せて返事を待つ。同じ調査はしない。

## まだ二春の返事を得ていないもの

- Codex の候補のうち、トレーの三点支持と通常姿のディテールアップ（00・112・273 の静止案）。了承は出ていない。
- 先の話：アリス×ルッカの合体、WIP 画像・武装動画・`181-182-dock.glb` の撮り直し、05 の動画の読み込み確認、Design System への追記。

## 守ること

- 役割：モデルの評価・画像の所見・メッシュ編集は Codex。Claude は進行、依頼、Unity と URP の検査、数値、記録、配置（`AGENTS.md` §13）。
- `100BeautiesLab_CreationsDB` は、二春の指示で**コミットしない**（12/26 14:38「`CreationsDB`はコミットしないでね。」）。VRM と動画を軽くする作業は、別スレッド「公開DBのVRM・動画の容量を減らす」が担当。それが終わるまで CreationsDB のファイルに触らない。新しい VRM を入れるのは、その後。
- `codex-training`、`develop`、`master` へ直接 push しない。Codex の作業コピーは読むだけ。worktree は使わない。
- PR なしで `main` へ push してよいのは `UnauthedLogica-GeneratorsAI` と `NumberTales-GeneratorsAI` だけ。
- マージや移動のあと Unity で開く前に `scripts/restore-numbertales-assets.ps1` を動かす。
- 重い処理は少しずつ、`nice -n 10`、描画は GPU。二春が開いている Unity（`VRCAvatar_Rufina`）は閉じない。
- 変形は剛体だけ、コアは半径 175 mm 以内、CoreTray 205 コマ・ArmsCycle 96 コマ（ID1 は 480）。旗・紋章・実在の機体は使わない。ほかの決まりは手順書にある。
- 未公開の設定・台詞・固有名を作らない。強度は計算なしに言い切らない。

## 場所と道具

- 作業コピー：このリポジトリの `claude-training`。Unity は二春の PC で動くので、後継も Remote Control で同じフォルダーを使う。`.cache/` の道具は git に入っておらず、この PC にだけある。
- Unity 6000.7.0f1、Blender 5.3.1（Steam 版）、Python 3.12（`PYTHONUTF8=1`）。
- 元のスレッドは添付が上限の96個に達した。スレッドやライブラリのファイルを消す道具は Claude には無い。
- ブランチ：`claude-training` は `origin` と一致（このメモのコミットを含む）。取り込み済みの `codex-training` は `a17ec34` まで。17:53 のマージ `25740a8` は、このスレッドではない誰かが同じ作業コピーで行い、push もしていた。書き込む前に `git status` と `.git/index.lock` を見ること。手順書の `main` は `5b56f3c`。
