# 通常6機の、背面扉・ふた・手のリンク棒の通り道をふくらませる試作（Claude）

2026-12-27。元は [../Models](../Models)（短い退避の試作）。道具は [../../Clear-755/retime.py](../../Clear-755/retime.py) の「=b」で、`SRC=Clear-6/Models OUT=Clear-6/Bump/Models` を付けて回した。時期はそのまま、動いている間だけ親から見て x・y・z の ± に 4〜24mm ふくらませる（sin² の山。F1・F88〜118・F205 は元のまま、復路は対称）。床を割る候補と、初めから終わりまで触れている組が離れる候補は採らない。頂点・材質・親子は同じ。採否は二春が決める。

| 機番 | 元 | 試作 | 途中だけ当たる組 | その延べ件数（1/4 コマ刻み・GPU） | 当たらなくなった組 | 新しい相手と当たる組（延べ） | 触れ続ける組／離れた組 |
| --- | --- | --- | --- | --- | ---: | --- | --- |
| 00 | 563766bb05cd | d896746118a0 | 406 → 400 | 13,292 → 8,084（39%減） | 7 | 1（6） | 228／0 |
| 07 | 37323178d116 | e8102ef0a793 | 275 → 273 | 8,227 → 7,236（12%減） | 2 | 0（0） | 192／0 |
| 14 | 835d4367b7eb | 746fa7c01e0f | 247 → 241 | 11,729 → 9,584（18%減） | 8 | 2（212） | 172／0 |
| 20 | 1414a18fe1ac | 382c7a2ac660 | 377 → 370 | 12,870 → 10,340（20%減） | 16 | 9（236） | 183／0 |
| 112 | bc52d2a948fd | fa9b7c29c1c9 | 401 → 402 | 13,359 → 8,636（35%減） | 2 | 3（94） | 225／0 |
| 225 | 546c93c19b1a | f95a7693bc3b | 266 → 263 | 7,292 → 5,410（26%減） | 8 | 5（266） | 206／0 |

- 新しい相手との当たりは延べ件数に含む。一覧は各 `retime.json` の `new_pairs`。
- コマの間（1/8 刻み）の床は −0.0001mm 以上、一緒に動く骨のずれ 0（[between.json](between.json)）。
- Unity 6000.7.0f1：読み込みと Prefab は bad 0、再生は6機とも床 0.00・半径 174.30〜174.97mm・身長は DB 値、error CS 0。

ふくらませた骨と量（親から見た x, y, z）：

- **00**：Door carriage L [0, 0, 24]mm、Door carriage R [0, 0, 24]mm、Door hinge L [0, 0, -4]mm、Door hinge R [0, 0, -4]mm、Door A L [0, 0, -4]mm、Door A R [0, 0, -4]mm、Gate R [-4, 0, 0]mm、Gate L [4, 0, 0]mm、Lid L [-16, 0, 0]mm、Lid R [16, 0, 0]mm、Link hand L1 rod [0, 0, -4]mm
- **07**：Door carriage L [0, 0, 24]mm、Door carriage R [0, 0, 24]mm、Door A L [0, -4, 0]mm、Door A R [0, -4, 0]mm、Lid L [0, 0, 8]mm、Lid R [0, 0, 8]mm、Link hand L1 rod [0, 0, -4]mm、Link hand R1 rod [0, 0, -4]mm
- **14**：Door carriage L [0, 0, 8]mm、Door carriage R [0, 0, 8]mm、Door hinge L [0, 0, -4]mm、Door hinge R [0, 0, -4]mm、Door A L [0, 0, -4]mm、Door A R [0, 0, -4]mm、Lid L [-24, 0, 0]mm、Lid R [24, 0, 0]mm、Link hand L1 rod [12, 0, 0]mm、Link hand R1 rod [-12, 0, 0]mm
- **20**：Door carriage L [0, 0, 8]mm、Door carriage R [0, 0, 8]mm、Door hinge L [0, 0, -4]mm、Door hinge R [0, 0, -4]mm、Door A L [0, 0, -4]mm、Door A R [0, 0, -4]mm、Gate R [-4, 0, 0]mm、Lid L [-24, 0, 0]mm、Lid R [24, 0, 0]mm、Lid L2 [0, 0, -4]mm、Link hand L1 rod [12, 0, 0]mm、Link hand R1 rod [-12, 0, 0]mm
- **112**：Door carriage L [0, 0, 16]mm、Door carriage R [0, 0, 24]mm、Door hinge L [0, 0, -4]mm、Door hinge R [0, 0, -4]mm、Door A L [0, 0, -4]mm、Door A R [0, 0, -4]mm、Lid L [0, 24, 0]mm、Lid R [0, 24, 0]mm、Link hand L1 rod [12, 0, 0]mm、Link hand R1 rod [-12, 0, 0]mm
- **225**：Door carriage L [0, 0, 12]mm、Door carriage R [0, 0, 24]mm、Door A R [0, -4, 0]mm、Gate R [-4, 0, 0]mm、Lid L [0, 24, 0]mm、Lid R [0, 24, 0]mm、Lid L2 [-24, 0, 0]mm、Lid R2 [24, 0, 0]mm、Link hand L1 rod [12, 0, 0]mm、Link hand R1 rod [-12, 0, 0]mm

扉の腕が側面外装を通り抜ける所は、まだ残っている。外装側に逃げを作るか扉の動かし方を変えるかは、形の決め事なのでここでは触っていない。
