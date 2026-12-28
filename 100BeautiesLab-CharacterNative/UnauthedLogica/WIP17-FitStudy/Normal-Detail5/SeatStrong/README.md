# 7274IS30 SeatStrong　蓋4枚に設けた固定通路

2026-12-28　[VRMと付属JSON](Models/7274IS30/) ｜ [Blender](Blender/7274IS30-SeatStrong.blend) ｜ [判定とSHA-256](summary.json) ｜ [依頼書](../../../../../.agents/handoffs/20261228-30-seat-strength.md)

**6条件に合格した範囲は、左右の上段棒と蓋4枚の交差を解消する変更。** ServiceLite の棒と受け、後扉を保ち、Lid lid L0・L1・R0・R1 の外角だけを加工した。可動板、骨、チャンネルは追加していない。窓と上レールは外周条件に合わず元のまま。現行品の差し替えと採用判断は行っていない。

## 受入条件

各値は採用済み ServiceLite → SeatStrong。機体全体の安全率、実機強度の判定は含めない。

|条件|判定|前後の比較|
|---|---|---|
|1 掛かり|合格|4本とも14.0000→14.0000 mm。棒の全長65.3922 mmを維持|
|2 部品別の最大応力|合格|蓋4枚中の最大1.5682→1.5673 MPa。相手の上段棒2本中の最大37.7323→37.7323 MPa。最大増加率0%|
|3 最後の2段の差|合格|6部品中の最大6.36→6.41%。各部品で10%以内|
|4 肉厚と閉じた立体|合格|蓋4枚とも2.6000→2.6000 mm。切削部に側壁を設け、各1連結の閉じた立体|
|5 交差|合格|局所14→10組、全身1,202→1,190組。両方で新規組・時点増加・追加時点は0|
|6 形と動き|合格|F1・F88の外周差0画素、床の差0 mm。収納半径174.3737→174.3737 mm。骨・材質・メタ情報と5クリップ全95,773キーが一致|

## 変更箇所

幅約22 mm、長さ156 mmの各蓋で、後端から15 mmの区間の外縁を4.3 mm内側へ移した。そこから19 mmかけて余弦曲線を20分割した形で元の外縁に戻した。端の残り幅は約17.7 mm。1枚の体積は約8,923→8,649 mm³。取付側の長辺は維持した。

**左列が現行、右列が候補。** 上段はF10の左蓋L0、下段はF10.75のL1。青が蓋、黄が上段棒、赤が同じ場所を占めていた部分。各蓋の板厚中央を通るXZ断面を同じ縮尺で描いた。格子は5 mm。

![左の上段棒が蓋2枚を通過する断面の比較](sections.png)

[局所と全身の差分](contacts.json) ・ [全身の時点記録](After/30.json) ・ [局所の部品対](Receivers/30-raw.json) ・ [追加の細かい時点での検査](fine.json)

- 局所1,097時点はF1〜6とF200〜205を1/32刻み、中間を1/4刻み。全身817時点は1/4刻みで別骨間を再走査した。元の時点集合から外れた交差を組ごとに数えた。継ぎ目の例外は使っていない。
- 左右の上段棒と蓋0で各20→0時点、蓋1で各12→0時点。全身で減った残り8組は蓋と肩リンクの組。同じ4つの棒・蓋の組を追加で1/32刻みの6,529時点で調べると、蓋0が左右各164→0、蓋1が各102→0時点。候補の最小離隔はL0が0.551、L1が1.324、R0が0.674、R1が1.324 mm。
- **残る局所10組** は各側で下段棒と窓、上段棒と上レール・頬2部品・外装の蓋（G035／G020）。連続時間、完全内包、荷重変形後の干渉までは保証できない。

### 窓と上レールを変更しなかった理由

ServiceLite の長さの棒で、[GuideBrake の開口だけを移した比較](screen-views.json) と [1.2 mmの壁を置いた比較](baffle-views.json) を個別に行った。F88の61方向中の最大外周差は窓で78／80画素、上レールで832／988画素。[後者](baffles.json) は窓にコの字形の壁、レールに棒先端より奥の板を仮置きして棒との交差は消えたが、外周条件で除外した。開口の縁を一体化する前の配置試験であり、これらの部品を合格品に含めていない。

SeatBrake の可動板も比較した。展開時に外周を戻せる一方、同案の上段の掛かりは約10.15 mmで、板の実厚、案内と抜け止めも未設計。今回は固定通路で減らせる4組を対象にした。

## 応力と収束

[計算前に固定した条件](METHOD.md) ・ [全分割と全荷重ケース](stress.json) ・ [荷重・掛かり・肉厚](geometry.json)

ServiceStrong の材料と片側荷重Bの式を使用。E=68,900 MPa、ν=0.33、密度2.70 g/cm³、3m(g+a) を24 Hzの205キーから求めると左16.8063 N、右16.8076 N。前後で同じ値。ServiceDrive の荷重16.8577 Nでの線形換算も記録した（蓋最大1.5729→1.5719、棒最大37.8448→37.8448 MPa）。

|対象|最細分割での最大 MPa|最細2段の差、現行→候補|切削周囲の最大 MPa|
|---|---:|---:|---:|
|L0|1.568114→1.567130|6.36→6.41%|0.56484→0.46317|
|L1|1.568114→1.567130|6.36→6.41%|0.56484→0.46317|
|R0|1.568236→1.567251|6.36→6.41%|0.56489→0.46321|
|R1|1.568236→1.567252|6.36→6.41%|0.56489→0.46321|
|上段棒 左|37.729408→37.729408|3.43→3.43%|加工なし|
|上段棒 右|37.732254→37.732254|3.43→3.43%|加工なし|

- 蓋には既存の拘束指定がないため、内側長辺を固定し外側長辺に荷重Bを分布させる補足試験を置いた。固定端から1 mmを除外し、切削部は全体にも含めた。棒はBの前後端×XYの4ケースで軸受け反力を与え、載荷端1.4 mmを除外。除外前の最大も記録した。比較対象は加工した蓋とその通路の相手の棒。既存の食い込みを物理的な締結とは仮定していない。
- 細長い板と等断面の棒に沿わせた8節点六面体で基準版と候補を両方解いた。蓋は1,100・3,420・8,320・16,500要素。第2→3段で10%を超えたため全4枚をさらに細分化した。棒は1本あたり640・4,096・13,824要素。前回の四面体計算との混在はない。最大相対残差は4.24×10⁻¹¹以下。単軸引張1 MPaの独立試験も [summary.json](summary.json) に記録した。
- FEMの分割差は指定された最後の2段の比較。蓋の低下量は分割差より小さく、実物で強度が改善したとは判断できない。実機の固定、接触荷重の実分布、疲労や衝撃、従来の安全率不足の解消は未確認。

## 形状と資源

- [GPUでの頂点比較](gpu.json) ・ [支持高と全キー](30-verify.json) ・ [基本6方向](30-views.json) ・ [61方向](angles.json)。OpenGL 4.3／RTX 5060 Tiで頂点変換、床と収納半径、肉厚の対向面探索、各姿勢12万方向の支持高、投影と断面描画を実行。F1・88・118・205の支持高差は0 mm。61方向は0.5 mm/画素で穴を埋めた外周を比較。内部開口まで含めた投影の最大差はF1で0画素、F88で48画素。
- [GPUで外周を再検査](outer-gpu.json) した。画面端から4近傍でつながる背景を計算シェーダーで求め、122投影の外周差と内部を含む差が最初の集計と一致した。閉じた穴と外に通じる穴のテストも実施。
- [Blender 5.3.1再読込](Blender/7274IS30.json) は別プロセス。159骨・370メッシュ、5動作21姿勢の[外接箱のGPU照合](Blender/7274IS30-bounds.json)で最大差0.002317 mm。Unityは依頼元の担当。
- CPUはIdle、論理CPU 12・13の2個に限定し、数値計算1スレッド、Blenderは -t 2。重い処理は1本ずつ実行した。CPUに残した処理はVRMの読書き・補間・骨行列生成、立体構築と位相検査、FCLでの三角面の交差と距離、凸包とGPU結果の穴埋め・集計、弾性行列の組立と疎行列求解、Blenderのインポート・保存・再読込、ハッシュ照合。

## 再現手順

同じ入力と解析環境を備えた別の作業コピーで、リポジトリ直下から実行する。中間ファイルは .cache/7274-seatstrong-1228/。既存の解析結果を再利用するため、入力やスクリプトを変えたときは空の作業フォルダで開始する。生成したVRMの SHA-256 が一致した結果だけを使う。VRMに付く5個のJSONは trial の参照先だけを更新した。

```powershell
$proc = [System.Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass = 'Idle'
$proc.ProcessorAffinity = 12288
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = $env:OMP_THREAD_LIMIT = $env:RAYON_NUM_THREADS = $env:TBB_NUM_THREADS = '1'
$env:PYTHONNOUSERSITE = $env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = '1'
$s = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/SeatStrong'
$p = '.cache/7274-strength-1228/venv/Scripts/python.exe'
$env:TEMP = $env:TMP = (New-Item -ItemType Directory -Force .cache/7274-seatstrong-1228).FullName
$env:PYTHONPATH = (Resolve-Path $s).Path+';'+(Resolve-Path '.cache/service-fit-7274/deps').Path
function Invoke-SeatStep([string]$file,[string[]]$parameters=@()) {
    & $p -B -u "$s/$file.py" @parameters
    if ($LASTEXITCODE -ne 0) { throw $file }
}
Invoke-SeatStep form
Invoke-SeatStep views
Invoke-SeatStep baffles
Invoke-SeatStep screen lids
Invoke-SeatStep audit_seat lids
Invoke-SeatStep gpu_check lids
Invoke-SeatStep stress lids
Invoke-SeatStep release promote
$env:BLENDER_USER_CONFIG = Join-Path $env:TEMP 'blender-config'
$env:BLENDER_USER_SCRIPTS = Join-Path $env:TEMP 'blender-scripts'
$env:BLENDER_USER_DATAFILES = Join-Path $env:TEMP 'blender-datafiles'
$blender = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
foreach ($mode in 'build','reopen') {
    & $blender --background --factory-startup --disable-autoexec --offline-mode -t 2 --python-exit-code 1 -P "$s/blender30.py" -- $mode 30
    if ($LASTEXITCODE -ne 0) { throw $mode }
}
Invoke-SeatStep bounds_gpu
Invoke-SeatStep detail
Invoke-SeatStep outline_gpu
Invoke-SeatStep release finish
```
