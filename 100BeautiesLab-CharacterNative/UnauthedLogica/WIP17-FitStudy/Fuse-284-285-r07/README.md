# 7274IS284・285　合体と分離のVRM試作

2026-12-29　codex-training。12時53分に作者が採用した合体の流れに沿って、12時44分の構成から作った比較用。武装単体と通常躯体も含めた5体の[実再生記録](Unity/play.json)を収録した。今回の寸法変更とVRMの完成判定は保留。

[合体のBlender原本](7274IS284-285-Fuse-WIP.blend)　[VRM 1.0](7274IS284-285-Fuse-WIP.vrm)　[Unity用モーション](7274IS284-285-Fuse-motion.json)　[かかとだけの別案](Study/Heel-WIP.blend)

![合体正面](joined.png)

## 見る順番

Blenderは24 fps。1で単独、26で上昇、49で位置合わせ、178で着座、195で腰軸が入り、232で16マス、301で合体、407で解錠開始、425で離脱、601で単独へ戻る。合体時全高約2.411 m。セルは6＋10枚、全色は合体状態を表す。外部支持は移動経路のみを指定した。

Unityの隔離試験では6000.7.0f1、UniVRM 0.131.5、Linear、Direct3D 11。対応するVRM、JSON、[プレイヤー](DockR07Playback.cs)を同じテストプロジェクトへコピーし、VRMルートにプレイヤーを追加して同じ基名のJSONを motion 欄に割り当てる。合体用は601コマで、既存の205コマ専用プレイヤーとは別。自動で内蔵アニメーションが再生されないVRMビューアがある。ヒューマノイド骨は参照骨で、機構は専用骨を駆動する。汎用の人型モーションは試験対象外。

[通常形態](../Normal-284-285-r3/README.md) はコアを含め各205コマ、[武装単体](../Armed-284-285-r07/README.md) は扉・搬送台を含め各205コマ。単体の内部コアは仮の球。通常姿を畳んだ形での搬送試験は下記の別ファイルに収録。Unityの検査には [DockR07Check.cs](DockR07Check.cs) を .cache/pr8-core35/Project の Assets/DockR07 に、5組のデータと再生用C#と共にコピーし、バッチで DockR07Check.Begin を実行した。制作プロジェクトへの自動投入はしていない。

## 読み戻しと検査

- [連続区間](sweep.json) はVRMの実頂点と回転補間による上下33,998組の検査。着座5組を除き上下の食い込みなし。腰軸と穴壁は約1.989 mm、腿と押さえは約1.506 mmの隙間。逆順の全キー、Unity用トラックも照合した。
- [機体内の課題](audit.json) の intersections は0始まり。動きが異なる同一機の面の重なり候補は362組。伸縮筒、腕のヒンジ、脚の支柱、足首のはめ合いを含む。穴や案内溝が要る箇所を残す。変形全体の機械的成立は未確認。
- [静荷重](loads.json) は本体18＋武装275 kgを2機分。後方0.1 gの仮定で背面側が重い条件は支持範囲を11.3 mm越えた。[別案](Study/heel.json) は奥行90 mmの接地板を足底端に沿わせ、12 mm下げた。重心を固定して比較し、最小余裕78.7 mm。別案の動きは足部のBlender原本だけに保存。支え、面圧、床反力を再検討する。
- 膝棚の仮定は有効幅150 mm、厚12 mm、腕85 mm。荷重2倍で左右均等なら曲げ67.84 MPa、片側集中なら135.69 MPa。腰ピンだけに重さが移る場合のかかり9 mmも別計算。材質、偏荷重、局所応力、疲労、転倒・抜重の実機試験は未確認。強度の合否には使えない。

## 再現手順

1. UnauthedLogica-GeneratorsAI の docs/7274-rough28/armed/stack/r07/ にある baseline.py と mechanism.py が12時44分原稿の検査と剛体化を担当する。原稿ハッシュの一致を要求する。キャッシュが変わっても本フォルダの source.blend と work.npz を使えば次から再実行できる。前者はmm数値の静止形状、後者は301姿勢の剛体変換。
2. Blender 5.3.1のバックグラウンドで --factory-startup --disable-autoexec --offline-mode -t 2 --python-exit-code 1 -P に続けて measure.py、skin.py、ranges.py を順に別プロセスで実行。相対パスにある Armed-27 のVRM出力関数、既存メタデータを使う。photo.py はRTX 5060 TiだけをOptiXで有効にして5枚を描画した。
3. Python 3.12、NumPy、SciPyで sweep.py を実行。loads.py には CreationsDB の db_Mobs7274.json のパスを渡す。足のみの試作はその後にBlenderで heel.py を実行する。再出力は同名を置き換えるため、再試験は作業用コピーを使う。
4. 各版の照合先は UnauthedLogica-GeneratorsAI の docs/7274-rough28/armed/stack/r07/README.md と index.html。ブラウザーで表示する頂点は0.1 mmに丸めた。数値検査はVRMの座標から計算した。

## 単体の格納試験

別のBlender試作で、通常躯体R3の205コマ目のメッシュを13時00分版の武装単体に載せた。[球による検査](Study/transfer.json)では、双方とも半径174.701 mm未満の外接球に対し、移送中の817時点で床まで約1.30 mm、搬送台まで約2.80 mm。扉までの最小距離は約12.60 mm。[保存後の再読込](Study/readback.json)でも各205コマ、移送量490 mm、原形からの剛体移動誤差は0.000031 mm未満。コアを台に固定する受けやラッチは未設計。閉じた形からの搬送だけを扱い、開いた状態での乗り換え、合体中の搬送、連続区間の保証は含まない。

[284の載せ替え](Study/7274IS284-Transfer.blend)　[285の載せ替え](Study/7274IS285-Transfer.blend)　[組立と検査](transfer.py)　[再読込](verify_transfer.py)
