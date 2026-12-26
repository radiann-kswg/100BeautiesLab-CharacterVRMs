# 7274IS00　武装前縁 C（形状採用・試作VRM）

2026年12月26日 17:16 JST に作者が中間案 C を採用。出典は UnauthedLogica-GeneratorsAI の `docs/7274-modeling-guide.md`、コミット `7b1a27e` の指示記録。採用範囲は武装姿の前縁の形状。Unity 本体への配置と完成判定は別工程。

[正面寄り・斜め・側面の比較](../../Supports/00/00-C.png) ／ [Unity 実再生と再起動後の検証](Unity/README.md) ／ [コアを引き出した姿](Unity/00-CoreTray-F088.png)

[VRM](7274IS00-Armored-WIP.vrm) ／ [Blender原本](7274IS00-Armored-jointed.blend) ／ [トレー](7274IS00-Armored-tray.json) ／ [装備](7274IS00-Armored-cycle.json) ／ [発光](7274IS00-Armored-lights.json)

[Front00 の A・B](../../Front00/README.md)の中間形状。両案で順番が同じ頂点の中点を一度だけ求め、各三角形の法線を再計算した。完成した6部品は全て胸のボーンに固定。再生中の補間で形を変える処理はない。四隅の反転環、脚、胸、軸、背面扉、表示部は r3 Axis と同じ。

| 前縁の寸法 | A | C | B |
|---|---:|---:|---:|
| 取付面からの長さ | 273 mm | 346 mm | 419 mm |
| 最低点 | 619 mm | 583.5 mm | 548 mm |
| 外幅 | 432 mm | 432 mm | 432 mm |

Cの設計値は `end=697`、`y=631.5`、`h=10`。glTF座標の前方を +Z、上を +Y とし、Z=351 mm の取付面から前方に延ばした。機体全体の外接寸法は変わらない。

## 検査結果

- [VRM読戻し](candidate.json)で追加344三角形、合計245,370三角形。40骨、23材質。元のバイナリ領域、全メッシュ、材質、スキン、キーフレーム、3種類の再生JSONを維持。全頂点の重みを1骨に限定。
- [原本の読戻し](blend-proof.json)で頂点と支点の最大位置差は各0 mm。6部品は表面の重なりで連結し、胸の既存フレームに当たる8点の最大隙間は約0.00003 mm。2動作の8,246個の成分キーを照合した。
- [可動部同士の表面交差](pairs.json)は CoreTray の205コマで159組中0組、ArmsCycle の96コマで424組中0組。追加前縁と胸以外の各部の外接箱は、各コマで少なくとも一方向に14.19 mm以上離れていた。表面交差の検査に同じ骨や相対姿勢が変わらない部品同士、完全な内包、コマ間は含まない。接続の強度やUnity再生はこの検査の対象外。

## 再現と再検査

リポジトリ直下で実行。Python 3.12、NumPy、Pillow、ModernGL、OpenGL 4.3とBlender 5.3.1を使用。既存原本だけを再検査するには次のコマンドを使う。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$d = "$u/WIP17-FitStudy/Armed-27-r3/Stance/Selected/7274IS00"
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 1 -P "$d/editable.py" -- --check
```

候補を再生成する場合は、生成先に手編集を含まない作業コピーで上と同じ変数を使う。`build.py` は候補VRMと同名JSONを書き直す。`editable.py` は同名のBlender原本があると停止する。

```powershell
python -B "$d/build.py"
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 1 -P "$d/editable.py"
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 1 -P "$u/Tools/region_pairs.py" -- "$d/7274IS00-Armored-WIP.vrm" "$d/pairs.json"
```
