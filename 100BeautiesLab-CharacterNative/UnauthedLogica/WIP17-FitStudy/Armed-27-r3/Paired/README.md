# 武装 WIP17 R3　回転部・引込部・固定部の比較

[7機のVRMから撮影した拡大比較](closeups.png)　各組の左が [変更前](../../Armed-27/Models/)、右が今回の試作。カメラ位置と倍率は各組で共通。GPU でバインド姿勢の頂点と材質の基本色を直接描画した。点灯表情や Unity のシェーダーは適用していない。

|機番|見比べる部位|追加部品|三角形|材質|
|---|---|---:|---:|---:|
|181|左右の回転束に段付き軸受と長い三分割の指標。照準器の旋回台と転輪の切欠きはそれぞれの骨に追従|32|237,554|25|
|381|回転束の指標を短くして間隔を広げた。額の3灯は既存の8通りの表示を維持|32|248,656|28|
|182|腕なし四脚の膝に分割ガードと1本の指標。ロッドには8 mm間隔で3本の目盛|56|215,113|22|
|382|同系の膝に2本の指標。桁上げの終端2灯は既存の cn4（F85）と ovr（F91）を維持|60|226,160|27|
|LE2|扉側の案内とストッパーに対し、遮断板側の押さえが82 mm移動。左刃の59度の旋回に合わせて軸端の目印が動く|22|232,050|22|
|LR1|肩の前後で逆向きになる軸受とナット。17度・18度旋回する側の指標と胴側の固定目印を区別|24|233,632|22|
|LR3|前腕が水平旋回する支点に座と指標。左右の手首外側に固定爪の位置を示す金具。受け口は既存のまま|18|249,854|21|

182・382 の前脚は初回のシール押さえが動作中にロッド側と交差したため、筒に沿って腰側へ 34 mm 移した。膝のガードは内半径を 46.5 mm から 44.7 mm に変え、根元を既存の座にかけた。追加部品はすべて既存の1本の骨にウェイト1で固定。爪や目盛の独立した開閉、新規の点灯、新しい合体動作は含まない。

## 既存データとの照合

- 機番別の `details.json` に変更前後の SHA-256、三角形数、外接箱、追加部品と骨の対応を記録。書き戻した VRM で元のバイナリ領域、既存ノード、スキン、アニメーション、材質、拡張を照合。追加前後でバインド姿勢の外接箱の各軸端は 0.002 mm 以内。元の `-cycle`・`-tray`・`-lights` と 755IU の `-dock` の計24ファイルをバイト単位で維持。
- `mounts.json` は、同じ骨にある元の部品に追加部品の面が接するか、接触した他の追加部品を経由して届くかを検査。244点すべて接続。この判定には意図したはめ込みも含む。
- `pairs.json` は各 VRM 内の全クリップを独立に検査。コア出し入れ205フレームと個別動作96フレーム、755IU は受け入れ145フレームも含む。計2,542フレームで相対運動する骨同士の面交差は0組。フレーム間、完全な内包、同じ動きの骨の間、他機との組み合わせや同時再生時はこの検査の対象外。

## 再現

リポジトリ直下の PowerShell で Python 3.12（NumPy）と Blender 5.3.1 を使用。表示用の `preview.py` だけは ModernGL と Pillow、メイリオが必要。描画確認は GeForce RTX 5060 Ti。各機の VRM と JSON の照合だけなら最初の5行で実行できる。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$p = "$u/WIP17-FitStudy/Armed-27-r3/Paired"
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B "$p/paired.py" verify

$bl = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$ba = @('--background','--factory-startup','--offline-mode','--disable-autoexec','--python-exit-code','1','-t','1')
python -B "$p/paired.py" generate
if ($LASTEXITCODE) { throw 'generate' }
& $bl @ba -P "$p/seats.py"
if ($LASTEXITCODE) { throw 'seats' }
foreach ($id in '7274IS181','7274IS381','7274IS182','7274IS382','755IU-LE2','755IU-LR1','755IU-LR3') {
    $q = ".cache/wip17/detail27/paired/$id"
    & $bl @ba -P "$u/Tools/region_pairs.py" -- "$q/$id-Armored-WIP.vrm" "$q/pairs.json"
    if ($LASTEXITCODE) { throw $id }
    if ((Get-FileHash "$q/$id-Armored-WIP.vrm").Hash -ne (Get-FileHash "$p/$id/$id-Armored-WIP.vrm").Hash) { throw $id }
}
python -B "$p/preview.py"
```

`generate` は作業用キャッシュ内だけに書き出す。新規導入時の `promote` は接続・交差検査とハッシュ照合を通過し、対象の機番フォルダが存在しないときだけ転記する。既存の試作を確認する際は実行不要。
