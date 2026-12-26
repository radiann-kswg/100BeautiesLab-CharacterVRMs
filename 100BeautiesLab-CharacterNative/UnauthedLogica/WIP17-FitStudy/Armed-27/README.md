# 7274・755IU　武装姿27機の再生記録

2026-12-26 JST　WIP17。監修用。通常機の変形と武装機の格納動作は別のクリップ。今回の対象は武装機の方。

[全機の画像・動画・VRMを開く](index.html)　｜　[LD1の変形を比較](index.html#ld1)　｜　[変更前後の部品を拡大比較](../Armed-Detail/index.html)

## ファイルの選び方

- [Models](Models) に新版21機を収録。05・06・14は第2版、20・27・30・112・273はr3、93・124はr2、225・280はr1から組み直した。これら12機は同じフォルダに編集用の `-jointed.blend` がある。原案は [Claudeの比較図と原本](../../WIP17-Units10/roughArmed2)。
- 181・381は左右の転輪、182・382は四脚の軸栓、755IUの5機は格子や点検蓋などを既存の骨へ追加。9機の元の骨や材質を保持し、LD1だけ伸縮レールの骨を追加した。基本形と[追加部品のBlender原本](../Armed-Detail/Fit)を分けて保存。9機にはレールまで統合したBlender原本はない。
- 00・07・11・82・89・189は[Claudeから受領した第2版](../../WIP17-Units10/Armored)を直接使用。重複して保存していない。[対象27機とSHA-256](Validation/input.json) の source は UnauthedLogica からの相対パス。従来の同名ファイルと混ぜない。
- 本体のUnityプロジェクト、CreationsDB、完成版には反映していない。

## 再生

Unity 6000.7.0f1、UniVRM 0.131.5。検証には隔離したBuilt-inプロジェクトとD3D11を使用した。

1. 検証用プロジェクトに1機分の `-Armored-WIP.vrm` と同じフォルダの `-Armored-*.json`、[ArmedMotion.cs](Tools/ArmedMotion.cs) を取り込む。シーン上のVRMのルートに ArmedMotion を付ける。
2. Tray、Cycle、Lights に順に tray、cycle、lights のJSONを設定。LE2・LR1・LR3は Dock に dock、LD1は Gatling と Twin に gatling、twin も設定する。
3. Sequence を選んでPlay。Autoplay を切ると Frame でコマ送りできる。単体のVRMビューアではこの再生制御は動かない。アバター側の別のAnimatorやIKで同じ骨を駆動しない。

| 動作 | 24 fpsでのコマ数 | 確認点 |
|---|---:|---|
| CoreTray | 205 | F1格納、F88〜118保持、F205格納。05・14は前、06は上、27は後部を先に上げる |
| ArmsCycle | 通常96、ID1は480 | 武装と灯。LR3は灯のみ。225は同型の搬送台が1ピッチ進む |
| GuestDock | 145 | LE2・LR1・LR3の受け入れ動作。相手機を同時に付けた合同試験は未実施 |
| ToGatling・ToTwin | 各145 | LD1の装甲移動。終端からの自動反転は行わない |

[録画1](Review/Group1.mp4) ・ [録画2](Review/Group2.mp4) ・ [録画3](Review/Group3.mp4) は順に301、301、685コマ。[画面上の並び](Validation/movies.json) は左上から。前半がコアの出し入れ、後半が武装動作と各機の追加クリップ。比較のために動作の境目でカメラが切り替わる。終了した機体は最終コマを表示。

## 検査結果と残作業

[Unityでの再生](Validation/unity.json) は27機、延べ9,236コマ。全機でHumanoid有効、格納往復と保持中の骨のずれは記録上0。LR3の発光9系統は全96コマで10通り、想定との差は0。ID1の[5番点灯](Review/ID1-ArmsCycle-144.png)も確認した。今回はURPや実機VRでの一括再生は行っていない。

[CUDAの検査](Validation/cuda.json) はRTX 5060 TiでVRM内の行列を展開し、全頂点の各コマでの範囲、単一骨への重み1、モーフ不使用、剛体回転の直交性を検査。直交性の最大誤差は4.18×10⁻⁷未満。225の搬送台の次位置との差は0.00025 mm未満。27・280の最低点はホバー分の60 mm。06の車輪は多角形のため回転中に最大0.384 mm床から離れる。LD1の銃形態は地上姿勢とは別。

12機の `check.json` はBlenderとVRMの照合、コアの通路、可動領域間の三角形の交差を記録する。コアの経路を0.5 mm刻みで測り、標本間の誤差を引いた余裕は取付パッドを除き最小1.53 mm。全機で扉・トレー・スライド・コアに関わる可動領域の表面交差は0。静止物同士の組合せは別欄。コマの間の連続衝突や完全に内包された物体は判定しない。足用の骨だけを測る foot_* には車輪を含まない場合があるので接地はCUDAの floor を使う。

| 機番 | 可動領域間で交差した部品の組数（出し入れ / 武装） | 要確認箇所 |
|---|---:|---|
| 05・06・27・93・225・273 | 0 / 0 | この範囲の検査は合格 |
| [14](Models/7274IS14/check.json) | 16 / 16 | 踵の車軸とリム、刃の軸受け |
| [20](Models/7274IS20/check.json) | 164 / 503 | 盾、手首、顎の旋回。優先して見直す |
| [30](Models/7274IS30/check.json) | 30 / 38 | 送り機構と中央ポート |
| [112](Models/7274IS112/check.json) | 38 / 48 | 長腕とピストンの付け根。後扉は修正済み |
| [124](Models/7274IS124/check.json) | 36 / 36 | 刃のガードと支点 |
| [280](Models/7274IS280/check.json) | 96 / 100 | 放熱板と肩、集電部 |

軸をはめるための重なりも数える。残る6機では厳格な check.py が記録を書いた後に失敗する。この判定と再生検査は独立している。他15機に同じ総当たり検査は適用していない。

### LD1の監修用試作

[レールの取付点と段数](Models/755IU-LD1/service.json) を記録。左右ごとにグリップ、脛、ベルト、ラッチ、回転部、フードを5本の伸縮レールでつなぎ、径の異なる筒を移動・回転する。端点は既存の装甲の頂点から選び、長さのアニメーションは使わない。各段は独立した骨に位置・回転を記録した。全クリップで取付点のずれと段間の隙間は最大0.0001461 mm未満。

左右の系統を渡す機構や手への固定後に切り離す順番は未確定。元の取り付け部のF1〜41、F87〜145の接触、追加レールの装甲との干渉、全装甲の連結は未解決。使い手の背面コア格納と銃の受け渡しを含む完成判定は保留。[途中の姿](Review/LD1-ToTwin-73.png) ・ [単砲](Review/LD1-ToGatling-145.png) ・ [二丁](Review/LD1-ToTwin-145.png)

## 再検査の手順

- Blender 5.3.1。12機の再生成は Tools/glyphs.py に PenchantManufacture.otf と `.cache/wip17/detail27/type.json` を渡し、Shapely 2.1系のPythonで plates.py に機番を渡す。Blenderの `-P Tools/build.py -- trial 05`、`-P Tools/check.py -- trial 05` のように1機ずつ処理すると試作先は同じキャッシュの trial 以下になる。スクリプトのパスはこの文書からの相対表記。旧版を保護するため通常の出力先がある場合はbuildを停止する。
- 追加部品の9機は Blenderで fittings.py、NumPy・SciPy環境で packet.py と対象機番。packet.py は Models の該当機を書き直すので、再生成には作業用コピーを使う。機構検査だけならモデル再生成は不要。
- ルートの `.cache/wip17/Unity` に同版のUniVRMが入った空の検証プロジェクトを用意し、Unityを閉じた状態で Tools/stage.py を実行。検証側の同名スクリプトとBatch27内の同名ファイルを更新する。Unityには `-batchmode -force-d3d11 -job-worker-count 1 -projectPath <検証プロジェクトの絶対パス> -executeMethod Play27.Begin` を渡す。終了は検査側が行う。
- PyTorchのCUDA環境で `gpu.py 00 05 06 07 11 14 20 27 30 82 89 93 112 124 181 182 189 225 273 280 381 382 LE2 LD1 ID1 LR1 LR3`。最後に catalog.py でハッシュとコマ数、開始時の寸法を照合し、検査記録と一覧を更新する。CPUを使う工程は低優先度で直列に、今回のBlenderとUnityは2論理CPUに制限して実行した。
