# 7274IS284・285　武装単体の試作 R07

2026-12-29。Claude の単体立体のうち、13時00分24秒の `284S` と `285S` を使用。採用判断前の形をVRMで確認する。12時44分の合体案と、13時11分の胸の機構改訂は含めていない。

| 機番 | 立体・編集データ | 幅 × 奥行 × 全高 mm | メッシュ／三角形 |
|---|---|---|---|
| 284 | [VRM](7274IS284-Armored-WIP.vrm)・[Blender](7274IS284-Armored-WIP.blend)・[Unity用動作](7274IS284-Armored-tray.json) | 1324 × 733.657 × 1542 | 85 ／ 246240 |
| 285 | [VRM](7274IS285-Armored-WIP.vrm)・[Blender](7274IS285-Armored-WIP.blend)・[Unity用動作](7274IS285-Armored-tray.json) | 1127 × 1005 × 1545.5 | 75 ／ 179168 |

## 見る箇所

- 編集用ファイルを開き、1～205コマを24 fpsで再生。1～33で扉を左右に100°開き、34～88で台を後ろへ490 mm送る。中段のレールは245 mm動く。保持の後、逆順で戻る。部品は全頂点を1本の骨に重み1で固定。スケールキーと形状キーは使わない。
- 284は肩の四段、腰の受け、胸の上位六枚。285は胸の下位十枚、脚を支える膝の棚と四枚の裾。扉と格納台は別の補助骨で制御。外装は材質・骨ごとに統合し、部品名と面の範囲をメッシュオブジェクトの `parts` に記録。
- 中の球は直径350 mmの検査用。通常姿を畳んだ実物との組み合わせ、連続干渉、荷重、歩行、二機の合体、銘板とロゴは未検証または未実装。DBの武装高1540 mmに対し、立体は+2 mmと+5.5 mm。検査用に原寸を維持した。

## 読み戻しと原本

[verify.py](verify.py) で保存したBlender原本を読み直し、VRM内の `CoreTray` と別添の動作JSONを4トラック・205コマ照合。Blenderの位置・四元数の成分の最大差は両機とも約1.12×10⁻⁸。Blender 5.3.1 のVRM拡張で再読込し、VRM 1.0、25骨、Humanoid 19骨、発光部のMToon、メッシュ数を確認した。[検査結果](checks.json)・[入力と成果物のSHA-256](hashes.json)。拡張は旧VRM0用の骨の重複警告を出した。VRM 1.0 の19割当は重複なし。Unityでの読込と再生は別の検査で扱う。

[build.py](build.py) は `UnauthedLogica-GeneratorsAI/.cache/new28` の対応版と `docs/7274-rough28/armed/r07/measurements.json` を参照する。元の `armed.py` は SHA-256 先頭 `d7ca744f4028`、`dress.py` は `39b0ec63dfda`。原稿の更新後は別の時点として扱い、上書き生成を止める。出力処理は [Armed-27 の書き出し関数](../Armed-27/Tools/export.py)、作者・利用条件は既存93のVRMメタデータを継承した。93の形状・装備・モーションの移植はない。

```powershell
blender -b --factory-startup --disable-autoexec --offline-mode -t 2 --python-exit-code 1 -P build.py -- "UnauthedLogica-GeneratorsAI の作業コピー"
blender -b --factory-startup --disable-autoexec --offline-mode -t 2 --python-exit-code 1 -P verify.py
```

[Unity再生と、通常姿を畳んで武装に載せた別のBlender試験](../Fuse-284-285-r07/README.md)
