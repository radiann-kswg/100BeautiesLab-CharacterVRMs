# 7274IS225　武装姿と5列の送り帯

[色と面](225-color.png) ／ [輪郭](225-mask.png) ／ [寸法と入力ハッシュ](225-views.json) ／ [可動域の照合](225-space.json)

上からr3、A、B。左から正面、左向きの側面、斜め前。9面とも正投影で1辺1,810 mm。画像内に各機の全体が入っている。r3の武装VRMから読み取った三角形と色を使い、静止検討用に肩と帯の支えを組み直した。モノアイの色は比較用に補正し、全案に同じ簡易照明を使用した。

| 案 | 全幅 | 奥行き | 三角形 | 見分ける箇所 |
|---|---:|---:|---:|---|
| r3 | 766 mm | 1,290 mm | 249,480 | 帯の下の一枚板が胴とつながり、側面では屋根に見える |
| A | 970 mm | 1,306 mm | 248,580 | 低い前縁と短い肩。送りの両端が見え、後ろの受けから5口までを追いやすい |
| B | 1,272 mm | 1,355 mm | 248,948 | 肩の後端を高く残し、軸の手前だけを低く切り欠く。前の低い庇から肩までを長い斜面でつなぐ |

**比較の第一候補はB**。正面では肩を左右へ広げても中央の5口と5列の帯が最上段に残る。側面の中央で帯の下縁から胴までの白い空きは、748 px角の輪郭図でr3が0 px、Aが113 px、Bが95 px。機体全高96 pxに換算するとBは約14 pxとなる。初案では後ろの軸が肩に隠れたため、調査担当の所見に従い後端の高さを変えずに軸の前後を下げた。幅の増加を抑える場合はAが候補になる。

全高は3案とも1,550.07 mm。脚・後輪・コア・出口の取付位置・送り帯とレール・表示色は共通。肩の銘板は原寸のまま移設。比較用の変化は固定部だけで、外装を変形させるアニメーションは加えていない。原本、配置、VRM、リグ、再生JSONは変更していない。

## 機構との照合

- ArmsCycle は96コマ。31台の送り台と出口を、各案の新しい面と移設した銘板に対して照合した。F96の各台の支点は次の台のF1の支点まで1ピッチ進み、最大差は0.00012 mm。出口は元の9 mmの動作を保つ。
- CoreTray は205コマ。初案の後部の横桁が左右の扉に当たったため、桁の下面を1,145 mmまで上げた。コア・トレー・スライド・左右の扉を再検査した。
- Blenderの三角形表面交差検査で上記2動作とも、AとBの新設・移設面と対象可動部の交差は0組。固定部同士は組み付けのため重ねてある。コマ間、完全な内包、強度、実機相当の足運び、Unityへの新規リグの読み込みは今回の検査範囲外。

## 再作成

リポジトリ直下から実行する。Blender 5.3.1、Python 3.12、NumPy、SciPy、Pillow、ModernGL、glcontext、メイリオ太字を使用した。実測の描画GPUはGeForce RTX 5060 Ti。ポート用の共通描画コードとr3対応の部品情報を使用し、中間配列を `.cache/stance-feed225/` に置く。

```powershell
$dir = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27-r3/Stance/Feed225'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '2'
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 1 -P "$dir/extract.py"
python -B "$dir/feed.py"
python -B "$dir/space225.py"
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -t 1 -P "$dir/space225.py" --
```

`feed.py --draft` は縮小版をキャッシュにだけ出す。可動域の照合前には必ず通常の `feed.py` で全解像度の図と比較用配列を作り直す。
