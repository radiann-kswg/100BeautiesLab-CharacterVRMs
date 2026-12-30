# 72IUS8214　通常姿とコアモード

## 2026-12-30 16:37 JST　通常・コア共用 WIP-IUS350-r02

[印入り原本](../r02/72IUS8214/72IUS8214.blend) ｜ [VRM 1.0](72IUS8214-Normal-WIP.vrm) ｜ [彫りの深さ](../r02/72IUS8214/stamp.json) ｜ [原本の検査](../r02/72IUS8214/inspection.json) ｜ [VRM の検査](vrm-check.json) ｜ [r01 との差](../r02/72IUS8214/delta.json)

ティーポットベリー・コンピューティングの印を機番と同じ白磁色で彫り、両方を `Medallion` に固定。全高 610.000 mm、閉時の径 349.642 mm、235,858 三角形。205 コマで可動組の交差・内包候補は 0 対。[コアと通常](../../vrm-top.png)・[通常と背面](../../vrm-normal.png)・[変形動画](../../vrm-cycle.mp4) は書き出した VRM から撮影したよ。

## 試し彫り前の造形記録

この下の原本、単機の画像・動画、寸法表、再生成手順は印を入れる前の記録。印入り版の再生成は[共通手順](../../README.md)を使ってね。

2026-12-30 12:36 JST ・ Codex（GPT）改訂。12:27 の了承を受けて番号と灯を保護。作業ブランチは codex-training。

[10方向の比較シート](72IUS8214-sheet.png)　｜　[変形動画](transform.mp4)　｜　[編集原本](72IUS8214.blend)　｜　[干渉・寸法](inspection.json)　｜　[支え](supports.json)　｜　[動画・画像](media.json)

| 姿 | 斜め前 | 正面 | 斜め後ろ | 真上 |
|---|---|---|---|---|
| 閉 F001 | [画像](core-angle.png) | [画像](core-front.png) | [画像](core-rear.png) | [画像](core-top.png) |
| 途中 F044 | [画像](mid-angle.png) | [画像](mid-front.png) | [画像](mid-rear.png) | — |
| 開 F088 | [画像](open-angle.png) | [画像](open-front.png) | [画像](open-rear.png) | — |

個別画像は各1200×1200。各段で表示倍率を変えた。動画は固定カメラ、800×800、H.264、24 fps、205コマ、約8.54秒。F1〜88展開、F88〜118静止、F118〜205収納。動画を再読込しF1・27・57・88・154・205を抜き出して画角と変形を確認した。

## 造形と出典

作者が11:39に了承した形と、11:43連絡の通常全高610 mmを使用。UnauthedLogica-GeneratorsAI の docs/72ius-rough3d/HANDOFF-codex.md、同所の rough.py と各シート、_worklogs/2026-12-30_72ius-rough.md、docs/7274-design-and-vrm-method.md を参照した。rough.py の SHA-256 は f4484ec2e0a7bdec1ebc52421a7de31f885a6abb90cc7ed0eef82f847c046294。番号は同じ作業コピーの DesignSystem/fonts/PenchantManufacture-zero-numeral.otf をメッシュ化した。当時は社印の位置を空けていた。創作DBの読込、画像生成、Tripo、武装姿、VRM化、Unity操作は行っていない。

尖頭アーチ8枚の順位、赤い窓、6灯、八芒の天板、兜、八角胴、鐘、6本×4の端子、半回転する下半球4枚をラフから引き継いだ。白磁・藍の広い面を残し、縁の面取り、銀の見切りと窓の段差、内面と継ぎ目を作成。上板3.8 mm、下板4 mm。球専用カバーはない。屋根と柱の中を空け、光背の案内筒用に屋根と稜線を切削。先にアーチを逃がし、脚の軸受けが外面に出ないよう小径化した。ラフの棒を案内筒、軸、受けに置き換え、首の収納位置と繰出量を変更した。中央の番号板を回して展開後の背面でも正立させた。

## 12:27 了承後の変更

正面と天板の番号は同じ半径にあったため、両方を字形に沿って切削し、藍と白の文字をそれぞれはめ込んだ。正面の6灯も縁ごとくぼみに移した。番号の半径は最大172.1701 mm、正面灯は172.1601 mm以下。正面の白磁面の設計半径173.65 mmに対し約1.48 mm奥にある。天板中央には番号だけを置き、社印の領域は空けた。

[改訂前後の照合](changes.json) は改訂前の原本（SHA-256 41887f7c8bdc1dcea27816b4358ecf46214570f3226724eded329b104346dde3）と比較した記録。両番号と受け面、6灯と各縁の計16メッシュだけが変わった。残り418メッシュの頂点・面、全205コマの全組の変換行列は一致。compare.py は旧版を別途 pre-recess.blend として用意した場合の比較用。

閉時は平らな剛体の床に対し、どの向きでも数字・灯・灯縁に0.901 mm以上の余裕がある。inspection.json の rolling で、保護対象以外の半径173.35 mm以上の頂点を単位球に投影。緯度経度0.5°刻みで最も近い頂点方向までの角度を測り、最大値に格子間の上限0.5°と丸め余裕0.00001 radを加えた。任意方向での支持距離は173.35×cos(3.25059°)以上（173.071 mm以上）。そこから保護対象の最大半径を引いた下限で、路面の凹凸、荷重による変形や摩耗は含まない。

## 動く部品

単位は mm、上は +Z、正面は −Y。各メッシュは同名コレクションの Empty に固定。各組の移動と四元数回転をキー化した。拡縮、表示切替、形状キーは使わない。下表の位置は床合わせ前の球中心基準。接続先は機構上の関係を示す。実装は各組の姿勢を直接指定している。

| 組 | 接続先・動き | 展開時刻 |
|---|---|---|
| Drum、Pier、Lift0、Mast基部 | 胴と固定台。全体の最低点が床に来るよう共通の高さを毎コマ加算 | 1〜88 |
| Slide、Arch 0〜7 | 胴のレールから半径方向へ5、上下は順位×5−20。半径161、高さ9の接線軸で34°、赤の5番のみ43° | 3〜36、上下31〜70 |
| Pier.Mid、Pier.Shoe | 4本の外筒の中から下へ70、120 | 2〜49 |
| Stay、Base | 各脚下端の横案内を外へ76、最後に65へ。半径150、高さ−69を通る放射軸で外板を180°返す | 1〜28、30〜75、65〜87 |
| Bell | 胴底の芯に沿って8下降 | 24〜62 |
| Mast、Fork、Halo | 後ろ2本を41.612上昇。Y=82、Z=125を通るX軸の周りに−90° | 1〜25、25〜53 |
| Medallion | 天板の法線回りに180° | 23〜53 |
| Lift1〜4、Helm | 同心の案内筒を段ごとに46.25ずつ繰り出し、兜を185上昇 | 43〜85 |

## 保存原本の検査結果

- 原本 SHA-256 は d9544aed555784766465f3858bac817a6f05d924e017e2c05cda841a706526dc。62組、434メッシュ、117,751頂点、234,042三角形（上限300,000）。非多様体辺または非正体積を検出したメッシュは0。
- 閉時の中心 (0, 0, 174.7) から全頂点の最大半径174.820866 mm。半径175 mmに対して約0.179 mmの余裕。最外点は下部外板の白いアーチ（Base135 の Inlay）。包絡球直径349.641732 mm。F205はF1と全組の姿勢が一致。
- 開時の全高610.000 mm、幅と奥行は各441.326 mm。展開中はF57で最大高682.052 mm。展開88点で床に対する最低点のずれは絶対値0.000025 mm以内。接地高さを補正した結果で、重心や支持安定性は未評価。
- 無地は閉時に球の中心へ向けて均等な32,000方向から半径180〜168 mmを調べ、最初に当たる面が外板、底、天板、中央板の地色なら無地として19,821方向、61.941%。窓、灯、数字、銀縁、継ぎ目は含めない。開時の見かけの面積比は未計測。
- F1〜88の87区間、全整数コマで全メッシュ対の軸平行境界箱を比較し、候補の三角形同士をBVHで検査。面が交差せず箱が入れ子になる場合は代表頂点から3方向の初回交点法線で完全内包の疑いを調べた。相対位置が変わる組の面交差0、組をまたぐ内包候補0。F1〜205の行列を読み、静止と逆順の完全一致を照合した。補間区間の連続衝突、全点の最小クリアランス、自己交差、複数の離れた島の個別内包は保証しない。
- 固定組間に7対の接触・重なりが全姿勢で残る。左右の光背支柱台座と屋根・軒・稜線の各3対、床板と首の固定案内筒1対。同じ組の中で窓や縁、台座等を一体に重ねた557対も残す。個別名と交差三角形対数は inspection.json の static_mounts、internal_fixed_overlaps、cross_group_intersections に収録。数は侵入深さを表さない。製造向けの単一ソリッド化はしていない。
- 支え62経路を各88点で双方向に頂点から相手面まで測定。各経路の最近接距離の標本上限は最大2.8504 mm（F85、首の第3・4段）、3 mm超は0。接近を確認した検査で、関節の拘束、全面接触、強度、摩擦、駆動、自走・転動は未確認。変形しない平面に対する幾何学的な保護だけを確認した。

[追加検査](audit.json) では全メッシュのローカル変換、親への逆変換、モディファイアや形状キーの有無、各組の等倍を確認。動画の固定カメラに全頂点を投影したときの画面端までの最小余白は約19.74 px（F75）。[動画の抜粋](movie-frames.png) も参照。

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
& $blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 -P build.py -P studio.py -- check all
if ($LASTEXITCODE) { throw '生成・検査失敗' }
if (Get-Process -Name blender -ErrorAction SilentlyContinue) { throw 'Blender 使用中' }
& $blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 72IUS8214.blend -P supports.py -P verify_media.py -P movie_readback.py -P audit.py
if ($LASTEXITCODE) { throw '読戻し失敗' }
powershell -NoProfile -ExecutionPolicy Bypass -File .\sheet.ps1
```

build.py が形状、animate.py がキー作成と保存、inspect8214.py が再読込後の検査、studio.py が撮影を行う。保存済み原本のみを再検査する場合は2回目のコマンドの -P supports.py の前に -P inspect8214.py を加える。movie_readback.py を単独で実行すると動画の確認用6コマをこのフォルダに出力する。

