# 12月28日　合体4組のUnity再生照合

Codex制作本体が 621fd01 と突き合わせた記録。入力VRMはすべてSHA-256一致。動作JSON 6点は改行を正規化した全文と解析値が一致。検査のための作業用コピーだけを使い、配置版は変更していない。

Unity 6000.7.0f1、Built-in、D3D11、RTX 5060 Ti。全モデルとも有効なHumanoidで、逆順再生後の骨位置差は0 mm。**床をワールドY=0とし、許容差を0.01 mm未満とした判定は4組とも不合格**。JSONの ok はこの条件を含む。Unity終了コード2。各コマの全頂点の最低点は Unity/*Floor.txt にmmで記録。

|組|VRM先頭|試験姿勢|結果|
|---|---|---:|---|
|[181＋182](Unity/Walk.json)|0a2b0ad1e17f|506|合体205、連動96、分離205。90°、F56以後の軸ずれ・連動復帰差0。歩行F31の最低−0.01973 mm|
|[60×23](Unity/LE2.json)|2713831da956|785|393コマ往復。F366以後の握り位置差0.000045 mm以下|
|[60×50](Unity/LR1.json)|da8c79e908fb|785|393コマ往復。同0.000128 mm以下|
|[60×53](Unity/LR3.json)|8e5dea8d40d4|791|396コマ往復。両手とも同0.000171 mm以下|

755IUは移動台の底が全コマ−27.5 mm。53の合体時は足裏0、台の両脇の部品の底−23 mm。台の下面を床基準にする場合は床面を足裏より27.5 mm下に置く。その場合、別に立つ60の足元と地面の高低差を確認すること。床の段差・溝を含む設計判断は保留。

[歩行](Unity/F22.png) ／ [90°](Unity/F205.png) ／ [23](Unity/F1393.png) ／ [50](Unity/F2393.png) ／ [53の把持](Unity/F3366.png) ／ [53の二丁](Unity/F3396.png)

## 53の支柱と手

修正後のF366では濃淡の境目でも両方の支柱を追える。内蔵Dockの全396整数コマを別に計算した。[実測](links.json) の段間の軸方向の重なりは左右とも最小25.564 mm、筒の面間は約0.5 mm。手首金具と手には常時1.414 mm、横棒と最寄りの前腕には15.355〜23.146 mmの表面間隔がある。最大はF235。伸縮の抜けとは別に端の取り付けを確認したい。面間距離0は接触または交差。保持強度やコマ間の干渉は判定していない。

## 再現

- .cache/contact5/Project の検査用Assetsに [Contact5](../Normal-Detail5/Contact5/) の ContactFloor.cs と ContactFloor.compute、[Dock90](../Dock90-181-182/Unity/) の Dock90Player.cs、DockReview1228.cs を置く。Assets/Review1228/ には [歩行版](../Dock90-181-182-Walk/) と [合体3組](../Dock-755-LD1/) のVRMと各動作JSONを平置き。Unityを -batchmode -force-d3d11 -job-worker-count 2 -executeMethod DockReview1228.Begin で起動。-quit は不要。出力は .cache/contact5/Replay1228/。
- 755IUは各LateUpdateでJSONの全トラックを1キーずつ適用し、終端を重ねず逆順へ。握りの値は右手または両手ローカルでの握り骨原点とF366との差。歩行版はDock90Playerを使用。内蔵アニメーションの自動再生、物理強度、手との接触そのものはこの数値では保証しない。
- Python 3.12、NumPy、SciPy、python-fclで python link.py ＜53の合体版VRM＞ links.json を実行。測定はメッシュの三角面間。軸方向は最外筒の長手方向。
