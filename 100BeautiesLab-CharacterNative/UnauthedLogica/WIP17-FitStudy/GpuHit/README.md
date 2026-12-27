# 三角面どうしの交差を GPU で解く道具（Claude）

2026-12-27。収納途中の交差の検査は CPU（python-fcl）で回していたけど、二春から「GPU も使って」と言われて作ったもの。新しいライブラリは入れず、手元の Unity 6000.7.0f1 のコンピュートシェーダーだけで動く。

- [TriHit.compute](TriHit.compute)：メッシュの組ごとに、三角面が1枚でも交われば 1 を返す（Möller の判定。同一平面も見る）。
- [TriHit.cs](TriHit.cs)：`-batchmode -executeMethod TriHit.Serve` で起動して、フォルダに置かれた仕事を解き続ける。
- [trihit.py](trihit.py)：Python から使う窓口。`Gpu().load(メッシュ)`、`run(a, b, 変換)`。`tasks()` は Codex の `contact.Check` の箱の重なりから、同じ組を仕事にする。

検査用の Unity プロジェクト（`TRIHIT_UPROJ`。git 管理外の `.cache/corecheck/uproj` を使っている）の `Assets/Editor` へ2つのファイルを写して起動する。

## CPU 版との照合（755IU LR3、F1〜88 の整数コマ、789 メッシュ・165,000 三角面）

- 箱が重なる 276,240 組のうち、当たりは CPU 42,789・GPU 42,881。CPU の当たりは全部 GPU でも当たり。GPU だけの 92 件は、F1 から触れているだけの面どうし（花弁の重なり面など）。
- `Clear-755/retime.py` を GPU に載せ替えても、選ばれる時期と書き出す VRM は CPU 版と同じ（LR3 96d4fa425812）。
- RTX 5060 Ti で、上の 276,240 組が 4 秒（仕事を作る numpy と受け渡しを含む）。Unity の起動に 50〜70 秒かかるので、1回の起動で探索と前後比較をまとめて回す。

## 限界

- 触れているだけの面を当たりに数えるので、CPU 版より 0.2% ほど多い。前後比較は同じ物差しどうしで見ること。
- 箱の重なりと骨の姿勢は CPU（numpy）で作っている。ここが次の詰まり所。
