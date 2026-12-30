# 72TS4052 通常姿 r07　車輪の接地板とスポーク

[制作VRM](72TS4052-Normal-r07-WIP.vrm) ｜ [殻付きCoreDeploy](72TS4052-CoreDeploy205-r07.glb) ｜ [再読込と支持の記録](checks.json)

[通常姿r06](../72TS-NormalVRM-r06/README.md) から4輪の表面を削った試作だよ。[台帳](../Normal-72TS-Roundtrip-r06/inventory.csv)で未流用の原寸リムは外径約84.55 mm。今の収納時の車輪の縦横59.4 mmを超えるため、ここでは既存の伸縮機構を使った。原寸流用は63点のまま。採用は未定。

![r06とr07の接地板と伸縮部を実際のGLBから同じ縮尺で比較](detail.svg)

## 変更した形

- 接地板は4輪 × 16方向 × 4段の256枚。外寸42 × 10.2 × 0.6 mmを保ち、外向きの面に深さ0.16 mm、開口幅2.3 mmの山形の溝を掘った。両肩と両端を面取りし、溝底は既存のscreen、周囲はgraphiteを使用。裏面は平面のまま。
- スポークは同じ64方向に各5段、計320本。最大幅4.6 mm、中央幅3.72 mm、先端幅4 mm。両端を斜めに落とし、伸縮の段ごとにsteel、mist、graphiteの既存色で縁と軸を分けた。
- どちらも元の部品の座標系で外接箱を維持した。各形状で全辺の両側に向きが逆の面が1枚ずつあること、オイラー標数2、正の体積を確認。書き出したVRMの三角形は110,058枚から138,730枚へ増えた。殻を含む991部品、ヒト骨19本、8スキン、19材質、頭部の照梅印、殻の機番、LampとSignalを維持した。

## 確認した範囲

[元のGLB](../72TS-CoreDeploy205-r06/72TS4052-CoreDeploy205.glb)と同じ24 fps、205コマ、8.5秒。置いた姿は通常状態で、CoreDeployは閉殻から展開し再び閉じる。VRMを開くだけでは動かない。

| 書き戻しを検査した項目 | 結果 |
| --- | --- |
| 988本のSTEPトラック | r06の時刻と値が全件一致、205コマで往復対称 |
| 部品座標 | 変更外415点の三角形が一致。変更576点の旧外接箱からの突出は丸め込みで最大0.000016 mm |
| 全高、閉殻最大半径 | 600.000024 mm、174.931673 mm |
| 全STEPでの最低点 | 床との差は0.000001 mm未満 |
| 車輪の支持 | 359時点 × 576組。接触する平面間の差の絶対値は最大0.000024 mm。重なる領域の短辺は1.79998 mm以上 |

支持は各方向のハブ→伸縮部5本→接地板4枚をたどった。剛体の姿勢と設計面から求めた値で、ハブは内接円に収まる幅3.6 × 長さ2 mm、接地板の表は溝と面取りを避けた中心から左右2.4〜4.7 mm、軸方向±19.5 mmの範囲を使った。VRMの頂点を骨座標に戻したときのGLBとの差は最大0.000037 mm未満。

[全身の干渉検査](../72TS-Sweep-Normal-r06/README.md)は旧版の記録。今回の再検査は上記の範囲で、全身の組合せ、実荷重、タイヤの回転走行、泥よけと原寸タイヤの復帰、武装Hへの統合、Unityでの見え方と実再生は未確認だよ。

## 再現

Codex作成。Python 3.12、NumPy、SciPyと隣のr06の書き出し・検査処理を使う。[wheel.py](wheel.py)は入力2点のSHA-256を確認し、[check.py](check.py)から実行する。異なる既存のGLB・VRM・検査記録は上書きしない。[figure.py](figure.py)では部品比較図を再作成できる。

```powershell
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/72TS4052-Detail-r07'
python -B "$d/check.py"
python -B "$d/figure.py"
```
