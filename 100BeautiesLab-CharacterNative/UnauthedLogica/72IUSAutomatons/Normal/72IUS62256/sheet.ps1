$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$canvas = New-Object System.Drawing.Bitmap 2400,3498
$g = [Drawing.Graphics]::FromImage($canvas)
$g.InterpolationMode = 'HighQualityBicubic'
$g.TextRenderingHint = 'AntiAliasGridFit'
function New-Ink([string]$hex) {
    return [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($hex))
}
$navy = New-Ink '#10284B'
$gray = New-Ink '#546579'
$white = New-Ink '#F9FBFF'
$red = New-Ink '#BF2431'
$title = [Drawing.Font]::new('Segoe UI',54,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
$body = [Drawing.Font]::new('Yu Gothic UI',34,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
$small = [Drawing.Font]::new('Segoe UI',28,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
$g.Clear($white.Color)
$g.FillRectangle($navy,0,0,2400,116)
$g.FillRectangle($red,0,0,16,116)
$g.DrawString('72IUS62256',$title,$white,48,18)
$g.DrawString('通常姿とコアモード    /    造形確認用',$body,$white,450,34)
$g.DrawString('2026.12.30     /     24 FPS',$small,$white,2020,41)
function Add-ViewRow([string]$prefix,[string]$heading,[int]$y,[int]$side,[string[]]$angles) {
    $g.FillRectangle($red,40,($y+26),10,32)
    $g.DrawString($heading,$body,$navy,72,15+$y)
    $caption = if ($side -eq 600) { '斜め前      /      正面      /      斜め後ろ      /      真上' } else { '斜め前      /      正面      /      斜め後ろ' }
    $g.DrawString($caption,$body,$gray,2350-$g.MeasureString($caption,$body).Width,15+$y)
    $i=0
    foreach($angle in $angles) {
        $img=[Drawing.Image]::FromFile((Join-Path $PSScriptRoot "$prefix-$angle.png"))
        $g.DrawImage($img,[int]($side*$i),[int]($y+82),$side,$side)
        $img.Dispose()
        $i++
    }
}
Add-ViewRow 'core' '01    コアモード     /     F001     /     二つ並びの窓' 116 600 @('angle','front','rear','top')
Add-ViewRow 'mid' '02    展開途中     /     F044' 798 800 @('angle','front','rear')
Add-ViewRow 'open' '03    通常姿     /     F088' 1680 800 @('angle','front','rear')
$g.FillRectangle($red,40,2588,10,32)
$g.DrawString('04    四輪操舵     /     6264・62256 共通の足回り（6264 底面）',$body,$navy,72,2577)
$caption='直進  F088      /      右  F110      /      左  F158'
$g.DrawString($caption,$body,$gray,2350-$g.MeasureString($caption,$body).Width,2577)
$i=0
foreach($f in 88,110,158) {
    $img=[Drawing.Image]::FromFile((Join-Path $PSScriptRoot ('../72IUS6264/.runtime/turn/bottom-{0:d4}.png' -f $f)))
    $g.DrawImage($img,[int](800*$i),2644,800,800)
    $img.Dispose()
    $i++
}
$g.DrawString('全高 590 mm　　コアの設計径 350 mm　　内輪 90.00° ／ 外輪 31.03°　　F182 で直進に復帰　　各段で表示倍率を調整',$body,$navy,42,3447)
$canvas.Save((Join-Path $PSScriptRoot '72IUS62256-sheet.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$canvas.Dispose()


# Optional contact sheet of the frames decoded from transform.mp4.
$frames = 1,27,57,110,158,271
if (@($frames | Where-Object { -not (Test-Path -LiteralPath (Join-Path $PSScriptRoot "readback$_.png")) }).Count -eq 0) {
    $canvas = [Drawing.Bitmap]::new(1080,720)
    $g = [Drawing.Graphics]::FromImage($canvas)
    $g.InterpolationMode = 'HighQualityBicubic'
    $i = 0
    foreach ($f in $frames) {
        $im = [Drawing.Image]::FromFile((Join-Path $PSScriptRoot "readback$f.png"))
        $g.DrawImage($im,([int]($i%3)*360),([int][math]::Floor($i/3)*360),360,360)
        $im.Dispose()
        $i++
    }
    $canvas.Save((Join-Path $PSScriptRoot 'movie-frames.png'),[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $canvas.Dispose()
}


# Compare the six actual decoded frames to the stills used by the movie.
if (Test-Path -LiteralPath (Join-Path $PSScriptRoot '.runtime/sequence/pose-0001.png')) {
    $result = foreach ($f in $frames) {
        $pose = [int](Get-Content -Raw -Encoding UTF8 inspection.json | ConvertFrom-Json).source_frames[$f-1]
        $src = Join-Path $PSScriptRoot ('.runtime/sequence/pose-{0:d4}.png' -f $pose)
        $dst = Join-Path $PSScriptRoot "readback$f.png"
        $ref = [Drawing.Bitmap]::new($src)
        $got = [Drawing.Bitmap]::new($dst)
        try {
            if ($got.Width -ne 800 -or $got.Height -ne 800) { throw 'Incorrect decoded size' }
            $err = 0.0
            $samples = 0
            for ($y=5; $y -lt 800; $y+=10) {
                for ($x=5; $x -lt 800; $x+=10) {
                    $p = $ref.GetPixel($x,$y)
                    $q = $got.GetPixel($x,$y)
                    $err += [math]::Abs([int]$p.R-$q.R)+[math]::Abs([int]$p.G-$q.G)+[math]::Abs([int]$p.B-$q.B)
                    $samples++
                }
            }
            [pscustomobject]@{ frame=$f; reference_pose=$pose; samples=$samples; mean_absolute_error_8bit=$err/(3*$samples) }
        } finally { $ref.Dispose(); $got.Dispose() }
    }
    $result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'readback.json') -Encoding UTF8
    if (($result | Measure-Object -Property mean_absolute_error_8bit -Maximum).Maximum -gt 5) { throw 'Check video frame alignment and color' }
}