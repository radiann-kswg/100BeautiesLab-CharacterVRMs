# アリス（7274IS181）関節台帳の試作 1

2026-12-24 作成。Claude 側の比較用の案です。試作13 と Unity 用データには書き出していません。見た目の合否は決めていません。

## ご指示

> 関節のつながりがちょっと不自然かなぁ……もっと変形メカの先行事例を調べて、より変形メカらしい剛体の関節構造と変形機構にしてほしい。
> （ラジアンさん、2026-12-24 09:43 JST）

先行事例の規則案（V-12〜V-22）は `mecha-precedents/2026-12-23_transform-mecha-precedents.md` §8 にあります。

## いまの版（試作13 の 181）を調べた結果

道具 `tools/analyze.py` で、部品ごとに相手の部品に対する動きを分類しました。

1. 胴・腰・脚の 29 部品は、コア姿から立ち姿まで向きが変わらず、平行移動だけで動いています。関節に当たる形も親子関係もありません。
2. 車輪はコア姿で車軸の中心から約 45mm 外れています（立ち姿では同心）。
3. 腕の 4 部品（左右で 8 個）は内部が蝶番でつながっていますが、付け根の肩は胴のどの部品にも 5mm 以内で触れていません。
4. 途中のコマで親から離れる部品が多くあります（下の「途中で親から離れる距離」）。

## この案でしたこと

- 29 部品すべてに親を 1 つ、関節を 1 つ決めました（下の台帳）。根は pelvis A です。部品は親に乗って動き、関節の分だけ相対的に動きます。
- 関節の種類は、レール（直動）、平行リンク（両端ピンの棒 2 本で、向きを保ったまま円弧で運ぶ）、クランク（車輪。棒 1 本とハブの軸）、くさびレール（左右の半身が開く動きに連動して、中央の部品を真ん中に保つ）の 4 つです。
- 腕は蝶番の連鎖をそのまま残し、付け根を胴の半身（core frame A／B）に乗せました。
- リンクの棒 12 本は新しい骨として追加し、ピン・レール・滑り子（シュー）の形を部品に付けました（部材 82 個、`JointMember` の印つき）。
- コア姿（1 コマ目）と立ち姿（88 コマ目）は試作13 と同じです。変わるのは途中の通り道と動く時期だけです。
- 動く時期は、めり込みが減るように候補の中から選び直しました（`plan181-win.json`）。

## 分かった制約（ご判断いただきたい点）

29 部品はコア姿と立ち姿で向きが同じなので、両端の姿を変えない限り「回して畳む」関節にはできず、レールか平行リンクになります。回して畳む変形（板が蝶番で開く、腰が回る、など）にするには、コア姿での部品の収まり方（向き）から設計し直す必要があります。

## 関節台帳

| 部品 | 親 | 関節 | 量 | 動くコマ |
| --- | --- | --- | --- | --- |
| pelvis A | — | 根（接地の規則で上下） | 上へ 89mm | 14〜40 |
| L hip drive | pelvis A | 平行リンク（棒 2 本） | 棒の長さ 54.0mm、回転 77.4° | 2〜18 |
| R hip drive | pelvis A | 平行リンク（棒 2 本） | 棒の長さ 54.0mm、回転 76.9° | 2〜18 |
| L axle | L hip drive | レール（直動） | 移動 31.1mm、レールは L hip drive 側 39mm | 2〜24 |
| R axle | R hip drive | レール（直動） | 移動 31.0mm、レールは R hip drive 側 39mm | 2〜24 |
| L wheel | L axle | クランク（棒 1 本＋軸） | 棒の長さ 31.8mm、回転 91.2°、軸方向の滑り 10.4mm | 2〜24 |
| R wheel | R axle | クランク（棒 1 本＋軸） | 棒の長さ 31.8mm、回転 91.3°、軸方向の滑り 10.3mm | 2〜24 |
| stay arm | pelvis A | 平行リンク（棒 2 本） | 棒の長さ 69.7mm、回転 107.5° | 10〜30 |
| stay cap R | stay arm | レール（直動） | 移動 39.3mm、レールは stay arm 側 47mm | 18〜28 |
| stay cap L | stay arm | レール（直動） | 移動 40.2mm、レールは stay arm 側 48mm | 18〜28 |
| dock port under | pelvis A | レール（直動） | 移動 21.2mm、レールは pelvis A 側 42mm | 2〜24 |
| pelvis plate | pelvis A | レール（直動） | 移動 13.8mm、レールは pelvis plate 側 22mm | 40〜50 |
| pelvis B | pelvis A | レール（直動） | 移動 59.9mm、レールは pelvis A 側 69mm | 14〜40 |
| waist | pelvis B | レール（直動） | 移動 43.8mm、レールは pelvis B 側 52mm | 36〜52 |
| waist lip | waist | レール（直動） | 移動 12.0mm、レールは waist lip 側 20mm | 48〜56 |
| dock port rear | waist | レール（直動） | 移動 36.5mm、レールは waist 側 45mm | 40〜54 |
| core frame B | waist | 平行リンク（棒 2 本） | 棒の長さ 81.6mm、回転 49.2° | 40〜62 |
| core frame A | waist | 平行リンク（棒 2 本） | 棒の長さ 81.6mm、回転 49.1° | 40〜62 |
| breast1 | core frame B | レール（直動） | 移動 16.4mm、レールは core frame B 側 24mm | 44〜58 |
| breast-1 | core frame A | レール（直動） | 移動 16.6mm、レールは core frame A 側 25mm | 44〜58 |
| back plate1 | core frame B | レール（直動） | 移動 36.1mm、レールは core frame B 側 44mm | 44〜58 |
| back plate-1 | core frame A | レール（直動） | 移動 36.5mm、レールは core frame A 側 44mm | 44〜58 |
| collar | core frame B | くさびレール（左右の中央を保つ） | 移動 66.7mm、レールは core frame B 側 75mm | 半身の動きに連動 |
| neck | collar | レール（直動） | 移動 2.4mm、4mm 未満のため部材なし | 62〜66 |
| helmet A | collar | レール（直動） | 移動 11.0mm、レールは helmet A 側 19mm | 70〜78 |
| carry chain | breast1 | くさびレール（左右の中央を保つ） | 移動 40.8mm、レールは breast1 側 49mm | 半身の動きに連動 |
| F0 | carry chain | レール（直動） | 移動 6.8mm、レールは carry chain 側 15mm | 66〜72 |
| Carrier foot | back plate1 | くさびレール（左右の中央を保つ） | 移動 41.2mm、レールは back plate1 側 52mm | 半身の動きに連動 |
| Carrier bridge | Carrier foot | レール（直動） | 移動 40.0mm、レールは Carrier foot 側 50mm | 66〜80 |
| 左腕（4 部品） | core frame B | レール（直動）＋既存の蝶番 3 つ | 移動 31.4mm、部材は未設置 | 40〜60 |
| 右腕（4 部品） | core frame A | レール（直動）＋既存の蝶番 3 つ | 移動 31.3mm、部材は未設置 | 40〜60 |

軸の位置・向き、ピンの位置は `plan181.json` にあります。

## 検査結果（`tools/verify.py`、保存した .blend を読み直して検査）

| 項目 | 試作13 | この案 |
| --- | --- | --- |
| 元の部品の位置（1・88・118・205 コマ目）の差 | — | 最大 0.00001mm |
| 戻り（89〜205 コマ）の鏡写しの誤差 | — | 0.00012mm |
| めり込み 1mm 以上の組（3 コマおき） | 100 組 | 98 組 |
| 同 組×コマ | 543 | 540 |
| 同 深さの合計 | 3150mm | 2877mm |
| 1 コマ目のめり込み | 0 | 0 |
| 88 コマ目のめり込み（もとからある重なり） | 14 組 | 13 組 |
| いちばん低い点（205 コマ） | — | 最小 -0.04mm、−0.5mm より下のコマ 0 |
| コア姿の半径（部材込み） | 174.7mm | 174.8mm |
| 骨の数／スケールのキー | 55／0 | 67／0 |

88 コマ目の組数は、1mm 付近の組が計算のたびに 1 組ほど前後します。

### 途中で親から離れる距離（`tools/gap.py`）

台帳の親子 30 組について、動きの途中で親との隙間がコア姿・立ち姿より 5mm 以上広がる組は、試作13 で 17 組、この案で 2 組です（広がりの合計は 822mm → 42mm）。

| 部品 | 親 | 両端の隙間 mm | 途中の最大（試作13） | 途中の最大（この案） |
| --- | --- | --- | --- | --- |
| dock port under | pelvis A | 9.2 | 154.8 | 9.2 |
| stay cap L | stay arm | 0.0 | 114.1 | 0.0 |
| stay cap R | stay arm | 0.0 | 113.8 | 0.0 |
| pelvis B | pelvis A | 1.1 | 73.0 | 1.1 |
| pelvis plate | pelvis A | 0.0 | 71.3 | 0.0 |
| L wheel | L axle | 0.1 | 57.1 | 0.1 |
| R wheel | R axle | 0.1 | 57.1 | 0.1 |
| waist lip | waist | 0.0 | 45.5 | 0.0 |
| neck | collar | 3.8 | 46.6 | 3.8 |
| Arm181.L.pauldron 0 | core frame B | 42.4 | 62.9 | 62.9 |
| Arm181.R.pauldron 0 | core frame A | 42.4 | 62.9 | 62.9 |
| helmet A | collar | 0.0 | 18.2 | 0.0 |
| waist | pelvis B | 31.6 | 44.3 | 31.6 |
| collar | core frame B | 2.0 | 10.7 | 2.0 |
| R axle | R hip drive | 0.0 | 7.3 | 0.0 |
| L axle | L hip drive | 0.0 | 7.2 | 0.0 |
| stay arm | pelvis A | 29.5 | 35.6 | 30.9 |

残る 2 組は左右の肩です。肩は胴の半身から両端でも 42mm 離れていて、つなぐ部材をまだ置いていません。

## 残り

- ピン・レール・シュー・棒は自動で置いたままです。途中のコマでほかの部品に触れるものがあります（30 コマ中、半分以上で触れる部材は下の表）。通り道の切り欠き（V-20）は作っていません。
- 多くのレールとリンクは胴の内側や部品の陰にあり、外からは見えにくいです。外から見える位置に出すには部品の形の直しが要ります。
- 肩の付け根の部材、両形態の止め（V-19）、関節を覆う外装（V-22）は未着手です。
- VRM への書き出しと Unity での確認はしていません。

| 部材 | ほかの部品に触れるコマ |
| --- | --- |
| Pin core frame B 0a | 30 / 30 |
| Pin core frame A 0a | 30 / 30 |
| Shoe carry chain a | 30 / 30 |
| Shoe carry chain b | 30 / 30 |
| Link core frame B 0 | 30 / 30 |
| Link core frame B 1 | 30 / 30 |
| Link core frame A 0 | 30 / 30 |
| Link core frame A 1 | 30 / 30 |
| Rail carry chain b | 24 / 30 |
| Rail carry chain a | 23 / 30 |
| Shoe F0 | 21 / 30 |
| Rail dock port rear | 20 / 30 |
| Shoe waist lip | 19 / 30 |
| Shoe waist | 18 / 30 |
| Rail back plate-1 | 17 / 30 |
| Rail back plate1 | 16 / 30 |
| Shoe back plate1 | 15 / 30 |

## ファイル

- `7274IS181-WIP-jointed-v1.blend`：この案（土台は `WIP13/series13/7274IS181/7274IS181-WIP.blend`）
- `plan181.json`：台帳と部材の接触、`plan181-win.json`：動く時期
- `verify.json`、`gap.json`：検査結果
- `images/compare-side.png`（右横から。左の車輪を外して撮影）、`images/compare-rear.png`（後ろ斜めから）：上が試作13、下がこの案
- `tools/`：`analyze.py`（動きの分類）、`build.py`＋`members.py`（台帳から動きと部材を作る）、`apply.py`（.blend へ書き込む、bpy）、`verify.py`・`gap.py`（検査）、`shot2.py`（撮影）。`blend-shared` の `sim.py`・`fk.py` を使います。
