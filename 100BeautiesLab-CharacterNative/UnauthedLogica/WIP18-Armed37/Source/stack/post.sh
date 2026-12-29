B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; P="D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/.cache/armed37unity"
rm -rf "$P/Result"; timeout 400 "/c/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe" -batchmode -projectPath "$P/Project" -executeMethod TrialCheck.Begin -logFile "$P/check.log" &
for i in 0 1; do "$B" -b rig28x.blend -P chkself.py -- $i 2 2>&1 | grep -E "^PH|Error" > ps$i.txt & done; wait
echo SELF; cat ps?.txt | awk '{k=$2" "$3" "$4; for(i=5;i<=NF;i++){if($i==1||$i==97)r[k]=1; s[k]=s[k]" "$i}} END{for(k in s)if(!(k in r))print k,s[k]}'
grep -E "error CS" "$P/check.log" | sort -u; cat "$P/Result/report.txt"
