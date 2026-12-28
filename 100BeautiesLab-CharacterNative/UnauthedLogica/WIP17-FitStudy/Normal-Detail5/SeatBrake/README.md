# オクタナ 7274IS30　収納時に逃げる窓と上レール

[比較画面](index.html) ・ [VRMと動作](Models/7274IS30/) ・ [編集用Blender](Blender/7274IS30-SeatBrake.blend) ・ [後退試験](Physics/README.md)

2026-12-28　SeatBrake f076b81f8174。設計比較用。通常配置と武装は変更していない。

## 形状と動作

[FitBrake](../FitBrake/README.md) の0e083bc23129を基準に、上段の左右の棒を2.25 mm延長。右後扉にはClaudeのServiceLite 654c60a6e827の同じ部品を使用した。長い棒をそのまま移した場合の頬への接触を避け、中間の長さにした。上段の扉側の補強材は内側の重なる縁の半径だけを7%拡大。軸を案内する元の受けの内径は維持した。軸方向に投影した最小の掛かりは左10.153、右10.157 mm。前版より各2.25 mm長い。実際に力が分布する長さは未測定。

[GuideBrake](../GuideBrake/README.md) で切り取った面に相当する部分を今回の経路に合わせて取り分け、左右上下の4枚を元部品の子として剛体移動させた。展開時は窓がF6〜13、上レールはF8〜25に段階的に面一に戻る。収納は逆順。元の5動作のキーと材質は維持し、滑板用に4本の移動チャンネルを追加。374メッシュ、163骨。切断面の側壁、滑板の実厚、駆動と固定は未設計。

- [輪郭](angles.json)　RTX 5060 Tiで1画素0.5 mm、F1とF88を各61方向から実三角面で比較。F88は基準との差が全方向で0画素。以前の最大832画素は正面上25°と背面下25°。F1は内部を含め最大1画素、穴を埋めた外周は0。[支持高](check.json)も4姿勢各12万方向で差0 mm。収納半径174.374 mm。
- [面間距離](gaps.json)　1/32コマ刻み6,529時点。棒と窓の最小は左0.250、右0.270 mm。棒と上レールは左0.319、右0.270 mm。後扉と保護板は最小0.251 mm。[棒の掃引検査](sweeps.json)で追加の交差候補なし。
- [局所](probe.json)　2,161時点で延長した棒と滑板を他面と照合。滑板が面一のときの元部品との境界以外は検出0。[全身](After/30.json)は817時点で1,190組。GuideBrakeの1,188組に上段の継ぎ目2組が加わり、[左右各625時点](seams.json)で同位置の縁を検出した。通常と収納の両端にもない途中限定は387組で変わらない。内包と連続時間の無干渉は保証しない。

## 上段の荷重比較

[ServiceStrong](../ServiceStrong/README.md) と同じB荷重4通り。左右各3部品、3分割条件の[計72件](stress.json)。表は各荷重中の最大ミーゼス応力、単位MPa。最細は細分割の四面体体積上限を70%にした。

| 部品 | 粗 | 細 | 最細 |
|---|---:|---:|---:|
| 左の扉側補強材 |14.29|12.56|14.24|
| 右の扉側補強材 |13.12|12.72|28.29|
| 左の棒 |38.79|39.94|39.67|
| 右の棒 |64.86|43.70|44.32|
| 左の棒側受け |52.51|24.27|19.94|
| 右の棒側受け |54.54|75.70|47.23|

A6061-T6相当の仮定で応力の目安122.5 MPa以内。従来の右扉側の懸念は緩和したが、分割条件による差が10%を超える部品が残り、**強度の受入条件は未達**。次は受け端の丸み、接触荷重の分布と締結をモデル化し、収束を確認する。全身強度や実機の耐久性は判断できない。

## 読み戻しと再現

- [Blender 5.3.1](Blender/7274IS30-bounds.json) で5動作の21姿勢を再読込。外接範囲の最大差0.00232 mm未満。
- [Unity 6000.7.0f1 Play Mode](Unity/play.json) で30と対照4機のSHAを照合。全機とも変形205、揺動49、走行398の検査を通過。30の復帰ずれ0 mm。走行再生は既存の前後クリップ。独立した後退制御の実験はPhysicsを参照。
- 再作成は別作業コピーのリポジトリ直下から。Python 3.12でServiceFit・GuideBrakeと同じ依存を用意し、build30.py にServiceLiteの30のVRMパスを渡す。audit.py、gaps.py、sweeps.py、probe.py、angles.py、check.pyを順次実行。strength.pyはServiceStrongの解析環境で実行。Blenderのバックグラウンドでblend.pyに -- build 30 と -- reopen 30 を順に指定し、Pythonでreopen.py 30を実行。
- 隔離Unityの .cache/contact5/Project 内のAssetsにUnity/SeatBrakePlay.cs、Assets/SeatBrakeTrialにこの30、11・27・280はServiceFit、273はServiceDriveのVRMを置く。.cache/contact5/SeatBrakeResultに対応するJSONを置き、-batchmode -force-d3d11 -job-worker-count 2 -executeMethod SeatBrakePlay.Begin で起動する。撮影140枚から30の全身と局所を収録。

## CPU負荷の抑制

check.py の標準はOpenGL 4.3。Windowsではこの検査だけを通常未満の優先度、最大2論理CPU、数値演算は1スレッドに制限する。[RTX 5060 Tiの再検算](support-gpu.json) はF1・88・118・205の各12万方向で基準との支持高差が0。別に保存した倍精度の check.json と同じ結果になった。初回に基準を作る場合だけ check.py --cpu で保存する。UnityのPlay Mode、強度解析、GPUの読み戻しを同時に開始せず、順番に実行する。
