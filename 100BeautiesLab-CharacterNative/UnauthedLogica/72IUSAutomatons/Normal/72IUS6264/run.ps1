param([string]$Mode='check',[string[]]$Units=@('6264','62256'))
$ErrorActionPreference='Stop'
$exe='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$env:OPENBLAS_NUM_THREADS=$env:OMP_NUM_THREADS=$env:MKL_NUM_THREADS='1'
$env:CUDA_CACHE_DISABLE='1'
$proc=Get-Process -Id $PID
$proc.PriorityClass='BelowNormal'
$proc.ProcessorAffinity=2050
foreach($unit in $Units) {
    if($Mode -in 'bottom','encode' -and $unit -ne '6264'){continue}
    $dir=Join-Path (Split-Path $PSScriptRoot) "72IUS$unit"
    Push-Location $dir
    try {
        $env:TEMP=$env:TMP=$dir
        $env:BLENDER_USER_RESOURCES=$env:OPTIX_CACHE_PATH=Join-Path $dir '.runtime'
        $opts=@('-b','--factory-startup','--offline-mode','--disable-autoexec','-t','2','--python-exit-code','1')
        $model="72IUS$unit.blend"
        switch($Mode){
            'bottom' {$opts+=$model,'-P','steer_movie.py','--','bottom'}
            'encode' {$opts+=$model,'-P','steer_movie.py','--','encode'}
            'sweep' {$opts+=$model,'-P','../72IUS6264/sweep.py'}
            'quick' {$opts+='-P','build.py','--','check','quick'}
            'check' {$opts+='-P','build.py','--','check'}
            'preview' {$opts+=$model,'-P','studio.py','--','preview'}
            'audit' {$opts+=$model,'-P','audit.py','-P','../72IUS6264/supports.py'}
            'movie' {$opts+=$model,'-P','studio.py','--','movie'}
            'render' {$opts+=$model,'-P','studio.py','--','all'}
            'verify' {$opts+=$model,'-P','verify_media.py','-P','movie_readback.py'}
            default {throw "Unknown mode $Mode"}
        }
        while(Get-Process blender -ErrorAction SilentlyContinue){Start-Sleep -Seconds 5}
        & $exe @opts > "$Mode.log"
        if($LASTEXITCODE){Get-Content "$Mode.log" -Tail 25;throw "Error $unit $Mode"}
        if($Mode -eq 'bottom'){& .\turn_panel.ps1}
        if($Mode -eq 'encode'){& .\check_turn.ps1}
        if($Mode -eq 'verify'){& .\sheet.ps1}
        Get-Content "$Mode.log" -Tail 12
    } finally {Pop-Location}
}