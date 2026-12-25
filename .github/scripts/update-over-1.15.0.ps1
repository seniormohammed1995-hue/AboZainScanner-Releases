# The published 1.15.0 is installed and used, then this setup goes over it, as the in-app update does.
param([Parameter(Mandatory)][string]$Setup, [Parameter(Mandatory)][string]$Old, [string]$Version = "1.15.1")
$ErrorActionPreference = "Stop"
function Install($file) {
  $p = Start-Process -FilePath (Resolve-Path $file) -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER" -PassThru; $null = $p.Handle
  if (-not $p.WaitForExit(240000) -or $p.ExitCode) { Write-Error "setup failed: $file"; exit 1 }
  Start-Sleep -Seconds 15
  Get-Process AboZainScanner -ErrorAction SilentlyContinue | ForEach-Object { $_.CloseMainWindow() | Out-Null }
  Start-Sleep -Seconds 6
  Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
}
function Entries { @(Get-ChildItem "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall" | Get-ItemProperty | Where-Object { $_.DisplayName -like "*Scanner*" }) }
Install $Old
$key = "HKCU:\Software\OpenScan\OpenScanDesktop"
Write-Host "old: $((Entries).DisplayVersion) in $((Entries).InstallLocation)"
if (-not (Test-Path $key)) { New-Item -Force $key | Out-Null }
Set-ItemProperty $key -Name "name_prefix" -Value "zs-kept"
Install $Setup
$e = Entries
$e | Select-Object DisplayName, DisplayVersion, InstallLocation | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
$kept = (Get-ItemProperty $key).name_prefix
Write-Host "setting kept: $kept"
$exe = Join-Path $e[0].InstallLocation "AboZainScanner.exe"
$app = Start-Process -FilePath $exe -PassThru; $null = $app.Handle
Start-Sleep -Seconds 20; $app.Refresh()
$ok = -not $app.HasExited -and $app.Responding -and $app.MainWindowHandle -ne 0
Write-Host "opens after the update: $ok"
$app.CloseMainWindow() | Out-Null
if ($app.WaitForExit(15000)) { Write-Host "close code $($app.ExitCode)" } else { $app.Kill(); $ok = $false }
$un = Start-Process -FilePath (Join-Path $e[0].InstallLocation "unins000.exe") -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait -PassThru
Start-Sleep -Seconds 5
Write-Host "uninstall code $($un.ExitCode), entries left: $((Entries).Count), exe left: $(Test-Path $exe)"
if ($e.Count -ne 1 -or $e[0].DisplayVersion -ne $Version -or $kept -ne "zs-kept" -or -not $ok -or (Entries).Count -or (Test-Path $exe)) { Write-Error "the update over the old version is not right"; exit 1 }
