# ティーポットベリー・コンピューティング

[原画](TeapotBerry-Computing-source.png)は作者支給。72IUSの通常姿とコアモードに使う。武装外装には[シンフォニー.X](../Symphony/Symphony-X-stamp.svg)を使う。

![左が原画に沿う版、右が烙印版。下段は固定サイズのPNG](TeapotBerry-Comparison.png)

- [烙印用SVG](TeapotBerry-Computing-stamp.svg) と [透過PNG](TeapotBerry-Computing-stamp.png) は黒一色。絵柄が外から正立して見える向きで、縦横比を保ち、黒い部分だけを彫る。藍の天板には白磁色を入れる。
- [原画準拠SVG](TeapotBerry-Computing.svg) は512角の座標と余白を維持。原画と同じ大きさでアルファ128以上を黒として比べたとき、黒の共通面積を和集合の面積で割った値は99.64%。
- 烙印版は星の先と隣の輪郭の間に余裕を取り、右の細い曲線のくびれと左右下端を調整した。両SVGとも8本の閉じたベジェパス。埋め込み画像・フォントは不要。
- [天板の試し彫りと型](../../../../72IUSAutomatons/Stamp/README.md) は8214・8216・6264・62256の機番の下に配置した例。

## 固定幅の1ビット透過PNG

[48](TeapotBerry-Computing-48.png) ／ [56](TeapotBerry-Computing-56.png) ／ [64](TeapotBerry-Computing-64.png) ／ [72](TeapotBerry-Computing-72.png) ／ [80](TeapotBerry-Computing-80.png) ／ [96](TeapotBerry-Computing-96.png) ／ [128](TeapotBerry-Computing-128.png) ／ [192](TeapotBerry-Computing-192.png) ／ [256](TeapotBerry-Computing-256.png) ／ [512](TeapotBerry-Computing-512.png) px

正面で動かすときは幅64px以上が目安。中心から縦横それぞれ±0.125、±0.375pxずらした16通りで、黒が8領域に分かれ、背景に閉じた穴がないかを確認した。64pxは16通り、48pxは11通りで成立。48pxの固定PNGは等倍の整数位置で使う。[検査値](check.json)は正面の二値化結果。斜視やUnityでの縮小表示は未測定。
