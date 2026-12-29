# Isolated Unity batch. Start in the CharacterVRMs root.
param([switch]$Prepared)
$ErrorActionPreference='Stop'
$proj=Join-Path (Get-Location) '.cache/pr8-core35/Project'
$trial=Join-Path (Get-Location) '.cache/pr8-core35/TSShell6'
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
$py=(Get-Command python -CommandType Application|Select-Object -First 1).Source
if(Test-Path -LiteralPath "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"){$py="$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"}
if(!$Prepared){
 & $py -B -X utf8 "$ck/prepare.py" $trial
 if($LASTEXITCODE){throw 'input validation'}
}
$log7="$trial/play-$(Get-Date -Format HHmmss).log"
for($i=0;$i -lt 42;$i++){
  $hw=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits|Select-Object -First 1).Split(',')
  $cpu=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average
  $busy=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe'"|Where-Object {$_.CommandLine -match 'batchmode|--background| -b '})
  if($busy.Count -eq 0 -and [int]$hw[0] -lt 32 -and [int]$hw[1] -gt 8200 -and $null -ne $cpu -and $cpu -lt 73){break}
  if($i%8 -eq 0){"waiting CPU=$cpu GPU=$hw batch=$($busy.Count)"};Start-Sleep -Seconds 4
 }
 if($i -ge 42){throw 'busy'}
 "$(Get-Date -Format HH:mm:ss) CPU=$cpu GPU=$hw"
$legacy=Join-Path (Split-Path -Parent $ck) '72TS-Unity-Core350-r05/TS350Probe.cs.txt'
if(!(Test-Path "$proj/Assets/TS350Probe.cs")){Copy-Item -LiteralPath $legacy -Destination "$proj/Assets/TS350Probe.cs"}
if((Get-FileHash -LiteralPath $legacy).Hash -ne (Get-FileHash -LiteralPath "$proj/Assets/TS350Probe.cs").Hash){throw 'Different version of the prior STEP helper'}
Copy-Item "$ck/TSShellProbe.cs.txt" "$proj/Assets/TSShellProbe.cs"
$e=Start-Process -FilePath 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe' -ArgumentList @('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$proj+'"'),'-executeMethod','TSShellProbe.Begin','-logFile',('"'+$log7+'"')) -WindowStyle Hidden -PassThru
$e.PriorityClass='BelowNormal';$e.Id
if($e.WaitForExit(300000)){$e.ExitCode; Get-Content $log7|Select-String '^TS6 |error CS|Exception: |Shader error'|ForEach-Object {$_.Line.Substring(0,[Math]::Min(175,$_.Line.Length))}|Select-Object -Last 20}else{throw 'check editor log before proceeding'}
if($e.ExitCode -ne 0 -or !(Select-String -LiteralPath $log7 -Pattern 'TS6 COMPLETE 4')){throw 'Check aborted'}
& $py -B -X utf8 "$ck/audit.py" $trial
if($LASTEXITCODE){throw 'verify Unity csv'}
