# アリス（7274IS181）脚を横軸で返して畳む比較版（fold v1）

2026-12-24 作成。Claude 側の比較用の案です。試作 1（`../7274IS181-WIP-jointed-v1.blend`）はそのまま残しています。試作13 と Unity 用データには書き出していません。見た目の合否は決めていません。

## 何を比べる版か

試作 1 では、胴・腰・脚の 29 部品がコア姿と立ち姿で同じ向きなので、関節はレールか平行リンクにしかできませんでした。この版は「コア姿での部品の向きを変えれば、回して畳む関節にできるか」を、脚と車輪だけで試したものです。脚以外の部品は試作 1 と同じ動きです。

## 仕組み

- 左右の脚（hip drive と axle を一体の剛体として扱う）を、pelvis B を横に貫く 1 本の軸に通しました。軸の位置は立ち姿の座標で (x, y, z) = (0, 12.9, 237.0) mm、向きは左右（x）です。
- 脚はこの軸まわりに 180° 回り、同時に軸に沿って 53.3mm 内側へ滑ってコアに収まります（スイベルと滑りを 1 本の軸で兼ねる形）。軸から車軸までの腕の長さは 87.1mm です。
- 車輪は車軸の先のハブに付いたままです。車輪自体は向きを変えず、ハブの上で 10.8mm 滑ります。
- 動く時期は、滑りがコマ 2〜8、返しがコマ 4〜22 です（`fold181-win.json`。候補の中から途中のめり込みが少ないものを選びました）。
- 体は車輪の上を回り込む形で前後に最大 82mm、上下に最大 66mm 動きます。車輪の接地位置はなめらかに保っています。
- 部材は、軸（`Rail hip shaft`、半径 6mm）、脚側の受け（`Shoe L/R hip sleeve`）、ハブのピン（`Pin L/R wheel hub`）を追加しました。試作 1 の脚まわりの平行リンク（棒 6 本と部材 16 個）は外しています。

## 検査（保存した .blend を読み直して計算）

| 項目 | 試作13 | 試作 1 | この版 |
| --- | --- | --- | --- |
| 立ち姿（88 コマ目）の元の部品の差 | 基準 | 0.00001mm | 0.00002mm |
| コア姿（1 コマ目）の差 | 基準 | 0.00001mm | 脚 4 部品（左右の hip drive・axle）だけ 180° 返った姿。ほかは 0.00002mm 以内 |
| 車輪と車軸の中心のずれ（最大） | 141.0mm（コマ 13） | 45.5mm（コマ 1） | 0.0mm |
| 脚の回転 | 0° | 0° | 180° |
| 途中のめり込み（1mm 以上、3 コマおき） | 100 組・543 組×コマ・3150mm | 98・540・2877mm | 97・505・2705mm |
| コア姿のめり込み | 0 組 | 0 組 | **33 組・合計 210mm（最大 14.1mm）** |
| 立ち姿のめり込み | 14 組 | 13 組 | 13 組 |
| 最下点（−0.5mm より下のコマ） | 0 | 0 | 0（最小 −0.04mm） |
| コアの半径（部材込み） | 174.7mm | 174.8mm | 174.8mm（幅 344.2mm、直径 350mm 未満） |
| 骨の数・スケールのキー | — | 67・0 | 61・0 |

鏡写しの誤差（コマ f と 206−f）は 0.00012mm、計画と .blend の差は 0.00003mm です。

## 残っている問題（コア姿のめり込み）

脚を 180° 返すと、コア姿で脚がまわりの部品に 2〜14mm 当たります。角度を変えて調べた範囲（`tools/fold_scan.py`）では 180° がいちばん少なく、当たりを 0 にする角度はありませんでした。解消するには、脚の部品（hip drive・axle）か相手側に逃げの切り欠きを入れる必要があります（先行事例の規則案 V-20「通り道の切り欠き」）。

切り欠きは今回入れていません。部品のメッシュが閉じた立体ではなく板の集まり（hip drive は 0.01mm で溶接しても 19 の島、境界の辺 2,110 本）で、ブーリアンの差分をかけると形が壊れるためです（試した結果、hip drive の体積が 619 → 22cm³ になりました）。メッシュの作り直しを伴うので、Codex さんと相談する項目です。

| 部品 | 相手 | 深さ mm |
| --- | --- | --- |
| breast L | L hip drive | 14.1 |
| breast R | R hip drive | 14.1 |
| collar | L hip drive | 11.6 |
| R hip drive | L hip drive | 10.6 |
| L hip drive | pelvis A | 10.1 |
| collar | R hip drive | 9.1 |
| collar | R axle | 9.1 |
| collar | L axle | 9.1 |
| R hip drive | pelvis A | 8.4 |
| helmet A | R hip drive | 7.9 |
| neck | R hip drive | 7.7 |
| neck | L hip drive | 7.7 |
| R wheel | R axle | 7.1 |
| L wheel | L axle | 7.1 |
| core frame B | L hip drive | 6.8 |
| waist | L axle | 6.5 |
| core frame A | R hip drive | 6.5 |
| helmet A | L axle | 6.4 |
| waist | R axle | 5.7 |
| helmet A | R axle | 5.7 |
| helmet A | L hip drive | 5.0 |
| waist lip | L hip drive | 4.8 |
| waist lip | R hip drive | 4.3 |
| L hip drive | pelvis B | 3.5 |
| breast L | L axle | 3.3 |
| R wheel | R hip drive | 2.8 |
| L wheel | L hip drive | 2.8 |
| breast R | R axle | 2.7 |
| waist lip | R axle | 2.1 |
| waist lip | L axle | 2.1 |
| core frame B | L axle | 1.9 |
| core frame A | R axle | 1.9 |
| R hip drive | pelvis B | 1.7 |

左右の hip drive どうしは、試作13 のコア姿とほぼ同じ相対位置（差 0.7mm）で面が接しているため、10.6mm には接触計算のゆれが多く含まれるとみています。

## そのほかの残り

- 部材は自動配置です。`Shoe hip sleeve` は途中で carry channel のレールに最大 15mm 重なります。
- 止め（V-19）、外装（V-22）、肩の部材は未着手です。
- 脚以外の 25 部品は試作 1 と同じく平行移動のままです。
- VRM は書き出していません。

## ファイル

- `7274IS181-WIP-jointed-fold-v1.blend`：この版（土台は試作13 の 181）
- `images/fold-compare-side.png`、`images/fold-compare-rear.png`：試作13・試作 1・この版を同じコマ（1・6・10・14・18・24）で並べた画像
- `verify.json`、`f1-clash-and-wheel.json`、`fold181-win.json`：検査値と選んだ時期
- `tools/fold_scan.py`（角度の走査）、`tools/fold.py`（動きの計算。試作 1 の `build.py` の出力を土台に脚だけ差し替え）、`tools/apply_fold.py`（.blend への書き込み。`FOLD_CUT=1` で切り欠きを試せますが既定では無効）、`tools/verify.py`（`VERIFY_SKIP_F1=<骨>` を足した版）
