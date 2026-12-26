# 755IU.LD1　装甲・腰帯・使い手の合同試験

[3組の8場面](index.html)　／　[試作VRM](755IU-LD1/755IU-LD1-Armored-WIP.vrm)　／　[使い手の再生手順](../Receiver/README.md)　／　[設計の照合先](../../../DesignSystem/mechanisms.md)

「イ＋A」の実装試験。LD1本体の内部に交差が残るため、配置版の置換は保留する。単体のVRMだけで2機の動きは再生されない。左右の固定を待つ処理と相手への追従には、同じ版のJSON、[GripGate](../GripGate.cs)、[LD1Docking](../Receiver/LD1Docking.cs) を使用する。

## 腰帯と連結棒

- 武装機の装甲を剛体ごとに退避。左右5対ずつの隣接部を2節でつなぎ、単砲の左側の肘は保持位置に入る前に39°回転させる。装甲の移動は回転と並進のみ。腰帯の内側は製作時に切削し、動作中の伸縮やメッシュ差し替えを使わない。
- 腰帯は左右の基材をそれぞれ約2.93 Lくり抜き、内側の開口を広げた。外側の銘板はそのまま。4節版の張り出しに対し、左右各6節、1節104 mmの橋と軸受を試作。F1では左右が帯の中央で接続し、二丁のF145では左右それぞれの帯裏に収める。単砲では橋をつなぎ続けるので、展開後の全節を片側に格納する判定は行わない。
- F36はコアを受け取れるまで待機。F120で単砲は右手、二丁は両手の固定を待つ。試験では受領と手の信号を意図的に遅らせた。二丁で初めて中央が離れるのはF121。既存の通常機と、使い手側がもともと持つコアは維持した。

## 測定結果

[全長・接地・軸・収納範囲](755IU-LD1/dimensions.json)　／　[CUDA](755IU-LD1/cuda.json)　／　[内部の交差一覧](755IU-LD1/pairs.json)　／　[機体間の検査](../Receiver/Verification/)

| 動作 | 前の4節版の内部交差 | 今回の内部交差 | 回数または寸法 |
|---|---:|---:|---|
|コア格納|0|0|205コマ|
|装備反復|0|0|96コマ|
|単砲|126|33|145コマ、全長1,100 mm|
|二丁|125|21|145コマ、各800 mm|

交差は相対運動する骨の組数。ある組が複数コマで当たっても1組と数える。両機で節数が違う版の比較なので、件数を減少率や強度に換算しない。今回の残りはすべて連結棒または橋を含む。隣接する軸受同士の接触も数えた。F1で左の留め具・回転部とFoldL4、終端で左右の帯とFoldL0・FoldR0、途中の脛と橋などが課題。大きな装甲同士の交差は検出されなかった。軸中心の連続性は、軸受表面同士の干渉解消を保証しない。

Unity 6000.7.0f1、Built-in、RTX 5060 Ti。LE2とLR1各366姿勢、LR3は370姿勢。実際の骨行列をBlenderで三角形に戻した結果、使い手とLD1、追加金具と各VRMの表面交差は0組。手元の最大ずれは0.000109 mm未満。使い手の移動は試験用台車。追加金具同士、完全な内包、連続時間の接触、荷重は未検証。コマ間の速度変化、装甲から長く突き出すリンクも調整対象。

## 再検査と再生成

1. 既存の検証データは Python 3 で [verify.py](verify.py) を実行。実ファイルと記録のSHA、動作表の組合せ、固定待ち、寸法、交差数を検査する。
2. 試作の生成はリポジトリ直下から実行する。環境のモジュール探索先に親の LD1-fold とこのフォルダを入れ、NumPy、SciPy、Pillow、ModernGL、Clarabel、manifold3d を用意する。route.py、bridge.py、CUDA版PyTorchの solve_gpu.py、produce.py --pocket --links の順で実行する。数値計算の結果は環境に依存するので再検査を行う。計算用は .cache/wip17/detail27/fold3、VRM書き出しは従来の assembly.py と共通の .cache/wip17/detail27/round2/755IU-LD1。再生成時はこの作業用出力を更新する。
3. measure_r3.py で再読込、Armed-27/Tools/gpu.py の inspect に LD1-Study と書出先VRMを渡して頂点検査。Blenderの Tools/region_pairs.py で各クリップを再検査する。受領側の入力は Armed-27-r3/Paired の各VRMと dock.json。
4. 既存の隔離Unityの Assets/DockTrial に4機のVRM、上記JSON、LD1の gatling・twin、制御用C#と [LD1Test.cs](LD1Test.cs) を入れ、-batchmode -force-d3d11 -executeMethod LD1Test.Begin で実行する。Unityの出力先は DockResults。実骨列が残る間に Receiver/audit.py を実行する。
