# ツグミの耳・後頭部・前髪と目尻の比較版

2026-12-26、GPT（Codex）が[12月2日の編集元](../Corefolder-23.blend)をもとに作った監修用の別版だよ。[編集できる Blender ファイル](Corefolder-23-Detail.blend)と[書き出した VRM](Corefolder-23-Detail.vrm)を収めたよ。

## 原画との照合

CreationsDB の `ed80e2c549ca5bea8a54fb01c4afe1f7e6400973` で、公開済みの Num 23 の `Images.corefolder_PNGPath` 2枚を参照した。画像ごとの利用判定と共有先の拒否を含む検査を行ったよ。閉眼の `emstk_corefolderNTS-23-1.png` と開眼の `-2.png` では、正面から見ると左右の前髪が中央に向かって曲がり、画面右の房が低い。目尻には黄色い三角と、その下に短い2本の線があるよ。

[規範6体と各原画](../../../Corefolder-Training/production-review/reference-pairs.png)のうち、#4 の目と頬の位置、#16 の頬に沿う髪の細まり方、#20 の白い毛の輪郭、#25 の横顔と内毛を見比べたよ。

作者指定のとおり、左右の耳は同じ角度で大きく外に開く。片耳を11段の断面から作り、耳の縁と内毛を丸めてから反転した。耳の内側にクリーム色のくぼみを設け、淡い内毛の縁に細い帯を入れた。明るい照明でも内毛を見分けられるよう、耳の主色・影色の明度を調整したよ。耳の奥行きは立体化の補間。後頭部は頭頂からうなじに向かう18列を丸く曲げ、裾の裏にも髪色を回した。首元の角張りが[真横と斜めの比較](../../../Corefolder-Training/production-review/detail-20261226/profile.png)で確認できるよ。

| 部位 | 旧版 | 比較版 |
| --- | --- | --- |
| 耳全体の左右鏡映誤差 | 27.00 mm | 0 mm。各824頂点、左右とも耳先の高さ1,195.94 mm |
| 前髪2房の毛先の水平間隔 | 107.97 mm | 39.72 mm |
| 画面右の毛先の高さ | 左より6.00 mm高い | 左より22.90 mm低い |
| 頬髪 | 先端が外向きに折れ、一部の面が重なる | 根元を保ち、既存の8角断面を下へ細く流した |
| 目尻 | 上の黄色い帯が途中で折れている | 同じ頂点を三角に広げ、顔から手前へ2.4 mm離して配置。下の2線は位置を保持 |

前髪は正面の実VRMで、額の外側の髪材質の左右の最低点から測った。耳は内側の材質を含む連続した面を抜き出し、片側を左右反転して双方向の最近傍距離を測ったよ。頬髪の先端が斜めからも読め、目尻の黄色い三角が上瞼の端に近づいた。顎下の3房は #20 に合わせて白い毛の MToon 輪郭幅を1 mmから2 mmへ広げた。明るい光では白腹とまだ重なりやすいよ。

## 検証

[頭部の交差検査](../../../Corefolder-Training/production-review/check_head_contacts.py)で測った、中立姿勢の見えている交線の長さだよ。単位は mm。頭皮と耳の接合など別部品どうしの交線も含む。小さな目尻の模様、眼球、揺れたときの接触は検査の対象外だよ。

| 測定 | 正面 | −30° | ＋30° | −90° | ＋90° | 背面 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 旧版の全交線 | 543.99 | 402.43 | 401.99 | 219.38 | 320.18 | 4.70 |
| 比較版の全交線 | 813.83 | 772.58 | 708.85 | 365.53 | 391.44 | 291.73 |
| 旧版の同一部品内の交線 | 42.59 | 19.46 | 20.40 | 17.07 | 0.00 | 4.70 |
| 比較版の同一部品内の交線 | 0 | 0 | 0 | 0 | 0 | 0 |

- 17,958三角形、縮退面0、最大4ウェイト。Khronos glTF Validator はエラー0件、VRM 0.x の拡張名形式の警告1件。
- 新旧の `Face`、`Body`、`Tail` の頂点属性・三角形・表情の変位が一致。左腰の「23」は着脱できる `Outfit` にあるよ。耳の根元が頭髪に沿って長く接するようになり、別部品間の交線は全方向で増えた。裾と耳の接合には重なりが残るよ。
- 内蔵画像2枚、ノード、逆バインド行列、Humanoid、表情13種のバインド、頬髪2系統・尾3系統の Spring Bone 設定が一致。[顔の検査](../../../Corefolder-Training/production-review/check_exported_face_rig.py)で規範 #4 と比べた両眼の頂点の最大差は0.00018 mm未満。[Unityでの動作と原画との比較](../../../Corefolder-Training/production-review/detail-20261226/README.md)も確認してね。

## 再現方法

リポジトリ直下から、VRM Add-on を有効にした Blender で実行する。出力先は未作成の場所を指定してね。

```powershell
$blender = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$cf = '100BeautiesLab-CharacterNative/NumberTales/Corefolder'
$model = "$cf/Corefolder-23/Modeling"
$out = ".cache/cf23-detail/rebuild-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
& $blender --background --disable-autoexec --offline-mode --threads 2 --python-exit-code 1 --python "$model/DetailStudy/detail_23.py" -- $out
if ($LASTEXITCODE -ne 0) { throw '比較版の生成に失敗したよ' }
& $blender --background --disable-autoexec --offline-mode --threads 2 --python-exit-code 1 --python "$cf/Corefolder-Training/production-review/check_head_contacts.py" -- --only 23 "$out/Corefolder-23-Detail.vrm" --out "$out/head-contacts.json"
```

| ファイル | SHA-256 |
| --- | --- |
| 旧 VRM | `83eeea7b4c048573866fb1bdfe500e3adbcbf3045380dbc4028ece31f2002b2d` |
| 比較版 VRM | `d17fc7e105b86a3ce100e0b90db9bb53bdd8a3626a932b9b5833a60d4b6ab2cd` |
| 比較版 Blender | `b4d69222485f2c3b27c394798cd1d184b43f0b658d417e087f1456a12178c5cb` |
