# 82 と 225　武装 A の制作記録

## 7274IS82

[AのVRM](../Supports/82/BaseA/7274IS82-Armored-WIP.vrm) ／ [AのBlender原本](../Supports/82/BaseA/7274IS82-Armored-jointed.blend) ／ [選定前の比較](../Blade82/README.md) ／ [折衷案の新版](7274IS82/)

元のAを `Supports/82/BaseA` に保存した。左の一体刃を保ち、右の後方の二股を加えた選定版は `Selected/7274IS82` に置いた。以下の A の再生成手順は保存した入力を更新するため、再生成は作業コピーを分けて行う。

刃長830 mm、峰の最大厚54 mm、刃先側の厚み約3 mm。白い面と暗い背を両面に残し、発熱線を刃の面に一体化した。左手の元の IS Heat と発光係数を引き継ぐ。発光を時間変化させるキーは配置版に存在せず、元と同じ常時発光。刃は左手と一緒に62°振れる。胸の二段は60 mm離し、間に右継手の支えを残した。右の Carry は81 mm、上下の砲は各36 mm。可動キーと支点は同一。

## 7274IS225

[VRM](7274IS225/7274IS225-Armored-WIP.vrm) ／ [Blender原本](7274IS225/7274IS225-Armored-jointed.blend) ／ [選定前の比較](../Feed225/README.md) ／ [1ピッチの継ぎ目](7274IS225/Pitch.md)

全幅970 mmの短い肩。固定の前縁は5列の出口の下を通す。前後の軸と上下の送り経路を別々に読めるようにした。台が一つ隣に進む F96 と次の F1 で、ピンの角の向きが揃うように補正し、可動端だけを共通色にした。軸の位置、送り爪、5列の動作は維持。固定側には橙の印を残した。

## 再現

リポジトリ直下で Python 3.12 と Blender 5.3.1 を使用。225 は先に [部品境界の抽出](../Feed225/README.md) を実行する。編集済みの原本は別途保存してから行う。

```powershell
$u = '100BeautiesLab-CharacterNative/UnauthedLogica'
$q = "$u/WIP17-FitStudy/Armed-27-r3/Stance/Selected"
python -B "$q/tools/face_a.py" 82
python -B "$q/tools/face_a.py" 225
blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$q/tools/face_blend.py" -- 82 225
foreach ($i in '82','225') {
  $dir = "$q/7274IS$i"
  blender -b --factory-startup --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$u/Tools/region_pairs.py" -- "$dir/7274IS$i-Armored-WIP.vrm" "$dir/pairs.json"
}
```

各フォルダの faces.json はVRMと再生JSONのハッシュ、check.json は編集原本の再読込、pairs.json は動きの異なる骨の三角形同士を調べた結果。
