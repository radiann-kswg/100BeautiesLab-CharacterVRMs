$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$cache=Join-Path $PSScriptRoot '.runtime/turn'
$rows=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inspection.json') -Encoding UTF8 -Raw | ConvertFrom-Json).steering.frames
function New-PanelBrush([string]$color) {return [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))}
function New-PanelFont([int]$size) {return [Drawing.Font]::new('Yu Gothic UI',$size,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)}
$navy=New-PanelBrush '#10233F'
$sky=New-PanelBrush '#80D4FF'
$white=New-PanelBrush '#F5FAFF'
$gray=New-PanelBrush '#ABBFD3'
$red=New-PanelBrush '#FF7979'
$grid=[Drawing.Pen]::new([Drawing.Color]::FromArgb(67,92,120),2)
$line=[Drawing.Pen]::new($sky,2)
$line.DashStyle='Dash'
$heading=New-PanelFont 32
$small=New-PanelFont 20
$large=New-PanelFont 39
foreach($row in $rows) {
    if ($row.source -ne $row.frame) {continue}
    $canvas=[Drawing.Bitmap]::new(1280,720)
    $g=[Drawing.Graphics]::FromImage($canvas)
    $g.SmoothingMode='AntiAlias'
    $g.TextRenderingHint='AntiAliasGridFit'
    $g.Clear($navy.Color)
    $img=[Drawing.Image]::FromFile((Join-Path $cache ('bottom-{0:d4}.png' -f $row.source)))
    $g.DrawImage($img,0,0,720,720)
    $img.Dispose()
    $g.DrawString('72IUS6264   /   72IUS62256',$small,$sky,760,26)
    $g.DrawString('四輪操舵　底面から見た動き',$heading,$white,758,60)
    $g.DrawLine($grid,764,122,1234,122)
    $g.DrawString('前方  ↑',$small,$gray,966,140)
    $cx=1000; $cy=352; $scale=1.26
    $tx=(134/[math]::Sqrt(2)-16)*$scale; $ty=(134/[math]::Sqrt(2))*$scale
    $g.DrawRectangle($grid,[single]($cx-$tx),[single]($cy-$ty),[single](2*$tx),[single](2*$ty))
    $g.DrawLine($grid,780,$cy,1220,$cy)
    $g.SetClip([Drawing.Rectangle]::new(764,180,470,340))
    $values=@()
    foreach($i in 0..3) {
        $j=if ($i -in 0,3) {1} else {-1}
        $k=if ($i -lt 2) {1} else {-1}
        $x=$cx+$j*$tx; $y=$cy+$k*$ty
        $angle=$row.wheel_deg[$i]
        $values+=[math]::Abs($angle)
        $g.TranslateTransform([single]$x,[single]$y)
        $g.RotateTransform([single]$angle)
        $d=if ($null -eq $row.centre_x) {-180*$j} else {[math]::Sign($row.centre_x)*[math]::Min(410.0,[math]::Sqrt([math]::Pow($row.centre_x*$scale-$j*$tx,2)+$ty*$ty))}
        $g.DrawLine($line,0,0,[single]$d,0)
        $g.FillRectangle($white,[int](20*$j-10),-32,20,64)
        $g.FillRectangle($sky,[int](20*$j-3),-28,6,56)
        $g.FillEllipse($red,-5,-5,10,10)
        $g.ResetTransform()
    }
    $g.ResetClip()
    if ($null -ne $row.centre_x -and [math]::Abs($row.centre_x*$scale) -lt 224) {
        $g.FillEllipse($sky,[single]($cx+$row.centre_x*$scale-7),[single]($cy-7),14,14)
    }
    $g.DrawString('●  操舵軸',$small,$red,842,521)
    $g.DrawString('┄  車軸の延長線',$small,$sky,1012,521)
    $g.DrawLine($grid,764,571,1234,571)
    $g.DrawString('内輪',$small,$gray,820,590)
    $g.DrawString('外輪',$small,$gray,1062,590)
    $g.DrawString(('{0:F2}°' -f ($values | Measure-Object -Maximum).Maximum),$large,$white,818,618)
    $g.DrawString(('{0:F2}°' -f ($values | Measure-Object -Minimum).Minimum),$large,$white,1060,618)
    $canvas.Save((Join-Path $cache ('view-{0:d4}.png' -f $row.source)),[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $canvas.Dispose()
}