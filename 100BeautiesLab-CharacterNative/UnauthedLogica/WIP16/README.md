# 7274オートマトン WIP16　Unity再生用セット

[機番と姿勢を選んで比較する](Validation/index.html)　／　[アリスの一往復](Validation/181-cycle.mp4)　／　[同一縮尺での比較](Validation/181-studio.png)　／　[26体の測定表](Validation/play.csv)

## Unityで再生する

1. ZIPはフォルダー構成を保って展開する。Unity 6000.7.0f1、UniVRM 0.131.5、Linear の検証用プロジェクトで確認した。1 Unity unit = 1 m。
2. 通常は `series16/7274IS<番号>/`、武装は `series16/Armored/7274IS<番号>-Armored/` から、同じ機番・同じ形態の `-WIP.vrm` と `-motion.json` を対で取り込む。先頭の 0 を保つ。
3. `AutomatonDeployment.cs` を1つだけ使う。リポジトリでは `Assets/100BeautiesLab-CharacterVRM/7274Automata/`、再生用ZIPでは `Runtime/` にある。既にクラスが入っている場合、再コピーは不要。
4. VRMをSceneに置き、ルートに AutomatonDeployment を追加する。Motion 欄に対の JSON を割り当て、Auto Cycle をオンにして Play。手で止める場合は Auto Cycle をオフにし、Deployment を 0〜1 で動かす。0 は収納、1 は展開。一般のVRMビューアーでは静止表示になることがある。

| 区間 | 通常 CoreDeploy | 武装 CoreBay |
| --- | --- | --- |
| F1 | コアモード | コア格納、扉閉 |
| F2〜87 | 躯体を展開 | 左右の扉を開き、トレイを前進 |
| F88〜118 | 展開保持 | コアを引き出した位置で保持 |
| F119〜205 | 収納へ戻る | トレイを戻し閉扉 |

24 fps で一往復 8.5 秒。F205 は次周の F1 と同位置なので動画は204コマ。アリスの動画は左が通常、右が武装で、画面ごとに大きさを合わせてある。実寸比は別の比較画像を参照。181と182はそれぞれ単機の再生で、合体シーケンスはこのセットの検査対象外。

## 出力元と変更点

- 通常 00・05・06・07・11・14・20・27・30・112・182・273 は、JointLedger/series/vrm.json の SHA-256 と一致する通常姿WIPの12体。通常182は足首補正済み。元のVRMは変更していない。
- 通常181は JointLedger/fold3 の板腕版から書き出した。F9〜12 にルートを上へ 0.043、0.102、0.160、0.219 mm、F194〜197 に逆順で加算した。元の F12・194 の最下点は床下 0.21845 mm。変形順、F1、立ち姿、メッシュ形状を維持した。収納半径174.52 mm、展開時580 mm、武装時1500 mm。
- 武装13体は ArmedKit の旧コアを各通常VRMの F1 の部品で置き換え、等倍のまま CoreTray に固定。ロゴは内部コアに残した。各扉は外側へ198 mm、トレイは前へ490 mm動く。コアの部品は計5,077、武装全体で計9,507メッシュ。装備とコアの対応は制作フォルダーの各 core.json に記録。
- 接地に合わせて武装の走行部一式を、00 は0.297、05 は0.303、07 は0.141、20 は0.315、181 は0.223 mm 上へ平行移動した。27 はホバー仕様で展開時の床上高が通常16 mm、武装60 mm。
- 制作用の .blend はリポジトリの WIP16/series16 内に通常181と武装13体分がある。再生用ZIPには含めていない。

## 検証内容と範囲

26体で合計5,330姿勢を確認した。全26体が再生試験に合格。自動ループ復帰時の最大頂点差と展開保持中の最大骨位置差はともに0 mm。独立して読んだ最終キーと初期姿勢の最大頂点差は0.000093 mm未満、収納時の最大半径は182の174.976 mmだった。

- [Unity実測](Validation/play.json) は RTX 5060 Ti、Direct3D 11、Play Mode で26体を同時再生した記録。実VRMをインスタンス化し、Bind 後に F1 を初期化。Time.captureFramerate を24にして LateUpdate の自動再生を204区間追った。全205姿勢で各トラック、スケール、静止中のずれ、各骨の運動を測定。F1・F88・ループ復帰時に BakeMesh で頂点を読み、最後に Sample(204) でも最終キーを照合した。実時間の処理速度を測る試験ではない。
- [実ファイルの対応表](Validation/manifest.json) は VRM と動作JSONの SHA-256 とトラック数。[通常の床位置](Validation/floor.json) は全205コマの最下点。全通常機が半径175 mm以内。アリスの[書き出し後の再計測](Validation/proof-181.json)も参照。
- [武装の格納と接触](Validation/clearance.json) は Blender 原本との11姿勢の比較と、実VRMを1/4コマ間隔で計817姿勢にして調べた結果。コアの各部と通常F1の対応する頂点群の最大差は0.000114 mm以内。コアと外装・扉・トレイの交差は検出されなかった。FCLによる三角形の交差検査は選定した剛体群の間で実施した。全ての部品の連続的な無干渉は保証しない。
- [比較画面](Validation/index.html) の78枚は Unity で F1・42・88 を直接撮影した。アリスの実寸比画像は最終VRMから採った形を Blender Cycles / OptiX の共通照明でレンダリングしたもの。

### 残っている機構上の課題

- 通常12機の出典 `../WIP09-Blender-Shared/JointLedger/series/README.md` と各 verify.json に部品間の貫通記録がある。例として07のF46で足先、11のF43ですねとふくらはぎ、20のF28でかかとと上レールが重なる。12機の変形順・形状は今回の受入検査では変更していない。
- 武装13機で扉の滑り子とレールが重なる。181では左右の肩装甲と端子、182では左右前脚のスリーブ・ヨークと車軸にも交差がある。clearance.json の mount_pairs は部品名ごとの初出・最終・検出数（展開区間）。接合面や嵌合部も含むため、自由に摺動できるかは別途検討が要る。

## 制作側で再検証する場合

リポジトリの WIP16 にある検査スクリプトを使う。原本と本体プロジェクトを保持し、再書き出し先は空の作業場所を選ぶ。

1. Blender 5.3.1 と VRM 拡張を使う。通常181は Tools/ground_181.py、武装は Tools/install_core.py の `--output` 指定で準備する。JointLedger/series/tools/export.py に出力先、WIP16、機番（武装は 00-Armored 等）を渡し、WIP13/rigid.py を書き出しごとに1回だけ通す。
2. 独立した `.cache/wip16/Unity` の Assets/Units へ26組を置く。Assets直下に上記ドライバーと Validation/Wip16Play.cs をコピーする。初回インポート完了後、Unity Editor に `-batchmode -force-d3d11 -projectPath "<隔離プロジェクトの絶対パス>" -executeMethod Wip16Play.Begin -logFile "<ログの絶対パス>"` を渡す。自動終了するので -quit は付けない。出力は隔離側の ReleasePlay。再試験時は前回記録を別に保管する。
3. Blender の Validation/readback.py に通常姿の親フォルダー、作業用の geo フォルダー、機番一覧を渡す。Validation/floor.py で通常機の床を測る。Python 3.12 で NumPy、SciPy、python-fcl を使い、clearance.py と mounts.py に geo と機番一覧を渡す。
4. Validation/collect.py に `.cache/wip16` と通常姿の親フォルダーを渡し、台帳・実ファイル・Unity入力の一致を確かめる。画像と動画は既存ファイルがあると一致を要求する。Tools/studio.py で実寸比画像を作り、Validation/package.py で新規ZIPの全ファイルのCRCと52ファイルのハッシュを照合する。
