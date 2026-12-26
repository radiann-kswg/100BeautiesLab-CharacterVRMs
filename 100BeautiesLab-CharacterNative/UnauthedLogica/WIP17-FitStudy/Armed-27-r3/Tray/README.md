# 内部コアの受け台　5機の三点支持案

[GPU 撮影の比較](comparison.png) と [VRM 読み戻し結果](proof.json)。00 を先行検査し、同じ仕様を 07、11、182、382 に適用した。採用前の比較試作で、[Axis](../Axis/) と [Paired](../Paired/) の原本、Unity への配置版は変更していない。

2026-12-26 の先行事例調査から、コア下面の高さの違いに合わせ、台の上に高さの異なる3本の受けを配置する案を検討した。[DesignSystem](../../../DesignSystem/README.md) に合わせて軸は既存の Steel、端部は Frame を使用。追加の発光や色変更はない。画像は各 VRM の CoreTray の F88 から台とコアだけを読み、同じ角度・倍率で描画した。台の全景では受けの位置が分かるようにコアも除外した。材質の基本色を使う比較用の簡易照明で撮影。

|機番|受けの高さ3点（mm）|台の引き出し|試作の三角形数|
|---|---|---|---:|
|00|29.91 / 30.09 / 66.76|後ろへ530 mm|245,782|
|07|29.59 / 29.65 / 44.76|後ろへ530 mm|239,467|
|11|21.94 / 22.06 / 62.83|後ろへ530 mm|233,296|
|182|20.90 / 20.82 / 51.52|前へ490 mm|215,869|
|382|20.90 / 20.82 / 51.52|前へ490 mm|226,916|

## 寸法と検証範囲

- コアの設計中心直下を原点として、制作座標（正面 −Y）の XY は順に (−75,−45)、(+75,−45)、(0,+83) mm。VRM 内では XZ が (−75,+45)、(+75,+45)、(0,−83) mm。上は +Y。各座は外径24 mmの16角で、端部と細い軸を一つの閉じた立体にした。3点の合計は各機756三角形。追加の全頂点を Tray にウェイト1で固定した。
- 底部を台の天板に 0.35 mm 差し込み、15点すべてで底部の投影面積約440.851 mm²が天板に収まることを確認。受けは台の外周からはみ出さない。台や扉、銘板の既存形状・骨・動作・材質は維持し、対応する tray、cycle、lights の各 JSON は原本と同一。
- 出力を読み戻し、実際の上面16角の内側にあるコアの三角形を切り分け、最下点との上下の隙間を計測した。全15点で 0.040857〜0.049829 mm。CoreTray の205コマすべてでコアと台の相対変換に変化がなく、F205 で両方とも元の位置に戻る。表面の重なりを避ける表示用のクリアランスを確保したため、コアとの物理接触や荷重は再現していない。
- Blender で各機の出し入れ205コマと武装の動作96コマ、計1,505コマを検査。相対運動する骨同士の表面交差は0組。コマの間、全包含、同じ動きの部品同士の総当たり検査や機体同士の組み合わせ、Unity での同時再生は対象外。

## 再現手順

Python 3.12、NumPy、SciPy、Blender 5.3.1 を使用。撮影時のみ ModernGL、Pillow、メイリオを使用する。GPU は GeForce RTX 5060 Ti。リポジトリ直下で順次実行する。VRM と対応 JSON は作業用キャッシュにのみ出力する。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$t = "$u/WIP17-FitStudy/Armed-27-r3/Tray"
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$bl = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$ba = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t','1')
foreach ($n in '00','07','11','182','382') {
    python -B "$t/seats_tray.py" $n
    if ($LASTEXITCODE) { throw $n }
    $q = ".cache/wip17/detail27/Tray/7274IS$n"
    & $bl @ba -P "$u/Tools/region_pairs.py" -- "$q/7274IS$n-Armored-WIP.vrm" "$q/pairs.json"
    if ($LASTEXITCODE) { throw $n }
}
python -B "$t/validate.py"
if ($LASTEXITCODE) { throw 'validate' }
python -B "$t/capture.py"
```
