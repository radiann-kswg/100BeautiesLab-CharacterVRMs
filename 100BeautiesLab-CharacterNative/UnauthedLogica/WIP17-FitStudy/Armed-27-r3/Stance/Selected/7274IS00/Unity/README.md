# 00C　独立したUnity再生検査

[正面寄り F1](00-ArmsCycle-F001.png) ／ [装備動作 F6](00-ArmsCycle-F006.png) ／ [トレー展開 F88](00-CoreTray-F088.png) ／ [測定値](play.json) ／ [バージョンとSHA-256](sources.json)

Unity 6000.7.0f1、UniVRM 0.131.5、Built-in、Direct3D 11、GeForce RTX 5060 Ti。00Cの候補VRMとトレー、装備、発光のJSONを専用プロジェクトへ複製し、[StanceMotion](../../StanceMotion.cs)をルートに付けてPlay Modeの自動再生を検査した。1秒24コマでコマ番号を連続照合。Unityを再起動した再検査でも3画像と測定JSONがバイト単位で一致した。

`sources.json` の `sha256` は検査時のファイルそのものを記録している。Git が C# の改行を変換する場合に備えて、2本の C# に限り CRLF を LF にそろえた値も `csLfSha256` に記録した。

| 検査 | 結果 |
|---|---|
| CoreTray | F1〜205。トレー移動530 mm、F88〜118の保持と復帰時の姿勢差は0 |
| ArmsCycle | F1〜96。動作あり、復帰時の姿勢差は0 |
| 取込 | Humanoid有効、40骨、188レンダラー、245,370三角形 |
| 追加前縁 | 4メッシュ344三角形。全301コマでBakeMesh後の全頂点の最大移動量は0 mm |
| 追加前縁の位置 | 最低点583.5 mm、前端697 mm、左右端±216 mm |

位置と向きを併用する `trackError`、`cycleMovement` などは位置差または単位方向ベクトル差の大きい方を1,000倍した比較値。距離のみの項目は `Mm` で終わる。00の発光JSONには切替対象がなく、カスタム表情数も0。発光の切替試験やUnity側の衝突判定は含まない。[Blender側の干渉検査](../pairs.json)も参照。

初回インポートでシェーダーの登録が間に合わず、`Parameter name: Shader` が発生した。検査ではコンパイルとパッケージのインポートが完了した後、取り込めていない場合に限り00Cだけを再インポートする。専用の動画デコードデバイスの初期化警告もあった。静止画はRenderTextureから取得した。

## 再検査

リポジトリ直下を基点にする。検査用プロジェクトは `.cache/front00c/Player` に限定している。保管済みの検査プロジェクトを使う場合は手順3から進める。

1. 新規構築時は `.cache/front00c/Player` に空のUnity 6000.7.0f1 Built-inプロジェクトを用意する。[パッケージ一覧](sources.json)の6件を同じ版で導入する。実測時は `.cache/wip17/Unity/Packages/manifest.json` のローカル依存先6件をそれぞれ `.cache/front00c/Packages/<パッケージ名>` に複製し、検査先だけで `file:../../Packages/<パッケージ名>` を参照した。
2. そのプロジェクトの `Assets` に [Front00Play.cs](Front00Play.cs) と [StanceMotion.cs](../../StanceMotion.cs) を、`Assets/Selected` に [候補フォルダ](../README.md)の `7274IS00-Armored-WIP.vrm` と `-tray.json`、`-cycle.json`、`-lights.json` の4ファイルをコピーする。ファイル名を保つ。
3. 専用プロジェクトをエディターで開いていない状態で下記を実行する。GPUが必要。スクリプト自身が検査終了時に終了コードを返す。

```powershell
$p = (Resolve-Path '.cache/front00c/Player').Path
$log = Join-Path (Resolve-Path '.cache/front00c').Path 'replay.log'
$exe = 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe'
$flags = @('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$p+'"'),'-logFile',('"'+$log+'"'),'-executeMethod','Front00Play.Begin')
$run = Start-Process -FilePath $exe -WindowStyle Hidden -ArgumentList $flags -PassThru
$run.WaitForExit()
if ($run.ExitCode -ne 0) { throw "00C playback failed ($log)" }
Get-Content "$p/Front00Results/play.json"
```

出力は専用プロジェクト内の `Front00Results` に保存される。既存のUnityプロジェクトや配置VRMはこの検査で書き換えない。
