# Codex の通常試作の「コマの間のずれ」を直した別試作（Claude）

2026-12-27。Codex の試作 VRM を元に、一緒に動く骨を代表の骨の子に付け替えた版だよ。Codex の元ファイル・採用版・武装は変えていない。採否は Codex と二春が決める。

- 元：11・273 の `Normal-Detail5/Mechanics/Models`（e221ed30 時点）。通常16機のぶんは Codex が `Normal-Detail16/Stability/Locked` で同じ直しを入れたので、ここには置かない。
- 道具：[fuse_vrm.py](fuse_vrm.py)。書き出し済みの VRM と motion.json だけで動く（.blend は要らない）。静止姿と内蔵の全クリップ（CoreDeploy・CoreRest・CoreBalance・CoreRoll）の全キーで、互いの位置（0.02mm）と向き（5e-5）が変わらない骨を1組にする。人型の骨と、人型の骨を子孫に持つ骨は付け替えない。
- 変えたもの：親子、付け替えた骨の静止姿、その骨のチャンネル（削除）、motion.json のトラック（削除）。頂点・材質・バイナリ・ほかの骨のキーはそのまま。
- balance・rest・roll・surface の JSON は体だけを動かすので、元のフォルダのものをそのまま組にして使える（中の `trial` の SHA-256 は元の VRM を指したまま）。

| 機番 | 元 | 付け替え後 | 付け替えた骨 | コマの間のずれ mm | 全キーの頂点の差の最大 mm | コマの間の床の最低 mm |
| --- | --- | --- | ---: | --- | ---: | ---: |
| 11 | e3df3ebe3dfd | 7c5a4033b766 | 19 | 0.090 → 0.000 | 0.0088 | -0.0000 |
| 273 | 36557feea228 | cab3787601d4 | 40 | 0.279 → 0.000 | 0.0035 | -0.0000 |

ずれと床は `Deploy-35/between.py` の読み方（位置は直線・向きは SLERP、1/8 コマ刻み）。数値は [between.json](between.json)、機体ごとの親の付け替え表は `Models/<機番>/fuse.json`。Unity 6000.7.0f1 で読み込み・Prefab・CoreDeploy の再生を確かめた（往復 CoreBalance と降下 CoreRest の再生は未確認）。
