# 72TS武装H版のUnity再生試験

2026-12-29 / Unity 6000.7.0f1・UniVRM 0.131.5 / RTX 5060 Ti・Direct3D 11。格納コアは全機仮球。造形採用後の制作途中の検査。

[4052の比較画像](compare4052.jpg) の左はCodex検証版、右はClaude統合版。上段は格納の1コマ目、下段は88コマ目。上段手前の上下2枚にある選択印を比較できる。

## 4052の選択印

| 版 | 格納205コマ | 武装96コマの赤い番号 | 1番の基本色と陰色（格納時のUnity読取値） |
| --- | --- | --- | --- |
| 検証 4ff5d76f | 全コマで1番が赤 | 全金15、1番9、2・3・4番各24 | CB1D27FF / 9B131BFF |
| 統合 392f6cf3 | 全コマで全金 | 同上 | BB9346FF / 9B131BFF |

武装中にどの番号が選ばれるかは96コマすべて一致。両版で色成分は異なる。統合版は格納中も1番の陰色に赤みが残る。選択判定には基本色だけを使用。色表記はシェーダーから取得した値をColorUtilityで8ビット化したもので、スクリーンショットの画素値とは区別する。

統合原本を修正するときは採用Blenderの静止・格納の1番点灯と陰色をセットで確認する。統合版のselect1と検証版のrelease1は極性が違う。別版のlightsだけを転記しない。

## 試験範囲

4030・4052・4060の検証版と4052の統合版のみ。人型アバター、三角形数、シェーダー、格納205コマと武装96コマを各24 fpsのUnity Play Modeで検査した。各コアの最大移動は600 mm、復帰差は0.1 mm以内、表情ウェイト誤差は0。4052以外のCSVではred欄と色欄は判定対象外。格納・武装の再生で連続干渉や強度は評価していない。統合版4030・4060の再生はClaudeの別記録。

- `H` は武装担当からの受領版。入力元は `Armed37-Check-r07/symphony/VRM-H/72TS<番号>/` の各 `-Armored-H-WIP.vrm` と同じ版の `-Armored-{cycle,tray,lights}.json`。
- `Integrated` は b50a17ae の Assets 配下の4052。全入力ファイルの照合用SHA-256は inputs.json を参照。検査対象のVRMはこの報告フォルダには複製しない。
- 再試験時は隔離した `.cache/pr8-core35/Project` のAssetsに同版のArmedMotion.csを1つだけ置く。ArmedHProbe.cs.txtをArmedHProbe/ArmedHProbe.cs、tests.jsonを同階層へ配置し、検査対象を同フォルダの版名/機番/に置く。検証版も読み込み名だけ `72TS<番号>-Armored-WIP.vrm` に合わせる。JSONは元の名前を使う。Unityを -batchmode -force-d3d11 -job-worker-count 1 -executeMethod ArmedHProbe.Begin で実行する。出力は同プロジェクトの外側の ArmedHOutput。動画撮影・収録は完成版で別に行う。
