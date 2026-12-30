# 72TS　武装Hと通常姿を一緒に収録した制作VRM r07

[通常姿を見比べる](../72TS-Check-Detail-r07/index.html)　[昇降台と25秒のGLB](../72TS-Check-Detail-r07/carrier.md)

| 機種 | 三角形 | 動作トラック | 最大差の上限 mm | 検査記録 |
| --- | ---: | ---: | ---: | --- |
| [4030](72TS4030/72TS4030-Armored-WIP.vrm) | 231,971 | 682 | 0.000112 | [照合](72TS4030/audit.json) |
| [4052](72TS4052/72TS4052-Armored-WIP.vrm) | 247,060 | 998 | 0.000114 | [照合](72TS4052/audit.json) |
| [4060](72TS4060/72TS4060-Armored-WIP.vrm) | 217,981 | 1,390 | 0.000085 | [照合](72TS4060/audit.json) |

## 収録範囲

- それぞれの機番フォルダに武装姿のVRM 1.0、武装動作と点灯用のcycle・lights、出典と検査の記録を置いた。既存のH案、19本のヒト骨、表情、武装用のcycleを維持。4052の選択印はUnity向けの色を引き継いでいるよ。通常姿とコアの変形用には球殻・案内・接地板・橋・昇降台を含む。
- 取り出しと再格納のCoreDeployは24 fps、0〜600コマ。殻と内部のSTEP、扉と移送部のLINEARを[TS350Player](../Armed37-Check-r07/Core350-VRM-r01/TS350Player.cs.txt)で再生する。標準Animationと同時再生しない。埋め込み動作に対応しないビューアでは収納状態で表示される。
- r01の武装本体のスキンと材質を使い、旧格納機構を外してからr07を載せた。以前の武装原本から作る場合と、[保存済みr01](../Armed37-Check-r07/Core350-VRM-r01/)を基に作る場合で、3機ともVRMのSHA-256が一致した。
- RTX 5060 Ti上で697,012三角形を対応するGLBの各部品と比較した。表の最大差は骨を基準にした頂点位置の差。出力で面積が0の三角形は0枚。座標の保存時に潰れた120・56・40枚をそれぞれ除外した。部品名と枚数は各build.jsonのcollapsedに記載。全トラックの時間と値、扉の親座標変換、機番UV、表情・材質の対応を確認した。
- 通常姿の単独VRMはUnity確認済み。この武装版は書き戻し検査の段階で、Unity実再生と武装を含む全移載経路の干渉検証は別担当。旧r05cの干渉結果は引き継がず、検査記録のclearance_report_shaを空にしている。荷重・駆動・外装復元・完成承認も別途だよ。

## 再現

このフォルダでPython 3.12、NumPy、Blender 5.3.1を使う。Git LFSの入力ファイルの取得が必要だよ。同名の出力と一致しない場合は上書きせずに停止する。

```powershell
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
python -B armored.py
blender -b --factory-startup --gpu-backend opengl -t 1 --offline-mode --disable-autoexec --python-exit-code 1 -P check.py
```
