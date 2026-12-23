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
| hips | 全体の上下 | 26, 72 |
| Guide010 | collar | 2, 12 |
| Guide015・018 | R/L bit lamp | 2, 12 |
| Guide026 | dock port | 2, 12 |
| Guide000 | neck | 12, 22 |
| Guide016・019 | R/L axle | 14, 26 |
| Guide001 | helmet | 22, 32 |
| Guide007・009 | back plate ∓1 | 22, 32 |
| Guide017・020 | R/L hip drive | 22, 32 |
| Guide021 | pelvis A | 26, 38 |
| Guide028 | stay arm | 26, 38 |
| Guide023 | pelvis plate | 32, 42 |
| Guide022 | pelvis B | 42, 52 |
| Guide024・025 | stay | 42, 52 |
| Guide004・005 | core frame A/B | 50, 62 |
| Guide012 | waist lip | 50, 62 |
| Guide013 | V2_F0 | 50, 62 |
| Guide014 | carry chain | 50, 62 |
| Guide006・008 | breast ∓1 | 52, 62 |
| Guide027 | dock port | 52, 62 |
| Guide002 | eye | 62, 86 |
| Guide003 | no 181 | 62, 86 |
| Guide011 | waist | 70, 86 |
| Carrier0 | Carrier rail/sleeve | 74, 86 |

## 検査（FCL、別ボーン間のめり込み 1mm 以上、3 コマおき）

| | 元 | 付け替え後 |
| --- | --- | --- |
| 重なる組（1〜205 コマの延べ） | 228 | 148 |
| 組×コマ | 2036 | 646 |
| 1 コマ目 | 0 | 0 |
| 88 コマ目 | 14 | 14 |
| 205 コマ目 | 0 | 0 |

## 残っていること

- 88 コマ目（通常姿）の 14 組は静止姿勢の重なりなので、時期の付け替えでは消えません（`Carrier01 sleeve/rail`×`back plate1`、`pelvis B`×`waist`、`core frame`×`waist` など）。形か最終位置の手直しが要ります。
- 途中では 25〜31 コマ（頭・胸・背板・骨盤が同時に動く区間）と 52〜58 コマ（胸と腰）にまだ重なりがあります。
- VRM への書き出しと Unity／Pages での再生は未確認です。
