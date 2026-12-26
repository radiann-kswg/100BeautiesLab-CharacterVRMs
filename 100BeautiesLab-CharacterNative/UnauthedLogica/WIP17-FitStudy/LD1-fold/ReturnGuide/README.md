# 755IU.LD1　腰帯を避ける左の蝶番

[試作VRM](755IU-LD1/755IU-LD1-Armored-WIP.vrm)　／　[変更箇所と時間帯の比較](left-guide.png)　／　[基準の Swivel](../Swivel/README.md)

**配置保留。** 二丁の途中で左腰帯を横切っていた棒を、両端の軸と取付面を固定したまま曲げた。左の FoldL0_0 の黒い1部品だけを変更。中心線の21〜79%を局所座標で約10 mmずらし、両端へ直線で戻している。軸受け、発光、骨、動作、他の外装と手の固定順は従来と同じ。一本の剛体のまま動く。追加16三角形で計244,568三角形。

## 内部の干渉

| 動作 | 保存コマ | 従来の交差 | 試作の交差 |
|---|---:|---:|---:|
| コアの出し入れ | 205 | 0組 | 0組 |
| 武装動作 | 96 | 0組 | 0組 |
| 単砲へ変形 | 145 | 9組 | 9組 |
| 二丁へ変形 | 145 | 2組 | 1組 |

[全コマの交差検査](755IU-LD1/pairs.json)では、二丁F89の左腰帯との交差が消えた。残りは二丁F40〜41の左留め具と FoldL4_0。単砲ではF37〜39の回転部と留め具、F64〜69の右脛、F79〜89の左右の留め具と右握り、F96〜97の上部装甲に接触が残る。単砲・二丁ともF145に交差は出なかった。回転軸間の姿勢が変化する骨の組ごとに数えた。強度、完全な内包、常に固定された面同士は判定していない。

[左腰帯と左の蝶番の補間検査](subframes.json)では、位置は線形、回転は球面線形補間で1区間を64分割した。単砲・二丁それぞれ9,217標本を調べた。

- 二丁はF88.0625〜89.984375の124標本で認めた交差が0になった。約6 mm曲げた初稿はF89だけを見れば通ったが、補間中に当たるため採用を見送った。
- 単砲は両版ともF78.75〜78.9375の13標本で接触。棒に加え軸受けとピンも当たる。次の調整は軸の通り道と留め具の動く順を優先する。保存コマだけの9組にはこの接触を含めていない。
- 対象は BeltL と FoldL0_0 の4部品のみ。全機構に対する連続時間の無干渉を保証する検査ではない。

[CUDA による剛体検査](755IU-LD1/cuda.json) ／ [元VRMと動作JSONの照合](candidate.json) ／ [従来のUnity姿勢に変更部を再投影した結果](reprojection.json)

## 合同再生の条件

使用する武装機は [LE2](../../Armed-27-r3/Stance/Selected/755IU-LE2/) と [LR1](../../Armed-27-r3/Stance/Selected/755IU-LR1/) の選定版、[LR3](../../Armed-27-r3/Paired/755IU-LR3/) の配置元。単砲は右手で受け取る。二丁だけは両手の固定を待ち、F121から帯裏の橋を分ける。コアの受け渡しはF36、両手の固定判定はF120。再生には[使い手の制御](../Receiver/LD1Docking.cs)・[受け渡しの判定](../GripGate.cs)・対応するJSONが必要。

## Unity での受け渡し

Unity 6000.7.0f1、Built-in、RTX 5060 Ti。Swivel と今回の曲げ腕を別の検査プロジェクトで再生した。初回インポートのシェーダー登録後に対象4本を再インポート。各版で1,102姿勢を記録した。各組で骨名と行列の記録が両版で一致。受け渡し後のコアのずれは0 mm、手首の最大ずれは0.000109 mm未満。機体同士および取付金具と各機体の表面交差は全て0組。LD1内部の交差は上表に分けた。

| 相手 | 記録数 | コア受け渡し | 手の固定 | 最終姿勢 | 検査 |
|---|---:|---|---|---|---|
| LE2 | 366 | [F36](Unity/ReturnGuide/LE2-36.png) | [F120](Unity/ReturnGuide/LE2-120.png) | [単砲](Unity/ReturnGuide/LE2-145.png) | [今回](Unity/ReturnGuide/LE2-vs-LD1.json) ・ [従来](Unity/Swivel/LE2-vs-LD1.json) |
| LR1 | 366 | [F36](Unity/ReturnGuide/LR1-36.png) | [F120](Unity/ReturnGuide/LR1-120.png) | [単砲](Unity/ReturnGuide/LR1-145.png) | [今回](Unity/ReturnGuide/LR1-vs-LD1.json) ・ [従来](Unity/Swivel/LR1-vs-LD1.json) |
| LR3 | 370 | [F36](Unity/ReturnGuide/LR3-36.png) | [F120](Unity/ReturnGuide/LR3-120.png) | [二丁](Unity/ReturnGuide/LR3-145.png) | [今回](Unity/ReturnGuide/LR3-vs-LD1.json) ・ [従来](Unity/Swivel/LR3-vs-LD1.json) |

合同試験は各機を治具に載せた検証用の姿勢。単砲は橋を保持し、二丁のみ両手が固定されてからF121で解放した。機体同士の検査は記録した姿勢の表面を対象にした。全機のコマ間や金具同士の接触は調べていない。比較用の画像は今回の試験で撮影した。

## 再検査

リポジトリ直下から `python -B 100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/LD1-fold/ReturnGuide/verify.py` で保存済み結果を照合できる。

再生成する場合は試作用の作業コピーを使う。以下の処理はこの試作の出力のみを書き直す。$py は NumPy・SciPy・Pillow・ModernGL を使える Python、$cuda は CUDA 版 PyTorch のある Python、$blender は Blender 5.3.1。比較画像には OpenGL 4.3 と Windows のメイリオ太字を使用する。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$r = "$u/WIP17-FitStudy/LD1-fold/ReturnGuide"
$g = "$r/755IU-LD1"
& $py -B "$r/trial.py"
& $cuda -B "$r/trial.py" --cuda
& $blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$u/Tools/region_pairs.py" -- "$g/755IU-LD1-Armored-WIP.vrm" "$g/pairs.json"
& $blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$r/subframes.py"
& $py -B "$r/sheet.py"
```

合同再生には UniVRM の VRM 1.0 対応パッケージを使う。[LD1Test.cs](../Clearance/LD1Test.cs) の手順に合わせ、各検査ルートの `.cache/wip17/Unity/Assets/DockTrial` に4本のVRM、使い手3機の dock とLD1の gatling・twin の計5本の動作JSON、上の制御2本、LD1Test.csを置く。Unityで `-batchmode -force-d3d11 -job-worker-count 2 -executeMethod LD1Test.Begin` を実行後、検査ルートを作業ディレクトリにして [audit.py](../Receiver/audit.py) をBlenderで実行する。引数は `-- LR3,LR1,LE2 Audit`。各機の記録に元のモデルとドライバー、モーション、記録行列のSHA-256を含めた。

元の検査ルートは基準版が `.cache/ld1-selected-coop`、今回が `.cache/ld1-guide-coop`。両方のログがあればリポジトリのルートから Blender で reproject.py を実行し、Python で verify.py --collect を実行すると記録を再収集できる。
