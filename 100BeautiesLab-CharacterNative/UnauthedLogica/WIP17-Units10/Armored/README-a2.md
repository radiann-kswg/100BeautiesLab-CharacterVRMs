# 7274IS05・06・14　武装姿のVRM 1.0 試作

2026-12-26　GPT（Codex）制作・検査。作者監修前。[共通依頼](../../../../.agents/handoffs/20261226-armed-vrm-common.md)・[a2](../../../../.agents/handoffs/20261226-armed-vrm-a2.md) に従い、[武装ラフ](../roughArmedA/armedA.blend) の部品・配色を使用。正面は Blender の −Y、機体左は +X。プレビューは保存した VRM の面、法線、材質、骨行列を読み直し、立ち姿（ArmsCycle F1）・斜め後ろ（F41）・引き出し（CoreTray F88）を順に撮影。Blender 5.3.1、Cycles、OptiX、GeForce RTX 5060 Ti。MToon は拡散色と発光で近似。

|機番と画像|成果物|格納高 mm|三角形|材質|骨|メッシュ|コア部品|
|---|---|---:|---:|---:|---:|---:|---:|
|[05](7274IS05/preview.png)|[VRM](7274IS05/7274IS05-Armored-WIP.vrm)・[原本](7274IS05/7274IS05-Armored-jointed.blend)・[検査](7274IS05/check.json)|1500|238,513|24|29|92|305|
|[06](7274IS06/preview.png)|[VRM](7274IS06/7274IS06-Armored-WIP.vrm)・[原本](7274IS06/7274IS06-Armored-jointed.blend)・[検査](7274IS06/check.json)|1460|247,247|24|35|99|399|
|[14](7274IS14/preview.png)|[VRM](7274IS14/7274IS14-Armored-WIP.vrm)・[原本](7274IS14/7274IS14-Armored-jointed.blend)・[検査](7274IS14/check.json)|1450|233,232|26|37|152|342|

## 再生

24 fps。原本の Action、VRM 内の glTF アニメーション、外部 JSON へ同じ骨の動きを記録。原本で Action を切り替えるときは全骨のポーズをクリアして終了コマを合わせる。Unity 用の tray / cycle は tracks の bone に対し、rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）として data を順に読む。各機とも点滅灯の指定はなく、lights は expressions が空で weights は96個の空配列。常時灯は地色8%、発熱線は真鍮色の地に橙の発光。線形RGBの各成分を0〜1に収めた。

CoreTray は F1〜33 の90°開放後、F34〜88 で台とコアを等距離、中間レールを半分の距離だけ動かす。F88〜118は保持、F205まで逆順で格納。05・14は胸と頭を前面の扉と一緒に跳ね上げ、前へ490 mm。06は放熱塔を載せた天蓋を後方へ開き、上へ560 mm。ArmsCycle は各96コマ。車輪は端点を含む95区間で等速2回転。

- **05**　上段から順に左右を交互に閉じて戻す。14コマずつ開始をずらし、8コマで閉じ、15コマで戻す。角度は上から23°、16°、17°。首を扉と固定側で分け、胸の裏と首の切断面を逃がした。翼は桁と根元を分割し、隣の発熱線を避けるため奥行きを79%に調整。足甲の面取りは縮退面を防ぐため4 mm。
- **06**　左前、右前、左中、右中、左後、右後の順に16コマずつ。各砲は29 mm後退して復帰。外筒と奥面を分けた中空の砲口。車軸と床の内側、天蓋の裏側、蝶番とレール受けを調整。190分割の接地面は全コマで床に対して0.001 mm以内。
- **14**　内側から左右一対ずつ32コマ。各区間の開始を0として、根元は0〜10で12°開き、21〜31で閉じる。先は6〜15で24°開き、16〜25で先に閉じる。先が開き始める根元角は7.78°、閉じ始めは12°。刃の両端と端子位置を関節に合わせ、胸裏を扉の範囲に収めた。踵輪は外径を保って幅を75.5%にし、重なっていた足首の軸受けを両側に分割。腱と足首を輪の手前で切り、ピストンの下端を外側の受けに接続した。

## Humanoid の割り当て

左右の骨名は left / right を先頭に付ける。3機とも19本。各メッシュは単一骨に重み1。可動部には別の剛体骨を追加し、拡縮キー・シェイプキーは使わない。

|骨|05|06|14|
|---|---|---|---|
|hips → spine → chest|腰・胴の基準・胴体|車軸・車体基準・車体|腰・胴の基準・胴体|
|neck → head|扉側の首・頭|首の基準・固定頭部|扉側の首の基準・頭|
|Shoulder → UpperArm → LowerArm → Hand|翼基部と翼方向の仮想骨。翼は別骨 Wing0〜2|取付基準・前中後の砲座。後退は Recoil0〜2|取付基準・内中外の刃台。二段の刃は Blade0〜2 と Tip0〜2|
|UpperLeg → LowerLeg → Foot|腿・脛・足裏|車輪支持用の仮想骨。各輪は Wheel0〜2|腿・腱・つま先。踵輪は Wheel|

## 出典と検査

- [Industry-mark](../fromCodex/Industry-mark/README.md) の方法で左側に[ロゴ](../logo/LogicheskiyRomantica_Industry.svg)と АМ-ЛГ 7274ИС＋機番、右側に72・74と機番を彫った。05は胴側面、06は前輪上のフェンダー、14は胸側面。ロゴは幅118 mmを順に81%、56%、64%へ等比縮小。深さはロゴ0.60、型番0.42、番号0.50 mm。字形は [WIP09 の numeral-zero 版](../../WIP09-Blender-Shared/Numerals/README.md) の GLB を抽出・再配置・縮尺調整し彫刻。[PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。ライセンスは書体に適用。
- Codex 作業コピーの WIP16/series16/7274IS各機番の通常 VRM の F1 を倍率1で格納。中心は原点上174.7 mmからそれぞれ高さ955・815・952 mmへ移した。LTI はコア内だけに3・3・2部品。コアの全パーツを保持し、面数の多い43・109・37部品を Blender で簡略化。元と出力の頂点・三角形重心から相手面までの双方向の標本最大差は0.071・0.638・0.620 mm未満。その他の部品は微小面を除き頂点差0.00006 mm未満。コア由来の開いた連結成分は8,373→6,413、18,830→11,856、5,386→4,503。コアの閉鎖修復は行っていない。新規外装と機構は376・460・369殻で開放・裏返り・零体積はいずれも0。
- 保存した VRM と原本の静止三角形座標は一致。全301コマで骨行列差は最大0.00000024未満。外部JSONとの差は0.000000001未満。始終差と台の保持・往復差は0 mm。各足または車輪の最低点は check.json の motion → 各クリップ → foot_min_z_mm_by_frame に foot_order 順で記載。床への沈みなし。05の両足、06の6輪、14の左右つま先と両踵輪が全コマ接地（許容0.001 mm）。
- 各コマで55・136・171組の区画間の三角形交差が0。別途、扉を0.25°刻みで361姿勢検査し交差0。開口後の経路を0.5 mm刻みで測定し、標本間の変位を差し引いた外接球の余裕を下表に記載。台とコアは親子骨で追従し、台中央上面と実頂点の最下点の間には空きがある。

|機番|半径 mm|固定側 mm|開いた扉 mm|中間レール mm|台 mm|台と実頂点の空き mm|
|---|---:|---:|---:|---:|---:|---:|
|05|174.468|6.28|45.28|38.62|2.03|19.09|
|06|174.546|6.20|641.48|26.86|1.95|28.24|
|14|174.969|5.78|44.78|38.12|1.53|18.53|

- 固定部同士の表面交差は check.json の fixed_body_surface_pairs に454・500・286組を記録。ラフからの取付として05の脚の軸と装甲、06の車体とフェンダー、14の刃台と股関節の差し込みを残した。銘板の座、ボルトと装甲、レール受け、14のピストンと軸受けも固定接合。修正対象とした脚と輪、砲口と固定筒、刃と関節、扉と首・天蓋の干渉は上記の通り分離した。撮影画像と動作検査から追加で要修正と判断した固定交差はなし。固定全組の設計意図、同一区画内の全交差、完全包含、標本間の連続衝突、物理支持と強度は未検査。
- Blender の VRM 拡張で3機を再読込。Duplicated VRM0 bone 警告あり。VRM 1.0 の19本は重複なし、各4材質が MToon、custom Expression は各0。Unity は起動しておらず、Unity での表示・再生は未検査。

## 再現

[181・381](tools/)と[182・382](tools-lukka/)の道具、Industry-mark の prepare.py、Maker-logo の paths.py を基に [tools-a2](tools-a2/) を作成。WIP10、WIP13、上記の各原本、Blender の VRM 拡張、Python の NumPy・SciPy・Shapely 2.1・Pillow が必要。下記はリポジトリ直下から作業用の .cache/units10/armed-a2/ に再生成する例。trial は作業用候補を更新する。正式出力は候補の検査と画像を確認し、空の機番フォルダへ7点だけを複写した。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools-a2'
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = "$PWD/.cache/units10/armed-a2/deps"
foreach ($n in '05','06','14') {
    & $py "$t/plates.py" $n
    if ($LASTEXITCODE -ne 0) { throw 'plates' }
    foreach ($step in 'build','check','import_test','preview') {
        & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 4 -P "$t/$step.py" -- trial $n
        if ($LASTEXITCODE -ne 0) { throw $step }
    }
    & $py "$t/sheet.py" trial $n
    if ($LASTEXITCODE -ne 0) { throw 'sheet' }
}
~~~
