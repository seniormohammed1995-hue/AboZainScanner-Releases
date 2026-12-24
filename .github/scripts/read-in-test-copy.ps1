# Installs the private TEST copy on a clean Windows and reads two made-up Arabic pages with it, to see
# that the second text engine inside the installer really does the reading and that its LGPL part
# (GNU libiconv) is a DLL of its own. Both pages are drawn here: no real paper is ever used.
param([Parameter(Mandatory)][string]$Setup)
$ErrorActionPreference = "Stop"
Write-Host ("installer: {0:N1} MB" -f ((Get-Item $Setup).Length / 1MB))
$p = Start-Process -FilePath $Setup -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER" -PassThru; $null = $p.Handle
if (-not $p.WaitForExit(240000) -or $p.ExitCode) { Write-Error "setup failed"; exit 1 }
Start-Sleep -Seconds 10
Get-Process ZainScannerTest -ErrorAction SilentlyContinue | Stop-Process -Force
$dir = "$env:LOCALAPPDATA\Programs\ZainScanner Test"
$exe = "$dir\ZainScannerTest.exe"
Write-Host ("installed: {0:N0} MB" -f ((Get-ChildItem $dir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB))
$part = @{}
foreach ($n in "iconv-*.dll", "tesseract*.dll", "ara.traineddata", "Arabic.traineddata") {
  $f = @(Get-ChildItem $dir -Recurse -File -Filter $n)
  if ($f.Count -ne 1) { Write-Error "$n : $($f.Count) files in the installed copy, 1 expected"; exit 1 }
  $part[$n] = $f[0].FullName
  Write-Host "part: $($f[0].FullName.Substring($dir.Length + 1))  $($f[0].Length) bytes"
}

# the Arabic reading of Windows itself, as on an Arabic computer
Add-WindowsCapability -Online -Name "Language.OCR~~~ar-SA~0.0.1.0" | Out-String | Write-Host

Add-Type -AssemblyName System.Drawing
$work = (New-Item -ItemType Directory -Force "C:\zs-read").FullName
$rtl = New-Object System.Drawing.StringFormat ([System.Drawing.StringFormatFlags]::DirectionRightToLeft)
function Page($name, [scriptblock]$draw) {
  $bmp = New-Object System.Drawing.Bitmap 2480, 3508
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::White); $g.TextRenderingHint = "AntiAlias"
  & $draw $g
  $g.Dispose(); $bmp.Save("$work\$name.png"); $bmp.Dispose()
}
$font = New-Object System.Drawing.Font "Arial", 50, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel)
$text = "عقد توريد أدوات مكتبية", "تحرر هذا العقد يوم الأحد الموافق 14/06/2026 بين الطرفين الآتيين",
  "قيمة العقد 128,450 جنيه تسدد منها دفعة مقدمة قدرها 32,175 جنيه", "يلتزم المورد بالتسليم خلال 45 يوما من تاريخ التوقيع",
  "غرامة التأخير 750 جنيه عن كل يوم بحد أقصى 10% من القيمة", "رقم أمر التوريد 20267731 والهاتف 01000000123"
Page "text" { param($g) $y = 300; foreach ($t in $text) { $g.DrawString($t, $font, [System.Drawing.Brushes]::Black, 2250, $y, $rtl); $y += 130 } }
$rows = @("م", "الصنف", "الكمية", "السعر", "الإجمالي"), @("1", "ورق تصوير", "120", "185", "22,200"), @("2", "أقلام جافة", "350", "12", "4,200"),
  @("3", "ملفات بلاستيك", "275", "36", "9,900"), @("4", "حبر طابعة", "18", "1,640", "29,520"), @("5", "دفاتر", "96", "58", "5,568")
$cols = 2250, 2100, 1450, 1100, 750, 250
Page "table" { param($g)
  $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::Black), 4
  for ($r = 0; $r -le $rows.Count; $r++) { $g.DrawLine($pen, 250, 400 + 120 * $r, 2250, 400 + 120 * $r) }
  foreach ($c in $cols) { $g.DrawLine($pen, $c, 400, $c, 400 + 120 * $rows.Count) }
  for ($r = 0; $r -lt $rows.Count; $r++) { for ($c = 0; $c -lt 5; $c++) { $g.DrawString($rows[$r][$c], $font, [System.Drawing.Brushes]::Black, $cols[$c] - 25, 430 + 120 * $r, $rtl) } }
}
# percentages in the digits ٠-٩, in two fonts
$rates = "١٥", "٢٠", "٧", "٣٥", "٥٠", "١٢", "٨٠", "٤٥", "٦٠", "٢٥"
$lines = "نسبة الخصم {0}٪ من قيمة الفاتورة", "يستقطع {0}٪ ضمان أعمال", "الدفعة المقدمة {0}٪ عند التوقيع", "نسبة الإنجاز {0}٪ حتى تاريخه", "ضريبة قدرها {0}٪ من الإجمالي"
Page "percent" { param($g)
  $y = 300
  for ($i = 0; $i -lt $rates.Count; $i++) {
    $f = New-Object System.Drawing.Font ($(if ($i -lt 5) { "Arial" } else { "Times New Roman" })), 54, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel)
    $g.DrawString(($lines[$i % 5] -f $rates[$i]), $f, [System.Drawing.Brushes]::Black, 2250, $y, $rtl); $y += 140
  }
}
$truth = @{ percent = "15%", "20%", "7%", "35%", "50%", "12%", "80%", "45%", "60%", "25%"
            text = "14/06/2026", "128,450", "32,175", "45", "750", "10%", "20267731", "01000000123"
            table = "120", "185", "22,200", "350", "12", "4,200", "275", "36", "9,900", "18", "1,640", "29,520", "96", "58", "5,568" }

function Read-Page($name, $label) {
  $out = "$work\$name-$label.txt"
  $t = Get-Date
  $app = Start-Process -FilePath $exe -ArgumentList "--ocr", "$work\$name.png", $out, "ar-SA" -PassThru; $null = $app.Handle
  $dlls = @{}
  while (-not $app.HasExited) {
    try { $app.Refresh(); foreach ($m in $app.Modules) { if ($m.ModuleName -match "^(tesseract|iconv-)") { $dlls[$m.ModuleName] = 1 } } } catch {}
    if (((Get-Date) - $t).TotalSeconds -gt 120) { $app.Kill(); Write-Error "reading took over 2 minutes"; exit 1 }
    Start-Sleep -Milliseconds 40
  }
  $s = ((Get-Date) - $t).TotalSeconds
  $got = [IO.File]::ReadAllText($out)
  $plain = $got
  for ($d = 0; $d -lt 10; $d++) { $plain = $plain.Replace([string][char](0x660 + $d), "$d") }
  $plain = $plain.Replace([string][char]0x66C, ",").Replace([string][char]0x60C, ",").Replace([string][char]0x66A, "%")
  $all = @([regex]::Matches($plain, "\d[\d,./]*\d|\d") | ForEach-Object Value)
  $all += @([regex]::Matches($plain, "(\d+) ?%|%(\d+)") | ForEach-Object { $_.Groups[1].Value + $_.Groups[2].Value + "%" })
  $ok = @($truth[$name] | Where-Object { $all -contains $_ }).Count
  Write-Host "== $name / $label : exit $($app.ExitCode), $([math]::Round($s,1)) s, numbers right $ok of $($truth[$name].Count), engine files loaded: $(($dlls.Keys | Sort-Object) -join ' ')"
  $got -split "`n" | ForEach-Object { Write-Host "   $_" }
  if ($app.ExitCode -ne 0) { Write-Error "reading failed"; exit 1 }
  [pscustomobject]@{ text = $got; ok = $ok; loaded = $dlls.Count }
}
$fail = @()
$full = @{}; foreach ($n in "text", "table", "percent") { $full[$n] = Read-Page $n "installed"; if ($full[$n].loaded -lt 2) { $fail += "$n : the second engine was not loaded" } }

# without its language files the app falls back to Windows alone: the result must be another one
Rename-Item $part["ara.traineddata"] "ara.off"
$alone = @{}; foreach ($n in "text", "table") { $alone[$n] = Read-Page $n "windows-only"; if ($alone[$n].loaded) { $fail += "$n : the engine is loaded without its files" } }
Rename-Item ($part["ara.traineddata"] -replace "ara\.traineddata$", "ara.off") "ara.traineddata"
if ($full.text.text -eq $alone.text.text -and $full.table.text -eq $alone.table.text) { $fail += "same text with and without the second engine: it is not used" }
foreach ($n in "text", "table") { if ($full[$n].ok -lt $alone[$n].ok) { $fail += "$n : fewer right numbers than Windows alone" } }

# iconv is a file of its own: taken away, the app still reads (with Windows alone) and does not crash
Rename-Item $part["iconv-*.dll"] "iconv.off"
$no = Read-Page "table" "no-iconv"
if ($no.loaded) { $fail += "the engine runs without the iconv DLL: it is not a separate part" }
Rename-Item ((Split-Path $part["iconv-*.dll"]) + "\iconv.off") (Split-Path $part["iconv-*.dll"] -Leaf)
if ($full.percent.ok -lt 5) { $fail += "percentages: only $($full.percent.ok) of 10 right" }

# the same page through the window itself: «استخراج النص», paste, run; the picture shows the yellow numbers
Set-DisplayResolution -Width 1920 -Height 1080 -Force -ErrorAction SilentlyContinue | Out-Null
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms
Add-Type 'using System; using System.Runtime.InteropServices; public class Mouse {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, UIntPtr e); }'
$UIA = [System.Windows.Automation.AutomationElement]
$drop = New-Object System.Collections.Specialized.StringCollection; [void]$drop.Add("$work\percent.png")
[System.Windows.Forms.Clipboard]::SetFileDropList($drop)
$app = Start-Process -FilePath $exe -PassThru; $null = $app.Handle
Start-Sleep -Seconds 20
function Find($type) {
  $mine = New-Object System.Windows.Automation.PropertyCondition($UIA::ProcessIdProperty, $app.Id)
  $kind = New-Object System.Windows.Automation.PropertyCondition($UIA::ControlTypeProperty, $type)
  foreach ($w in $UIA::RootElement.FindAll("Children", $mine)) { $w.FindAll("Descendants", $kind) | Where-Object { -not $_.Current.IsOffscreen } }
}
function Click-Name($name, [switch]$Menu) {      # the side menu is on the right, the buttons of the page left of it
  $all = @(Find ([System.Windows.Automation.ControlType]::Button)) + @(Find ([System.Windows.Automation.ControlType]::CheckBox)) + @(Find ([System.Windows.Automation.ControlType]::RadioButton))
  $b = $all | Where-Object { $_.Current.Name.Trim() -eq $name } | Sort-Object { $_.Current.BoundingRectangle.X } -Descending:$Menu | Select-Object -First 1
  if (-not $b) { Write-Host "seen: $(($all | ForEach-Object { $_.Current.Name.Trim() }) -join ' | ')"; Shot; Write-Error "no button '$name'"; exit 1 }
  $r = $b.Current.BoundingRectangle
  Write-Host "click '$name' at $([int]$r.X),$([int]$r.Y)"
  [void][Mouse]::SetCursorPos([int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2)); Start-Sleep -Milliseconds 300
  [Mouse]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); [Mouse]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Seconds 2
}
function Shot {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $ms = New-Object System.IO.MemoryStream; $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Jpeg)
  Write-Host "SHOT-window $([Convert]::ToBase64String($ms.ToArray()))"
}
Click-Name "استخراج النص" -Menu
Click-Name "لصق"
Click-Name "استخراج النص"
Start-Sleep -Seconds 12
Shot
Get-Content "$env:LOCALAPPDATA\ZainScanner Test\logs\operations.log" -Tail 5 | ForEach-Object { Write-Host "op: $_" }
$app.Refresh(); if ($app.HasExited) { $fail += "the window closed by itself" } else { $app.Kill() }
if ($fail) { Write-Error ($fail -join "`n"); exit 1 }
Write-Host "RESULT ok"
