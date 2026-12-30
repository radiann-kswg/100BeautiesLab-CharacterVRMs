param([string]$probe,[switch]$probeOnly)
# Run in a dedicated PowerShell process at the codex-training repository root.
$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$memo=Join-Path $root '.cache/72TS-r07-split-1432'
$lock=Join-Path $memo 'gpu-busy'
$name="test"+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff')
$trial=Join-Path $root ('.cache/72ts4060-bodydock-r12/'+$name)
$py="$HOME/AppData/Local/Programs/Python/Python312/python.exe"
$proc=[Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass='BelowNormal'
$proc.ProcessorAffinity=[IntPtr]256
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS=$env:MKL_NUM_THREADS='1'
if((git branch --show-current) -ne 'codex-training'){throw 'branch'}
if(!(Test-Path "$memo/main-ready.txt")){throw 'main not ready'}
$mine=$false
try {
  for($i=0;$i -lt 150;$i++){
    if(!(Test-Path -LiteralPath $lock)){
      $gpu=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits | Select-Object -First 1).Split(',')
      $cpu=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average
      $other=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe' or Name='ffmpeg.exe'")
      $busy=@($other | Where-Object {!($_.Name -eq "blender.exe" -and $_.CommandLine -match '[\\/]arms2\.py(?:["\s]|$)' -and $_.CommandLine -match '-t 1\b') -and $_.CommandLine -notmatch "AssetImportWorker" -and ($_.Name -eq 'ffmpeg.exe' -or $_.CommandLine -match 'batchmode|--background| -b |pr8-core35[\\/]Project')})
      $start="$(Get-Date -Format HH:mm:ss) CPU=$cpu GPU=$gpu active=$($other.Name -join ',') batch=$($busy.Count)"
      if($i%5 -eq 0){$start}
      if($null -ne $cpu -and $cpu -lt 80 -and [int]$gpu[0] -lt 35 -and [int]$gpu[1] -gt 8200 -and !$busy.Count){
        try{$ownDir=New-Item -ItemType Directory -Path $lock -ErrorAction Stop;$mine=$true;break}
        catch{if(!(Test-Path -LiteralPath $lock)){throw}}
      }
    }
    Start-Sleep -Seconds 5
  }
  if(!$mine){throw 'busy'}
  [void](New-Item -ItemType Directory -Path $trial)
  "$trial $start"
  $start|Set-Content -Encoding utf8 "$trial/start.txt"
  $exe='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
  if(!$probe){
    & $exe -b --factory-startup --gpu-backend opengl --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$PSScriptRoot/touch.py" -- $trial
    if($LASTEXITCODE){throw 'GPU support probe'}
    $probe=$trial
    if($probeOnly){return}
  }
  & $py -B -X utf8 "$PSScriptRoot/feed.py" $trial $probe
  if($LASTEXITCODE){throw 'build or geometry check'}
  & $exe -b --factory-startup --gpu-backend opengl --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P "$PSScriptRoot/audit.py" -- $trial $probe
  if($LASTEXITCODE){throw 'GPU clearance'}
  $env:NODE_PATH="$root/.cache/72ius-vrm-r01/node_modules"
  & node --v8-pool-size=1 "$PSScriptRoot/../72TS-BodyDock-r11/check.cjs" $trial $trial 4060
  if($LASTEXITCODE){throw 'validator'}
} finally {
  if($mine -and ($ownDir.FullName -eq [IO.Path]::GetFullPath($lock)) -and ((Get-Item -LiteralPath $lock).CreationTimeUtc -eq $ownDir.CreationTimeUtc)){
    [IO.Directory]::Delete($ownDir.FullName,$false)
  }
}




