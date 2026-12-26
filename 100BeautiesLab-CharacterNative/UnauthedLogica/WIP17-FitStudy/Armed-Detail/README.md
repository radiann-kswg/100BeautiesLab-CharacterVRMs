# 武装姿の取付部　7274全22機と755IU全5機

2026-12-26　[27機を比較する](index.html)　／　[保存後の形状検査](audit.json)

ZIPを展開し、index.htmlを開いて機番を選ぶ。全体・同角度の変更前と追加後・三角形数・Blender原本・検査結果を見比べられる。画像は保存したモデルと同じ3D形状の正投影。材料の色を使ったBlender Workbench表示で、ガラスの透過や発光は実際のシェーダーと異なる。点灯状態の検査には使わない。

この版で私が加えたのは各ファイルの `Service fittings` を含むコレクション。そこを非表示にすると元の形が確認できる。元の体躯、機能の数、モノアイや灯、銘板、装備、色を維持し、点検蓋、関節の受け、脚や履帯の固定部に範囲を絞った。取り付ける側のオブジェクトは新設した `mount` 属性と各機の `fit.json` を参照。形状は監修用で未採用。Claudeの本制作原本は変更していない。

## 制作工程と使ったCodexスキル

| スキル | 今回の使い方 |
|---|---|
| [blender-hard-surface-modeling](https://github.com/ProkStudio/skills/tree/056b13a91db5d0bb6a195f5271360aaf82270fdb/skills/blender/blender-hard-surface-modeling) | 大面を残し、軸座・点検蓋・案内面だけに段差と小さな面取りを集めた。189の第2版は4枚の回転板の側面へ、225は帯が曲がる位置に合わせた。 |
| [blender-materials-and-texturing](https://github.com/ProkStudio/skills/tree/056b13a91db5d0bb6a195f5271360aaf82270fdb/skills/blender/blender-materials-and-texturing) | 追加部品に元の材質を割り当てた。7274は白い面と濃い案内部、755IUは青みのある殻と銀の縁を保った。旧版の材質比較は別フォルダのArmed-7にある。 |
| [blender-impl-mesh](https://github.com/ProkStudio/skills/tree/056b13a91db5d0bb6a195f5271360aaf82270fdb/skills/modeling/blender-impl-mesh) | BMeshで部品を独立作成。三角形化し、頂点と面の整合性を検査。保存後も全追加部品が閉じ、辺の両側の向きが整い、体積と面積が正であることを確認した。 |
| [mechanical-design-review](https://github.com/aa15107688191-collab/codex-mechanical-engineering-skills/tree/df43f1c8f33032bcaa1a7fd6653e199b1c452df4/skills/mechanical-design-review) | 固定側と可動側を分け、取付面と接触先を確認。181・381は固定側のカバーが転輪に重なったため、各輪に個別に留め具を固定した。112では元のボルトと重ならないよう角度を変えた。 |
| [blender-rigging-and-animation](https://github.com/ProkStudio/skills/tree/056b13a91db5d0bb6a195f5271360aaf82270fdb/skills/blender/blender-rigging-and-animation) と [blender-syntax-animation](https://github.com/ProkStudio/skills/tree/056b13a91db5d0bb6a195f5271360aaf82270fdb/skills/modeling/blender-syntax-animation) | 既存の骨に1頂点1骨、重み1で取り付けた。保存後にアクションの曲線の対象とキーを照合し、整数フレームごとに姿勢を評価した。 |
| [blender-lighting-and-rendering](https://github.com/ProkStudio/skills/tree/056b13a91db5d0bb6a195f5271360aaf82270fdb/skills/blender/blender-lighting-and-rendering) | 正投影の向き、画角、光をA・Bで共通化。全体図は各機の外形に合わせて撮り、上下左右の切れを点検した。 |

Codexに追加したスキルのうち、上記の手順をこの制作に適用した。Mechanical-AI-SkillはSolidWorks／STEP用のため、今回のBlenderデータで強度解析やCAD診断を実行していない。外部変換、Tripo生成、外部CADへの送信は行っていない。

## 版と検査範囲

- **第2版の静止ラフ15機**　ClaudeのWIP17-Units10内のroughArmed2/r1〜r3を機番ごとに原点へ移し、追加部品のある版を作成。接触関係をたどって、追加部品が元の取付面につながることを確認。上下端を保ち、コア中心から表面までの最短距離は181 mm以上。各機12万三角形以内。89・189・225は旧検証版と首や腕の構造が違う。旧版の動作データをこのラフに流用しない。
- **骨のある12機**　ClaudeのArmoredと755IU/Armoredにある各機の編集用原本を基準に、別ファイルを作成。05・06・14も、形状検討中のr4とは別の可動版。各機25万三角形以内。元の骨とキーを引き継ぎ、12機合計29動作、4,721機体フレームを評価。追加部品と別の骨の元メッシュの表面交差を検出しなかった。軸で接するように作った同じ骨の部品は対象外。
- **限界**　コマ間の連続判定、実機強度、可動部すべての最小隙間2 mm、追加物同士の全組み合わせ、元からある部品同士の重なり、VRM書き出し後の再現は未確認。LD1は元の単砲・二丁の動作をそのまま検査した。新しい変形順は確定していない。ID1の余裕は144三角形なので、次の追加前に分割数を確認する。
- **ステータス**　この27機分はBlenderで確認する追加案。別途制作したArmed-7のUnity動画・VRMは旧ラフの背面格納検証に限る。最新版のVRMに採用するときは、承認された機体ごとに骨と材質を保って結合し、面数、通り道、銘板、点灯、Unity再生を再検査する。

## 機番ごとの変更

| 機番 | 部位 | 追加した内容 | 追加後の三角形 | 検査 |
|---|---|---|---:|---|
| [00](Fit/00/B.png) | 胸下の点検蓋 | 銘板と通気口の間を空け、脚をつなぐ前板の左右に薄い蓋を追加。 | 68,464 | [静止](Fit/00/fit.json) |
| [05](Fit/05/B.png) | 鳥脚の爪先 | 二股の爪先に独立した踏み板を置き、左右のピンで受ける。 | 239,521 | [動作](Fit/05/motion.json) |
| [06](Fit/06/B.png) | 六輪のハブ | 車軸の周囲を放射状に留め、タイヤと回転する側を分けて見せる。 | 249,839 | [動作](Fit/06/motion.json) |
| [07](Fit/07/B.png) | 直動部の膝 | 吸気口の上に縦リブと点検窓を追加。左右の摺動面を隠さない。 | 42,564 | [静止](Fit/07/fit.json) |
| [11](Fit/11/B.png) | 三脚上の旋回台 | 台座の両側に短い点検蓋。回転する環と静止側の段差を残す。 | 51,772 | [静止](Fit/11/fit.json) |
| [14](Fit/14/B.png) | 踵輪と脛 | 二つの支点に径の違う留め具。踵の走行輪と脚側の軸を別の骨で受ける。 | 234,528 | [動作](Fit/14/motion.json) |
| [20](Fit/20/B.png) | 双胴の足元 | 片足の外側に点検口を二つ。双胴の間をつなぐ部材を増やさない。 | 74,568 | [静止](Fit/20/fit.json) |
| [27](Fit/27/B.png) | 浮上輪の外縁 | 三つの噴口の外周に短い押さえを配置。下の発熱環と床との隙間は維持。 | 63,284 | [静止](Fit/27/fit.json) |
| [30](Fit/30/B.png) | 側面の八輪 | 八輪のリムに止め板を追加。後輪と中央に集まる8本の管は原案のまま。 | 81,836 | [静止](Fit/30/fit.json) |
| [82](Fit/82/B.png) | 伸縮脚の脛当て | 縦の案内面の内側に二本の止めと蓋。胸の二段に合わせた二本溝。 | 36,856 | [静止](Fit/82/fit.json) |
| [89](Fit/89/B.png) | 開いた接点 | 左右の縦レールに各4個の受け。上下を分けた端子で189の遮断板と区別。 | 68,188 | [静止](Fit/89/fit.json) |
| [93](Fit/93/B.png) | 回転部の外枠 | 中央の3門を支える固定枠を補強。左の段差表示を残し、点検窓は右へ寄せた。 | 42,140 | [静止](Fit/93/fit.json) |
| [112](Fit/112/B.png) | 脚の回転支点 | 長い腕を支える四脚の付け根に留め具。元の斜めのボルトを避けて配置。 | 50,488 | [静止](Fit/112/fit.json) |
| [124](Fit/124/B.png) | 踵の外輪 | 刃を前へ寝かせた姿勢に合わせ、踵の外輪に回転方向を示す7枚の押さえ。 | 38,320 | [静止](Fit/124/fit.json) |
| [181](Fit/181/B.png) | 履帯の転輪 | 固定側を避けて、左右各4輪のそれぞれの骨に軸の押さえを配置。 | 234,946 | [動作](Fit/181/motion.json) |
| [182](Fit/182/B.png) | 四脚の膝 | 前後四つの支点に鍵溝つきの軸栓とシールを追加。刃先と肩の銘板を維持。 | 209,001 | [動作](Fit/182/motion.json) |
| [189](Fit/189/B.png) | 四段の遮断板 | 第2版の回転式よろい戸に合わせ、側板で各段の軸を受ける。留め具は固定側に集約。 | 84,572 | [静止](Fit/189/fit.json) |
| [225](Fit/225/B.png) | 帯の案内軸 | 5列の帯が向きを変える場所に段つきの軸端を置き、側板の通気口を残す。 | 47,616 | [静止](Fit/225/fit.json) |
| [273](Fit/273/B.png) | 四脚の双輪 | 各脚外側の車輪に押さえを追加。背の8連と共通バーの輪郭は維持。 | 92,024 | [静止](Fit/273/fit.json) |
| [280](Fit/280/B.png) | 放熱板の付け根 | 3×3の胸枠の左右に、段ごとに三本の小さな放熱フィン。偶奇の表示を隠さない。 | 48,392 | [静止](Fit/280/fit.json) |
| [381](Fit/381/B.png) | 履帯の転輪 | 181とそろえたハブの留め具を左右4輪ずつに固定。表示灯は原形を維持。 | 246,048 | [動作](Fit/381/motion.json) |
| [382](Fit/382/B.png) | 前後の関節 | 膝の回転中心に軸栓を重ね、灯火・刃・側面の取付部を維持。 | 219,968 | [動作](Fit/382/motion.json) |
| [ID1](Fit/ID1/B.png) | ニッキーの転輪 | 四隅の履帯の前後端に防塵蓋とリベット。10基の砲台、ニキシー管、数字の並びは維持。 | 249,856 | [動作](Fit/ID1/motion.json) |
| [LD1](Fit/LD1/B.png) | 左右の脛の格子 | 橙の縦線の両側に格子。既存の左右の脛に固定し、単砲・二丁でも同じ部品が動く。 | 230,144 | [動作](Fit/LD1/motion.json) |
| [LE2](Fit/LE2/B.png) | 防寒カバーと脛 | 脚の軸座にリベットを配し、外殻の空き面に格子、爪先に保護板を追加。 | 230,642 | [動作](Fit/LE2/motion.json) |
| [LR1](Fit/LR1/B.png) | 逆関節の軸端 | 後ろへ張った膝の周囲に留め具。踵の受けと足元の滑り止めで接地を見せる。 | 231,760 | [動作](Fit/LR1/motion.json) |
| [LR3](Fit/LR3/B.png) | 四本の脚の覆い | 前後の軸座と靴先に小さな押さえ。手首の接続口と後部格納室は原形を維持。 | 248,766 | [動作](Fit/LR3/motion.json) |

## 再現

Blender 5.3.1で `--background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 6` を使用。`ROOT` は元のWIP17-Units10、`OUT` は新規の出力ルート。再現時は既存のFitへ書き込まず、独立した場所を使う。各原本のSHA-256は機番ごとのfit.json、保存した版はaudit.jsonに記録した。

1. `-P rough.py -- ROOT/roughArmed2 OUT/Fit render` で静止15機を作る。末尾に機番を指定して絞り込める。
2. `-P mounts.py -- ROOT OUT/Fit render 05 06 14 181 381 182 382 ID1 LD1 LE2 LR1 LR3` で既存の骨付き原本へ取付部を足す。いずれもrenderをproofにすると形状検査だけを行う。
3. `-P test_motion.py -- OUT/Fit 05 06 14 181 381 182 382 ID1 LD1 LE2 LR1 LR3` で保存したモデルを読み戻す。`-P studio.py -- OUT/Fit` で全機の全体図を撮る。
4. `-P audit.py -- ROOT OUT` で元メッシュの頂点・面インデックス、材質名、ウェイトグループ名、骨付き原本のアクションのキーと追加形状を照合する。
