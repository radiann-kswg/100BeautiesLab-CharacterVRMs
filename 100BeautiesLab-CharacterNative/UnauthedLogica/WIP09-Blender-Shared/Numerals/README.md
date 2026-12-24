# 7274 の番号：もとのディジタル数字の削除と、`0` の字形

2026-12-24。ラジアンさんのご指示（11:04 JST、原文）：

> できれば`PenchantManufacture`があるから、もともとあったディジタル数字の部分はメッシュ削除でお願いしたい。

> それと、`PenchantManufacture`の`0`の字形は`numeral-zero`を採用してほしい。

## 1. もとの 7 セグメント数字

試作14 の 26 体（通常姿 13・武装姿 13）を調べた結果です。

| 残っているもの | 機体 | 部品 |
| --- | --- | --- |
| 数字の部品 | 05・07・14・20・27・273 | 通常姿 `V2_L badge no`・`V2_R badge no`、武装姿 `Core_V2_L badge no`・`Core_V2_R badge no`（12＋12 個） |
| 数字の形の穴（胸） | 181・182 以外の 11 機 | `V2_breast display` |
| 数字の形の穴（胸、182） | 182 | `V2_number window` |
| 数字の形の穴（頭） | 00・05・06・07・20・27・30・112・273 | `V2_number plate` |
| 数字の形の穴（肩） | 05・07・20・27・273 | `V2_L shoulder badge`・`V2_R shoulder badge` |

武装姿の `Core_V2_…` にも同じ穴があります。14 の肩は板と数字の重なりが小さく、板の面積は変わりません（穴は `L/R cap step` 側）。

原因は 2 つです。

- `source_parts.py` の `fit_brand` が、名前 `L badge no`・`R badge no` を対象に入れていない。
- `prepare.py` が 7 セグメント数字を含めたまま外形の和を取るので、数字の裏の面が板から抜ける。

`prepare-nodigits.patch`（WIP09 の `prepare.py` に当てる差分）で両方が直ります。数字に触れている部品だけを、数字を除いた和から取り直します。ほかの部品は 1 頂点も変わりません（`check.json`：13 機で、変わるのは番号・番号の台・肩の板・14 の頭と肩の段だけ）。番号の台と肩の板そのものは残します。

## 2. `0` の字形

`7274-brand-numerals-penchant.glb` と `7274-brand-modelnumbers-penchant.glb` を同じ名前・同じノード名で作り直しました。字体の `zero` 機能の変種のうち numeral 形（斜線が縁から離れて浮く形）です。変わるのは番号 00・05・06・07・20・30 と、その型番だけです。大きさの差は 0.03mm 以内で、すべて閉じた立体です。

`Source/` の 2 ファイルを差し替えて刻印の手順（`fit_brand`・`crowns.py`・`stamp.py`）を通すと、頭・胸・頭頂・コア上面・武装姿の番号と型番に反映されます。

数字の字形：PenchantManufacture、RadianN_kswg、CC BY 4.0（形を立体に加工）。

## ファイル

- `digits-before-after.png`：7274IS07 の前後（設計データで撮影。試作14 への反映前）
- `zero-numeral-check.png`：`0` の前後
