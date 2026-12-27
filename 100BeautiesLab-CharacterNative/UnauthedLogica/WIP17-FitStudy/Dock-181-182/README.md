# アリス（7274IS181）＋ルッカ（7274IS182）　武装姿の合体　VRM 1.0 試作

2026-12-27　Claude 制作・検査。監修前。今の形の武装 VRM 2 機（[181](../../../../Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Armed/7274IS181/7274IS181-Armored-WIP.vrm)・[182](../../../../Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Armed/7274IS182/7274IS182-Armored-WIP.vrm)）をそのまま読み、受け金具だけを足して 1 つの VRM にした。旧い WIP10/dock07.py は使っていない。

| 成果物 | 内容 |
|---|---|
| [7274IS181-182-Docked-WIP.vrm](7274IS181-182-Docked-WIP.vrm) | 合体 VRM。静止姿は合体後。クリップ Dock（205 コマ、F1 分離、F205 合体）と GunCycle（96 コマ、合体したまま 181 の腕と履帯が動く） |
| [-dock.json](7274IS181-182-Docked-dock.json)・[-cycle.json](7274IS181-182-Docked-cycle.json) | Unity 座標の外部 JSON。形式は武装 VRM の *-tray.json と同じ |
| [docked.png](7274IS181-182-docked.png)・[steps.png](7274IS181-182-steps.png)・[dock.mp4](7274IS181-182-dock.mp4) | 合体後の 4 方向、12 コマの流れ、205 コマの動画（24 fps）。保存した VRM を読み直して Cycles / OptiX（RTX 5060 Ti）で撮影。MToon は近似 |
| [check-pairs.json](check-pairs.json) | 全コマの三角形交差（[region_pairs.py](../../Tools/region_pairs.py)） |

三角形 129,204（うち金具 7,608）、材質 11、骨 66（181 の 35 ＋ ルッカ 23 に `L182_` を付けたもの ＋ 金具 8）、メッシュ 324。Humanoid は 181 の割り当て。全メッシュ 1 骨・重み 1、拡縮なし、部品の入れ替えなし。軽量化のため、扉を開けない合体 VRM では見えない内部コア 2 個（約 33 万三角形）を入れていない（User 2026-12-27「適宜軽量化して、重かったらMP4とPNGのみにしよう。」）。コアの骨と台は残してある。元の 2 機の VRM はコア入りのまま。

## User の決定との対応

- 「アリスの胴体と腰部にかけて上下で接続」「腰部下と後部」：上は 181 の背の柱と昇降台、下は 181 の腰の下の受け。
- 「四肢の制御権は…アリスに譲渡…合体後の背面で担う」：ルッカは背中合わせで後ろに付き、四脚を左右へ開き、刃を前へ向けて追加の腕にする（User 2026-12-27「刃（下腿）も追加腕になる形が理想かな。」）。ルッカの頭は後ろ向きのまま（同日「それで構わないよ。」）。
- 「腕部と脚部キャタピラがそのまま運用される」：181 の腕・履帯の骨と動きは変えていない。合体後の GunCycle で交差 0。
- 「スライド変形」：昇降（縦）と引き寄せ（前後）を別々のすべり関節にした。

## 仕組み（Dock の流れ）

受けてから、引き寄せ、最後に固定する（[mechanisms.md](../../DesignSystem/mechanisms.md)）。

| コマ | 動き |
|---|---|
| 1〜57 | ルッカが 181 の後ろ 1,200 mm から 770 mm まで、対角の 2 脚ずつ 4 歩で寄る。18〜40 に 181 の昇降台から水平の腕 2 本が 178 mm 伸び、ルッカの受け筒がそこへ入る |
| 64〜98 | 昇降台が柱を 215 mm 上がり、ルッカを持ち上げる。後脚（64〜110）、前脚（74〜134）を左右へたたむ |
| 109〜124 | 腕が縮み、ルッカを 178 mm 引き寄せる |
| 125〜132 | 15 mm 下ろし、ルッカの背の箱 2 つを 181 の肩の後ろの座へ載せる。箱の隙間に横ずれ止めが入る |
| 132〜142 | 受け筒の回転環が 90° 回って腕の先を留める |
| 130〜166 | ルッカの腰の下の支えが下り、先の足が前へ開いて 181 の腰の下の受けに入る |
| 166〜176 | 受けの左右から錠が 20 mm 入る。以後 205 まで保持 |

合体後のルッカは 200 mm 上、592 mm 後ろ、前後逆向き。全高 1,580 mm、幅 1,652 mm、奥行き 1,666 mm。

## 足したものと、元の VRM から変えたこと

- 金具は [tools/dock.py](tools/dock.py) の `gear()` に寸法で書いた箱と円筒。材質は 181 の Armor・Frame・Steel・Plate・Input・Output。LTI のロゴと新しい文字は入れていない。
- ルッカの後脚の腿の骨に入っていた角形の支え（腰から前脚の付け根へ伸びる桁、左右各 1 殻）を腰の骨へ移した。腿と一緒に回すと前脚の腿を通るため。形と位置は同じ。
- ルッカの刃の骨の原点を膝の軸へ移した。膝は左右軸のちょうつがいだけで曲げ、股は自由に回している。元の BladeCycle（油圧棒に沿った伸縮）は合体 VRM には入れていない。
- ほかの頂点・法線・材質は元の VRM のまま。

## 計測結果

- Dock 205 コマ × 1,352 組：181 とルッカの間、金具との間の交差は 0。途中だけ交差するのは 1 組で、ルッカの左前脚の配管（Service leftUpperArm 134）が自分の胴の Frame に F17〜55 のうち 9 コマ、最大 14 三角形触れる。元の設計では腿が動かないので、歩かせると当たる。残りの 12 組は元の VRM の関節のはまり込み（F1 から同じ）。
- GunCycle 96 コマ × 773 組：交差 0。
- 床：F3 から 6 コマおきに測り、最低点はすべて 0 mm 以上（0.05 mm 未満の誤差）。着地中の刃は床に合わせて解いている。
- Blender 5.3.1 の glTF 読み込みで再読込でき、アクション Dock・GunCycle を確認。`scripts/verify-vrm-layout.py` は Layout OK。
- 未確認：Unity（UniVRM）での取り込みと再生、コマ間の連続衝突、金具の強度、ルッカのコア取り出し（CoreTray）を合体中に動かすこと。前脚の腿は途中の向きを 1 つ通る（乱数探索で当たり 0 の道から選んだ）。

## 監修してほしい点

- ルッカの向き（背中合わせ）と、四脚（追加の腕）の構え。
- 金具の見た目（柱、昇降台、支え）。

## 再現

~~~powershell
$b = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$d = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Dock-181-182'
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/dock.py" -- export
& $b -b --factory-startup --python-exit-code 1 -P "$d/tools/dock.py" -- hits 57 98 124 205      # 静止した交差と床の下見
& $b -b --factory-startup --python-exit-code 1 -t 4 -P 100BeautiesLab-CharacterNative/UnauthedLogica/Tools/region_pairs.py -- "$d/7274IS181-182-Docked-WIP.vrm" "$d/check-pairs.json"
& $b -b --factory-startup -P "$d/tools/shoot.py" -- "<出力の頭>" 1400 1400 48 front 205      # 視点: front rear side top film low
~~~

`dock.py -- scan <1|-1> 0` は四肢の合体姿の総当たり（1 が前脚、-1 が後脚）。全検査は約 20 秒。
