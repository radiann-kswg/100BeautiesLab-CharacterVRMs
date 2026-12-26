# 755IU 武装姿　肩の輪郭と開口

[Paired](../../Paired/) のLE2とLR1を基に、[機種別の設計方針](../../../../DesignSystem/tools/units.py) と [Claudeの輪郭比較](../../../../DesignSystem/silhouette/) を参照した比較試作。通常姿は変更していない。

![肩と脇下の比較。左から変更前の正面、試作の正面、試作の斜め上、試作の側面](compare.png)

[比較画像](compare.png) は4つのVRMの初期姿勢をGeForce RTX 5060 Tiで描画した。正面は同じカメラと倍率。材質の基本色と法線を使い、点灯表情は止めている。

| 武装姿 | 外形と機能 | 三角形 | 材質 |
|---|---|---:|---:|
| [LE2 VRM](755IU-LE2/755IU-LE2-Armored-WIP.vrm) ・ [編集原本](755IU-LE2/755IU-LE2-Armored-jointed.blend) | 4入力NORが左右に1組ずつ。肩の4本のリブを赤い横桟へ集めた。肩の外側と脇下に四角い空間を残し、正面の遮断板と横の銘板を見せる。 | 232,050 → 235,130 | 22 |
| [LR1 VRM](755IU-LR1/755IU-LR1-Armored-WIP.vrm) ・ [編集原本](755IU-LR1/755IU-LR1-Armored-jointed.blend) | 2入力ずつが合流するAND-OR-INVERTの枝。前側の短い肩と後ろの長い肩に各2本の返しを加え、軸の上にV字の空間を残した。各枝が元の軸で旋回する。 | 233,632 → 235,096 | 22 |

高さはともに1,510 mm。初期姿勢の外接箱6面は元と0.002 mm以内で一致。銘板・灯・武装・受け口・背面のコア経路と骨は元のまま。Blenderの追加部品は `Outline` コレクションにある。全点を既存の1本の骨にウェイト1で固定した。追加した赤は既存材質で、点灯や武装は増えていない。

## 見分けやすさ

[測定値](silhouette.json) は2機を同じ高さと床にそろえ、正投影の輪郭が重なる面積を和集合の面積で割った値。小さいほど輪郭が異なる。胸の裏側は胴に隠れるため、横に抜ける位置を選んだ。

| 比較部位 | Paired | 今回 |
|---|---:|---:|
| 正面と側面の平均 | 0.719 | 0.700 |
| 正面 | 0.792 | 0.784 |
| 側面 | 0.646 | 0.615 |
| 正面の高さ40〜60％ | 0.942 | 0.875 |
| 正面の高さ60〜80％ | 0.935 | 0.904 |
| 正面の高さ80〜100％ | 0.598 | 0.654 |

脇下と側面では差が広がった。最上部だけは、LR1の枝を前へ延ばした分だけ投影面積が増え、2機の重なりが増した。画面で小さく見たときの読みやすさは、四角い開口とV字をあわせて比較する。

## 検査範囲

- `details.json` でVRMの既存バイナリ、ノード、スキン、アニメーション、材質、拡張の保持を検査。4つの再生JSONは各機の元ファイルとバイト単位で一致。`mounts.json` では既存部品への直接の接触か、同じ骨の追加部品を経由した接触を確認。新設70点すべて接続。
- `pairs.json` は各機のVRMにあるコア出し入れ205、個別動作96、コア受け入れ145の計446コマで、相対位置が変わる骨同士の表面交差0組。
- `replay.json` は [合体試作の実骨列](../../../LD1-fold/Receiver/) を再利用し、新しいVRMの表面を各366姿勢で復元した。2機間と追加金物対各VRMの表面交差0組。この検査では既存のUnity記録から行列を読んだ。新しいVRMのUnity取り込み・再生は別の検査になる。
- 同じ剛体内の重なり、コマ間、完全な内包、強度・荷重・転倒は対象外。

## 再現

リポジトリのルートからBlender 5.3.1で実行する。最初の2工程は `.cache/wip17/detail27/hostshape/` に生成する。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$p = "$u/WIP17-FitStudy/Armed-27-r3/Outline/Hosts"
$ba = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t','1')
blender @ba -P "$p/outline.py"
if ($LASTEXITCODE) { throw 'outline' }
foreach ($id in '755IU-LE2','755IU-LR1') {
    $q = ".cache/wip17/detail27/hostshape/$id"
    blender @ba -P "$u/Tools/region_pairs.py" -- "$q/$id-Armored-WIP.vrm" "$q/pairs.json"
    if ($LASTEXITCODE) { throw $id }
}
blender @ba -P "$p/check.py" -- .cache/wip17/detail27/receiver/dock5
python -B "$p/compare.py"
```

`check.py` は元の合体試験のVRM、モーション、C#と実骨記録が必要。引数はそれらを1か所にまとめたローカル保存先。省略時は隔離プロジェクトの `DockResults/` と `Assets/DockTrial/` を見る。元の検査記録とSHA-256が一致した場合だけ照合する。初回作成時だけ末尾に `publish` を足すと検査済みの2機を新規フォルダへ転記する。既存のフォルダには転記しない。

`compare.py` はNumPy、Pillow、ModernGLを使い、このフォルダにあるVRMを測定・撮影する。
