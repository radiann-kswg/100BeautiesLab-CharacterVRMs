# #75 シチゴのコアフォルダ制作記録

[編集元 Blender](Corefolder-75.blend) ・ [VRM 0.x](Corefolder-75.vrm) ・ [Blender の造形確認](Review/blender-views.png) ・ [公式図・GLB・Unity の三面比較](Review/studio-comparison.png)

## 2026-12-02　髪・尾・左腕章の整形

#16 のポニーの根元に見える頭とのつながりと、#25・#93 の尾を側面から見た丸い厚みを参照したよ。左ポニーの根元から中程を冠に寄せ、尾の中程の前後厚を整えた。中央下の房は背面の輪郭を保って後方に約12 mm出した。左腕章の布は胴との最小距離を5.98 mmから3.48 mmに寄せ、縁と留め具も近づけた。腕章と胴の交差は中立姿勢で0件だったよ。[規範6体の実VRMと公式絵](../../Corefolder-Training/production-review/reference-pairs.png) ・ [同じカメラでの整形前後](Review/nonbase-fit-20261202.png)

調整版VRM 0.xのSHA-256は `f960b85fca7db4c03c6d7443b3c7290fc189dd1828c8296cb92c8bc17e3ecb55`。書き出し前後でFaceとBodyの対応頂点の差は0 mm、骨の親とレスト行列、13表情のバインド、内蔵画像2枚は一致した。尾7本・ポニー1本の揺れを保持し、Blenderの再読込まで含めた形式検査はエラー0だったよ。

## ラフを使った初回制作

CreationsDB のコアフォルダ絵2枚で、両方にある黄色のサイドポニー、左肩の腕章、白い頬とお腹を確認したよ。公式の尾図から上2房・下5房の輪郭と先端を拾い、共通素体の尾の断面に沿わせた。数字の「75」と黄色の縁取りは2枚目を見て描き直し、胴と同じウェイトで曲面に追従するようにしたよ。[尾図の輪郭と出典](Tails-75.json)

共通胴体は規範 #4 に合わせ、顔の頂点・眼球・表情バインドも #4 のものを使った。口の変形は #93、耳の厚みと腕章の取り付けは #57 の制作方法を参照した。目は通常姿勢で両目を開き、公式絵の開いている目から青い上部と黄色い下部、縦型の瞳孔を読んで左右に描いたよ。片目閉じはまばたき表情で出せる。材質は MToon で、規範 #22 と同じ顔と個別部位の1024px RGBAマップ2枚にまとめた。顔、胴、髪、尾、着脱できる装飾は別レンダラーだよ。

2026-12-02 の Tripo Studio のラフを前・側面・背面から確認したよ。GLB は1,855,476三角形で、幅を1としたとき奥行き0.500、高さ0.915。GLB の SHA-256 は `109aaeb502c490ec16a762b17473a1e638cb9aebdf032b77c7c53bde1164b3ee`。左肩の腕章とポニーの位置関係を参考に、ポニーの上端を約47 mm下げ、横の張り出しを約66 mm抑えた。中立姿勢でポニーと腕章の最近点は92 mmから54 mmに縮まり、面の交差は0件だったよ。[ラフのGLB](../TripoGenerated/studio/2026-12-02/Corefolder-75-a77dc968-2be5-44b3-9df1-41a7c6927285.glb) ・ [Studio のプレビュー](https://studio.tripo3d.ai/ja/workspace/generate/a77dc968-2be5-44b3-9df1-41a7c6927285)

ラフの背面には房の接続を区別できないひと続きの立体があったので、仕上げの背面は公式尾図に基づく上2房・下5房と、規範の丸い断面を維持したよ。背面の重なりと奥行きは立体化の判断として監修時に見てね。

## ラフ校正版の書き出しと確認

Blender 5.3.0 と VRM Add-on 4.10.5 で出力したよ。VRM の SHA-256 は `a10d3b9fc569b87a86bdfc33e5a5d816faa106188101a9b5601085aa61c6f854`。Humanoid 53枠、13表情、尾7本とポニー1本の揺れ、ウェイト最大4影響を確認した。Blender の再読込検査で口の開閉、首回転への追従、各揺れチェインの変形と復元を確認したよ。glTF Validator はエラー0で、VRM 0.x の拡張名形式に関する警告が1件だった。

校正版と同じハッシュのVRMを Unity 6000.3.23f1 の PC 用 URP・MToon で読み込み、Play Mode で13表情、視線、尾7本とポニーの揺れを確認したよ。口と視線は試験後に中立へ戻り、測定した10姿勢でポニーが瞳に重なった画素は0だった。

## 再現手順

リポジトリ直下から [制作手順](../../Corefolder-Training/PRODUCTION-WORKFLOW.md) の方法で #75 のStarterを作り、Pillow と NumPy のある Python でマップを描く。次に VRM Add-on を有効にした Blender で書き出すよ。

```powershell
$model = '100BeautiesLab-CharacterNative/NumberTales/Corefolder/Corefolder-75/Modeling'
$work = '.cache/corefolder-trial-20261202'
python "$model/paint_75.py" "$work/model75/maps"
& $blender --background --disable-autoexec --offline-mode --python-exit-code 1 --python "$model/model_75.py" -- --starter "$work/starters/Corefolder-75/Corefolder-75-Starter.blend" --maps "$work/model75/maps" --out "$work/model75/rebuild"
```

造形・検査所見は Codex のモデル制作担当が記録したよ。
