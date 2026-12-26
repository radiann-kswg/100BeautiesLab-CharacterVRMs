# 武装姿の比較　00・07・124・14・82

[比較帳を開く](index.html)　／　[00 採用形状 C のデータと決定記録](../Selected/7274IS00/README.md)

00は前縁の中間案を試作VRMから再読込した。07・124・14は当時の配置版、82は採用済みAのVRMを基準に、追加形状を一時的に載せた。通常姿、コア、動作曲線、発光条件は共通。図は上から基準、案1、案2の順。82の両腕比較には末尾に折衷を追加した。コード内の A／B は各機の今回の案1／案2に対応する。[選定後の新版VRMと検査結果](../Selected/SupportBuild.md)には、07・124・14の案2と82の折衷を収録した。

## 見比べるところ

- [00](00/00-C.png)　Cの前縁は幅432 mm。水平45°ではAとBの中間に収まり、前後の脚が分かれて見える。見え方は撮影角に依存する。[測定](00/comparison.json)は 2,600 mm を1,536画素に投影し、元の脚の画素のうち前縁に覆われた数と、横から見た輪郭を左右反転したときの交差面積÷和集合の面積を記録した。
- [07](07/07-motion.png)　六つの受けのうち両端だけを大きく見せる。横68°・上7°で、銘板側の軸受けと隣の筒の後退を追う。機体正面の水平視点は六つを数えるのに向く。
- [124](124/124-tips.png)　左右刃のF20の高さをF1に対して測定した。F44は同じ向きに振れる。軸と振れ角を固定し、先端の形と固定受けの開き方を比べる。
- [14](14/14-motion.png)　両案とも三対の刃を保った。案1は根元から刃先までの受けを見せ、案2は肩越しに紫の軸が見える高さに装甲を抑えた。発光の追加はない。
- [82](82/82-arms.png)　右の継手はF33、左の一体刃はF69で見る。折衷は案1に後部の二股4部品だけを足した。上段・下段の前方の覆いは案1の短いまま。F69では継手はすでに初期位置に戻っている。

## 参照した機構

公開説明から、支えと可動部を見分けるための原理を調べた。07・82では[HIWIN の低い幅広案内](https://hiwin.com/products/linear-guideways/we-series/)を参照し、支持面で前後や上下の動きが隠れないようにした。124では[FEIN の振動工具](https://fein.com/en/machines/oscillating-multi-tools/multimaster/multimaster-mm-700-plus-selection-72296865000/)を参考に小さな振れの比較基準を固定側に置いた。14では[PALFINGER の主節と屈曲部の連結](https://www.palfinger.com/europe/en/insights-news-and-events/news/2020/pk-165-002-tec-7--heavy-duty-crane-and-the-art-of-flexibility.html)を参考に、根元・肘・刃の支えを区別した。各社の画像、図面、外形の複製は含まない。第三者素材は外部の生成処理に送っていない。

## 記録と限界

各機の views.json は入力VRMと灯のSHA-256、三角形数、投影範囲、撮影角を記録する。motion.json は追加形状を定義する design.py のSHA-256と検査結果。RTX 5060 Tiで姿勢を計算し、発光係数を適用して正投影した。図の陰影は比較用で、Unityの材質設定による差は残る。

BlenderのBVHで CoreTray 205コマ・ArmsCycle 96コマにおける追加部と相対的に動く部品の表面交差を確認。9案すべて0組。静止関係にある面のつながりを調べ、基体まで経路をたどれない追加部は0。既存部品同士の交差、完全な内包、同一平面の接触、コマの間や強度はこの検査に含まない。82の約21.84 mmは調査担当が直線移動を凸包で包んで求めた分離の下限。実面の最短距離と区別する。

## ローカル再検査

リポジトリのルートで実行する。比較画像の再描画には NumPy、SciPy、Pillow、ModernGL、OpenGL 4.3、メイリオが必要。Python と Blender 5.3.1 の実行ファイルをそれぞれ $py と $blender に指定する。book.py は入力と検査結果の照合、リンクと画像の確認を行ってから比較帳を作る。00の編集原本と書き出し方法は上のリンク先にある。

```powershell
$h = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27-r3/Stance/Supports'
& $py -B "$h/studio.py" 07 124 14 82
& $py -B "$h/details.py"
& $py -B "$h/124/tips.py"
& $py -B "$h/82/arms.py"
& $py -B "$h/00/compare.py"
& $py -B "$h/inspect_motion.py" 07 124 14 82
& $blender -b --factory-startup --offline-mode --disable-autoexec -t 1 --python-exit-code 1 -P "$h/inspect_motion.py" -- 07 124 14 82
& $py -B "$h/book.py"
```
