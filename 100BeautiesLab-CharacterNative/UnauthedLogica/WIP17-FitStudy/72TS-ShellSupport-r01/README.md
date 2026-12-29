# 72TS　球殻と支持機構の往復試験 r01

[3機の動作を確認する](index.html)　／　[出力の照合](readback.json)　／　[Blender再読込](reload.json)　／　[区間検査](intervals.json)　／　[軽量版の内訳](tray-only.json)

二春へ。ダウンロードした index.html は単体で開けるよ。機体を選んで「収納」→「再生」で一往復。「片殻」は片側の半球を観察用に隠し、「支持部」は接地板・支柱・キール・伸縮レールを表示する。上面で印と機番、底面で接地板を確認できるよ。外部通信は不要。WebGL 2 と DecompressionStream が必要。

| 機番 | 動作付き GLB | 編集用 Blender | 収納 | 途中 | 通常 | 閉じたままの武装用 GLB |
|---|---|---|---|---|---|---|
| 4030 | [81,126面](72TS4030-ShellSupport.glb) | [4030](72TS4030-ShellSupport.blend) | [上面](4030-closed.png) | [交差軸](4030-mid.png) | [四脚](4030-open.png) | [50,204面](72TS4030-TrayOnly.glb) |
| 4052 | [80,654面](72TS4052-ShellSupport.glb) | [4052](72TS4052-ShellSupport.blend) | [上面](4052-closed.png) | [上下の葉](4052-mid.png) | [薄型車輪](4052-open.png) | [50,204面](72TS4052-TrayOnly.glb) |
| 4060 | [95,030面](72TS4060-ShellSupport.glb) | [4060](72TS4060-ShellSupport.blend) | [上面](4060-closed.png) | [履帯](4060-mid.png) | [14節の渦](4060-open.png) | [50,204面](72TS4060-TrayOnly.glb) |

## 実モデルに含めた範囲

通常担当の Normal-72TS-Roundtrip-r04（motion.py c5b86e19）の採用頭部と固定銘板を含む21点を各機でそのまま使った。首から下は r04 の実寸の機構試験形状。旧版で一体だった長い部品を分割しており、旧外装の全部、原寸の外輪や泥よけ、装飾・履板まで戻した状態は未検証。現段階の半球は支持機構につないだまま動く分割板。通常装甲そのものを曲面化する最終案、強度・たわみ・保持や駆動は未確定。完成VRMの判定には使わない。

- 球中心は床の原点から上へ174.7 mm。設計は右手系のZ上、正面は−Y。GLBはルートでY上、単位m。閉じた半球は外半径174.68 mm、板厚0.68 mm。支柱と接地板は r04 のまま。底面の半径9.5 mmの開口を半径9 mmの接地板に合わせ、床に当たるのは接地板。内周の座を一体化し、各側に固定板1枚と可動板18枚を積層。
- 収納上限は直径349.864 mm。最外点は接地板の縁で、半径方向には約0.068 mmしか残らない。寸法公差や実物の荷重に対する余裕は保証していない。
- 照梅印は採用銘板の672三角形から取得。上面には印の高さ54 mm、中心Y+11 mm、機番中心Y−32 mmで試着。平面投影した地色と印を板の材質に焼き、分割面で左右に分けた。外周の形状を変えず、閉殻時に1つに揃う。図案は作者支給、機番は PenchantManufacture numeral-zero 版（© RadianN_kswg／ラジアン（柏木主税）、CC BY 4.0）の既存銘板から再使用。配置・材質の最終承認は別。
- TrayOnly は武装演出の候補。閉じた時点での殻2枚・レール38枚・接地板・柱・キールの43点を抽出。位置・材質・UV・印・三角形を一致させ、内側の通常姿と変形トラックを除いた。底の開口から見える奥の差とUnityでの見え方は未確認。展開、干渉の判定は完全な動作付きGLBと機構データを使う。

## 干渉と支持の検査

数値は mm。余裕は設計上の下限を切り下げて表示。3機のレールと中央支柱の間は0.45、底の開口と接地板の間は0.497以上。下表の閉殻欄は接地板を除く内部と球面の間で、レールと取付座は別に検査した。

| 検査 | 分割軸 | 移動量／片側 | 開いた殻まで | 閉殻 | レール重なり | 可動部からレールまで（柱と接地板を除く） |
|---|---:|---:|---:|---:|---:|---:|
| [4030](4030-audit.json) | 22° | 252 | 22.118 | 2.718 | 8.550 | 2.880 |
| [4052](4052-audit.json) | −23° | 272 | 21.077 | 1.364 | 7.438 | 2.880 |
| [4060](4060-audit.json) | 90° | 320 | 24.700 | 0.462 | 4.772 | 7.999 |

1. F1→20は閉殻から全開。F20→88は内側を展開。通常をF118まで保持し、F118→186でたたみ、F186→205で閉殻。Blenderのフレームは各値から1を引く。24 fps、8.5秒。動作付きGLBは¼コマ単位のSTEP補間。表示上の省略は通常保持の同値キーだけ。部品を途中で消したり、縮尺で逃がしたりしない。
2. RTX 5060 Tiで内側の273姿勢と支持レールの全移動域を検査。剛体は有向境界箱の分離軸、固定の支柱は半径7の円柱、履帯は囲む領域を使用。採用頭部の内部210組は固定。構造上接する左右の合わせ目、接地板と初段、隣接板、最終段と取付座を別に扱う。可撓帯と案内輪の組は通常担当の検査を参照。
3. 内側の連続運動を r04 の時間で348区間に分け、各部品の両端を同じ軸で分離できるか検査。首と交差軸の回転誤差を差し引く。通常側の内部の区間検査は同じ motion.py の sweep.json を照合。閉殻中は中身を固定し、球面の全三角形に対する保守的な内半径、底穴、取付座、レールの相対移動で検査。方向を反転しても経路は同一。この条件で追加した殻・レールへの未解消の干渉は0件。全三角形同士の連続判定や実機試験は行っていない。
4. GLBの全817時点のトラックを入力と比較し、折り返し前後の同じ姿勢は全チャンネル一致。Blender 5.3.1では各10時点の全頂点を再読込し、収納・復帰の座標差は0。確認画面は3機×4表示×7工程で点検。
5. 武装Hのトレー上では開かない。後方600 mmで止め、閉殻のまま外部で750 mm移載してから下ろし、格納中心から後方1,350 mmで開く。元トレーの固定床との重なりと接地板の浮きについては武装担当の Armed37-Check-r07/Core350-H-r01 に複製での改修試験あり。H原本には未反映。

## 再現方法

GLB・blend・HTMLは単体で使用可能。再計算には通常担当の同階層の原本を用意する。Normal-72TS-Roundtrip-r03 の proposal.py と各機の -mesh.npz・-source.json、r04 の motion.py、support.py、geometry.py、各 -report.json、sweep.py、sweep.json が必要。r04 の manifest.json と各機の -audit.json のハッシュを参照。以下は別の作業コピーで順に実行する。キャッシュは出力先以外の絶対パス。PythonはNumPy・SciPy入り、BlenderはNVIDIAのOpenGLでGPU計算が可能な版を使用する。並列起動は避ける。

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$cache=Join-Path $env:TEMP 'ts350-support'
foreach ($script in 'audit.py','intervals.py','mark.py') {
    blender -b --factory-startup --gpu-backend opengl -t 1 --offline-mode --disable-autoexec --python-exit-code 1 -P $script -- $cache
    if ($LASTEXITCODE) { throw $script }
}
python -B assemble.py $cache
python -B readback.py $cache
python -B tray.py
blender -b --factory-startup --gpu-backend opengl -t 1 --offline-mode --disable-autoexec --python-exit-code 1 -P reload.py -- $cache
python -B viewer.py
node viewer-test.cjs
```
