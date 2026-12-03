# Run a Fallout NRO with an isolated emulator profile. Stops only the process it started.
param([int]$Seconds = 240, [string]$Name = "emu", [string]$Toml = "", [double]$MinCommitGB = 12, [string]$Build = "switch",
      [string]$Ryujinx = $env:FNV_RYUJINX, [string]$Profile)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (!$Ryujinx) { throw "Pass -Ryujinx or set FNV_RYUJINX to the emulator executable." }
$ryu = (Resolve-Path -LiteralPath $Ryujinx).Path
if (!$Profile) { $Profile = Join-Path $root "out\ryujinx-ultimate" }
$data = (Resolve-Path -LiteralPath $Profile).Path
$cache = Join-Path $root "app\out\$Build\CMakeCache.txt"
$training = Select-String -LiteralPath $cache -Pattern '^BANJO_PGO:STRING=generate$' -Quiet
$nroName = if ($training) { "fnv_pgo.nro" } else { "fnv.nro" }
# Ryujinx starts an NRO without argv: the app then takes REX_SWITCH_FALLBACK_EXE (app/CMakeLists.txt) as its own path.
$sd = Join-Path $data "sdcard\switch\fnv-nx"
$nro = Join-Path $sd $nroName
$out = Join-Path $root "out\emu_runs\$Name"
if (Get-Process -Name Ryujinx -ErrorAction SilentlyContinue) { Write-Output "a Ryujinx is running (another port's?): not starting"; exit 2 }
$os = Get-CimInstance Win32_OperatingSystem
$freeCommit = ($os.TotalVirtualMemorySize - ($os.TotalVirtualMemorySize - $os.FreeVirtualMemory)) / 1MB
if ($freeCommit -lt $MinCommitGB) { Write-Output ("free commit memory {0:N1} GB < {1} GB: not starting" -f $freeCommit, $MinCommitGB); exit 3 }
$built = Join-Path $root "app\out\$Build\$nroName"
if (-not (Test-Path $built)) { Write-Output "no NRO at $built"; exit 4 }
Copy-Item $built $nro -Force
if ($Toml) { Copy-Item $Toml (Join-Path $sd "fnv.toml") -Force }
# renut-ultimate (2026-11-11, port 78; sasrt-nx's idea 27): an NRO without the copies' guard forms (the everyday and
# release builds) calls every native copy directly whatever the toml's guard keys say: say so before the run.
# renut-ultimate (2026-11-11, port 81; sasrt-nx's machine copies in place): an NRO with the copies in place (the
# everyday and release builds) reads no copy's key and runs no guard, no counting form and no A/B target 70.
$inPlace = (Test-Path $cache) -and (Select-String -Path $cache -Pattern '^SASRT_HOT_IN_PLACE:BOOL=(ON|1|TRUE|YES|Y)$' -Quiet)
if ($Toml -and $inPlace -and
    (Select-String -Path $Toml -Pattern ('^\s*(banjo_hot_guard_calls|banjo_hot_guard_period)\s*=\s*[1-9]|' +
        '^\s*(banjo_cpu_verify|banjo_hot_count)\s*=\s*true|^\s*banjo_cpu_native_\w+\s*=\s*false|' +
        '^\s*banjo_renut_ab_targets?\s*=.*\b70\b') -Quiet)) {
    Write-Output ("note: app\out\$Build has the copies in place (SASRT_HOT_IN_PLACE ON): the toml's copy keys, guard / " +
                  "verify keys, banjo_hot_count and A/B target 70 do nothing there (tools\build_switch_guard.bat, then " +
                  "-Build switch-guard)")
}
if ($Toml -and -not $inPlace -and (Test-Path $cache) -and
    (Select-String -Path $cache -Pattern '^SASRT_HOT_GUARD_FORMS:BOOL=(OFF|0|FALSE|NO|N)$' -Quiet) -and
    (Select-String -Path $Toml -Pattern '^\s*(banjo_hot_guard_calls|banjo_hot_guard_period)\s*=\s*[1-9]|^\s*banjo_cpu_verify\s*=\s*true' -Quiet)) {
    Write-Output ("note: app\out\$Build has no guard forms (SASRT_HOT_GUARD_FORMS OFF): the toml's guard / verify " +
                  "keys check no native copy (tools\build_switch_guard.bat, then -Build switch-guard)")
}
New-Item -ItemType Directory -Force $out | Out-Null
$logs = Join-Path $sd "logs"
# katamari-nx (2026-10-31): the run's own start time ($p.StartTime filtered nothing: every run copied every capture
# the SD had ever kept, ~800 MB a run, 19 GB in out/emu_runs).
$started = Get-Date
$p = Start-Process -FilePath $ryu -ArgumentList @("-r", "`"$data`"", "`"$nro`"") -PassThru -WindowStyle Minimized `
     -RedirectStandardOutput (Join-Path $out "ryujinx_stdout.txt") -RedirectStandardError (Join-Path $out "ryujinx_stderr.txt")
Write-Output ("started Ryujinx pid {0} (free commit {1:N1} GB)" -f $p.Id, $freeCommit)
$deadline = (Get-Date).AddSeconds($Seconds)
while ((Get-Date) -lt $deadline -and -not $p.HasExited) { Start-Sleep -Seconds 3 }
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force; Write-Output "stopped pid $($p.Id) after $Seconds s" }
else { Write-Output "Ryujinx exited by itself (code $($p.ExitCode))" }
Start-Sleep -Seconds 2
$newLogs = Get-ChildItem -LiteralPath $logs -File -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -ge $started }
if ($newLogs) {
    $runLogs = New-Item -ItemType Directory -Force (Join-Path $out "logs")
    $newLogs | Copy-Item -Destination $runLogs.FullName
}
# This run's captures move out of the SD (the SD's folder no longer grows); older ones there are left alone.
Get-ChildItem $sd -Filter "*.png" -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $started } |
    Move-Item -Destination $out -Force
Get-ChildItem $out -Recurse | Select-Object FullName, Length
