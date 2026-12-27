# アリス × ルッカ　武装合体 90°版　歩いて寄る前半つき

2026-12-27　Claude が組み合わせた版。監修前。User の同日の指示「前半のルッカの動作は2枚目、アリスの動作と後半の動作は1枚目が好みだな。」（1 枚目＝[Codex の 90°版](../Dock90-181-182/README.md)、2 枚目＝[Claude の別案](../Dock90-181-182-Boom/README.md)）に合わせた。

- 機構・金具・F56 以降の動き・刃とガトリングの動作は Codex 版（[pitch.py](../Dock90-181-182/tools/pitch.py)）のまま。行列が同じことを [tools/walk.py](tools/walk.py) の `demo()` が毎回確かめる。
- F1〜44 に、ルッカが 460 mm 後ろから対角の 2 脚ずつ 4 歩で寄る動きを足した（歩行は Claude 別案の `stance()`）。F44〜56 で元の立ち姿へ戻り、Codex 版のピンが入る。その間にアリスの背の二節リンクが伸びるのは Codex 版と同じ。

| 成果物 | 内容 |
|---|---|
| [7274IS181-182-Docked-WIP.vrm](7274IS181-182-Docked-WIP.vrm) | 合体 VRM。クリップ Dock（205）・GunCycle（96）・BladeCycle（96）。132,664 三角形、68 骨、323 メッシュ |
| -dock.json・-cycle.json・-blades.json | Unity 座標の外部 JSON。Codex 版の [Dock90Player.cs](../Dock90-181-182/Unity/Dock90Player.cs) で同じように使える形式 |
| [7274IS181-182-Dock90.mp4](7274IS181-182-Dock90.mp4)・[steps.png](steps.png)・[docked.png](docked.png) | 301 コマの動画（合体 205 ＋ 連動 96）、12 コマの流れ、合体後の 4 方向。Cycles / OptiX |
| [pairs.json](pairs.json) | 全コマの三角形交差 |

## 計測結果

- Dock 205 コマ × 1,414 組：181 とルッカの間、金具との間の交差は 0。Codex 版に無くてこの版にあるのは 1 組で、歩く間にルッカの左前脚の配管（Service leftUpperArm 134）が自分の胴の Frame に F11〜42 のうち 8 コマ、最大 14 三角形触れる。残り 12 組は Codex 版と同じ、ルッカ元来の関節の重なり。
- GunCycle 96 コマ：交差 0。BladeCycle 96 コマ：Codex 版と同じ 12 組（ルッカ内部）。
- 床：歩行中の F1〜56 を 6 コマおきに測り、最低点は 0 mm（誤差 0.05 mm 未満）。
- 未確認：Unity での再生（Codex 版は確認済みだが、この版では回していない）、1/4 コマ補間の検査、コマ間の連続衝突、強度。

## 再現

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Dock90-181-182-Walk'
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/walk.py" -- export
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/walk.py" -- hits 3 21 44 56 205
& $b -b --factory-startup -P "$d/tools/render.py" -- .cache/dock90walk/x 1280 800 8 action 1-301
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/movie.py"
~~~
