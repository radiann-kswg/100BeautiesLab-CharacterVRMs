# 武装 R3　編集用 Blender ファイル（7機）

機番フォルダ内の `*-Armored-jointed.blend` は、[Paired 版の武装 VRM](../../Paired/) に合わせて編集できる状態にした試作。元の骨、外装、コア、刻印、アクションは WIP17-Units10 の各機の `-jointed.blend` から引き継いだ。[三点支持](../../Tray/) や LD1 受け渡し専用の動きは独立して検討中のため含めていない。

## 編集する場所

- `Service fittings 機番` に [Armed-27](../../../Armed-27/) で採用された金具を収録。181・381 は転輪の Keeper と Pin だけを取り込んだ。
- `R3 fittings 機番` に [比較図](../../Paired/closeups.png) の金具を収録。各部品は独立したオブジェクトで、対応する骨1本にウェイト1で追従する。個別編集は対象を選択して編集モードに入り、軸周りの変更には骨の支点を参照する。全体原点は元の武装メッシュと共通。
- オブジェクトのカスタムプロパティ `mount` は追従する骨、`vrm_source_mesh` と `vrm_first_triangle` は VRM 側での格納先と先頭三角形。元の VRM や Unity の配置先には書き戻さない。

|機番|前版の取付部品|R3追加部品|確認用アクション|
|---|---:|---:|---|
|181・381|各80|各32|CoreTray、GunCycle|
|182|20|56|CoreTray、BladeCycle|
|382|20|60|CoreTray、BladeCycle|
|LE2|36|22|CoreTray、ArmsCycle、GuestDock|
|LR1|34|24|CoreTray、ArmsCycle、GuestDock|
|LR3|48|18|CoreTray、ArmsCycle、GuestDock|

## 保存したファイルを開き直した結果

全7機で前版318点、今回244点。全1,643,019三角形の静止時の頂点座標は VRM と一致した。材質スロット、取付骨、アーマチュア参照を照合。追加部品の面のコーナー法線の最大角度差は0.021度未満。Blender では分割法線を量子化して保持する。

全17アクションのFカーブは元の Blender ファイルと照合した。VRM と Blender の対応チャンネルを合計2,542フレームで比較し、平行移動（m）と回転行列の要素の差は各成分で最大 3 × 10⁻⁸ 未満。さらに各アクション5コマ、計85コマで Blender のアーマチュア適用後の金具頂点と VRM の骨変換結果を比較し、最大位置差は0.00018 mm未満だった。各機の `proof.json` にファイルの SHA-256、比較したコマと計測値を記録した。Unity 固有の発光制御やシェーダーの見え方は比較対象外。

## 再検査

リポジトリ直下から Blender 5.3.1 を1スレッドで使用する。`verify` は保存したファイルを開き直し、検査結果の JSON を更新する。機番を省略すると7機すべてを対象にする。

```powershell
$bl = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$p = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27-r3/Blender/Paired'
& $bl --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -t 1 -P "$p/assemble.py" -- verify 181 381 182 382 LE2 LR1 LR3
```

`trial` は元のファイルからメモリ上だけで組み立てて検査する。`write` は出力が存在しないときだけ新規保存し、開き直して検査する。前版の採用部品を確認するために [金具の原本](../../../Armed-Detail/Fit/) も読み込む。
