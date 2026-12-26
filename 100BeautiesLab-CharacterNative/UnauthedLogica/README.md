# アンオースドロジカ：7274オートマトンと755IU

2026-12-26 の作者の指示（10:29・10:30・10:34 JST）で、置き場を系列と姿で分けた。

| 置き場 | 中身 |
| --- | --- |
| `Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/<系列>/<Normal か Armed>/<機番>/` | 最新の VRM、動きの JSON、プレハブ |
| このフォルダの `<系列>/<Normal か Armed>/<機番>/` | 最新の Blender 原本 |
| このフォルダの `WIP09`〜`WIP17-*` | 制作の記録と検査の道具。場所は変えていない。Codex と Claude の作業もここで続ける |

系列は `7274Automatons`（22機）と `755IUAutomatons`（5機）。機番は `7274IS00` や `755IU-LD1` の形。ファイル名は、通常姿が `<機番>-*`、武装姿が `<機番>-Armored-*`。どのファイルをどの WIP から持ってきたかと、そのハッシュは [models.json](models.json) にある。

- LD1 の武装姿は、足したレールまで合わせた原本が無い。`-Armored-jointed.blend` が基本形、`-Armored-fittings.blend` が足した部品。ほかの26機は1つの原本に全部入っている
- 20・280・112・30・27 は交差を直した版（`Armed-27-r2`）、00・07・14・124・89・189・82・225・06・LE2・LR1・ID1 は作者がラフを選んで作り直した版（`Armed-27-r3/Stance/Selected`）、LD1 を除く残りの9機は軸受・止め・合図を足した版（`Armed-27-r3`）。`.blend` も同じ版
- 前の置き場 `7274Automata/` にあった版は git の履歴から取り出せる
- VRM は全部 WIP。残っている作業は [Armed-27](WIP17-FitStudy/Armed-27/README.md) と [DESIGN.md](WIP17-Units10/DESIGN.md) を見る

## Unity で見る

- 通常姿は `<機番>-cycle.prefab` をシーンに置いて再生する（`AutomatonDeployment`）
- 武装姿は `<機番>-Armored-cycle.prefab` を置いて再生する（`ArmedMotion`）。Sequence で、コアの出し入れ、武装の動作、受け入れ（LE2・LR1・LR3）、変形（LD1）、履帯の走行 TrackDrive（ID1）を選ぶ
- `Tools > 100BtysLabVRM > Review` では、再生しなくても27機の両方の姿を見られる。武装姿で見られるのはコアの出し入れだけ

## 新しい版に入れ替える

WIP で新しい版ができたら、リポジトリの一番上で `python 100BeautiesLab-CharacterNative/UnauthedLogica/Tools/place.py` を動かす。置き場が変わる機体は、先に `place.py` の元の場所を直す。JSON の数が変わったときは、`Tools/LayoutBuild.cs.txt` を `.cs` にして Editor フォルダへ置き、Unity の `-executeMethod LayoutBuild.Run` でプレハブを作り直す。
