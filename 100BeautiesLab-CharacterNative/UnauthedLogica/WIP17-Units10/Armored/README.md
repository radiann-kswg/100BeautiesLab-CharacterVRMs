# 7274IS181・381 武装姿　VRM 1.0 試作

2026-12-25　GPT（Codex）制作・検査。監修前。プレビューは左から立ち姿（GunCycle F63）、斜め後ろ（CoreTray F1）、引き出し（F88）。保存した VRM の三角形・法線・材質・骨行列に灯の重みを適用し、Blender 5.3.1 / Cycles / OptiX / GeForce RTX 5060 Ti で順に撮影。MToon の拡散色と発光は Cycles で近似した。

| 機番 | 出力 | 三角形 | 材質（MToon） | メッシュ | コア部品 |
|---|---|---:|---:|---:|---:|
| 181 | [VRM](7274IS181/7274IS181-Armored-WIP.vrm)・[原本](7274IS181/7274IS181-Armored-jointed.blend)・[プレビュー](7274IS181/preview.png)・[検査](7274IS181/check.json) | 232,066 | 25（5） | 145 | 204 / 204 |
| 381 | [VRM](7274IS381/7274IS381-Armored-WIP.vrm)・[原本](7274IS381/7274IS381-Armored-jointed.blend)・[プレビュー](7274IS381/preview.png)・[検査](7274IS381/check.json) | 243,168 | 28（8） | 150 | 213 / 213 |

## 再生

- 24 fps。編集用の .blend は CoreTray F1 で開く。Action を切り替える際は全ボーンのポーズをクリアし、終了フレームを合わせる。VRM の glTF アニメーションと外部 JSON の両方に骨の動きを収録。灯の切替は外部 JSON から適用する。
- CoreTray（205コマ）は頭を固定。あらかじめ胸と前掛けを36 mm前へ移し、F1〜33に (0, −214, 1159) mm の左右軸で90°跳ね上げる。F34〜88に中間レールを245 mm、台とコアを490 mm前進。F88〜118は保持し、逆順で F205 に格納する。座標は Blender、正面は −Y。
- GunCycle（96コマ、4秒ループ）は左右の砲身が逆向きに各2回転、台座が±2.3°、照準が台座に対し±4°首振り。転輪は左右4個ずつ各1回転。履帯の板は固定。骨の F1 と F96 は同じ姿勢。
- Unity 向けの *-tray.json と *-cycle.json は tracks の bone に対し、data を1コマずつ順に読む。rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）。Unity 座標へ変換済み。
- 胸の4ビット×2組は常時点灯。181 の *-lights.json は expressions が空。381 は毎コマ weights[F−1] を expressions の全8項目に設定し、sel0〜sel7 を各12コマ選ぶ。額の左から4・2・1で F63 は「点・消・点」。sel0 のバインドは空で、ほかの重みを0にすると消える。F96→F1 は7から0へ切り替わる。各灯は VRMC_materials_mtoon。全96コマと2種類の同時指定28組（各0.5と各1）で線形RGBの各成分は0〜1。

## 造形と出典

[武装ラフ](../roughArmed/armed.blend)の寸法・配色・構成を使用。面取りと分割線、ねじ、砲口内壁と奥面、転輪の左右面、履板の継ぎ目を追加。干渉を避けるため照準の目を16 mm上げ、砲の側筒と継ぎ手の径・位置、脚の筒の外側、転輪の厚みを調整。蝶番、側面の受け、台と二段の案内を追加した。[fixed36](../fromCodex/Armed-clearance/fixed36.json) の開き方を採用。ラフの現物は fixed36 作成時とハッシュが異なるので、現物から組んだ出力を再検査した。

[試し彫り](../fromCodex/Industry-mark/README.md) の左右の銘板を各機の独立したメッシュから転用。左肩は幅118 mmのロゴ（深さ0.60 mm、斜面0.22 mm）と АМ-ЛГ 7274ИС181／381（深さ0.42 mm）、右肩は7274と番号。試作で空だった地の材質欄をラフの Armor に戻した。番号と型番の字形は [PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。提供字形の再配置・縮尺調整・彫り込み。ライセンスは書体に適用。

コアは Codex 側の WIP16/series16/7274IS181 と WIP17-FitStudy/Pilot-381/7274IS381 の通常 VRM の F1。原点上174.7 mmを中心 (0, 0, 939) mm に合わせ、倍率1、LTI印は内部の各2部品のみ。内部のフレーム2点と腰の駆動部2点は面数を約35%に削減。元と出力の頂点・三角形重心から相手側の表面まで双方向に測った最大値はそれぞれ0.659 mm、0.373 mm未満。他の部品は単精度でほぼ面積がない三角形を181で165枚、381で163枚除き、残る頂点差は0.000056 mm未満。

## 検査範囲

- 全高1500 mm、床0 mm。全35骨、二脚 Humanoid 19本。各メッシュの全頂点に1骨・重み1。拡縮キー、シェイプキーともに0。保存した原本とVRMの静止時の全三角形座標は一致。全301コマの骨行列差は最大6×10⁻⁸未満、外部データとの差は5×10⁻¹⁰未満。両クリップの始終と台の保持・往復の頂点差は0 mm。
- 毎コマ171組の領域間で三角形の交差0。さらに扉を0.25°刻みで361姿勢調べ、収納時の構造物との交差0。開口後の経路を0.5 mm刻みで981点測定。コア最遠半径174.52005 mmに対し、標本間の移動を差し引いた余裕は固定側約6.23 mm、開いた扉約51.23 mm、中間レール約39.36 mm、台約0.18 mm。実頂点の最下点から台中央上面までは約0.427 mm。固定同士、同一領域内、完全包含、コマ間の連続衝突、支持強度は検査外。
- 新規外装と機構の閉じた殻は181が840、381が849。開いた殻・裏返り・零体積は0。コアは元データに開いた面があり、同一座標を部品内で結合した検査では開いた連結成分が181で2,314→2,306、381で2,385→2,374。コアの閉鎖修復はしていない。
- Blender の VRM 拡張で再読込。VRM 1.0 の割当は重複なし。拡張から Duplicated VRM0 bone 警告あり。Unity は起動せず、URP・Built-inでの見え方と再生は未確認。

## 再現

[755IU のツール](../755IU/Armored/tools/) を元に本機用に調整。WIP13/capture.py、上記の原本、Blender の VRM 拡張、画像連結に Pillow が必要。新規の出力先で実行する。build.py は既存の機番フォルダがあれば停止する。リポジトリ直下での実行例。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools'
foreach ($n in @('181','381')) {
    foreach ($step in @('build','check','import_test','preview')) {
        & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P "$t/$step.py" -- $n
        if ($LASTEXITCODE -ne 0) { throw $step }
    }
    & "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" "$t/sheet.py" $n
}
~~~