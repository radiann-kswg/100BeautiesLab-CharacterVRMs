# 通常27機のUnity再生と接地の照合

2026-12-27。試作を同じ条件で読み込んだ記録だよ。[写真と機番別の結果](index.html) はローカルで開ける。数値は [CSV](results.csv)、入力の版は [台帳](input.json) を参照。機番は先頭ゼロを残して文字列として扱う。

| 担当 | 固定した入力 | 実再生 | 床 −0.001 mm 未満 |
| --- | --- | ---: | --- |
| 通常コア | Study35H の Normal35-I（89・124・189）と Finish-13 | 16/16 | なし |
| 制作 | Normal-Surface（11・273・30・27・280） | 5/5 | なし。27・280は浮上 |
| Claude | claude-training の 137ece5、Detail-6 | 6/6 | 00・112・14・20・225。07は範囲内 |

検査対象は表の各1機1版。進行中の Roll16 と別動作の CoreRest・CoreRock、武装姿は含めていない。Claude の同じコミットには **別途 Deploy-35 の再生成4機** もある。[追加確認](rebuilt/README.md) に分けた。27機の版を暗黙に差し替えない。VRM・動作・原本・配置の変更はない。

## 見方

- Unity 6000.7.0f1、Built-in、Linear、UniVRM 0.131.5、Direct3D 11、GeForce RTX 5060 Ti。実際の VRM とペアの JSON を読み、AutomatonDeployment.Bind と autoCycle で24 fps。F1 収納、F88〜118 通常姿、F205 でループ。全27機に対し各205回、計5,535機体コマを確認。F205 のキーは別途直接指定して F1 とも照合した。
- [Unityの記録](play.json) の ok は Humanoid、チャンネル追従、変位、等倍、保持、復帰、寸法、GPU と BakeMesh の一致、シェーダーなどの判定。floorOK を独立に記録。F1半径は中心 (0,174.7,0) mm から最大174.97562 mm。F1との全頂点最大差は実ループ0 mm、最終キー0.000088 mm未満。重複ノード名の自動改名と Compute の符号付き・符号なし比較の警告が出た。シェーダー欠落は0。
- 整数コマは Play Mode の Update 後の姿勢。間の3時点は同じフレーム内で Sample し、元に戻した。GPU の Compute Shader で剛体ウェイトを確認した全スキン頂点の最低 Y を各817時点で取得。F1・14・43・88・118・163・205 の BakeMesh と最低点の差は最大0.000020 mm未満。
- [独立検算](readback/) は VRM 内蔵トラックの並進と回転を照合し、倍精度の線形補間と SLERP、骨ごとの凸包で各4,081時点を再計算。0.25コマごとの同時刻の最低点は Unity と最大0.00192 mm差。両経路で閾値を下回る機番は一致した。この閾値は検査用であり、実機の製造公差や連続時刻の保証には使えない。配置版の参考値は受け渡し時の measurements.csv の0.25コマ刻み。
- 全員の F88・163・205 を個別に正投影撮影。画面占有率に合わせ画角を調整。色・金属度の両テクスチャを持つ材質は通常コアと制作の21機で各1組、Detail-6 の6機で0組。無地の材質自体は有効。
- Claude の Detail-6/README.md と照合。00・112 は着地後の浮きが約3.8／3.5 mm残る。14 の窓と20 の入力線が一時的に最下部になる。新たな接触候補と、実際の貫通は要切り分け。35I の締結・横支持、制作5機の受け渡しにも検討点がある。全身の干渉、荷重、摩擦、自走、URP での外観、採用可否は今回の判定外。

## 再検査

1. 作業コピー直下の `.cache/pr8-core35/Project` に同版の隔離用 Unity プロジェクトを用意する。UniVRM を導入し、配置側の AutomatonDeployment.cs とここの FleetPlay.cs、FleetFloor.cs、FleetFloor.compute を検査用 Assets 直下にコピー。製作プロジェクトは開かない。
2. エディターを閉じ、Python 3.12、NumPy、SciPy と Ground-5/rig.py の依存を用意。ここで `python -B snapshot.py <Study35H> <Detail-6>` 。通常コア担当の別保管ファイルと Claude の作業コピーが必要。受け渡し元の SHA-256 とステージ後の台帳を確認する。
3. Unity に `-batchmode -force-d3d11 -job-worker-count 2 -projectPath <隔離プロジェクト絶対パス> -executeMethod FleetPlay.Begin -logFile <専用ログ>` を渡す。自動終了する。出力は Project と並ぶ FleetResults。GPU が必須。
4. `python -B audit.py` は readback に書き出す。再検証は別の作業コピーで実施し、版の異なる出力を混ぜない。結果を固定するときは FleetResults の input.json・play.json をここに、撮影画像を plates に写して `python -B report.py` 。保管済みの測定データだけでも後者の再集計は可能。
