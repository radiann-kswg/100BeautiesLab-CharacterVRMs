# 7274IS06　武装 A

[VRM](7274IS06/7274IS06-Armored-WIP.vrm) ／ [Blender原本](7274IS06/7274IS06-Armored-jointed.blend) ／ [A・B比較](../Drive06/README.md) ／ [寸法・SHA-256](7274IS06/drive.json)

![GPUでのVRM読戻し。正面、俯角20度、側面とタイヤの比較](7274IS06/drive06.png)

採用したAでは、六輪の位置を保ち、前・中・後の各支点を外へ10・38・76 mm、上へ0・116・264 mm移した。固定外装と可動端を同じ量だけ動かし、左右6組の支点と各子ボーンの逆バインド行列を更新した。全幅1,765.45 mm、全長2,001.50 mm、頭頂1,460.30 mm、最低点0.38 mm。胸側の固定部に前縁と各列の支持をまとめた。総計246,469三角形、24材質、35骨。

[トレー](7274IS06/7274IS06-Armored-tray.json)・[装備](7274IS06/7274IS06-Armored-cycle.json)・[発光](7274IS06/7274IS06-Armored-lights.json)は同じフォルダのVRMと組み合わせる。親から見た可動端の相対位置は変わらないため、3点はAxis版とバイト単位で共通。材質・表情・全キーフレームも継承。タイヤの滑り止め384個は、元の角を選んで1個あたり44三角形から20三角形に固定した。動作中の形状切り替えはない。

## 実測

- [Blender 5.3.1](7274IS06/verify-blend.json)で保存後に再読込。VRMと照合し頂点と支点の最大位置差はともに0 mm。全頂点が1骨に重み1。2動作で計6,082個の成分キーを比較した。
- [可動骨間の表面交差](7274IS06/pairs.json)はCoreTrayの205コマで85組中0組、ArmsCycleの96コマで207組中0組。同じ骨内、相対姿勢一定の組、完全な内包、コマ間は対象外。
- [GPU測定](7274IS06/views.json)は水平正面2,760 mm角を1,280 px角に投影。全96コマで各可動端が一部以上見え、最少は後列の547画素。開口すべてが見えることを示す値ではない。左前輪を斜めから712 mm角に単独投影し、回転に合わせてr3とAの輪郭を比較した。面積の共通部分を和集合で割った値の最小はF36の99.996%。画像は比較用の照明で、発光表現の検査はUnity側で行う。

## 再生成

リポジトリ直下で実行。Python 3.12、NumPy、Pillow、ModernGL、OpenGL 4.3、Blender 5.3.1を使用。Aの原本を編集している場合は再生成前に別名で保存する。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$s = "$u/WIP17-FitStudy/Armed-27-r3/Stance"
$out = "$s/Selected/7274IS06"
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -t 1 -P "$s/Drive06/extract.py"
python -B "$s/Selected/tools/drive06.py"
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -t 1 -P "$s/Selected/tools/drive06_blend.py"
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -t 1 -P "$u/Tools/region_pairs.py" -- "$out/7274IS06-Armored-WIP.vrm" "$out/pairs.json"
python -B "$s/Selected/tools/drive06_views.py"
```
