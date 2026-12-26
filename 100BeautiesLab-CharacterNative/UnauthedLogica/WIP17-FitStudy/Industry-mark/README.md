# ロジケスキーロマンティカ産業　武装銘板の試し彫り

[アリスの拡大](181-detail.png)　[181](181-pair.png)　[182](182-pair.png)　[381](381-pair.png)　[382](382-pair.png)　[4機のBlender試作](WIP17-mark-proof.blend)

2026-12-25　Codex。作者の[単色原版](../Maker-logo/LogicheskiyRomantica_Industry.svg)を Claude 側 WIP17-Units10/roughArmed/armed.blend の複製に合わせた。武装外装の見え方を調べる独立した試作。旧武装VRMと通常機、格納コア、制作元のファイルは変更していない。

## 組み込み方

1. [編集用の曲線と型](LR-stamp-tool.blend) は幅100 mm。表示中の物体が7つの閉じた立体をまとめた彫り型。非表示の「SVG • editable」は7本のベジェ曲線で、編集する場合はアウトライナーの目アイコンで表示する。どちらも正面は Blender の −Y、上方は +Z。単位はメートル。正面の装甲面が Y=0 で、裏が +Y の方向なら、そのまま差分で0.6 mm彫れる。幅を変えた後に彫り深さを合わせる。
2. [GLBの型](LR-stamp-tool.glb) も同じ実寸で、glTF 標準の上方向は +Y。法線の境界を分割する形式なので、Blender に戻してブーリアン差分を取る前に同位置の頂点を結合する。試験時の結合距離は 0.00001 mm。彫り型を表示用の別パーツとして残さず、彫った面を装甲本体に持たせる。
3. 試作の4機は機体の左肩にロゴと型番、右肩に漫画式の番号を配置。上の印と下のキリル文字は真鍮色の細線で分けた。図案幅118 mm、印の底まで0.60 mm、型番0.42 mm。図案を底面に使い、周囲に0.22 mmの斜面を付けた。試作寸法と色は Codex の仮案。左右独立の銘板メッシュに直接彫り、重なるデカールや別の可動部は作っていない。
4. [試作シーン](WIP17-mark-proof.blend) は元のラフと同じ1単位1 mm。起動時の撮影対象は181。別の機体はコレクション名で選ぶ。ロゴ単体のファイルからここにアペンドする場合は、Blender の単位設定の違いに注意し、印の実寸を確認する。

## 検査と再現

- Blender 5.3.1 / Cycles / OptiX / GeForce RTX 5060 Ti で撮影。静止したラフ。変形試験やVRMの本反映は含まない。
- [造形時の検査](inspection.json) と [保存後の読戻し](readback.json)。銘板8枚が閉じたメッシュで、ロゴの底の面積は全機 5278.10 mm²。GLBを再取り込みして試験片から差し引き、結果が閉じた立体になることを確認した。
- 再生成にはリポジトリの WIP10/Source の字形、NumPy、SciPy、Pillow、Shapely 2.1以降と、上記の元の武装ラフが必要。空の作業用フォルダを用意し、Pythonで `prepare.py <作業用フォルダ>` を実行。Blenderのバックグラウンド実行で `-P tool.py -- <作業用フォルダ>`、元のラフを指定して `-P plate.py -- <作業用フォルダ>`、最後に `-P verify.py` の順。生成先はこのディレクトリ。スクリプトを再実行すると試作を更新する。
- 型番と機番は [PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。提供GLBから字形を抽出して再配列し、縮尺を調整して彫り込んだ。書体のライセンスはロゴや機体には適用しない。
