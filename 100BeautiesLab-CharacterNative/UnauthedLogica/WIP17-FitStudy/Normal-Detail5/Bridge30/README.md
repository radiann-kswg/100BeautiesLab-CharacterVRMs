# オクタナ 30 ｜ Bridge30

通常機の比較試作。配置と走行の標準設定は維持した。[Unity比較画面](index.html)・[VRM](Models/7274IS30/7274IS30-WIP.vrm)・[Blender編集版](Blender/7274IS30-Bridge30.blend)・[後退試験](Physics/README.md)

## 受けと蓋

[Cradle30](../Cradle30/) の中間長の棒（閉時先端 Z −83.35 mm）、外観を戻す独立した剛体板4枚、5本の動作を継承。Claudeの SeatStrong（ec28ee03、VRM 744fe74e1244）から蓋4枚と側板2枚の頂点、法線、三角形を復元し、骨と材質を照合した。厚さ2.6 mmの蓋から側板へ荷重を渡す想定。蓋と側板の形状一致から締結部の強度までは判断できない。

左右の棒側の受け（214、216）を閉時 +Z に0.60 mm延長した。1.20、1.70 mmの案は頬に当たり、側面を広げる案は輪と脛に当たった。穴の長さは14.60 mm。閉時の掛かりは左右14.203、14.207 mm。全動作の最小は両側ともF70で12.342から12.942 mmに増えた。目安14 mmに約1.06 mm足りない。[掛かり測定](engagement.json)

## 表面交差

[比較結果](comparison.json) は部品名の対と同時刻で集計。F1〜205を1/4コマで817時点。途中のみはF1・88・118・205のどれにも出ない組。固定した接合部や座に重なる面も含み、干渉の危険度を直接表す数値ではない。

|入力|全組|途中のみ|組ごとの延べ検出数|
|---|---:|---:|---:|
|SeatStrong|1,190|385|345,270|
|Cradle30|1,181|380|345,748|
|Bridge30|1,173|372|345,700|

- Cradle30比で蓋と肩リンクの8組が消え、新しい組と追加検出時点はゼロ。SeatStrong比では19組が消え、可動板とレールの継ぎ目に2組が増えた。合計では430組時点多い。
- 左右の棒側受けと上レールはF1〜11.25と194.75〜205、扉側受けと上レールはF1〜12と194〜205に検出。受けの保持範囲に必要な接合と動く面の食い込みは未分離。次は反力のかかる面を残し、上レール側の通過部を断面で検討する。
- [重点20組](gaps.json) は1/32コマで6,529時点。最小距離は棒と窓0.250 mm、棒とレール約0.270 mm、棒と蓋2.318 mm、受けと頬は左右0.345、0.409 mm。[可動板](probe.json)・[掃引検査](sweeps.json)・[全身](After/30.json) を併読する。離散測定のため連続時刻や完全内包の保証はない。

## 強度の比較範囲

[集計](evaluation.json)・[一端](stress.json)・[他端](stress-far.json)。ServiceStrongと同じ線形四面体近似で E 68,900 MPa、ν 0.33、棒の端部に約16.86 N。実際の掛かりの25%と75%に支持位置を置き、移動両端の各72条件で棒と両受けを別に比較した。単位はN、MPa。

|条件|最大反力 Cradle→Bridge|接触面平均の最大 Cradle→Bridge|Bridgeのピーク応力 粗・細・再細分|
|---|---:|---:|---:|
|一端|108.18 → 106.99|3.08 → 3.02|46.78・38.52・35.64|
|他端|124.41 → 118.25|3.75 → 3.68|35.48・37.41・37.15|

最も変化した部位の細分化前後の差は39.6%と40.9%。一端の右扉側受けでは再細分のピークがCradle30比29.3%増えた。細分化差10%以内と悪化5%以内の比較目安を満たさず、強度合格は保留。材料の仮許容値122.5 MPaを下回っていても、締結・衝撃・疲労・一体での荷重経路は別途検証が必要。

## 外観・動作

[投影](angles.json) はFitBrake 0e083bc23129と比較。F88は61方向、0.5 mm/pxで穴を埋めた外周差0、内部を含む差は最大48画素。F1は真上の外周差最大36画素。[支持高](support-gpu.json) は同基準のF1・88・118・205で各12万方向、差0。閉時半径174.374 mm。

Unity 6000.7.0f1、D3D11、RTX 5060 Ti、24 fps。[Play Mode記録](Unity/play.json) で11・27・30・273・280が各205・49・398キーを通過。30は374メッシュ、163骨、295,821頂点。通常高さ760 mm、復帰差0、GPUとCPUの差は0.00010 mm以内。保存済みの動作の再生と、物理制御を変更した[後退1,116走](Physics/README.md) は別試験。試験用の制御はVRMに埋め込んでいない。

## 再検査の手順

1. Python 3.12、BLASとOpenMP各1スレッド。SEATSTRONGを上記版のSeatStrongフォルダに設定する。PYTHONPATHは同系列のSeatBrake、GuideBrake、ServiceFit、ServiceDrive、EdgeDrive、GuardDrive、PadDrive、Contact5、Normal-Detail5、Ground-5、Normal-Surfaceの各ツールを参照。出力先を複製してからリポジトリ直下で実行する。
2. bridge.pyでVRMと付属JSONを出力。angles.py、engagement.py、audit.py、compare.py、check.py、gaps.py、probe.py、sweeps.pyで照合。ServiceStrongの解析環境でstrength.pyを引数なしと --far の2回実行する。
3. Blender 5.3.1の引数は -t 2 --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P blend.py -- build 30。続けて末尾を -- reopen 30 に変更。Pythonでreopen.py 30とevaluate.pyを実行。保存後の[21件の境界差](Blender/7274IS30-bounds.json)の最大は0.00232 mm。
4. 既存のUniVRMと再生コンポーネントを備えた隔離UnityにUnity/Bridge30Play.csを配置。Assets/Bridge30Trialに30は本版、11と280はServiceLite、27と273はServiceDriveのVRMを置き、プロジェクトの隣のBridge30Resultに各ファイルのmotion・balance・rideを含む付属JSONを置く。-batchmode -force-d3d11 -job-worker-count 2 -executeMethod Bridge30Play.Begin で実行。専用の作業領域で低優先度、2論理CPUに制限した。
