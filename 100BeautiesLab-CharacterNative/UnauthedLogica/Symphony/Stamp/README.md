# シンフォニー　烙印の試験片

![左は72TS4030のシンフォニー.XVI、右はシンフォニー.Xの単独見本](Symphony-proof.png)

[原画とSVG](../../DesignSystem/components/Nameplate/Symphony/README.md)から試作。左は72TSの武装外装用で、型番を併記。右は機体への割り当てを行わず、単独で使用した。高さ24mm、厚さ1.2mmの型で深さ0.32mmを彫った。寸法は検証用。

| 図案 | 閉じた型 | 平面三角形（高さ1、上が+Y、右が+X） |
| --- | --- | --- |
| シンフォニー.XVI | [GLB](Symphony-XVI-tool.glb) | [503三角形](Symphony-XVI-triangles.json) |
| シンフォニー.X | [GLB](Symphony-X-tool.glb) | [475三角形](Symphony-X-triangles.json) |

[Blenderシーン](Symphony-proof.blend)では型を非表示にしてある。各GLBをBlender 5.3.1で再読込し、閉じた立体20個、貫通穴2個、体積と三角形面積の整合を確認した。各機への装着やUnityの検査は含まない。

[再生成スクリプト](build_stamp.py)は[照梅の型と共通の処理](../../72TSAutomatons/Stamp/stamp.py)を使う。Blenderのバックグラウンド実行で `-- --render --optix` を付けるとGPU撮影まで行う。型番には [PenchantManufacture](../../DesignSystem/fonts/PenchantManufacture-zero-numeral.otf)（© RadianN_kswg／ラジアン（柏木主税）、CC BY 4.0、numeral-zero版）を使用。ロゴとロゴ内の字形は作者の図案。
