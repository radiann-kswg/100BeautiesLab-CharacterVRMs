# 284・285 の合体動画　181・182 の合体動画に質感をそろえた版

2026-12-30　User の指示「7274IS284と7274IS285の合体シーン動画を7274IS181と7274IS182の合体シーン動画に質感を合わせてほしい。」で Claude が撮り直した。VRM・動き・構図は変えていない。

| 項目 | 前の版 | この版（181・182 と同じ） |
|---|---|---|
| 描画 | Blender Workbench（平たい色＋輪郭線） | Cycles / OptiX 8 サンプル、AgX |
| 照明・床・背景 | 単色の水色、床なし | [shoot.py](../Dock-181-182/tools/shoot.py) の 4 灯と紺の床。灯は画面の幅とカメラの向きに合わせて動かす |
| 材質 | 表示色だけ | 装甲・骨組・鋼・ゴム・入力の 5 材質は、181・182 の VRM の色・金属感・粗さで描く。残りは 284・285 の VRM の値。発光も VRM の既定値 |

- 元の VRM は `Assets/.../Docked/7274IS284-285/7274IS284-285-Docked-WIP.vrm`（クリップ Dock 241 コマ）。材質の差し替えは動画の中だけで、VRM には書き込まない。
- 仰角が 181・182 より低く（9 度）、遠くの床が広く写って暗くなるので、遠くの床だけ色を 1.45 倍にした（`film.py` の `FAR`）。それでも背景の上半分は基準よりやや暗い。
- 1080 四方・24 fps・480 コマ（合体 241 コマ＋逆順の分離）。CreationsDB には `tools/compress-media.mjs` で軽くしたものを置く。MP4 はここには入れない。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Dock-284-285-Film/tools'
& $b -b -t 2 --factory-startup --python-exit-code 1 -P "$d/film.py" -- .cache/dock284film/f 1-241
py "$d/movie.py" .cache/dock284film/f .cache/dock284film/new.mp4
~~~
