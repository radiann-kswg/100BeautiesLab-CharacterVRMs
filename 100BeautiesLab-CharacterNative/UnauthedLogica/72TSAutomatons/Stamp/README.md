# 72TS　照梅テクノロジーの試し彫り

[支給図案から作った烙印用SVG](../../DesignSystem/components/Nameplate/ShohBai/ShohBai-stamp.svg)を使い、72TS4030の番号と組み合わせた。図案の高さ24mm、彫り込み深さ0.32mm、白い面の幅82mmは試し彫りの設定。個別機の寸法や取付位置は確定していない。

![72TS4030の試験片](72TS4030-proof.png)

- [ShohBai-tool.glb](ShohBai-tool.glb) は高さ24mm、厚さ1.2mmの型。Blenderに読み戻すと上が+Y、外向きが+Z。外板の表面をローカルZ=0に置くと0.32mm彫れる。5個の閉じた立体で、穴を貫通させてある。
- [ShohBai-triangles.json](ShohBai-triangles.json) は既存の烙印処理用の平面672三角形。各要素は反時計回りの3頂点、各頂点は右を+X、上を+Yとする座標。原点は外接矩形の中心、高さ1。実装面に合わせて等倍比で拡縮し、外板と同じ骨に固定する。分割線をまたぐ場合は板ごとに分ける。
- [72TS4030-proof.blend](72TS4030-proof.blend) では彫り込みを適用済み。型は非表示。外板が閉じていること、中央と花弁の彫り込み深さ、六つの穴の位置で地の高さと材質が残ることを検査した。これは試験片で、実機VRMは含まない。
- [stamp.py](stamp.py) はBlender 5.3.1のバックグラウンド実行用。同じフォルダにGLB、三角形データ、Blenderファイルを再出力する。末尾に `-- --render --optix` を付けるとNVIDIA GPUで試験片を撮影する。

番号は [PenchantManufacture](../../DesignSystem/fonts/PenchantManufacture-zero-numeral.otf)（© RadianN_kswg／ラジアン（柏木主税）、CC BY 4.0、numeral-zero版）。ロゴは作者提供で、書体のライセンスの対象外。
