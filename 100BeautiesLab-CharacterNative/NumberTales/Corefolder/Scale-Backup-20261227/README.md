# 大きさを変える前のコアフォルダ VRM（2026-12-27 退避）

User の指示（コアフォルダを耳抜き 55cm に縮める。大きさを変えていない基準 VRM は残す）で、縮める前の VRM をそのまま写したもの。

- 写した元: `Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/` の規範6体（#4・#16・#20・#22・#25・#93）の `.vrm`。User の指示で規範6体だけを残す。ほかの子の縮める前の版は Git の履歴（`94473484` 以前）にある。フォルダの並びは元と同じ。
- 元のコミット: claude-training `7ae65896` 時点。内容は 1 バイトも変えていない。`SHA256SUMS` で照合できる。
- 大きさ: 髪と耳を除いた素体の頭頂まで 約 102.9cm（`Corefolder-Training/canonical-core-envelope.json` の `head_rows` の上端）。
- Unity に読ませないよう `Assets/` の外に置いている。戻すときは同じ相対パスへ上書きする。

縮める道具は `Corefolder-Training/scale_vrm.py`。倍率は 0.55 / 1.029 = 0.5345。
