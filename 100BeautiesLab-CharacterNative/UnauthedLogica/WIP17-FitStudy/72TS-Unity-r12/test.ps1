# Compile against the existing isolated project's Unity references, without launching the Editor.
param([string]$PythonExe = "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe")
$ErrorActionPreference = 'Stop'
if ((git branch --show-current) -ne 'codex-training') {throw 'Use codex-training'}
$repo = (git rev-parse --show-toplevel)
$project = Join-Path $repo '.cache/pr8-core35/Project'
$test = Join-Path $repo '.cache/72TS-Unity-r12/test'
$sdk = 'C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Data/DotNetSdk'
$dotnet = "$sdk/dotnet.exe"
$csc = (Get-Item "$sdk/sdk/*/Roslyn/bincore/csc.dll" | Sort-Object FullName -Descending | Select-Object -First 1).FullName
$runtime = Get-ChildItem "$sdk/shared/Microsoft.NETCore.App" -Directory | Sort-Object Name -Descending | Select-Object -First 1
$player = Join-Path $PSScriptRoot 'TSJoin12Player.cs.txt'
$refs = Get-Item "$project/Library/Bee/artifacts/*.dag/TSDock11Study.rsp" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (!$refs -or !$runtime -or !$csc) {throw 'The tested Unity SDK and r11 project references are required'}
if (!(Test-Path -LiteralPath $PythonExe -PathType Leaf)) {throw 'Supply -PythonExe with the Python executable that has NumPy and SciPy installed'}
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_NOLOGO='1'
$env:DOTNET_PROCESSOR_COUNT='1'
$env:DOTNET_CLI_HOME=$test
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
[Diagnostics.Process]::GetCurrentProcess().PriorityClass='BelowNormal'
$utf8=[Text.UTF8Encoding]::new($false)
& $PythonExe -B -X utf8 "$PSScriptRoot/fixtures.py"
if ($LASTEXITCODE) {throw 'VRM verification failed'}
$common = @('-noconfig','-nostdlib+','-parallel-','-nologo','-langversion:9.0','-warnaserror+','-deterministic')
$timeline = "$PSScriptRoot/TS12Timeline.cs.txt"
# Read references only. Never reuse the output paths from Unity's compiler invocation.
$unityRefs = @(Get-Content $refs.FullName | Where-Object {$_ -match '^-r:'})
if ($unityRefs.Count -eq 0) {throw 'Missing Unity reference list'}
[IO.File]::WriteAllLines("$test/unity.rsp",[string[]]$unityRefs,$utf8)
Push-Location -LiteralPath $project
try {
    & $dotnet $csc @common '-target:library' '-warnaserror-:1701,1702' "-out:$test/Handover.dll" "@$test/unity.rsp" $player $timeline "$PSScriptRoot/TS12Handover.cs.txt"
    if ($LASTEXITCODE) {throw 'Unity compilation failed'}
} finally {Pop-Location}
$runtimeRefs = @(Get-ChildItem -LiteralPath $runtime.FullName -File -Filter '*.dll' | Where-Object {$_.Name -match '^(System\.|mscorlib\.|netstandard\.)' -and $_.Name -notmatch 'Native'} | ForEach-Object {'-r:"'+$_.FullName+'"'})
[IO.File]::WriteAllLines("$test/runtime.rsp",[string[]]$runtimeRefs,$utf8)
& $dotnet $csc @common '-target:exe' "-out:$test/Check.dll" "@$test/runtime.rsp" $timeline "$PSScriptRoot/CheckHandover.cs.txt"
if ($LASTEXITCODE) {throw 'Test compilation failed'}
$cfg=@{runtimeOptions=@{framework=@{name='Microsoft.NETCore.App';version=$runtime.Name}}} | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText("$test/Check.runtimeconfig.json",$cfg,$utf8)
& $dotnet "$test/Check.dll" "$test/4030.bin" "$test/4052.bin"
if ($LASTEXITCODE) {throw 'Tests failed'}
