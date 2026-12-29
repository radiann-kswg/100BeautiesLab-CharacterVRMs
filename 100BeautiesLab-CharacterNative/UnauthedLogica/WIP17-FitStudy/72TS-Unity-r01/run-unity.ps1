# PowerShell 7 / disposable .cache/pr8-core35 only, after Blender build.py.
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath "$PSScriptRoot/../../../..").Path
$fit=Split-Path $PSScriptRoot
Push-Location -LiteralPath $repo
try {
$cpu=(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
$free=(& nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | Select-Object -First 1)
if($null -eq $cpu -or $cpu -gt 68 -or [int]$free -lt 3000 -or (Get-Process -Name blender -ErrorAction SilentlyContinue)){throw 'Wait for CPU and GPU headroom.'}
$ErrorActionPreference="Stop"
$proj=Join-Path (Get-Location) ".cache/pr8-core35/Project";$trial=Join-Path $proj 'Assets/StampStudy'
$ts="$fit/72TS-Unity-r01"
if(Test-Path "$proj/Temp/UnityLockfile"){throw 'busy'}
if(!(Test-Path "$proj/Assets/AutomatonDeployment.cs") -and !(Get-ChildItem "$proj/Assets" -Recurse -Filter AutomatonDeployment.cs)){throw 'expected test project'}
if((git branch --show-current) -ne 'codex-training'){throw 'branch'}
[void](New-Item -ItemType Directory -Force $trial)
$np=(Split-Path $fit)+'/DesignSystem/components/Nameplate'
Copy-Item "$ts/StampCheck.cs","$ts/StampCheck.compute","$np/ShohBai/ShohBai-128.png","$np/Symphony/Symphony-XVI-128.png","Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/ArmedMotion.cs" -Destination $trial
$ids=Get-ChildItem "$ts/Models" -Directory|Where-Object {$_.Name -match '^72TS(4030|4052|4060)-(Normal(-A)?|Armored(-(B2|C|F))?)$'}|Sort-Object Name|ForEach-Object Name
foreach($id in $ids){Copy-Item "$ts/Models/$id/*.vrm","$ts/Models/$id/*.json" -Destination $trial}
[IO.File]::WriteAllLines("$trial/batch.txt",[string[]]$ids,[Text.UTF8Encoding]::new($false))
$log7=Join-Path (Get-Location) ".cache/pr8-core35/StampCheck.log"
$env:OMP_NUM_THREADS='1'
$e=Start-Process -FilePath 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe' -ArgumentList @('-batchmode','-force-d3d11','-job-worker-count','2','-projectPath',('"'+$proj+'"'),'-executeMethod','StampCheck.Begin','-logFile',('"'+$log7+'"')) -WindowStyle Hidden -PassThru
$e.PriorityClass='BelowNormal';$e.Id
if($e.WaitForExit(300000)){$e.ExitCode; Get-Content $log7|Select-String '^72TS |error CS|Exception: |Shader error'|ForEach-Object {$_.Line.Substring(0,[Math]::Min(175,$_.Line.Length))}|Select-Object -Last 10}else{throw 'check editor log before proceeding'}
if($e.ExitCode -ne 0 -or !(Select-String -LiteralPath $log7 -Pattern '72TS COMPLETE .*models=16')){throw 'Check aborted'}
& python -B -X utf8 "$PSScriptRoot/verify.py"
if($LASTEXITCODE){throw 'Verification failed'}
} finally {Pop-Location}
