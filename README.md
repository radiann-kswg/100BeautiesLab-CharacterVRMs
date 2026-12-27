# 100BeautiesLab-CharacterVRMs — 「百花繚乱研究所」 公式VRMモデル

一次創作サークル **百花繚乱研究所/100BeautiesLab.** の創作キャラクター VRM モデルを管理する Unity プロジェクトです。
各キャラクターの設定データベースは [100BeautiesLab_CreationsDB](https://github.com/radiann-kswg/100BeautiesLab_CreationsDB) を参照してください。

---

## ライセンス / License

本リポジトリに含まれる VRM モデル・テクスチャ等の創作アセットは、百花繚乱研究所の一次創作作品として以下のライセンスで提供されます。

- **クリエイティブ・コモンズ 表示 - 非営利 4.0 国際（CC BY-NC 4.0）**
- **100BeautiesLab.(百花繚乱研究所) Primary Works/Creations © 2021-2026 by RadianN_kswg(ラジアン/柏木主税) is licensed under CC BY-NC 4.0**
  http://creativecommons.org/licenses/by-nc/4.0/

ライセンス全文は本リポジトリの [LICENCE](./LICENCE) を参照してください。

### ガイドライン（正本）

利用許可・二次創作の OK/NG リスト・違反行為の定義など、権利・運用上の重要情報は
**`100BeautiesLab_CreationsDB` リポジトリのガイドラインファイルが正本** です。本リポジトリのアセット利用時も必ず順守してください。

- 日本語版（正本）: [100BeautiesLab_CreationsDB/guideline.md](https://github.com/radiann-kswg/100BeautiesLab_CreationsDB/blob/main/guideline.md)
- English version: [100BeautiesLab_CreationsDB/guideline.en.md](https://github.com/radiann-kswg/100BeautiesLab_CreationsDB/blob/main/guideline.en.md)

> 各 `.vrm` ファイルに埋め込まれた VRM Meta（ライセンス情報）も併せて有効です。README と Meta の内容が異なる場合はガイドライン正本を優先してください。

This repository's creative assets (VRM models, textures, etc.) are licensed under **CC BY-NC 4.0**.
For usage permissions and derivative-work rules, see the canonical guideline files in the
[100BeautiesLab_CreationsDB](https://github.com/radiann-kswg/100BeautiesLab_CreationsDB) repository.

---

## VRMモデルの作成手順

手順書は作品ごとの非公開リポジトリにあります。GitHubのリンクは各 `main` の最新版です。このプロジェクトが指定する版は、右欄のファイルをローカルで開いてください。

| 作品 | 手順書（GitHub） | このプロジェクトでの参照先 |
| --- | --- | --- |
| ナンバーテールズ | [コアフォルダの資料準備・造形・VRM出力・Unity検証](https://github.com/radiann-kswg/NumberTales-GeneratorsAI/blob/main/docs/vrm-modeling.md) | `numbertales-assist/docs/vrm-modeling.md` |
| アンオースドロジカ | [7274オートマトンの仮メカデザイン・変形機構・VRM出力](https://github.com/radiann-kswg/UnauthedLogica-GeneratorsAI/blob/main/docs/7274-design-and-vrm-method.md) | `unauthed-logica-assist/docs/7274-design-and-vrm-method.md` |

7274オートマトンは、同じフォルダの[作者の指示](https://github.com/radiann-kswg/UnauthedLogica-GeneratorsAI/blob/main/docs/7274-modeling-guide.md)と[試作ごとの検査手順](https://github.com/radiann-kswg/UnauthedLogica-GeneratorsAI/blob/main/docs/7274-vrm.md)も参照してください。VRMの読み込みと、動作データを使う変形の再生は別々に確認します。

新しくクローンしたときは、両リポジトリの読み取り権限があるアカウントで次を実行します。手順書を読むだけなら直下の2件で足ります。既存の作業コピーでの更新は [AGENTS.md §9.2](AGENTS.md) を参照してください。

```powershell
git submodule update --init -- numbertales-assist unauthed-logica-assist
```

## Unity Editor でのプレビュー

**Tools → 100BtysLabVRM → Review** で共通タブを開き、上部のボタンで作品を選びます。プレビュー専用のシーンを使うため、編集中のシーンにモデルを置く必要はありません。

- **アンオースドロジカ**では機体と形態を選び、変形の再生やコマ送りができます。7274オートマトン22機と755IUの5機を収録しています。
  `Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/<7274Automatons|755IUAutomatons>/<Normal|Armed>/<機番>/` にVRM、動作用JSON、プレハブをまとめています。例としてアリスは `7274Automatons/Normal/7274IS181/` と `7274Automatons/Armed/7274IS181/` にあります。共通スクリプトは `UnauthedLogica/` とその `Editor/` にあります。
  Blender 原本の置き場と、残っている作業は [アンオースドロジカの制作フォルダ](100BeautiesLab-CharacterNative/UnauthedLogica/README.md) にあります。
- **ナンバーテールズ**では番号と制作段階を一覧から選びます。正面・側面・背面などの視点、自動回転、表情とその強さを切り替えられます。初回は[生成ファイルの復元手順](#新しくクローンしたとき追跡解除を初めて取り込んだとき)を確認してください。

どちらもドラッグで回転、ホイールで拡大・縮小し、**PNG** で現在の角度から 1440 × 1440 px の画像を保存できます。

## 収録モデル

`Assets/100BeautiesLab-CharacterVRM/` 配下に作品シリーズ別で格納しています。

### ナンバーテールズ (NumberTales)

#### 新しくクローンしたとき・追跡解除を初めて取り込んだとき

**Unity を開く前に**、リポジトリ直下の PowerShell で次を実行してください。

```powershell
.\scripts\restore-numbertales-assets.ps1
```

完成版のムイ・ヨチカ・イズナ・ハッコは、Prefab が参照するメッシュとアバターを元の `.meta` と一緒に Git で管理しています。規範モデルと試作版の復元対象は [NumberTales の除外一覧](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/.gitignore) にある `.asset` と `.asset.meta` の組です。
スクリプトは履歴内の `2e019f3` から不足分だけを復元します。Prefab の参照に必要な GUID は元の `.asset.meta` に入っているため、Unity が新しい GUID を発行する前に実行してください。既存ファイルとステージ内容はそのままです。浅いクローンでは、このコミットを含む履歴が必要です。

旧配置から移った作業コピーでは、追跡外の `.asset` と `.asset.meta` が旧フォルダに残ることがあります。Unity を閉じた状態で旧配置のファイルを確認し、新旧に同じ GUID のファイルが残らないようにしてください。ローカルで編集したファイルは退避してから復元してください。

復元後はリポジトリ直下で `python scripts/verify-vrm-layout.py`（Python 3.11 以降）を実行できます。コアフォルダの依存ファイルと、7274・755IU の通常／武装の組み合わせ、原本とのハッシュ一致、Prefab の動作データ参照を読み取り専用で確認します。

#### 収録一覧

| フォルダ | VRM ファイル | サムネイル | 備考 |
| --- | --- | --- | --- |
| `NumberTales/Corefolder/Corefolder-4` | `vrm_corefolder4.vrm` | `vrm_corefolder4.png` | 導入済み |
| `NumberTales/Corefolder/Corefolder-16` | `vrm_corefolder16.vrm` | `vrm_corefolder16.png` | 導入済み |
| `NumberTales/Corefolder/Corefolder-20` | `vrm_corefolder20.vrm` | `vrm_corefolder20.png` | 導入済み |
| `NumberTales/Corefolder/Corefolder-25` | `vrm_corefolder25.vrm` | `vrm_corefolder25.png` | 導入済み |
| `NumberTales/Corefolder/Corefolder-22` | `VRCModel_CoreFloder-22.vrm` | — | 導入済み（サムネイル未整備） |
| `NumberTales/Corefolder/Corefolder-93` | `VRCModel_CoreFloder-93.vrm` | — | 導入済み（サムネイル未整備） |
| `NumberTales/Corefolder/Corefolder-6` | [Corefolder-6.vrm](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-6/Corefolder-6.vrm) | — | ムイ（[Corefolder-6.prefab](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-6/Corefolder-6.prefab)） |
| `NumberTales/Corefolder/Corefolder-49` | [Corefolder-49.vrm](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-49/Corefolder-49.vrm) | — | ヨチカ（[Corefolder-49.prefab](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-49/Corefolder-49.prefab)） |
| `NumberTales/Corefolder/Corefolder-57` | [Corefolder-57.vrm](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-57/Corefolder-57.vrm) | — | イズナ（[Corefolder-57.prefab](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-57/Corefolder-57.prefab)） |
| `NumberTales/Corefolder/Corefolder-85` | [Corefolder-85.vrm](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-85/Corefolder-85.vrm) | — | ハッコ（[Corefolder-85.prefab](Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder/Corefolder-85/Corefolder-85.prefab)） |

各キャラクターの公式設定は [100BeautiesLab_CreationsDB](https://github.com/radiann-kswg/100BeautiesLab_CreationsDB) のデータベース（Works_NumberTales）を参照してください。

### AI 生成パイプラインからの参照（2026-08-29 新設）

`vrm_corefolder<番号>.png`（各 `Corefolder-<番号>/` 直下のサムネイル）は、
`100BeautiesLab_GeneratorsAI`（非公開）の画像生成パイプラインが
**「3D 原典モデルの作風アンカー」として最優先参照に注入**します（環境変数 `NT_VRM_STYLE_REFS_DIR` に
`Assets/100BeautiesLab-CharacterVRM/NumberTales/` を指定。ファイル名 glob で解決）。

- サムネイルの **ファイル名（`vrm_corefolder<番号>.png`）と配置を変更する場合**は、GeneratorsAI 側
  （`src/utils/dataset.py` の `_collect_vrm_style_refs`）への影響を確認してください。
- 新規モデル導入時は同名規則でサムネイルを書き出すと、追加作業なしで生成参照に反映されます。

---

## ローカル3D追加学習

新しい子を作るときは、[公式設定画と規範VRMからの制作手順](100BeautiesLab-CharacterNative/NumberTales/Corefolder/Corefolder-Training/PRODUCTION-WORKFLOW.md)から始めてね。共通素体を起こすコマンド、Tripoに渡す資料の選び方、個別造形とUnity検証の順番をまとめているよ。

既存VRM6体と創作DBのコアフォルダ画像を使った追加学習の試験基盤は、
[Corefolder-Training](100BeautiesLab-CharacterNative/NumberTales/Corefolder/Corefolder-Training/README.md) を参照してください。
Point-Eの色付き点群生成・学習重みの保存と再利用を検証済みです。完成VRMの自動生成は未対応です。

---

## 技術情報

- **Unity**　[6000.7.0f1（Unity 6.7）](ProjectSettings/ProjectVersion.txt)
- **VRM**　[UniVRM](https://github.com/vrm-c/UniVRM) [v0.131.5](Packages/manifest.json)（UniGLTF / VRM 0.x / VRM 1.0）

Blender 5.3 と VRM Add-on 4.10.5 で、番号を指定してコアフォルダの編集用素体を作り、規範6体と同条件の三面図を撮影できるよ。公式資料の読み込み、部位別の MToon 継承、ウェイトと表情の検査、#6・#49 の試験結果は制作手順にまとめたよ。[規範6体を使ったVRM派生制作の手順](100BeautiesLab-CharacterNative/NumberTales/Corefolder/Corefolder-Training/VRM-REUSE-WORKFLOW.md)

ムイ（#6）、ヨチカ（#49）、イズナ（#57）、ハッコ（#85）のVRM、編集用Blenderファイル、原画との比較、Unity Play Modeの表情と揺れ物は、[4体の制作・検証記録](100BeautiesLab-CharacterNative/NumberTales/Corefolder/Corefolder-Training/production-review/README.md)から開けるよ。

### ディレクトリ構成（抜粋）

```
Assets/
├── 100BeautiesLab-CharacterVRM/   # キャラクター VRM アセット（作品シリーズ別）
│   ├── NumberTales/
│   │   └── Corefolder/Corefolder-<番号>/  # モデル本体・マテリアル・テクスチャ等
│   └── UnauthedLogica/
│       └── <7274Automatons|755IUAutomatons>/<Normal|Armed>/<機番>/
├── Scenes/                        # シーン
└── Settings/                      # レンダリング設定等
```

### Tripo AI によるベースメッシュ生成（2026-09-09 新設）

イラスト・三面図からのベースメッシュ生成に [Tripo AI](https://studio.tripo3d.ai) を利用します。
入口は `Tools/Tripo/tripo.py`、成果物は `100BeautiesLab-CharacterNative/<作品>/Corefolder/Corefolder-<番号>/TripoGenerated/` に保存されます
（詳細: [Tools/Tripo/README.md](./Tools/Tripo/README.md)、運用ルール: [AGENTS.md](./AGENTS.md) §12）。

```powershell
python -m pip install -r Tools/Tripo/requirements.txt
Copy-Item .env.example .env        # TRIPO_API_KEY を記入（.env は git 管理外）
python Tools/Tripo/tripo.py doctor
python Tools/Tripo/tripo.py -c 16 image2model CoreFolder-16.png --preset draft
```

Tripo の出力は Blender で仕上げる前の叩き台であり、`Assets/` へ直接投入しません。

### 開発メモ

- `Library/` `Temp/` `Logs/` `obj/` `UserSettings/` などの生成物はコミット対象外です。
- `.meta` ファイルは Unity が管理します。アセットの追加・移動・削除時は Unity エディタ経由で行ってください。
- エージェント向けの運用ルールは [AGENTS.md](./AGENTS.md)（正典）/ [CLAUDE.md](./CLAUDE.md) を参照してください。

---

## 連絡先

利用許可の申請・違反行為の報告などは、ガイドライン記載の連絡先（[ホームページ](https://www.numbertales-radiann.net) / メール）までお願いします。
