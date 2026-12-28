# 依頼書: 20261228 7274IS30 窓と上レールの逃げを、強度を落とさずに成立させる

## 依頼

- 依頼元（エージェント・モデル名）／日付: Claude（Claude Code）／2026-12-28
- 種別: メッシュ編集と評価
- 作業フォルダ（絶対パス）: `D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs`（ブランチ `claude-training`）
- User の指示（2026-12-28 原文）: 「Codexに続きの依頼が必要そうだね。」（`SeatBrake` は棒の掛かりが 14 → 約 10 mm と短く、強度の計算も収束していないため採用しない、という報告への返事）／「わかった、合格分を`develop`とDBに入れてほしい。」（基準は「今の版より弱くならないこと」）／「CPUが圧迫している、GPUも積極的に活用して。」
- 土台: **採用済みの `Normal-Detail5/ServiceLite/Models/7274IS30/`（SHA-256 654c60a6e827…）**。参考: `GuideBrake/`、`SeatBrake/`（f076b81f8174…）、`ServiceStrong/`、`ServiceLite/README.md`
- 目的: ServiceLite の 30 に残る扉まわりの交差（局所14組）を、窓と上レールの通路などで減らす。

### 受け入れの条件（作る前に決めた。結果を見て変えない）

比較の相手は ServiceLite の 30。

1. **掛かり**: 上段・下段の棒の掛かりが4本とも 14 mm のまま（丸め 0.0001 mm は許容）。棒を短くしない。頬・蓋などへの接触は、棒の長さではなく相手側の通路か経路で避ける。
2. **強度**: ServiceStrong と同じ B 荷重・材料の仮定で、変えた部品と直接の相手の最大応力が部品ごとに +5% を超えて増えない。切り欠きの周囲は別に記す。
3. **収束**: 変えた部品と直接の相手は、最も細かい2段の分割で最大応力の差が 10% 以内。鋭い角の特異点が原因なら、角を丸めるか、除外範囲と理由を計算前に書いて判定する。土台側も同じ分割で解く。収束しない部品は合格にしない。
4. **肉厚**: 切った所と新しく足す部品には、側壁と実際の厚み（1.0 mm 以上）を付け、閉じた立体にする。土台で開いた面だった部品は、触る範囲だけでよい。
5. **交差**: 局所1,097時点・全身817時点で、新しい組と時点の増加が0。局所の組数が14より減る。可動板を使うときは、元部品と面一で合わさる境界だけを別に数え、理由を書く。
6. **形と動き**: F1・F88 の外周と床の差0、収納半径 175 mm 以内、既存の骨・材質・メタ情報・5クリップの全キーは不変。可動板のための骨とチャンネルの追加はよいが、できるだけ使わない案を先に試す。使った場合は、ガイドと抜け止めの形まで作り、User が判断できるように利点と複雑さを README に書く。

- 条件を満たす変更だけを残す。一部の組だけ減らせる版でもよい。1つも残らなければ「変更なし」と理由・数字を書いて終える。
- 成果物: `Normal-Detail5/SeatStrong/` に Models/7274IS30/（ServiceLite と同じ構成）、Blender/、検査結果、スクリプト、summary.json（条件1〜6の合否、SHA-256、前後の数値）、日本語の README.md。
- 承認済みの範囲: `SeatStrong/`、この依頼書の「GPT 所見」「変更したファイル」節、`.cache/` の下の自分の作業フォルダ。ほかは読むだけ。`ServiceReverse/` は触らない。コミット・push・ブランチの切り替え・課金はしない。Unity は起動しない（Claude が確認する）。
- **資源（User の指示）**: 形・外周・支持高の照合と描画は GPU（OpenGL 4.3／RTX 5060 Ti）を使う。CPU でしかできない処理は、優先度 Idle、論理CPU 2個まで、数値計算は1スレッド、重い処理は同時に1本だけ。Blender は `-t 2`。GPU に回せなかった処理を README に書く。

## GPT 所見

2026-12-28　GPT（Codex）／claude-training。**合格した変更は左右の蓋各2枚の固定通路**。上段棒が通る外角を4.3 mm逃がし、後端から15〜34 mmで滑らかに元の幅へ戻した。追加の骨、可動板、チャンネルはない。基準の ServiceLite と候補の SeatStrong の順で示す。

|条件|判定|検査結果|
|---|---|---|
|1 掛かり|合格|4本とも14.0000→14.0000 mm。棒の全長65.3922 mmを維持|
|2 強度|合格|蓋最大1.5682→1.5673、切削周囲0.5649→0.4632、直接の相手の上段棒最大37.7323→37.7323 MPa。部品ごとの最大増加率0%|
|3 収束|合格|最後の2段の差は蓋4枚で最大6.36→6.41%、棒2本で最大3.43→3.43%。蓋は4段、棒は3段を両版で計算した|
|4 肉厚|合格|蓋4枚は各1連結の閉じた立体。側壁を含む標本最小肉厚2.6000→2.6000 mm|
|5 交差|合格|局所1,097時点で14→10組、全身817時点で1,202→1,190組。新規組、時点の増加、追加時点はすべて0|
|6 形と動き|合格|F1・F88の外周差0画素、床差0 mm、収納半径174.3737→174.3737 mm。骨・材質・メタ情報・5クリップ全95,773キーが一致|

- 1/32コマ刻み6,529時点の追加検査で、上段棒と蓋0は左右各164→0時点、蓋1は各102→0時点。最小離隔0.551 mm。局所には窓、上レール、頬と外装の蓋の計10組が残る。窓と上レールの固定開口はF88の外周差が最大78・832画素、厚さ1.2 mmの壁を置いた案でも80・988画素で除外。最終候補は外周を維持したが、F88の内部開口を含む投影差は最大48画素。
- ServiceStrong の片側B荷重と材料を使用。蓋は既存の拘束指定がないため内側長辺固定、外側長辺分布荷重の補足試験。固定面1 mm、棒の載荷端1.4 mmの除外条件を METHOD.md に計算前に記載。実物での固定、連続動作、弾性変形時の干渉、絶対強度と寿命は未確認。
- RTX 5060 Ti／OpenGL 4.3で形状、外周、支持高、断面描画を検査。解析・交差検査等はIdle、論理CPU 2個、数値計算1スレッドで直列実行。Blender 5.3.1（-t 2）別プロセスで再読込し、21姿勢×370メッシュの外接箱の最大差0.002317 mm。Unity確認は依頼元、採用はUserの判断。コミット・push・ブランチ切替・課金なし。
- 基準VRMの SHA-256 は `654c60a6e827028d6f61582ee54f121044f6ce64bd38e7c1426e860d438aad74`。候補は `744fe74e12445a3213c4e5b4445163254cc3d3d821870eda82be48712668ac41`。

## 変更したファイル

- 新規成果物は [SeatStrong/](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/SeatStrong/) 内。全ファイルの相対パスと SHA-256 は [summary.json](../../100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Normal-Detail5/SeatStrong/summary.json) の files_sha256 に記録（同ファイル自身を除く）。
- `README.md`、`METHOD.md`、`summary.json`、`sections.png`。モデルは `Models/7274IS30/7274IS30-WIP.vrm` と付属JSON（balance・motion・rest・ride・surface）、`Blender/7274IS30-SeatStrong.blend`、`Blender/7274IS30.json`、`Blender/7274IS30-bounds.json`。
- 検査記録は `30-fit.json`、`30-verify.json`、`30-views.json`、`After/30.json`、`Receivers/30-raw.json`、`angles.json`、`gpu.json`、`outer-gpu.json`、`geometry.json`、`contacts.json`、`fine.json`、`stress.json`、`lids-preflight.json`、`screen-views.json`、`baffles.json`、`baffle-views.json`。
- スクリプトは `seat.py`、`form.py`、`views.py`、`baffles.py`、`screen.py`、`audit_seat.py`、`gpu_check.py`、`hex8.py`、`stress.py`、`release.py`、`blender30.py`、`bounds_gpu.py`、`detail.py`、`outline_gpu.py`。
- この依頼書の指定2節に追記。中間ファイルと実行ログは `.cache/7274-seatstrong-1228/` に保存。

## 反映（依頼元が記入）

- 制作記録への反映先: 採用。Assets の 30 の VRM、編集原本、models.json を差し替え、develop へは PR 24。Unity 6000.7.0f1 の隔離プロジェクトで再生し合格（Claude、2026-12-28）
- User の判断: 「Codexの調整内容がき次第判断してほしい。」（2026-12-28）により、条件1〜6の合格と Unity の結果をもとに Claude が採用を決めた
