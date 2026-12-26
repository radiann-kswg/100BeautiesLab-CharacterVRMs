# 89 B と189 Aの武装試作

[89 B の VRM 撮影](7274IS89/ports.png)　／　[189 A の VRM 撮影](7274IS189/ports.png)　／　[採用前の比較](../Ports/README.md)

| 機体 | 幅 × 全高 × 奥行き（mm） | 三角形 | 材質 | 骨 | 着座を確認した部品 |
|---|---|---:|---:|---:|---:|
| [89 B](7274IS89/) | 2170 × 1540 × 1829.808 | 249896 | 24 | 40 | 133 |
| [189 A](7274IS189/) | 1542 × 1540.3 × 1319 | 249817 | 22 | 32 | 151 |

89 B は16口を一つの白枠で囲み、肩の上辺を後ろに長く伸ばした。左右の頬の各3本の短い斜線は、裏に1枚ずつ受けを加えて取り付けた。胴、扉、コア、トレーと搬出経路はVRM座標の前方（+Z）へ210 mm平行移動。脚先は外に各200 mm、前脚は前方225 mm、後脚は後方135 mm移した。頭と脚の付け根からの位置を骨と逆バインド行列に反映した。

189 A は脚と胴の位置を維持し、戸の各段の外側に短い固定受けを設けた。前後の車輪の間と、銘板の周囲を空けた。

2機とも r3 Axis の材質、機番、刻印、骨の親子関係、コア、再生キーを維持。静止比較で使用した不可視面の削除は行わず、軸受けの円周を28分割から16分割、189のハブを径に応じて24または16分割とした。両端と面取りは残した。全頂点は1本の骨に重み1で固定した。

## 確認範囲

- 各機の `ports.json` に入力・出力と同梱の `cycle`、`lights`、`tray` 各JSONの SHA-256 を記録した。埋め込みクリップの全キーを比較し、3種の再生用JSONは元のファイルをそのまま使用した。動作はローカル座標のままなので、コアの210 mm前進を再生側で足す必要はない。
- `check.json` は Blender 5.3.1 で保存後に開き直した編集用原本とVRMの比較。全三角形の頂点位置の最大差は0.00006 mm以下、支点は0.000008 mm以下。2アクションと各骨の重みを確認した。
- `seats.json` は静止状態の取付検査。追加部と移設した銘板が同一骨の既存部品に接合していることを表面交差の連鎖で確認した。刻印の面は同じ銘板との0.002 mm以内の継ぎ目も接合として数えた。
- `pairs.json` はVRMを直接読んだBlenderの表面交差検査。CoreTray 205コマと ArmsCycle 96コマを別々に調べた。相対運動する骨の組は89が159組と424組、189が119組と180組。両機とも交差0組。同じ骨の内部、完全な包含、コマ間、クリップ同時再生は検査範囲外。
- `view.json` は RTX 5060 Ti で全形を収めて測った輪郭の一致度。VRMと選定時の静止三角形を1260 px角、2490 mm幅で正面・側面・斜めから投影した。各方向のIoUは0.99992以上。`ports.png` はVRMの形状を簡易照明で撮影した。あわせて胴、コア、トレー、スライド、左右の扉と各装備の全コマの支点軌跡を照合した。89は210 mmの前進を差し引き、両機とも元の軌跡との差は0.001 mm未満。

## 再現

このフォルダで Blender 5.3.1、Python 3.12、NumPy、SciPy、ModernGL、glcontext、Pillow を使う。VRMと再生JSONは試作フォルダ内に再出力される。編集原本の既存ファイルは `--make` が上書きを拒否し、`--rebuild` は記録したハッシュと一致する場合のみ再出力する。

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$opts = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t','1')
blender @opts -P tools/ports_blend.py -- --extract
python -B tools/ports.py
blender @opts -P tools/ports_blend.py -- --make
blender @opts -P tools/ports_blend.py -- --check
blender @opts -P tools/ports_seats.py
foreach ($id in '7274IS89','7274IS189') {
    blender @opts -P ../../../../Tools/region_pairs.py -- "$id/$id-Armored-WIP.vrm" "$id/pairs.json"
}
python -B tools/ports_view.py
```
