param([string]$Unit)
Add-Type -AssemblyName System.Drawing
$dir=Join-Path $PSScriptRoot "72IUS$Unit"
$guard=$Unit -eq '8214'
$img=[Drawing.Bitmap]::new(3264,1470)
$g=[Drawing.Graphics]::FromImage($img)
$g.TextRenderingHint='AntiAliasGridFit'
$g.InterpolationMode='HighQualityBicubic'
function New-Ink($hex){[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($hex))}
$ink=New-Ink '#102947'
$accent=New-Ink '#bf2434'
$mid=New-Ink '#566b81'
$paper=New-Ink '#f7f9fb'
$g.FillRectangle($paper,0,0,3264,1470)
function Write-Label($s,$x,$y,$size,$brush,$family='Yu Gothic UI',$weight='Bold'){
    $font=[Drawing.Font]::new($family,$size,[Drawing.FontStyle]$weight,[Drawing.GraphicsUnit]::Pixel)
    $g.DrawString($s,$font,$brush,$x,$y)
    $font.Dispose()
}
$g.FillRectangle($accent,54,53,10,68)
Write-Label "72IUS$Unit" 86 32 75 $ink 'Segoe UI'
Write-Label $(if($guard){'礼装の衛士'}elseif($Unit -eq '6264'){'書庫の番人'}elseif($Unit -eq '62256'){'大書庫の番人'}else{'伝令官'}) 535 47 52 $ink
Write-Label '武装姿　／　造形確認用' 1005 66 33 $mid
Write-Label $(if($guard){'本体  152 cm      装備込み  206 cm'}elseif($Unit -eq '6264'){'全高  140 cm      扉形の盾  2枚'}elseif($Unit -eq '62256'){'全高  144 cm      扉形の盾  4枚'}else{'全高  139 cm      四輪台座'}) 2370 63 36 $ink
$labels='斜め前','正面','横','斜め後ろ'
$names='angle','front','side','rear'
for($i=0;$i -lt 4;$i++){
    $x=56+790*$i
    $src=[Drawing.Image]::FromFile((Join-Path $dir ($names[$i]+'.png')))
    $rect=[Drawing.Rectangle]::new($x,176,782,1070)
    $left=if($Unit -eq "8216" -and $i -eq 0){92}else{47}
    $g.DrawImage($src,$rect,$left,0,994,1360,[Drawing.GraphicsUnit]::Pixel)
    $src.Dispose()
    Write-Label ('0'+($i+1)) $x 1267 31 $accent 'Segoe UI'
    Write-Label $labels[$i] ($x+71) 1262 34 $ink
}
$g.FillRectangle($ink,56,1345,3152,2)
Write-Label 'SYMPHONY.X     /     72IUS AUTOMATONS' 51 1372 30 $ink 'Segoe UI'
Write-Label '構え　 F001     •     同一倍率の平行投影' 2470 1371 28 $mid
$img.Save((Join-Path $dir "72IUS$Unit-sheet.png"),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$img.Dispose()

