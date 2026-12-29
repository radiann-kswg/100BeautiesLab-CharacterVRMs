# PowerShell 7, run in the codex-training checkout after study.py and the 72TS isolated Unity comparison.
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath "$PSScriptRoot/../../../..").Path
$fit=Split-Path $PSScriptRoot
Push-Location -LiteralPath $repo
try {
$cpu=(Get-CimInstance Win32_Processor|Measure-Object -Property LoadPercentage -Average).Average
$free=(& nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | Select-Object -First 1)
if($null -eq $cpu -or $cpu -gt 68 -or [int]$free -lt 3000){throw 'Wait for CPU and GPU headroom.'}
$ErrorActionPreference='Stop';$proj=Join-Path (Get-Location) ".cache/pr8-core35/Project";$trial=Join-Path $proj 'Assets/LiteStudy';$lite="$fit/Armed-CoreLite-r01";$refs="Assets/100BeautiesLab-CharacterVRM/UnauthedLogica"
if((Test-Path "$proj/Temp/UnityLockfile") -or !(Test-Path "$proj/Assets/StampStudy/ArmedMotion.cs") -or (git branch --show-current) -ne 'codex-training'){throw 'isolated project is busy or not prepared'}
[void](New-Item -ItemType Directory -Force "$trial/Full","$trial/Lite")
Copy-Item "$lite/LiteCheck.cs","$lite/LiteCheck.compute" -Destination $trial
foreach($id in @('755IU-LD1','755IU-LR1')){
 $p=Get-ChildItem $refs -File -Recurse -Filter "$id-Armored-WIP.vrm";if(@($p).Count -ne 1){throw 'ambiguous'}
 foreach($suffix in 'WIP.vrm','tray.json','cycle.json','lights.json'){
  $fn="$id-Armored-$suffix"
  Copy-Item -LiteralPath (Join-Path $p.DirectoryName $fn) -Destination "$trial/Full"
  Copy-Item -LiteralPath "$lite/DeepTrial/$id/$fn" -Destination "$trial/Lite"
 }
}
$log7=Join-Path (Get-Location) ".cache/pr8-core35/LiteCheck.log"
$env:OMP_NUM_THREADS='1'
$e=Start-Process -FilePath 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe' -ArgumentList @('-batchmode','-force-d3d11','-job-worker-count','2','-projectPath',('"'+$proj+'"'),'-executeMethod','LiteCheck.Begin','-logFile',('"'+$log7+'"')) -WindowStyle Hidden -PassThru
$e.PriorityClass='BelowNormal';$e.Id
if($e.WaitForExit(300000)){$e.ExitCode; Get-Content $log7|Select-String '^LITE |error CS|Exception: |Shader error'|ForEach-Object {$_.Line.Substring(0,[Math]::Min(175,$_.Line.Length))}|Select-Object -Last 10}else{throw 'check editor log before proceeding'}
if($e.ExitCode -ne 0 -or !(Select-String -LiteralPath $log7 -Pattern 'LITE COMPLETE')){throw 'Check failed'}
& python -X utf8 -B "$PSScriptRoot/verify.py"
if($LASTEXITCODE){throw 'Verification failed'}
} finally {Pop-Location}
