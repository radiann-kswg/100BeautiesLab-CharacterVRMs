[CmdletBinding()]
param(
    [ValidateSet("Main","Holdout","All","Round2","TuneMain","TuneExtra","Holdout2",
                 "Round3","R3Main","R3Extra","R3Known","Holdout3")][string]$Set = "Main",
    [ValidateSet(356350305,376350305,396350305)][int]$Code = 356350305,
    [switch]$PrepareOnly
)
$ErrorActionPreference = "Stop"
$cpu = [System.Diagnostics.Process]::GetCurrentProcess()
$cpu.PriorityClass = "BelowNormal"
$cpu.ProcessorAffinity = [IntPtr]3
$env:DOTNET_PROCESSOR_COUNT = "1"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..\..")).Path
if ((git -C $root branch --show-current) -ne "claude-training") { throw "Wrong checkout" }
$source = Join-Path $PSScriptRoot "..\ServiceDrive"
$basis = Join-Path $root ".cache\contact5\Project"
$work = Join-Path $root ".cache\service-reverse"
$second = $Set -in @("Round2","TuneMain","TuneExtra","Holdout2")
$third = $Set -in @("Round3","R3Main","R3Extra","R3Known","Holdout3")
if ($second -or $third) {
    $round = if ($third) { "Round3" } else { "Round2" }
    $final = if ($third) { "Holdout3" } else { "Holdout2" }
    $training = if ($third) { "R3Main","R3Extra","R3Known" } else { "TuneMain","TuneExtra" }
    $work = Join-Path $work $round
    $scriptBase = Join-Path $PSScriptRoot $round.ToLowerInvariant()
    $plan = Get-Content "$scriptBase.json" -Raw -Encoding UTF8 | ConvertFrom-Json
}
if ($Set -in @("Round2","Round3")) {
    foreach ($series in $training) {
        if (-not (Test-Path "$work\$series\trials.csv")) {
            & $PSCommandPath -Set $series -PrepareOnly:$PrepareOnly
        }
    }
    if ($PrepareOnly) {
        Write-Output "No Unity launch. $final is reserved for the single locked choice."
        return
    }
    py -3.12 -B "$scriptBase.py" select
    if ($LASTEXITCODE -ne 0) { throw "Training or selection audit failed" }
    if (-not (Test-Path "$work\$final\trials.csv")) {
        & $PSCommandPath -Set $final
    }
    py -3.12 -B "$scriptBase.py" assess
    if ($LASTEXITCODE -ne 0) { throw "$final audit failed" }
    $result = Get-Content "$PSScriptRoot\$round\summary.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $result.accepted) {
        Write-Output "$round did not pass. No model written."
        return
    }
    if (Test-Path "$PSScriptRoot\$round\30-bake.json") {
        Write-Output "Existing playback preserved."
        return
    }
    $recordFlag = "--" + $round.ToLowerInvariant()
    py -3.12 -B "$PSScriptRoot\record.py" $recordFlag
    if ($LASTEXITCODE -ne 0) { throw "$round playback verification failed" }
    return
}
if ($Set -eq "All") {
    if ($PrepareOnly) { throw "Use -PrepareOnly with Main or Holdout" }
    $choice = $null
    foreach ($series in @("Main", "Holdout")) {
        if (-not (Test-Path "$work\$series\trials.csv")) {
            & $PSCommandPath -Set $series -Code $Code
        }
        py -3.12 -B "$PSScriptRoot\evaluate.py" $series
        if ($LASTEXITCODE -ne 0) { throw "Failed audit: $series" }
        $result = Get-Content "$PSScriptRoot\$series\summary.json" -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($series -eq "Main") {
            $choice = $result.selected
            if ($null -ne $choice) { $Code = $choice }
        }
    }
    if ($null -eq $choice -or $result.selected -ne $choice) {
        Write-Output "No profile passed both series. No model written."
        return
    }
    py -3.12 -B "$PSScriptRoot\record.py"
    if ($LASTEXITCODE -ne 0) { throw "Playback verification failed" }
    return
}
$project = Join-Path $work "Project"
$dir = Join-Path $work $Set
$exe = "C:\Program Files\Unity\Hub\Editor\6000.7.0f1\Editor\Unity.exe"
if ((Get-Content "$basis\ProjectSettings\ProjectVersion.txt" -TotalCount 1) -ne "m_EditorVersion: 6000.7.0f1") { throw "Wrong editor" }
if (Test-Path "$project\Temp\UnityLockfile") {
    # A failed licensing startup may leave a closed file. Never remove the lock.
    $lock = [IO.File]::Open("$project\Temp\UnityLockfile","Open","Read","None")
    $lock.Dispose()
}
foreach ($raw in @("trials.csv","poses.bin","origins.bin")) {
    if (Test-Path "$dir\$raw") { throw "Already recorded. Preserve this series: $dir" }
}
if (($second -or $third) -and $Set -eq $final) {
    if ($third) {
        if (Test-Path "$dir\started.lock") { throw "Holdout3 launch already used" }
        py -3.12 -B "$scriptBase.py" verify
        if ($LASTEXITCODE -ne 0) { throw "Invalid pre-test lock" }
    }
    $locked = Get-Content "$PSScriptRoot\$round\selection.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($locked.choice -notin $plan.profiles) { throw "No valid selection" }
}
$null = New-Item -ItemType Directory -Force -Path "$project\Assets",$dir
foreach ($folder in @("ProjectSettings","Packages")) {
    if (-not (Test-Path "$project\$folder")) {
        Copy-Item -LiteralPath "$basis\$folder" -Destination "$project\$folder" -Recurse
    }
}
# Build the harness from ServiceDrive in the private project. Never call steer.py here.
$cs = [IO.File]::ReadAllText("$source\ServiceDrive.cs")
function Add-ReverseHook([string]$anchor, [string]$hook) {
    if ($script:cs.IndexOf($anchor) -lt 0 -or $script:cs.IndexOf($anchor) -ne $script:cs.LastIndexOf($anchor)) {
        throw "Expected one anchor: $anchor"
    }
    $script:cs = $script:cs.Replace($anchor, $hook + [Environment]::NewLine + $anchor)
}
Add-ReverseHook '        int trim=profile/20000000;' @'
        var reverseGuard = new ReverseControl();
        bool guarded = ReverseControl.UsesFeedback(requested);
        if (guarded) profile = 116350305;
'@
Add-ReverseHook '            Vector3 force=-mass*Physics.gravity+reduced*(3600*(setpoint-dx)-120*dv);' @'
            if (guarded && direction < 0) {
                setpoint = reverseGuard.Apply(requested, t, beginX-system.x, system.z-beginZ, slow, setpoint);
                if (reverseGuard.Trigger > 0) fired = reverseGuard.Trigger;
            }
'@
$controller = "ReverseControl.cs"
if ($second -or $third) {
    $controller = "Round2Control.cs"
    $cs = $cs.Replace("ReverseControl", "Round2Control").Replace("system.z-beginZ, slow, setpoint);","system.z-beginZ, slow, b.rotation, setpoint);")
    Add-ReverseHook '        int requested=profile;' '        float maxCommand=0f;'
    Add-ReverseHook '            Vector3 force=-mass*Physics.gravity+reduced*(3600*(setpoint-dx)-120*dv);' '            maxCommand=Mathf.Max(maxCommand,setpoint.magnitude);'
    $cs = $cs.Replace('onset,fired,leastRoom");','onset,fired,leastRoom,flags,restartSec,maxCommand");')
    $cs = $cs.Replace('brakingAt,fired,leastRoom));','brakingAt,fired,leastRoom,reverseGuard.Flags,reverseGuard.Restart,maxCommand));')
    if (-not $cs.Contains("reverseGuard.Flags") -or -not $cs.Contains(",flags,restartSec,maxCommand")) {
        throw "Missing Round2 telemetry"
    }
    if ($third) {
        Copy-Item -LiteralPath "$PSScriptRoot\Round2Control.cs" -Destination "$project\Assets\Round2Control.cs"
        $controller = "Round3Control.cs"
        $cs = $cs.Replace("Round2Control", "Round3Control").Replace("slow, b.rotation, setpoint);","slow, b.rotation, measured, Offset(), setpoint);")
        $cs = $cs.Replace('flags,restartSec,maxCommand");','flags,restartSec,maxCommand,edgeSec,lastEdge,vetoSec,returnSec,quietSec");')
        $cs = $cs.Replace('reverseGuard.Restart,maxCommand));','reverseGuard.Restart,maxCommand,reverseGuard.EdgeSec,reverseGuard.LastEdge,reverseGuard.VetoSec,reverseGuard.ReturnSec,reverseGuard.QuietSec));')
        if (-not $cs.Contains("reverseGuard.QuietSec") -or -not $cs.Contains(",returnSec,quietSec")) {
            throw "Missing Round3 telemetry"
        }
    }
}
[IO.File]::WriteAllText("$project\Assets\ServiceDrive.cs",$cs)
Copy-Item -LiteralPath "$PSScriptRoot\$controller" -Destination "$project\Assets\$controller"
Copy-Item -LiteralPath "$source\Calibrate\hulls.json" -Destination "$dir\hulls.json"
$rates = "220,240,260,280,300,320,340,360,380,384,400,420,440,460,480,500,520"
$coeffs = "0.45,0.50,0.55"
$codes = "116350305,336350305,356350305,376350305,396350305"
if ($Set -eq "Holdout") {
    $rates = "228,252,292,332,372,412,452,492,512"
    $coeffs = "0.425,0.475,0.525,0.575"
    $codes = "116350305,336350305,$Code"
}
if ($second -or $third) {
    $rates = $plan.$Set.rates
    $coeffs = $plan.$Set.coeffs
    $refs = if ($third) { "336350305,556350305" } else { "116350305,336350305" }
    $codes = "$refs," + ($plan.profiles -join ",")
    if ($Set -eq $final) { $codes = "$refs,$($locked.choice)" }
}
$arguments = @("-batchmode","-nographics","-projectPath",('"' + $project + '"'),
    "-job-worker-count","1","-logFile",('"' + "$dir\test.log" + '"'),
    "-executeMethod","ServiceDrive.StartTrial","-hulls",('"' + "$dir\hulls.json" + '"'),
    "-long","1","-exact","1","-save","1","-rates",$rates,"-coeffs",$coeffs,
    "-p27f","skip","-p27b","skip","-p30f","skip","-p30b",$codes)
$manifest = [ordered]@{
    rates=$rates; coeffs=$coeffs; codes=$codes
    controller=(Get-FileHash "$project\Assets\$controller").Hash
    harness=(Get-FileHash "$project\Assets\ServiceDrive.cs").Hash
    base=(Get-FileHash "$source\ServiceDrive.cs").Hash
    physics=(Get-FileHash "$project\ProjectSettings\DynamicsManager.asset").Hash
}
if ($second -or $third) {
    $manifest["plan"] = (Get-FileHash "$scriptBase.json").Hash
    $keys = @("controller","harness","base","physics","plan")
    if ($third) {
        $manifest["hybrid"] = (Get-FileHash "$project\Assets\Round2Control.cs").Hash
        $keys += "hybrid"
    }
    if ($Set -eq $final) {
        foreach ($key in $keys) {
            if ($manifest[$key] -ne $locked.build.$key) { throw "Changed $key after selection" }
        }
        $manifest["selection"] = (Get-FileHash "$PSScriptRoot\$round\selection.json").Hash
    }
}
$manifest | ConvertTo-Json | Set-Content "$dir\settings.json" -Encoding UTF8
Write-Output "$exe $($arguments -join ' ')"
if ($PrepareOnly) { return }
if (Test-Path "$dir\test.log") {
    Copy-Item -LiteralPath "$dir\test.log" -Destination "$dir\startup-$(Get-Date -Format yyyyMMddHHmmss).log"
}
if ($Set -eq "Holdout3") {
    $marker = [IO.File]::Open("$dir\started.lock","CreateNew","Write","None")
    try {
        $bytes = [Text.Encoding]::ASCII.GetBytes($manifest["selection"])
        $marker.Write($bytes,0,$bytes.Length)
    } finally { $marker.Dispose() }
}
$proc = Start-Process -FilePath $exe -ArgumentList $arguments -PassThru -WindowStyle Hidden -WorkingDirectory $work
if (-not $proc.HasExited) {
    $proc.PriorityClass = "BelowNormal"
    $proc.ProcessorAffinity = [IntPtr]3
}
while (-not $proc.WaitForExit(10000)) {
    if (-not (Test-Path "$dir\test.log")) { continue }
    $text = Get-Content "$dir\test.log" -Raw -Encoding UTF8
    if ($text -and $text.Contains('Licensing initialization failed') -and
        ($text -split 're-connection attempt was UN-successful').Length -ge 3 -and
        -not $text.Contains('ServiceDrive start') -and -not $proc.HasExited) {
        $proc.Kill()
        $proc.WaitForExit()
        throw "Unity license unavailable. See $dir\test.log"
    }
}
if ($proc.ExitCode -ne 0 -or -not (Test-Path "$dir\test.log") -or
    -not (Select-String -Path "$dir\test.log" -SimpleMatch "ServiceDrive complete" -Quiet)) {
    throw "No completed Unity run (exit $($proc.ExitCode)). See $dir\test.log"
}
Write-Output "$Set complete"
