# 7274IS00・07・11 武装姿 v3（監修前）

2026-12-26　GPT（Codex）制作・検査。形と密度は作者確認済みの[2版](../roughArmed2/r2/r2.py)のまま、r2.blend から各機のコレクションを読み込んだ。いずれも VRM 1.0。

| 機番 | 成果物 | 全高 mm | 三角形 | 材質 | メッシュ | 骨 | コア部品 |
|---|---|---:|---:|---:|---:|---:|---:|
| 00 | [立ち姿・背面・引き出し](7274IS00/preview.png) / [VRM](7274IS00/7274IS00-Armored-WIP.vrm) / [原本](7274IS00/7274IS00-Armored-jointed.blend) / [検査](7274IS00/check.json) | 1450 | 240,994 | 23 | 168 | 40 | 423/423 |
| 07 | [立ち姿・背面・引き出し](7274IS07/preview.png) / [VRM](7274IS07/7274IS07-Armored-WIP.vrm) / [原本](7274IS07/7274IS07-Armored-jointed.blend) / [検査](7274IS07/check.json) | 1470 | 231,031 | 22 | 115 | 30 | 331/331 |
| 11 | [立ち姿・背面・引き出し](7274IS11/preview.png) / [VRM](7274IS11/7274IS11-Armored-WIP.vrm) / [原本](7274IS11/7274IS11-Armored-jointed.blend) / [検査](7274IS11/check.json) | 1430 | 229,552 | 22 | 120 | 30 | 389/389 |

## 再生

24 fps。編集用 .blend を開くと CoreTray F1。Action を替えるときはポーズをクリアし終了コマも合わせる。VRM の glTF アニメーションと、Unity 座標に変換した外部の *-tray.json と *-cycle.json にも骨の動きを収録した。tracks の bone に対し data を1コマずつ、rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）に使う。

- CoreTray は205コマ。Blender の正面は −Y、機体左が +X。コア中心の高さは順に974、862、976 mm。F1〜33に背面の左右の戸を (±200, 225) mm の垂直軸で各90°外へ開く。F34〜88に中間レールを265 mm、台とコアを530 mm後退。F88〜118は保持し、逆順でF205に格納。扉の外側の葉を残し、戸枠と蝶番座の奥行きを詰め、上下の軸受と軸を設けた。
- ArmsCycle は96コマ。各動作の始終を緩めた。以下の順序と移動量は試作値。
  - **00** は右前→左前→左後→右後に各24コマ。狙いを5°振り、2門を交互に24 mm後退させ、反転環を180°回して戻す。軸を上下に分け、集電部の端と砲身の隠れる端を短くし、受けを中空にした。環はほぼ軸対称で、回転は見た目では読み取りにくい。
  - **07** は機体左から右へ各16コマ。6本の貫通砲を後端の灯ごと56 mm後退させて戻す。受け・帯・押さえを中空にし、前の受けと帯には上部リブ用の溝を切った。支柱と当たった蝶番の半径を14から12 mmへ縮めた。
  - **11** は正面→左後→右後に各32コマ。3門一緒に36 mm前進し、束を120°回して逆転、後退。回転筒の内側に段を設け、軸の後端を砲塔から離した。背面扉と通風板が通る左右の砲塔、無地のくさびとその台の内角だけを |X| = 245 mm で切り戻した。

### Humanoid の割り当て

| 骨（左右共通） | 00 | 07 | 11 |
|---|---|---|---|
| hips / spine / chest | 腰・背骨の基点と固定胴 | 同左 | 同左 |
| neck / head | 首の基点と頭部 | 同左 | 同左 |
| Shoulder / UpperArm / LowerArm / Hand | 前脚基点・前脚付け根・膝・足先 | 砲架基点と内・中・外の砲架 | 左右後方の砲の基点・支持部・砲塔・回転筒 |
| UpperLeg / LowerLeg / Foot | 後脚付け根・膝・足先 | 支柱・プレス・足裏 | 前方二脚の付け根・膝・足先 |

基点はメッシュなし。11 の後脚は専用の RearUpper / RearLower / RearFoot。正面砲は胸を親にした。全機で19本を重複なく割り当てた。スキンは各メッシュ1骨、全頂点の重み1。拡縮キー、シェイプキーは0。

## 仕上げと出典

- [Industry-mark](../fromCodex/Industry-mark/README.md) に従い、機体左にロゴと АМ-ЛГ 7274ИС＋機番、右に上段72・下段74と機番。00は前側2基の側面カバー、07は左右の支柱、11は正面砲塔の左右のくさびに配置した。図案幅は53.1、118、59 mm。反転なし、縦横同率。ロゴの底0.60 mm・斜面0.22 mm、型番0.42 mm、番号0.50 mm。単色原版は [SVG](../logo/LogicheskiyRomantica_Industry.svg)。
- 字形は [PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[numeral-zero 採用版](../../WIP09-Blender-Shared/Numerals/README.md)の字形を再配置、縮尺調整して彫り込んだ。ライセンスは書体に適用。
- 3機とも常時点灯。VRMC_materials_mtoon は外装 Output とコアの cyan、amber の3材質。VRM の地色は元の8%、発光は元の色で、線形各成分1以下。点滅の指定はなく、*-lights.json の expressions は空、weights は96コマの空配列。
- Codex 作業コピーの WIP16/series16/7274IS機番/ の通常 VRM のF1を倍率1で使用。各機の LTI 印3点はコア内部だけに残した。面数を抑えるためコアの1,200三角形を超える部品のうち LTI 以外を簡略化した。印以外の外殻も一部対象。下表の最大差は元と出力の頂点・三角形重心を相手の表面に対して双方向に測った標本値。簡略化しなかった部品は微小三角形を除き頂点差0.000060 mm未満。

| 機番 | 簡略化部品 | 最大差 mm | 除外した微小面 | コアの開いた連結成分（前→後） | 実頂点下端と台の差 mm |
|---|---:|---:|---:|---:|---:|
| 00 | 45 | 0.164未満 | 74 | 9348→7064 | 21.07 |
| 07 | 39 | 0.095未満 | 30 | 7937→5542 | 20.52 |
| 11 | 39 | 0.058未満 | 88 | 6426→5150 | 13.15 |

コアは台の子骨として追従する。外接球の余裕を優先したため実形状と台の間に上記の隙間がある。元コアの開いた面は閉鎖修復していない。

## 保存後の検査

- 全301コマで区画間の三角形交差0、床下への沈み0、全脚接地。各足の高さは check.json の motion → 各クリップ → foot_order と foot_min_z_mm_by_frame に収録。脚は固定。両クリップの始終、台の保持と往復の頂点差は0 mm。静止位置の全三角形が .blend と VRM で一致、骨行列差は最大6×10⁻⁸未満、外部 JSON の差は5×10⁻¹⁰未満。
- 別途、両扉を同期して0.25°刻み361姿勢で検査し、扉相互、格納時のほかの部品との交差0。開口後の経路は0.5 mm刻み1,061点。余裕は外接球半径と標本間の移動を差し引き、下表では小数第2位まで切り捨てた。外装の開放・裏返り・零体積はすべて0。

| 機番 | 検査組数/コマ | 接地数 | 外装の閉殻 | 半径 mm（概数） | 固定側 mm | 開いた扉 mm | 中間レール mm | 台 mm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 00 | 231 | 4 | 637 | 174.132 | 8.61 | 4.61 | 38.83 | 2.36 |
| 07 | 66 | 2 | 360 | 174.824 | 7.92 | 3.92 | 38.14 | 1.67 |
| 11 | 36 | 3 | 460 | 174.400 | 8.35 | 4.35 | 38.56 | 2.10 |

- 固定胴内の表面交差は fixed_body_surface_pairs に別記。fixed.py で2版の実メッシュと照合した。00 は737組中709組、07 は368組中342組、11 は626組中599組が元からある組。軸と軸受、ピンとハブ、通風板と枠など固定用の差し込みとして残した。残り28・26・27組は新設または再構成した蝶番座、レール座、00の下部ハブ、07・11の銘板、11の回転筒の取付部。元の部品同士に新しく生じた組は0。動作の妨げとして修正した箇所は再生節に記した。
- Blender VRM 拡張で再読込。Duplicated VRM0 bone の警告あり。VRM 1.0 側の全骨・メッシュ数、Humanoid、MToon は一致。プレビューは保存した VRM を読み直し、ArmsCycle F1 の立ち姿と斜め後ろ、CoreTray F88 を順に1枚ずつ撮影した。Blender 5.3.1 / Cycles / OptiX / RTX 5060 Ti。MToon の拡散色と発光は近似。
- 未検査の範囲は Unity での表示・再生、コマ間の連続衝突、完全包含、同一可動区画内の差し込み、物理的な固定・支持強度。

## 再現

[tools-a2](tools-a2/) を複写して [tools-v3](tools-v3/) に調整。上記の原本、WIP10、WIP13、Blender の VRM 拡張、Python の NumPy・SciPy・Shapely 2.1・Pillow が必要。リポジトリ直下から実行。trial は .cache/units10/armed-v3/ 内の作業候補を更新する。検査・画像確認後に各機7点を未作成の機番フォルダへ複写した。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools-v3'
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = "$PWD/.cache/units10/armed-a2/deps"
foreach ($n in '00','07','11') {
    & $py "$t/plates.py" $n
    if ($LASTEXITCODE) { throw 'plates' }
    foreach ($step in 'build','check','import_test','fixed','preview') {
        & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 4 -P "$t/$step.py" -- trial $n
        if ($LASTEXITCODE) { throw $step }
    }
    & $py "$t/sheet.py" trial $n
    if ($LASTEXITCODE) { throw 'sheet' }
}
~~~
