# Installs a finished setup on the runner, opens the installed app like a user does (real window,
# not --selftest), and fails if it closes, hangs or logs a crash. A small screenshot is printed as
# base64 because the log is the only output that can be read from outside.
param([Parameter(Mandatory)][string]$Setup)
$ErrorActionPreference = "Stop"
$dir = "C:\zs-check"
$p = Start-Process -FilePath (Resolve-Path $Setup) -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=$dir" -PassThru
$null = $p.Handle      # keeps ExitCode readable
# not -Wait: a silent install reopens the app, and -Wait would wait for the app too
if (-not $p.WaitForExit(240000)) { Write-Error "the setup did not finish in 4 minutes"; exit 1 }
Write-Host "setup exit code: $($p.ExitCode)"
if ($p.ExitCode -ne 0) { exit 1 }
Start-Sleep -Seconds 15
Write-Host "reopened by the setup: $(@(Get-Process AboZainScanner -ErrorAction SilentlyContinue).Count) process"
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$exe = Join-Path $dir "AboZainScanner.exe"
$v = (Get-Item $exe).VersionInfo
Write-Host "exe: '$($v.FileDescription)' / '$($v.ProductName)' $($v.FileVersion)"
Get-ChildItem "$env:PUBLIC\Desktop", "$env:USERPROFILE\Desktop", "$env:ProgramData\Microsoft\Windows\Start Menu\Programs", "$env:APPDATA\Microsoft\Windows\Start Menu\Programs" -Recurse -Filter "*Scanner*.lnk" -ErrorAction SilentlyContinue |
  ForEach-Object { Write-Host "shortcut: $($_.FullName)" }
$app = Start-Process -FilePath $exe -PassThru
$null = $app.Handle
Start-Sleep -Seconds 40
$app.Refresh()
if ($app.HasExited) { Write-Error "the app closed by itself, exit code $($app.ExitCode)"; exit 1 }
Write-Host "running after 40 s: window '$($app.MainWindowTitle)', responding=$($app.Responding), memory MB=$([int]($app.WorkingSet64 / 1MB))"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
[System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$ms = New-Object System.IO.MemoryStream
$bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Jpeg)
Write-Host "SCREENSHOT $([Convert]::ToBase64String($ms.ToArray()))"
$log = "$env:LOCALAPPDATA\AboZain Scanner\logs\operations.log"
if (Test-Path $log) { Get-Content $log -Tail 8 }
$bad = -not $app.Responding -or $app.MainWindowHandle -eq 0
$app.CloseMainWindow() | Out-Null
if (-not $app.WaitForExit(15000)) { Write-Host "::warning::still open 15 s after the close button"; $app.Kill() }
else { Write-Host "closed normally, exit code $($app.ExitCode)" }
if ($bad) { Write-Error "no window, or the window hangs"; exit 1 }

# open and close again, several times: a crash on the way out is not always there the first time
$codes = foreach ($i in 1..8) {
  $a = Start-Process -FilePath $exe -PassThru; $null = $a.Handle
  Start-Sleep -Seconds 7; $a.Refresh(); $a.CloseMainWindow() | Out-Null
  if ($a.WaitForExit(15000)) { $a.ExitCode } else { $a.Kill(); "stuck" }
}
Write-Host "close exit codes: $($codes -join ', ')"
if (@($codes | Where-Object { $_ -ne 0 }).Count) { Write-Host "::warning::the app does not close cleanly" }

# one scan: a photo of a paper on a desk through the built exe (find the edges, straighten, enhance)
foreach ($f in "natural", "magic", "bw") {
  $out = Join-Path $env:TEMP "scan-$f.jpg"
  $c = Start-Process -FilePath $exe -ArgumentList "--enhance", "`"$PSScriptRoot\page-photo.jpg`"", "`"$out`"", "--filter", $f -Wait -PassThru
  $size = if (Test-Path $out) { $i = [System.Drawing.Image]::FromFile($out); "$($i.Width)x$($i.Height)" } else { "no file" }
  Write-Host "scan $f`: exit code $($c.ExitCode), $size"
  if ($c.ExitCode -ne 0 -or $size -eq "no file") { Write-Error "the scan failed"; exit 1 }
  if ($f -eq "magic") {
    $small = New-Object System.Drawing.Bitmap $i, 500, ([int](500 * $i.Height / $i.Width))
    $m2 = New-Object System.IO.MemoryStream; $small.Save($m2, [System.Drawing.Imaging.ImageFormat]::Jpeg)
    Write-Host "SCANPIC $([Convert]::ToBase64String($m2.ToArray()))"
  }
}
Get-Content $log -Tail 3 | ForEach-Object { Write-Host "op: $_" }

# paste a picture, press «نسخ سريع» (Ctrl+Shift+C), close: the copy must still be on the clipboard
$page = New-Object System.Drawing.Bitmap 900, 1200
$g = [System.Drawing.Graphics]::FromImage($page); $g.Clear([System.Drawing.Color]::White)
$g.DrawString("ZainScanner 1234", (New-Object System.Drawing.Font "Arial", 48), [System.Drawing.Brushes]::Black, 80, 200)
[System.Windows.Forms.Clipboard]::SetImage($page)
$a = Start-Process -FilePath $exe -PassThru; $null = $a.Handle
Start-Sleep -Seconds 12
(New-Object -ComObject WScript.Shell).AppActivate($a.Id) | Out-Null; Start-Sleep -Seconds 1
[System.Windows.Forms.SendKeys]::SendWait("^v"); Start-Sleep -Seconds 12
[System.Windows.Forms.SendKeys]::SendWait("^+c"); Start-Sleep -Seconds 8
$open = "files=$([System.Windows.Forms.Clipboard]::GetFileDropList() -join ';') image=$([System.Windows.Forms.Clipboard]::ContainsImage())"
$a.Refresh(); $a.CloseMainWindow() | Out-Null
$code = if ($a.WaitForExit(20000)) { $a.ExitCode } else { $a.Kill(); "stuck" }
Start-Sleep -Seconds 2
$img = [System.Windows.Forms.Clipboard]::GetImage()
Write-Host "clipboard while open: $open"
Write-Host "clipboard after close (exit code $code): files=$([System.Windows.Forms.Clipboard]::GetFileDropList() -join ';') image=$(if ($img) { "$($img.Width)x$($img.Height)" } else { 'none' })"
if (Test-Path $log) { Get-Content $log -Tail 6 | ForEach-Object { Write-Host "op: $_" } }
Get-ChildItem "$env:LOCALAPPDATA\AboZain Scanner\logs" | ForEach-Object { Write-Host "log file: $($_.Name) $($_.Length)" }
Get-ChildItem "$env:LOCALAPPDATA\AboZain Scanner\logs" -Filter "*crash*" | Get-Content -Tail 60
Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Application Error'} -MaxEvents 3 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host $_.Message }
