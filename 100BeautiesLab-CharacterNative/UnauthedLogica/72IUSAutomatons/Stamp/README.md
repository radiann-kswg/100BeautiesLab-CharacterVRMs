# 72IUSの天板に入れるティーポットベリー・コンピューティングの印

![8214、8216、6264、62256の天板への試し彫り](TeapotBerry-Computing-proof.png)

作者支給の[図案とSVG](../../DesignSystem/components/Nameplate/TeapotBerry/README.md)を使い、通常姿とコアで共用する4機の天板と機番を複製して試した。通常姿の原本、武装外装のシンフォニー.X、制作VRMは変更していない。

- [Blenderの比較シーン](TeapotBerry-Computing-proof.blend) は左から8214・8216・6264・62256。天板の局所座標で印の中心を X=0、Y=−27 mm、図案の高さを21 mmとした。機番の下端との平面上の間隔は5.819 mm以上。天板の曲面に沿い、局所Z方向へ0.32 mm彫り、機番と同じ白磁色を使った。
- [彫り型GLB](TeapotBerry-Computing-tool.glb) は高さ24 mm、厚さ1.2 mmの平面用。標準のglTFはY上。Blenderの作成座標では上が+Y、表が+Zで、Z範囲は−0.32〜+0.88 mm。GLBを再読込し、8つの閉じた立体を検査した。
- [平面三角形JSON](TeapotBerry-Computing-triangles.json) は308面。右が+X、上が+Y、外接矩形の中心が原点で高さ1。黒い領域だけを反時計回りの三角形に分けた。展開時も機番と同一の剛体に従わせる。
- [検査結果](checks.json) は天板4枚とも開いた辺、辺の向きの不整合、面積ゼロの面が0。各三角形の重心で彫り深さを測り、抜きと周囲の11点で元の高さを確認した。印入りの全身と変形検査は [通常 r02 の記録](../README.md) を参照。

[再作成スクリプト](build_stamp.py) はBlender 5.3.1で既存の [stamp.py](../../72TSAutomatons/Stamp/stamp.py) と4機の通常姿の原本を読み込む。原本は別担当の制作データで、この試し彫りの一式には含めていない。再作成時は `../Normal/72IUS<機番>/72IUS<機番>.blend` 4本のSHA-256と `checks.json` の各 `source` を照合する。彫り型と比較シーンは単独で開ける。GPUの使用状況を確認し、別の空フォルダを出力先に指定する。撮影時はOptiXを使用。

```powershell
blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P build_stamp.py -- "出力先の絶対パス" --render
```
