# Armed-Core35-Claude（93・280 の武装姿を約35 cm のコアへ）

2026-12-27、Claude。二春の依頼「PR #9のマージが完了次第この4機の武装VRMも対応してほしい。」のうち 93・280 の分。82・225 は Codex の `Armed-Followup/`（codex-training）。

## やったこと

- 武装 VRM の中の Core を、`Normal-35` の F1 の形へ入れ替えた。元は 93 が `Armed-27-r3/Axis`、280 が `Armed-27-r2`。
- トレーの受け3点の高さを、新しいコアに 0.04 mm の隙間で合わせ直した。外装・骨・動き（CoreTray 205 コマ、ArmsCycle 96 コマ）・灯りは変えていない。
- 作り方は Codex の `fit_core.py`（ec77ee9）をそのまま使う。`build.py` は元の置き場所を読み替え、同じ3点を使って重なっている三角形を部品ごとに1枚へ減らすだけ（93 で2枚、280 で3枚。Blender の原本へ移すときに弾かれるため）。

## 結果

| 機番 | コア半径 | 三角形 | 交差（CoreTray／ArmsCycle） | Unity URP の再生 |
| --- | --- | --- | --- | --- |
| 93 | 174.40 mm | 246,053 | 0／0 | ok、高さ 1460.0 mm、床 0.0 mm、トレー 490 mm |
| 280 | 174.52 mm | 245,076 | 0／0 | ok、高さ 1409.8 mm、浮上 60.0 mm、トレー 490 mm |

- 記録：各機の `fit.json`（受けの高さ）、`pairs.json`（`Tools/region_pairs.py`）、`blend-proof.json`（VRM と Blender 原本の一致）、`Unity/`（再生の数値と画像）。
- 確かめていないこと：コマの間の交差、見た目の合否（評価は Codex と二春）。配置版（Assets）はまだ差し替えていない。

## 作り直し

```
blender -b --factory-startup -P build.py -- 93 280
```

既にある VRM と1ビットでも違えば止まる。
