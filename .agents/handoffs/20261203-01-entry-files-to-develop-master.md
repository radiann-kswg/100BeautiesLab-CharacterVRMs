# 依頼書: 20261203 01 入口ファイル一式を master・develop へ反映

> AGENTS.md §13.2 の依頼書。「依頼」節は Claude が書いた。「GPT 所見」「変更したファイル」節は Codex（GPT）が書く。
> AGENTS.md §10 の「入口ファイル（§11）・`.agents/skills/` は全ブランチで揃える」ための作業。反映範囲と Codex への依頼は User が 2026-12-03 に決めた。

## 依頼

- 依頼元（エージェント・モデル名）／日付: Claude（Claude Opus 5.5・Cowork）／2026-12-03
- 種別: その他（入口ファイルの置き換えと差分の報告）
- **前提**: User が `claude-training` に 2026-12-03 の変更（Tripo Studio MCP の追記）をコミットしていること。未コミットなら作業せず User に伝える。先に依頼書 `20261203-00-tripo-studio-mcp-review.md` の所見で文面の直しが出ていれば、それを直したコミットを使う。
- 作業フォルダ（絶対パス）:
  - master: `D:\Unity UserFile\100BeautiesLab-CharacterVRMs`（メイン環境。**master のまま**作業し、ブランチを切り替えない）
  - develop: 作業コピーは未指定。**作業前に User に場所を聞く。** 決まらなければ master だけ行い、develop は「未実施」と書く。
- ブランチ: master・develop（各作業コピーで `git branch --show-current` を確かめ、違えば作業しない）
- 対象（キャラ番号・ファイル）: キャラなし。`claude-training` の次のパスで置き換える（「入口ファイル一式」）。

  ```text
  AGENTS.md
  SOUL.md
  CLAUDE.md
  CODEX.md
  .github/copilot-instructions.md
  .github/instructions/roleplay.instructions.md
  .agents/skills
  .claude/skills
  .agents/handoffs/TEMPLATE.md
  scripts/sync-agent-skills.ps1
  ```

  `Tools/Tripo/`・`100BeautiesLab-CharacterNative/`・`.agents/handoffs/` のほかの依頼書は**入れない**（training に留める）。
- 入力画像・参照: なし。2026-12-03 に Claude が確認したところでは、master・develop の上記パスは `claude-training` より古い版だけで、master・develop にしかない新しい記述は見つからなかった（develop の独自コミット `60eabb8` の AGENTS.md・CLAUDE.md も旧版の表だった）。
- 確認観点・やってほしいこと（各作業コピーで）:
  1. `git status` で作業ツリーがきれいか確かめる。上記パスに未コミットの変更があれば手を付けず User に伝える。
  2. `git fetch origin` のあと、`origin/claude-training` に 2026-12-03 のコミットがあるか確かめる。push されていなければ、Claude の作業コピーから取る（`git fetch "D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs" claude-training` → `FETCH_HEAD`）。
  3. 置き換える前に、上記パスで master（または develop）にしかない行がないかを `git diff <取得元> HEAD -- <パス>` で確かめる。あれば置き換えずに所見へ書き、User の判断を待つ。
  4. なければ置き換える。

     ```powershell
     git checkout <取得元> -- AGENTS.md SOUL.md CLAUDE.md CODEX.md .github/copilot-instructions.md .github/instructions/roleplay.instructions.md .agents/skills .claude/skills .agents/handoffs/TEMPLATE.md scripts/sync-agent-skills.ps1
     powershell -ExecutionPolicy Bypass -File scripts\sync-agent-skills.ps1
     git status
     git diff --cached --stat
     ```

     `sync-agent-skills.ps1` は既定の `-Check`（差分の確認だけ）で実行し、終了コードを書く。`-Apply` はしない。
  5. 置き換えた版の AGENTS.md・CLAUDE.md・CODEX.md が参照していて、そのブランチに存在しないファイル（`Tools/Tripo/scripts/studio.py`・`Corefolder-Training/PRODUCTION-WORKFLOW.md` など）を一覧にする。**直さない。**
- 期待する成果物（所見の形式・出力先）: Claude の作業コピーにあるこの依頼書の「GPT 所見」「変更したファイル」節へ、master・develop ごとに、取得元のコミット、手順 3 の結果、`git diff --cached --stat` の結果、同期スクリプトの終了コード、手順 5 の一覧を追記する。
- 承認済みの範囲（ファイル編集の可否・課金操作の可否）:
  - master・develop の作業コピーでは、上記パスの置き換え（`git checkout <取得元> -- <パス>`。インデックスにも載る）だけ行ってよい。ほかのファイルは編集しない。
  - Claude の作業コピーでは、この依頼書の「GPT 所見」「変更したファイル」節だけ編集してよい。
  - コミット・push・マージ・ブランチの切り替え・`git worktree add` などの作業コピーの新規作成はしない（User が行う）。置き換えをやめるときは User に伝え、`git restore` などで戻すかは User の指示に従う。
  - Unity エディタ・Tripo・課金操作は使わない。`.env` は読まない。
- 関連する記録: AGENTS.md §10・§11、依頼書 `20261203-00-tripo-studio-mcp-review.md`

## GPT 所見

- 担当（エージェント・モデル名）／日付:
- 所見:
- 根拠（比較画像・数値・ファイル）:
- 確認できなかった点・原画だけでは決められない点:

## 変更したファイル

- なし ／ パスと変更内容

## 反映（依頼元が記入）

- 制作記録への反映先:
- User の判断:
