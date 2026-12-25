# Does the installed app survive opening a PDF? Installs $Setup, opens a made-up PDF twice (as the first
# file of a new start, then handed to a copy that is already open), and prints ALIVE or CRASHED.
param([Parameter(Mandatory)][string]$Setup, [Parameter(Mandatory)][string]$Pdf, [string]$Label = "")
$ErrorActionPreference = "Stop"
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
$p = Start-Process -FilePath (Resolve-Path $Setup) -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=C:\zs-open" -PassThru; $null = $p.Handle
if (-not $p.WaitForExit(240000) -or $p.ExitCode) { Write-Error "setup failed"; exit 1 }
Start-Sleep -Seconds 12
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$exe = "C:\zs-open\AboZainScanner.exe"
$app = Start-Process -FilePath $exe -PassThru; $null = $app.Handle
Start-Sleep -Seconds 15; $app.Refresh()
Write-Host "OPEN $Label empty window: $(if ($app.HasExited) { "CRASHED code $($app.ExitCode)" } else { 'ALIVE' })"
$second = Start-Process -FilePath $exe -ArgumentList "`"$Pdf`"" -PassThru; $null = $second.Handle
Start-Sleep -Seconds 12; $app.Refresh()
$handed = if ($app.HasExited) { "CRASHED code 0x{0:X}" -f $app.ExitCode } else { "ALIVE '$($app.MainWindowTitle)'" }
Write-Host "OPEN $Label PDF given to the open window: $handed"
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$app = Start-Process -FilePath $exe -ArgumentList "`"$Pdf`"" -PassThru; $null = $app.Handle
Start-Sleep -Seconds 20; $app.Refresh()
$first = if ($app.HasExited) { "CRASHED code 0x{0:X}" -f $app.ExitCode } else { "ALIVE '$($app.MainWindowTitle)'" }
Write-Host "OPEN $Label PDF by double click: $first"
Get-Content "$env:LOCALAPPDATA\AboZain Scanner\logs\crash.log" -Tail 14 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "crash: $_" }
Remove-Item "$env:LOCALAPPDATA\AboZain Scanner\logs\crash.log" -ErrorAction SilentlyContinue
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
