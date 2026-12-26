# 755IU.ID1（141）　武装姿の足回り

[四脚案との対比](ID1-color.png) ／ [黒い輪郭](ID1-mask.png) ／ [張り出しと接地長](ID1-side.png) ／ [点灯と起立](ID1-stations.png) ／ [ソケットの寄り](ID1-input.png)

作者選定の B 甲板に、左右各1条の連続した履帯を載せた下段を採用。通常姿は四脚、高さ650 mmを維持。図は走行を付ける前の静止検討用。[試作VRMと走行の検証](../Selected/755IU-ID1/) は別に収録した。

- 武装時の全高は1,510 mm。全長3,124 mmに対し履帯外形は約2,729 mm。前の張り出し253 mm、後ろ142 mm。前の二つの稜線と、背面扉のある高い後肩は残す。
- 片側に転輪7個、上側の案内輪3個、前後の大径輪と72枚の踏板。固定した前後の受けで車体を支える。[ASV VT-100](https://www.asvi.com/compact-track-loaders/vt-100/) の履帯・車軸の配置と [Bobcat の足回り](https://www.bobcat.com/eu/en/special-product-features/5-link-torsion-suspension) を参考に、転輪と固定側が見分けられるようにした。寸法、形状、配色は本機のもの。画像・意匠の転用はしていない。
- 左右前後の支持座は内側で車体に35 mm差し込み、外側の上端を382 mmまで下げた。上側の帯の下面388 mmまで6 mm。固定軸の橙4点は金具の色。各位置への桁の割当は設けず、数字に従う発光は中央の管の合わせ目だけに残す。
- 上から35°で8・4・2・1の4か所を拡大。F120の0、F144の5、F72の9、F192の2を比較する。起立台は横15°・上20°で観察。F8で3が光り、F19で3の台が最大角74°に達する先行点灯を保った。

リポジトリ直下から Python 3.12、NumPy、SciPy、ModernGL、Pillow で `preview.py`、`seat.py`、`shots.py` の順に実行。[位置の照合](seat.json) は静止形状、[可動域](check.json) は甲板とハッチの検査。走行の接地と踏板間の確認は [drive-proof.json](../Selected/755IU-ID1/drive-proof.json) を参照。
