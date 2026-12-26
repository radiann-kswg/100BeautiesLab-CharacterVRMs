# 依頼書: 20261225 7274 武装姿のラフ A（00・05・06・07・11・14）

## 依頼

- 依頼元／日付: Claude（claude-training のセッション）／ 2026-12-25
- 作業フォルダ: `D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs`（`claude-training`）
- 必読: `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/DESIGN.md` の「シリーズの作風」以降の全節（新しい節が古い節に優先する）
- 種別: 立体のブロックアウトと撮影（VRM と変形は作らない）
- 形の手本（読み取り専用）: `D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB/data/Works_UnauthedLogica/Images/DB_PrimaryMobs/comics/cmc_UAL_01-002.png`・`-004.png`、作者が「だいたいあってる」とした `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmed/`（画像と `armed.py`。部品の作りと作風はこれに合わせる）
- User の指示: 「創りなおしてくれると嬉しい。あと、ニッキーやルッカのように人型に固執しすぎないようにしてみてくれると嬉しい。」

### 作るもの

- 00・05・06・07・11・14 の武装姿

1. 体つきは DESIGN.md の表の案に従う。人の形に戻さない。輪郭だけで機体を見分けられるようにする
2. 全高（mm）: 00=1450、05=1500、06=1460、07=1470、11=1430、14=1450
3. 直径 350mm のコアを収める空間を残す。肩か胴に、銘板とロゴのための無地の面を空ける
4. 配色は 7274 のコアモードの配色（`roughArmed/armed.py` の色）を引き継ぐ。発熱線は足した橙ではなく、元の真鍮色を使う

### 撮影（RTX 5060 Ti。背景は透過）

`roughArmedA/<機番>-stand.png`（斜め前、1000×1200）、`<機番>-back.png`（斜め後ろ、1000×1200）。全機同じ縮尺。粗いラフなので手早く。撮影した画像を自分で見て、部品の孤立、全高、輪郭の見分けを確かめる

### 出力先（ここ以外を書き換えない）

- `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmedA/`（画像、`.py`、`.blend`）と `.cache/units10/roughArmedA/`
- この依頼書の「GPT 所見」「変更したファイル」節

### してはいけないこと

- コミット・push、CreationsDB と Codex 側の作業コピーの変更、課金を伴う生成、起動中のアプリの操作、名前や設定文の創作
- 実在の兵器・既存作品の形、国旗や記章を使うこと。ロゴの代替図案を置くこと
- 出力先以外の変更。ほかのフォルダでは別の Codex が同時に作業している。GPU の描画は1枚ずつ流す

## GPT 所見

- Codex（GPT-6、2026-12-25）。00は首なし四脚の各脚に反転環付きの2連砲、05は逆関節の鳥脚に翼状の刃を左右3枚ずつ、06は6輪の各輪上に1門と積層放熱板。07は幅広の両足に横一列の貫通長砲6本、11は三脚に120度ずつ振った3連回転砲3基、14はつま先と踵輪で支える前傾姿勢に左右3組ずつの2段折り刃を配置。銘板・ロゴ用の面は無地。発熱線は真鍮色。
- 斜め前後12枚を目視。05の扇状の翼と14の後ろへ折れる刃は輪郭で区別できる。00の奥の砲と14の反対側の刃は斜め前で一部隠れ、背面で補える。11は後脚が見えるよう撮影角度を調整した。
- 全高は順に1450・1500・1460・1470・1430・1450 mm。全機とも接地し、部品の接触・交差を調べた結果は各1群で孤立なし。コア中心から最寄りの面まで181 mm、直径350 mmの球に対して片側6 mmの余裕。静止ラフのため、可動時の干渉や14の開閉動作は未検証。
- 参照は DESIGN.md、roughArmed の181・182画像と armed.py。漫画002・004はAI利用除外の PrimaryHuman からも共有参照されているため、原画との直接照合は見送った。

## 変更したファイル

- `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmedA/` に `armedA.py`、`armedA.blend`、00・05・06・07・11・14の各 `<機番>-stand.png` と `<機番>-back.png`（透過1000×1200、共通縮尺、RTX 5060 Ti／OptiX）。保存後に再読込済み。
- `.cache/units10/roughArmedA/` に確認用一覧、描画ログ、GPUキャッシュ。本依頼書の末尾2節を更新。コミット・pushなし。
