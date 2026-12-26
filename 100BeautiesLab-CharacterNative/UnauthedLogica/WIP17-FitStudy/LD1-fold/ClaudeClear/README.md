# 755IU.LD1　外装をつなぐリンク5本の通り道の作り直し（Claude）

[試作VRM](755IU-LD1/755IU-LD1-Armored-WIP.vrm)　／　[基準の ReturnGuide](../ReturnGuide/README.md)　／　[軸と角度の一覧](paths.json)　／　[元の版との照合](candidate.json)

**配置保留。Codex の独立確認の前。** 2026-12-26、二春の「VRMモデリングもCodexを補助できるところは分担してね。」を受けて、Claude が受け持った。ReturnGuide（VRM の SHA-256 先頭 1ba9667bb2b1）に残っていた変形中の交差（単砲9組・二丁1組）をなくす試作。新しい VRM は b728a65e061f。

## 変えたもの、変えていないもの

変えたのは、外装どうしを結ぶ二節リンクのうち5本（FoldL3・FoldL4・FoldR0・FoldR2・FoldR3）だけ。各リンクの両端の軸の位置、二節の長さの配分、肘の向きの時間変化を選び直した。節の断面と軸受けの形は元のままで、棒の中ほどの長さだけを合わせている。変形中の伸縮は無い。単砲と二丁で軸と長さは共通。

| リンク | つなぐ外装 | 元の節 mm | 新しい節 mm |
|---|---|---:|---:|
| FoldL3 | LatchL → GunSpinL | 160.0 ×2 | 174.0 ＋ 220.6 |
| FoldR0 | GunGripR → ShinR | 243.9 ×2 | 278.6 ＋ 225.2 |
| FoldR2 | BeltR → LatchR | 275.5 ×2 | 244.8 ＋ 359.6 |
| FoldL4 | BeltL → HoodL | 416.2 ×2 | 220.0 ＋ 365.1 |
| FoldR3 | LatchR → GunSpinR | 239.6 ×2 | 167.4 ＋ 250.8 |

FoldL4 の付け根は、左の留め具（LatchL）から左の腰帯（BeltL）へ移した。左の留め具の側では、F37〜41 に通れる向きが見つからなかったため。

変えていないもの：採用済みの「イ＋A」の順序、F36 の受け渡し、F120 の両手固定、F121 からの分離、手の位置、外装418点の形と動き、橋と継ぎ手、コア、発光、ほかのリンク5本。86骨、244,568三角形、11材質も同じ。

## 検査の結果

| 検査 | ReturnGuide | この版 |
|---|---:|---:|
| コアの出し入れ 205コマ | 0組 | 0組 |
| 武装動作 96コマ | 0組 | 0組 |
| 単砲へ変形 145コマ | 9組 | 0組 |
| 二丁へ変形 145コマ | 1組 | 0組 |
| コマの間（1/8コマ刻み）、動かした5本とほかの骨、単砲 | 18組・347標本 | 3組・7標本 |
| 同、二丁 | 11組・70標本 | 0組 |

- 整数コマは [region_pairs.py](../../../Tools/region_pairs.py) の結果（[pairs.json](755IU-LD1/pairs.json)）。
- コマの間は [subframes.py](subframes.py) の結果（[この版](subframes.json)・[元の版](subframes-before.json)）。位置は線形、回転は球面補間。**単砲に3組残る**：F69.25〜69.625 の FoldR0_0 と右脛、F80.375〜80.5 の FoldR3_1 と右の留め具、F81.125 の FoldR3_1 と FoldR4_0。肘の向きを±30°振っても消せなかった。調べたのは動かした5本だけなので、Codex が ReturnGuide で見つけた単砲 F78.75〜78.9375 の左腰帯と FoldL0_0 の接触は、この版でもそのまま残る。
- 寸法：単砲の全長 1100.0 mm、二丁は各 800.0 mm。F1〜120 の最下点は床（[cuda.json](755IU-LD1/cuda.json)、ReturnGuide と同じ値）。
- 合同再生（[Unity/](Unity/)）：Unity 6000.7.0f1・URP で LE2・LR1・LR3 と再生し、3組とも ok。機体どうし、追加金具と各機体の表面交差は 0（各 `*-vs-LD1.json` が surfaceClear true）。

強度、完全な内包、同じ骨の中、重さと安定は調べていない。見え方の評価は Codex に頼む。

## 作り直す手順

リポジトリ直下から。Python 3.12、NumPy、SciPy。

```powershell
py -3.12 100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/LD1-fold/ClaudeClear/clear.py
```

[clear.py](clear.py) は ReturnGuide の VRM と [paths.json](paths.json) だけから、VRM と単砲・二丁の動作 JSON を書き出す。paths.json の angles は肘の向き（度、両端の軸を結ぶ線のまわり）、trim はコマの間の接触を避けるための微調整。

[tools/](tools/) は paths.json を探すのに使った道具の控えで、作り直しには要らない。面までの距離の格子を GPU（PyTorch・CUDA）で引き、軸の組と長さの配分を乱数で試して、肘の向きを動的計画法で選ぶ。受け側3機の部品、全長の枠、床も障害物に入れた。入力の置き場はこの PC の `.cache/ld1clear/` に固定してある。
