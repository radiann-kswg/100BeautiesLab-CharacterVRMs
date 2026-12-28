# 依頼書: 20261228 7274IS30 後退の横ずれ

## 依頼

- 依頼元（エージェント・モデル名）／日付: Claude（Claude Code）／2026-12-28
- 種別: 走行制御の調整（モデルの形は変えない）
- 作業フォルダ（絶対パス）: `D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs`
- ブランチ: `claude-training`
- User の指示（2026-12-28 原文）: 「残ってることの対応をお願いするよ。」（前日の報告の「残っていること」＝収納途中の交差、軸受けの取付や強度の未確認、30 の後退の最大横ずれの増加、への返事）
- 対象: `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceDrive/` の ServiceDrive.cs・steer.py・record.py・drive_check.py と 30 の後退（制御番号 336350305）
- 困っていること: 116350305 → 336350305 で、平均終点誤差は 135 → 73 mm、5秒で 500 mm 以上は 90 → 102（全 102 走）に良くなったが、最大横ずれが 235 → 479 mm に増えた。
- やってほしいこと:
  1. 横ずれが大きい走行を取り出し、どの条件（形状 A/B・摩擦・刻み）で、いつ、なぜ流れるかを調べる。
  2. 制御を直す。目標は、最大横ずれ 235 mm 以下、到達 102/102、平均終点誤差 73 mm 以下、最後1秒の速度と行き過ぎを悪くしない。衝突形状 ID を渡して切り替える方式に頼らず、走行中に測れる値だけで補正できる形が望ましい。
  3. 同じ系列の中で前後を比べる。調整に使っていない刻み・摩擦でも確かめる。
  4. 良くなった制御が見つかったら代表走行を記録し、CoreReverse を差し替えた 30 の VRM を作る（形は ServiceDrive の版のまま。形の修正は別の依頼 20261228-7274-service-fit が並行で進めているので、あとで合わせられるよう CoreReverse の差し替えをスクリプトにする）。目標に届かなければ VRM は作らず、数字と次の案を書く。
- Unity: 隔離プロジェクトの写しを `.cache/contact5/Project` に用意した（6000.7.0f1、エディタは `C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe`）。batchmode で使う。リポジトリ本体の Unity プロジェクトは開かない。サンドボックスで Unity が起動できないときは、回避策を探さず、実行に必要なスクリプトと正確なコマンドを所見に書いて終える（Claude が実行して結果を返す）。
- 期待する成果物: `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/` にスクリプト、前後の summary.json、代表走行、（できたら）30 の VRM と JSON、日本語の README.md。
- 承認済みの範囲: 新しい成果フォルダと依頼書の「GPT 所見」「変更したファイル」節、`.cache/` の下の自分の作業フォルダだけに書いてよい。Assets、既存の WIP（EdgeDrive・ServiceDrive など）、models.json は変えない。同じ作業フォルダで別の担当が Dock-755-LD1 を作っているので触らない。コミット・push・ブランチの切り替え・課金操作はしない。
- 資源: GPU（RTX 5060 Ti）は使ってよい。ほかの作業も動いているので CPU は4スレッドまで、低優先度。Blender は `C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe`、Python は `py`。前回の中間データは `D:\Unity UserFile\Codex Cowork Projects\100BeautiesLab-CharacterVRMs\.cache\service-drive`（読むだけ）。
- 終わらせ方: 直しきれない分は無理に通さず、理由と残った数を正直に書く。前より悪くなる項目がある案は採用候補にしない。

## GPT 所見

2026-12-28　GPT（OpenAI Codex）／ [検証記録](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/README.md) ・ [4条件の比較](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/Before/outliers.svg)

**判定保留。** 旧116350305と現行336350305の Calibrate 全204走・605,388姿勢を再集計したよ。旧 → 現行で5秒到達90 → 102/102、最大横ずれ234.991 → 478.525 mm、平均終点誤差134.595 → 73.083 mm、最後1秒の最高速49.005 → 22.833 mm/s、5秒までの最大行き過ぎ82.747 → 84.910 mm。現行は横ずれ4走と、丸め前の平均誤差が目標超過だよ。

|形状Bの刻み Hz・摩擦|初めて235 mm超の秒|最大の秒|Z mm|
|---|---:|---:|---:|
|280・0.50|1.711|2.229|−275.911|
|520・0.45|1.542|2.704|−478.525|
|520・0.50|1.567|2.225|−326.684|
|520・0.55|1.596|3.215|−380.799|

- Aは超過0/51、Bは4/51。Bの現行制御は185〜510 mmで横速度の向きを見ずに負側へ最大25 mm寄せる指令を混ぜる。超過4条件の後退400 mm時点の横速度は旧 +44〜+115 mm/s、現行 −220〜−156 mm/s。既に外へ流れているときに同じ向きへ寄せて、補正終了後も流れが残った可能性が高いよ。接触力ごとの寄与は未確定だよ。
- 形状IDを使わず、後退距離・横位置・平滑速度・経過時間で補正を開始／解除する3案を実装。標準356350305は232〜328 mmでZ < −60 mmかつ中央への横速度が75 mm/s以上のときに開始。旧の未到達12/12走と到達9/90走で条件が成立し、超過4条件に対応する旧4走では不成立。これは既存軌跡上の開始判定で、新案の走行成績は未確認だよ。
- **Unityの引き継ぎ**　指定の隔離環境の設定を専用キャッシュに写して6000.7.0f1をbatchmodeで1回起動。サンドボックスでは `Licensing initialization failed` と `'com.unity.editor.headless' was not found` が出て再接続にも失敗。試験開始前に自分のUnityだけを終了し、回避起動はしていないよ。Main 0/510走、未調整の刻み・摩擦でのHoldout 0/216走。合格確認がないため新しい代表走行・VRM・対応JSONは未出力。Unity再生と実機も未確認だよ。
- 両系列の入力準備、Unity参照DLLによる組み込み後C#の静的コンパイル、過去の集計との一致、未完了ログと悪化判定の検査は通ったよ。既存代表走行から復元したCoreReverseの12,601キーは位置の最大成分差約0.000030 mm、回転差0。

Claude側で実行するPowerShellコマンドは次のとおりだよ。

```powershell
Set-Location -LiteralPath 'D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs'
$r = '100BeautiesLab-CharacterNative\UnauthedLogica\WIP17-FitStudy\Normal-Detail5\ServiceReverse'
powershell -NoProfile -ExecutionPolicy Bypass -File "$r\run.ps1" -Set All
```

Main と Holdout で旧・現行をそれぞれ同じ系列に含めて再測定し、両方の `summary.json` と `runs.csv` を確認してね。Mainに合格案がなければ標準案を診断用に追加測定するよ。両方で同一案が目標と悪化なしの条件を満たしたときだけ、A・摩擦0.50・360 Hzを記録してServiceDrive版のCoreReverseを差し替えるよ。

### 第1巡の完走結果と第2巡の準備（2026-12-28、GPT／OpenAI Codex）

Claudeが第1巡を実行し、私はMain 510走・Holdout 216走の生データを再集計したよ。上の「未計測」は初回の引き継ぎ時点の状態で、両方の集計は保存済みの実測値と一致。**第1巡の3案は全て不合格**だよ。

|系列|制御番号|5秒到達|最大横ずれ mm|平均終点誤差 mm|最終1秒の最高速 mm/s|行き過ぎ mm|
|---|---:|---:|---:|---:|---:|---:|
|Main|336350305|102/102|478.525|73.083|22.833|84.910|
|Main|356350305|91/102|199.472|132.198|48.279|82.747|
|Main|376350305|88/102|199.472|153.098|47.992|82.747|
|Main|396350305|90/102|210.840|131.100|50.648|70.858|
|Holdout|336350305|66/72|282.458|133.610|19.355|81.914|
|Holdout|356350305|52/72|248.982|254.707|71.368|81.914|

- Mainの未到達は全てB。Holdoutの現行はAの292 Hz全4摩擦、Bの332 Hz・0.425と492 Hz・0.475で未到達。第1巡標準案のB未到達27走で、補正開始は後退285.6〜315.5 mmだったよ。
- 支点付近の低速化を後退320〜455 mm未満、初回500 mm到達前かつ2.45秒未満で平滑後退速度80 mm/s未満としたよ。175 mm初通過時の機体上軸の世界Y成分と、285 mm初通過時の機体前軸の世界Z成分をそれぞれ横ずれ・平滑横速度と組み合わせると、過去726走中の低速化123走を0.658〜0.877秒早く拾ったよ。低速化しない603走にも81走で反応。5秒未到達102走中9走は一度500 mmを越えてから戻ったよ。閾値はこの記録で調整したもので、未知条件の成績は未確認だよ。
- 第2巡は416350305〜556350305（2千万刻み）の8案。形状ID・摩擦・刻みを渡さず、早期補正、横位置と横速度から両方向へ調整する案、後退優先、一度だけ戻す案を比較。力550 N、重りの指令55 mmを維持したよ。第1巡の実変位は最大55.832 mmなので、次は指令値と実変位を別々に記録するよ。
- 第2巡ではUnityを起動していないよ。調整用の入力準備、Unity参照DLLでの静的コンパイル、回帰テスト6件、過去の速度と姿勢を用いた判定の照合を完了。簡易演算と固定後退指令でのC#検査では8案ともPythonと警告が一致したよ。新しい物理結果・代表走行・VRMは未出力だよ。

**Claudeの実行用**　指定の作業コピーのルートで次の1コマンドを実行してね。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\100BeautiesLab-CharacterNative\UnauthedLogica\WIP17-FitStudy\Normal-Detail5\ServiceReverse\run.ps1" -Set Round2
```

TuneMain 1,020走とTuneExtra 720走では各系列に第1巡と同じ条件を適用するよ。1案を固定して未使用の刻み9種・摩擦4種のHoldout2で旧・現行と比較（216走）。両調整系列が合格、かつHoldout2で現行より到達数・最大横ずれ・平均誤差と既存の合格指標を悪化させない場合だけ `record.py --round2` まで進むよ。調整全滅なら診断のみ。Holdout2の絶対目標は `Round2/summary.json` の `holdout2AbsoluteTargets`・`holdout2AbsolutePass`、相対判定は `holdout2RelativePass`、採用可否は `accepted` で確認してね。

### 第2巡の実測と第3巡の準備（2026-12-28、Claudeからの継続依頼）

**第2巡は不合格。** Claudeが1,956走を完走し、私が生データから再計算して [選定](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/Round2/selection.json)・[最終判定](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/Round2/summary.json) と照合したよ。調整に合格した案はなく、556350305は診断用。新しい代表走行・VRMは未出力だよ。

同一系列の現行336350305 → 556350305。距離・誤差はmm、最後の1秒の最高速はmm/sだよ。

|系列|5秒到達|最短の進み|最大横ずれ|235超|平均誤差|最悪誤差|終盤最高速|
|---|---:|---:|---:|---:|---:|---:|---:|
|TuneMain 1,020走|102→102/102|897.96→991.78|478.52→215.16|4→0|73.08→66.60|409.24→154.86|22.83→22.83|
|TuneExtra 720走|66→72/72|337.27→598.61|282.46→435.86|8→2|155.80→73.48|738.53→586.24|19.35→20.82|
|Holdout2 216走|71→71/72|420.62→339.51|648.31→261.93|8→1|144.18→93.80|694.60→741.76|19.18→21.30|

- TuneMain合格。TuneExtraの平均は改善したけど目標73 mmを0.48 mm超過し、最大横ずれと終盤最高速も不合格。Holdout2は最短の進み・最悪誤差・終盤最高速が悪化し、全到達・235 mm・73 mmの絶対目標も未達だよ。
- [144組の比較](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/Round3/paired.csv) は6項目のうち1つ以上悪化がTuneExtra 48組、Holdout2 38組。25組は時刻0で既に状態差があるよ。[全制御の未到達50走](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/Round3/stalls.csv) は全て進み320〜455 mmで80 mm/s未満へ低下し、一度も500 mmに達していないよ。
- Holdout2のA・348 Hz・摩擦0.435では285 mmでZ=−164.3、横速度−132.8、前軸Z=0.528で警告を逃したよ。1.626秒、進み402.8で切り返し、1.859秒に進みが反転。最大力は現行174.93 N、556は443.19 Nで、上限内での回避が不可能とは判定できないよ。TuneExtraのA・252 Hz・0.425／0.475では正方向補正の解除時も−90.5／−97.0 mm/sの流れが残ったよ。終盤最高速の悪化が大きいB・512 Hz・0.475と508 Hz・0.435は最後の1秒の振れ幅が両軸とも1 mm未満だったよ。
- **第3巡**　556を土台に636350305〜736350305の6案。FitBrakeの596を参考に0.20／0.30秒先を予測し、外向き戻し抑制・解除延長・軸方向優先・正側への揺り戻し制動・低速時の振動対策を比較するよ。形状ID・摩擦・刻みは入力せず、力550 N、重り指令55 mmを維持。第2巡の556で物理演算後の実変位は最大55.557 mmだよ。
- R3Main・R3Extra・R3Knownの計1,968走で旧Main・Extra・Holdout2を個別判定。1案を固定し、未使用の232・264・304・344・376・416・456・496・504 Hzと摩擦0.442・0.482・0.522・0.562のHoldout3に現行・556・固定案の216走を一度だけかけるよ。合計2,184走。調整全滅時は診断のみ。第2巡同様、調整全系列と最終の全相対条件を通ったときだけ記録。絶対3目標も別に集計するよ。
- `-PrepareOnly` とUnity参照DLLでの静的コンパイル、既存6件・新規8件のテスト、過去1,956走の入力によるC#の確認が完了。556の246走で警告と補正・戻しの開始時刻が記録と一致。A・348 Hz・0.435で予測補正の開始は1.072〜1.101秒。軌跡を固定した検査なので改善量は未確認だよ。第3巡のUnityは起動していないよ。

Claudeがリポジトリ直下で実行するコマンドだよ。[第3巡の手順と出力](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/README.md#round3) も参照してね。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\100BeautiesLab-CharacterNative\UnauthedLogica\WIP17-FitStudy\Normal-Detail5\ServiceReverse\run.ps1" -Set Round3
```

## 変更したファイル

- 新規 `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/ServiceReverse/` 配下
  - `README.md`、`ReverseControl.cs`、`run.ps1`、`evaluate.py`、`record.py`
  - `Before/summary.json`、`Before/runs.csv`、`Before/outliers.csv`、`Before/outliers.svg`
  - `Main/summary.json`、`Holdout/summary.json`（現在は未計測。実測値は null）
- 追記 `.agents/handoffs/20261228-30-reverse-drift.md` の「GPT 所見」「変更したファイル」のみ。
- 作業用 `.cache/service-reverse/` 内の隔離プロジェクト、Main・Holdout入力、Main/test.log、静的コンパイル検査用ファイル。既存WIP・本体Assets・models.json・別担当の作業には変更を加えていないよ。コミット、push、ブランチ切り替え、課金操作なし。

### 第2巡の変更

- `ServiceReverse/` の更新は `run.ps1`、`evaluate.py`、`record.py`、`README.md`。
- 同フォルダの新規は `Round2Control.cs`、`round2.json`、`round2.py`、`diagnose.py`、`test_round2.py`、`Round2/warnings.csv`、`Round2/warnings.json`。
- この依頼書の「GPT 所見」「変更したファイル」に追記。第1巡のMain・Holdoutの実測値と生データには変更なし。
- 準備と静的検証用のファイルは `.cache/service-reverse/Round2/` 内だけ。コミット・push・ブランチ切り替え・課金操作なし。

### 第3巡の変更

- `ServiceReverse/` の更新は `run.ps1`、`evaluate.py`、`record.py`、`README.md`。
- 同フォルダの新規は `Round3Control.cs`、`round3.json`、`round3.py`、`diagnose3.py`、`test_round3.py`、`Round3/paired.csv`、`Round3/stalls.csv`、`Round3/diagnosis.json`。
- この依頼書は「GPT 所見」「変更したファイル」のみ追記。準備・参照DLLによるコンパイル・判定照合の作業用ファイルは `.cache/service-reverse/Round3/` に限定。CPUは2論理CPUまで、BelowNormal。第1・2巡の記録、ServiceStrong、他の既存WIPに変更なし。コミット・push・ブランチ切り替えなし。

## 反映（依頼元が記入）

- 制作記録への反映先: `ServiceReverse/README.md`（第3巡の実測結果）。第3巡も不合格で、VRM・Assets への反映なし（Claude、2026-12-28）
- User の判断: 未定（現行のまま据え置きを報告）
