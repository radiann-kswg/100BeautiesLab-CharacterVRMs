param([ValidateSet('8214','8216')][string]$Unit='8214',
    [ValidateSet('build','check','render','all')][string]$Task='all',
    [string]$Variant='candidate')
$ErrorActionPreference='Stop'
if ($Variant -notmatch '^[a-zA-Z0-9_-]+$') {throw 'Invalid output folder'}
$root=(Resolve-Path "$PSScriptRoot/../../../../..").Path
$lock="$root/.cache/72TS-r07-split-1432/gpu-busy"
$blender='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$python='C:/Users/s-chi/AppData/Local/Python/pythoncore-3.14-64/python.exe'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OMP_NUM_THREADS=$env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS=$env:NUMEXPR_NUM_THREADS='1'
$env:NODE_PATH="$root/.cache/72ius-vrm-r01/node_modules"
$env:CUDA_CACHE_DISABLE='1'
$env:OPTIX_CACHE_PATH=$env:TEMP=$env:TMP=$env:BLENDER_USER_RESOURCES="$PSScriptRoot/.runtime"
[IO.Directory]::CreateDirectory($env:TEMP) | Out-Null
$self=Get-Process -Id $PID
$prio=$self.PriorityClass
$self.PriorityClass='BelowNormal'
$owned=$false
try {
    for ($i=0;$i -lt 90;$i++) {
        if ($i) {Start-Sleep -Seconds 8}
        if (Test-Path -LiteralPath $lock) {if (!($i%6)){Write-Output 'Shared lock busy'};continue}
        $busy=Get-Process -Name blender,unity,ffmpeg -ErrorAction SilentlyContinue
        $busy | Select-Object Name,Id,CPU,StartTime | Out-Host
        $batch=Get-CimInstance Win32_Process -Filter "Name = 'Unity.exe'" | Where-Object {$_.CommandLine -match '-batchmode'}
        if ($batch -or ($busy | Where-Object {$_.Name -in 'blender','ffmpeg'})) {continue}
        $cpu=& $python -B -c "import time,ctypes as c
def sample():
 a,b,d=(c.c_ulonglong() for _ in range(3));assert c.windll.kernel32.GetSystemTimes(c.byref(a),c.byref(b),c.byref(d));return a.value,b.value+d.value
x,y=sample();time.sleep(1.2);i,j=sample();print(round(100*(1-(i-x)/(j-y))))"
        $gpu=(nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits) -split ','
        if ($null -eq $cpu -or $gpu.Count -ne 2){throw 'Load unavailable'}
        Write-Output "$(Get-Date -Format HH:mm:ss) cpu $cpu% gpu $($gpu[0])% free $($gpu[1]) MiB"
        if ([int]$cpu -gt 74 -or [int]$gpu[0] -gt 60 -or [int]$gpu[1] -lt 3700){continue}
        try {New-Item -ItemType Directory -Path $lock -ErrorAction Stop | Out-Null; $owned=$true;break}
        catch {if (!(Test-Path -LiteralPath $lock)) {throw}}
    }
    if (!$owned) {throw 'Still busy'}
    & $blender -b --factory-startup --offline-mode --disable-autoexec -t 1 --python-exit-code 1 -P "$PSScriptRoot/dock.py" -- $Unit $Task $Variant
    if ($LASTEXITCODE){throw "Blender exited $LASTEXITCODE"}
    if (Test-Path "$PSScriptRoot/$Variant/$Unit/WithCore") {
        & node "$PSScriptRoot/validate.cjs" "$PSScriptRoot/$Variant/$Unit/WithCore"
        if ($LASTEXITCODE){throw 'Loaded glTF validation failed'}
    }
    if ($Task -ne 'render'){
        & node "$PSScriptRoot/validate.cjs" "$PSScriptRoot/$Variant/$Unit"
        if ($LASTEXITCODE){throw 'glTF validation failed'}
    }
} finally {
    if ($owned) {[IO.Directory]::Delete($lock,$false)}
    $self.PriorityClass=$prio
}
