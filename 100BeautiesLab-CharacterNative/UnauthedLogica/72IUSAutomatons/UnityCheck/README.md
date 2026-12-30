# 72IUS の Unity 取り込み記録

2026-12-30 16:45 JST　Claude　**8本すべて合格**（通常・コア r02、武装 r01）

Claude がサンドボックスの外で `run-unity.ps1` を引数なしで実行。隔離プロジェクト、Unity 6000.7.0f1、URP 17.7.0、Direct3D 11、RTX 5060 Ti の Play Mode。[確認シート](Runs/20261230-164241-638-All/sheet.png)、[動画](Runs/20261230-164241-638-All/cycle.mp4)、[数値](Runs/20261230-164241-638-All/results.json)。

- 閉じた径は全機349.642 mm。通常の全高は8214・8216・6264・62256の順に610・560・590・590 mm、武装は1,520（装備込み2,060）・1,390・1,400・1,440 mm。
- 変形・操舵・格納・守りの全コマで、動作JSONとの位置差0 mm、角度差0.00002度未満、床との差0.0001 mm未満。
- `Runs/20261230-160533-689-8214` は r01 の試し運転。数値は合格で、終了時の `[RelayService] Bus validation failed: TaskCanceledException` をツールが誤って不合格にした。モデルと関係がないため、この1行だけを除外した。
- 本体プロジェクトでの取り込みはまだ。Assets 側の `.meta` は無く、Assets 側はコミットしていない。コマ間の連続衝突、コアの出し入れの経路、強度、実走行は未確認。

## それまでの記録

2026-12-30 16:38 JST　通常・コア r02、武装 r01 の [入力検査と次回の実行手順](RUN.md)。Assets 側の通常4本を更新し、26ファイルの SHA-256 を照合。r02 の Unity 取り込みと再生は未実施。下記は r01 当時の履歴だよ。

## 初回の記録

2026-12-30 15:49 JST　GPT（Codex）　**ライセンス初期化で中断、取り込み前**

作業コピーは `codex-training` の `4131597c82e1472e01922e22a286dce6a868e607`。対象は [models.json](../models.json) の WIP-IUS350-r01。指定版は Unity 6000.7.0f1（ea2b73bb28cf）、packages-lock.json の UniVRM は v0.131.5、URP は 17.7.0。

## 変更したファイル

`Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/72IUSAutomatons/` に一覧の vrm.file と motions[].file の相対パスを保って配置。8214・8216・6264・62256 の通常と武装で計8本、変形4・操舵2・格納4・防御4・灯4で JSON 計18本。終了後の SHA-256 一致は26/26。Unity が生成した対象の .meta は0件。共通スクリプト、原本、ほかの系列に変更なし。

## GPT 所見

この作業コピーでバッチを1回起動。低優先度、論理CPU 2個、Job Worker 1。Direct3D 11 で RTX 5060 Ti を認識。Unity Licensing Client の接続待ちが59.99秒でタイムアウトし、75.16秒で初期化失敗。自動再接続も失敗し、`'com.unity.editor.headless' was not found` を記録。ライセンスの保有状況や接続失敗の根本原因は不明。再接続を繰り返したため今回起動した PID 24520 だけを停止した。終了後に Temp/UnityLockfile が残っていた。生成物には手を加えていない。ローカルの [起動ログ](import.log) は Git 管理外。

8本ともインポート結果、実測寸法、材質・灯、剛体変形、復帰差、床、防御、操舵、Play Mode は未確認。Unity でのシートと動画は未作成。親フォルダの vrm-*.png と vrm-cycle.mp4 は前工程の撮影分。
