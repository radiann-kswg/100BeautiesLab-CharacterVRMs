# 7274IS181　板腕と胴内レールの比較用原本

Claude の第2案（a6066b3）から作った中間版。球面カバー付きの機構比較用で、現在の使用版は隣の WIP12。ここでは車輪が地面から最大161.3 mm沈む。WIP12では接地も修正した。外部に置くVRMにはWIP12を使う。

レールを水平から鉛直の固定軸2本に変更した。軸間52 mm、軸長80 mm、軸径11 mm、スリーブ内径12.5 mm。スリーブと横桁が40 mmだけ動く。F77–85とF121–129は第2案の動作比を維持。支持脚と横桁は相手側の曲率に合わせて切削した。板腕の肩銘板はWIP10のArmStudyに由来する。

rail-check.json で比較した。旧レールと背板の組み合わせ6組に交差があり、作り直した24部品と背板2枚の48組には交差がなかった。投影分離の最小値は1.24089 mm。判定はレール周りに限定し、全身の衝突解消を意味しない。

## 作業順序

Blender 5.3.1 と VRM アドオンを使う。series11 以下の audit.json を準備し、a6066b3 の retime/7274IS181-WIP-retimed.blend を開いて snapshot.py で base.npz を採取。rail181.py、Python で rigid.py series11、保存した .blend を開き stamp11.py の順。武装はWIP10の武装.blendから同じ手順で、rigid.py の引数は series11/Armored。検査は export_points.py を実行後に Python の clearance.py。Sourceの原型GLBはWIP10から流用。検証専用のValidationは作業中のUnityで実行しない。

Unity のスクリプトは移動直後の比較用。統合タブの最新版は Assets/100BeautiesLab-CharacterVRM/7274Automata/Editor にある。
