# オクタナ 30　上段の受けを連動する Relay30

[Unityで撮影した比較](index.html)　[通常VRM](Models/7274IS30/7274IS30-WIP.vrm)　[編集用Blender](Blender/7274IS30-Relay30.blend)　[後退試験](Physics/README.md)

未採用試作。モデルは 86dbc430be87。左右490の棒側受けと裏当てを一体で動かし、有効な掛かりを伸ばした。通常時の外周を保ちながら継ぎ目の接触時間を短縮した。上レールとの重なり、受けの固定、応力の収束が残る。既存の配置・走行クリップの選定は維持。

## ClaudeのFixedReliefとの照合

共通の基準は [SeatStrong](../SeatStrong/) 744fe74e1244。Claudeの FixedRelief/Trials/30-contacts.json と 30-stress.json の試験版は283e6be22978。蓋と頬の加工により局所1,097時点の対象は10→6組、全身817時点では1,190→1,186組。右蓋G020のピークが5.313→14.107 MPa、再細分の差が約535%に達したため、この加工は取り込まない。[出典の識別値と全身比較](comparison.json)

[Bridge30](../Bridge30/) 72bfdc6334aa の374メッシュで頂点・法線・三角面・材質番号を維持。左右に子軸を1つずつ設けた。展開F42〜62で軸受けを裏当てごと閉時基準の+Zへ1.92 mm送り、F144〜164で戻す。相対移動は36.078→34.158 mm。実働部14.6 mmの軸方向で[最小の掛かり](engagement.json)は左右12.942→左14.203、右14.207 mm。全行程を1/32コマで測定。これは部品形状の軸方向投影で、全面接触や締結を保証しない。

上段の埋め板はF21〜25に0.20 mm離し、軸受け移動後のF72〜86に面一へ戻す。帰路は206−F。離したままにした対照Stopでは左右とも接触検出が消えたが、通常姿の斜め外周が最大8画素変わる。レールの面を板へ移すSlotは新たな交差が出た。両案とも保留。

|全身の部品名で照合した版|交差組|途中のみ|延べ組時点|
|---|---:|---:|---:|
|SeatStrong|1,190|385|345,270|
|Bridge30|1,173|372|345,700|
|受けの連動のみ|1,173|372|345,700|
|Stop|1,171|372|344,450|
|Slot|1,185|386|348,408|
|Relay30|1,173|372|344,732|

[GPU検査](After/30.json)はF1〜205を1/4コマ、817時点。比較表はhitsの開始・終了を含む区間から再集計し、途中のみはF1・88・118・205に出ない組と定義。検査器の内部カウンタとは集計方法が違う。Bridge30との差は左右の埋め板と上レールの2組だけ。各625→141時点、F85.5〜120.5が残った。新規検出時点なし。接合面と意図しない干渉を含む。閉時は左右の扉側・棒側受けとレールの4組が残り、頬と扉側受けも序盤に接触する。[重点20組](gaps.json)の6,529時点では棒と窓0.250、棒と上レール約0.270、棒と蓋2.318、棒側受けと頬0.345 mm。連続時刻、内包、荷重による変形は別途検査が必要。

## 端部の強度比較

[結果](evaluation.json)　[一端](stress.json)　[他端](stress-far.json)。ServiceStrongと同じ近似でE 68,900 MPa、ν 0.33、棒端約16.86 N。支持位置は実際の掛かりの25%・75%。各端72条件。受け連動のみの試験体2f2d685cebbbと最終版の6部品について形状と動作を親まで照合し、埋め板を含まない単体計算の結果を使用した。

|最大値|一端 Bridge→Relay|他端 Bridge→Relay|
|---|---:|---:|
|支持反力 N|106.99→106.99|118.25→103.26|
|受け面の平均圧力 MPa|3.020→3.020|3.683→2.850|

他端の再細分ピークは比較6部品で各2.36%以上低下。細分化に伴う差は一端最大39.6%、他端41.9%で、比較目安10%を満たさない。強度の合格判定は保留。案内・ロックの造形、組立状態の荷重経路、衝撃・疲労は未検証。

## 実機再生と再検査

[Unity 6000.7.0f1のPlay Mode](Unity/play.json)で11・273・30・27・280の全5機を確認。30は165骨、212チャンネル、205コマ、揺動49標本、走行398標本。復帰差0 mm。GPUの変形途中の最低点はF80.75で−0.00016 mm。既存走行の再生と[新しい後退制御のPhysX試験](Physics/README.md)を区別する。

[RTX 5060 Tiでの61方向](angles.json)でSeatStrong比、F88外周差0、内部最大2画素、F1外周差最大36画素。0.5 mm/画素。[Bridge30との比較](support-gpu.json)ではF1・88・118・205の12万方向の支持高差0。Blender 5.3.1で保存し直した[5動作](Blender/7274IS30.json)を開き直し、[21姿勢の境界差](Blender/7274IS30-bounds.json)最大0.00232 mm。

1. 複製した作業環境で[Bridge30の依存先](../Bridge30/README.md)を使用。FIXEDRELIEFは上記のClaude提供フォルダに合わせる。Python 3.12、BLAS各1スレッド。リポジトリ直下から relay.py、audit.py、angles.py、check.py、engagement.py、gaps.py を実行。
2. 比較用には relay.build のrootを .cache/relay30 配下の bearing、stop、slot に変え、それぞれ stop=0、seat=False、stop=0 と aperture=True の併用 として出力。各出力をfleet.HEREに指定しaudit.py同様にAfterを作ってからcompare.pyを実行。guide.pyは退避量の予備比較。
3. strength.py に --specimen を指定してbearingを計算し、さらに --far を加えて他端を計算。--specimen を外すと最終版で計算する。BlenderはBridge30と同じ引数でこの版のblend.pyをbuild、reopenの順に実行し、Pythonでreopen.py 30、evaluate.pyの順に照合。
4. 隔離Unityの .cache/contact5/Project に[再生検査](Unity/Relay30Play.cs)を配置。Assets/Relay30Trialの30をこの版にして残る4機はBridge30の比較と同じ版を使用。隣のRelay30Resultに同版の付属JSONを用意し、-batchmode -force-d3d11 -job-worker-count 2 -executeMethod Relay30Play.Begin を実行。物理とBlenderは低優先度、CPUは各2論理コアまで。
