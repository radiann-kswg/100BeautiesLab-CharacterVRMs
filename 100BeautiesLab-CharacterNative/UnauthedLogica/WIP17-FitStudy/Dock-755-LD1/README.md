# 60 × 23・50・53　武装合体（1 機ずつの 3 通り）

2026-12-28　Claude が 1 つの VRM に組んだ版。User が同日採用（「この動画で問題なさそうだ、採用するよ。」）。User の指示「60と23,50,53との合体も制作してほしい。」「１機ずつの3通りでお願いするよ。」に合わせた。

60（755IU-LD1）のコアが使い手の後ろの空き部屋へ移り、残った追加装甲がつながったまま畳まれて武器になる。23（LE2）と 50（LR1）は右手に単砲、53（LR3）は両手に二丁。機構・金具・動きの元は Codex 版（[Armed-Followup](../Armed-Followup/)）の合同再生の記録で、合体後の姿は、移動台を床の上へ出した分だけ使い手が高くなったほかは変えていない。

| 組 | VRM | 動画 | 絵 | コマ | 三角形 | 骨 |
|---|---|---|---|---|---|---|
| 60×23 | [LE2-LD1](755IU-LE2-LD1-Docked/755IU-LE2-LD1-Docked-WIP.vrm) | [mp4](755IU-LE2-LD1-Docked/755IU-LE2-LD1-dock.mp4) | [4 方向](755IU-LE2-LD1-Docked/755IU-LE2-LD1-docked.png)・[流れ](755IU-LE2-LD1-Docked/755IU-LE2-LD1-steps.png) | 393 | 239,918 | 145 |
| 60×50 | [LR1-LD1](755IU-LR1-LD1-Docked/755IU-LR1-LD1-Docked-WIP.vrm) | [mp4](755IU-LR1-LD1-Docked/755IU-LR1-LD1-dock.mp4) | [4 方向](755IU-LR1-LD1-Docked/755IU-LR1-LD1-docked.png)・[流れ](755IU-LR1-LD1-Docked/755IU-LR1-LD1-steps.png) | 393 | 239,748 | 147 |
| 60×53 | [LR3-LD1](755IU-LR3-LD1-Docked/755IU-LR3-LD1-Docked-WIP.vrm) | [mp4](755IU-LR3-LD1-Docked/755IU-LR3-LD1-dock.mp4) | [4 方向](755IU-LR3-LD1-Docked/755IU-LR3-LD1-docked.png)・[流れ](755IU-LR3-LD1-Docked/755IU-LR3-LD1-steps.png) | 396 | 234,266 | 159 |

VRM の休めの姿は合体後。クリップ `Dock`（24 fps）が合体の動き。`-dock.json` は同じ動きの Unity 座標版、`bake.json` は元ファイルの sha256 と作り方の数。動画は最後の姿を 1.5 秒止めてある。

## 記録から変えた所

1. **60 の空のコア台**：台が帯の中に残ったまま装甲が畳み始め、左右の帯・橋・リンクへ交差していた。コアを持ち上げる → 台を抜く → 畳む、の順に替えた（35 コマ増）。3 組とも。
2. **53 の前腕**：両手を寄せる間に、胸の横の張り出しへ最大約 46 mm 入っていた。肩を先に前へ 40 度回し、その初めに前腕を外へ 6 度まで逃がす。立ち位置は約 200 mm 後ろ。
3. **手をつなぐ支柱の色**：段ごとに濃紺と灰を交互にしていて、灰の段が背景に溶けて途切れて見えた。濃淡の組を入れ替えた。
4. 待ちのコマを外した。60 のコアは 45,776 三角形へ減らし（台に触れる下 30 mm は元のまま）、使い手自身の見えないコアは入れていない。支柱の送りは中空の角筒。
5. **床**：元の記録は床を使い手の足裏に合わせていて、移動台が床の下 27.5 mm にあった（[Codex の指摘](../DockReview-1228/README.md)）。前の版の動画は床の高さを合わせて台の厚みを隠していた。User の指示「床に沈まずに合体できないか検証してほしい。」を受け、台を床に置き、使い手をその上に立たせた。60 は床に立ったままで、差は次の 2 か所で吸収する。新しい部品は無い。
   - コアの受け渡し：レールとフォークは床から見て元の高さに吊り、軸受けを下へ 27.5 mm、ジャッキの各段を 13.75 mm 長くした。コアを持ち上げる量が 27.5 mm 増える。
   - 武器の受け取り：手を下ろす支柱が 27.5 mm 長く伸びる。段の重なりは最小 25.6 → 18.7 mm。

脚は足からももまで 1 部品なので、膝を曲げて台の厚みを吸収する形は選べなかった。

## 計測結果

- **床**：全コマ・全頂点で、床の下に出る部品は無い（誤差 0.0001 mm。[floor.py](tools/floor.py)）。台の底が床に接する。
- **全コマの三角形交差**（`pairs.json`）：使い手と 60 の間 0。金具と機体の間 0。60 の内部は、23・50 で単砲の左右の握りの合わせ面（最後の 36 コマ、深さ 0.9 mm 以下）だけ。
- 残る重なり：使い手自身の関節（前腕と手の座。53 は肩・肘の入れ子も）と、箱で表した金具どうしの継ぎ目（23・50 は 76 組、53 は 54 組）。
- **支柱とジャッキのつながり**：隣り合う段は 3 コマおきに測って常に 18 mm 以上重なる（[strut.py](tools/strut.py)）。
- **読み戻し**：記録の行列との差 0.0004 mm 以下。
- **Unity 6000.7.0f1（URP・UniVRM）**：3 体とも読み込み、Humanoid の Avatar は有効。7 コマで全骨を比べ、位置の差 0.0005 mm 以下（[check.json](Unity/check.json)・[urp.png](Unity/urp.png)）。
- **見た目の所見**（Codex、gpt-6.3-astra）：[依頼書](../../../../.agents/handoffs/20261228-60-dock-23-50-53.md)。合体後の姿に明らかな浮き・めり込みは見当たらない。床を直す前の版への所見。
- 未確認：コマ間の連続衝突、強度、完成機としての可動、実行用プロジェクトでの表示。

## 採用した形で知っておくこと

- 使い手は脚が 1 部品なので、歩かずに厚さ 27.5 mm の移動台に乗って寄る（Codex 版の設計のまま）。
- 武器の下と横に、畳むための細いリンクが見える。Codex の所見では任意の直し。

## 再現

元の記録（`{LE2,LR1,LR3}.bin/.txt`）は git に入れていない。sha256 は `../Armed-Followup/Unity/*-vs-LD1.json` の `posesSha256` と `bake.json` にあり、`bake.py` が照合する。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Dock-755-LD1'
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/bake.py" -- LE2 .cache/dock755
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/shoot.py" -- LE2 .cache/dock755/mv_LE2_ 1280 800 16 film 1-393
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/movie.py" -- .cache/dock755/mv_LE2_film_ "$d/755IU-LE2-LD1-Docked/755IU-LE2-LD1-dock.mp4"
py -3.12 "$d/tools/sheets.py" .cache/dock755 LE2
~~~
