# 依頼書: 20261225 7274 武装姿のラフ B（20・27・30・112・273）

## 依頼

- 依頼元／日付: Claude（claude-training のセッション）／ 2026-12-25
- 作業フォルダ: `D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs`（`claude-training`）
- 必読: `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/DESIGN.md` の「シリーズの作風」以降の全節（新しい節が古い節に優先する）
- 種別: 立体のブロックアウトと撮影（VRM と変形は作らない）
- 形の手本（読み取り専用）: `D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB/data/Works_UnauthedLogica/Images/DB_PrimaryMobs/comics/cmc_UAL_01-002.png`・`-004.png`、作者が「だいたいあってる」とした `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmed/`（画像と `armed.py`。部品の作りと作風はこれに合わせる）
- User の指示: 「創りなおしてくれると嬉しい。あと、ニッキーやルッカのように人型に固執しすぎないようにしてみてくれると嬉しい。」

### 作るもの

- 20・27・30・112・273 の武装姿

1. 体つきは DESIGN.md の表の案に従う。人の形に戻さない。輪郭だけで機体を見分けられるようにする
2. 全高（mm）: 20=1500、27=1480（60mm の浮上を含む）、30=1500、112=1420、273=1530
3. 直径 350mm のコアを収める空間を残す。肩か胴に、銘板とロゴのための無地の面を空ける
4. 配色は 7274 のコアモードの配色（`roughArmed/armed.py` の色）を引き継ぐ。発熱線は足した橙ではなく、元の真鍮色を使う

### 撮影（RTX 5060 Ti。背景は透過）

`roughArmedB/<機番>-stand.png`（斜め前、1000×1200）、`<機番>-back.png`（斜め後ろ、1000×1200）。全機同じ縮尺。粗いラフなので手早く。撮影した画像を自分で見て、部品の孤立、全高、輪郭の見分けを確かめる

### 出力先（ここ以外を書き換えない）

- `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmedB/`（画像、`.py`、`.blend`）と `.cache/units10/roughArmedB/`
- この依頼書の「GPT 所見」「変更したファイル」節

### してはいけないこと

- コミット・push、CreationsDB と Codex 側の作業コピーの変更、課金を伴う生成、起動中のアプリの操作、名前や設定文の創作
- 実在の兵器・既存作品の形、国旗や記章を使うこと。ロゴの代替図案を置くこと
- 出力先以外の変更。ほかのフォルダでは別の Codex が同時に作業している。GPU の描画は1枚ずつ流す

## GPT 所見

-

## 変更したファイル

-
