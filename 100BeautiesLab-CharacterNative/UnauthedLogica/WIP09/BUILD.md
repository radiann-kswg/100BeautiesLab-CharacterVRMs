# 試作09の再構築

作業用の複製でコマンドを順番に実行する。制作に使用したのは Blender 5.3.1、VRM Add-on 4.10.5、Windows上のPython 3.12とNumPy、SciPy、manifold3d 4.0、Shapely 2.2。run.py 冒頭の Blender 実行ファイルの場所を確認。テストは既存の制作データを更新するので、新しい複製を使う。

```powershell
$ids = '00','05','06','07','11','14','20','27','30','112','181','182','273'
python prepare.py
python faceplan.py $ids
python run.py series09 build $ids
python rigid.py series09
python run.py series09 a-build $ids
python rigid.py series09/Armored
python armface.py 181
python arm_relief.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P study.py -- 181 ArmStudy
python rigid.py ArmStudy
python stamp.py $ids
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P sync_inlay.py -- $ids
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P comparison.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P check_arm.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P verify_core.py -- ArmStudy
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P proof09.py -- ArmStudy/7274IS181
python run.py ArmStudy render 181
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P top_views.py -- series09 $ids
python run.py series09 render $ids
python run.py series09 rear $ids
python run.py series09 a-render $ids
$normal = $ids | ForEach-Object { "series09/7274IS$_" }
$armed = $ids | ForEach-Object { "series09/Armored/7274IS$_-Armored" }
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P proof09.py -- $normal
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P proof09.py -- $armed
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P verify_core.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P dock07.py -- series09
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 series09/DockStudy/181-182-dock.blend -P movie.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P catalog.py -- series09 --catalog
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P catalog.py -- series09 --catalog --faces
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P catalog.py -- series09 --catalog --cores
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P overview.py -- series09
node --max-old-space-size=4500 bundle.mjs
node qa.cjs
```

`prepare.py` は Source から Skins を作る。番号181は腰の内側に隠れるホイールも単独で外皮を採り直す。`slot.py` は通常の組み立て中に一度呼び出す。`rigid.py` は書き出し時の単位倍率の丸めを検査して除き、逆バインド行列を再計算し、動作をVRMとJSONに記録する。検査用の `export-audit.json` は部品対の最初の検出コマを含む。記録済みVRMを capture.py で読み込んで撮影する。dock07.py は07から継続したファイル名で、入力には09を指定する。

ビューアの再構築は CreationsDB の vendor/three、rolldown、Playwright を使う。bundle.mjs と qa.cjs の依存パスを確認。検証用Unityプロジェクトでは Assets/7274Automata にVRMと同名系列のmotion.jsonとAutomatonDeployment.cs、Assets/Editor にValidationの2本を入れ、Check7274.Run、DeploymentPlayCheck.Begin の順に実行した。配布用パッケージにEditor検査スクリプトは含めない。

`verify_delivery.py` の引数はUnity検証コピー、DBのVRMs/DB_PrimaryMobsフォルダの順。検証コピー直下に workbench09-*.log とエクスポートしたunitypackageが必要。照合するだけでDBには書き込まない。

最初に Source、series09/Armored/7274-armored-wip.json、ArmStudy/Armored/7274-armored-wip.json とスクリプトを新しい作業用ディレクトリへコピーする。旧データの BeforeCrown は混ぜない。刻印時には最初の原本をここに残して再計算に使う。型番の輪郭は機体の色面と分割線に従い、面ごとに切り分ける。分割前後の面積と字形の被覆を確認する。武装銘板の立体文字だけは前面に付け、同一ボーンに固定する。接触回避のため肩当て等への彫り込み深さはゼロとした。

`verify_blend.py` の引数は保存先の絶対パス。検証対象の .blend 29件だけを置いた複製を指定する。裏面処理や厚さは監修前。比較案の腕チェックには個別の `ArmStudy/7274IS181/arm-travel.json` を使う。比較案のVRMは再構築時に生成され、配布用26体と分けてビューアに内蔵している。

