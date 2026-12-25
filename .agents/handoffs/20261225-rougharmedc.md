# 依頼書: 20261225 7274 武装姿のラフ C（新しい7機）

## 依頼

- 依頼元／日付: Claude（claude-training のセッション）／ 2026-12-25
- 作業フォルダ: `D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs`（`claude-training`）
- 必読: `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/DESIGN.md` の「シリーズの作風」以降の全節（新しい節が古い節に優先する）
- 種別: 立体のブロックアウトと撮影（VRM と変形は作らない）
- 形の手本（読み取り専用）: 作者が「だいたいあってる」とした `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmed/`（画像と `armed.py`）と、`roughArmedA/`・`roughArmedB/`。漫画の原画は開かない
- User の指示: 「創りなおしてくれると嬉しい。あと、ニッキーやルッカのように人型に固執しすぎないようにしてみてくれると嬉しい。」

### 作るもの

- 82・89・93・124・189・225・280 の武装姿

1. 武装は DESIGN.md「武装姿の方向」の表の案、脚の形式は DESIGN.md で承認済みの機体ごとの体躯に従う。人の形に戻さない。89 と 189 は砲口の遮断板で、開放端と3ステートの違いを見せる。既存の11機とも、輪郭だけで見分けられるようにする
2. 全高（mm）: 82=1540、89=1540、93=1460、124=1460、189=1540、225=1550、280=1470
3. 直径 350mm のコアを収める空間を残す。肩か胴に、銘板とロゴのための無地の面を空ける
4. 配色は 7274 のコアモードの配色（`roughArmed/armed.py` の色）を引き継ぐ。発熱線は足した橙ではなく、元の真鍮色を使う

### 撮影（RTX 5060 Ti。背景は透過）

`roughArmedC/<機番>-stand.png`（斜め前、1000×1200）、`<機番>-back.png`（斜め後ろ、1000×1200）。全機同じ縮尺。粗いラフなので手早く。撮影した画像を自分で見て、部品の孤立、全高、輪郭の見分けを確かめる

### 出力先（ここ以外を書き換えない）

- `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmedC/`（画像、`.py`、`.blend`）と `.cache/units10/roughArmedC/`
- この依頼書の「GPT 所見」「変更したファイル」節

### してはいけないこと

- コミット・push、CreationsDB と Codex 側の作業コピーの変更、課金を伴う生成、起動中のアプリの操作、名前や設定文の創作
- 実在の兵器・既存作品の形、国旗や記章を使うこと。ロゴの代替図案を置くこと
- 出力先以外の変更。ほかのフォルダでは別の Codex が同時に作業している。GPU の描画は1枚ずつ流す

## GPT 所見

-

## 変更したファイル

-
