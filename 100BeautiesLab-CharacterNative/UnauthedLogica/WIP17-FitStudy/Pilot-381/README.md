# WIP17　通常姿の先行試作 7274IS381

[VRMの読み戻し撮影](7274IS381/381-preview.png) ／ [VRM](7274IS381/7274IS381-WIP.vrm) ／ [再生用JSON](7274IS381/7274IS381-motion.json) ／ [Blender原本](7274IS381/7274IS381-jointed.blend) ／ [実測](7274IS381/check.json)

2026-12-25 15:29 JST。体躯・寸法と変形順を流用できる381から試した。DBの非武装全高580 mm、本体18 kgを参照。質量シミュレーションは行っていない。

- 母体はWIP16の通常181。板腕、左右の大輪、コアの分割、8コマの床補正を維持。動作互換のため骨名の Arm181 を残した。前面と頭頂は381、肩は AM-LG 7274IS381 に変更。頭頂の通常機のLTIマークを維持。
- 選択線3本は額の面に沿って分割した。同じ頭の骨に固定。背面の /G と /P の受け口は左右の背板の骨に固定し、レールの外側に置いた。端子の中心を青緑と橙にするのはこの試作での区別。実際に接続する機構や合体機能は設けていない。
- VRMを直接読み、205コマで母体との骨変換差が0、1/4コマ刻みの817姿勢で収納時半径174.521 mm未満、往復の最大頂点差0.000106 mm未満。追加端子8部品と既存の異なる骨の部品の間に三角形交差を検出しなかった。背板との取付面は接触する。既存部品相互、完全包含、検査コマ間の連続衝突は今回の判定対象外。
- RTX 5060 Ti / OptiXでVRMからF88の前後とF1の上面を撮影。[Unityでの往復再生](../Play-381-382/README.md) も確認した。再生にはWIP16と同じ AutomatonDeployment と同梱のJSONを使う。24 fps、F1収納、F88〜118展開保持、F205収納復帰。
- 書体は WIP10/Source の 7274-brand-numerals-penchant.glb と 7274-brand-modelnumbers-penchant.glb の30・181から3と81を組み直した。数字の作者 RadianN_kswg、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。ロゴは同ディレクトリの支給データ。図案を新規に作っていない。

## 再現

新しい空の出力先で実行する。Python 3.12 と Shapely 2.1・SciPy・NumPy、Blender 5.3.1 とVRM拡張を使用した。

1. Pythonで surfaces.py に出力用の .npz ファイル名を渡す。
2. Blenderで prototype.py に .npz と出力フォルダを渡す。Blenderはバックグラウンド、工場設定、オフライン、自動実行を無効にする。
3. 同様に WIP09-Blender-Shared/JointLedger/series/tools/export.py に出力フォルダ、WIP17-pilot、381を渡す。続けてPythonで WIP13/rigid.py に出力フォルダと7274IS381を渡し1回実行。
4. Blenderで check.py と preview.py にそれぞれ出力先の 7274IS381 ディレクトリを渡す。中間の motion.glb は配布対象外。
