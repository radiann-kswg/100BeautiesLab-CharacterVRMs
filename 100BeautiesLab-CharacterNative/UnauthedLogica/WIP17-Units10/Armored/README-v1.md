# 7274 武装姿 v1　82・89・189

2026-12-26　GPT（Codex）制作・検査。監修前の VRM 1.0。プレビューは左から ArmsCycle F1、CoreTray F1 の斜め後ろ、同 F88 の引き出し。保存した VRM の三角形・法線・材質・骨行列を読み、Blender 5.3.1 のバックグラウンドで Cycles / OptiX / GeForce RTX 5060 Ti のみを有効にして1枚ずつ撮影。MToon は拡散色と発光の近似。

|機番と出力|全高 mm|三角形|材質（MToon）|骨 / メッシュ|コア部品|
|---|---:|---:|---:|---:|---:|
|[82 VRM](7274IS82/7274IS82-Armored-WIP.vrm)・[原本](7274IS82/7274IS82-Armored-jointed.blend)・[プレビュー](7274IS82/preview.png)・[検査](7274IS82/check.json)|1540.30|238,474|24（5）|27 / 99|320 / 320|
|[89 VRM](7274IS89/7274IS89-Armored-WIP.vrm)・[原本](7274IS89/7274IS89-Armored-jointed.blend)・[プレビュー](7274IS89/preview.png)・[検査](7274IS89/check.json)|1540.00|233,520|24（5）|40 / 166|452 / 452|
|[189 VRM](7274IS189/7274IS189-Armored-WIP.vrm)・[原本](7274IS189/7274IS189-Armored-jointed.blend)・[プレビュー](7274IS189/preview.png)・[検査](7274IS189/check.json)|1540.30|249,849|22（3）|32 / 125|507 / 507|

## 再生と割り当て

- 24 fps。骨の動きは編集用 .blend の Action、VRM 内の glTF アニメーション、Unity 座標の外部 JSON に収録。Action の切替時は全骨のポーズをクリアして終了コマを合わせる。*-tray.json と *-cycle.json は tracks の bone に data を順に適用。rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）。
- CoreTray の F1〜33 に背面の左右扉を外へ90°開く。F34〜88 に中間レール245 mm、台とコア490 mmを +Y へ送る。F88〜118 を保持し、逆順で F205 に格納。Blender の正面は −Y。
- ArmsCycle は各96コマ。82 は下砲36 mm、桁上げ管の継ぎ手81 mm上昇、上砲36 mm、左前腕を62°振る順。最大位置への初到達は F7、33、40、69。89 は正面から見て左上から右下へ行ごとに4口ずつ、1口6コマ。15 mm後退のピークが F3、9、…、93。189 は上から各24コマ。2版の初期角（38°、77°、38°、0°）から開77°、半開38°、閉0°を経て元へ戻す。開いた段の4口を一括で15 mm後退。ピークは F8、32、56、80。ストロークとコマ配分は今回の試作値。
- 点滅の指定がないため3機とも custom Expression は0、*-lights.json の expressions は空、weights は空配列96個。常時灯は MToon で地色8%、発熱線は真鍮色の地に橙の発光。発光RGBの各成分は全コマ0〜1。

|Humanoid 19本（左右は機体基準）|82|89・189|
|---|---|---|
|hips / spine / chest|腰・背骨の基準 / 胴|腰・背骨の基準 / 胴|
|neck / head|首 / 頭|首の基準 / 頭|
|左右 Shoulder|肩|前脚の付け根の基準|
|左右 UpperArm / LowerArm / Hand|上腕 / 前腕と肘 / 左の刃・右の砲側|前脚の上段 / 下段 / 足先または車輪|
|左右 UpperLeg / LowerLeg / Foot|直動脚の上段 / 下段 / 足先|後脚の上段 / 下段 / 足先または車輪|

## 元データと調整

[2版の r1.blend](../roughArmed2/r1/r1.blend) の該当コレクションを評価し、面取りや装甲の分割をそのまま使用。[r1.py](../roughArmed2/r1/r1.py) の位置と配色に準拠。扉は元の位置で、蝶番の軸を (±200, 233) から (±210, 240) mm へ移し、固定ピンと回転環を分離。ブラケットの奥行きを1.16倍、中央の留め具の横幅を0.98倍にした。台と二段レール、コアに合わせた3つの受けを追加。82 は砲の筒を前後で分け、固定筒と環を中空にし、左肘の支えを Y=−173 mm で切り詰めた。89・189 は砲の受けに半径58.5 mm、深さ22 mmの穴を設けた。189 はよろい戸の軸を左右に分け、接地付近の0.0001 mm未満の丸め誤差を0に補正。

[Industry-mark](../fromCodex/Industry-mark/README.md) の彫り方で、82 は肩正面の無地の面、89・189 は正面の無地部分が頬と砲の台座に隠れるため左右の肩の外側面に直接彫刻。左は[原版ロゴ](../logo/LogicheskiyRomantica_Industry.svg)と АМ-ЛГ 7274ИС＋機番、右は72・74と機番。図案の縮尺は82が0.89、89・189が0.90で縦横同率、反転なし。ロゴ深さ0.60 mm・斜面0.22 mm、型番0.42 mm。字形は [PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。インストール済み書体を輪郭化・再配置・縮尺調整。今回の型番・番号には0がない。ライセンスは書体に適用。

## コアと検査範囲

Codex 作業コピーの WIP17-FitStudy/Normal-7B/Models/7274IS<機番> の通常 VRM を読み、F1 の高さ174.7 mmの中心を (0, 0, 985) mm（82）、(0, 0, 1000) mm（89・189）へ平行移動。倍率1。LTI は全機コア内の3部品のみ。背面格納と3点受けは同作業コピーの Armed-7 を参考にした。以下の値は保存したVRMから測定。

|機番|半径 mm|軽量化した部品|最大標本差 mm|開いたコア成分 元→出力|固定側 / 扉 / 中間段 / 台の余裕下限 mm|
|---|---:|---:|---:|---:|---|
|82|172.894|49|0.052|7,382→4,942|9.85 / 8.85 / 40.19 / 3.60|
|89|174.241|52|1.720|5,642→4,128|8.50 / 7.50 / 38.84 / 2.25|
|189|174.141|59|0.405|7,708→6,218|8.60 / 7.60 / 38.95 / 2.35|

- 内部コアの多面部品を簡略化。頂点と三角形重心から相手側表面まで双方向に測定。89の最大差は左前窓 V2_LF window。その他の部品は微小三角形を順に12・26・88枚除外し、残る座標の差は0.000053 mm未満。通常姿由来の開いた面の修復は行っていない。
- 扉の開閉を0.25°刻み361姿勢で検査し、左右間・格納物・固定側との表面交差0。引き出しは0.5 mm刻み981点。上表は外接球と各面の距離から標本間の移動分を差し引いた下限。台の3点の受けは球の内側に入り、実コア面に対する初接触位置の手前約0.04 mmに合わせた。台との交差0。
- 1コマあたり82は45組、89は231組、189は91組の区画間で全301コマの三角形交差0。始終・保持・往復差0 mm。両足・四脚とも全コマ0 mm。各 check.json の motion 内に foot_order と foot_min_z_mm_by_frame、189はさらに8輪の tyre_min_z_mm_by_frame を記録。新規外装は各337・471・861殻で開放・裏返り・零体積0。
- 固定部同士の表面交差は fixed_body_surface_pairs に461・765・1,153組。元の肩と胸、脚の軸受、82の脚の筒、89の足先の刃、189の車輪とハブの差し込みは固定接合として残した。追加した蝶番の軸と固定環、レール受けと底板も固定。修正対象は上記の可動部との干渉。画像と動作検査でほかに要修正と判断した固定交差はなし。固定全組の意図、同一区画内の全交差、完全包含、標本間の連続衝突、物理的支持・強度は未検査。
- 原本とVRMの静止三角形座標は一致。全頂点1骨・重み1、拡縮キー・シェイプキー0。全コマの骨行列差は最大6×10⁻⁸未満、外部JSONとの差は5×10⁻¹⁰未満。Blender VRM 拡張の再読込時に Duplicated VRM0 bone 警告あり。VRM 1.0 の19本に重複なし。Unityの表示と再生は未検査。

## 再現

[tools-a2](tools-a2/) を複写し [tools-v1](tools-v1/) に調整。リポジトリ直下で1機ずつ実行。Blender の VRM 拡張、WIP13/capture.py、上記素材、Python の NumPy・Shapely 2.1・Pillow が必要。trial は .cache/units10/armed-v1/ の作業候補を更新する。正式出力は画像と検査を確認後、新しい機番フォルダへ7点だけを複写した。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools-v1'
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = "$PWD/.cache/units10/armed-a2/deps"
$font = "$HOME/AppData/Local/Microsoft/Windows/Fonts/PenchantManufacture.otf"
$opt = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t','4')
$n = '82'  # 89、189も同じ
& $b @opt -P "$t/prepare.py" -- "$font" $n
if ($LASTEXITCODE) { throw 'prepare' }
& $py "$t/plates.py" $n
if ($LASTEXITCODE) { throw 'plates' }
foreach ($step in 'build','check','import_test','preview') {
    & $b @opt -P "$t/$step.py" -- trial $n
    if ($LASTEXITCODE) { throw $step }
}
foreach ($step in 'sheet','audit') {
    & $py "$t/$step.py" trial $n
    if ($LASTEXITCODE) { throw $step }
}
~~~
