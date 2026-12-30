# Run from the repository root in PowerShell 7.
param(
    [string]$BuildRoot = '100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/72TS-BodyDock-r11',
    [ValidateSet('4030','4052','4060')][string[]]$Models = @('4060','4030','4052'),
    [ValidateSet('dock','stroke','follow')][string]$Mode = 'dock',
    [string]$Blender = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe',
    [ValidateRange(0,1800)][int]$WaitSeconds = 180
)
$ErrorActionPreference = "Stop"
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:PYTHONDONTWRITEBYTECODE = '1'
$memo = Resolve-Path .cache/72TS-r07-split-1432
$scriptFile = Join-Path $PSScriptRoot 'check.py'
if ($Mode -ne 'dock') {
    $Models = @('4060')
    if ($Mode -eq 'stroke') {
        $scriptFile = Join-Path $PSScriptRoot 'support.py'
        $BuildRoot = Join-Path $PSScriptRoot '../72TS4060-BodyDock-r11c'
    } else {
        $scriptFile = Join-Path $PSScriptRoot '../72TS-Path-r11d/verify.py'
        $BuildRoot = Join-Path $PSScriptRoot '../72TS4060-BodyDock-r11d'
    }
}
if ((git branch --show-current) -ne 'codex-training') {throw 'Wrong branch'}
foreach ($k in $Models) {
    $glb = Join-Path $BuildRoot "$k/dock.glb"
    if (!(Test-Path -LiteralPath $glb -PathType Leaf)) {throw "Missing $glb"}
}
$until = (Get-Date).AddSeconds($WaitSeconds)
while ($true) {
    $cpu = (Get-CimInstance Win32_Processor).LoadPercentage
    $watch = @{}
    Get-Process -Name Unity -ErrorAction SilentlyContinue | ForEach-Object { $watch[$_.Id] = $_.CPU }
    Start-Sleep -Milliseconds 1800
    $jobs = @(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe' or Name='ffmpeg.exe'" | Where-Object {
        $idNow = [int]$_.ProcessId
        if ($_.Name -eq 'Unity.exe' -and $watch.ContainsKey($idNow) -and
            ($_.CommandLine -notmatch 'batchmode' -or $_.CommandLine -match 'AssetImportWorker')) {
            $now = Get-Process -Id $idNow -ErrorAction SilentlyContinue
            $now -and ($now.CPU - $watch[$idNow] -ge 0.18)
        } else {
            $true
        }
    })
    $usage = nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits
    Write-Output "CPU $cpu % / GPU % and free MiB $usage"
    $jobs | Format-Table Name,ProcessId
    if ($null -ne $cpu -and $cpu -le 80 -and !$jobs.Count -and $usage -and
        [int]($usage.Split(',')[0]) -le 65 -and [int]($usage.Split(',')[1]) -ge 4500 -and
        (Test-Path "$memo/main-ready.txt") -and !(Test-Path "$memo/gpu-busy")) {break}
    if ((Get-Date) -ge $until) {throw 'Host busy'}
    Start-Sleep -Seconds 10
}
$lock = New-Item -ItemType Directory -Path "$memo/gpu-busy" -ErrorAction Stop
try {
    & $Blender -b --factory-startup --gpu-backend opengl --disable-autoexec --offline-mode -t 1 --python-exit-code 1 -P $scriptFile -- $BuildRoot @Models
    if ($LASTEXITCODE) {throw "Blender exit $LASTEXITCODE"}
} finally {
    [System.IO.Directory]::Delete($lock.FullName,$false)
}
