# Run from the codex-training checkout, with the isolated 6000.7.0f1 project.
param([ValidateRange(1,90)][int]$Attempts=18,[switch]$RepairShots)
$ErrorActionPreference='Stop'
if ((git branch --show-current) -ne 'codex-training') {throw 'Unexpected branch'}
$proj=Join-Path (Get-Location) '.cache/pr8-core35/Project'
$out=Join-Path (Get-Location) '.cache/pr8-core35/TSDock11'
$gate=Join-Path (Get-Location) '.cache/72TS-r07-split-1432/gpu-busy'
$unity='C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe'
$py="$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"
if (!(Test-Path $py)) {$py=(Get-Command python.exe).Source}
if (!(Test-Path $unity) -or !(Select-String -LiteralPath "$proj/ProjectSettings/ProjectVersion.txt" -SimpleMatch -Pattern '6000.7.0f1')) {throw 'Check the disposable project'}
if (Test-Path "$out/results.json") {throw 'Completed study exists. Inspect it before starting a new run.'}
if (!(Test-Path (Split-Path $gate -Parent))) {throw 'Shared coordination directory is missing'}
[Diagnostics.Process]::GetCurrentProcess().PriorityClass='BelowNormal'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
function Test-StudyInUse {
    $batches=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='ffmpeg.exe' or Name='Unity.exe'" | Where-Object {
        $_.Name -ne 'Unity.exe' -or !$_.CommandLine -or $_.CommandLine -match 'pr8-core35' -or
           ($_.CommandLine -match 'batchmode' -and $_.CommandLine -notmatch 'AssetImportWorker')
    })
    return ($batches.Count -ne 0)
}
$owned=$false
for ($i=0; $i -lt $Attempts; $i++) {
    if ($i) {Start-Sleep -Seconds 7}
    if (Test-Path -LiteralPath $gate) {continue}
    if (Test-StudyInUse) {continue}
    $cpu=(Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime
    $hw=(nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits | Select-Object -First 1).Split(',')
    if ($null -eq $cpu -or $cpu -ge 80 -or [int]$hw[0] -ge 30 -or [int]$hw[1] -lt 8000) {continue}
    try {New-Item -ItemType Directory -Path $gate -ErrorAction Stop | Out-Null}
    catch [System.IO.IOException] {continue}
    $owned=$true
    break
}
if (!$owned) {throw 'No free GPU slot, nothing started'}
$editor=$null
try {
    if (Test-StudyInUse) {throw 'Another job started'}
    if (Test-Path "$proj/Temp/UnityLockfile") {
        $file=[System.IO.File]::Open("$proj/Temp/UnityLockfile",'Open','Read','None')
        $file.Dispose()
    }
    "CPU=$cpu GPU=$hw $(Get-Date -Format s)"
    if ($RepairShots) {
        if (!(Test-Path "$out/4060N-baked.csv")) {throw 'No original run'}
        $entry='TSDock11Probe.Repair'
        $expected=3
    } else {
        & $py -B -X utf8 "$PSScriptRoot/prepare.py" $out
        if ($LASTEXITCODE) {throw 'Input validation failed'}
        $entry='TSDock11Probe.Begin'
        $expected=4
    }
    $log=Join-Path $out "play-$(Get-Date -Format yyyyMMdd-HHmmss).log"
    $probe=Join-Path $proj 'Assets/TSDock11Probe'
    New-Item -ItemType Directory -Force -Path $probe | Out-Null
    foreach ($name in 'TSDock11Probe','TSDock11Player') {
        Copy-Item -LiteralPath "$PSScriptRoot/$name.cs.txt" -Destination "$probe/$name.cs"
    }
    [IO.File]::WriteAllText("$probe/TSDock11Probe.asmdef",'{"name":"TSDock11Study","references":["VRM10","UniGLTF","UniGLTF.Utils","UniHumanoid","Unity.Collections"],"includePlatforms":[],"autoReferenced":false}',[Text.UTF8Encoding]::new($false))
    $arguments=@('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$proj+'"'),'-executeMethod',$entry,'-logFile',('"'+$log+'"'))
    $editor=Start-Process -FilePath $unity -ArgumentList $arguments -WindowStyle Hidden -PassThru
    $editor.PriorityClass='BelowNormal'
    if ([Environment]::ProcessorCount -ge 8) {$editor.ProcessorAffinity=[IntPtr]0xC0}
    "Unity pid $($editor.Id) $log"
    while (!$editor.WaitForExit(90000)) {Get-Content -LiteralPath $log -Tail 2}
    Get-Content -LiteralPath $log | Select-String '^TSDock11 |error CS|Exception: |Shader error' |
        ForEach-Object {$_.Line.Substring(0,[Math]::Min(195,$_.Line.Length))} | Select-Object -Last 18
    if ($editor.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch -Pattern "TSDock11 COMPLETE $expected")) {throw 'Play Mode failed'}
    & $py -B -X utf8 "$PSScriptRoot/audit.py" $out
    if ($LASTEXITCODE) {throw 'Check Unity measurements'}
} finally {
    if ($owned -and (!$editor -or $editor.HasExited)) {[System.IO.Directory]::Delete($gate,$false)}
}
