# 試作10の再構築

作業用の複製でコマンドを順番に実行する。制作に使用したのは Blender 5.3.1、VRM Add-on 4.10.5、Windows上のPython 3.12とNumPy、SciPy、manifold3d 4.0、Shapely 2.2。run.py 冒頭の Blender 実行ファイルの場所を確認。テストは既存の制作データを更新するので、新しい複製を使う。

```powershell
$ids = '00','05','06','07','11','14','20','27','30','112','182','273'
python prepare.py
python faceplan.py $ids
python run.py series10 build $ids
python rigid.py series10 ($ids | ForEach-Object { "7274IS$_" })
python run.py series10 a-build $ids
python rigid.py series10/Armored ($ids | ForEach-Object { "7274IS$_-Armored" })
python stamp.py $ids
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P sync_inlay.py -- $ids
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P top_views.py -- series10 $ids
python run.py series10 render $ids
python run.py series10 rear $ids
python run.py series10 a-render $ids
$normal = $ids | ForEach-Object { "series10/7274IS$_" }
$armed = $ids | ForEach-Object { "series10/Armored/7274IS$_-Armored" }
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P proof10.py -- $normal
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P proof10.py -- $armed
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P verify_core.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P dock07.py -- series10
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 series10/DockStudy/181-182-dock.blend -P movie.py
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P catalog.py -- series10 --catalog
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P catalog.py -- series10 --catalog --faces
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P catalog.py -- series10 --catalog --cores
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P overview.py -- series10
node --max-old-space-size=4500 bundle.mjs
node qa.cjs
```

脚装甲は calf.py と milling.py を通常の生成時に実行する。WIP09の baseline と今回の verified に対し、report_guards.py で guards.md を作成。baseline の各 source は WIP09 の通常VRMのSHA-256。再計測時は以下を使う。

```powershell
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P calf_check.py -- verified series10 $ids
python report_guards.py
```

`prepare.py` は Source から Skins を作る。番号181は腰の内側に隠れるホイールも単独で外皮を採り直す。`slot.py` は通常の組み立て中に一度呼び出す。`rigid.py` は書き出し時の単位倍率の丸めを検査して除き、逆バインド行列を再計算し、動作をVRMとJSONに記録する。検査用の `export-audit.json` は部品対の最初の検出コマを含む。記録済みVRMを capture.py で読み込んで撮影する。dock07.py は07から継続したファイル名で、入力には10を指定する。

ビューアの再構築は CreationsDB の vendor/three、rolldown、Playwright を使う。bundle.mjs と qa.cjs の依存パスを確認。検証用Unityプロジェクトでは Assets/7274Automata にVRMと同名系列のmotion.jsonとAutomatonDeployment.cs、Assets/7274Automata/Editor にAutomatonReview.cs、Assets/Editor にValidationの2本を入れ、Check7274.Run、DeploymentPlayCheck.Begin の順に実行した。配布用パッケージに自動終了する検査スクリプトは含めない。検証用の2本は専用の空プロジェクトでのみ使用し、作業中のエディターで実行しない。

`verify_delivery.py` の引数はUnity検証コピー、DBのVRMs/DB_PrimaryMobsフォルダの順。検証コピー直下に workbench10-*.log とエクスポートしたunitypackageが必要。照合するだけでDBには書き込まない。

181は試作09を継続する。最初に同梱の181-comparison.blend、ArmStudy、series10/7274IS181、series10/Armored/7274IS181-Armored、Source、series10/Armored/7274-armored-wip.json とスクリプトを新しい作業用ディレクトリへコピーする。旧データの BeforeCrown は混ぜない。刻印時には最初の原本をここに残して再計算に使う。型番の輪郭は機体の色面と分割線に従い、面ごとに切り分ける。分割前後の面積と字形の被覆を確認する。武装銘板の立体文字だけは前面に付け、同一ボーンに固定する。接触回避のため肩当て等への彫り込み深さはゼロとした。

`verify_blend.py` の引数は保存先の絶対パス。検証対象の .blend 29件だけを置いた複製を指定する。裏面処理や厚さは監修前。比較案の腕チェックには個別の `ArmStudy/7274IS181/arm-travel.json` を使う。比較案のVRMは試作09の ArmStudy/7274IS181/7274IS181-WIP.vrm を同じ位置に置いて使う。配布用26体と分けてビューアに内蔵している。

