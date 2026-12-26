# 武装4機の輪郭試作　Unity Play Mode の確認

Codex が隔離プロジェクトで Unity 6000.7.0f1、UniVRM 0.131.5、Built-in、D3D11、GeForce RTX 5060 Ti を使用。試作4機のVRMと動作・灯のJSON 14点をUnityで読み込んだファイルとSHA-256で照合した。全4機で有効な Humanoid を確認し、24 fps 相当で計1,494姿勢を検査した。

[コア台を引き出した背面 F88](Group1-87.png) ／ [装備が作動中の正面 F31](Group1-235.png) ／ [機番別の測定値とファイルのSHA-256](play.json)

いずれも上段左から LE2、LR1、下段左から 89、189。正面では LE2 の四角い肩枠と LR1 の上向きの分岐、89 の開いた側枠と 189 の4段の受けが見分けられる。カメラは機体ごとに見切れを避けて合わせている。寸法比較には [固定縮尺の装備動作](../Cycle.png) を参照。

|機番|コア台|装備動作|受け取り|台の移動量|カスタム表情数|
|---|---:|---:|---:|---:|---:|
|89|205|96|なし|490 mm|0|
|189|205|96|なし|490 mm|0|
|LE2|205|96|145|552 mm|10|
|LR1|205|96|145|552 mm|10|

コア台の保持中 F88〜118 と復帰時 F205、装備動作の始終点で、検査した骨位置・向きのずれは0。LE2 と LR1 では灯の表情ウェイトの指示値との差も0。骨の変換と動作表の比較値 `trackError` は最大0.000253未満。位置差（m）と単位方向ベクトル差の大きい方を1,000倍した値なので、距離のみを示す値ではない。

受け取りは LE2・LR1 の単体動作。今回の再生検査には LD1 との同時再生、機体間干渉、URP、本体プロジェクトの差し替えを含めていない。既存の合体記録を使った交差検査は [Hosts](../Hosts/README.md) を参照。

## 再確認

手元の試作と記録を再照合するには、Python 3.10 以上でこのディレクトリの `python -B verify.py` を実行する。Unityの再起動は不要。VRM・JSONのSHA-256、各動作の対象とコマ数、データ長、Unityでの測定値を照合する。

再生からやり直す場合は次の手順を用いる。

1. リポジトリ直下の `.cache/wip17/Unity/` に同じUnityとUniVRMの隔離プロジェクトを用意する。Built-in を使用し、[ArmedMotion.cs](../../../Armed-27/Tools/ArmedMotion.cs) と [PlayOutline.cs](PlayOutline.cs) を隔離側の `Assets/` 直下にコピーする。
2. [Ports](../Ports/) と [Hosts](../Hosts/) の4機の `*-Armored-WIP.vrm` と `*-Armored-*.json` を、機番別フォルダを挟まず隔離側の `Assets/Outline4/` にコピーする。対象ファイルは [play.json](play.json) の各 `sha256` 欄で照合できる。
3. Unity を `-batchmode -force-d3d11 -projectPath "<隔離プロジェクト絶対パス>" -executeMethod PlayOutline.Begin` で実行する。スクリプトは Play Mode 終了時に自分で終了コードを返す。終了コード0と隔離側の `PlayOutlineResults/` に新しい4件の記録が出たことを確認する。
4. 記録を更新する場合のみ `python -B verify.py --collect` を使う。隔離側の再生コードと入力を照合し、このフォルダの `play.json` と2枚の集合写真を更新する。
