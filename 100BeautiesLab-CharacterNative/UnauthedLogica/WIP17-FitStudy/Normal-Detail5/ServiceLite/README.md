# 7274IS ServiceLite　強度と交差の比較

2026-12-28　[依頼書](../../../../../.agents/handoffs/20261228-7274-service-lite.md) ｜ [結果と SHA-256](summary.json) ｜ [前回の解析条件](../ServiceStrong/README.md)

**候補は11・30・280の3機。27は変更なし。** 合格は ServiceDrive に対する今回の相対条件に限る。採用中のモデルはそのまま。採用の判断は User、Unity での確認は依頼元が担当する。

## 機体ごとの結果

各欄は ServiceDrive → 今回。交差は一度でも交差した部品の組数。局所は機構単位に集約し、集約前の実部品対も検査した。応力は同じ片側荷重 B でのミーゼス応力。変更部品の中で前後それぞれの最大値を示す。合否は変更部品と直接の相手を**部品別に**比較して決めた。

|機体|判定|局所 1,097時点|集約前|全身 817時点|変更部品の最大 MPa|部品別で最大の増加|
|---|---|---:|---:|---:|---:|---:|
|[11](Models/7274IS11/)|合格|14→12|24→22|1,188→1,186|139.19→73.94|+4.18% 右上の扉側受け|
|[27](Trials/27-first.json)|変更なし|22→22|30→30|2,777→2,777|変更部品なし|現行を維持|
|[30](Models/7274IS30/)|合格|18→14|22→14|1,210→1,202|6.34→6.26|+2.95% 右上の扉ストラップ|
|[280](Models/7274IS280/)|合格|22→20|32→30|2,605→2,603|141.22→102.47|+0.94% 右下の扉側受け|

- 3機とも新規の組、時点数が増えた組、元の集合にない交差時点はすべて0。既存の交差は残る。変更部品と相手を合わせた最大は11で139.19→73.94、30で65.07→65.07、280で193.14→193.14 MPa。30・280のこの最大値は形状不変の部品による。
- 事前条件は部品最大の増加率 ≤5%、掛かり短縮なし、標本最小肉厚の減少なし、局所・全身の両方で組数減、運動・外周・床の維持。後扉の局所減肉と応力を下記に併記した。掛かりと標本肉厚の比較は座標の丸め幅 0.0001 mm を許容した。全機の骨格・柱の橋は無加工。

### 選んだ変更と外した変更

- **11**　ServiceFit から左右473の棒の自由端を Z=−76 mm に詰める形状と、右473の棒側受けの増厚（0.391→1.077 mm）を使用。左右の蓋との各14時点を解消。右上の扉側受けは2.646→2.757 MPa。[応力](11-stress.json)・[交差](11-contacts.json)
- **27**　右473の棒側受けの増厚だけが強度・掛かりの条件に残った。試した受けは5.576→5.679 MPaで、交差は1時点も変わらなかった。左・右383の棒は相手の腕が112.21→148.17 MPa（+32.04%）、77.89→84.85 MPa（+8.93%）のため除外。上段棒は掛かりを失う。現行の右上受けは5.576 MPaのまま。候補のVRM・Blenderは出力していない。[選別記録](Trials/27-screen.json)
- **30**　FitBrake の左右 Door A の上下2か所ずつを使用し、右上だけ深さ調整。棒・受けはすべて ServiceDrive のまま。上段の掛かり14 mmを保ち、左右の下段各362時点・上段各356時点で後扉との交差を解消。ServiceFit の上段棒は掛かりが7.903 mmまで減り、側板の変更は前回の荷重伝達試験で194.02→300.62、207.32→229.85 MPaとなったため外した。[応力](30-stress.json)・[交差](30-contacts.json)
- **280**　ServiceFit から左383の棒の自由端 Z=−77.6 mm、左473（外側の後方延長を含む）・右383の棒側受けの増厚（各0.391→1.077 mm）を使用。通気部とそのストラップとの各207時点を解消。右下の棒は立上り部の応力増が5%を超えたため外した。[応力](280-stress.json)・[交差](280-contacts.json)

保存した立体の差を取り、3個の受けで除去体積0、3本の棒で変更が自由端の先だけであることを確認した。棒の X・Y 外形と残存部分を維持。レール受けの角を削る案は標本肉厚が減る。機体別の除外理由は [Trials](Trials/) にある。

## 30の後扉

右上の切削終端を F1 の Z=−139.95 から −139.65 mm に変更（0.30 mm深くした）。原案は右扉の最細分割で5.09→11.96 MPa、浅い案（−140.15）は4.30→4.64 MPaで、いずれも5%を超えた。変更案の各部品最大の増加率は粗・細・確認の順に最大2.58%、2.01%、2.95%。各案は切断面に合わせて再分割しており、同じ案の前後で比較した。[試した深さ](Trials/30-cut-depth.json)・[3分割条件の数値](30-door.csv)

|扉|下段の厚み mm（減少分）|上段の厚み mm（減少分）|扉全体の最大 MPa|切り欠き周囲のみの最大 MPa|
|---|---:|---:|---:|---:|
|左|13.699→8.984（4.715）|12.683→8.992（3.691）|5.796→5.701|1.255→3.234|
|右|13.094→8.552（4.542）|12.050→8.252（3.798）|6.339→6.257|1.448→5.490|

厚みは |X|=73.5、Y=−41.65／48.35 mm の Z 方向の測線。扉の標本最小肉厚は左2.381、右2.385 mmで前後同じ（最大差0.000003 mm）。周囲は |X|>68、Z<−138、各中心から Y 方向に6.5 mm未満の領域。**切り欠き付近では応力が上がる**。この領域も扉全体の最大値の探索に含めた。棒と扉の最小離隔は0.416 mm、保護板と扉は0.251 mm。[測線・離隔・接合部](30-hinge.json)

### 応力の比較条件と限界

- [ServiceStrong](../ServiceStrong/) の線形四面体、E=68,900 MPa、ν=0.33、密度2.70 g/cm³、耐力245 MPaの仮定を引き継いだ。荷重Aの骨格・柱・取付断面は変更せず、既存の計算を参照。可動部は片側ごとに ServiceDrive の B=3m(g+a) を固定し、X・Y別に負荷。a は CoreDeploy 205キーを24 Hzで差分。候補の実形状から再計算した B はいずれも同等以下。各 stress.json の actual_B_MPa はその荷重での換算値。
- 11・280は同じ bending.py の細分割を使用。最短時は棒・腕・立上りの後端3 mm固定、自由端に負荷。受けは F1 着座を仮定した別試験。両ケースを通じた各部品の最大を前回の [parts.csv](../ServiceStrong/parts.csv) と比較した。30は元の棒・受けの頂点と面、掛かりの一致を確認し、同じ負荷での既存値を使用。
- **後扉そのものは前回に拘束の指定がなく、補足の仮定を置いた。** 扉と上下のナックル・ストラップを一体とし、ピンとナックルの重なりにある節点を固定。片側の全荷重 B ≈16.86 N を体積で配分し、固定点から1 mm以内を除外した。横棒とピンは内端1.5 mmを固定し、上下の受け範囲へ半分ずつを載荷。形状・取付の重なりが不変であることを確認した。同じ骨のパネル取付部は扉と18 mm以上離れている。
- 扉は形状簡略化0.035 mm、四面体の目標最大体積7／3／1.5 mm³で切削面を共有し、切削部分の要素を除いた前後を対にした。保存VRMと切削再構成の体積差は左右とも0.01 mm³未満。CSVの FitBrake は左の流用形状、adjust--139.65 は右の調整形状を表す。表は最細分割の値。右扉の加工前は粗14.08、細6.18、確認6.34 MPaと分割依存があり、絶対応力の収束は保証できない。
- 11・27・280の展開途中の最短掛かり0 mm、30の棒と端板の約0.03 mmの離れは既存のまま。剛体の交差検査では、荷重で変形した場合の交差、連続時間のすき間、締結の成立、衝撃・疲労・実機強度は判定できない。

### 安全率2に向けた規模の見立て

荷重Aの現行安全率は11／27／30／280の順に0.634／0.607／1.667／0.642。同じ荷重と曲げ支配を仮定すると、許容応力122.5 MPaに達するには有効断面係数を概算で3.15／3.29／1.20／3.11倍にする規模。相似断面なら代表寸法で約1.47／1.49／1.06／1.46倍に相当する。
11・27・280は荷重を複数経路に分けるか、主断面と支持位置を見直す必要がある。棒の抜けと30の締結は別に解決が必要。粗密差もあるため寸法の確定・再設計は行っていない。

## 形状・運動とファイルの確認

|機体|収納半径 mm（F1・205の最大）|5クリップのキー総数|Blender再読込後の最大外接箱差 mm|
|---|---:|---:|---:|
|11|174.4653|93,889|0.000963未満|
|30|174.3737|95,773|0.002317未満|
|280|174.8780|144,261|0.000897未満|

- VRMの骨・材質・メタ情報、5クリップの時刻と出力の全配列は一致。付属JSONは各5点、trial がある場合だけ出力の SHA-256 に更新。Blender 5.3.1で保存後、別プロセスで再読込し、5クリップの21姿勢で全メッシュの外接箱を照合した。
- F1・88の6方向、各1,600角で外周・投影マスクの差は0画素。F1・88・118・205の12万方向で支持距離の差が0.001 mmを超えた方向は0（最大0.000016 mm未満）。局所の全時点で床の差0 mm。肉厚は各三角形の重心から対向面までの法線方向の標本値。
- [Receivers](Receivers/) は局所の実部品対、[After](After/) は全身の別骨間の交差記録。局所はF1〜6とF200〜205を1/32刻み、中間は1/4刻み。全身はF1〜205を1/4刻み。ServiceFit に保存された ServiceDrive の記録と照合。予選は変えた部品に関係する全身ペアを再検査し、最終候補は全身を再走査。各 contacts.json に差分、verify・views・walls に形状の記録を収めた。
- [summary.json](summary.json) は機体別の入力・出力ハッシュ、部品別応力、試験結果、同ファイル以外の成果物一覧と SHA-256 を含む。27のハッシュは現行VRM。除外した試作は Trials 内の記録のみで、Models に含めていない。

## 再検査と再生成

リポジトリ直下で PowerShell を使用。既存の解析環境と .cache/service-fit-7274/deps、OpenGL 4.3、同じ入力フォルダが必要。既存成果物の照合だけなら次のブロックで完了する。全体を再生成するときは新しい作業コピーで同じ環境設定の後、次の生成手順を実行する。生成中の記録は .cache/7274-lite-1228/ に置く。

```powershell
$proc = [System.Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass = 'BelowNormal'
$proc.ProcessorAffinity = 61440  # 今回のPCの論理CPU 12〜15
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '1'
$env:OMP_THREAD_LIMIT = '2'
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = $env:PYTHONNOUSERSITE = '1'
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5'
$s = "$d/ServiceLite"
$p = '.cache/7274-strength-1228/venv/Scripts/python.exe'
$env:TEMP = $env:TMP = (New-Item -ItemType Directory -Force .cache/7274-lite-1228).FullName
$env:PYTHONPATH = (Resolve-Path $s).Path+';'+(Resolve-Path "$d/ServiceStrong").Path+';'+(Resolve-Path "$d/ServiceFit").Path+';'+(Resolve-Path '.cache/service-fit-7274/deps').Path
$index = Get-Content "$s/summary.json" -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($entry in $index.files_sha256.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $s $entry.Name) -Algorithm SHA256).Hash -ne $entry.Value) { throw $entry.Name }
}
```

```powershell
function Invoke-LiteScript([string]$file, [string[]]$parameters = @()) {
    & $p -B -u "$s/$file.py" @parameters
    if ($LASTEXITCODE -ne 0) { throw $file }
}
Invoke-LiteScript screen
Invoke-LiteScript door
Invoke-LiteScript adjust @('-140.15','-139.65')
Invoke-LiteScript contacts_lite
Invoke-LiteScript qualify
Invoke-LiteScript qualify30
Invoke-LiteScript promote
$blender = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$env:BLENDER_USER_CONFIG = Join-Path $env:TEMP 'blender-config'
$env:BLENDER_USER_SCRIPTS = Join-Path $env:TEMP 'blender-scripts'
$env:BLENDER_USER_DATAFILES = Join-Path $env:TEMP 'blender-datafiles'
$proc.ProcessorAffinity = 12288
foreach ($mode in 'build','reopen') {
    & $blender --background --factory-startup --disable-autoexec --offline-mode -t 2 --python-exit-code 1 -P "$s/blender_lite.py" -- $mode 11 30 280
    if ($LASTEXITCODE -ne 0) { throw $mode }
}
Invoke-LiteScript compare_blend
Invoke-LiteScript report_lite
```

report_lite.py は保存先のVRM、交差の全時点の差分、解析表、付属ファイルと Blender のハッシュを再照合し、summary.json を更新する。
