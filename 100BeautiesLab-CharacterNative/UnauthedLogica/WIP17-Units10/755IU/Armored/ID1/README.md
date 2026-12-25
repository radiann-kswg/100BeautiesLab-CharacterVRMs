# ニッキー 755IU.ID1 武装姿・VRM 1.0 試作

2026-12-25　GPT（Codex）制作・検査。監修前。[プレビュー](preview.png) は左から格納、艦尾から引き出したコア、5番点灯。保存した [VRM](755IU-ID1-Armored-WIP.vrm) を直接展開し、骨・材質・発光マップ・Expression の値から Blender 5.3.1 の Cycles、OptiX（RTX 5060 Ti）で順に撮影した。

## 再生

[編集原本](755IU-ID1-Armored-jointed.blend) は CoreTray の F1 で開く。アクションを切り替えるときはポーズをリセットし、終了フレームを合わせる。VRM は初期状態で全砲台を伏せ、全灯を消している。骨の動きは glTF 内蔵と UniVRM 向けの外部 JSON の両方に収録。灯の再生には外部の重みを適用する。

| クリップ | 24 fps | 動き |
|---|---|---|
| [CoreTray](755IU-ID1-Armored-tray.json) | 205コマ | F1〜33 で艦尾の扉を左右に90°開く。F34〜88 で台を584 mm、中間レールを292 mm送る。F88〜118 保持、F205 で格納 |
| [TurretCycle](755IU-ID1-Armored-cycle.json) | 480コマ | 原案の0〜479をF1〜480に対応。3・8・9・4・0・5・7・2・6・1、続いて0〜9を各24コマ。起き角74°。20秒でループ |

- 通常姿と同じく、各 tracks の bone に対し data を先頭から1コマにつき3値の localPosition、rotation が true なら4値の localRotation（xyzw）として使う。Unity 座標へ変換済み。再生間隔は1/24秒。TurretCycle は末尾サンプルを1コマ保持してから先頭へ戻す。
- [灯の重み](755IU-ID1-Armored-lights.json) は weights[コマ番号−1][数字] を expressions に並ぶ digit0〜digit9 に毎コマ適用。停止時は全て0。F144は digit5 のみ1。数字の線とガス、同じ番号の稼働灯と砲口の熱部、左から8・4・2・1のうち該当する隙間が一緒に光る。5なら左から2番目と4番目。
- 1数字1 Expression に合わせ、原案の数字のフェードを採用。入力・数字・稼働灯は同時に変わり、砲台の角度は原案どおり。ソケットの受け面と縁は別々のUV領域を使い、にじみを1枚の内蔵発光テクスチャに焼いた。灯用の光源や発光板は置いていない。

## 点灯の修正と確認（2026-12-25）

- 旧版のUnity検証で、URPでは消灯状態から発光が有効にならず、Built-inでは赤みが強かった。今回のVRMは数字・稼働灯・砲口を兼ねる線10材質、ガス10材質、隙間4材質、管と艦橋等のガラス2材質に [MToon 1.0](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_materials_mtoon-1.0/README.md) を指定。VRMのバイナリチャンク、動作と灯の外部JSON 3本は旧版とバイト単位で一致。編集原本の .blend は据え置き。点灯設定は書き出し時に適用する。
- emissionColor は芯を sRGB #FF8A33、ガスを #FF6A1A から線形RGBに変換。隙間はガスの線形値の半分。color で点灯時の地色を黒にし、線のαを0.15から1、ガスを0.015から0.34に上げる。消灯時はコアを含め発光0。480コマと異なる全45組の重み0.5ずつ・1ずつで発光RGBと地色RGBAが0〜1に収まることを確認。
- 管のαは0.028、艦橋等は0.055。数字とガラスは片面のBLENDで深度を書き込まない。正面からの重なりに合わせ、数字は最奥の1から最前の3まで描画順のオフセットを−9〜0に設定した。
- CyclesではMToonの拡散色・発光・透明度を近似し、鏡面反射を抑えて撮影した。プレビューはAgX、拡大図はStandard。今回Unityは起動していない。URPとBuilt-inで消灯からの切り替え、斜め・背面での透明物の描画順、F144の5番と隙間2か所を要確認。

## 造形と検査

[原案](../../../roughArmed755/id1.py) の寸法、部品配置、刻印の線と砲台の軌道を使用。円周・面取り・曲線の分割数を調整し、8番の彫刻時に生じた表裏重複の微小三角形を除いた。艦尾の壁と通風口を左右の扉に分け、台とガイドを追加。艦首の甲板には[指定SVG](../../../logo/LogicheskiyRomantica_Industry.svg) の7パスを幅270 mmの浮き彫りにした。艦首銘板は通常姿と同じ PenchantManufacture で АМ-ЛГ 755ИУ.ИД1。外装にLTI印は使っていない。

- [通常姿](../../ID1/755IU-ID1-WIP.vrm) のF1を拡縮せず、指定中心を (0, 931, 868) mm に平行移動。ガラス越しを含む6方向1 mm刻みの先頭ヒット、外周、頭部、刻印など608部品を残し、内部230部品を省略。斜めからの隙間まで完全に同じ見え方になる保証はない。保持部品の頂点差は最大0.000082 mm未満。半径174.94103 mm、最寄りの車体面まで中心から202 mm、外接球との余裕27.059 mm。台上面との隙間は約0.20 mm。
- 全高1510 mm、床0 mm、248,672三角形、34材質、191メッシュ、40骨。前脚をHumanoidの左右脚、後脚を追加骨にして履帯4組を各Footに固定。左右の腕8骨は胴内の空骨。全頂点は各メッシュ共通の1骨に重み1。拡縮キー・シェイプキーなし。
- [検査記録](check.json) は保存し直した原本とVRMの全三角形座標、全685コマの骨行列を照合。最大行列差0、Unity用データとの差は5×10⁻¹⁰未満。閉じた殻3,840、裏返り・開いた殻とも0。CoreTrayの往復・保持、両クリップの始終点の頂点差は0 mm。灯の始終差0。
- 毎コマ150組の領域間を三角形BVHで検査。扉・台・中間レール・コアが関わる交差、砲台同士、砲台と中央筐体の交差はいずれも0。固定部同士、同じ領域内、完全包含、コマ間の連続衝突、実物の支持強度は検査外。
- **取付部に重なりあり。** 各コマの交差は CoreTray で100部品組、TurretCycle で92〜100組。軸や蝶番ブロックのほか、伏せた0番のベル、2・6番の枠、5番の放熱板が受け台に入る。受け台の10組は原案の分割数でも同じ組・同じコマ数。形の指定を優先し、そのまま残した。intersections_by_frame は順に部品組数と三角形組数。
- Blender VRM拡張で再読込し、VRM 1.0、40骨、Humanoid 19本の重複なし、10個のExpressionと各バインド数を確認。通常姿と同様に拡張から Duplicated VRM0 bone 警告あり。Unityは起動していない。

## 再生成

リポジトリ直下で実行。通常姿の tools/factory.py にある銘板用OTF、BlenderのVRM拡張（import_testのみ）、Pillowが必要。同名の試作を置き換える。GPU描画は順番に実行し、最後の sheet.py は3枚を横に連結する。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/755IU/Armored/tools'
foreach ($step in @('build','check','reference','import_test','preview')) {
    & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python "$t/$step.py" -- ID1
    if ($LASTEXITCODE -ne 0) { throw $step }
}
python "$t/sheet.py"
~~~

preview.py の末尾の引数を -- detail ID1 にすると、斜めから見た各数字（tube0.png〜tube9.png）、ソケットと銘板の拡大図を .cache/units10/id1armed/ に保存する。

## Unity での再生（2026-12-25、Claude）

Unity 6000.7.0f1、RTX 5060 Ti。URP（MToon10・Lit）と Built-in の両方で、[ArmedPlay](../../unity/ArmedPlay.cs.txt)（URP は [ArmedPlayUrp](../../unity/ArmedPlayUrp.cs.txt) から起動）を実行し、どちらも合格。[結果](unity/play.json)、[切り替えの動画](unity/cycle.mp4)、[5番](unity/digit5.png)、[管の寄り](unity/tube5.png)、[コアの引き出し](unity/tray.png) は URP のもの。

- 有効な Humanoid、全高1510mm、床0mm、拡縮なし。CoreTray 205コマの保持・復帰と TurretCycle 480コマの始終の差は0mm。
- 全消灯で橙の画素は0。0〜9の10数字すべてで点灯を、描いた絵の橙の画素数でも確かめた（最少は1番の5,648画素）。
- 最初の版は、URP で全部の灯が点かなかった。休止時の発光が0の標準材質は、読み込み時に発光が無効になるため。灯とガラスの材質を MToon にして直した。
