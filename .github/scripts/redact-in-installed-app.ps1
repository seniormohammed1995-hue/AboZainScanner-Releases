# «حجب تلقائي» in the installed app, by mouse like a user: open a PDF with made-up private data, find,
# redact, save a copy. The saved copy is then read by check-redacted.py: the data must be gone from it.
param([Parameter(Mandatory)][string]$Pdf, [string]$Exe = "C:\zs-check\AboZainScanner.exe", [string[]]$First = @())
$ErrorActionPreference = "Stop"
Set-DisplayResolution -Width 1920 -Height 1080 -Force -ErrorAction SilentlyContinue | Out-Null
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms, System.Drawing
Add-Type 'using System; using System.Runtime.InteropServices; public class Mouse {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, UIntPtr e); }'
$UIA = [System.Windows.Automation.AutomationElement]
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
$app = Start-Process -FilePath $Exe -ArgumentList ($First + @("--view", "`"$Pdf`"")) -PassThru -RedirectStandardError "$env:TEMP\app-err.txt"; $null = $app.Handle
Start-Sleep -Seconds 20
function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $ms = New-Object System.IO.MemoryStream
  $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Jpeg)
  Write-Host "SHOT-$name $([Convert]::ToBase64String($ms.ToArray()))"
}
function Seen {
  $mine = New-Object System.Windows.Automation.PropertyCondition($UIA::ProcessIdProperty, $app.Id)
  foreach ($w in $UIA::RootElement.FindAll("Children", $mine)) {
    $w.FindAll("Descendants", [System.Windows.Automation.Condition]::TrueCondition) | Where-Object {
      $_.Current.ControlType.ProgrammaticName -match "Button|TabItem|CheckBox" -and -not $_.Current.IsOffscreen }
  }
}
function Press($pattern, $seconds = 15) {
  $end = (Get-Date).AddSeconds($seconds)
  do {
    $b = Seen | Where-Object { (($_.Current.Name -replace "\s+", " ").Trim()) -match $pattern } | Select-Object -First 1
    if ($b) {
      Write-Host "pressing '$($b.Current.Name -replace '\s+', ' ')', enabled=$($b.Current.IsEnabled), at $($b.Current.BoundingRectangle), $($b.Current.ClassName)"
      $r = $b.Current.BoundingRectangle
      [void][Mouse]::SetCursorPos([int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2)); Start-Sleep -Milliseconds 300
      [Mouse]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); [Mouse]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Seconds 2
      return
    }
    Start-Sleep -Milliseconds 700
  } while ((Get-Date) -lt $end)
  Write-Host "seen: $((Seen | ForEach-Object { $_.Current.Name -replace '\s+', ' ' }) -join ' | ')"
  Shot "missing"; Write-Error "no button like '$pattern'"; exit 1
}
Press "^حماية$"
Press "^حجب تلقائي$"
Press "^دور في الملف$"
Start-Sleep -Seconds 2; Shot "found"
Press "^احجب المحدد \(\d+\)$"
Start-Sleep -Seconds 2; Shot "done"
Press "^(OK|موافق|حسنا|تمام)$"
(New-Object -ComObject WScript.Shell).AppActivate($app.Id) | Out-Null
[System.Windows.Forms.SendKeys]::SendWait("^s"); Start-Sleep -Seconds 2
Shot "ask"
Press "^حفظ نسخة جديدة$"
Start-Sleep -Seconds 1; Shot "clicked"
Start-Sleep -Seconds 4; Shot "saved"
if (@(Get-ChildItem (Split-Path $Pdf) -Filter *.pdf).Count -lt 2) {   # the press did nothing: the same again
  # like a hand: come from elsewhere in small steps, hold the button for 80 ms
  [System.Windows.Forms.SendKeys]::SendWait("^s"); Start-Sleep -Seconds 2
  $b = Seen | Where-Object { $_.Current.Name -match "^حفظ نسخة جديدة$" } | Select-Object -First 1
  if ($b) {
    $r = $b.Current.BoundingRectangle; $x = [int]($r.X + $r.Width / 2); $y = [int]($r.Y + $r.Height / 2)
    foreach ($k in 30..0) { [void][Mouse]::SetCursorPos($x + 6 * $k, $y + 8 * $k); Start-Sleep -Milliseconds 15 }
    Start-Sleep -Milliseconds 250; Shot "over"
    [Mouse]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 80; [Mouse]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Seconds 3
  }
  Write-Host "in folder after a press like a hand: $(@(Get-ChildItem (Split-Path $Pdf) -Filter *.pdf).Count) files"
}
if (@(Get-ChildItem (Split-Path $Pdf) -Filter *.pdf).Count -lt 2) {
  [System.Windows.Forms.SendKeys]::SendWait("^s"); Start-Sleep -Seconds 2; [System.Windows.Forms.SendKeys]::SendWait("{ENTER}"); Start-Sleep -Seconds 3
  Write-Host "in folder after Ctrl+S and Enter: $(@(Get-ChildItem (Split-Path $Pdf) -Filter *.pdf).Count) files"; Shot "keyboard"
}
Get-Content "$env:LOCALAPPDATA\AboZain Scanner\logs\operations.log" -Tail 6 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "op: $_" }
Get-ChildItem (Split-Path $Pdf) | ForEach-Object { Write-Host "in folder: $($_.Name) $($_.Length)" }
Get-Content "$env:TEMP\app-err.txt" -Tail 25 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "stderr: $_" }
$app.Refresh(); if ($app.HasExited) { Write-Error "the app closed by itself"; exit 1 }
$app.Kill()
