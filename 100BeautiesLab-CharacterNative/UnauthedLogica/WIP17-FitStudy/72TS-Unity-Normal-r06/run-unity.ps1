# Isolated Unity batch. Start in the CharacterVRMs root.
param([switch]$Pivot4060,[switch]$Details)
if($Pivot4060 -and $Details){throw "Choose a single test set"}
$ErrorActionPreference='Stop'
$proj=Join-Path (Get-Location) '.cache/pr8-core35/Project'
$trial=Join-Path (Get-Location) '.cache/pr8-core35/TSNormal06'
$ck=$PSScriptRoot
$revision='r06'
$count=3
$extra=@()
if($Details){
  $revision='detail'
  $count=2
  $trial=Join-Path (Get-Location) '.cache/pr8-core35/TSDetails07'
  $extra=@('-tsDetails07')
}
if($Pivot4060){
  $revision='r07'
  $count=1
  $trial=Join-Path (Get-Location) '.cache/pr8-core35/TS4060Pivot07B'
  $extra=@('-ts4060Pivot07')
}
if(Test-Path "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"){$python="$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"}else{$python=(Get-Command python.exe).Source}
if(!(Test-Path "$proj/ProjectSettings/ProjectVersion.txt") -or !(Select-String -LiteralPath "$proj/ProjectSettings/ProjectVersion.txt" -Pattern '6000.7.0f1')){throw 'Need isolated project for Unity 6000.7.0f1 + UniGLTF 0.131.5'}
[Diagnostics.Process]::GetCurrentProcess().PriorityClass='BelowNormal'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
if((git branch --show-current) -ne 'codex-training'){throw 'branch'}
if(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"|Where-Object {$_.CommandLine.Replace('\','/').Contains('pr8-core35/Project')}){throw 'project active'}
if(Test-Path "$proj/Temp/UnityLockfile"){$file=[System.IO.File]::Open("$proj/Temp/UnityLockfile",'Open','Read','None');$file.Dispose();'unlocked'}
& $python -B -X utf8 "$ck/prepare.py" $trial $revision
if($LASTEXITCODE){throw "input validation"}
$log7="$trial/play-$(Get-Date -Format HHmmss).log"
for($i=0;$i -lt 24;$i++){
  $hw=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits|Select-Object -First 1).Split(',')
  $busy=@(Get-Process -Name 'blender','ffmpeg' -ErrorAction SilentlyContinue)
  if($busy.Count){if($i%8 -eq 0){"waiting for active job"};Start-Sleep -Seconds 4;continue}
  $cpu=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average
  $busy=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe' or Name='ffmpeg.exe'"|Where-Object {$_.Name -ne 'Unity.exe' -or $_.CommandLine -match 'batchmode|pr8-core35'})
  if($busy.Count -eq 0 -and [int]$hw[0] -lt 28 -and [int]$hw[1] -gt 8200 -and $null -ne $cpu -and $cpu -lt 83){break}
  if($i%8 -eq 0){"waiting CPU=$cpu GPU=$hw batch=$($busy.Count)"};Start-Sleep -Seconds 4
 }
 if($i -ge 24){throw 'busy'}
 "$(Get-Date -Format HH:mm:ss) CPU=$cpu GPU=$hw"
$probe=Join-Path $proj 'Assets/TSNormalProbe'
[void](New-Item -ItemType Directory -Force -Path $probe)
$source=$ck
$manifest=Get-Content "$trial/inputs.json" -Raw | ConvertFrom-Json
if((Get-FileHash "$source/TSNormalPlayer.cs.txt").Hash -ne $manifest.items[0].player){throw 'Player changed'}
Copy-Item "$ck/TSNormalProbe.cs.txt" "$probe/TSNormalProbe.cs"
Copy-Item "$source/TSNormalPlayer.cs.txt" "$probe/TSNormalPlayer.cs"
[IO.File]::WriteAllText("$probe/TSNormalProbe.asmdef",'{"name":"TSNormalProbeStudy","references":["VRM10","UniGLTF","UniGLTF.Utils","UniHumanoid","Unity.Collections"],"includePlatforms":[],"autoReferenced":false}',[Text.UTF8Encoding]::new($false))
$e=Start-Process -FilePath 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe' -ArgumentList (@('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$proj+'"'),'-executeMethod','TSNormalProbe.Begin','-logFile',('"'+$log7+'"')) + $extra) -WindowStyle Hidden -PassThru
$e.PriorityClass='Idle';if([Environment]::ProcessorCount -ge 8){$e.ProcessorAffinity=[IntPtr]0xC0};$e.Id
if($e.WaitForExit(600000)){$e.ExitCode; Get-Content $log7|Select-String '^TSNormal06 |error CS|Exception: |Shader error'|ForEach-Object {$_.Line.Substring(0,[Math]::Min(175,$_.Line.Length))}|Select-Object -Last 20}else{throw 'check editor log before proceeding'}
if($e.ExitCode -ne 0 -or !(Select-String -LiteralPath $log7 -Pattern "TSNormal06 COMPLETE $count")){throw 'Check aborted'}
& $python -B -X utf8 "$ck/audit.py" $trial $revision
if($LASTEXITCODE){throw 'verify Unity csv'}
