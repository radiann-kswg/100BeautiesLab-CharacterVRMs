# 依頼書: 20261203 00 Tripo Studio MCP の運用追加のレビューと Codex 側の接続確認

> AGENTS.md §13.2 の依頼書。「依頼」節は Claude が書いた。「GPT 所見」「変更したファイル」節は Codex（GPT）が書く。

## 依頼

- 依頼元（エージェント・モデル名）／日付: Claude（Claude Opus 5.5・Cowork）／2026-12-03
- 種別: 評価（運用文書とスクリプト変更のレビュー）
- 作業フォルダ（絶対パス）: `D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs`（レビュー対象。Codex の作業コピーではない）
- ブランチ: `claude-training`（開始時に `git branch --show-current` で確認し、違えば作業せず User に伝える）
- 対象（キャラ番号・ファイル）: キャラなし。2026-12-03 に Claude が変更した次の 6 ファイル
  - `AGENTS.md`（§12.0・§12.7 の追記、新節 §12.8、§13.1 の担当表）
  - `CLAUDE.md`・`CODEX.md`
  - `Tools/Tripo/README.md`（「Tripo Studio MCP で作る」節）
  - `Tools/Tripo/scripts/studio.py`（`digest()` を Python 3.10 対応、`archive()` で必須拡張を表示）
  - `100BeautiesLab-CharacterNative/NumberTales/Corefolder-Training/PRODUCTION-WORKFLOW.md`（§2 に 1 文）
- 入力画像・参照: なし。差分は変更前のコミットとの比較で見る（コミット済みでも未コミットでも同じ結果になる）

  ```powershell
  git -C "D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs" diff 2372d2b -- AGENTS.md CLAUDE.md CODEX.md Tools/Tripo/README.md Tools/Tripo/scripts/studio.py 100BeautiesLab-CharacterNative/NumberTales/Corefolder-Training/PRODUCTION-WORKFLOW.md
  ```

- 確認観点・やってほしいこと:
  1. **§12.8 と CODEX.md の内容を Codex の立場で読む。** Codex のセッションでもこの手順で Tripo を扱えるか、§12.0〜§12.7・§13 と矛盾する所や足りない所を挙げる。特に、承認が要る操作の線引き、`idempotency_key` の形式、保存（`studio save` を User の Windows で実行）の流れ。
  2. **Codex に Tripo Studio MCP が接続されているか確かめる。** 接続されていれば、**一覧・取得だけ**（`tripo_list_model_assets`・`tripo_list_model_tasks`・`tripo_get_model_asset`）で次を確かめる。
     - モデルの一覧が空かどうか（Claude のコネクタでは 2026-12-03 に空だった）。
     - 11/26 に Studio の画面で作ったラフの ID が見えるか。例: `e20cf34b-d67d-41f1-b11a-97c4dfe76324`（#49）、`bcf4d382-001e-4ca1-8374-20703a123f8f`（#85）。Claude のコネクタではどちらも `not_found` だった。
     - 接続されていなければ「未接続」と書くだけでよい（接続の設定はしない）。
  3. **`studio.py` の変更を Windows の Python で確かめる。** 保存先に書き込まない方法で行う。
     ```powershell
     cd "D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs\Tools\Tripo"
     python -B tripo.py -c 49 studio save --help
     python -B -c "from pathlib import Path; from scripts.studio import validate_glb, digest; p = Path('../../100BeautiesLab-CharacterNative/NumberTales/Corefolder-49/TripoGenerated/studio/2026-11-26/Corefolder-49-e20cf34b-d67d-41f1-b11a-97c4dfe76324.glb'); print(len(validate_glb(p)['meshes']), digest(p))"
     (Get-FileHash '..\..\100BeautiesLab-CharacterNative\NumberTales\Corefolder-49\TripoGenerated\studio\2026-11-26\Corefolder-49-e20cf34b-d67d-41f1-b11a-97c4dfe76324.glb' -Algorithm SHA256).Hash
     ```
     `digest` の値と `Get-FileHash` の値が一致するか（大文字・小文字の違いは無視）を書く。Claude の環境（Python 3.10）では一致した。
- 期待する成果物（所見の形式・出力先）: この依頼書の「GPT 所見」節へ、観点 1〜3 の順に箇条書きで追記する。直したほうがよい文があれば、ファイル名・節・提案する文面を書く（ファイル自体は直さない）。
- 承認済みの範囲（ファイル編集の可否・課金操作の可否）:
  - 編集してよいのはこの依頼書の「GPT 所見」「変更したファイル」節だけ。ほかのファイルは編集しない。
  - Tripo Studio MCP は一覧・取得だけ。生成・加工・エクスポート・アップロード許可の発行・取り消しはしない。課金操作なし。
  - Studio の残高確認のためにブラウザを操作しない。`.env` は読まない。
  - コミット・push・ブランチの切り替えはしない（User が行う）。
- 関連する記録: AGENTS.md §12.8、プロジェクト資料「VRMモデル作成-引き継ぎ」（Claude 側）

## GPT 所見

- 担当（エージェント・モデル名）／日付: Codex（GPT）／2026-12-03
- レビュー対象: Claude 側の作業コピーの `claude-training` を確認し、依頼書の6ファイルを変更前の `2372d2b` の内容と作業ツリー上のファイルで比較したよ。

### 1. §12.8・入口ファイルのレビュー

- **仕様・優先度高 — 曖昧な受付の照会条件と引き継ぎ情報。** `AGENTS.md` §12.0・§12.8（182、264、276行）。§12.0 は `action: recover_task` に限っているけれど、§12.8 は結果が分からなければ常に照会すると読める。照会には元のキーと作成ツール名の両方が必要だよ。文案「送信する操作ごとに `cvrm-<番号>-<YYYYMMDD>-<操作>-<連番>` の固定キーを割り当て、作成ツールの正式名、元のキー、返されたタスク ID を控えて引き継ぐ。エラーの `action` が `recover_task` の場合に、指定の照会ツールへ元の `creation_tool` と `idempotency_key` を渡す。 `found=false` や `admission_unconfirmed=true` なら受付の不明点を報告して止める。新しいキーは別の操作を承認してもらったときに使う。」設定変更の文にもこの条件を入れると、受付未確定の作業を別キーで送信する事故を防げるよ。
- **仕様・優先度高 — README の実行手順に必要な承認と引数が抜けている。** `Tools/Tripo/README.md`「Tripo Studio MCP で作る」手順1〜4。文案「対象・設定・Studio 残高・見込み消費を示して送信承認を得る。利用条件を満たす画像を、許可の必須ヘッダーを付けて PUT する。承認済みの設定と固定 `idempotency_key` で送信する。成功後に `tripo_get_model_asset` で形式を確かめ、ダウンロードの承認を得てから GLB を取得する。」`AGENTS.md` §12.8 の「承認なしで使ってよいもの」も「一覧・メタデータ取得・アップロード許可の発行」と書くと、素材の送信可否や成果物ダウンロードとの境界が明確になるよ。
- **仕様 — Windows での保存と GLB の必須拡張。** `AGENTS.md` §12.8「保存」（265〜272行）。文案「承認を得て GLB を取得した後、保存先に一時ファイルの作成・配置・削除ができる環境で、Python 3.10 以上の `studio save` にモデル ID（UUID）とローカル GLB を渡す。Cowork の PC 側シェルで権限が足りなければ、User の Windows に保存を引き継ぐ。」Codex 側で権限がそろう場合は、同じコマンドで保存できる構造だよ。`studio.py` 52〜66行では、外部 GLB の `extensionsRequired` が数値を含む配列だと、保存先へ配置してから `join` で `TypeError` になる。文案「`extensionsRequired` があれば文字列の配列か先に検査し、異常なら保存前に `ValueError` を返す。」
- **運用 — 共通ルールの参照先と CLI の位置づけ。** `CODEX.md`「Tripo」と `CLAUDE.md`「プロジェクト運用ルール」では、§11 に合わせて共通手順への参照にそろえられるよ。文案「検証用モデルの作成と Studio MCP の利用は `AGENTS.md` §12.0・§12.8 を参照。」`PRODUCTION-WORKFLOW.md` §2 の「実行入口」は「ローカル CLI の入口」にし、OpenAPI の手順には「§12.0 の例外時のみ」を添えると経路の優先順が一致する。 `AGENTS.md` §12.0 の「§12.7 はその経路の手順」は、Studio MCP の追記も参照できるよう「§12.7 の冒頭2項目は OpenAPI の手順」と範囲を明示するといいよ。
- **運用 — 実残高の確認方法。** `AGENTS.md` §12.0・§12.8（181、256行）。Codex でも使う文案「実残高は User のログイン済み Studio 画面で確認する。画面にアクセスできない場合は User に表示値を確認する。」Studio MCP の資料上の料金と、アカウントの実残高はそのまま別の項目として扱えるよ。

### 2. Codex 側の Tripo Studio MCP 接続

- 初回レビュー時、この Codex セッションには Tripo Studio MCP のツールが表示されていなかったよ。
- **接続後の追記（2026-12-03）**: 既存の `tripo` 設定で OAuth 認証を完了。このチャットから `tripo_list_model_assets` と `tripo_list_model_tasks` はどちらも正常応答で **0件**。11月26日に Studio の画面で作った #49・#85 は、依頼書の ID で `tripo_get_model_asset` を呼ぶと、両方とも `not_found` だったよ。この結果から Web UI 上のアセットの有無までは確認できない。
- 根拠: セッションのツール一覧、導入済みの Tripo Studio MCP スキル（`references/recovery.md`、`references/delivery.md`、`references/generation.md`、`references/credit-rules.md`）、[Tripo 公式の接続案内](https://studio.tripo3d.ai/mcp)。

### 3. Windows の Python での読み取り検証

- WindowsApps の `python` エイリアスが起動できなかったので、インストール済みの Windows Python **3.14.0** を実体パスで使ったよ。`tripo.py -c 49 studio save --help` は終了コード 0。 `validate_glb()` で #49 の GLB は **1メッシュ**、`extensionsRequired` なしと確認した。
- `digest()` と PowerShell `Get-FileHash -Algorithm SHA256` は大小文字を除いて一致。SHA-256 は `622d0a2eaee797562471a968a36638a8277f93d77d18f723a2b860bd92f41cce`。
- `tripo.py` と `studio.py` の Python 3.10 構文チェックは通過。`digest()` が 3.11 以降の `hashlib.file_digest` に依存せず、`studio save` が Playwright の読み込みより前に処理を終えることをコードで確認したよ。Python 3.10 実機での再実行、保存先への書き込み、圧縮 GLB の保存・Blender 取り込みは今回の実行確認の対象外。

## 変更したファイル

- `.agents/handoffs/20261203-00-tripo-studio-mcp-review.md` の「GPT 所見」「変更したファイル」節。

## 反映（依頼元が記入）

- 反映した日・担当: 2026-12-03・Claude（Claude Opus 5.5・Cowork）。`claude-training` の作業ツリーで、所見 1 の 5 項目をすべて反映した（未コミット）。
  - 受付が不明なときの照会: §12.8「送信と待機」に、作成ツール名・元のキー・タスク ID を控えること、`action` が `recover_task` のときだけ `creation_tool` と `idempotency_key` で照会すること、`found=false`・`admission_unconfirmed=true` なら報告して止めること、新しいキーは別の操作の承認後だけ使うことを書いた。§12.0 の同じ内容は §12.8 を参照する形にした。
  - 承認の境界: §12.8「承認なしで使ってよいもの」を「一覧・メタデータの取得」とし、画像の PUT とダウンロードは承認後と明記した。`Tools/Tripo/README.md` の手順 1〜5 も同じ順序に直した。
  - 保存できる環境と必須拡張: §12.8「保存」を、一時ファイルの作成・配置・削除ができる環境で実行する書き方にした。`studio.py` の `validate_glb()` で `extensionsRequired` が文字列の配列かを配置前に検査するようにした（数値を含む GLB は `ValueError` で止まり、保存先に何も残らないことを確認）。
  - 参照の整理: `CODEX.md`・`CLAUDE.md` は §12.0・§12.8 への参照にした。`PRODUCTION-WORKFLOW.md` §2 は「ローカル CLI の入口」とし、API 経路に「§12.0 の例外時のみ」を添えた。§12.0 の API 経路の説明を「§12.1〜§12.3 と §12.7 の冒頭 2 項目」に直した。
  - 実残高: §12.8 を「User のログイン済み Studio 画面で確かめる。画面を見られなければ User に表示値を確かめる」にした。
- 補足: `AGENTS.md` は 2026-12-03 02:21（UTC）に、Claude の編集のあと別のセッションで §12.0 の書き換えと §12.8 の 2 項目追加が行われていた。その内容は残したまま、上の修正をそろえた。
- 接続確認の突き合わせ（2026-12-03 02:48 UTC・Claude）: Codex の接続後の追記と、Claude のコネクタでの再確認は同じ結果だった。モデル・タスク・画像の一覧はどれも 0 件で、#49・#85 の ID は両方とも `not_found`。両方の接続が同じ状態を見ている。Web UI と別のアカウントにつながっているのか、Web UI で作ったアセットが MCP に出ていないだけなのかは、まだ区別できていない。
- 制作記録への反映先: なし（運用文書の変更のみ）。プロジェクト資料「VRMモデル作成-引き継ぎ」の Tripo Studio MCP 節。
- User の判断: 未（`claude-training` のコミットと、依頼書 `20261203-01` の実行は User が行う）
