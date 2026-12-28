# 7274IS30　窓と上レールの通路を広げた比較用モデル

[Unityでの比較](index.html) ・ [VRMと5動作](Models/7274IS30/) ・ [編集用Blender](Blender/7274IS30-GuideBrake.blend) ・ [後退試験](Physics/README.md)

[FitBrake](../FitBrake/README.md) の 0e083bc23129 を出発点に、左右の窓と上レールの4部品を加工した。試作 94533f186cdd は未採用。扉、棒の長さ、受け、骨、材質、再生キーを保持。棒の直径は5.60 mm。閉じた姿の左右それぞれの中心に合わせ、半径3.18 mmの丸みを持つ開口を窓に設けた。上レールは約14.71 mmの横移動から下に曲がる経路を空けた。加工後の面を剛体として動かす。

## 接触と外観

| 対象 | 変更前の検出時点 | 変更後 | 最小間隔 mm | コマ |
|---|---:|---:|---:|---:|
| 左400と窓 | 154 | 0 | 0.3800 | 1 |
| 右400と窓 | 154 | 0 | 0.2495 | 1 |
| 左490と上レールB | 362 | 0 | 0.2988 | 7 |
| 右490と上レールA | 362 | 0 | 0.2495 | 1 |

- [局所](local.json)は往復1,097時点。[距離](gaps.json)は1/32コマ刻み6,529時点。後扉と保護板も最小0.2506 mmを維持。[各コマの間](sweeps.json)は受け側座標で棒の9標本を包む凸包で確認して候補0。連続時間の保証、完全内包と荷重による変形は含まない。
- [全身](After/30.json)は別骨の組を1/4コマ刻みで817時点照合。接合部も含む検出は1,192→1,188組。検出の追加・延長なし。閉じた両端に出ない組は526（transient）。さらにF88・118の通常姿を除いた途中限定は387のまま。今回の4組は閉時にも当たっていた。
- [面積](30-fit.json)は窓が元の99.01%、上レールが98.82〜98.86%。表面を切り抜いた試作で、切断部の側壁と肉厚は未設計。[ServiceStrong](../ServiceStrong/README.md)で指摘された短い上段棒と受けの強度は未解決。元の長い棒だけに替えた[仮検査](longRod.json)では頬・蓋など10組が検出された。Claude側のServiceLite本体の検査は別に行う。
- [RTX 5060 Tiの支持高](30-verify.json)はF1・88・118・205の各12万方向で差0.001 mm超なし。半径174.374 mm。F1・88とも[基本6方向](30-views.json)で外周差0。[61方向](angles.json)では0.5 mm/画素、穴を埋めて比較し、F1の外周差0、F88は仰俯角25°で最大832画素の差が残る。
- Blender 5.3.1で再読込。159骨、370メッシュ、5動作。[21姿勢の外接範囲](Blender/7274IS30-bounds.json)は最大差0.00232 mm未満。

## 再検査

リポジトリ直下からServiceFitと同じ依存環境で、別の作業コピーを使う。作り直すと同名出力が置き換わる。

1. Python 3.12でこのフォルダの relief.py build check full、gaps.py、sweeps.py、angles.py、longRod.py の順に実行する。
2. Blender 5.3.1で blend.py をバックグラウンド実行。引数は -- build 30、次に -- reopen 30。続いてPythonで reopen.py 30 を実行する。
3. 隔離した .cache/contact5/Project にServicePlayと同じ依存を用意する。AssetsにUnity/GuideBrakePlay.cs、Assets/GuideBrakeTrialに30はこの版、11・27・280はServiceFit、273はServiceDriveの各VRM、.cache/contact5/GuideBrakeResultに対応するJSONを置く。Unity 6000.7.0f1で -batchmode -force-d3d11 -job-worker-count 2 -executeMethod GuideBrakePlay.Begin を指定する。近接画像は対象の棒と相手面だけを表示した。前後走行の再生は既存クリップ。後退の新制御は独立したPhysX試験で比較した。
