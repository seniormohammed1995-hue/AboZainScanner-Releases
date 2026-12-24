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
$truth = @{ text = "14/06/2026", "128,450", "32,175", "45", "750", "10", "20267731", "01000000123"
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
  $plain = $plain.Replace([string][char]0x66C, ",").Replace([string][char]0x60C, ",")
  $all = @([regex]::Matches($plain, "\d[\d,./]*\d|\d") | ForEach-Object Value)
  $ok = @($truth[$name] | Where-Object { $all -contains $_ }).Count
  Write-Host "== $name / $label : exit $($app.ExitCode), $([math]::Round($s,1)) s, numbers right $ok of $($truth[$name].Count), engine files loaded: $(($dlls.Keys | Sort-Object) -join ' ')"
  $got -split "`n" | ForEach-Object { Write-Host "   $_" }
  if ($app.ExitCode -ne 0) { Write-Error "reading failed"; exit 1 }
  [pscustomobject]@{ text = $got; ok = $ok; loaded = $dlls.Count }
}
$fail = @()
$full = @{}; foreach ($n in "text", "table") { $full[$n] = Read-Page $n "installed"; if ($full[$n].loaded -lt 2) { $fail += "$n : the second engine was not loaded" } }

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
if ($fail) { Write-Error ($fail -join "`n"); exit 1 }
Write-Host "RESULT ok"
