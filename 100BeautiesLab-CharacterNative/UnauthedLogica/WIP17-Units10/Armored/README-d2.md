# 755IU 武装姿 d2　LE2・LR1・LR3

2026-12-26　GPT（Codex / GPT-6）制作・検査。作者監修前の VRM 1.0。座標は Blender の mm で左が +X、正面が −Y、上が +Z。3機とも格納時の全高 1,510 mm。

| 型・機番 | 成果物 | 三角形 | 材質（MToon） | メッシュ | 骨 | Expression |
|---|---|---:|---:|---:|---:|---:|
| LE2・23 | [VRM](../755IU/Armored/LE2/755IU-LE2-Armored-WIP.vrm)・[原本](../755IU/Armored/LE2/755IU-LE2-Armored-jointed.blend)・[プレビュー](../755IU/Armored/LE2/preview.png)・[合体](../755IU/Armored/LE2/LE2-with-LD1.png)・[行列](../755IU/Armored/LE2/LE2-with-LD1.json)・[検査](../755IU/Armored/LE2/check.json) | 229,570 | 22（15） | 87 | 34 | 10 |
| LR1・50 | [VRM](../755IU/Armored/LR1/755IU-LR1-Armored-WIP.vrm)・[原本](../755IU/Armored/LR1/755IU-LR1-Armored-jointed.blend)・[プレビュー](../755IU/Armored/LR1/preview.png)・[合体](../755IU/Armored/LR1/LR1-with-LD1.png)・[行列](../755IU/Armored/LR1/LR1-with-LD1.json)・[検査](../755IU/Armored/LR1/check.json) | 230,776 | 22（15） | 96 | 36 | 10 |
| LR3・53 | [VRM](../755IU/Armored/LR3/755IU-LR3-Armored-WIP.vrm)・[原本](../755IU/Armored/LR3/755IU-LR3-Armored-jointed.blend)・[プレビュー](../755IU/Armored/LR3/preview.png)・[合体](../755IU/Armored/LR3/LR3-with-LD1.png)・[行列](../755IU/Armored/LR3/LR3-with-LD1.json)・[検査](../755IU/Armored/LR3/check.json) | 247,678 | 21（14） | 96 | 35 | 9 |

## 動きと灯

全て24 fps。編集原本は CoreTray F1。Action 切替時は全骨のポーズをクリアし終了コマを合わせる。VRM の glTF アニメーションにも収録。外部の tray / cycle / dock.json は tracks の bone に data を順に適用。Unity 座標で rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）。灯の切替は ArmsCycle に合わせて lights.json の expressions 順に weights[F−1] の全値を指定し、終了時にクリアする。各 custom Expression は isBinary で emissionColor を1材質に適用。光源色はラフの橙と赤。常時灯の地色は8%、発熱線は真鍮地に橙。

- CoreTray は205コマ。F1〜16 で蝶番の案内を116 mm前へ、F16〜44 で胸板を90°跳ね上げる。F44〜88 で台を552 mm前進。F88〜118 は保持し、逆順で格納する。
- GuestDock は145コマの片道再生。F1〜12 で戸を69 mm後退、F12〜34 で左右各199 mm開く。台を534 mm後退、F64〜82 の受取位置から戻し F112 で収納、F145 で閉じる。受取後のコアを GuestCore に追従させる。ホストに LD1 のメッシュは入れていない。検査は台が空の往路も外接球を置いた。
- ArmsCycle は96コマのループ。LE2 は F4 から5コマごとに in0〜7 を加え、4入力ずつの NOR 出力を消す。共通遮断板を82 mm上げて F56 で左右の入力を同時に消灯。左手の刃が F69 で59°上がり、F83 に戻る。F95 で遮断板が戻り両出力を再点灯。
- LR1 は左右の2対ずつを順に点灯し、各側の積の論理和を反転して出力。F27〜49 に両肩の二股の前刃は外へ17°、後刃は内へ18°回して閉じ、F66〜93 に開く。閉じた時の最大高さは約1,546.89 mm。
- LR3 は [ラフ](../roughArmed755/armed4.py) の脚の付け根に独立した4灯がないため、既存の各脚の発熱線2本と胸の入力管群を右後・左後・右前・左前の順に連動。F4・17・30・43 で in0〜3、F55 から4コマ刻みで sum0〜3 を点灯。F70〜81 で中央の出力を灯す。骨は胸の静止トラックで長さを保ち、光だけで合流を表した。

## 形と出典

[armed4.blend](../roughArmed755/armed4.blend) の単独と装着シーンの共有部品を確認し、単独側の実メッシュと閉じた後扉を使用。仮コアは通常姿 755IU-各型-WIP.vrm の F1 に置換。中心を (0,0,174.7) から (0,0,915) へ平行移動。順に745・735・789部品を全て維持し、頂点差は最大0.000060 mm未満。コアの刻印も残した。LTI 名の独立部品は見当たらず、外装には追加していない。

- 胸の裏板の幅、高さと奥行き、胸板の裏面、上帯の前縁を詰めた。胸の蝶番・スライド案内、前後各3段の台とレールを追加。後扉の幅を94.8%、高さを92%にして中央の合わせ目を分離。戸枠とレールを避けてから横に開く。外板の分割線とねじを追加。
- LE2 は左右の支えの前端と遮断板の裏面を詰め、左手の刃の根元を短縮。LR1 は肩の刃の根元をガード上面と胴の外側に収めた。両機とも刃の回転軸を追加。LR3 はコアを原寸で残し、腕と脚のピストン、蛇腹、止め輪の円周を24から12分割へ削減。
- [Industry-mark](../fromCodex/Industry-mark/README.md) の7立体を左肩に等比で差し引き、АМ-ЛГ 755ИУ.ЛЕ2／ЛР1／ЛР3 と右肩の23／50／53を彫った。図案幅は LE2・LR1 が59 mm、LR3 が30.68 mm。深さはロゴと数字0.60 mm、型番0.42 mm。LR3 の側面は肘が近く、斜めからは刻印の一部が隠れる。字形は通常姿の数字（0 は Brand00）と PenchantManufacture-zero-numeral.otf。[PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。再配置・縮尺変更・彫り込み。ライセンスは書体に適用。

| Humanoid | 対応 |
|---|---|
| hips → spine → chest → neck → head | 腰・胴・前室中心・首・頭。胸から扉、支持具、コアを分岐 |
| left / right Shoulder → UpperArm → LowerArm → Hand | 肩・上腕の支え・前腕・手首。右 Hand の子に GunSocketR、LR3 は左にも GunSocketL |
| left / right UpperLeg → LowerLeg → Foot | 股・膝・足首。脚は一体で Foot に固定。LR3 は前脚を割り当て、後脚は hips 下の RearR / RearL |

## LD1 との接続

[LD1](README-d1.md) の VRM を読み、ToGatling／ToTwin F145 の GunGrip とホストの GuestDock F145 の GunSocket を照合。各機の *-with-LD1.json は Blender 座標の **m**、行ごとの配列。接続先ワールド行列 × 接続元ワールド行列の逆行列を、変形後の点に左から掛ける。銃は装甲418部品。単砲は両側とも R、二丁は R / L を別に適用。台とレールは移さず、通常姿 F1 由来の LD1 コア746部品だけに C を適用。LD1 の検査記録と原本・武装 VRM・ラフの SHA-256 を照合した。

| 型 | R の移動 mm | L の移動 mm | 手首で交差した部品組 |
|---|---|---|---:|
| LE2 | −522, −853, 0 | R と同じ | 2 |
| LR1 | −522, −708, 0 | R と同じ | 2 |
| LR3 | −277, −798, 250 | 277, −798, −250 | 4 |

C は (0,1210,125) mm 移し、後室中心 (0,430,915) に収納。各銃の keyway と socket、coupler と wrist plug の差し込みだけが交差。使い手の他部位、LD1 コア、左右の別銃との交差は0。LD1 内部の変形中の交差は d1 の記録を参照。合体したままの動作は未検査。

## 検査

- 保存した .blend と VRM の静止三角形は一致。全メッシュ1骨・重み1。拡縮キー、シェイプキー、開いた殻、裏返り、零体積は0。外装の閉殻は603・567・648、コアは762・752・806。
- 各446コマの骨行列差は最大1.79×10⁻⁷未満、外部 JSON との差は5×10⁻¹⁰未満。始終差、保持中と前台の往復差は0 mm。全脚の最低点は全コマ0 mm。check.json の motion 内 foot_order と foot_min_z_mm_by_frame に記録。
- 可動区画を含む各208・255・187組を毎コマ三角形 BVH で検査し、交差0。前扉は直動1 mm・回転0.25°刻み、後扉は1 mm刻みでも交差0。前後コアの外接球半径は174.790 mm未満。0.5 mm刻みの経路検査で標本間の移動を見込んだ装甲との余裕は前6.96 mm以上、後14.96 mm以上。可動レールは毎コマ14.84 mm以上。両台の中央上面から実頂点の最低点まで約0.10 mm。
- 静止時の外装の交差は static_F1 に部品名で記録。同一骨／別骨の組数は891／105、873／98、1,233／147。鋲と座、側壁と脚や腕の支え、排熱溝と側板、軸とガードは取付の差し込み。別体に加工する場合は LE2 の入力線の合流端、LR1 の後刃の発熱線452・461と底板、LR3 の背の発熱線370・539と上蓋に逃げが必要。固定部分のためラフの形を維持。固定全組の妥当性、完全包含、連続衝突、支持強度は未検査。
- Blender の VRM 拡張で3機を再読込。Duplicated VRM0 bone 警告あり。VRM 1.0 の Humanoid は各19本で重複なし。全発光バインドを確認。96コマと各2項目の同時指定（各0.5、各1）で線形RGBは0〜1。Unity は未検査。
- 保存後の VRM を読み、Blender 5.3.1 / Cycles / OptiX / RTX 5060 Ti で1枚ずつ撮影。プレビューは ArmsCycle（F44・33・74）、背面、CoreTray F88。合体は各機と LD1 を同一シーンに置いた斜め前と斜め後ろ。MToon は Cycles で近似。

## 再現

[tools-d2](tools-d2/) は tools・tools-lukka・tools-d1 の処理を転用。755IU/tools、WIP13/capture.py、書体、VRM 拡張と Pillow が必要。リポジトリ直下で実行。今回の作業は各末尾の型の前に trial を付け、.cache/units10/armed-d2/各型/trial に出力して検査後に同一内容を新規保存した。以下は出力先が存在しない場合の手順。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools-d2'
foreach ($u in 'LE2','LR1','LR3') {
    foreach ($step in 'build','check','import_test','preview') {
        & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 4 -P "$t/$step.py" -- $u
        if ($LASTEXITCODE) { throw $step }
    }
    & "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" "$t/sheet.py" $u
    if ($LASTEXITCODE) { throw 'sheet' }
}
~~~
