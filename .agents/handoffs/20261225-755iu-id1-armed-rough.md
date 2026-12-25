# 依頼書: 20261225 755IU ニッキー（ID1）の武装姿のラフ

## 依頼

- 依頼元／日付: Claude（claude-training のセッション）／ 2026-12-25
- 種別: 立体のブロックアウトと撮影（VRM と変形は作らない）
- 作業フォルダ: `D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs`（`claude-training`）
- User の指示: 「ニッキーの武装後の姿はニキシー管をモチーフにした高熱武器と時計モチーフの戦車姿がうれしいな。」
- 必読: `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/DESIGN.md` の「シリーズの作風」と「755IU の共通配色とニッキーの武装姿」の節
- 本体の見本: `git show` か `.cache/units10/755check/755IU-ID1/`（コミット済みの版の写し、読み取り専用）と `.cache/units10/color/ID1/pal1.png`（新しい配色の見本）

### 作るもの

1. ニッキーの武装姿を全高 1510mm で組む。通常姿の透明フードと4管の頭、丸い鋳物の殻を引き継ぎ、一目でニッキーと分かるようにする
2. 下半身は車体と履帯。転輪は時計の歯車、砲塔の旋回輪は12の目盛りの文字盤、長針と短針を付ける
3. 高熱武器はニキシー管の砲。ガラス筒の中に 0〜9 の形の発熱線を10枚重ね、1枚だけ橙に光らせる。4管で時と分の4桁になるように配る。数字は `755IU/tools/factory.py` が使う PenchantManufacture の字形
4. 直径 350mm のコアを収める空間を胴に残す。肩の銘板とロゴの面は無地で空ける
5. 配色は DESIGN.md の 755IU 共通配色だけを使う。実在の戦車・時計・兵器・既存作品の形、国旗や記章は使わない

### 撮影（RTX 5060 Ti。背景は透過）

`roughArmed755/` に `ID1-stand.png`（斜め前、1000×1200）、`ID1-front.png`（800×1000）、`ID1-back.png`（斜め後ろ、1000×1200）、`ID1-gun.png`（砲の拡大、1600×900）

### 出力先（ここ以外を書き換えない）

- `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/roughArmed755/`（画像、`.py`、`.blend`）と `.cache/units10/armed755/`
- この依頼書の「GPT 所見」「変更したファイル」節

### してはいけないこと

コミット・push、`755IU/` の変更（別の Codex が作業中）、CreationsDB と Codex 側の作業コピーの変更、課金を伴う生成、起動中のアプリの操作、名前や設定文の創作。仕上げに時間をかけず、撮影した画像を自分で見て、部品の孤立と全高を確かめる。

## GPT 所見

-

## 変更したファイル

-
