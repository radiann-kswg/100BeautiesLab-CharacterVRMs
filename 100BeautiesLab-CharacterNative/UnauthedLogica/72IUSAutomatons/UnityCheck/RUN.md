# 72IUS の Unity 確認を Claude に引き継ぐ

## 2026-12-30 19:15 JST　通常・武装 r02 の入力検査（GPT／Codex）

[台帳](../models.json) の SHA-256 は `805cf6fdc540fec2962c9f9cbb2603ee98792f827e4e978874fc3e589668e211`。[照合値](armed-r02.json) と照らして `node inputs.cjs All`、`run-unity.ps1 -CheckOnly -Unit All` とも合格。通常・武装の計8本と動作18本が Assets の同名ファイルと一致し、36個の .meta の SHA-256 は更新前後で一致した。全1,213,753頂点、動作2,434キー、灯384キー、JSONと内蔵クリップの1,238,377成分を照合。格納固定の旧台帳は受け付けない。

Unity の起動は Claude 担当。作業コピー直下から下記のコマンド例で8214、全機の順に確認する。以前の武装 r01 の記録は今回の合否に含めない。[制作手順](../Armed/r02/README.md) と [Blenderでの確認シート](../vrm-sheet.png) も参照。

隔離プロジェクトの旧結果・ソースは保持し、次回は IUS72DockR02.Begin と armed-r02/ の武装ファイルを使う。左右開きと上開きの全キー、受けの後退距離、復路、同じ機番の通常VRMのハッシュを検査。撮影では通常F1の BakeMesh を別オブジェクトに固定し、武装の DockSocket へ追従させる。確認シート末尾に opening と out を追加し、動画は従来の271コマの後に格納往復205コマ、計476コマ。旧版と共通再生コードを含む単独コンパイルはエラー・警告0。Unity実再生は未確認。

## 旧記録　2026-12-30 16:38 JST　GPT（Codex）　通常・コア WIP-IUS350-r02、武装 WIP-IUS350-r01、codex-training

**この回は Unity を起動していないよ。** [以前の記録](README.md)と import.log は前回のもの。今回は Claude がサンドボックス外の専用 Windows PowerShell で起動する。作業コピー直下から実行できるよ。

```powershell
$run = '.\100BeautiesLab-CharacterNative\UnauthedLogica\72IUSAutomatons\UnityCheck\run-unity.ps1'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $run -Unit 8214 -CheckOnly
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $run -Unit 8214
# 試運転の結果を確認してから全機
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $run
```

- `-CheckOnly` は Node.js で入力、参照版、共通ソースを読み取り照合する。Unity の起動・配置・C# コンパイルは行わない。機番は 8214 / 8216 / 6264 / 62256、無指定は4機。1機でも通常と武装の全キーを検査し、動画用の撮影だけ一辺320 pxにする。全機は400 px。静止画は各800 px。
- Unity 6000.7.0f1、UniVRM v0.131.5、URP 17.7.0、Linear。起動先は `.cache/pr8-core35/Project` のみ。別の Blender、Unity バッチ、対象プロジェクトの使用中、FFmpeg、CPU・GPU 混雑時は待機する。VRCAvatar_Rufina は操作しない。低優先度、論理CPU最大2個、Job Worker 1、D3D11。既定30分でタイムアウトし、起動したプロセスのハンドルだけを使って終了する。Blender は呼ばない。
- 隔離先の `Assets/IUS72Check/` に VRM、動作、検査コード、専用 asmdef、共通2本の同一コピーを置く。ハッシュの違う既存ファイルは上書きしない。連番と入力表は同フォルダーの `<実行名>~/` に残す。Unity の取り込み対象から外すため末尾にチルダを付ける。再実行は別名。作業コピーの Assets は読み取りのみ。
- [inputs.cjs](inputs.cjs) は [台帳](../models.json)、両コピーの26ファイル、8本の vrm-check.json を SHA-256 で照合する。内蔵クリップと JSON の X 反転後の全成分、時刻、骨名、1頂点1骨・重み1、逆順と保持、材質、灯の配列を確認する。実行版を固定しているので、台帳の更新時は再評価が必要だよ。
- [IUS72Probe.cs.txt](IUS72Probe.cs.txt) は 72TS-Unity-Core350-VRM-r01 と 72TS-Unity-Armored-r07 の Play Mode 起動・読込・撮影方式を使用。インポート済みアセットと VRM 0.x 移行禁止のランタイム読込を両方確認する。共通 AutomatonDeployment の autoCycle は最終キーを飛ばすため、Play Mode の LateUpdate で1コマずつ公開 Sample を呼ぶ。武装は ArmedMotion の自動再生。守り96コマと灯96コマは同じ時刻に調べる。格納は205コマ固定、灯は表情0・定色。格納経路や点滅は原本にない。武装への別VRMの装着、走行、衝突の再計算、キー間の検査は対象外。
- 全コマで実際の骨と JSON、BakeMesh 全頂点による床と全高、拡縮、URP Lit・発光RGB、描画の空白とマゼンタを調べる。位置・復帰差0.01 mm、角度0.01°、拡縮差0.000001、床・高さ差0.05 mm、線形発光RGBの差0.001を上限にした。閉殻は F1・F205 で中心 (0,174.7,0) mm からの最大距離の2倍が小数第1位で349.6 mm、かつ350 mm以内。8214武装は Organ を除く1,520 mmと全体2,060 mmを測る。目視の判断は撮影後に行う。
- 出力はこのフォルダー内の `Runs/yyyyMMdd-HHmmss-fff-All/`、単機は末尾が機番。実行時に絶対パスを表示する。検査値は `results.json` と `frames.csv`、出典は `inputs.json`、起動ログは `play.log`。各機の `<番号>-core.png`、`-normal.png`、`-mid.png`、`-armed.png`、`-rear.png`、`-guard.png` と、同じ順で上から並べた `sheet.png` を確認してね。動画 `cycle.mp4` は24 fps・271コマ。上段は展開、車両の操舵97コマと他機の保持、収納。下段はF88から防御。ローカルの `.cache/72ius-vrm-r01/ffmpeg.exe` で H.264 NVENC を使い、復号したコマ数も照合する。
- 成功の判定はその回の **COMPLETE ファイル**。Unity 側の passed は再生検査だけの結果。ログ、CSV、画像合成、動画まで通った場合だけランナーが COMPLETE を作る。失敗時は FAILED.txt とログ、取得できた数値を参照する。前工程の vrm-*.png や動画と区別してね。

## 2026-12-30 16:38 JST　r02 の入力検査

[台帳](../models.json) の SHA-256 は `5ad8d2ab5d5d767f5d4b197aafd809c401c053064df05a817bb28c9bef45c866`。通常と武装を別々の版で照合。通常は8214・8216・6264・62256の順に三角形235,858・270,470・261,698・284,068、骨81・135・148・151、各9材質。印は機番と同じ骨。制作側と Assets 側で26ファイルが一致。全機合計1,168,076頂点、骨681本、材質延べ74、動作2,434コマ、灯384コマ、JSONと内蔵クリップの1,194,130成分が一致。

次回の隔離先では通常 VRM のみ `Assets/IUS72Check/r02/`。武装 VRM と全動作は従来の位置。検査コードは `IUS72ProbeR02.cs`、起動メソッドは `IUS72ProbeR02.Begin`。旧ファイルと Runs は保持する。既存の IUS72Check.rsp の330参照を使い、旧検査・新検査・共通2本を Roslyn で同時コンパイルしてエラー・警告0。今回は配置・Unity 起動・Play Mode・URP 表示の確認は行っていないよ。

`Runs/20261230-160533-689-8214` は r01 の試運転。results.json は passed だが、ログに RelayService の TaskCanceledException があり、ランナーは FAILED。r02 の再生実績には含めない。

## 2026-12-30 16:04 JST　r01 当時の静的確認

PowerShell 5.1 の構文エラー0、UTF-8 BOM を確認。全機と8214単機で CheckOnly を実行。全機で1,157,105頂点、骨681本、材質延べ74、動作2,434コマ、別に灯384コマ、内蔵クリップとJSONの1,194,130成分が一致した。単機は506コマと灯96コマ。閉殻径349.642 mmは前工程の読み戻し値だよ。

隔離プロジェクトの Library/Bee に残る TSArmoredR07Study.rsp の定義・330参照を使い、Roslyn csc（.NET SDK 10.0.300、C# 9、並列無効）で検査コードと既存の共通2本をコンパイル。エラー・警告0。通常の Assembly-CSharp では UniGLTF.Utils が不足したため、[専用 asmdef](IUS72Check.asmdef.txt) に同参照を含めた。共通コードの修正は不要。模擬CSVで2,434行の受理とキー重複・欠落・異常値の記録・失敗判定の拒否を確認。画像合成のメモリ上の試験と FFmpeg のエンコーダー一覧まで確認した。Unity の再コンパイル、取り込み、Play Mode、実測、GPU 画像、NVENC の実出力は未確認だよ。
