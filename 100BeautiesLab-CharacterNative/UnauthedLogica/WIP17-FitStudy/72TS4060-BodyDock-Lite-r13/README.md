# 72TS4060 武装H・閉球軽量版 r13

武装r12の機体、送り、扉、桟、球の姿勢と時刻を維持し、閉じている間に使う Transfer__Core のメッシュを差し替えた制作版だよ。開くときは通常VRMへ切り替える。

## 入出力

| 対象 | SHA-256 先頭12桁 | 三角形 |
| --- | --- | ---: |
| 72TS4060-Armor-r12 のGLB・通常VRM（5d094121） | a7aff8ad4c3b / 1b6301af1ce6 | 通常GLB 258,412 |
| 72TS4060-ClosedLite-r13/ball.glb | a7866ad64895 | 103,518 |
| 72TS4060-BodyDock-r12/4060 のGLB・武装VRM | aa368ddf29ef / 7e75beebce98 | 355,250 / 355,242 |
| [dock.glb](4060/dock.glb) | 9e0d2938ca5d | 249,500 |
| [武装VRM](4060/72TS4060-Armored-WIP.vrm) | 33fbebc4b1f1 | 249,500 |

[build.json](4060/build.json) に全桁のSHAを収録。機体とドックは145,982面。VRMで Transfer__Core のジョイントだけに結び付く103,518面を数えた。切替時はこの面群だけを非表示にする。cycle と lights は同じフォルダの2本を使う。どちらも武装r12とバイト単位で一致。

## 照合した範囲

- [verify.json](4060/verify.json) と [validator.json](4060/validator.json) を参照。静止球の1,525部品を材質ごとにまとめ、同じ順でGLBとスキニング後のVRMの全三角形を照合。脱落0。腕272部品、つなぎ261部品、着地部14部品を含む。Armor__Coil07 の機番440面のUVも一致。内部を間引いた閉球専用で、開いた状態や密閉性の検査には使わない。
- 機体とドックはGLBの頂点・面索引・材質を武装r12と照合。CoreDeploy は両形式で全42トラックの時刻、値、補間が一致。24 fps・25秒の601時点で変換を検査し、桟3,525キー、送り1,667キーを復元した後も全キーを照合。F300で球底はほぼ0 mm。Khronos glTF Validator は両方エラー0、警告0。
- 武装r12のGLBと比較し、半径174.60 mm以上の頂点を含む63,256面と凸包19,646頂点の座標差は0 mm。区間ごとに球心の相対並進を箱で包み、支持面までの距離下限を求めた。送りの金色ローラーはF0〜151に左右それぞれ174.66628 / 174.67022 mm、桟はF151〜265に両側174.66089 mm。これらは球心からの距離で、球面との隙間量とは区別する。復路は同じ軌道の逆順。接触しうる外面と動作が不変のため、[r12の送り検査](../72TS4060-BodyDock-r12/4060/audit.json)と桟の検査を引き継ぐ。新規GPU掃引やUnity実測はこのフォルダには含まない。

移載担当の[独立GPU検査](../72TS4060-Path-r13/contacts.json)でも今回のGLB・VRMのSHAを照合済み。片側ごとにローラー79,441時点、桟63,218時点で、接触偏差はそれぞれ0.000582 mm未満、0.000449 mm未満。測定時点におけるモデル上の値だよ。

## 再生時の注意

移載担当の [hold.json](../72TS4060-Path-r13/hold.json) で、武装F300のまま通常姿を開くと通常F34で Ramp__Leaf と Armor__Coil02 が交差した。確認用の合成再生では次の手順を使う。

1. 武装F300で球を通常F0に切り替える。Unityで親のヨー角は180°、原点はおよそ (0, 0, −0.831681207) m。
2. 球心を固定し、武装Hとドックを48コマでUnity +Zへ300 mm退避させる。
3. 合成F348〜552で通常F0〜204を再生。閉球後に合成F600までに機体を戻し、武装F301から再格納する。

この退避は再生側の試験用で、武装VRMの25秒には含まれない。[旧軌道の接地検査](../72TS4060-Path-r13/baseline.json) ではキーの間に最大約0.030 mmの沈みと0.042 mmの浮きがある。r13はこの軌道を維持した。

## 再生成

codex-training のルートから専用のPowerShellで実行。通常の確定版を置いたフォルダを指定する。Python 3.12、NumPy、SciPy、Nodeと既存のKhronos検査環境、r11〜r12の共通コードおよび同一SHAの入力が必要だよ。

```powershell
$w = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy'
$normal = Join-Path $w '72TS4060-Armor-r12'
if (!(Test-Path "$normal/72TS4060-Armor-r12.glb")) {
    $normal = "D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/$w/72TS4060-Armor-r12"
}
& "$w/72TS4060-BodyDock-Lite-r13/run.ps1" -NormalRoot $normal
```

共用枠の取得後、低優先度・1コアで実行。出力は .cache/72ts4060-bodydock-lite-r13/test-日時/4060/ に分離され、配布済みファイルを上書きしない。
