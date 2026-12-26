# ルッカ・ルッカ Mk.2　武装姿の VRM 1.0 試作

2026-12-25　GPT（Codex）制作・検査。監修前。格納時は全高 1,380 mm、上体の腕なし。各プレビューは左から BladeCycle F80、同 F38 の斜め後ろ、CoreTray F88。保存した VRM を読み直し、骨行列・法線・材質と灯の重みを反映して Blender 5.3.1 のバックグラウンドで1枚ずつ撮影した。Cycles / OptiX / GeForce RTX 5060 Ti。MToon の色と発光は Cycles による近似。

| 機番 | 成果物 | 三角形 | 材質（MToon） | メッシュ | コア部品 |
|---|---|---:|---:|---:|---:|
| 182 | [VRM](7274IS182/7274IS182-Armored-WIP.vrm)・[原本](7274IS182/7274IS182-Armored-jointed.blend)・[プレビュー](7274IS182/preview.png)・[検査](7274IS182/check.json) | 206,969 | 22（4） | 100 | 539 / 539 |
| 382 | [VRM](7274IS382/7274IS382-Armored-WIP.vrm)・[原本](7274IS382/7274IS382-Armored-jointed.blend)・[プレビュー](7274IS382/preview.png)・[検査](7274IS382/check.json) | 217,936 | 27（9） | 114 | 556 / 556 |

## 再生と表示

- 両機とも 24 fps。骨の動きは .blend の Action、VRM 内の glTF アニメーション、Unity 座標の外部 JSON に収録。Action を替えるときは全骨のポーズをクリアし、終了コマを合わせる。*-tray.json と *-cycle.json は tracks の bone ごとに data を順に読む。rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）。
- CoreTray は205コマ。[fixed36](../fromCodex/Armed-clearance/fixed36.json) に従い頭と胸の取付位置を36 mm前に設定。F1〜33に両方を (0, −214, 1158) mm の左右軸で90°開く。F34〜88に中間レールが245 mm、台とコアが490 mm前進。F88〜118は保持し、逆順で F205 に格納。開いた頭までの最大高さは約1,519.5 mm。Blender の正面は −Y。
- BladeCycle は96コマのループ。機体の右前、右後、左後、左前の順に各24コマ。油圧棒の軸に沿って膝から先を最大23.87 mm引き、約1.49°ひねって戻す。前脚は Humanoid の腕〜手、後脚は脚〜足に割り当てた。
- 382 は *-lights.json の expressions 順に毎コマ weights[F−1] の全値を VRM 1.0 のカスタム Expression に設定する。F1〜21、22〜42、43〜63、64〜84 は上記の脚順に carry0〜carry3 を1つずつ点灯。F85〜90 は cn4（正面から見て左）、F91〜96 は ovr（右）。次の F1 で carry0 に戻る。配線をたどる順序とコマ配分は今回の試作案。灯の再生には外部 JSON が必要。
- 182 は [armed.py](../roughArmed/armed.py) と [DESIGN.md](../DESIGN.md) に武装用の独立した桁上げ出力灯が見当たらず、追加していない。目と四脚の発熱線は常時点灯。expressions は空。常時点灯の色は [181・381 の書き出し処理](tools/export.py) と同じく発光側に持たせ、地色は8%に抑えた。

## 造形と出典

[武装ラフ](../roughArmed/armed.blend) の輪郭、四脚と刃、配色を使用。面取り、分割線、ねじ、膝の環を追加。動く箇所は油圧棒の受けを中空にし、後脚の角形の支えと382の配線を伸縮部分で分割。後脚の配線の継ぎ目を外へ逃がした。382の表示灯、取付座、配線の終端は固定側で、表示灯の中心と終端を44 mm下げて高さ702 mmに置いた。扉の蝶番、受け、台、レールを追加。fixed36 の元ラフと現物はハッシュが異なるため、現物から作ったモデルで再計測した。

[試し彫り](../fromCodex/Industry-mark/README.md) の左右銘板をそのまま転用し、空の地の材質欄には Armor を指定した。左は幅118 mm、深さ0.60 mm、斜面0.22 mmのロゴと深さ0.42 mmの АМ-ЛГ 7274ИС182／382。右は7274と機番。字形は [PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。提供字形を再配置・縮尺調整して彫り込んだ。ライセンスは書体に適用。

コアは Codex 作業コピーの WIP17-FitStudy/Lukka-A/Models/7274IS{182,382} の腕なし通常 VRM の F1。原点上174.7 mmを格納中心 (0, 0, 938) mmに合わせた。倍率1。LTI は内部の各1部品だけ。面数削減は行わず、単精度の座標でほぼ面積のない三角形を182で342枚、382で339枚除外。各2か所の微小面の法線を補い、残った頂点の最大差は0.000058 mm未満。

## 計測結果

- 全23骨、Humanoid 19本。全メッシュ1骨・重み1、拡縮キーとシェイプキー0。保存した .blend と VRM の静止三角形座標は一致。全コマの骨行列差は最大2.39×10⁻⁷未満、外部 JSON との差は5×10⁻¹⁰未満。両クリップの始終、台の保持と往復の差は0 mm。
- check.json の motion → 各クリップ → foot_min_z_mm_by_frame に全コマの刃先の最低高さを mm で記録。列は foot_order の右前・右後・左後・左前。CoreTray は全脚接地。BladeCycle は最少3脚接地、最低0 mm、前脚の最大浮き16.48 mm、後脚17.05 mm。
- 各機301コマ × 36組の区画間で三角形交差0。扉は別に0.25°刻み361姿勢で交差0。開口後の経路981点を0.5 mm刻みで測定。コア外接球の半径174.976 mmと標本間の移動を見込んだ余裕の下限は固定側約5.77 mm、扉48.35 mm、中間レール38.12 mm、台1.42 mm。台中央の上面と実頂点の最下点には20.86 mmの空きがあり、コアは台の子骨として追従する。物理的な固定や支持強度、固定同士、同一区画内、完全包含、コマ間の連続衝突は未検証。
- 新規外装と機構は182で481殻、382で553殻。開放・裏返り・零体積0。元のコアには開いた面がある。同一部品内で同座標を結合した検査で開いた連結成分は182で5,479→5,453、382で5,638→5,610。元のコアの閉鎖修復はしていない。
- Blender の VRM 拡張で両機を再読込。Duplicated VRM0 bone 警告が出たが VRM 1.0 の19本に重複なし。MToon 4／9材質と382の6つの発光バインドを確認。96コマと382の全15組の同時指定（各0.5、各1）で線形RGBの各成分は0〜1。Unity は起動しておらず、URP・Built-in での表示と再生は未確認。

## 再現

[181・381 の道具](tools/)を基にした [tools-lukka](tools-lukka/) を使用。WIP13/capture.py、上記の各原本、Blender の VRM 拡張、画像連結用の Pillow が必要。リポジトリ直下で新規の出力先に対して実行する。build.py は機番フォルダが既にあれば停止する。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools-lukka'
foreach ($n in @('182','382')) {
    foreach ($step in @('build','check','import_test','preview')) {
        & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 3 -P "$t/$step.py" -- $n
        if ($LASTEXITCODE -ne 0) { throw $step }
    }
    & "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" "$t/sheet.py" $n
    if ($LASTEXITCODE -ne 0) { throw 'sheet' }
}
~~~
