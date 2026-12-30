# Run from the codex-training checkout, with the isolated 6000.7.0f1 project.
param([ValidateRange(1,90)][int]$Attempts=44,[ValidateSet('full','smooth','lite','serial','feed','view','support')][string[]]$Cases=@('full','smooth'),[string]$LiteFolder='')
$ErrorActionPreference='Stop'
if ((git branch --show-current) -ne 'codex-training') {throw 'Unexpected branch'}
$proj=Join-Path (Get-Location) '.cache/pr8-core35/Project'
$out=Join-Path (Get-Location) '.cache/pr8-core35/TSJoin13/held'
$gate=Join-Path (Get-Location) '.cache/72TS-r07-split-1432/gpu-busy'
$unity='C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe'
$py=Join-Path ([Environment]::GetFolderPath('UserProfile')) 'AppData/Local/Programs/Python/Python312/python.exe'
if (!(Test-Path $py)) {$py=(Get-Command python.exe).Source}
if (!(Test-Path $unity) -or !(Select-String -LiteralPath "$proj/ProjectSettings/ProjectVersion.txt" -SimpleMatch -Pattern '6000.7.0f1')) {throw 'Check the disposable project'}
foreach ($case in $Cases) {if(Test-Path "$out/$case/results.json"){throw "Complete $case"}}
if (($Cases -contains 'lite' -or $Cases -contains 'serial') -and !$LiteFolder){throw 'Missing lite model path'}
$common=Join-Path (Split-Path $PSScriptRoot -Parent) '72TS-Unity-r12'
if (!(Test-Path (Split-Path $gate -Parent))) {throw 'Shared coordination directory is missing'}
[Diagnostics.Process]::GetCurrentProcess().PriorityClass='BelowNormal'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
function Test-StudyInUse {
    $batches=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='ffmpeg.exe' or Name='Unity.exe'" | Where-Object {
        if ($_.Name -eq 'blender.exe' -and $_.CommandLine -match '[\\/]ts07[\\/]k4060[\\/](arms2|arms3|arms4|groups|links|polish|fix4|why4)\.py') {return $false}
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
    foreach($case in $Cases) {
        & $py -B -X utf8 "$PSScriptRoot/prepare.py" $out $case $LiteFolder
        if ($LASTEXITCODE) {throw 'Input validation failed'}
    }
    [IO.File]::WriteAllLines("$out/runs.txt",$Cases,[Text.UTF8Encoding]::new($false))
    $entry='TSJoin13Probe.Begin'
    $log=Join-Path $out "play-$(Get-Date -Format yyyyMMdd-HHmmss).log"
    $probe=Join-Path $proj 'Assets/TSJoin12Probe'
    New-Item -ItemType Directory -Force -Path $probe | Out-Null
    Copy-Item -LiteralPath "$PSScriptRoot/TSJoin13Probe.cs.txt" -Destination "$probe/TSJoin13Probe.cs"
    foreach ($name in 'TS12Timeline','TS12Handover','TSJoin12Player') {
        Copy-Item -LiteralPath "$common/$name.cs.txt" -Destination "$probe/$name.cs"
    }
    [IO.File]::WriteAllText("$probe/TSJoin12Probe.asmdef",'{"name":"TSJoin12Study","references":["VRM10","UniGLTF","UniGLTF.Utils","UniHumanoid","Unity.Collections"],"includePlatforms":[],"autoReferenced":false}',[Text.UTF8Encoding]::new($false))
    $arguments=@('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$proj+'"'),'-executeMethod',$entry,'-logFile',('"'+$log+'"'))
    $editor=Start-Process -FilePath $unity -ArgumentList $arguments -WindowStyle Hidden -PassThru
    $editor.PriorityClass='BelowNormal'
    if ([Environment]::ProcessorCount -ge 8) {$editor.ProcessorAffinity=[IntPtr]0x44}
    "Unity pid $($editor.Id) $log"
    while (!$editor.WaitForExit(90000)) {Get-Content -LiteralPath $log -Tail 2}
    Get-Content -LiteralPath $log | Select-String '^TSJoin1[23] |error CS|Exception: |Shader error' |
        ForEach-Object {$_.Line.Substring(0,[Math]::Min(195,$_.Line.Length))} | Select-Object -Last 18
    if ($editor.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch -Pattern "TSJoin13 DONE")) {throw 'Play Mode failed'}
    "Play Mode completed. Verify the CSV files and captures before publishing."
} finally {
    if ($owned -and (!$editor -or $editor.HasExited)) {[System.IO.Directory]::Delete($gate,$false)}
}
