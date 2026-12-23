# 7274IS181 板腕の版：変形の順番の付け替え（試作）

`../7274IS181-WIP.blend`（共有版の板腕の案、sha256 `b071554e…bf78`）をもとに、**部品が動く時期だけ**を付け替えた版です。形・ボーン・静止姿勢（1・88・205 コマ）は変えていません。

- `7274IS181-WIP-retimed.blend` … 付け替え後。アクションは `CoreDeploy`、1〜205 コマ、24fps のまま。
- `retime-windows.json` … 骨ごとの新しい時期（開始コマ, 終了コマ）。1→88 の値で、205→117 は鏡写し。
- `retime_apply.py` … 付け替えの手順。`python retime_apply.py <元.blend> retime-windows.json <出力.blend>`
- `clash_check.py` … 検査。`python clash_check.py <blend> <出力.json> 3 1.0`（3 コマおき、めり込み 1mm 以上）
- `clash-before.json`／`clash-after.json` … 検査結果。
- `retime-before-after.png` … 1・16・28・40・52・64・76・88 コマの比較（上が元、下が付け替え後）。

## やったこと

平行移動だけで動く骨 31 本について、焼き込み済みの経路の形はそのままに、動き始めと動き終わりのコマを付け替えました。回転つきの骨（`Arm181.*`、帯の Pivot）は元のままです。左右の対（胸、背板、車軸、hip drive、stay、bit lamp、core frame）は同じ時期にそろえています。

| 骨 | 部品 | 時期（開始, 終了） |
| --- | --- | --- |
| Guide010 | collar | 2, 10 |
| Guide026 | dock port | 2, 10 |
| Guide015・018 | R/L bit lamp | 2, 12 |
| Guide001 | helmet | 22, 30 |
| Guide007・009 | back plate ∓1 | 22, 30 |
| Guide017・020 | R/L hip drive | 22, 30 |
| Guide021 | pelvis A | 23, 31 |
| Guide000 | neck | 24, 32 |
| Guide016・019 | R/L axle | 26, 34 |
| hips | 全体の上下 | 26, 72 |
| Guide028 | stay arm | 29, 37 |
| Guide023 | pelvis plate | 32, 42 |
| Guide022 | pelvis B | 36, 44 |
| Guide024・025 | stay | 42, 52 |
| Guide012 | waist lip | 47, 55 |
| Guide014 | carry chain | 50, 62 |
| Guide006・008 | breast ∓1 | 52, 60 |
| Guide004・005 | core frame A/B | 53, 61 |
| Guide013 | V2_F0 | 53, 61 |
| Guide027 | dock port | 55, 65 |
| Guide002 | eye | 62, 86 |
| Guide003 | no 181 | 62, 86 |
| Guide011 | waist | 76, 84 |
| Carrier0 | Carrier rail/sleeve | 77, 85 |

## 検査（FCL、別ボーン間のめり込み 1mm 以上、3 コマおき）

| | 元 | 付け替え後 |
| --- | --- | --- |
| 重なる組（1〜205 コマの延べ） | 228 | 116 |
| 組×コマ | 2036 | 479 |
| めり込みの深さの合計 | 21800mm | 4842mm |
| 1 コマ目 | 0 | 0 |
| 88 コマ目 | 14 | 14 |
| 205 コマ目 | 0 | 0 |

## 残っていること

- 88 コマ目（通常姿）の 14 組は静止姿勢の重なりなので、時期の付け替えでは消えません（`Carrier01 sleeve/rail`×`back plate1`、`pelvis B`×`waist`、`core frame`×`waist` など）。形か最終位置の手直しが要ります。
- 途中では 25 コマ前後（頭・背板・hip drive・骨盤 A が同時に動く区間、43 組）と 52〜58 コマ（胸と腰）にまだ重なりがあります。深いのは `back plate-1`×`back plate1`（50mm）、`hip drive`×`core frame`・`pelvis A`（37〜43mm）、`breast1`×`helmet A`（37mm）、`breast1`×`waist`（43mm）、`breast-1`×`breast1`（37mm）。経路どうしが交わっているので、時期の付け替えだけでは消せません。経路か形の手直しが要ります。
- 探索は 2 回行いました（1 回目：粗い刻み、2 回目：深さを重く見て細かい刻み）。これ以上は時期だけでは大きく減りません。
- VRM への書き出しと Unity／Pages での再生は未確認です。

## 接地の修正（3 回目の更新）

1・2 回目の付け替えでは、車輪の骨（2〜12 コマ）が腰（26〜72 コマ）より先に動くため、12〜72 コマと鏡写しの区間で車輪が地面（z=0）より下へ沈んでいました（最大 161.3mm、205 コマ中 128 コマ）。元の `../7274IS181-WIP.blend` は沈みません。付け替えで入れてしまった不具合です。

`ground_follow.py` で、いちばん低い頂点が z=0 を下回らないよう、ルートの骨 `hips` の位置をコマごとに持ち上げました。全部の部品が同じ量だけ上下するので、部品どうしの位置関係は変わりません（1・12・26・40・60・72・88・117・150・194・205 コマ目で全頂点の差が一様なことを確認）。

- 直した後のいちばん低い頂点：-0.00〜0.34mm（1〜205 コマ）
- 重なる組は 116 組で同じ組のままです。組×コマと深さの合計は 492→479、4914→4842mm と少し変わりますが、位置関係は同じなので、深さの見積もりの揺れです。
- 骨ごとの時期（上の表）は変えていません。

```
python ground_follow.py <入力.blend> <出力.blend>          # 修正して保存
python ground_follow.py <入力.blend> x --check             # 沈み込みの量だけ調べる
```
