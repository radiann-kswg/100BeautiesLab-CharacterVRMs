param([ValidateSet('8214','8216','6264','62256','gallery','still','dock','contacts','details')][string]$Unit='8214')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../../../..").Path
$src=(Resolve-Path "$PSScriptRoot/../..").Path
$lock="$root/.cache/72TS-r07-split-1432/gpu-busy"
$blender='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OMP_NUM_THREADS=$env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS=$env:NUMEXPR_NUM_THREADS='1'
$env:NODE_PATH="$root/.cache/72ius-vrm-r01/node_modules"
$env:CUDA_CACHE_DISABLE='1'
$cache="$root/.cache/72ius-dock-r02"
[IO.Directory]::CreateDirectory($cache) | Out-Null
$env:OPTIX_CACHE_PATH=$env:TEMP=$env:TMP=$env:BLENDER_USER_RESOURCES=$cache
$self=Get-Process -Id $PID
$self.PriorityClass='BelowNormal'
$available=$self.ProcessorAffinity.ToInt64()
$mask=0L
$n=0
for($i=0;$i -lt 63 -and $n -lt 2;$i++){
    $bit=1L -shl $i
    if($available -band $bit){$mask=$mask -bor $bit;$n++}
}
$self.ProcessorAffinity=[IntPtr]$mask
$owned=$false
try {
    for($i=0;$i -lt 180;$i++) {
        if($i){Start-Sleep -Seconds 8}
        if(Test-Path -LiteralPath $lock){continue}
        $filter="Name='blender.exe' OR Name='Unity.exe' OR Name='ffmpeg.exe'"
        $start=@{}
        foreach($job in Get-CimInstance Win32_Process -Filter $filter){
            if($job.Name -ne 'Unity.exe' -or !$job.CommandLine -or $job.CommandLine -match 'batchmode|AssetImportWorker'){
                $start[$job.ProcessId]=[double]$job.KernelModeTime+$job.UserModeTime
            }
        }
        if($start.Count){Start-Sleep -Seconds 3}
        $busy=@(foreach($job in Get-CimInstance Win32_Process -Filter $filter){
            if($job.Name -eq 'Unity.exe' -and $job.CommandLine -and $job.CommandLine -notmatch 'batchmode|AssetImportWorker'){continue}
            $delta=([double]$job.KernelModeTime+$job.UserModeTime-$start[$job.ProcessId])/1e7
            if(!$start.ContainsKey($job.ProcessId) -or $delta -gt 0.10 -or $job.Name -eq 'blender.exe'){$job.ProcessId}
        })
        if($busy.Count){if(!($i%6)){Write-Output "Waiting for jobs $busy"};continue}
        $cpu=(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average
        $gpu=(nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits) -split ','
        if($null -eq $cpu -or $gpu.Count -ne 2){throw 'Load unavailable'}
        Write-Output "$(Get-Date -Format HH:mm:ss) cpu $cpu% gpu $($gpu[0])% free $($gpu[1]) MiB"
        if([int]$gpu[1] -lt 3700){continue}
        if([int]$cpu -gt 74){$self.PriorityClass='Idle'}
        if(Get-Process blender -ErrorAction SilentlyContinue){continue}
        try { New-Item -ItemType Directory -Path $lock -ErrorAction Stop | Out-Null; $owned=$true;break }
        catch {if(!(Test-Path -LiteralPath $lock)){throw}}
    }
    if(!$owned){throw 'Still busy'}
    $script=if($Unit -eq 'details'){"$PSScriptRoot/details.py"}elseif($Unit -eq 'contacts'){"$src/fixed_contacts.py"}elseif($Unit -match '^\d'){"$PSScriptRoot/build.py"}else{"$src/vrm_gallery.py"}
    & $blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 -P $script -- $Unit
    if($LASTEXITCODE){throw "Blender exited $LASTEXITCODE"}
    if($Unit -match '^\d'){
        & node.exe --single-threaded "$src/validate.cjs" $Unit
        if($LASTEXITCODE){throw 'glTF validation failed'}
    }
} finally {
    if($owned){[IO.Directory]::Delete($lock,$false)}
}
