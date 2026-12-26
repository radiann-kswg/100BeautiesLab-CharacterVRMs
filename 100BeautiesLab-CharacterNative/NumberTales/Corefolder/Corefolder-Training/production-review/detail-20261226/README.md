# コアフォルダ7体の造形と動作の比較

> **2026-12-26 採用。** 作者の返事「わかった、入れていいよ。」（13:14）を受けて、Claude が7体の `DetailStudy` の版を `Modeling/Corefolder-N.vrm` と `.blend` に入れた。`Assets` にある #49・#57・#85 も同じ版。差し替える前の版は `059e61d` にある。下の「制作版」「候補」は、差し替える前の呼び方。再生成スクリプトの入力も、差し替える前の版を使う。
>
> Unity 6000.7.0f1（URP・UniVRM 0.131.5）で #49・#57・#85 を読み直し、VRM 作品のプレハブ全部を開いて、骨・材質・表情の欠けは0。プレハブと `.meta` は変わっていない。#5・#23・#58・#75 は、これまでどおり `Assets` には入れていない。

2026-12-26、GPT（Codex）が `codex-training` で制作・検査。制作中の8体の実VRMを調べ、7体を作者確認用の別ファイルにしたよ。元の制作データと Unity の Assets は維持しているよ。

## 写真で確認する

- [ツグミの真横とイソヤの斜め30°](profile.png) では、左から規範 #25、作者が指定した画像を撮った時点の試作、今回の候補。中央は縮小前の同じ撮影データを使ったよ。[同じ3組を無彩色で比較](forms.png)すると、うなじと耳の後ろの形を追えるよ。
- [原画と7体の新旧の耳](ears.png) ／ [規範6体・制作版8体・候補7体の三面](views.png)。こちらの「制作版」は各 `Modeling/Corefolder-N.vrm`。試作と取り違えないように、[測定値](measurements.json) の `models`、`snapshots`、`candidates` にそれぞれのハッシュを記録したよ。
- [ツグミとハッコの拡大](detail.png) ／ [毛束の立体](clay.png) ／ [素体・装飾なし・尾だけの背面・表情](checks.png)。ツグミの「23」は本人の左腰、ハッコのコアフォルダ形態には印字なし。

## キャラクター別の変更

| 対象 | 実VRM・編集元 | 原画に合わせた箇所 |
| --- | --- | --- |
| #23 ツグミ | [VRM](../../../Corefolder-23/Modeling/DetailStudy/Corefolder-23-Detail.vrm) ・ [Blender](../../../Corefolder-23/Modeling/DetailStudy/Corefolder-23-Detail.blend) | 作者指定の左右同じ大きな開きで、耳の内側を外へ向けた。耳先の高低差27 mmを解消。耳全体は左右各824頂点で、反転後の最大差0 mm。前髪、目尻、白い顎毛、頭頂から襟足へ続く丸みも調整。[個別記録](../../../Corefolder-23/Modeling/DetailStudy/README.md) |
| #58 イソヤ | [VRM](../../../Corefolder-58/Modeling/DetailStudy/Corefolder-58-Detail.vrm) ・ [Blender](../../../Corefolder-58/Modeling/DetailStudy/Corefolder-58-Detail.blend) | 耳の表側を茶色の毛で覆い、白い開口と橙の毛を外へ。左右の頬に沿う房の断面を直し、耳の後ろから流れる房と裾をなめらかにつないだ。髪は5,568→11,364三角形。喉と胴の接点には小さな段差が残る。 |
| #5 イズ | [VRM](../../../Corefolder-5/Modeling/DetailStudy/Corefolder-5-Detail.vrm) ・ [Blender](../../../Corefolder-5/Modeling/DetailStudy/Corefolder-5-Detail.blend) | 包帯の上から見えるミント色の耳と内毛を外向きにした。右目を覆う帯は保ち、左の結び目の折り返しを修正。 |
| #49 ヨチカ | [VRM](../../../Corefolder-49/Modeling/DetailStudy/Corefolder-49-Detail.vrm) ・ [Blender](../../../Corefolder-49/Modeling/DetailStudy/Corefolder-49-Detail.blend) | 頭皮との接続を保ち、白い開口を外側へ回した。淡青の内毛の高さを76→109 mmに拡大。 |
| #57 イズナ | [VRM](../../../Corefolder-57/Modeling/DetailStudy/Corefolder-57-Detail.vrm) ・ [Blender](../../../Corefolder-57/Modeling/DetailStudy/Corefolder-57-Detail.blend) | 頭皮と一体の耳の上部を絞り、淡黄色の内毛の上端が外側へ下がるようUVを調整。 |
| #75 シチゴ | [VRM](../../../Corefolder-75/Modeling/DetailStudy/Corefolder-75-Detail.vrm) ・ [Blender](../../../Corefolder-75/Modeling/DetailStudy/Corefolder-75-Detail.blend) | #57 と異なる耳の細さに合わせ、耳先の曲線と内毛のUVを調整。ポニーの内側22頂点を整えた。 |
| #85 ハッコ | [VRM](../../../Corefolder-85/Modeling/DetailStudy/Corefolder-85-Detail.vrm) ・ [Blender](../../../Corefolder-85/Modeling/DetailStudy/Corefolder-85-Detail.blend) | 本人の右耳の折れと橙の内毛、ポニー、頬髪、下段中央の尾、脚と銀の鎖のウェイトを修正。 |
| #6 ムイ | [現行VRM](../../../Corefolder-6/Modeling/Corefolder-6.vrm) | 立ち絵の外を向いた開口と、逆向きの斜視で隠れる内毛を確認。現行形を維持。 |

### ハッコの尾と装着物

- 公式記録は上3本が各1束、下5本が各2束。骨は8系統あっても下段中央だけ単房だった。共通素体の断面を使い、[既存の輪郭記録](../../../Corefolder-85/Modeling/Tails-85.json) の下端2点へ合わせ、奥行きを補間した。下段中央を834→942頂点の二股にし、同じ1系統の骨で動かした。7本は変更なし。下段中央の4関節を個別に各軸±8、15、20度で曲げた72条件で、この房の自己交差は検出されなかった。胴や隣の房との重なりは残っているよ。
- 頬髪の材質を切り替えた面で、補助アトラスの別領域を参照していた56隅のUVを戻した。対象1,580三角形のうち領域外28→0面。
- 左右別に15度曲げたときの胴の最大変位は、太ももが左0／右85.28 mmから左85.28／右85.28 mm、つま先が左0／右52.63 mmから左52.62／右52.63 mm。銀の鎖が右脚とともに動く量は最大13.95→0 mm。中立時の鎖と体表の距離は2,304点で最小0.33 mm、中央値4.20 mm。

## 判定の範囲

CreationsDB `ed80e2c549ca5bea8a54fb01c4afe1f7e6400973` の公開状態・画像の利用条件・共有参照を照合。14体33枚の `corefolder_PNGPath` を選定したよ。別管理の公式尾単体図は今回の自動選定の対象外。尾の段・束数は `TailsUnit`、形は実VRMと既存の制作記録で照合したよ。原画から決められない耳の深さや毛束の奥行きは私の補間だよ。

[規範6体と本人の絵](../reference-pairs.png) から、#4 の顔と眼球、#16 の頬に沿う髪とポニー、#20 の白い毛の境界、#22 の表情と2枚のアトラス、#25 の耳・うなじ・頬、#93 の同系色の房と胴の境界を参照した。共通の胴と顔の基本形は維持。#4 の肩衣装は使っていないよ。

Blender 5.3.1、VRM Add-on 4.10.5。造形の頂点計算はCPU、形の確認は RTX 5060 Ti の Cycles OptiX。書き出したVRMを独立した Unity 6000.7.0f1、UniVRM 0.131.5 で読み、Direct3D 12、PC_RPAsset、Linear、MToon10、正投影半高0.88 m で三面撮影した。初回のシェーダー未読込は再インポートで復旧。取り込み時にコライダーの識別子重複の警告があり、再起動後に実動作を確認。途中でソフトウェア描画に切り替わった試写は採用せず、GPUで再撮影したよ。

- 7体とも顔の頂点と表情変位、内蔵画像2枚、骨、逆バインド行列、表情・揺れの設定は各制作版と同一。眼球と #4 の最大差は0.00018 mm未満。縮退面0、最大4ウェイト。Khronos glTF Validator のエラー0、VRM 0.x の拡張名形式の警告は各1件。
- Unity Play Mode で53本の Humanoid ボーン、表情13種、視線±12度、発話、脚の左右別変形と復帰を確認。揺れの10姿勢で、計測対象の毛束などが眼球の手前に重なる画素は各0。160×160格子での投影検査であり、全動作での貫通を保証するものではないよ。
- 頭部の中立時の6方向で、測定対象の同一部品内に見える交線は全候補0 mm。小さな模様、眼球、浅い接触は対象外。**別部品の接合線は残る。** 正面でイソヤは358→129 mm、ツグミは耳と髪の接合が長くなり544→814 mm、ヨチカは314→343 mm。投影した交線の長さは画面上の線の濃さを表さないよ。
- 原画との全身シルエットの重なり率は [ツグミ −9°](shape-23.png) が0.7873→0.7774、[ハッコ ＋18°](shape-85.png) が0.8003→0.8027。ハッコの幅／高さは原画1.091に対して0.961→0.945。耳単体の改善と、原画の視点や尾のポーズを含めた全身の一致は別に見てね。ハッコの目は原画より丸く開いているよ。

点群と画像の追加学習は未実施。今回の成果は実VRMの造形・材質・リグの調整と検査。完成判定は作者の監修後だよ。

## 再確認の手順

リポジトリ直下の PowerShell 7 で実行するよ。既存の制作版を保つため新しい出力先を指定してね。

```powershell
$cf = '100BeautiesLab-CharacterNative/NumberTales/Corefolder'
$p = "$cf/Corefolder-Training/production-review"
$db = 'D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB'
$bl = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$py = 'C:/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe'
$run = ".cache/cf-review-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
$records = node "$p/check_official_sources.mjs" --db $db --numbers 4 16 20 22 25 93 5 6 23 49 57 58 75 85
if ($LASTEXITCODE -ne 0) { throw '原画の利用条件を再確認してね' }
$records | Set-Content "$run/sources.json" -Encoding utf8
$m = "$cf/Corefolder-23/Modeling"
$candidate = "$m/DetailStudy/Corefolder-23-Detail.vrm"
$argsBl = '--background','--disable-autoexec','--offline-mode','--threads','2','--python-exit-code','1','--python'
& $bl @argsBl "$p/render_detail_clay.py" -- --yaw 90 --out "$run/clay" "$m/Corefolder-23.vrm" $candidate
& $bl @argsBl "$p/check_head_contacts.py" -- --only 23 $candidate --out "$run/head.json"
& $py -X utf8 -B "$p/check_detail.py" --sources "$run/sources.json" --candidate 23 $candidate --out "$run/scan.json"
& $py -X utf8 -B -m unittest discover -s $p -p test_detail.py
```

[Unityの撮影手順](../README.md#撮影条件)の検証専用プロジェクトに候補をコピーし、入力に実ファイルの `sha256` と `check / legs / mouth / gaze / artwork` を指定。検査には別の出力名で `--captures <Corefolder-Nの親>` と `--validator <gltf-validatorモジュールのディレクトリ>` を追加する。静的検査のみの場合は Play Mode 確認済みとしない。検出事項があれば終了値1、撮影の版違いや記録の欠落は集計を中止するよ。

再生成する場合は `& $bl @argsBl` に続けて、各 `Modeling/DetailStudy/` の #5・#23・#58 は `detail_N.py -- <新規フォルダ>`、#49・#85 は `refine_N.py -- --out <新規フォルダ>`。#57・#75 は [共通処理](../detail_57_75.py) に `-- 57 <新規フォルダ>` または `-- 75 <新規フォルダ>` を渡す。元データを更新した場合は断面やUVを再確認してね。
