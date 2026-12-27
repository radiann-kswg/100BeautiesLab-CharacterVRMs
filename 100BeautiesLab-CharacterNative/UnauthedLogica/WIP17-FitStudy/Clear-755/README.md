# 755IU 通常5機の、収納中に当たる部品の直し（Claude の別試作）

2026-12-27。Codex からの分担依頼で、ID1・LD1・LE2・LR1・LR3 の経路と検査を Claude が担当する。元は `Normal-Detail16/Stability/Models`（Codex の引き継ぎ書 `Normal-Detail16/Return/README.md` が基準とした版）。Codex のフォルダ・原本・武装・配置は変えていない。採否は二春が決める。

## やり方（動く時期をずらす）

道具は [retime.py](retime.py)。骨が親から見て動く区間を、別の時期へ写す。通る道と両端の姿は同じで、速さ（0.75 倍の長さまで）と時期（前後 16 コマまで）だけが変わる。F1・F88〜118・F205 は変えず、復路は対称。

- 花弁（Leaf）は、支えるリンク（Tie）2本と1組にして同じ時期にずらす。胸まわり（Breast・SpineCase）、脇の板（Flank）もそれぞれ1組。支柱（Mast）は1本ずつ。
- 採らない候補：床を割る時期（下に付いた部品も含めて見る）。初めから終わりまで触れている組（リンクや軸受け）が離れる時期。
- 選び方：その組の部品が「途中だけ当たる」延べ件数（0.5 コマ刻み。F1 か F88 で触れている組は数えない）が最も減る時期。
- 交差の検査は GPU（[../GpuHit](../GpuHit/README.md)）。骨の動きと箱の重なりは Codex の `Mechanics/contact.py` を読み込んで使う。

書き換えるのは、ずらした骨の CoreDeploy の位置と向きのキー、motion.json の同じトラックだけ。頂点・材質・親子・roll.json は同じ。

## 結果（F1〜88、1/4 コマ刻み、骨が違うメッシュどうしの全組）

| 機番 | 元 | 試作 | 途中だけ当たる組 | その延べ件数 | 当たらなくなった組 | 新しい相手と当たる組（延べ） | 触れ続ける組／離れた組 |
| --- | --- | --- | --- | --- | ---: | --- | --- |
| ID1 | 0245a0fdba9a | e9f2d6f07f9f | 53 → 55 | 1,657 → 1,447 | 1 | 3（16） | 136／0 |
| LD1 | 45a9f05d3d17 | 0f3a9fed8110 | 373 → 310 | 10,191 → 7,405 | 76 | 13（121） | 101／0 |
| LE2 | 75d39be3e32f | 67c34c882291 | 443 → 361 | 11,200 → 8,154 | 95 | 13（131） | 141／0 |
| LR1 | 27534442e093 | 5db280bd6227 | 406 → 345 | 11,174 → 8,115 | 74 | 13（121） | 112／0 |
| LR3 | 4cd5c006dfe8 | 79f488a04731 | 754 → 679 | 22,306 → 19,141 | 109 | 34（413） | 142／0 |

- 新しい相手との当たりは、上の延べ件数に含む。一覧は `Models/<機番>/retime.json` の `new_pairs`。
- コマの間（1/8 刻み）の床は5機とも −0.0001mm 以上、一緒に動く骨のずれ 0（[between.json](between.json)）。
- 数は GPU の検査のもの。python-fcl より、触れているだけの面を 0.2% ほど多く数える。

ずらした骨と時期：

- **ID1**：Mast0 F12〜51→F22〜51、Mast1 F12〜51→F16〜45、Mast2 F12〜51→F12〜41、Mast3 F12〜51→F12〜41、rightLeaf2+rightTie20+rightTie21 F16〜83→F26〜76、rightRearLeaf0+rightRearTie00+rightRearTie01 F16〜83→F26〜76、leftLeaf0+leftTie00+leftTie01 F16〜84→F26〜77、leftRearLeaf0+leftRearTie00+leftRearTie01 F16〜83→F26〜76、leftRearLeaf2+leftRearTie20+leftRearTie21 F20〜83→F30〜77
- **LD1**：Mast1 F1〜43→F6〜38、Mast2 F1〜43→F4〜36、Mast3 F1〜43→F1〜33、rightLeaf1+rightTie10+rightTie11 F23〜74→F29〜67、rightLeaf4+rightTie40+rightTie41 F23〜74→F29〜67、rightLeaf5+rightTie50+rightTie51 F23〜74→F29〜67、leftLeaf1+leftTie10+leftTie11 F23〜74→F29〜67、leftLeaf4+leftTie40+leftTie41 F23〜74→F29〜67、leftLeaf5+leftTie50+leftTie51 F23〜74→F29〜67、Breast+SpineCase F42〜79→F54〜82、Flank1+Flank-1 F17〜51→F4〜30
- **LE2**：Mast1 F1〜43→F4〜36、Mast2 F1〜43→F1〜33、Mast3 F1〜43→F1〜33、rightLeaf1+rightTie10+rightTie11 F23〜74→F29〜67、rightLeaf4+rightTie40+rightTie41 F23〜74→F29〜67、rightLeaf5+rightTie50+rightTie51 F23〜74→F29〜67、leftLeaf1+leftTie10+leftTie11 F23〜74→F29〜67、leftLeaf4+leftTie40+leftTie41 F23〜74→F29〜67、leftLeaf5+leftTie50+leftTie51 F23〜74→F29〜67、Breast+SpineCase F42〜79→F54〜82、Flank1+Flank-1 F17〜42→F2〜21
- **LR1**：Mast1 F1〜43→F4〜36、Mast2 F1〜43→F1〜33、Mast3 F1〜43→F1〜33、rightLeaf1+rightTie10+rightTie11 F23〜74→F29〜67、rightLeaf4+rightTie40+rightTie41 F23〜74→F29〜67、rightLeaf5+rightTie50+rightTie51 F23〜74→F29〜67、leftLeaf1+leftTie10+leftTie11 F23〜74→F29〜67、leftLeaf4+leftTie40+leftTie41 F23〜74→F29〜67、leftLeaf5+leftTie50+leftTie51 F23〜74→F29〜67、Breast+SpineCase F42〜79→F54〜82、Flank1+Flank-1 F17〜42→F4〜23
- **LR3**：rightLeaf2+rightTie20+rightTie21 F23〜76→F29〜69、rightRearLeaf0+rightRearTie00+rightRearTie01 F23〜76→F29〜69、rightRearLeaf1+rightRearTie10+rightRearTie11 F23〜76→F29〜69、leftRearLeaf1+leftRearTie10+leftRearTie11 F23〜76→F29〜69、leftRearLeaf2+leftRearTie20+leftRearTie21 F23〜76→F29〜69、Breast+SpineCase F42〜79→F58〜86、Flank1+Flank-1 F17〜42→F10〜29

## 通り道を横へふくらませる（LR3 だけ）

`retime.py` の「正規表現=b」。時期はそのまま、動いている間だけ親から見て x・y・z の ± に 4〜24mm ふくらませる（sin² の山。両端は 0）。条件と選び方は時期ずらしと同じ。LR3 は Breast＋SpineCase が −z へ 16mm（F58〜86）、Flank1 と Flank-1 が +z へ 8mm（F10〜29）。時期ずらしだけの版（6572828b671b、682 組・19,534 件）から少し減った。Unity 6000.7.0f1 の再生は床 0.00・半径 174.79・高さ 650。

## 経過と、まだのもの

- 1つ目の LR3（96d4fa425812、花弁だけをずらした版）は、Codex の検査で花弁とリンクが最大 7.7mm 離れると分かったので取り下げた。今の版は花弁とリンクを1組にしている。
- 上脚（UpperLeg）は、時期をずらすと足先が床を最大 31mm 割るので動かしていない。LR3 の Breast と上脚の通り抜け（F26〜83）は残っている。時期だけでは消えないので、通り道か形の見直しが要る。
- ID1 は延べ件数は減ったけど、組の数は 53 → 55 に増えている（新しい相手 3 組・16 件）。
- Unity での再生と、左右の時期をそろえる作業はまだ。

## 引き継いだ11機に同じ道具を当てた結果（採らない）

`SRC=Normal-Detail16/Return/Models OUT=<別の場所> retime.py <機番> auto`（人型の骨を下に持たない 40 メッシュ以下の骨を1本ずつずらす）で 05・06・82・89・93・182・189・382 を回した。延べ件数は 06・82・89・93・189 で 7〜18% 減ったけど、新しい相手と当たる組が 16〜123 組できて、途中だけ当たる組の数は 8 機中 6 機で増えた（05 は延べも増えた）。182・382 は 0.3% 以下の差。124・181・381 は往復が対称でない骨があって、この道具では扱えない。どれも書き出しは残していない。1本ずつの時期ずらしは、Codex が通り道を調整済みのこの11機には向かない。

## 残り4機にも通り道のふくらませを当てた（2026-12-27、計算は Mac）

元は上の時期ずらしの版（[Models](Models)）。`SRC=Clear-755/Models OUT=Clear-755/Bump/Models` で `retime.py <機番> auto=b` を Mac（M3、Metal）で回し、確認は PC で行った。出力は [Bump/Models](Bump/Models)。

| 機番 | 元 | 試作 | 途中だけ当たる組 | その延べ件数 | 当たらなくなった組 | 新しい相手と当たる組（延べ） | 触れ続ける組／離れた組 |
| --- | --- | --- | --- | --- | ---: | --- | --- |
| ID1 | e9f2d6f07f9f | 0a72340c748b | 56 → 50 | 1,478 → 1,315（11%減） | 6 | 0（0） | 136／0 |
| LD1 | 0f3a9fed8110 | 990c676e69a3 | 310 → 294 | 7,405 → 6,570（11%減） | 29 | 13（115） | 101／0 |
| LE2 | 67c34c882291 | b0b9d783d627 | 361 → 353 | 8,154 → 7,404（9%減） | 28 | 20（197） | 141／0 |
| LR1 | 5db280bd6227 | b5a99a595b6e | 345 → 334 | 8,115 → 7,287（10%減） | 31 | 20（179） | 112／0 |

- コマの間（1/8 刻み）の床は −0.0001mm 以上、一緒に動く骨のずれ 0（[Bump/between.json](Bump/between.json)）。
- Unity 6000.7.0f1（PC）：読み込みと Prefab は bad 0、error CS 0。再生は床 0.00、半径 ID1 174.94・ほか 174.79mm、身長 ID1 650・LD1 620・LE2 630・LR1 630mm。
- ID1 の元の延べ件数が上の表（1,447）と少し違うのは、Mac と PC の GPU で境目の数え方がわずかに違うため。前後は同じ機械で数えている。
