# 72TS r07　通常姿とコアモード

[Unityの3機比較](index.html)　[武装Hとの位置合わせ](carrier.md)　[武装版VRM](../72TS-ArmoredVRM-r07/README.md)

| 機種 | 通常姿の変更 | 全高 | 三角形 | 外から見える部分 |
| --- | --- | ---: | ---: | --- |
| [4030](../72TS4030-Detail-r07/README.md) | 足の甲に8 mmのふくらみ、伸縮板48枚に丸みを付けた | 610 mm | 105,274 | [足](4030-102-detail.png) ・ [甲の接写](4030-102-close.png) |
| [4052](../72TS4052-Detail-r07/README.md) | 接地板256枚の山形の溝、伸縮部320点の面取り | 600 mm | 138,730 | [車輪](4052-102-detail.png) ・ [接地板](4052-102-close.png) |
| [4060](../72TS4060-Pivot-r07/README.md) | 前の半球を412 mm引き出し、座を中心に45度旋回 | 600 mm | 104,342 | [正面](../72TS4060-Pivot-r07/4060-102-front.png) ・ [銘板](../72TS4060-Pivot-r07/4060-102-plate.png) |

## Unityでの再生

Unity 6000.7.0f1、UniVRM 0.131.5、RTX 5060 Ti。各機の制作VRMを個別に読み込み、埋め込みのCoreDeployを[専用プレイヤー](../72TS-Unity-Normal-r06/TSNormalPlayer.cs.txt)で再生した。24 fpsの0〜204コマ、全359キー時刻と直前・直後の単精度時刻を合わせ、重複を除いた各1,271時点を検査。0と204が収納、102が通常姿。初期姿勢と通常姿・収納時にUnityで変形後の全頂点も取得したよ。

| 機番 | 収納半径 mm | 代表座標の最大差 mm | 往復の最大差 mm | 許容差を超えた時点 |
| --- | ---: | ---: | ---: | ---: |
| 4030 | 174.931671 | 0.00009421 | 0.000000 | 0 |
| 4052 | 174.931671 | 0.00005960 | 0.000000 | 0 |
| 4060 | 174.931671 | 0.00007418 | 0.000000 | 0 |

全ノードの局所座標と角度は0.01 mm、0.01度を許容値とした。代表座標は接地板、左右の殻、頭部、銘板、取っ手から測定。詳細は[4030・4052](results.json) と [4060](../72TS4060-Pivot-r07/results.json)の実測を参照。照梅印は頭部銘板にあり、閉じた球の外からは機番が見える。断面表示の画像と、遮る部品も含めた正面画像は分けてあるよ。

## 格納時の収まりと干渉

[4030と4052の検査](sweep.json) は保存したVRMから逆バインド行列で各部品の頂点を復元し、各359時点の向き付き外接箱をBlender 5.3.1のGPU計算で比較した。固定された頭部内の210組を除く。4030は甲と台板の段差を保つため、4個の足をそれぞれ上下2つの箱で検査。支持面の接触は許容し、0.0005 mmを超える食い込み候補は4030が延べ37,003,925組中0、4052が162,093,885組中0だったよ。

球殻とレールは別に検査した。収納時に球殻の内面まで残る距離は4030が2.718 mm以上、4052が1.057 mm以上。[4060の検査](../72TS4060-Pivot-r07/clearance.json)では0.541 mm以上。4060の内部1,122点は形と動きが同一のr06のGPU結果を引き継いだ。

格納半径には殻と支持部も含む。STEP間を連続的につないだ機械の運動、荷重、駆動、原寸外装の復元や武装Hへの移載中の干渉は今回の検査範囲外だよ。

## 再現

リポジトリ直下から実行。r06の検査環境で今回の2機を選ぶ。4060は同じUnityスクリプトに -Pivot4060 を単独で付ける。3機を比較するページは隣の4060の画像も参照する。

```powershell
$fit = "100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy"
$work = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
python -B "$fit/72TS-Sweep-Normal-r06/sweep.py" $work --detail
blender -b --factory-startup --gpu-backend opengl -t 1 --offline-mode --disable-autoexec --python-exit-code 1 -P "$fit/72TS-Sweep-Normal-r06/gpu_check.py" -- $work --detail
& "$fit/72TS-Unity-Normal-r06/run-unity.ps1" -Details
```
