# 武装12機の試作とUnity再生

[00・07・124・14・82の選定版とURP検査](SupportBuild.md) ／ [4機の形状比較](../Supports/index.html)

00・07・124・14を追加し、82は一体刃を残して支持部を更新した。最初の8機の表と3,371コマの再生記録は、82の更新前の版を含む。

## 最初の8機

[通常27機と武装27機の比較へ](../PairReview/index.html) ／ [Unityの検査記録](Validation/Unity.json) ／ [ID1 走行動画](Validation/ID1-drive.mp4)

各機フォルダに、同じ版のVRM、再生JSON、編集用の jointed.blend と検査記録を収録した。配置版への差し替えと完成判定は別工程。通常姿は配置版を維持した。

| 機番 | 採用案 | 実装した箇所 | Unity での確認 |
|---|---|---|---|
| [89](7274IS89/) | B | 連続する4×4の枠と、後脚にかかる手前で終わる下段 | [16口](Validation/89-ArmsCycle.png) |
| [189](7274IS189/) | A | 4段の受け、短い頬、前輪と腹下の空間 | [側板と車輪](Validation/189-ArmsCycle.png) |
| [LE2](755IU-LE2/) | B | 門の両肩の窓を残し、肩裏のストッパーを支持 | [受領姿勢](Validation/LE2-GuestDock.png) |
| [LR1](755IU-LR1/) | A | 逆膝の前後と二股を開け、肩裏を16 mm引く | [受領姿勢](Validation/LR1-GuestDock.png) |
| [82](../Supports/82/BaseA/) | A | 830 mmの一体刃、胸の間隔60 mm | [待機](Validation/82-ArmsCycle.png)・[振り下ろし](Validation/82-ArmsCycle-69.png) |
| [225](7274IS225/) | A | 幅970 mm、送り台31枚の端栓とループを調整 | [5列の出口](Validation/225-ArmsCycle.png) |
| [06](7274IS06/) | A | 六輪を保ち、中列と後列へ向けて台座の高さを変更 | [6基と脚](Validation/06-ArmsCycle.png) |
| [ID1](755IU-ID1/README.md) | B＋長履帯 | 四脚の通常姿と分け、武装姿を戦車型に変更 | [表示5](Validation/ID1-ArmsCycle-144.png)・[履帯](Validation/ID1-TrackDrive.png) |

[89・189](Ports.md) ／ [LE2・LR1](Hosts.md) ／ [82・225](BladeFeed.md) ／ [06](Drive06.md) ／ [ID1](755IU-ID1/README.md) に原本の再生成と検査方法を記載した。

## 再生方法

1. UniVRM 1.0対応の隔離したUnityプロジェクトへ、対象機の `-WIP.vrm` と同じ接頭辞の `-tray.json`、`-cycle.json`、`-lights.json` を一緒に読み込む。LE2・LR1 は `-dock.json`、ID1 は `-drive.json` も使う。
2. シーンに置いた VRM ルートへ [StanceMotion.cs](StanceMotion.cs) を追加し、各 JSON を同名の欄へ指定する。以前の ArmedMotion との併用を避ける。入力には機番と動作の一致を確認した組を使う。
3. Play Mode で Sequence を切り替える。CoreTray はコア台、ArmsCycle は武装、GuestDock は受け側、TrackDrive は履帯。Autoplay を外すと Frame で1コマずつ確認できる。VRM 単体での再生可否はビューアに依存する。

## Unity 6.7での検証

Unity 6000.7.0f1、Built-in、Direct3D 11、RTX 5060 Ti。Play Mode で各実体をインスタンス化し、24 fps で計3,371コマを更新した。8機のコア台各205、7機の武装各96、ID1の表示台480、LE2とLR1の受領各145、ID1の走行289。全機が有効な Humanoid。ID1 は数字が全点灯強度に達したとき、発光マップのある4材質から点灯を読み、0〜9と照合した。225 は台が1枚ずつ隣に移るため、台の順番をずらして中心位置を照合。実表面は [Pitch.md](7274IS225/Pitch.md) に記録した。

[PlaySelected.cs](Validation/PlaySelected.cs) は隔離用 `.cache/wip17/Unity` の Assets に置く。フォルダ名 Selected7 は初回7機検証を引き継ぎ、現在は8機35ファイルを収録する。下記は同じ環境で再検査する例。起動中の本体プロジェクトは使わない。

```powershell
$q = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27-r3/Stance/Selected'
$p = (Resolve-Path '.cache/wip17/Unity').Path
New-Item -ItemType Directory -Force "$p/Assets/Selected7" | Out-Null
Copy-Item "$q/Validation/PlaySelected.cs","$q/StanceMotion.cs" "$p/Assets/"
Copy-Item "$q/*/*-Armored-WIP.vrm","$q/*/*-Armored-*.json" "$p/Assets/Selected7/"
& 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe' -batchmode -force-d3d11 -job-worker-count 2 -projectPath $p -executeMethod PlaySelected.Begin -logFile "$p/../selected.log" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Unity failed' }
python -B "$q/Validation/collect.py"
```

表面交差は動きの異なる骨同士をコマ単位で検査した。常に同じ位置関係の部品、完全な内包、全コマ間の連続判定は範囲外。ID1の走行は個別に測定。LE2 と LR1 は旧LD1との位置照合に元からある胸と右腕の重なりが残る。今回の Unity の受領再生は各機単体。最新版同士の合体再生と URP での検査は含まない。
