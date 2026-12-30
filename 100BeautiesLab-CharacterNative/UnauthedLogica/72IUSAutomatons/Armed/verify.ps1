$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
foreach($unit in '72IUS8214','72IUS8216','72IUS6264','72IUS62256'){
    $d=Join-Path $PSScriptRoot $unit
    $q=Get-Content -Raw -Encoding utf8 "$d/inspection.json" | ConvertFrom-Json
    $v=Get-Content -Raw -Encoding utf8 "$d/media.json" | ConvertFrom-Json
    $h=if($unit -eq '72IUS8214'){2060}else{1390}
    $body=if($unit -eq '72IUS8214'){1520}else{1390}
    if($unit -eq '72IUS6264'){$body=$h=1400}
    if($unit -eq '72IUS62256'){$body=$h=1440}
    if($unit.StartsWith('72IUS6')){
        $gap=Get-Content -Raw -Encoding utf8 "$d/clearance.json" | ConvertFrom-Json
        if($q.blend -ne $gap.blend -or $gap.frames_1_to_96.Count -ne 96 -or $gap.tabard_skirt_mm -le 0 -or $gap.door_min_mm.arms -le 0 -or $gap.door_min_mm.skirt -le 0){throw "Clearance report $unit"}
        if($v.encoder -ne 'h264_nvenc' -or $v.size[0] -ne 768 -or $v.size[1] -ne 960){throw "Video format $unit"}
        if($q.fixed.psobject.Properties.Name | Where-Object {$_ -match 'Carriage • Skirt / Tabard|Door\..+ / (Elbow|Shoulder|Wrist|Carriage)|Elbow\..+ / Tabard'}){throw "Clearance $unit"}
    }
    if((Get-FileHash "$d/$unit.blend").Hash -ne $q.blend -or (Get-FileHash "$PSScriptRoot/../Normal/$unit/$unit.blend").Hash -ne $q.normal.source_sha256 -or (Get-FileHash "$d/guard.mp4").Hash -ne $v.sha256){throw "Hash mismatch $unit"}
    if($q.frames.Count -ne 96 -or $v.frames -ne 96 -or $v.fps -ne 24 -or $q.return_error -gt .001 -or $q.orthogonality_error -gt .00001){throw "Animation error $unit"}
    for($i=0;$i -lt 96;$i++){
        $f=$q.frames[$i]
        if($f.frame -ne ($i+1) -or $f.pairs -ne 0 -or [Math]::Abs($f.floor) -gt .001 -or [Math]::Abs($f.height-$h) -gt .001){throw "Pose error $unit F$($f.frame) $($f.floor)"}
    }
    if($q.triangles -gt 250000 -or $q.plain.percent -lt 60 -or $q.plain.percent -gt 70 -or [Math]::Abs($q.body_top-$body) -gt .001 -or @($q.issues.psobject.Properties).Count){throw "Geometry error $unit"}
    if($q.nearest[1] -lt 176 -or $q.normal.diameter -gt 350 -or ($q.normal.surface_hits.psobject.Properties.Name | Where-Object {$_ -notmatch 'Seat$'})){throw "Core fit error $unit"}
    foreach($file in "$unit-sheet.png",'core-fit.png','protect.png'){
        $image=[Drawing.Image]::FromFile((Join-Path $d $file))
        try { if($image.Width -lt 1000 -or $image.Height -lt 1000){ throw "Image size $file" } }
        finally { $image.Dispose() }
    }
    Write-Output "$unit PASS $($q.meshes) meshes, $($q.triangles) triangles, $($q.plain.percent)%, $(@($q.fixed.psobject.Properties).Count) fixed pairs, 96 frames, $h mm, hashes OK"
}
