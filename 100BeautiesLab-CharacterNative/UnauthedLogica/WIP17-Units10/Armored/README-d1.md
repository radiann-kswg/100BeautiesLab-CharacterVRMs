# 755IU.LD1 チェティラッシレ 武装姿・VRM 1.0 試作

2026-12-26　GPT（Codex / GPT-6）制作・検査。監修前。[VRM](../755IU/Armored/LD1/755IU-LD1-Armored-WIP.vrm)・[編集原本](../755IU/Armored/LD1/755IU-LD1-Armored-jointed.blend)・[プレビュー](../755IU/Armored/LD1/preview.png)・[検査記録](../755IU/Armored/LD1/check.json)

## d2 への引き継ぎ

Blender ワールドの mm。機体左 +X、前 −Y、上 +Z。以下の Grip と Socket はすべて回転なし（xyzw = 0,0,0,1）、倍率1。銃口方向 (0,−1,0)、接続面の上 (0,0,1)。接続原点は手首中心から下92 mm、銃の受け中心から上148 mm。各武器は F121〜145 の姿で使う。

| 機体 | LD1 の骨と座標 | 相手の骨と座標 | 該当する装甲に加える平行移動 |
|---|---|---|---|
| LE2 単砲 | GunGripR (0,150,860) | GunSocketR (−522,−703,860) | (−522,−853,0) |
| LR1 単砲 | GunGripR (0,150,860) | GunSocketR (−522,−558,860) | (−522,−708,0) |
| LR3 二丁・右 | GunGripR (−245,150,610) | GunSocketR (−522,−648,860) | (−277,−798,+250) |
| LR3 二丁・左 | GunGripL (+245,150,1110) | GunSocketL (+522,−648,860) | (+277,−798,−250) |

- d2 では Socket のワールド行列 × Grip のワールド行列の逆行列を適用。単砲は左右両方の Grip 以下に同じ右用行列を掛ける。GunGripL (0,450,860) は後半部の基準。二丁は左右別。装甲418点を [armed4.blend](../roughArmed755/armed4.blend) の装着3シーンに合わせた位置差は最大0.00023 mm未満。比較は仕上げ後の頂点にラフの配置行列を適用したもの。装備者との交差検査は d2 側。
- GunSpinR/L のローカル +Z が砲口を向く。単砲はともに (0,0,712) で回転 X+90°。この姿勢に同じローカル Z 回転を右から掛けると同軸。二丁は右 (−172,0,462)、左 (172,0,962)。回転用の骨までを用意。連続回転中の干渉は未検査。
- 変形後の Core は (0,−780,790) で正面を維持。装甲と独立。台とレール（Tray・SlideA・SlideB・BaseRail）も銃から外す。Core だけを相手の GuestCore へ渡す。相手の格納中心はラフで (0,430,915)。コアや通常姿の脚・胸・頭を銃には使っていない。
- [read.py](tools-d1/read.py) の Model.matrices は Blender 座標・m のスキン行列。骨の原点にはレスト行列を掛け戻す。check.json の motion → ToGatling / ToTwin → world_blender_m が終端の骨行列、d2 が上表の装着行列（m）。

## 再生と造形

.blend は CoreTray F1。Action 切替時に全骨のポーズをクリアし、終了コマを合わせる。4本とも24 fps。VRM の glTF アニメーションにも収録。Unity 用の外部 JSON は tracks の bone に data を1コマずつ適用。rotation が true なら localRotation（xyzw）、false なら localPosition（xyz、m）。左右反転を含む Unity への座標変換済み。

| クリップ | コマ | 動き |
|---|---:|---|
| CoreTray | 205 | 胸に扉なし。3段レールで440 mm前進し F88〜118 は保持、F205 で格納 |
| ArmsCycle | 96 | 左1〜4、右1〜4の順。各12コマで砲口と内筒が48 mm前進・復帰 |
| ToGatling / ToTwin | 各145 | F1〜24 台を前へ、F25〜36 レールを畳みコアを待機位置へ。F37〜98 受けとすね、両側の覆い、砲身束、留め具を畳む。F99〜111 軸合わせ、F112〜121 留め具を閉じ、F145 まで保持 |

[ラフ](../roughArmed755/armed4.py) の左右209点ずつを複製せず全形態で共有。各メッシュは1骨・重み1。材質と骨でまとめ、.blend の parts と VRM のノード extras.parts に部品ID・先頭三角形・枚数を記録。左腰は [7図形の型](../fromCodex/Industry-mark/README.md) を幅41 mmに等比縮小し、ロゴと右腰の60を深さ0.60 mm、АМ-ЛГ 755ИУ.ЛД1 を0.42 mm彫刻。機番は通常姿と同じ Brand06 と Brand00 の数字。型番は zero-numeral 版。字形は [PenchantManufacture](https://github.com/radiann-kswg/PenchantManufacture_ImageAssets)、© RadianN_kswg／ラジアン（柏木主税）、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。再配置、縮尺調整、彫り込み。ライセンスは字形に適用。

- 砲口の内筒に合わせ、前の固定環3枚・帯・フランジに通し穴を加工。外筒の内側を短縮し、干渉するねじ2組を移動。足の天板は潰れた面取りを5→4.8 mmに修正し、分割線とねじを追加。足首板・ピストンの端、すね裏、支柱下端を詰め、支柱内側の案内と留め具を外へ7 mm逃がした。
- [通常姿](../755IU/LD1/755IU-LD1-WIP.vrm) の F1 から全746部品を原寸で使用。中心を (0,0,174.7) から (0,0,790) へ移動。元のロゴと刻印も保持。元VRMに LTI 名の単独ノードは見当たらず。橙と赤の常時灯はコアと外装で計4材質を MToon 1.0 に設定。地色8%、発光成分は線形で1以下。可変灯はなく Expression 0、lights.json は空配列96コマ。

### Humanoid の割当

| 骨 | 対応 |
|---|---|
| hips → spine → chest → neck → head | 腰・胴・胸中心・首・上の覆いの基準。胸から台とコアを支持 |
| left / right Shoulder → UpperArm → LowerArm → Hand | 左右の支柱と砲身束に沿う空骨 |
| left / right UpperLeg → LowerLeg → Foot | 腰からすね、足裏側の受け。各 Foot の子 GunGrip が片側の装甲一式を保持 |

## 検査と残る交差

全高1,300 mm、単砲1,100 mm、二丁は各800 mm。228,800三角形・11材質・95メッシュ・44骨。Humanoid 19本の重複なし。拡縮キーとシェイプキー0。VRM 拡張で 1.0 として再読込し MToon 4材質を確認。拡張の Duplicated VRM0 bone 警告あり。Unity での表示・再生は未検査。

- .blend と VRM の静止三角形座標が一致。外装と台の閉殻459、コアの閉殻765。開いた殻、裏返り、零体積は0。通常姿とのコア頂点差は最大0.000030 mm未満。全591コマの骨行列差は最大0.000001未満、外部 JSON との差は5×10⁻¹⁰未満。ループ2本の始終差、台の往復差、3本の保持中の差は0 mm。
- コア外接球半径174.78934 mm。全コマの装甲との最小余裕2.2106 mm以上。独立に格納から440 mmまでを0.5 mm刻みで測り、標本間の移動を見込んだ余裕の下限1.9606 mm。支えの台上面とコア実頂点の隙間は0.10 mm。台とコアを同じ動きにしている。荷重と支持強度は未検査。
- 床下への沈み0。CoreTray、ArmsCycle は両足接地。変形は F73 まで両足裏を床に置き、F74 以降は足が銃の受けになるため空中で組む。全コマの右・左の最低点は foot_min_z_mm_by_frame。各側の装甲の異なる剛体移動は同時に最大4つ。
- 25区画の全300組を毎コマ検査。外接球・境界箱で除外し、残りを三角形 BVH で比較。CoreTray と ArmsCycle は固定取付部52組だけが交差し、動く台・コア・砲口の交差は0。静止時の同じ骨の684組は static_F1.same_bone に記録。元からあるねじと座、環と管、積層板などの差し込みと、追加した分割線・ねじの取付を含む。完全包含、コマ間の連続衝突、固定の各差し込みの妥当性は未検査。
- **変形には交差が残る。** 以下は左右を合わせた区間。各部品IDの全区間は check.json の motion → 各クリップ → part_intervals、部品名は armor_ids。接面を含み、数値上の接触と食い込みを区別しない。特に支柱と回転部の逃げ、側板と受けのボルト座は可動機構として詰める余地がある。

| 区間 | 該当する部品 |
|---|---|
| F1〜36 | 左右 Hood のひさしと覆いの中央継ぎ目 |
| F1〜37 | Pylon の放熱板・帯と Rotor の根元・芯。ラフの取付部 |
| F1〜41 | Hood と Pylon 上端。F37〜39 は抜け際に取付ねじも干渉 |
| F87〜145 | Hood と Shoe の側軸・ナット。単砲の左は F88 から |
| F89〜145 | Belt と Shoe の側軸・ナット |
| 単砲 F111〜145 | 左右 Rotor の半環と中央の芯。軸結合の突き合わせ面 |
| F118〜145 | Pylon が閉じると単砲は Rotor の背筋と環、二丁はランナー・発熱線・ねじと帯が重なる |

プレビューは VRM を読み直し、立ち姿・斜め後ろ・単砲・二丁の順に Blender 5.3.1 / Cycles / OptiX / RTX 5060 Ti で1枚ずつ撮影。武器の2枚では待機中のコアと支持具だけを撮影対象から外した。MToon は Cycles で近似。

## 再現

リポジトリ直下から、新規出力先で実行。[tools-d1](tools-d1/) は Armored/tools、tools-lukka、755IU/Armored/tools を参照。通常姿の 755IU/tools と WIP13/capture.py、書体ファイル、Blender VRM 拡張、Pillow が必要。build は既存の機体フォルダがあれば停止する。今回の制作は各 Blender 処理で -- trial LD1 を指定して .cache/units10/armed-d1/trial に出力し、検査後に新規フォルダへ同一内容を保存した。

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$t = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/tools-d1'
foreach ($step in @('build','check','import_test','preview')) {
    & $b --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 4 -P "$t/$step.py" -- LD1
    if ($LASTEXITCODE -ne 0) { throw $step }
}
& "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" "$t/sheet.py" LD1
~~~
