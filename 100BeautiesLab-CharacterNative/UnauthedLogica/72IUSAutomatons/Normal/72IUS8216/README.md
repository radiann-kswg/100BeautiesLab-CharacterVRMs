# 72IUS8216　通常姿とコアモード

## 2026-12-30 16:37 JST　通常・コア共用 WIP-IUS350-r02

[印入り原本](../r02/72IUS8216/72IUS8216.blend) ｜ [VRM 1.0](72IUS8216-Normal-WIP.vrm) ｜ [彫りの深さ](../r02/72IUS8216/stamp.json) ｜ [原本の検査](../r02/72IUS8216/inspection.json) ｜ [VRM の検査](vrm-check.json) ｜ [r01 との差](../r02/72IUS8216/delta.json)

ティーポットベリー・コンピューティングの印を機番と同じ白磁色で彫り、両方を `Canopy` に固定。全高 560.000 mm、閉時の径 349.642 mm、270,470 三角形。205 コマで可動組の交差・内包候補は 0 対。[コアと通常](../../vrm-top.png)・[通常と背面](../../vrm-normal.png)・[変形動画](../../vrm-cycle.mp4) は書き出した VRM から撮影したよ。

## 試し彫り前の造形記録

この下の原本、単機の画像・動画、寸法表、再生成手順は印を入れる前の記録。印入り版の再生成は[共通手順](../../README.md)を使ってね。

2026-12-30 12:45 JST ・ Codex（GPT）造形。作者確認用。作業ブランチは codex-training。

[10方向の比較シート](72IUS8216-sheet.png)　｜　[変形動画](transform.mp4)　｜　[編集原本](72IUS8216.blend)　｜　[干渉・寸法](inspection.json)　｜　[支え](supports.json)　｜　[動画・画像](media.json)

| 姿 | 斜め前 | 正面 | 斜め後ろ | 真上 |
|---|---|---|---|---|
| 閉 F001 | [画像](core-angle.png) | [画像](core-front.png) | [画像](core-rear.png) | [画像](core-top.png) |
| 途中 F044 | [画像](mid-angle.png) | [画像](mid-front.png) | [画像](mid-rear.png) | — |
| 開 F088 | [画像](open-angle.png) | [画像](open-front.png) | [画像](open-rear.png) | — |

個別画像は各1200×1200。各段で表示倍率を変えた。動画は固定カメラ、800×800、H.264、24 fps、205コマ、約8.54秒。F1〜88展開、F88〜118静止、F118〜205収納。[動画の抜粋](movie-frames.png) は動画を再読込しF1・27・57・88・154・205を抜き出して画角と変形を確認した。

## 造形と出典

作者が11:39に了承した形と、11:43連絡の通常全高560 mmを使用。UnauthedLogica-GeneratorsAI の docs/72ius-rough3d/HANDOFF-codex.md、同所の rough.py と各シート、_worklogs/2026-12-30_72ius-rough.md、docs/7274-design-and-vrm-method.md を参照した。rough.py の SHA-256 は f4484ec2e0a7bdec1ebc52421a7de31f885a6abb90cc7ed0eef82f847c046294。番号は同じ作業コピーの DesignSystem/fonts/PenchantManufacture-zero-numeral.otf をメッシュ化した。当時は社印の位置を空けていた。創作DBの読込、画像生成、Tripo、武装姿、VRM化、Unity操作は行っていない。

前の門4枚はDB。正面から8・2・1・6の順に開き、白灯は8と1、赤い選択線が4枚を横切る。後ろの門4枚は背面から見て各窓の左が淡青のDI、右がDOで、ラフどおり2か所が赤。数字は前の各門と八芒の天蓋中央のみ。窓の奥にレンズを入れ、数字と選択線も球面に沿って埋設した。天蓋中央は番号以外を空けた。球専用の追加外装はない。

8214と白磁・藍のエナメル・銀縁・面取り、兜と襟、下側の外板4枚の形、継ぎ目の幅、軸受け、撮影照明を共通化。胴は窓のある中空の車室とし、屋根に赤い環、四隅に入れ子の柱を置いた。ラフの棒は実際に収納長を持つ筒に変更した。門の上下2本の棒は各門1本の多段アームと球継手にまとめた。車輪は細い輻10本、銀の輪と赤い軸端を備える。機構と間隔の調整値は制作上の仮寸法。

## 変形

単位はmm。正面は−Y、上は+Z。下表は床合わせ前の球中心基準。各組のEmptyに位置と四元数回転だけを記録。各メッシュは固定寸法で、非表示切替や形状キーはない。全体の最下点を毎コマZ=0にそろえた。

| 組 | 動き | 展開コマ |
|---|---|---|
| Drum | 車室、底、案内筒の台座と車室を結ぶ芯。天蓋の柱の下端と首の外筒も固定 | 全区間 |
| Canopy、Post | 4本の柱を各4段として天蓋を171.25上昇。門の分割に合わせて八芒の向きを22.5°ずらす | 1〜64 |
| Lift、Helm | 5段の案内筒で共通の兜を152上昇 | 13〜79 |
| DB、IO、Arm | 8枚を外側へ逃がし、接線軸で34°起こす。外側2枚から順に前後各4枚の浅い弧へ並べる。4段の筒が球継手の間で旋回する。F29〜73は中央2枚を左右に各最大1.8逃がす | 2〜82 |
| Runner、Stay、Base | 下側外板4枚を半径方向に88送り、41下げて放射軸で180°反転。23引き戻し9上げる。横案内は5段 | 1〜87、反転28〜65 |
| Wheel、Suspension | 車軸を前後に60逃がして98下げ、左右に57広げつつ前後を16戻す。6段の筒を伴う。車軸中心は (±67, ±51, −75) から (±124, ±95, −173) へ移る | 15〜85 |

## 保存原本の検査

- 原本 SHA-256 は 536c8a65558a7778327b242279d729fa387a247bb238ce2cf79bbd9f41b709bc。116組、367メッシュ、134,802頂点、268,644三角形（上限300,000）。非多様体辺または非正体積を検出したメッシュは0。
- F1とF205は同じ姿勢。閉時の中心 (0, 0, 174.7) から全頂点の最大半径は174.820866 mm、包絡球直径349.641732 mm。最外点は下部外板の白いアーチ（Base135 の Inlay）。半径175 mmを超える部品は0。
- 数字の最大半径は171.9101 mm以下、前の灯は171.9808 mm以下、後ろの灯は171.8404 mm以下、前の灯縁を含めて172.0599 mm以下。平らな剛体の床に対し、どの向きでも0.263 mm以上の余裕がある。inspection.json の rolling では、保護対象以外の半径173.35 mm以上の頂点を単位球へ投影。緯度経度0.5°刻みで最も近い頂点方向までの角度を調べ、その最大値に格子間の上限0.5°と丸め余裕0.00001 radを加えた。支持距離の下限173.35×cos(6.23954°)＝約172.323 mmから保護対象の最大半径を引いた。路面の凹凸、荷重による変形、摩耗は含まない。
- 開時は幅530.439、奥行441.326、全高560.000 mm。タイヤ4輪が床に接する。変形中の最大高はF52で576.218 mm。床に対する最低点のずれは絶対値0.000016 mm以内。閉時の無地は球の中心に向かう32,000方向の先頭面を数え、外板、底、天板と中央板の地色が18,947方向（59.209%）。開時の見かけの面積比は未計測。
- 全205コマの行列を読み、F1〜88の全整数コマで全メッシュの軸平行境界箱を比較し、候補の三角形対をBVHで検査。静止と逆順は行列の完全一致を照合し、各コマに同じ判定を適用した。回転行列の直交誤差は最大8.35×10⁻⁷未満。相対位置の変わる組の面交差は全コマ0対。境界箱が入れ子で面交差がない場合に代表頂点から3方向の初回交点法線を調べ、組をまたぐ完全内包候補も0対。
- 初回に天蓋と門、首の筒と固定リング、車輪と案内筒・底の間に交差があった。天蓋を門と噛み合わせ、首の固定リングを中空にし、車輪の軸端と軌道を変更。F50・51で前後の中央2枚が触れたため、途中のみ左右へ逃がした。
- 固定組間は天蓋支柱の台座と外筒4対、床と首の外筒1対の計5対が接触・重複。同じ組内に縁や台座を一体に重ねた375対がある。個別名は inspection.json の static_mounts、internal_fixed_overlaps に収録。
- 支え118経路を各88点で双方向に頂点から相手面まで測定。最近接距離の標本上限は最大2.931 mm（F21、車輪支持筒と台座）、3 mm超は0。支持の近さを測ったもので、完全な拘束や全面の接触を示さない。
- 補間区間全体の連続衝突、最小隙間の厳密値、自己交差、離れた島ごとの内包、強度、重心、摩擦、駆動、操舵、走行と実際の転動は未確認。車輪の回転走行は動画に含めていない。

[追加検査](audit.json) では全メッシュのローカル変換、親への逆変換、モディファイアや形状キーの有無、各組の等倍を確認。動画の固定カメラに全頂点を投影したときの画面端までの最小余白は約53.39 px（F58）。前後それぞれの中央2枚の外板はF44〜59を0.25コマ刻み（61時点）でも再検査し、交差0対。

## 再生成

Blender 5.3.1、Cycles、GeForce RTX 5060 Ti、OPTIXのみ、GPUデノイズ。CPUは低優先度、2論理CPU、Blenderは -t 2、BLASとOpenMPは1。各回の前にほかのBlenderが終了していることを確認。原本と画像を作り直すと同名ファイルを上書きする。以下は本フォルダで専用のPowerShellを開いて実行する例。書体の相対位置は維持する。

```powershell
$blender = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:TEMP=$env:TMP=$PWD.Path
$env:BLENDER_USER_RESOURCES=Join-Path $PWD.Path '.runtime'
$env:OPTIX_CACHE_PATH=$env:BLENDER_USER_RESOURCES
$env:CUDA_CACHE_DISABLE='1'
$p=Get-Process -Id $PID
$p.PriorityClass='BelowNormal'
$p.ProcessorAffinity=3
if (Get-Process -Name blender -ErrorAction SilentlyContinue) { throw 'Blender 使用中' }
& $blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 -P build.py -P supports.py -P validate.py -P studio.py -- check all
if ($LASTEXITCODE) { throw '生成・検査失敗' }
if (Get-Process -Name blender -ErrorAction SilentlyContinue) { throw 'Blender 使用中' }
& $blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 72IUS8216.blend -P verify_media.py -P movie_readback.py -P audit.py
if ($LASTEXITCODE) { throw '読戻し失敗' }
powershell -NoProfile -ExecutionPolicy Bypass -File .\sheet.ps1
```

build.py が形状、animate.py がキー作成と保存、inspect8216.py が再読込後の検査、studio.py が撮影を行う。保存済み原本のみを再検査する場合は2回目のコマンドの -P verify_media.py 以降を -P inspect8216.py -P supports.py -P validate.py に置き換える。movie_readback.py を単独で実行すると動画の確認用6コマをこのフォルダに出力する。

