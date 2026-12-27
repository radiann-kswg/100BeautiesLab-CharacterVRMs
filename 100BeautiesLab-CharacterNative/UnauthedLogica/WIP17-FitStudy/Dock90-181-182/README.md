# アリス × ルッカ　武装合体 90°版

[合体と分離の検証画面](index.html)　／　[合体動画](7274IS181-182-Dock90.mp4)　／　[合体VRM](7274IS181-182-Docked-WIP.vrm)　／　[編集用Blender](7274IS181-182-Dock90.blend)

2026-12-27　監修前の試作。マージ eb1348a で取り込んだ [Claudeの水平合体版](../Dock-181-182/README.md) と、二春の書き込み図に基づく別モデル。元の2機、水平版、Unity本体の配置は変更していない。ファイル名が水平版と似ているので **このフォルダのVRMと3本のJSONを一緒に使う**。VRM SHA-256 先頭は 124c4dab6e16。

## 動きと金具

|24 fps|動き|
|---|---|
|F1〜43|同じ方向を向いた2機の間に、アリスの背面から左右の二節リンクを伸ばす。|
|F44〜56|ルッカの左右の腰をつなぐ横桁の筒に、両側からピンを入れる。|
|F60〜103|昇降台が腹側の軸を645から920 mmへ持ち上げる。前脚を先に外へ開き、後脚を遅らせて逃がす。|
|F89〜134|腹側の左右軸で胴を−90°回転。頭は胴に追従して上を向く。前脚は肩の上、後脚は履帯の外を通る。|
|F135〜183|長さ420 mmのリンク2本を左右それぞれ畳み、軸をZ−1140から−373 mmまで引き寄せる。|
|F184〜205|胸側の2本の固定ピンと腰下のロックを差し込む。|
|動画F206〜301|両手のガトリングと、対角で順に動く四本の刃を同時再生。|

glTF座標でXは左、Yは上、Zは前。ルッカ側の軸は (0,645,180) mm。合体時は x=lx、y=740+lz、z=272−ly。前後の腿の長さは元のまま。下腿の刃は膝の左右軸で回る。ルッカの後脚に含まれていた固定桁を腰に割り当てる処理は水平版から継承。アリスの履帯と両腕は元のリグを保持。新規の履帯走行は含まない。

## 再生

- 動画はVRMを再読込し、Cycles / OptiX で撮影。1280×800、24 fps、301コマ。マテリアルはPBR近似。Unityの画像は [Unity/](Unity/) に別収録。
- Blender 5.3.1では F205 から開く。F1へ戻して再生、分離は逆再生。アクションは Dock 205キー、BladeCycle と GunCycle 各96キー。NLAは重複評価防止のためミュート。リグはVRM内のスキンとアニメーションから再構成。撮影用カメラと照明は別スクリプトで生成する。
- Unity 6000.7.0f1とUniVRMで、VRMをシーンに置きルートに [Dock90Player.cs](Unity/Dock90Player.cs) を追加。Dock、Blades、Cycle に同じフォルダの -dock.json、-blades.json、-cycle.json を各々割り当てる。Play で合体後に両動作を反復。Play を外すと Frame または Sample(1〜301) で指定できる。VRMビューア単体でクリップが自動再生される保証はない。
- 合体時の既定姿勢を焼いた単一のVRM 1.0。アリスがHumanoidで、ルッカは追加ボーン。68骨、323メッシュ、132,664三角形。全メッシュが1骨、重み1。水平版同様、閉じた扉の中の非表示コア2個を除外。内部コアの取り出しは個別機で行う。

## 検証結果

[Unity Play Mode](Unity/unity.json) で RTX 5060 Ti と ContactFloor.compute を使用。実際のVRMの合体205・連動96・逆順205の計506姿勢を確認。軸角90°、結合後の軸中心差と分離後の骨位置差は計測上0 mm。最低点は−0.00042 mm。

[整数キー](pairs.json) と [1/4コマ補間](quarter.json) を別検査。後者は合体817姿勢と両動作同時381姿勢を、相対運動のある骨ごとに三角形表面で照合。両機間と新設金具の交差検出は0組。ルッカ内部は合体10組、連動12組が全標本で重なる。元の腰・肩・膝などを含み、すべての内部交差を解消したものではない。同一剛体内の重なり、完全内包、標本間、接続の実強度、重心と転倒は未検証。

## 再生成

リポジトリのルートから Blender の --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P に各スクリプトを指定する。再生成すると同名の試作を更新するため、編集版は別名で保存する。

1. tools/pitch.py で合体VRMと再生JSONを出力。隣の Dock-181-182/tools/dock.py を利用。
2. UnauthedLogica/Tools/region_pairs.py に -- 以降でVRMと pairs.json の絶対パスを渡す。続いて tools/check.py で補間も検査。
3. tools/edit.py で .blend を作成し開き直す。記録は [blend.json](blend.json)。
4. tools/render.py に -- .cache/dock90/x 1280 800 8 action 1-301 を渡し、tools/movie.py で動画化。静止画は出力接頭辞をこのフォルダの Views/x とし、1280 1000 22 four 205、back 205、profile 205、link 50,113,183 を使用。
5. 隔離用 .cache/contact5/Project の Assets 直下に Unity の2本のCSと Normal-Detail5/Contact5 の ContactFloor.cs、ContactFloor.compute を置く。Assets/DockTrial にVRMと動作JSONを置き、-batchmode -force-d3d11 -executeMethod Dock90Check.Begin で起動。結果は .cache/contact5/DockResult へ出る。
