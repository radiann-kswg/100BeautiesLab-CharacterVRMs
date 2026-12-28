# オクタナ 7274IS30　上段の軸受けと後退制御

2026-12-28　Cradle30 84c2c24f830b。試作用。通常の配置、武装、既存の2版は変更していない。

[Unity比較画面](index.html) ・ [VRMと動作](Models/7274IS30/) ・ [編集用Blender](Blender/7274IS30-Cradle30.blend) ・ [後退制御の比較](Physics/README.md)

## 変更点

[ServiceLite](../ServiceLite/README.md) は棒の掛かりを14 mm保つが、長い棒が頬の周辺を横切る。[SeatBrake](../SeatBrake/README.md) の中間長の棒、右後扉、窓と上レールの可動板を維持した。F1のglTF座標で左右490の扉側補強材をZ負方向に3.35 mm、ServiceLite形状の棒側受けを4.05 mm動かした。取り付け位置だけを変えた剛体で、変形時の伸縮はない。

|実測項目|ServiceLite|SeatBrake|Cradle30|
|---|---:|---:|---:|
|閉時の掛かり mm、左右の小さい方|14.00|10.15|14.00|
|全行程の最短 mm|14.00|10.15|12.34|
|表面が交差した全組|1,202|1,190|1,181|
|途中でのみ検出した組|397|387|380|
|全組の延べ検出数|345,382|345,830|345,748|

[掛かり](engagement.json) は棒を受け側の座標へ戻して軸方向の範囲を比較した値。軸方向の移動量は36.08 mm。両側ともF70で最短になる。実際に圧力が掛かる幅は未確認。

## 干渉と外形

- [全体比較](comparison.json) は各VRMのSHAを照合し、F1〜205の1/4コマ刻み817姿勢を同じメッシュ名で集計。途中限定はF1・88・118・205のいずれにも出ない組。[全検出区間](After/30.json) は番号で対応。全組ではSeatBrakeから9組減り追加0。ServiceLiteからは23組減り、上段の可動板が面一に戻った箇所で2組増加。
- **左右の棒側受けと上レールの交差は残る。** 左はF5.75、右はF6.25で終わっていたものが両側F11.25まで延びた。復路も含め左38、右40標本増。レールを広く削る試行では通常時の輪郭が変わるため見送った。受けを固定する裏面と板の案内を分けて検討する。
- [棒と窓・上レール等の12組](gaps.json) は往復1/32コマ刻み6,529時点。窓と棒の最小距離は左0.250、右0.270 mm、上レールと棒は左0.319、右0.270 mm。[区間検査](sweeps.json) と [受け板の検査](probe.json) を併記。2,161時点の上段棒と4枚の可動板では、着座した合わせ目以外に交差を検出しなかった。連続全時刻、同骨内の包含や全体の干渉解消は未確認。
- [RTX 5060 Tiの投影](angles.json) はFitBrake 0e083bc23129と61方向、0.5 mm/pxで比較。F88の外周差0、内側の隙間を含め最大3画素。F1は真上からのみ外周差36画素。[支持高さ](support-gpu.json) はF1・88・118・205で各12万方向の差0。凸包では隙間の差が見えないので、両検査を分けた。

## 軸受け周辺の強度比較

ServiceStrongの解析環境で左右490の棒と受け2部品を評価。3版ともServiceDriveの仮荷重16.858 Nを棒の両端からX・Yの4通りに与え、軸方向の掛かりの25%と75%の位置で反力を計算した。各移動端216件。[閉時側](stress.json) と [F70側](stress-far.json) の最大値を示す。圧力は押し当たる領域の平均、応力は粗・細・再細分の各条件での評価ピーク。

|移動端|版|最大反力 N|最大面圧 MPa|応力 MPa|
|---|---|---:|---:|---|
|閉時側|ServiceLite|117.93|3.36|分割による変動が大きく判定不可|
|閉時側|SeatBrake|153.03|6.13|65.17 / 76.06 / 47.45|
|閉時側|Cradle30|108.18|3.08|46.04 / 38.23 / 35.63|
|F70側|ServiceLite|143.29|4.08|分割による変動が大きく判定不可|
|F70側|SeatBrake|102.92|2.81|45.38 / 33.55 / 33.42|
|F70側|Cradle30|124.41|3.75|35.92 / 37.69 / 37.55|

両端を通じた最大反力・面圧は下がったが、F70側に限るとSeatBrakeより高い。A6061-T6相当で仮定した目安122.5 MPa以内でも、閉時側の左棒側受けは11.22→14.36 MPaと再細分で10%を超えて変化した。**強度の受入は保留**。側板・締結・実接触・衝撃耐久の判定は含まない。ServiceLiteが別途指摘した側板の荷重伝達も未解決。

## 再生と再現

[Unity 6000.7.0f1](Unity/play.json) のPlay Modeで30と11・273・27・280の実ファイルを照合。RTX 5060 Ti、Direct3D 11、24 fps。各機とも変形205、揺動49、走行398の確認を通過し、復帰差0 mm。30は374メッシュ、163骨。走行は既存クリップの確認で、6 kgの自走制御は [独立試験](Physics/README.md) で評価した。[Blender 5.3.1の再読込](Blender/7274IS30-bounds.json) は5動作の21姿勢で外接範囲の最大差0.00232 mm未満。

再生成は既存成果物を保つため別作業コピーで行う。リポジトリ直下からPython 3.12で実行。数値演算は各1スレッド、検査は優先度を下げて2論理CPU以内。Unityはワーカー2、低優先度。GPUで支持高・投影・走行時の床との差を検査した。

1. SeatBrake、GuideBrake、ServiceFit、ServiceDrive、EdgeDrive、GuardDrive、PadDrive、Contact5、Normal-Detail5、Normal-Surface、Ground-5と既存のFCL等の依存先をPYTHONPATHに追加。cradle.py、audit.py、engagement.py、check.py、angles.py、gaps.py、sweeps.py、probe.pyを順に実行。
2. ServiceStrongの依存環境で strength.py と strength.py --far を別々に実行し、compare.py で照合する。荷重表はServiceStrong/bearings.csvを使用。
3. Blenderのバックグラウンドで blend.py に -- build 30、-- reopen 30 を順に指定し、Pythonで reopen.py 30 を実行する。
4. 従来の隔離Unity .cache/contact5/Project のAssetsに Unity/Cradle30Play.cs、Assets/Cradle30Trialにこの30とServiceLiteの11・280、ServiceDriveの27・273のVRMを置く。対応する動作JSONは .cache/contact5/Cradle30Result に置き、-batchmode -force-d3d11 -job-worker-count 2 -executeMethod Cradle30Play.Begin で起動する。撮影140枚のうち30の全身・局所を収録。
