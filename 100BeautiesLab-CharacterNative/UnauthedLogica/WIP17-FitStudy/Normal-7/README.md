# 7274 WIP17　通常姿7機と先行2機の再生試験

2026-12-25。Claude の WIP17-Units10 の通常姿案と、9機へ変更した分担に沿う作業版。人物・型番・体躯の追加設定なし。武装ラフと755IUは別作業。ここには通常姿7機の制作原本・VRM・再生用JSONを置く。先行2機は同じ作業コピーの [381](../Pilot-381/README.md) と [382](../Pilot-382/README.md) を再使用した。

[再生方法と素材表記](PLAY.md) ／ [Unityでの一往復](Unity/7274-9-cycle.mp4) ／ [機構の拡大](Unity/124-189-motion.png) ／ [9機のログ](Unity/play.json) ／ [入力照合](Validation/sources.json)

![展開姿勢の9機](Unity/nine-F088.png)

## Unityの再生結果

9機とも有効なHumanoidとして読み込み、AutomatonDeploymentの自動再生で各205姿勢を検査した。F88〜118の骨位置の変動は0 mm。F1と自動ループ後の全頂点の差は0 mmで、最終キーを別に指定したときの最大差は0.000088 mm未満。9機の共通枠での最大半径は382の174.976 mm。下の計測表は今回制作した7機を対象とする。

録画は24 fps、204フレーム。機体ごとに収納、変形途中、展開を撮影した27枚に加え、9機の一覧3枚と拡大図を保存。検証したVRM・JSONと同じバイト列を使って、ローカルに再生用 7274-WIP17-normal-9.zip を用意した。ZIPはGit管理外。

## 新規7機の機構と寸法

全高は床から上端まで。kg は設計の参照値で、質量と強度は計測していない。WIP16の各母体を使い、制作時に必要な寸法をメッシュと骨の基準位置・移動距離に反映した。再生中の変形には回転と平行移動を使う。追加の球面カバーはない。

| 機番とデータ | 母体 | 全高 mm | kg | 変更点 |
| --- | --- | ---: | ---: | --- |
| [82](Models/7274IS82/) | 07 | 620 | 17 | 二脚。独立した2段の和の窓に入力対と桁上げの縦棒を配置。右体側への延長は未施工 |
| [89](Models/7274IS89/) | 112 | 600 | 19 | 平足の四脚に開いた環。胸の16窓は189と共通 |
| [93](Models/7274IS93/) | 11 | 610 | 17 | 三脚。頭側に独立した環、胸に幅が倍になる3本の表示 |
| [124](Models/7274IS124/) | 14 | 780 | 19 | つま先と踵輪。首の40 mmストロークと中間筒。左右の計器を各2本の腕で前へ振り、収納時は文字盤が内向き。軸径2.8 mm、軸受内径3.2 mm。2枚ずつの容量板と別々の針 |
| [189](Models/7274IS189/) | 273 | 600 | 19 | 四脚に各2輪。胸の出力選択部と脚の窓に3位置のスライド。脚の遮断板はF48〜60と65〜81に動く |
| [225](Models/7274IS225/) | 30 | 620 | 17 | 中央寄せの二脚と後輪。入力を肩の後ろから左右に2本と3本、胸に5列、腰に5口。装甲の継ぎ目で配線が分かれる |
| [280](Models/7274IS280/) | 27 | 620 | 17 | 三点ホバー、各3吸気口。胸の9窓と肩の相補2灯。機体604 mm、浮上16 mm |

## 収納の検査と残課題

![収納状態](Unity/nine-F001.png)

[CUDAの計測](Validation/measurements.json) は書き出し後のVRMを読んで、RTX 5060 Tiで0.25コマ刻み、各817姿勢を計算。回転行列、接地、収納半径、頂点復帰を照合。スケールキーとモーフを使わず、閉じたメッシュの符号付き体積が負になる例は検出されなかった。開いた面の向きはこの検査の対象外。7機の床下誤差は0.0003 mm未満、F1とF205の頂点差は0.0001 mm未満。

共通半径は床上174.7 mmを中心とする収納枠での最大頂点距離。個別半径は各母体の中心位置も制作時の比率で換算した値。外接枠の直径350 mm以内という条件を調べた。実際の収納体は寸法が異なり、真球度や外板の隙間を保証しない。

| 機番 | 共通半径 mm | 個別半径 mm | F1の交差候補数 | 最後に候補があるF | F88の交差候補数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [82](Validation/Contacts/82-contacts.json) | 170.232 | 142.560 | 76 | 64 | 0 |
| [89](Validation/Contacts/89-contacts.json) | 172.871 | 168.571 | 69 | 65 | 0 |
| [93](Validation/Contacts/93-contacts.json) | 170.868 | 145.731 | 54 | 71 | 0 |
| [124](Validation/Contacts/124-contacts.json) | 174.969 | 174.969 | 65 | 80 | 0 |
| [189](Validation/Contacts/189-contacts.json) | 171.833 | 165.896 | 114 | 66 | 0 |
| [225](Validation/Contacts/225-contacts.json) | 170.886 | 142.252 | 109 | 64 | 0 |
| [280](Validation/Contacts/280-contacts.json) | 171.708 | 141.676 | 91 | 71 | 0 |

F1〜88の整数コマで新設の胸部・計器・首・遮断板・吸気部と表示レールを、異なる骨に付いた部品と比較した。Blender BVHの三角形交差を部品対で集計。各JSONの probes が検査対象、intervals が交差を検出した区間（両端含む）、details が初回・最終・検出コマ数。取付面の接触を含み、同じ骨の部品間や母体同士だけの交差、面が交わらない完全な内包は拾わない。復路とコマ間の干渉は未検査。

**収納経路は要修正。** 189の前後の脚が寄ると遮断板が対向する窓・セルと交差する。225では胸の基板と上部レールが重なる。124の首と頭部内側も要調整。各機の収納手順と内側の逃げを先に検討し、展開時に解消した表示レールと扉の交差が戻らないことを再検査する。

## 再現

1. リポジトリ直下から実行。Blender 5.3.1、VRM拡張、Python 3.12、NumPy・SciPy・Shapely 2.1、CUDA対応PyTorchを使用。Blenderスクリプトは `--background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P <script> -- <args>` で実行。機番列は `82 89 93 124 189 225 280` の順。
2. 空の作業先に、Blenderの glyphs.py で PenchantManufacture-zero-numeral.otf と出力先 glyphs.json を指定。Pythonの panels.py に作業先と機番列を渡す。WIP10の面分割処理と WIP16/series16 の母体を参照。
3. Blenderの build.py に作業先、新規出力先、機番列を渡す。原本は WIP09-Blender-Shared/JointLedger/series の各機。続いて同 series/tools/export.py に新規出力先、WIP17、機番列を渡し、Pythonの WIP13/rigid.py に新規出力先のみ渡して一度実行。中間の motion.glb は除外。
4. Blenderの read.py に配列保存先、出力先、機番列を渡す。CUDA環境で check_cuda.py に配列保存先、結果JSON、機番列を渡す。Blenderの intersections.py に空の結果フォルダ、出力先、機番列を渡す。
5. 隔離環境 .cache/wip17/Unity の Assets/Units に9機のVRM・JSONを平置きし、Assets 直下に AutomatonDeployment.cs と Wip17Group.cs を置く。Unityを `-batchmode -force-d3d11 -projectPath <絶対パス> -executeMethod Wip17Group.Begin` で起動。テストは自力終了。前回のWIP17Group出力が残っていないことを確認する。
6. 撮影結果を Unity に写し、package_review.py で9機の入力・検査・撮影ファイルを照合し、ローカル再生用ZIPを作る。既存ZIPの上書きは行わない。先行2機の原本はローカルの Pilot-381 と Pilot-382 を使用。
