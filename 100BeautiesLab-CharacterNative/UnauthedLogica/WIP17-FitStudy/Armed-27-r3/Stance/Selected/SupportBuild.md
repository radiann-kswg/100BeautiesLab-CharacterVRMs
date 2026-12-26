# 武装5機の選定版と検査記録

[新版のVRMから撮影した比較帳](../PairReview/index.html) ／ [形状比較](../Supports/index.html) ／ [可動部の拡大比較](../PairReview/angles.png)

2026年12月26日の作者選定。各行のフォルダに武装VRM、編集用のBlender原本、同版のトレー・装備・発光JSONがある。いずれも制作ブランチ用の試作。通常姿や内部のコアを変更せず、各追加部を既存の単一の骨に固定した。

| 選定版 | 形状と確認位置 | 全高 mm | 三角形 | 材質 | VRM の SHA-256 先頭 |
|---|---|---:|---:|---:|---|
| [00 C](7274IS00/) | 4環を残す中間の前縁。水平45° | 1450 | 245370 | 23 | a2d2b4ac |
| [07 案2](7274IS07/) | 6基の両端の受け。F6、横68°・上7° | 1470 | 241195 | 22 | cfc2e896 |
| [124 案2](7274IS124/) | 振れる刃と固定肩。F20は逆、F44は同方向 | 1460 | 249880 | 26 | 3e163aaf |
| [14 案2](7274IS14/) | 低い肩と紫の軸。後ろから三対をF16・48・80で確認 | 1450 | 249998 | 26 | 86c299b2 |
| [82 折衷](7274IS82/) | [Aの一体刃](../Supports/82/BaseA/)に短い鍔、右の後方だけに二股。F33で継手、F69で左刃 | 1540.3 | 236634 | 24 | 38739f90 |

## 版の照合と分担

- 各機の `candidate.json` で旧版と新版、形状と動作の入力を特定できる。読戻しで元のバイナリ領域、メッシュ、材質、スキン、アニメーション、動作と発光のJSONを照合した。14は25万三角形まで残り2面。
- Blender 5.3.1の編集原本を再度開き、`blend-proof.json` に頂点・支点・キーの差を記録した。`pairs.json` の可動部間の表面交差は、各機とも CoreTray 205コマ、ArmsCycle 96コマで0組。固定関係、完全な内包、整数コマ間の交差は未検査。
- Claude側で同じ版を Unity 6000.7.0f1 の URP で再生した。各機でアバターと2動作の成功、配置されたVRMのSHA-256とJSONの内容、検査記録を照合。配置の記録は `claude-training` の00が `7d10efc`、07・124・14が `81929a5`、82が `291e7c1`。検査結果は同じブランチの `100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-Units10/Armored/unity/armed8-selected-urp/` にある。

## 再検査

00の手順は[機体別の制作記録](7274IS00/README.md)を参照。残る4機はリポジトリ直下から実行する。Python 3.12、NumPy、SciPy、ModernGL、Pillow、OpenGL 4.3 とBlender 5.3.1を使用。

```powershell
$s = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27-r3/Stance'
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 2 -P "$s/Selected/tools/supports_editable.py" -- --check 07 124 14 82
```

再生成は別の作業コピーで行う。各出力先が空の状態で `python -B "$s/Selected/tools/supports_vrm.py" 07 124 14 82` を実行し、上のBlenderコマンドから `--check` だけを外して実行する。出力先にVRMや編集原本があれば停止する。82の元のAと検査記録は `Supports/82/BaseA/` にある。交差検査の再実行は各機のVRMと別名の検査出力先を `Tools/region_pairs.py` に渡す。
