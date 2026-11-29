# Capture the isolated FNV profile with RenderDoc. Supply -Ryujinx or set FNV_RYUJINX.
# Existing logs are kept. A temporary TOML is restored only if no one changed it during the run.
param(
    [string]$Ryujinx = $env:FNV_RYUJINX,
    [string]$Profile,
    [string]$Nro,
    [string]$TriggerScript = (Join-Path $PSScriptRoot 'rdc_trigger.py'),
    [string]$RenderDocDir = $env:RENDERDOC_DIR,
    [string]$Toml,
    [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Name = 'rdc',
    [string]$Times = '330',
    [int]$Seconds = 420,
    [double]$MinCommitGB = 8,
    [switch]$Visible
)
$ErrorActionPreference = 'Stop'
if (Get-Process Ryujinx,ninja,msbuild,renut,qrenderdoc -ErrorAction SilentlyContinue) {
    throw 'Another emulator, build or RenderDoc session is active.'
}
if ((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory -lt ($MinCommitGB * 1GB / 1KB)) {
    throw 'Insufficient free system commit for the capture.'
}
if (!$RenderDocDir) {
    $RenderDocDir = Join-Path $env:ProgramFiles 'RenderDoc'
}
$root = Split-Path -Parent $PSScriptRoot
if (!$Profile) {
    $Profile = Join-Path $root 'out/ryujinx-ultimate'
}
if (!$Nro) {
    $Nro = Join-Path $Profile 'sdcard/switch/fnv-nx/renut.nro'
}
if (!$Ryujinx) {
    throw 'Set FNV_RYUJINX or pass -Ryujinx with the path to Ryujinx.exe.'
}
$windowStyle = if ($Visible) { 'Normal' } else { 'Hidden' }
$rdcDir = (Resolve-Path -LiteralPath $RenderDocDir).Path
$qrenderdoc = (Resolve-Path -LiteralPath (Join-Path $rdcDir 'qrenderdoc.exe')).Path
$ryu = (Resolve-Path -LiteralPath $Ryujinx).Path
$data = (Resolve-Path -LiteralPath $Profile).Path
$nroPath = (Resolve-Path -LiteralPath $Nro).Path
$trigger = (Resolve-Path -LiteralPath $TriggerScript).Path

$folder = Join-Path $root "out/emu_runs/$Name"
$run = (New-Item -ItemType Directory -Path $folder).FullName
$settings = Join-Path (Split-Path -Parent $nroPath) "$([IO.Path]::GetFileNameWithoutExtension($nroPath)).toml"
$staged = Join-Path $run 'renut.test.toml'
$previous = Join-Path $run 'renut.previous.toml'
$logFolder = Join-Path (Split-Path -Parent $nroPath) 'logs'
$started = Get-Date

try {
    if ($Toml) {
        Copy-Item -LiteralPath $settings -Destination $previous
        Copy-Item -LiteralPath $Toml -Destination $staged
        Copy-Item -LiteralPath $staged -Destination $settings -Force
    }
    $env:VK_LAYER_PATH = $rdcDir
    $env:VK_INSTANCE_LAYERS = 'VK_LAYER_RENDERDOC_Capture'
    $env:ENABLE_VULKAN_RENDERDOC_CAPTURE = '1'
    $emu = Start-Process -FilePath $ryu -WorkingDirectory (Split-Path -Parent $ryu) -WindowStyle $windowStyle -PassThru `
        -ArgumentList @('-r', ('"' + $data + '"'), ('"' + $nroPath + '"')) `
        -RedirectStandardOutput (Join-Path $run 'stdout.log') -RedirectStandardError (Join-Path $run 'stderr.log')
    Remove-Item Env:VK_LAYER_PATH,Env:VK_INSTANCE_LAYERS,Env:ENABLE_VULKAN_RENDERDOC_CAPTURE
    $env:RDC_OUT = $run
    $env:RDC_TIMES = $Times
    $viewer = Start-Process -FilePath $qrenderdoc -WindowStyle Hidden -ArgumentList @('--python', ('"' + $trigger + '"')) -PassThru
    Write-Output "Ryujinx PID $($emu.Id), RenderDoc PID $($viewer.Id). Captures in $run."
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline -and !$emu.HasExited -and !$viewer.HasExited) {
        if (Get-Process ninja,msbuild -ErrorAction SilentlyContinue) {
            throw 'Another build began during capture.'
        }
        Start-Sleep -Seconds 3
    }
} finally {
    if ($emu -and !$emu.HasExited) {
        $null = $emu.CloseMainWindow()
        if (!$emu.WaitForExit(5000)) {
            Stop-Process -Id $emu.Id
            $emu.WaitForExit()
        }
    }
    if ($viewer -and !$viewer.HasExited) {
        Stop-Process -Id $viewer.Id
    }
    if ((Test-Path -LiteralPath $previous) -and
        (Get-FileHash -LiteralPath $settings).Hash -eq (Get-FileHash -LiteralPath $staged).Hash) {
        Copy-Item -LiteralPath $previous -Destination $settings -Force
    }
    Get-ChildItem -LiteralPath $logFolder -File -ErrorAction SilentlyContinue |
        Where-Object { $_.LastWriteTime -ge $started } |
        Copy-Item -Destination $run
}
Get-Content -LiteralPath (Join-Path $run 'trigger.txt') -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $run -Filter '*.rdc' | Select-Object Name,Length
