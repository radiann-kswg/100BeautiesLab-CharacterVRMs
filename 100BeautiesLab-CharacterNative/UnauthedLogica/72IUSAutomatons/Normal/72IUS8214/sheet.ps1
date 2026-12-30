$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$canvas = New-Object System.Drawing.Bitmap 2400,2616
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
$g.DrawString('72IUS8214',$title,$white,48,18)
$g.DrawString('通常姿とコアモード    /    造形確認用',$body,$white,405,34)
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
Add-ViewRow 'core' '01    コアモード     /     F001' 116 600 @('angle','front','rear','top')
Add-ViewRow 'mid' '02    展開途中     /     F044' 798 800 @('angle','front','rear')
Add-ViewRow 'open' '03    通常姿     /     F088' 1680 800 @('angle','front','rear')
$g.DrawString('通常姿の全高 610 mm　　コアの設計径 350 mm　　各段で表示倍率を調整',$body,$navy,42,2563)
$canvas.Save((Join-Path $PSScriptRoot '72IUS8214-sheet.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$canvas.Dispose()


# Optional contact sheet of the frames decoded from transform.mp4.
$frames = 1,27,57,88,154,205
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
