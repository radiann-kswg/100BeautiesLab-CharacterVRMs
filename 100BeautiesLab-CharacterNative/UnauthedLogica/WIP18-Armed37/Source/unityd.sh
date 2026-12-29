# 使い方: bash unity.sh   $D/ の中身だけを隔離Unityで再生し、結果を result/ へ写す
P="D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/.cache/armed37unity"; T="$P/Project/Assets/Trial"
D=$1; mkdir -p ../trial28x; mv "$T"/7274IS28* ../trial28x/ 2>/dev/null; cp $D/* "$T/"; rm -rf "${P:?}/Result"
timeout 900 "/c/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe" -batchmode -projectPath "$P/Project" -executeMethod TrialCheck.Begin -logFile "$P/check.log"
grep -E "error CS" "$P/check.log" | sort -u; cat "$P/Result/report.txt"; rm -rf "${D:?}-result"; cp -r "$P/Result" $D-result; for f in $D/*; do b=$(basename "$f"); rm -f "${T:?}/${b:?}" "${T:?}/${b:?}.meta"; done; mv ../trial28x/* "$T/"; date +%T
