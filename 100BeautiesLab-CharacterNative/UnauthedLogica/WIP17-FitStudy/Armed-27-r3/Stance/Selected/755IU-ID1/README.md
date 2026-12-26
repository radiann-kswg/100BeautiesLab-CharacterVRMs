# 755IU.ID1（141）　左右各1条の履帯で走る武装姿

[VRM](755IU-ID1-Armored-WIP.vrm) ／ [編集用Blender原本](755IU-ID1-Armored-jointed.blend) ／ [Unityで撮影した1周](../Validation/ID1-drive.mp4) ／ [四脚案との比較](../../TankID1/README.md)

採用した B 甲板と左右の長い履帯。通常姿は従来の四脚。上面の前端から後端まで3,124 mm、全高1,510 mm。230,948三角形、34材質、208骨。VRM 1.0 の人型ボーンを含む従来の40骨を維持。旧脚のメッシュは外し、走行用に168骨を追加した。複数の骨を使う22メッシュでも各頂点は1本の骨に重み1で固定した。三角形内で骨をまたがない。

| Unity の選択 | VRM 内の動作 | 再生データ | 見る部分 |
|---|---|---|---|
| CoreTray | CoreTray | [tray](755IU-ID1-Armored-tray.json) | F1〜205。背面扉が開き、台が584 mm引き出されて元に戻る |
| ArmsCycle | TurretCycle | [cycle](755IU-ID1-Armored-cycle.json) と [lights](755IU-ID1-Armored-lights.json) | F1〜480。2列×5台の起立、数字と4か所の光を同期。点灯が最大角より11コマ早い |
| TrackDrive | TrackDrive | [drive](755IU-ID1-Armored-drive.json) | F1〜289。24 fpsで1周12秒。繰り返し時は重複する終端を省きF288からF1へ戻る |

Unity では [StanceMotion](../StanceMotion.cs) を読み込んだ VRM のルートへ追加し、4ファイルを同名の欄に割り当てる。走行を選ぶと起立台と表示は F1 の状態に戻る。各動作を個別に観察する。一般の VRM ビューアは埋め込み動作を自動再生しない場合がある。

## 走行の確認

片側72枚の踏板とピンを同じ剛体にし、前後の大径輪、転輪7個、上側の案内輪3個を回転させた。上側が前へ、接地側が後ろへ送られる。曲線から接地する際、滑り止めの端が先に床に着く分を支点の高さで補正した。外側の橙の軸蓋は固定で、4入力は引き続き中央の発光面で示す。4か所の発光テクスチャ座標は元のVRMと一致する。

- [キーと中間の計577姿勢](drive-proof.json) で左右各72枚を検査。踏板間の分離幅は13.37 mm以上、上部ガードとの鉛直方向の空きは5.97 mm以上。床への沈みは0.001 mm未満。毎コマ片側23枚以上が接地する。床、近接する踏板、ガードを確認した値であり、走行装置全体の連続衝突判定ではない。
- [Blender読戻し](blend-proof.json) はキーと、走行を評価した9姿勢の頂点を検査。[コアと起立台の交差検査](pairs.json) では動きが異なる骨同士をコマごとに調べた。
- 走行は車体をその場に置く試作。帯の内側は一様な固定面で、踏板・ピンと輪が動く。車輪はループを閉じる近似回転。前進移動、左右の独立操舵、懸架や地形への追随、滑りのない力学計算は含まない。

## 再生成

リポジトリ直下から実行。元版を維持するため、同名の編集原本やVRMを残す場合は別の作業コピーを使う。

```powershell
$q = "100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27-r3/Stance/Selected"
python -B "$q/tools/tank.py"
python -B "$q/tools/drive_check.py"
blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$q/tools/tank_blend.py"
blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$q/tools/tank_pairs.py"
```
