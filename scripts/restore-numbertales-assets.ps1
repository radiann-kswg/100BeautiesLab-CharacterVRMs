# Restore missing prefab dependencies and original GUIDs without overwriting local files.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$folder = 'Assets/100BeautiesLab-CharacterVRM/NumberTales'
$source = '2e019f3f54c35ca7b3c26eb6c8d9b1c6b85b4cf3'
$rules = Get-Content -LiteralPath (Join-Path $root "$folder/.gitignore") -Encoding UTF8

$missing = foreach ($rule in $rules) {
    if ($rule -cnotmatch '^/Corefolder-\d+/(?:ModelingDraft/|ModelingFoundation/|Refined/)?[^/]+\.(Avatar|Meshes|Materials)/[^/]+\.asset(?:\.meta)?$') { continue }
    $relative = "$folder$rule"
    $path = Join-Path $root $relative
    if (Test-Path -LiteralPath $path -PathType Leaf) { continue }
    $relative
}
if (!$missing) {
    Write-Output 'NumberTales prefab assets and metadata are already present.'
    return
}

# Git reads UTF-8 paths, including Japanese filenames, even under Windows PowerShell.
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$missing | git -C $root -c core.longpaths=true --literal-pathspecs restore --worktree --overlay --source=$source --pathspec-from-file=-
if ($LASTEXITCODE -ne 0) { throw "Restore failed. Check that this clone contains commit $source." }
foreach ($relative in $missing) {
    if (!(Test-Path -LiteralPath (Join-Path $root $relative) -PathType Leaf)) { throw "Not restored: $relative" }
}
Write-Output "Restored $(@($missing).Count) NumberTales prefab dependency files."
