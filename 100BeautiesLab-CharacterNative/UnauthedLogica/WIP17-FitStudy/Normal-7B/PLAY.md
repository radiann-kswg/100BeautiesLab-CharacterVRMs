# 7274 WIP17-B　通常姿9機の再生

2026-12-25　内部確認用の試作。収納中に部品同士の交差が残る。完成品の配布・公開用ではない。

[9機の一往復](Unity/7274-9-cycle.mp4) ／ [収納](Unity/nine-F001.png) ／ [途中](Unity/nine-F042.png) ／ [展開](Unity/nine-F088.png) ／ [124と189の拡大](Unity/124-189-motion.png)

| 上から | 左 | 中 | 右 |
| --- | --- | --- | --- |
| 1 | 82 ビアド | 89 ラム64 | 93 カウンタフ |
| 2 | 124 オシレティスト | 189 トラムス | 225 ファイフォ |
| 3 | 280 パリティスト512 | 182 ルッカ | 382 ルッカ Mk.2 |

1. 再生用ZIPを展開する。UniVRM 1.0対応のUnityプロジェクトで、再生用ZIPの Units 内の対象機の `-WIP.vrm` と `-motion.json` を同じ機番で読み込む。ファイル名は維持する。検証環境は Unity 6000.7.0f1、com.vrmc.vrm 0.131.5、Linear、Direct3D 11。
2. VRMをシーンに置き、ルートに AutomatonDeployment を付ける。既に同じスクリプトがある場合は1本だけ使う。Motion に同じ機番のJSONを割り当て、Auto Cycle を有効にして再生する。VRM閲覧ソフトだけでは変形を再生しない場合がある。
3. 24 fps で8.5秒の往復。F1で収納、F88〜118で展開保持、F205は先頭と同じ姿勢。手動で止める場合は Auto Cycle を外す。Deployment が0で収納、1で展開。撮影映像は204枚で1周し、最後の重複フレームは入れていない。
4. [Unity計測](Unity/play.json) と [検査表](Validation/review.json) は実際に読み込んだ版に対応する。カメラは変形に合わせて位置と画角が変わる。画像の余白は寸法の基準に使わない。

拡大図の上段は124の F57・66・72・88、下段は189の F48・61・73・88。124は計器を前に振り出しながら反転する。189は脚窓の遮断板が下・中・上へ移る。

## 使用素材

番号と型番は作者提供の PenchantManufacture、PenchantManufacture-zero-numeral（© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）の字形を分割、組み直し、縮尺調整、立体化した。通常機のラストラステクニカ・インストゥルメントの標章は作者提供の原版（© 2026 RadianN_kswg、[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)）を表面に合わせた。各素材の条件はキャラクターやVRM全体の使用許諾とは別に扱う。
