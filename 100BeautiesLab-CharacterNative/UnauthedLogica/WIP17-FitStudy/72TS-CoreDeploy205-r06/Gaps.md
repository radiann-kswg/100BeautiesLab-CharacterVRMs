# 通常姿で離れた部品を調べる

[制作VRM](../72TS-NormalVRM-r06/README.md) の元にした3本のGLBを、通常姿を保持する102コマ目（0起点）で測定したよ。開いた殻と案内の部品も含めた。部品単位で、別の部品の三角面まで1 mm以内ならつなぐと、3機とも全体が一つにつながる。

| 機番 | 部品 | 検査候補の部品対 | つながりを示す組 | 別計算で示せた距離の上限 mm |
|---|---:|---:|---:|---:|
| 4030 | 491 | 2,439 | 490 | 0.896 |
| 4052 | 991 | 6,430 | 990 | 0.875 |
| 4060 | 1,162 | 7,686 | 1,161 | 0.584 |

1. [standing.py](standing.py) で保存済みの姿勢と参照頂点を読み、外接箱が16.001 mm以内の組を候補にした。
2. [gaps.py](gaps.py) と [distance.glsl](distance.glsl) をBlender 5.3.1のRTX 5060 Tiで実行。頂点から面への投影、辺の貫通、辺どうしの距離を調べた。初回はほぼ平行な辺で外接箱の下限を割る組が7件あった。線分上の2点から差を求めるよう直し、全候補で下限を再照合した。[GPUでの距離と接続検査](connections.json) の最大値は、短い順に結んだときに全体がつながるまでに使った組の最大距離。
3. [witness.py](witness.py) はGPUの値を候補の順序に使い、別途、倍精度で各三角面上の点を選んで距離を計算した。[測った2点の距離](witness.json) は面間の最短距離の上限。1 mm以内の組だけで全体がつながることを再確認した。入力の座標は単精度。

1部品を1節点としている。部品内部の分離、接触と食い込みの区別、伝達荷重、動作中の連続的な接触はこの検査の範囲外。制作VRMの書き戻しでは全三角形の部品座標の差が最大0.000071 mm未満だった。Unityでの再生中の検査は別に行う。

## 再現

Python 3.12、NumPy、SciPyとBlender 5.3.1を使用。作業用ファイルはリポジトリの .cache に生成する。ほかの描画処理と重ならないときに実行する。

```powershell
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/72TS-CoreDeploy205-r06'
$out = Join-Path (Get-Location) '.cache/ts-standing'
$env:OPENBLAS_NUM_THREADS = '1'
python -B "$d/standing.py" $out
blender -b --factory-startup --gpu-backend opengl -t 1 --offline-mode --disable-autoexec --python-exit-code 1 -P "$d/gaps.py" -- $out
python -B "$d/certificate.py" $out
python -B "$d/witness.py" $out
```
