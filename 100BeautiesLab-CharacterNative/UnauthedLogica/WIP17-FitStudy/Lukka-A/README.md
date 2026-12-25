# 7274IS182・382 通常姿 A案　WIP17

武装用に採寸する場合は Models 内の同じ番号の `-jointed.blend` を F1 にして使用する。原寸、中心は Blender で (0, 0, 174.7 mm)。球面カバーなし。胴の左右に8灯ずつを移し、ケース、ソケット、信号灯、銘板を片側1本のスライドに固定した。頬のヒンジは F7〜26 で奥へ畳む。四脚の構成を維持。腕の外装、腕のガイド類を外し、VRM用の人体骨格は残した。合体用の四肢は武装姿側で扱う。

## 再生

同じ機番の `-WIP.vrm` と `-motion.json` を組にする。UniVRM で読み込み、ルートにプロジェクトの AutomatonDeployment を付け、対応する JSON を Bind して autoCycle を有効にする。通常の VRM ビューアでは自動で変形しない。24 fps、F1 収納、F88〜118 展開、F205 収納。Unity/182-382-cycle.mp4 は Play Mode で同じ周期の端点を重複させず撮影した。

## 検証

- Unity 6000.7.0f1、Direct3D 11、GeForce RTX 5060 Ti。2機とも205フレーム、人体アバター有効、展開高520 mm、収納半径174.976 mm以下、往復ずれ0 mm。Unity/play.json を参照。
- 書き出した VRM を Normal-7/read.py で読み戻し、check_cuda.py で各817時点を計測。182 は足元の沈みを抑えるため382と同じ床補正を加えた。浮動小数点誤差を含む床の最小値は約 −0.000064 mm。各機の元の16灯と材質名が一致することを別に確認した。Validation/sweep.json と signals.json を参照。
- side_clearance.py は Flank で始まるすべての部品を、別の骨で動く部品と三角形で照合。F1〜88、0.25フレーム刻みで各0組。旧躯体同士、同じ骨の固定部品、面が横切らない完全な内包、サンプル間の接触はこの数に含まれない。武装格納と合体は別工程。
- 製作は Blender 5.3.1 で build.py に新しい出力先、下記書体ファイル、182 382 を渡す。182 は JointLedger/series/182、382 は Pilot-382 の編集用原本を参照。JointLedger/series/tools/export.py に出力先 WIP17-A 182 382 を渡し、WIP13/rigid.py をその出力先で一度実行。LukkaPlay.cs はテスト専用の Unity プロジェクトの Assets に配置し、Assets/Units にモデルと JSON を揃え LukkaPlay.Begin を実行する。
- 既存の頭頂の LTI 意匠を保持。LTI © 2026 RadianN_kswg [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。側面の番号と型番は PenchantManufacture-zero-numeral.otf © RadianN_kswg [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) を立体化。
