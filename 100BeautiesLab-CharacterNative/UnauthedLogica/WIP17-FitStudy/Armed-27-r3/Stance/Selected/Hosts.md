# 755IU 受け手の武装姿　LE2 B・LR1 A

[静止比較](../Hosts/) の肩・背面・眉・腰・脚を [Paired r3](../../Paired/) に組み込んだ試作。機番別フォルダ内の VRM と同じ接頭辞の cycle・dock・lights・tray の JSON が再生用。4本の JSON、埋込アニメーション、既存材質、発光設定は r3 から維持した。編集用の jointed.blend は別途、[Paired の原本](../../Blender/Paired/) に同じ外装を載せたもの。

| 武装姿 | 幅×高さ×奥行 mm | 三角形 | 材質 | 追加剛体部品 |
| --- | --- | ---: | ---: | ---: |
| [LE2 B](755IU-LE2/) | 1782 × 1510 × 1540.645 | 236,898 | 22 | 112 |
| [LR1 A](755IU-LR1/) | 1806 × 1510 × 1395.645 | 238,064 | 22 | 104 |

- LE2 は左右の脚をそれぞれ 113 mm 外へ移し、前方 +Z に対して左を −45 mm、右を +111 mm ずらした。上脚から足先までの静止骨、逆バインド、既存の脚表面も同期。肩の留め具は頭の位置を保って奥行を 23 mm から 49・59 mm に延長し、外装に接続した。
- LR1 は静止案のままだと左後方の可動枝と左肩が 96 コマ中 35 コマで交差した。輪郭の前縁を保ち、左右の基部にある固定装甲の厚さを 126 mm から 110 mm に詰めた。
- Blender 5.3.1 で保存後の原本を開き直し、ウェイト、骨の静止位置、全キー、各動作 5 姿勢で追加部品を照合した。位置差は最大 0.00018 mm。追加部品はすべて基体まで直接または他の部品を通して表面の接点がつながった。構造強度の評価は含まない。
- RTX 5060 Ti で両機の全頂点を 24 fps の CoreTray 205、ArmsCycle 96、GuestDock 145 コマにわたって検査した。各動作の復帰差と床の変動は 0 mm。Blender で相対運動のある骨同士の表面交差は 0 組。骨内、一定の相対位置にある組、完全内包、コマ間はこの検査の対象外。
- LD1 は [Swivel の旧 Unity 合同再生記録](../../../LD1-fold/Swivel/Unity/) の各 366 姿勢を Blender で新しい受け手に再投影した。両機とも LD1 との交差、受け具 44 点との交差、追加・移動部品と右腕の交差は 0 組。既存の胸と右上腕・右前腕は両機とも全姿勢で表面の重なりがあり、元版と同じだった。新しい組み合わせの Unity 合同再生はこの記録に含めていない。

## 再現

リポジトリ直下から実行する。Python には NumPy、Pillow、ModernGL、GPU 検査には CUDA 対応 PyTorch を使用。Blender の処理には `-b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 -t 2 -P` を付ける。出力はこの試作フォルダの該当ファイルを更新する。

1. [hostbuild.py](tools/hostbuild.py) を Python で実行。比較図の元 VRM の SHA-256、寸法、面数、剛体ウェイトを確認し、VRM と再生 JSON、assemblies.json を書き出す。
2. [hostblend.py](tools/hostblend.py) を Blender で実行。原本と blend-proof.json を書き出す。
3. [hostcuda.py](tools/hostcuda.py) を CUDA 環境で実行し cuda.json を作る。[region_pairs.py](../../../../Tools/region_pairs.py) を Blender で機体ごとに `-- <VRM> <機体フォルダ>/pairs.json` 付きで実行。
4. [hostdock.py](tools/hostdock.py) を Blender で実行し pickup.json を作る。元の隔離プロジェクト `.cache/wip17/Unity` の DockResults と Assets/DockTrial が必要。記録、基体、LD1 のハッシュが異なる場合は停止する。
