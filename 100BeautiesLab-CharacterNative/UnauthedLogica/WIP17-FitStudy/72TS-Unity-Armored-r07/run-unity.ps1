# Run in a dedicated PowerShell process at the codex-training repository root.
$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$proj=Join-Path $root '.cache/pr8-core35/Project'
$memo=Join-Path $root '.cache/72TS-r07-split-1432'
$lock=Join-Path $memo 'gpu-busy'
$env:TS_R07_RUN=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$trial=Join-Path $root ('.cache/72ts-unity-armored-r07/'+$env:TS_R07_RUN)
$exe='C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe'
$py="$HOME/AppData/Local/Programs/Python/Python312/python.exe"
$proc=[Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass='BelowNormal'
$proc.ProcessorAffinity=[IntPtr]16
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
if((git branch --show-current) -ne 'codex-training'){throw 'branch'}
if(!(Select-String -LiteralPath "$proj/ProjectSettings/ProjectVersion.txt" -SimpleMatch '6000.7.0f1')){throw 'isolated project required'}
if(!(Test-Path "$memo/main-ready.txt")){throw 'main not ready'}
$mine=$false
$editor=$null
try {
  for($i=0;$i -lt 60;$i++){
    if(!(Test-Path -LiteralPath $lock)){
      $gpu=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits | Select-Object -First 1).Split(',')
      $cpu=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average
      $other=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe' or Name='ffmpeg.exe'")
      $busy=@($other | Where-Object {$_.Name -eq 'ffmpeg.exe' -or $_.CommandLine -match 'batchmode|--background| -b |pr8-core35[\\/]Project'})
      $start="$(Get-Date -Format HH:mm:ss) CPU=$cpu GPU=$gpu active=$($other.Name -join ',') batch=$($busy.Count)"
      if($i%5 -eq 0){$start}
      if($null -ne $cpu -and $cpu -lt 83 -and [int]$gpu[0] -lt 35 -and [int]$gpu[1] -gt 8200 -and !$busy.Count){
        try{$ownDir=New-Item -ItemType Directory -Path $lock -ErrorAction Stop;$mine=$true;break}
        catch{if(!(Test-Path -LiteralPath $lock)){throw}}
      }
    }
    Start-Sleep -Seconds 4
  }
  if(!$mine){throw 'busy'}
  if(Test-Path "$proj/Temp/UnityLockfile"){$file=[IO.File]::Open("$proj/Temp/UnityLockfile",'Open','Read','None');$file.Dispose()}
  "ARMED $trial $start"
  [void](New-Item -ItemType Directory -Path $trial)
  $start|Set-Content -Encoding utf8 "$trial/start.txt"
  & $py -B -X utf8 "$PSScriptRoot/prepare.py" $trial
  if($LASTEXITCODE){throw 'prepare'}
  $probe="$proj/Assets/TSArmoredR07"
  if(!(Test-Path $probe)){[void](New-Item -Path $probe -ItemType Directory)}
  $source=Join-Path (Split-Path $PSScriptRoot -Parent) 'Armed37-Check-r07/Core350-VRM-r01'
  $files=(Get-Content "$trial/inputs.json" -Raw|ConvertFrom-Json).scripts
  foreach($name in 'TS350Player','TS350Playback','TSArmoredR07'){
    $folder=if($name -eq 'TSArmoredR07'){$PSScriptRoot}else{$source}
    $filename="$name.cs.txt"
    if((Get-FileHash "$folder/$filename").Hash -ne $files.$filename){throw 'source changed'}
    Copy-Item -LiteralPath "$folder/$filename" -Destination "$probe/$name.cs"
  }
  [IO.File]::WriteAllText("$probe/TSArmoredR07.asmdef",'{"name":"TSArmoredR07Study","references":["VRM10","UniGLTF","UniGLTF.Utils","UniHumanoid","Unity.Collections"],"includePlatforms":[],"autoReferenced":false}',[Text.UTF8Encoding]::new($false))
  $log="$trial/play.log"
  $editor=Start-Process -FilePath $exe -ArgumentList @('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$proj+'"'),'-executeMethod','TSArmoredR07.Begin','-logFile',('"'+$log+'"')) -WindowStyle Hidden -PassThru
  $editor.PriorityClass='BelowNormal'
  $editor.ProcessorAffinity=[IntPtr]16
  "Unity $($editor.Id)"
  $editor.WaitForExit()
  Get-Content $log | Select-String '^R07H |error CS|Exception: |Shader error' | Select-Object -Last 18
  if($editor.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -Pattern 'R07H COMPLETE 3')){throw 'check play.log'}
} finally {
  if($editor -and !$editor.HasExited){$editor.WaitForExit()}
  if($mine -and ($ownDir.FullName -eq [IO.Path]::GetFullPath($lock)) -and ((Get-Item -LiteralPath $lock).CreationTimeUtc -eq $ownDir.CreationTimeUtc)){
    [IO.Directory]::Delete($ownDir.FullName,$false)
  }
}
