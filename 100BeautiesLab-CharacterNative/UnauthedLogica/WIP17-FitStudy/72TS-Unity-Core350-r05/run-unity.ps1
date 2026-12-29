# Isolated Unity batch. Start in the CharacterVRMs root.
$ErrorActionPreference='Stop'
$proj=Join-Path (Get-Location) '.cache/pr8-core35/Project'
$trial=Join-Path (Get-Location) '.cache/pr8-core35/TSRound'
$ck=$PSScriptRoot
if(!(Test-Path "$proj/ProjectSettings/ProjectVersion.txt") -or !(Select-String -LiteralPath "$proj/ProjectSettings/ProjectVersion.txt" -Pattern '6000.7.0f1')){throw 'Need isolated project for Unity 6000.7.0f1 + UniGLTF 0.131.5'}
[Diagnostics.Process]::GetCurrentProcess().PriorityClass='BelowNormal'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
if((git branch --show-current) -ne 'codex-training'){throw 'branch'}
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object {$_.CommandLine.Replace('\','/').Contains('pr8-core35/Project')}){throw 'project active'}
if(Test-Path "$proj/Temp/UnityLockfile"){$file=[System.IO.File]::Open("$proj/Temp/UnityLockfile",'Open','Read','None');$file.Dispose();'unlocked'}
if(Test-Path "$trial/native-only"){throw 'Native-only flag present. Use an independent output folder or clear the flag first.'}
& python -B -X utf8 "$ck/prepare.py" $trial
if($LASTEXITCODE){throw 'input validation'}
$log7="$trial/play-$(Get-Date -Format HHmmss).log"
for($i=0;$i -lt 42;$i++){
  $hw=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits|Select-Object -First 1).Split(',')
  $cpu=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average
  $busy=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe'"|Where-Object {$_.CommandLine -match 'batchmode|--background| -b ' -and $_.CommandLine -notmatch '[/\\ ](make)\.py[" ]'})
  if($busy.Count -eq 0 -and [int]$hw[0] -lt 55 -and [int]$hw[1] -gt 5200 -and $null -ne $cpu -and $cpu -lt 65){break}
  if($i%8 -eq 0){"waiting CPU=$cpu GPU=$hw batch=$($busy.Count)"};Start-Sleep -Seconds 4
 }
 if($i -ge 42){throw 'busy'}
 "$(Get-Date -Format HH:mm:ss) CPU=$cpu GPU=$hw"
Copy-Item "$ck/TS350Probe.cs.txt" "$proj/Assets/TS350Probe.cs"
$e=Start-Process -FilePath 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe' -ArgumentList @('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$proj+'"'),'-executeMethod','TS350Probe.Begin','-logFile',('"'+$log7+'"')) -WindowStyle Hidden -PassThru
$e.PriorityClass='BelowNormal';$e.Id
if($e.WaitForExit(300000)){$e.ExitCode; Get-Content $log7|Select-String '^TS350 |error CS|Exception: |Shader error'|ForEach-Object {$_.Line.Substring(0,[Math]::Min(175,$_.Line.Length))}|Select-Object -Last 20}else{throw 'check editor log before proceeding'}
if($e.ExitCode -ne 0 -or !(Select-String -LiteralPath $log7 -Pattern 'TS350 COMPLETE 3')){throw 'Check aborted'}
& python -B -X utf8 "$ck/audit.py" $trial --save
if($LASTEXITCODE){throw 'verify Unity csv'}
