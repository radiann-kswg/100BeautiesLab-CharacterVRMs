param([string]$Unit='8214',[string]$Mode='check')
$ErrorActionPreference='Stop'
$exe='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$env:OPENBLAS_NUM_THREADS=$env:OMP_NUM_THREADS=$env:MKL_NUM_THREADS='1'
$env:CUDA_CACHE_DISABLE='1'
$proc=Get-Process -Id $PID
$proc.PriorityClass='BelowNormal'
$proc.ProcessorAffinity=2050
$dir=Join-Path $PSScriptRoot "72IUS$Unit"
$env:TEMP=$env:TMP=$dir
$env:BLENDER_USER_RESOURCES=$env:OPTIX_CACHE_PATH=Join-Path $PSScriptRoot '.runtime'
[IO.Directory]::CreateDirectory($env:OPTIX_CACHE_PATH) | Out-Null
Push-Location $dir
try {
    while(Get-Process blender -ErrorAction SilentlyContinue){Start-Sleep -Seconds 5}
    $options=@('-b','--factory-startup','--offline-mode','--disable-autoexec','-t','2','--python-exit-code','1')
    if($Mode -in 'check','quick','build') { $options+='-P','build.py' }
    else { $options+="72IUS$Unit.blend" }
    if($Mode -in 'quick','check','audit') { $options+='-P','../inspect_model.py' }
    elseif($Mode -eq 'clearance') { $options+='-P','../clearance.py' }
    elseif($Mode -eq 'section') { $options+='-P','../section.py' }
    elseif($Mode -ne 'build') { $options+='-P','../shoot.py' }
    & $exe @options -- $Mode > "$Mode.log"
    if($LASTEXITCODE){Get-Content "$Mode.log" -Tail 20;throw "Error $Unit $Mode"}
    Get-Content "$Mode.log" -Tail 10
} finally {Pop-Location}

