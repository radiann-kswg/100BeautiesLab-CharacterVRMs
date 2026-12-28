# 7274IS30　後扉の逃げと後退時の横ずれの比較

[試作VRMと動作](Models/7274IS30/) ・ [編集用Blender](Blender/7274IS30-FitBrake.blend) ・ [ServiceFit](../ServiceFit/README.md)

## 後扉の加工

入力は ServiceFit 8d93a05ec6a6、出力は 0e083bc23129。左右の後扉だけに上下各1か所、幅6.44 mm、角半径0.72 mmの切り欠きを設けた。閉じた状態の中心から見た切削端は glTF Z = −139.95 mm。端部を貫く初案では蝶番の軸と扉の掛かりも減ったため、軸側の面を残した。残存体積は左99.56%、右99.59%。棒、受け、保護板、骨、材質、5クリップの全キーは入力と共通。開口から見える内部は変わる。強度と固定の成立は未判定。配置・完成版への取り込みは保留。

- [局所の交差](local.json) は往復1,097時点で8組から4組に減少。残るのは左右400対窓が各154時点と、左右490対上レールが各362時点。棒と保護板は同じ機構として集計した。受けへの掛かりを維持するため棒の短縮は行っていない。
- [距離](gaps.json) は1/32コマ刻みで全6,529時点を検査。後扉と保護板は最小0.2506 mm（F22）、棒は0.4161 mm以上（F59）。三角形表面間の離散測定で、連続時間の保証はない。
- [全身の検出](After/30.json) は異なる骨の組を1/4コマ刻み817時点で照合。全体1,200→1,192組、途中だけ395→387組。減少は後扉と棒4組、保護板4組。新規検出時点は0で、蝶番の軸と扉の組も変化なし。固定接合や意図した摺動も含む。
- [RTX 5060 Ti の支持高](30-verify.json) はF1・88・118・205の各12万方向で差0.001 mm超なし。半径174.374 mm。F1・88の[6方向](30-views.json)で外周差0、床の最低値の変化0。Blender 5.3.1で再度開き、159骨・370メッシュと5動作、[21姿勢の外接範囲](Blender/7274IS30-bounds.json)を確認。最大差0.00232 mm未満。

## 再検査

リポジトリ直下、ServiceFitと同じ検査ライブラリを使う。出力先はこの試作フォルダ。編集したものを残す場合は別コピーで実行する。

1. Python 3.12で relief.py build check full、次に gaps.py を実行。
2. Blender 5.3.1 で blend.py をバックグラウンド実行。引数は順に -- build 30 と -- reopen 30。最後にPythonで reopen.py 30 を実行。

## Unityでの検査

[写真と後扉の比較](index.html) ・ [再生記録](Unity/play.json) ・ [別途実施した後退制御の比較](Physics/README.md)

隔離した Unity 6000.7.0f1 と RTX 5060 Ti で30をこの版、11・27・280をServiceFit、273をServiceDriveにして検査した。5機とも再生版のSHA-256を照合。各205＋49＋398時点で実行し、復帰差0 mm。30の既存軌道は前進1,019.85 mm、後退1,015.60 mm。制御案の再生ではない。116画面のうち30の12枚を収録。

再生用の隔離コピーは .cache/contact5/Project。既存ServicePlayと同じ依存を使用し、Unity/FitBrakePlay.cs を同プロジェクト直下の Assets、上記5機のVRMを Assets/FitBrakeTrial、付属JSONを .cache/contact5/FitBrakeResult に置く。-batchmode -force-d3d11 -job-worker-count 2 -executeMethod FitBrakePlay.Begin で実行する。
