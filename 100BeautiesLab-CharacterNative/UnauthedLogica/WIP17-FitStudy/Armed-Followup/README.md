# 武装82・225の約35 cmコアと755IU.LD1の橋

2026-12-27　Codex（GPT）による制作・検査記録。3機とも `codex-training` の審査用。通常姿・配置済みの武装姿・`develop`・DBは変更していない。

[3機のUnity再生画像を開く](index.html)

## 引き継ぎ先で確認すること

1. **7274オートマトン VRM制作** では、82の一体刃と右継手、225の送り台、台を引き出した状態でのコアと扉を確認する。LD1は単砲のF49〜66、二丁のF86〜94とF126〜135、両方のF30〜36を重点的に見る。形と動きの採否は作者が判断する。
2. **Claude** には下のSHAと一致するVRMと同じ機番フォルダのJSONで、URPの再生・シェーダー・待機と復帰を独立に確認してもらう。結果の画像と数値を制作セッションに返す。LD1は旧版の動作JSONを使わない。
3. **収録状況**。武装82・225はClaude側の[収録候補](https://github.com/radiann-kswg/100BeautiesLab-CharacterVRMs/commit/31fa2a5)と下記のVRMがそれぞれSHA-256で一致した。重複して選別しない。通常機のPR #9とは別で、収録の確認は `develop` のツリーで行う。LD1は配置前。作者が完成版と対象を指定してから選別する。

|機体・再生データ|VRMのSHA-256先頭|三角形|Unityの確認画像|
|---|---|---:|---|
|[82 折衷](7274IS82/)|`ae62518dcd33`|245,976|[コア台](Unity/82-CoreTray.png)・[左刃](Unity/82-ArmsCycle-69.png)|
|[225 A](7274IS225/)|`f2fa13d75828`|245,855|[コア台](Unity/225-CoreTray.png)・[5列の送り](Unity/225-ArmsCycle.png)|
|[755IU.LD1](755IU-LD1/)|`11d3772e7bcb`|249,968|[LE2](Unity/LE2-145.png)・[LR1](Unity/LR1-145.png)・[LR3](Unity/LR3-145.png)|

## 82と225

[PR #7 の除外時点](https://github.com/radiann-kswg/100BeautiesLab-CharacterVRMs/commit/a29b3f7)の理由はコア寸法の見直し。[選定版](../Armed-27-r3/Stance/Selected/)を基に、[Normal-35](../Normal-35/README.md)のF1全体を原寸で入れ、同じ骨に固定した。82は320部品、225は370部品。後発のDeploy-35（通常82 `7a0e6aaa0ec3`、225 `d88814449c62`）とも元のF1の部品名と面の構成が一致し、各軸の最大頂点差は0.001 mm未満。これは武装用の軽量化を行う前の通常姿同士の比較。

大きな部品の三角形をBlenderで削減し、外装・材質・可動キー・発光設定を維持した。3か所の受けはコア表面に最初に当たる高さより約0.04 mm低くした。これは数値上の余裕で、荷重試験はしていない。各機の `fit.json` に出典と受けの位置、`blend-proof.json` に編集原本を開き直した際の一致記録を残した。

|機体|VRM読戻しの最大半径|コア台205コマ|武装96コマ|Unity|
|---|---:|---:|---:|---|
|[82](7274IS82/pairs.json)|174.824 mm|交差0組|交差0組|[移動490 mm・復帰差0](Unity/82.json)|
|[225](7274IS225/pairs.json)|174.574 mm|交差0組|交差0組|[台31枚・送りずれ0.000121 mm未満](Unity/225.json)|

Unity 6000.7.0f1、Built-in、RTX 5060 TiでPlay Modeを実行。初回のShader未読込で失敗したVRMはシェーダー読込後に再インポートし、再起動後にも2機の再生成功を確認した。両機の交差検査は異なる動きをする骨の整数コマ。コアと台のように相対位置が変わらない組はこの件数に含まない。

## LD1

[BearingFit](../LD1-fold/BearingFit/README.md)のリンク・軸受け・使い手側の動作を継承した。[修正前](before.json)に両腰帯と橋・継ぎ手を1コマ8分割で測ると、単砲9組、二丁6組で交差した。単砲F62.5では橋の軸中心が最大44.238 mm離れた。整数コマをつないだ時の問題で、整数コマ単独の結果とは区別する。

- 左右各6本の橋を長さ104 mmの二節ずつで解き、肘と継ぎ手の軸を共有した。左右の最終軸は単砲では全区間、二丁ではF120までつなぐ。直線状態のF30〜36に中央の回転を分け、折れ始めに向きが跳ぶのを抑えた。F36でコア、F120で手の固定を待ち、LR3だけF121に分離を始める。
- 単砲のF59〜66は左右の肘を腰帯の開口側に回した。二丁は左脛の白い縁だけを7.5 mm引き、左の握りとの通路を確保した。分離後は節を重ねる高さと格納順を調整した。新規メッシュ・骨・拡縮キーは追加していない。LD1の再生成元は `bridge.py` とBearingFitで、一体化した編集用blendは今回作成していない。
- [全域](clearance.json)は単砲と二丁で各9,217姿勢。橋・継ぎ手とそれ以外の990組に、同じ節と隣接節を除いた橋内部181組を加え、各1,171組で表面交差0。[格納区間](dense.json)は単砲F47〜56と二丁F125〜136を128分割で再確認。[左脛の縁](rim.json)は橋以外の44組でも交差0。
- [接続点](joints.json)は1コマ256分割で各36,865姿勢。軸中心の最大ずれは単砲0.005378 mm、二丁0.031990 mm。これはVRMのアニメーションを補間した結果。Unityの合同再生は24 fpsの整数コマJSONを使用する。
- 手とコアの待機・再開を含む合同再生は [LE2 366姿勢](Unity/LE2-vs-LD1.json)、[LR1 366姿勢](Unity/LR1-vs-LD1.json)、[LR3 370姿勢](Unity/LR3-vs-LD1.json)。相手機との表面交差、追加金具と各機の表面交差は0組。手首位置のずれは最大0.000109 mm未満。
- いずれも離散検査。完全な内包、同じ節・隣接する節の接合部、全時刻の無干渉、金具同士、合同時のコマ間、保持強度とURPは未確認。

## 再検査

リポジトリ直下からPython 3.12とNumPyで `python -B 100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-Followup/verify.py` を実行する。書き出したVRM、JSON、検査記録、ハッシュを照合する。UnityとBlenderは起動しない。

再生成は出力先が空の別コピーで行う。Blender 5.3.1とSciPyを使用。

```powershell
$f = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy'
$w = "$f/Armed-Followup"
$o = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t','2','-P')
blender @o "$w/fit_core.py" -- 82 225
foreach ($n in '82','225') {
  $p = "$w/7274IS$n"
  blender @o "$f/../Tools/region_pairs.py" -- "$p/7274IS$n-Armored-WIP.vrm" "$p/pairs.json"
}
python -B "$w/bridge.py" 128
$v = "$w/755IU-LD1/755IU-LD1-Armored-WIP.vrm"
blender @o "$w/scan.py" -- "$f/LD1-fold/BearingFit/755IU-LD1/755IU-LD1-Armored-WIP.vrm" "$w/before.json" 8
blender @o "$w/scan.py" -- $v "$w/clearance.json" 64 --all
blender @o "$w/scan.py" -- $v "$w/dense.json" 128 --body --tune
blender @o "$w/scan.py" -- $v "$w/rim.json" 64 --body --cap
blender @o "$w/scan.py" -- $v "$w/joints.json" 256 --chain
```

Unityの再計測は隔離先の末尾を `.cache/wip17/Unity` に揃える。今回は `.cache/armed-followup/` の下に設けた。[PlaySelected](../Armed-27-r3/Stance/Selected/Validation/PlaySelected.cs)の対象を82と225に絞り、[従来の再生方法](../Armed-27-r3/Stance/Selected/README.md)で試作フォルダからVRMとJSONを渡す。LD1は[BearingFitの組み合わせ](../LD1-fold/BearingFit/README.md)でLD1のVRMとgatling・twinをこの版に揃える。[合同再生の手順](../LD1-fold/Receiver/README.md)に従い、隔離先の `.cache` の親から `audit.py` に `LE2,LR1,LR3` と出力フォルダの絶対パスを指定する。
