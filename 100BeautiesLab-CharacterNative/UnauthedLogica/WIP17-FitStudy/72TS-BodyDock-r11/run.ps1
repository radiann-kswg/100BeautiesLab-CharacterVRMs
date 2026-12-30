param([ValidateSet("test","all","build","verify","preview")][string]$Mode="build",[string]$source="",[string[]]$Models=@("4030","4052","4060"))
# Run in a dedicated PowerShell process at the codex-training repository root.
$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$memo=Join-Path $root '.cache/72TS-r07-split-1432'
$lock=Join-Path $memo 'gpu-busy'
$name=$Mode+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff')
$trial=Join-Path $root ('.cache/72ts-bodydock-r11/'+$name)
$exe='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$py="$HOME/AppData/Local/Programs/Python/Python312/python.exe"
$proc=[Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass='BelowNormal'
$proc.ProcessorAffinity=[IntPtr]256
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
if((git branch --show-current) -ne 'codex-training'){throw 'branch'}
if(!(Test-Path "$memo/main-ready.txt")){throw 'main not ready'}
$mine=$false
$editor=$null
try {
  for($i=0;$i -lt 150;$i++){
    if(!(Test-Path -LiteralPath $lock)){
      $gpu=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits | Select-Object -First 1).Split(',')
      $cpu=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average
      $other=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe' or Name='ffmpeg.exe'")
      $busy=@($other | Where-Object {$_.CommandLine -notmatch "AssetImportWorker" -and ($_.Name -eq 'ffmpeg.exe' -or $_.CommandLine -match 'batchmode|--background| -b |pr8-core35[\\/]Project')})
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
  $dir=Split-Path $trial
  [void](New-Item -ItemType Directory -Path $trial)
  "$trial $start"
  $start|Set-Content -Encoding utf8 "$trial/start.txt"
  if($Mode -in 'build','all','test'){
    & $py -B -X utf8 "$PSScriptRoot/build.py" $trial @Models
    if($LASTEXITCODE){throw 'build'}
    if($Mode -eq 'build'){return}
    $source=$trial
  }
  if($Mode -in 'verify','all','test'){
    & $py -B -X utf8 "$PSScriptRoot/verify.py" $source $trial @Models
    if($LASTEXITCODE){throw 'verify'}
    $env:NODE_PATH="$root/.cache/72ius-vrm-r01/node_modules"
    & node "$PSScriptRoot/check.cjs" $source $trial @Models
    if($LASTEXITCODE){throw 'validator'}
    if($Mode -in 'verify','test'){return}
    $Mode='preview'
  }
  $log="$trial/render.log"
  $env:PYTHONDONTWRITEBYTECODE='1'
  $editor=Start-Process -FilePath $exe -ArgumentList @('-b','--factory-startup','--offline-mode','--disable-autoexec','-t','1','--python-exit-code','1','-P',('"'+$PSScriptRoot+'/render.py"'),'--',('"'+$trial+'"'),$Mode,('"'+$source.Trim()+'"')) -WindowStyle Hidden -PassThru -RedirectStandardOutput $log -RedirectStandardError "$trial/error.txt"
  $editor.PriorityClass='BelowNormal'
  $editor.ProcessorAffinity=[IntPtr]256
  $editor.WaitForExit()
  Get-Content $log -Tail 12
  if($editor.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -Pattern 'DOCK COMPLETE')){throw 'see render.log'}
} finally {
  if($editor -and !$editor.HasExited){$editor.WaitForExit()}
  if($mine -and ($ownDir.FullName -eq [IO.Path]::GetFullPath($lock)) -and ((Get-Item -LiteralPath $lock).CreationTimeUtc -eq $ownDir.CreationTimeUtc)){
    [IO.Directory]::Delete($ownDir.FullName,$false)
  }
}
