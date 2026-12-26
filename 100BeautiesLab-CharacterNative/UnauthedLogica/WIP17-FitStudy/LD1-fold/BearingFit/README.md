# チェティラッシレ　武装姿のリンクと球面軸受け

[試作VRMと対応する動作データ](755IU-LD1/) · [軸受けの拡大](bearings.png) · [単砲・LE2](Unity/LE2-145.png) · [単砲・LR1](Unity/LR1-145.png) · [二丁・LR3](Unity/LR3-145.png)

ClaudeClear を基にした比較用の別版。今回の対象4組は、単砲と二丁の両方で検査した全時点で表面交差が消えた。左腰帯と橋の既存の交差が残るため、完成扱いと本体への配置は保留している。

## 変形の変更点

| 調整した組 | 経路と支持 |
|---|---|
| FoldR0_0 × ShinR | 右グリップから脛までの取付点と中間軸の通り道を変え、脛の近くでリンクが内側に入るのを避けた。 |
| FoldL0_0 × BeltL | 左グリップの相手を脛から左留め具に変更。脛と帯は FoldL1 でつなぐ。二丁で橋が戻る間は FoldL2 の肘も退避させる。 |
| FoldR3_1 × LatchR | 右留め具の上側と回転部を結ぶ軸の位置を調整。単砲の F76〜85 は右回転部と子部品を一緒に逃がす。最大は F80〜81 で glTF 座標の Y +250、Z −75 mm。 |
| FoldR3_1 × FoldR4_0 | 回転部を支えるリンクと隣のフードのリンクを別々の経路に通す。肘の位置を各二節の長さから計算し、軸の向きを前後の姿勢に沿わせた。 |

FoldL0・L3・L4・R0・R2・R3 の両端12か所に、半径3.30 mmの球、首、受け面、固定台を設けた。受け面の設計半径は3.62 mm。軸の振れに応じて受けの角度を17°・31°・53°に分けた。詳細は [candidate.json](candidate.json) の mounts に収録。色は既存材質を使い、外装418点、コアの受渡し、装備動作を維持した。86骨、11材質、249,968三角形。機構は回転と並進のみで動き、再生中にリンクの長さや部品の形を変えない。

![VRMから描画した球面軸受け](bearings.png)

## Unityでの再生

[Receiver の再生手順](../Receiver/README.md)に沿って、LD1 はこのフォルダの **VRM と同じ版の JSON** を組で使う。使い手には LE2 と LR1 は [Stance/Selected](../../Armed-27-r3/Stance/Selected/)、LR3 は [Paired](../../Armed-27-r3/Paired/) の武装VRMと各 dock.json を使う。単体でVRMを開くだけでは受領の判定は動かない。

- 合同再生は [LD1Docking.cs](../Receiver/LD1Docking.cs) と [GripGate.cs](../GripGate.cs) を使う。24 fps、F1〜145、待ち時間を除き6秒。単砲は gatling、二丁は twin を割り当てる。
- F36 でコアを引き渡し、受領と手の固定を待つ。F120 で固定の連続成立を確認する。LE2・LR1 は右手で単砲を保持し、腰帯内側の橋を残す。LR3 は両手の固定が揃ってから F121 で分離を始める。
- 検証環境は隔離した Unity 6000.7.0f1 の Play Mode、Built-in、Direct3D 11、GeForce RTX 5060 Ti。[LD1Test](../Clearance/LD1Test.cs) の待機・再開・固定を含む実骨記録を [audit.py](../Receiver/audit.py) で再検査した。使い手とLD1の間、追加金物と各機の間で、全1,102姿勢に表面交差なし。手首位置の最大誤差は0.000109 mm以内。

| 使い手と記録 | 姿勢数 | 受渡し | 固定 | 終了 |
|---|---:|---|---|---|
| [LE2](Unity/LE2-vs-LD1.json) | 366 | [F36](Unity/LE2-36.png) | [F120](Unity/LE2-120.png) | [F145](Unity/LE2-145.png) |
| [LR1](Unity/LR1-vs-LD1.json) | 366 | [F36](Unity/LR1-36.png) | [F120](Unity/LR1-120.png) | [F145](Unity/LR1-145.png) |
| [LR3](Unity/LR3-vs-LD1.json) | 370 | [F36](Unity/LR3-36.png) | [F120](Unity/LR3-120.png) | [F145](Unity/LR3-145.png) |

Unity では整数コマの JSON を使う。URP 用 MToon10 が非対応という警告があり、今回の撮影は Built-in で実施した。URP 表示と使い手を含むコマ間の接触は未確認。

## VRMの読み戻しと範囲

- [readback.json](readback.json) で原本、各動作、骨、整数コマの対応を照合。VRM 内のリンクは1コマ16分割、単砲の右回転部の並進と FoldR3 の2骨は128分割。256分割での関節中心のずれは単砲最大0.022148 mm、二丁最大0.012972 mm。
- [surfaces.json](surfaces.json) は両動作の F1〜145 をそれぞれ64分割で9,217姿勢。リンク、取付部、回転部を含む2,018組を照合した。[detail.json](detail.json) は F69〜70・73〜75・78〜82・86〜87・102〜103・119〜120・127〜129 を512分割で各6,151姿勢。上記4組を含む8組を再検査した。どちらも該当範囲で表面交差なし。
- 左腰帯は F49〜53・62〜63・86〜87 を16分割で別に確認。BeltL と単砲の BridgeL0〜3・ClevisL1・3 の6組、二丁の BridgeL0・5 の2組に交差を検出。[ClaudeClear](belt-before.json) と[本試作](belt.json)で検出した組と時刻は同じ。橋が帯裏を通る断面は引き続き確認が必要。
- 三角面の離散検査であり、完全な内包、同一剛体内や同じリンク内の接合、全時刻の無干渉、実物の保持強度は保証しない。右回転部の大きな退避は横からも見た目を確認したい。

## 再現

リポジトリ直下から実行する。原本は [ClaudeClear](../ClaudeClear/) の SHA-256 先頭 b728a65e061f。Python 3.12 と NumPy・SciPy、表面検査には Blender 5.3.1 を使った。build.py はこの試作の出力だけを書き直す。settings.json は取付点、長さ、動作ごとの肘の角度を保持している。既存記録との照合だけなら最後の verify.py を実行する。

```powershell
$bf = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/LD1-fold/BearingFit'
python -B "$bf/build.py"
$opts = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t','2','-P',"$bf/check.py",'--')
blender @opts 64 "$bf/surfaces.json"
blender @opts 512 "$bf/detail.json" --local
blender @opts 16 "$bf/belt-before.json" --belt --original
blender @opts 16 "$bf/belt.json" --belt
python -B "$bf/verify.py" --all
```

verify.py は Unity を起動せず、保存した3機の実行記録と VRM・JSON・制御コードのハッシュを突き合わせる。モデルや制御を改稿した場合は Receiver の手順で Unity 計測と実骨の表面検査をやり直す。拡大図の再作成には [preview.py](preview.py) と ModernGL・Pillow を使う。