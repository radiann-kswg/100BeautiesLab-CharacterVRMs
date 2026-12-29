# 保管とプレハブの確認: bash prefab.sh 10 374 ...（CharacterVRMs の Unity を1本だけ起動）
set -e; K="/c/Claude Coworks ProjectFile/100BeautiesLab/UnauthedLogica-GeneratorsAI/.cache/new28"; cd "/d/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs"; R=100BeautiesLab-CharacterNative/UnauthedLogica/WIP18-Armed37; E=Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/Editor/ArmedBuild.cs
test ! -e Temp/UnityLockfile; test ! -e $E; /c/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe $R/store.py "$K" "$K/bus/full" "$@"
D=""; for k in "$@"; do [ $k = dock ] && D="$D;7274Automatons/Docked/7274IS284-285" || D="$D;7274Automatons/Armed/7274IS$k"; done; cp $R/ArmedBuild.cs.txt $E; rm -f .cache/armed37-build.txt
DIRS="${D#;}" nice -n 10 "/c/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe" -batchmode -projectPath "$(pwd -W)" -executeMethod ArmedBuild.Run -logFile .cache/armed37-build.log || true; rm -f $E $E.meta; cat .cache/armed37-build.txt; git status --short -- Assets $R
