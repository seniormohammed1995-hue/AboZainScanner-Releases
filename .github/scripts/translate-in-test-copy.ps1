param([Parameter(Mandatory)][string]$Setup)
$ErrorActionPreference = "Stop"
Set-DisplayResolution -Width 1920 -Height 1080 -Force -ErrorAction SilentlyContinue | Out-Null
$p = Start-Process -FilePath $Setup -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER" -PassThru; $null = $p.Handle
if (-not $p.WaitForExit(240000) -or $p.ExitCode) { Write-Error "setup failed"; exit 1 }
Start-Sleep -Seconds 10
Get-Process ZainScannerTest -ErrorAction SilentlyContinue | Stop-Process -Force
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms, System.Drawing
Add-Type 'using System; using System.Runtime.InteropServices; public class Mouse {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, UIntPtr e); }'
$UIA = [System.Windows.Automation.AutomationElement]

$work = New-Item -ItemType Directory -Force "C:\zs-translate"
$pdf = Join-Path $work "sample.pdf"
$text = "BT /F1 14 Tf 60 760 Td 24 TL (The first party shall pay 125,000 pounds before 15/03/2026.) Tj T* (The contractor shall finish the work within 90 days.) Tj T* (This contract is made in two copies.) Tj ET"
$objs = "<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>",
  "<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 5 0 R>>>>/Contents 4 0 R>>",
  "<</Length $($text.Length)>>`nstream`n$text`nendstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"
$out = "%PDF-1.4`n"; $at = @()
for ($i = 0; $i -lt 5; $i++) { $at += $out.Length; $out += "$($i + 1) 0 obj`n$($objs[$i])`nendobj`n" }
$x = $out.Length
$out += "xref`n0 6`n0000000000 65535 f `n" + (($at | ForEach-Object { "{0:D10} 00000 n `n" -f $_ }) -join "") + "trailer<</Size 6/Root 1 0 R>>`nstartxref`n$x`n%%EOF`n"
[IO.File]::WriteAllText($pdf, $out, [Text.Encoding]::ASCII)

function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $ms = New-Object System.IO.MemoryStream
  $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Jpeg)
  Write-Host "SHOT-$name $([Convert]::ToBase64String($ms.ToArray()))"
}
$exe = "$env:LOCALAPPDATA\Programs\ZainScanner Test\ZainScannerTest.exe"
$app = Start-Process -FilePath $exe -ArgumentList "--view", "`"$pdf`"" -PassThru; $null = $app.Handle
Start-Sleep -Seconds 25

function Buttons {
  $mine = New-Object System.Windows.Automation.PropertyCondition($UIA::ProcessIdProperty, $app.Id)
  $button = New-Object System.Windows.Automation.PropertyCondition($UIA::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
  foreach ($w in $UIA::RootElement.FindAll("Children", $mine)) { $w.FindAll("Descendants", $button) }
}
function Press($name, $seconds) {
  $end = (Get-Date).AddSeconds($seconds)
  do {
    $b = Buttons | Where-Object { $_.Current.Name.Trim() -eq $name -and -not $_.Current.IsOffscreen } | Select-Object -First 1
    if ($b) {
      Write-Host "pressing '$name', enabled=$($b.Current.IsEnabled)"
      $r = $b.Current.BoundingRectangle       # a real click: Invoke waits until the window it opens is closed
      [void][Mouse]::SetCursorPos([int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2)); Start-Sleep -Milliseconds 300
      [Mouse]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); [Mouse]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
      return
    }
    Start-Sleep -Milliseconds 700
  } while ((Get-Date) -lt $end)
  Write-Host "buttons seen: $((Buttons | ForEach-Object { $_.Current.Name }) -join ' | ')"
  Shot "missing"; Write-Error "no button '$name'"; exit 1
}
Shot "open"
Press "ترجمة" 20
Start-Sleep -Seconds 3; Shot "engine"
Press "نزّل محرك الترجمة" 15
Press "تمام، ترجم" 180
$models = Get-ChildItem -Recurse "$env:LOCALAPPDATA\ZainScanner Test\translation" -Filter installed.txt
Write-Host "engine folders ready: $(@($models).Count)"
$done = Join-Path $work "sample-AR.pdf"
$end = (Get-Date).AddSeconds(150)
while (-not (Test-Path $done) -and (Get-Date) -lt $end) { Start-Sleep -Seconds 1 }
Start-Sleep -Seconds 6; Shot "translated"
Get-ChildItem $work | ForEach-Object { Write-Host "file: $($_.Name) $($_.Length)" }
Get-Content "$env:LOCALAPPDATA\ZainScanner Test\logs\operations.log" -Tail 8 | ForEach-Object { Write-Host "op: $_" }
$app.Refresh(); Write-Host "exited=$($app.HasExited)"
if (@($models).Count -ne 2 -or -not (Test-Path $done) -or $app.HasExited) { Write-Error "the translator did not finish"; exit 1 }
$app.Kill()
