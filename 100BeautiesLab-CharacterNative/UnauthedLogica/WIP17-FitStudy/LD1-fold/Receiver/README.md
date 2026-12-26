# チェティラッシレを受け取る3機の合体試作

この試作は武装VRMを2体並べ、使い手とLD1の実骨をUnityで同時に動かす。手が片方しか届かない場合、LR3は二丁に分けずF120で待つ。使い手本来のコアは胴内に残し、受け取ったLD1のコアを背面へ運ぶ。

## Unityで再生

[受け側の制御](LD1Docking.cs)と[固定判定](../GripGate.cs)をUniVRM 1.0入りの検証プロジェクトに置く。武装VRMをモデルごとの対応するJSONとともに読み込み、使い手とLD1を同じ親の下に等倍で並べる。1 Unity unitを1 m、正面を+Z、親の拡大率を1とする。モデルの座標はLD1の初期位置と向きから決まる。

| 使い手 | 使い手のJSON | LD1のJSON | 保持 |
|---|---|---|---|
| 755IU-LE2 | 755IU-LE2-Armored-dock.json | 755IU-LD1-Armored-gatling.json | 右手で単砲 |
| 755IU-LR1 | 755IU-LR1-Armored-dock.json | 755IU-LD1-Armored-gatling.json | 右手で単砲 |
| 755IU-LR3 | 755IU-LR3-Armored-dock.json | 755IU-LD1-Armored-twin.json | 左右一丁ずつ |

使い手3機の武装VRMとJSONは [Armed-27-r3/Paired](../../Armed-27-r3/Paired/) にある。LD1の武装VRMとJSONは同じ版で揃える。検証版の照合には [Verification](Verification/) の各ファイルにあるSHA-256を使う。

親に `LD1Docking` を追加し、`hostRoot` と `guestRoot` を使い手とLD1のルート、`hostDock` と `guestFold` を上表の順で指定してPlayする。ほかの動作制御やAnimator Controllerは併用しない。実行中だけVRMの自動更新を止め、姿勢適用後に両VRMのRuntimeを処理する。VRM原本に変更は加えない。

コードで進める場合は `autoplay = false` で `Bind(host, ld1, dockJson, foldJson)` を1回呼び、以後1/24秒ごとに `Tick()` を呼ぶ。先頭への巻き戻しは `Restart()` 。`Frame` はLD1のコマ、`HostFrame` は使い手の背面動作、`Step` は待機を含む通算刻み数。

## 動きと停止条件

- F1〜36でLD1のコアを後方の受けへ運ぶ。位置差0.7 mm以内、回転差0.25度以内で `allowCore` が有効になるまでF36を維持する。
- F37〜51でコアを持ち上げる。F51でLD1を待たせ、12 mm浮かした下に使い手の受け皿を差し込む。着座後はLD1のコアを使い手の `GuestCore` に追従させる。空になったLD1のレールは受け皿の下段へ移す。
- F83〜111で背面を閉じ、試験用の移動台を使って使い手を折り畳んだ外装の反対側へ回す。移動台の経路は168刻み。脚運動や歩行は含まない。
- F111〜120で手を397.742 mm下ろす。LR3は両前腕を内向きに振り、手の中心間隔を1,044 mmから580 mmへ絞る。手首の向きは正面を保つ。単砲は39度傾けたL4の装甲と前腕を離すため、持ち上げ後も225 mm前腕を延ばす。LR1は足先を避けるため、拾い上げ時は330 mmまで延ばしてから225 mmへ戻す。
- 受点 `GunSocketR/L` と柄 `GunGripR/L` の位置・角度を毎刻み照合する。コアと同じ許容値で `allowRight` と、二丁時は `allowLeft` を独立に読み取る。必要な全点で3刻み連続して固定できた場合にだけF121へ進む。二丁のみ橋を戻し、F135から両腕を開く。途中で固定を失った場合も再固定するまで止める。
- 前腕上の点検板は実行中の複製メッシュでのみ前腕骨へ割り当てる。読み出し可能なVRMを使用する。掌の電極と握りの高さ差2.50 mmに対し、手首を2.75 mm上げて0.25 mmの隙間を確保した。

## 交差検査

Unity 6000.7.0f1 のPlay Modeで、GeForce RTX 5060 Tiを使って描画した。F36とF120で固定許可を遅らせ、待機中も含めて1,102姿勢を記録した。各機で本体間と追加金具対両機の表面交差は0組、金具の寸法変化は0 mm。手と柄の保持中の最大ずれは表の値に切り上げた。

| 計測記録 | 姿勢 | 追加金具 | 保持ずれの上限 | 橋 |
|---|---:|---:|---:|---|
| [LE2](Verification/LE2-vs-LD1.json) | 366 | 44 | 0.000067 mm | 保持 |
| [LR1](Verification/LR1-vs-LD1.json) | 366 | 44 | 0.000067 mm | 保持 |
| [LR3](Verification/LR3-vs-LD1.json) | 370 | 57 | 0.000109 mm | F121で分離開始 |

[Unity計測用コード](../Clearance/LD1Test.cs) が隔離プロジェクト `.cache/wip17/Unity/` に記録する `DockResults/<機番>.txt` の実骨名と同名の `.bin` の全時刻の行列を使う。同じ実行で読み込んだ `Assets/DockTrial/` のVRMを差し替える前に、リポジトリのルートで次を実行する。Blenderの実行名は環境に合わせる。

```powershell
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 1 -P "100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/LD1-fold/Receiver/audit.py" -- LR3,LR1,LE2
```

[検査コード](audit.py)はポーズごとの三角形をVRMと実骨列から復元し、動作中の点検板の割り当てと頂点数を照合する。結果は `.cache/wip17/detail27/receiver/<機番>-vs-LD1.json` 。`hits` は使い手とLD1の交差、`fittings.guest` と `fittings.host` は追加金物と各VRMの交差を示す。行列の重複判定では並進を0.001 mm、回転成分を0.000001刻みに丸め、表面検査には元の姿勢を使う。

`surfaceClear` はこの3種類について全記録姿勢で表面交差がなかったことだけを示す。同一機内の干渉、金物同士、完全な内包、コマ間、荷重、転倒安定性はこの値の対象外。伸縮部は剛体を重ねた試作で、スリーブ内面の加工は含まない。
