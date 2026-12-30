# Read the six decoded frames and compare against the exact diagram and bottom view.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$cache=Join-Path $PSScriptRoot '.runtime/turn'
$path=Join-Path $PSScriptRoot '../steering.json'
$meta=Get-Content -LiteralPath $path -Encoding UTF8 -Raw | ConvertFrom-Json
$results=foreach ($f in 1,13,23,49,71,97) {
    $pose=[int]$meta.motion.frames[$f-1].source
    $ref=[Drawing.Bitmap]::new((Join-Path $cache ('view-{0:d4}.png' -f $pose)))
    $got=[Drawing.Bitmap]::new((Join-Path $cache ('decoded-{0:d3}.png' -f $f)))
    try {
        if ($got.Width -ne 1280 -or $got.Height -ne 720) {throw 'Unexpected frame size'}
        $errors=0.0
        $count=0
        for($x=4; $x -lt 1280; $x+=8) {
            for($y=4; $y -lt 720; $y+=8) {
                $p=$ref.GetPixel($x,$y)
                $q=$got.GetPixel($x,$y)
                $errors+=[math]::Abs([int]$p.R-$q.R)+[math]::Abs([int]$p.G-$q.G)+[math]::Abs([int]$p.B-$q.B)
                $count++
            }
        }
        [pscustomobject]@{frame=$f;source=$pose;samples=$count;mean_absolute_error_8bit=$errors/(3*$count)}
    } finally { $ref.Dispose(); $got.Dispose() }
}
if (($results | Measure-Object mean_absolute_error_8bit -Maximum).Maximum -gt 5) {throw 'Check steering video alignment or color'}
$meta | Add-Member -NotePropertyName readback -NotePropertyValue $results -Force
[IO.File]::WriteAllText($path,($meta | ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))