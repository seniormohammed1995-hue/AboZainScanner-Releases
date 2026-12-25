# Installs the official app and then the private TEST copy next to it, the way the laptop updater
# does, opens the test copy with a PDF, and fails if either app was disturbed. The screenshot is
# printed as base64 because the log is the only output that can be read from outside.
param([Parameter(Mandatory)][string]$Setup, [Parameter(Mandatory)][string]$Official, [string]$Pdf = "")
$ErrorActionPreference = "Stop"
function Install($file) {
  $p = Start-Process -FilePath (Resolve-Path $file) -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER" -PassThru
  $null = $p.Handle
  if (-not $p.WaitForExit(240000)) { Write-Error "the setup did not finish in 4 minutes"; exit 1 }
  Write-Host "setup exit code: $($p.ExitCode)  $file"
  if ($p.ExitCode -ne 0) { exit 1 }
  Start-Sleep -Seconds 12
  Get-Process AboZainScanner, ZainScannerTest -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
}
function Entries { Get-ChildItem "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall" | Get-ItemProperty |
  Where-Object { $_.DisplayName -like "*Scanner*" } | Select-Object DisplayName, DisplayVersion, InstallLocation }
function Hashes($dir) { (Get-ChildItem -Recurse -File $dir | Sort-Object FullName | Get-FileHash).Hash -join "" }
Install $Official
$real = (Entries | Select-Object -First 1).InstallLocation
$before = Hashes $real
Install $Setup
Entries | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
if (@(Entries).Count -ne 2) { Write-Error "the two copies are not side by side"; exit 1 }
if ((Hashes $real) -ne $before) { Write-Error "the test copy changed the official app's files"; exit 1 }
$exe = Join-Path (Entries | Where-Object DisplayName -like "*Test*").InstallLocation "ZainScannerTest.exe"
Get-ChildItem "$env:USERPROFILE\Desktop", "$env:APPDATA\Microsoft\Windows\Start Menu\Programs" -Recurse -Filter "*Scanner*.lnk" -ErrorAction SilentlyContinue |
  ForEach-Object { Write-Host "shortcut: $($_.FullName)" }

# a scanned paper left by an older version must go when the app opens
$old = New-Item -ItemType Directory -Force (Join-Path $env:TEMP "abz_scan_check1")
Set-Content (Join-Path $old "scan.png") "x"; $old.LastWriteTime = (Get-Date).AddDays(-2)

$app = if ($Pdf) { Start-Process -FilePath $exe -ArgumentList "--view", "`"$(Resolve-Path $Pdf)`"" -PassThru } else { Start-Process -FilePath $exe -PassThru }
$null = $app.Handle
Start-Sleep -Seconds 30
$app.Refresh()
if ($app.HasExited) { Write-Error "the app closed by itself, exit code $($app.ExitCode)"; exit 1 }
Write-Host "running after 30 s: window '$($app.MainWindowTitle)', responding=$($app.Responding)"
Write-Host "old scan folder removed: $(-not (Test-Path $old))"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
[System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$ms = New-Object System.IO.MemoryStream
$bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Jpeg)
Write-Host "SCREENSHOT $([Convert]::ToBase64String($ms.ToArray()))"
$bad = -not $app.Responding -or $app.MainWindowHandle -eq 0 -or (Test-Path $old)
$app.CloseMainWindow() | Out-Null
if (-not $app.WaitForExit(15000)) { Write-Host "::warning::still open 15 s after the close button"; $app.Kill() }
else { Write-Host "closed, exit code $($app.ExitCode)" }
Get-Content "$env:LOCALAPPDATA\ZainScanner Test\logs\operations.log" -Tail 8 | ForEach-Object { Write-Host "op: $_" }
if ($bad) { Write-Error "no window, a hang, or the old scan is still there"; exit 1 }
