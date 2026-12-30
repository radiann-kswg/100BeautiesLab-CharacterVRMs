# 72IUS　武装姿の造形確認

2026-12-30 JST　Codex（GPT）。[8214 礼装の衛士](72IUS8214/README.md)・[8216 伝令官](72IUS8216/README.md)。各機の README に関節表、検査の残件、原本と動画へのリンクを記載した。

## 基準

- 作者の13:54の了承と、UnauthedLogica-GeneratorsAI の docs/72ius-rough3d/HANDOFF-codex.md 全高表に基づく。参照は同所の rough.py と各比較シート、作業ログ、7274-design-and-vrm-method.md。rough.py SHA-256 は f4484ec2e0a7bdec1ebc52421a7de31f885a6abb90cc7ed0eef82f847c046294。
- 造形単位はmm、シーン単位倍率0.001。ラフの兜は実寸の係数2×0.88を共通使用。頭頂の赤い玉までの基準高274.56 mm。通常版8214の build.py と studio.py の形状関数、面取り、白磁・藍・銀の材質、照明を流用。大きさに合わせて軸受け、面取り幅、撮影距離と照明寸法を調整した。
- 数字は DesignSystem/fonts/PenchantManufacture-zero-numeral.otf（© RadianN_kswg／ラジアン（柏木主税）、CC BY 4.0、numeral-zero版）を立体化。印は Symphony/Stamp/Symphony-X-triangles.json の作者図案475三角形から外周と穴を立ち上げた。XVIと通常版の社印は使っていない。創作DB、生成画像、Tripoの利用なし。
- 穴のある窓枠、細い銀の見切り、肩と胸の白磁で建築、礼装、茶器の順にまとめた。無地率はF1を前後左右から6 mm間隔の平行光線で測定。最初に当たる面のうち、胴、兜、脚、腕、裾、盾・旗の地、後陣などを無地とし、窓、輪郭の縁、番号、印、ランプ等を除外した。全方向のヒット数を合算。inspection.json の plain に分類と内訳を記録。表面積比とは異なる。

## 確認方法と限界

1. 保存済み原本を開き、全メッシュの三角形数、非多様体辺、符号付き体積を確認。モデルは関節の Empty とその子の剛体メッシュで構成。キーは回転のみ、8216では灯の材質も変更。原本に格納用の通常版を重複収録していない。通常版単体は8214が234,042、8216が268,644三角形あるため、等倍の通常版は検査・断面図のときだけ読み込む。
2. F1〜96の関節行列から相対位置・姿勢が変わる組を抽出（行列要素の差0.001超）。全整数コマで境界箱を比べ、候補は三角形BVHの面交差を確認。境界箱が入れ子で交差のない場合は代表頂点から3方向の初回交点法線で完全内包の疑いを調べる。frames の pairs はそのコマの動くメッシュ対数、tri_pairs は交差三角形対数。fixed は相対姿勢の変わらないメッシュ対をF1で調べた記録。固定組の接合・装飾等には重なりが残る。
3. 各コマの設計球中心から受け以外の最近面までを測定。さらに各 Normal 原本を直接開き、F1の全頂点を中心 (0, 0, 174.7) 基準で測定。実包絡径は各349.641732 mm。底面を合わせるため実中心は設計中心より0.3 mm下。F1武装の全三角形と等倍の閉じたコアの面交差を確認。core-fit.png は同じ位置で手前の外装を切り、視界を遮る腕等を省いた説明用の断面。実際の開閉動作を表さない。
4. 動画は固定カメラ、768×960、H.264、24 fps、96コマ、4秒。読み戻した寸法、長さ、ハッシュを media.json に記録。比較シートは斜め前・正面・横・斜め後ろの同倍率の平行投影。
5. 補間中の連続衝突、自己交差、離れた島ごとの内包、関節の全可動域、格納の出し入れ、強度、重心、駆動は未確認。静止関節の候補角は作者確認用。VRM化、Unityでの確認は別工程。

## 再生成

Blender 5.3.1、Cycles、RTX 5060 Ti の OPTIX とGPUデノイズ。run.ps1 は他のBlenderが終了するまで待ち、低優先度、論理CPU 2つ、Blender -t 2、BLASとOpenMPは1で実行する。GPUを選べない場合は撮影を中断する。機体別 build.py は共通の common.py と studio.py を使う。各機のフォルダ、通常版と書体・図案の相対位置を維持する。

Armed で実行すると同名の成果物を置換する。検査だけなら audit を実行。撮影と検査の一時ファイルは Armed 内に生成する。

~~~powershell
foreach ($unit in '8214','8216') {
    foreach ($mode in 'build','audit','still','movie','verify','section') {
        powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 $unit $mode
        if ($LASTEXITCODE) { throw "Error $unit $mode" }
    }
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\sheet.ps1 $unit
}
~~~


両機の生成後に `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1` で検査記録と動画・原本のハッシュ、全コマの高さ・床・交差、三角形数、格納、無地率、画像寸法を再照合できる。

## 2026-12-30　6264・62256の武装姿

[6264](72IUS6264/README.md) と [62256](72IUS62256/README.md) は、同じ keeper.py から書庫の番人の骨格、長衣、格納部、四輪、前垂れ、鍵、扉と支持腕を作る。各 build.py から common.py の兜・礼装・腕・番号・印と studio.py の撮影環境を呼ぶ。作者の全高表、rough.py の u6264armed／u62256armed、対応シート下段と作業ログ第6案を参照。採用形状を保ち、支持点と動作はCodex（GPT）による確認案。

検査は上記の方法で、横幅の広い2機は無地率の測定範囲を左右897 mmまで広げた。盾の無地の白磁面を地として数え、銀の枠、書架、灯は除外した。F1〜96を順に評価し、全関節の行列が直前と完全に一致する場合だけ同じ検査値を再利用した。clearance.py は前垂れ本体（吊り棒を除く）と裾をYZ面、扉一式（支柱を除く）と腕・裾をXY面に投影し、2°刻みの軸で凸包の分離距離を計算。各コマで得た最大の分離距離は実際の最短距離の下限で、READMEには全コマの最小値を小数2桁で切り捨てて記載。腕と裾は動画を通じて静止している。

撮影はOPTIXのみ、GPUデノイズ有効。共通シートと同じ画角・配置で、全幅に応じて平行投影の範囲を変更した。動画は固定カメラの4秒、静止区間は同じ画像を使用。NVENC対応FFmpegを環境変数 FFMPEG に絶対パスで指定するか、Armed/.runtime/ffmpeg.exe に置く。今回使用したものは imageio-ffmpeg 0.6.0 のWindows x64版。FFmpeg本体は成果物に含めない。再生成はArmedで次を実行する。

~~~powershell
foreach ($unit in '6264','62256') {
    foreach ($mode in 'check','clearance','still','movie','verify','section') {
        powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 $unit $mode
        if ($LASTEXITCODE) { throw "Error $unit $mode" }
    }
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\sheet.ps1 $unit
}
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1
~~~

check は原本の生成と検査を続けて行い、audit は保存した原本だけを検査する。verify.ps1 は武装4機がそろった状態で使用する。
