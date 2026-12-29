# 通常姿 284・285 R3　収納配置のWIP

可動部の配置を比較するための独立試作。既存のVRMとClaudeの立体原稿は変更していない。両機とも身長620 mm、本体18 kg。DBの体格と通常外寸に合わせ、球面装甲、厚みと分割は検証用に設計し直した。元の造形の再現、軸の実体、支え、保持、重量配分と転がりは未完了。案内を仮想化しているため、通常姿にも浮いた部分がある。銘板とロゴは未実装。

| 機体 | Blender 5.3.1 | VRM 1.0 | Unity向け |
| --- | --- | --- | --- |
| 284 | [編集版](Models/7274IS284/7274IS284-R3.blend) | [試作](Models/7274IS284/7274IS284-WIP.vrm) | [モーション](Models/7274IS284/7274IS284-motion.json) |
| 285 | [編集版](Models/7274IS285/7274IS285-R3.blend) | [試作](Models/7274IS285/7274IS285-WIP.vrm) | [モーション](Models/7274IS285/7274IS285-motion.json) |

- **再生**　24 fps、1～205コマ。1でコア、88～118で通常、205で再収納。Blenderは通常姿で開く。VRMの静止姿は通常。内蔵の CoreDeploy と、名前で骨を探して再生する JSON は同じ動き。VRMローダーによる内蔵クリップの自動再生は前提にしない。
- **骨**　各機12可動組。VRMのT字型ヒューマノイドは参照用。部品は hips の子の R3_ で始まる専用骨にウェイト1。一般的な人型モーションでは四段や胸は変形しない。Blenderは編集用に hips と専用骨だけを持つ。頂点と移動量はBlenderでmm、VRMとJSONでm。JSONはUnityのローカル移動とxyzwクォータニオン。スケールや表示切替のトラックはない。
- **出典**　Normal-Detail5/Models/7274IS11 の作者・利用条件と表情の既定値、既存の205コマのモーション形式を参照。形状、アニメーション、関節座標は今回の設計。原稿採寸、部品対応、軌道、検査記録は UnauthedLogica-GeneratorsAI の `docs/7274-rough28/core/r3/`。
- **検査**　[VRMとJSON](readback.json) はファイルを読み直し、全205コマのスキン頂点と設計値を照合した。最大差0.000074 mm未満。閉端半径174.701 mm未満。[Blender](blender.json) は両機の編集版を開き直し、境界辺なし、各面の向きの整合、全205コマの頂点、毎コマ5,356対と4,371対のBVH表面交差ゼロを確認した。一般の包含、Unity上での再生や物理試験はこの検査に含めない。
- **285の変更**　胸下枠と裾が159.25～159.75コマに交差したため、142～165コマの胸の待避高さを500から512 mmへ上げた。上記検査は修正済みデータを使用。

## 再現

同じディレクトリ構成を持つ別の作業コピーで実行。Python 3とNumPyを使用。`export.py` はこのフォルダのVRM・JSONを再生成する。Blenderは新規の出力先にだけ保存する。保存済み編集版の検査時は `$env:FOLD28_READ_ONLY='1'` を設定すれば .blend を書き換えず検査記録だけを更新する。

```powershell
$env:FOLD28_ROOT = 'C:/Claude Coworks ProjectFile/100BeautiesLab/UnauthedLogica-GeneratorsAI/docs/7274-rough28/core/r3'
python export.py
blender -b --factory-startup -t 2 --python-exit-code 1 -P blender.py --
```

[Unity再生と、通常姿を畳んで武装に載せた別のBlender試験](../Fuse-284-285-r07/README.md)
