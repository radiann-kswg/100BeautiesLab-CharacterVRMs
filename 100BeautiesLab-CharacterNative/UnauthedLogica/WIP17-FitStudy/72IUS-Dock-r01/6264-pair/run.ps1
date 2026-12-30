param([ValidateSet('6264','62256')] [string]$Unit='6264',[ValidateSet('make','verify','photo','all','test')] [string]$Mode='all')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$repo=(Resolve-Path "$root/../../../../..").Path
$memo=Join-Path $repo '.cache/72TS-r07-split-1432'
$lock=Join-Path $memo 'gpu-busy'
if((git -C $repo branch --show-current) -ne 'codex-training'){throw 'branch'}
$proc=[Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass='BelowNormal'
$proc.ProcessorAffinity=[IntPtr]64
$env:OPENBLAS_NUM_THREADS=$env:OMP_NUM_THREADS=$env:MKL_NUM_THREADS=$env:NUMEXPR_NUM_THREADS='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$exe='C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
Add-Type -TypeDefinition 'using System.Runtime.InteropServices;
public class IusLoad {
 [DllImport("kernel32.dll")] public static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
 public static long[] Sample(){long i,k,u;if(!GetSystemTimes(out i,out k,out u))throw new System.Exception();return new long[]{i,k+u};}
}'
$mine=$false
try{
 for($i=0;$i -lt 160;$i++){
  if(!(Test-Path -LiteralPath $lock)){
   $a=[IusLoad]::Sample()
   Start-Sleep -Milliseconds 1100
   $b=[IusLoad]::Sample()
   $cpu=[math]::Round(100-100*($b[0]-$a[0])/($b[1]-$a[1]))
   $gpu=(& nvidia-smi --query-gpu=utilization.gpu,memory.free --format=csv,noheader,nounits | Select-Object -First 1).Split(',')
   $other=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='Unity.exe' or Name='ffmpeg.exe'")
   $busy=@($other | Where-Object {$_.Name -eq 'ffmpeg.exe' -or $_.CommandLine -match 'batchmode|--background| -b '})
   $state="$(Get-Date -Format HH:mm:ss) CPU=$cpu GPU=$gpu processes=$($other.Name -join ',') batch=$($busy.Count)"
   if($i%5 -eq 0){$state}
   if($cpu -lt 80 -and [int]$gpu[0] -lt 35 -and [int]$gpu[1] -gt 7200 -and !$busy.Count){
    try{$own=New-Item -ItemType Directory -Path $lock -ErrorAction Stop;$mine=$true;break}
    catch{if(!(Test-Path -LiteralPath $lock)){throw}}
   }
  }elseif($i%10 -eq 0){"$(Get-Date -Format HH:mm:ss) waiting for shared GPU"}
  Start-Sleep -Seconds 6
 }
 if(!$mine){throw 'shared GPU busy'}
 "$Unit $Mode $state"
 $env:NODE_PATH=Join-Path $repo '.cache/72ius-vrm-r01/node_modules'
 & $exe --background --offline-mode --factory-startup --disable-autoexec -t 1 --python-exit-code 1 -P "$root/dock.py" -- $Unit $Mode
 if($LASTEXITCODE){throw "Blender $LASTEXITCODE"}
 if($Mode -in 'verify','all','test'){& node "$root/validate.cjs" $Unit;if($LASTEXITCODE){throw 'validator'}}
}finally{
 if($mine -and (Get-Item -LiteralPath $lock).CreationTimeUtc -eq $own.CreationTimeUtc){[IO.Directory]::Delete($lock,$false)}
}
