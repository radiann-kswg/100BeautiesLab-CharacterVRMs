[CmdletBinding()]
param(
    [ValidateSet('All','8214','8216','6264','62256')][string]$Unit='All',
    [switch]$CheckOnly,
    [ValidateRange(1,120)][int]$TimeoutMinutes=30
)
# Run from a dedicated Windows PowerShell process. CheckOnly never starts Unity or stages files.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..'))
$project=Join-Path $root '.cache\pr8-core35\Project'
$exe='C:\Program Files\Unity\Hub\Editor\6000.7.0f1\Editor\Unity.exe'
$ff=Join-Path $root '.cache\72ius-vrm-r01\ffmpeg.exe'
$stage=Join-Path $project 'Assets\IUS72Check'
$units=@('8214','8216','6264','62256')
if($Unit -eq 'All'){$Unit='All'}else{$units=@($Unit)}
$utf8=[Text.UTF8Encoding]::new($false)

function Assert-LocalDirectory([string]$Path) {
    $entry=Get-Item -LiteralPath $Path -Force
    if(!$entry.PSIsContainer -or ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "Unsafe directory $Path"}
}
function Wait-FreeGpu {
    do {
        $busy=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' OR Name='Unity.exe' OR Name='ffmpeg.exe'" |
            Where-Object {$_.Name -ne 'Unity.exe' -or !$_.CommandLine -or $_.CommandLine -match 'batchmode|pr8-core35[\\/]Project'})
        $gpu=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits | Select-Object -First 1) -split ','
        $cpu=(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average
        if($gpu.Count -ne 2 -or $null -eq $cpu){throw 'Cannot check CPU/GPU load'}
        if(!$busy.Count -and $cpu -lt 83 -and [int]$gpu[0] -lt 35 -and [int]$gpu[1] -gt 4096){return}
        Write-Host "Waiting. CPU=$cpu GPU=$gpu busy=$($busy.Count)"
        Start-Sleep -Seconds 10
    }while($true)
}
function Set-LowLoad([Diagnostics.Process]$Child) {
    $Child.ProcessorAffinity=[IntPtr]$mask
    $Child.PriorityClass='BelowNormal'
}
function Invoke-Audit([switch]$StageFiles) {
    $params=@('--single-threaded',"$PSScriptRoot\inputs.cjs",$Unit)
    if($StageFiles){$params+='--stage'}
    & node.exe @params
    if($LASTEXITCODE){throw 'Input verification failed'}
}
function Test-Run {
    $report=Get-Content -LiteralPath "$out\results.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    if(!$report.passed -or $report.errors.Count -or $report.results.Count -ne 2*$units.Count){throw "See $out\results.json"}
    $rows=@(Import-Csv -LiteralPath "$out\frames.csv" -Encoding UTF8)
    $total=0
    foreach($id in $units){
        foreach($form in 'Normal','Armored'){
            $model="72IUS$id-$form"
            $expected=if($form -eq 'Armored'){@{tray=205;cycle=96}}elseif($id.StartsWith('6')){@{CoreDeploy=205;Steering=205}}else{@{CoreDeploy=205}}
            $r=@($report.results | Where-Object {$_.model -eq $model})
            if($r.Count -ne 1 -or !$r[0].passed -or !$r[0].loaded -or !$r[0].imported){throw $model}
            foreach($name in $expected.Keys){
                $samples=@($rows | Where-Object {$_.model -eq $model -and $_.clip -ceq $name})
                if($samples.Count -ne $expected[$name]){throw "$model $name count"}
                for($i=0;$i -lt $samples.Count;$i++){
                    if([int]$samples[$i].key -ne ($i+1) -or $samples[$i].errors){throw "$model $name key $i"}
                }
                $total+=$samples.Count
            }
        }
    }
    if($rows.Count -ne $total){throw 'CSV sample count'}
    Write-Host "Verified $total Play Mode ticks"
}
function Draw-Cell([Drawing.Graphics]$Graphics,[string]$File,[int]$X,[int]$Y,[int]$Size,[string]$Label) {
    $image=[Drawing.Image]::FromFile($File)
    try {
        $Graphics.DrawImage($image,$X,$Y,$Size,$Size)
        $Graphics.DrawString($Label,$font,$ink,[single]($X+$Size/2),[single]($Y+$Size+1),$format)
    } finally {$image.Dispose()}
}
function Write-Media {
    Add-Type -AssemblyName System.Drawing
    $bg=[Drawing.Color]::FromArgb(224,226,229)
    $ink=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(21,53,91))
    $format=[Drawing.StringFormat]::new()
    $format.Alignment=[Drawing.StringAlignment]::Center
    $font=[Drawing.Font]::new('Segoe UI',22,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $names=@('core','normal','mid','armed','rear','guard','opening','out')
    $sheet=[Drawing.Bitmap]::new([int](480*$units.Count),8*524)
    $g=[Drawing.Graphics]::FromImage($sheet)
    try {
        $g.Clear($bg)
        $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        for($j=0;$j -lt $names.Count;$j++){
            for($i=0;$i -lt $units.Count;$i++){
                $id=$units[$i];$name=$names[$j]
                Draw-Cell $g "$out\$id-$name.png" (480*$i) (524*$j) 480 "$id   /   $($name.ToUpperInvariant())"
            }
        }
        $sheet.Save("$out\sheet.png",[Drawing.Imaging.ImageFormat]::Png)
    } finally {$g.Dispose();$sheet.Dispose();$font.Dispose()}
    $side=if($units.Count -eq 1){320}else{400}
    $width=$side*$units.Count;$height=2*($side+32)
    $font=[Drawing.Font]::new('Segoe UI',18,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $canvas=[Drawing.Bitmap]::new($width,$height,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g=[Drawing.Graphics]::FromImage($canvas)
    $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $movie="$out\cycle.mp4"
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$ff
    $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true
    $info.Arguments='-hide_banner -loglevel error -threads 2 -filter_threads 1 -f image2pipe -framerate 24 -c:v bmp -i pipe:0 -frames:v 476 -an -c:v h264_nvenc -preset p5 -rc vbr -cq 15 -b:v 0 -pix_fmt yuv420p -movflags +faststart -n "'+$movie+'"'
    $encoder=[Diagnostics.Process]::Start($info)
    try {
        Set-LowLoad $encoder
        for($f=1;$f -le 476;$f++){
            $g.Clear($bg)
            for($i=0;$i -lt $units.Count;$i++){
                $id=$units[$i]
                $role='motion'
                if($f -lt 88){$k=$f}
                elseif($f -gt 184){$k=$f-66}
                elseif($id.StartsWith('6')){$role='steer-motion';$k=$f-87}
                else{$k=88}
                $guard=[Math]::Min(96,[Math]::Max(1,($f-87)))
                if($f -gt 271){
                    Draw-Cell $g (Join-Path $work ('{0}-tray-{1:000}.png' -f $id,($f-271))) ($side*$i) 0 $side "$id   /   TRAY"
                    Draw-Cell $g (Join-Path $out "$id-out.png") ($side*$i) ($side+32) $side "$id   /   OUT"
                    continue
                }
                Draw-Cell $g (Join-Path $work ('{0}-{1}-{2:000}.png' -f $id,$role,$k)) ($side*$i) 0 $side $id
                Draw-Cell $g (Join-Path $work ('{0}-cycle-{1:000}.png' -f $id,$guard)) ($side*$i) ($side+32) $side $id
            }
            $stream=[IO.MemoryStream]::new()
            try {
                $canvas.Save($stream,[Drawing.Imaging.ImageFormat]::Bmp)
                $stream.Position=0
                $stream.CopyTo($encoder.StandardInput.BaseStream)
            } finally {$stream.Dispose()}
        }
    } finally {
        $g.Dispose();$canvas.Dispose();$font.Dispose();$format.Dispose();$ink.Dispose()
        $encoder.StandardInput.Close()
        $encoder.WaitForExit()
    }
    if($encoder.ExitCode -ne 0){throw 'NVENC failed'}
    $progress=& $ff -nostdin -hide_banner -loglevel error -xerror -threads 2 -filter_threads 1 -i $movie -map 0:v:0 -fps_mode passthrough -progress pipe:1 -f null -
    if($LASTEXITCODE -or $progress -notcontains 'frame=476' -or $progress -notcontains 'progress=end'){throw 'Video frame count/decode failed'}
}

if((git -C $root branch --show-current) -ne 'codex-training'){throw 'Expected codex-training'}
foreach($sub in '.cache','.cache\pr8-core35','.cache\pr8-core35\Project','.cache\pr8-core35\Project\Assets'){
    Assert-LocalDirectory (Join-Path $root $sub)
}
if(!(Select-String -LiteralPath "$project\ProjectSettings\ProjectVersion.txt" -Pattern '^m_EditorVersion: 6000\.7\.0f1$')){throw 'Unity version'}
$self=[Diagnostics.Process]::GetCurrentProcess()
$oldAffinity=$self.ProcessorAffinity;$oldPriority=$self.PriorityClass
$mask=0L;$available=$oldAffinity.ToInt64();$n=0
for($i=0;$i -lt 63 -and $n -lt 2;$i++){
    $bit=1L -shl $i
    if($available -band $bit){$mask=$mask -bor $bit;$n++}
}
if(!$mask){throw 'No usable logical CPU'}
$editor=$null;$mutex=$null;$own=$false;$created=$false
$oldWork=$env:IUS72_WORK;$oldOutput=$env:IUS72_OUTPUT
try {
    Set-LowLoad $self
    if($CheckOnly){Invoke-Audit;return}
    if(!(Test-Path -LiteralPath $exe) -or !(Test-Path -LiteralPath $ff)){throw 'Missing Unity or ffmpeg'}
    $mutex=[Threading.Mutex]::new($false,'Local\IUS72Check_pr8_core35')
    try {$own=$mutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$own=$true}
    if(!$own){throw 'Another 72IUS check is running'}
    Wait-FreeGpu
    $lock=Join-Path $project 'Temp\UnityLockfile'
    if(Test-Path -LiteralPath $lock){$handle=[IO.File]::Open($lock,'Open','Read','None');$handle.Dispose()}
    $run=(Get-Date -Format 'yyyyMMdd-HHmmss-fff')+"-$Unit"
    $out=Join-Path $PSScriptRoot "Runs\$run"
    $work=Join-Path $stage "$run~"
    if(!(Test-Path -LiteralPath $stage)){[void](New-Item -ItemType Directory -Path $stage)}
    Assert-LocalDirectory $stage
    [void](New-Item -ItemType Directory -Path $work)
    [void](New-Item -ItemType Directory -Path $out)
    $created=$true
    $env:IUS72_WORK=$work;$env:IUS72_OUTPUT=$out
    Write-Host "72IUS $out"
    Invoke-Audit -StageFiles
    Copy-Item -LiteralPath "$work\inputs.json" -Destination "$out\inputs.json"
    $log="$out\play.log"
    Wait-FreeGpu
    if(Test-Path -LiteralPath $lock){$handle=[IO.File]::Open($lock,'Open','Read','None');$handle.Dispose()}
    $argsUnity=@('-batchmode','-force-d3d11','-job-worker-count','1','-projectPath',('"'+$project+'"'),
                 '-executeMethod','IUS72DockR02.Begin','-logFile',('"'+$log+'"'))
    $editor=Start-Process -FilePath $exe -ArgumentList $argsUnity -WorkingDirectory $project -WindowStyle Hidden -PassThru
    Set-LowLoad $editor
    Write-Host "72IUS PID $($editor.Id)"
    if(!$editor.WaitForExit([int]($TimeoutMinutes*60000))){throw "Unity timeout. See $log"}
    if($editor.ExitCode -ne 0 -or !(Test-Path -LiteralPath $log)){throw "Unity failed. See $log"}
    $errorsInLog=Select-String -LiteralPath $log -Pattern 'error CS\d+|Shader error|Exception:|^Error while importing|^Error importing|^Failed to import|^Aborting batchmode|^Compilation failed|^Scripts have compiler errors|^Asset import failed|^Error:'
    $errorsInLog=@($errorsInLog | Where-Object {$_.Line -notmatch "^\[RelayService\] Bus validation failed: TaskCanceledException"})
    if($errorsInLog){$errorsInLog | Select-Object -First 8;throw "Unity log errors. See $log"}
    Test-Run
    Wait-FreeGpu
    Write-Media
    [IO.File]::WriteAllText("$out\COMPLETE","$Unit 24fps 476 frames H264 NVENC",$utf8)
    Write-Host "COMPLETE $Unit $out"
} catch {
    if($created){
        [IO.File]::WriteAllText("$out\FAILED.txt",$_.ToString(),$utf8)
        if(!(Test-Path -LiteralPath "$out\results.json")){
            $failure=@{passed=$false;errors=@($_.ToString());results=@()} | ConvertTo-Json
            [IO.File]::WriteAllText("$out\results.json",$failure,$utf8)
        }
    }
    throw
} finally {
    if($editor){
        if(!$editor.HasExited){$editor.Kill();$editor.WaitForExit()}
        $editor.Dispose()
    }
    if($own){$mutex.ReleaseMutex()}
    if($mutex){$mutex.Dispose()}
    $env:IUS72_WORK=$oldWork;$env:IUS72_OUTPUT=$oldOutput
    $self.ProcessorAffinity=$oldAffinity;$self.PriorityClass=$oldPriority
}
