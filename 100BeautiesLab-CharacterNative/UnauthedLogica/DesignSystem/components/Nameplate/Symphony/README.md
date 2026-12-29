# シンフォニー.X と シンフォニー.XVI

どちらも作者支給。原画の「Symphony」の字形はパスとして収録した。黒一色、抜きは透明。下部の曲線と右下の数字を組にして使う。

| 名称 | 支給原画 | 原画に沿ったSVG | 烙印用SVG | 固定サイズのPNG |
| --- | --- | --- | --- | --- |
| シンフォニー.X | [PNG](Symphony-X-source.png) | [原版](Symphony-X.svg) | [単独の印](Symphony-X-stamp.svg) | [64](Symphony-X-64.png) / [96](Symphony-X-96.png) / [128](Symphony-X-128.png) / [192](Symphony-X-192.png) / [256](Symphony-X-256.png) / [512](Symphony-X-512.png) |
| シンフォニー.XVI | [PNG](Symphony-XVI-source.png) | [原版](Symphony-XVI.svg) | [72TS武装外装](Symphony-XVI-stamp.svg) | [64](Symphony-XVI-64.png) / [96](Symphony-XVI-96.png) / [128](Symphony-XVI-128.png) / [192](Symphony-XVI-192.png) / [256](Symphony-XVI-256.png) / [512](Symphony-XVI-512.png) |

烙印用は文字の間隔と星の周りの抜きを広げた。正面の表示幅が小さくなるなら、文字を確認できるよう128px以上を目安にする。64pxの固定表示は字形と隙間を格子に合わせた専用版（[X](Symphony-X-64.svg)・[XVI](Symphony-XVI-64.svg)）を使う。通常のSVGと比べると細部が省略されている。

[検査記録](check.json)の masterIoU は原画と原版SVGを同じ512角の座標で二値化し、黒の共通面積を和集合の面積で割った値。1ビットPNGは幅64〜512pxの各出力で、黒の4近傍連結成分20個と、外部とつながらない抜き2個（8近傍の p・o の穴）を確認した。各機体の照明や斜視での読みやすさは別途確認する。

[彫り込み用GLB・平面の三角形・検証シーン](../../../../Symphony/Stamp/README.md)
