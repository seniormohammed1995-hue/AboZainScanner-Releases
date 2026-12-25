# Installs the official app, the newest «ZainScanner Test» draft and then the cheque copy, silently.
# Fails if the cheque copy changes a file, a setting, a data folder or a registry entry of the other two.
# -Again: compares once more after the cheque copy has been used.
param([switch]$Again)
$ErrorActionPreference = "Stop"
$state = "$env:RUNNER_TEMP\others.json"
$names = "AboZainScanner", "ZainScannerTest", "ZainScannerChequesTest"
function Install($file) {
  $p = Start-Process -FilePath $file -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER" -PassThru
  $null = $p.Handle
  if (-not $p.WaitForExit(240000) -or $p.ExitCode) { Write-Error "setup failed: $file"; exit 1 }
  Start-Sleep 12                              # a silent install opens the app at its end
  Get-Process $names -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep 2
}
function Entries { Get-ChildItem "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall" | Get-ItemProperty | Where-Object { $_.DisplayName -like "*Scanner*" } }
function Dump($key) { if (Test-Path "Registry::$key") { (reg query $key /s 2>$null) -join "`n" } else { "none" } }
function Snapshot {
  $s = [ordered]@{}
  foreach ($e in (Entries | Where-Object DisplayName -notlike "*Cheques*")) {
    $s[$e.DisplayName] = (Get-ChildItem -Recurse -File $e.InstallLocation | Sort-Object FullName | Get-FileHash).Hash -join ""
    $s["entry " + $e.DisplayName] = "$($e.PSChildName) $($e.DisplayVersion) $($e.UninstallString)"
  }
  foreach ($d in "AboZain Scanner", "ZainScanner Test") {
    $s["data $d"] = (Get-ChildItem -Recurse -File "$env:LOCALAPPDATA\$d" -ErrorAction SilentlyContinue | Sort-Object FullName | ForEach-Object { $_.FullName + (Get-FileHash $_.FullName).Hash }) -join "`n"
  }
  foreach ($k in "OpenScanDesktop", "OpenScanDesktopTest") { $s["settings $k"] = Dump "HKEY_CURRENT_USER\Software\OpenScan\$k" }
  $s["right-click pdf"] = Dump "HKEY_CURRENT_USER\Software\Classes\SystemFileAssociations\.pdf\shell"
  $s["right-click image"] = Dump "HKEY_CURRENT_USER\Software\Classes\SystemFileAssociations\image\shell"
  $s["open with pdf"] = Dump "HKEY_CURRENT_USER\Software\Classes\.pdf"
  $s
}
function Compare-Others {
  $old = Get-Content $state -Raw | ConvertFrom-Json
  $now = Snapshot
  $bad = @($old.PSObject.Properties | Where-Object { $now[$_.Name] -ne $_.Value } | ForEach-Object Name)
  if (@($now.Keys).Count -ne @($old.PSObject.Properties).Count) { $bad += "number of items" }
  Write-Host "compared: $($now.Keys -join ' | ')"
  if ($bad) { Write-Error "the cheque copy changed: $($bad -join ', ')"; exit 1 }
  Write-Host "OK: nothing of the other two copies changed"
}
if ($Again) { Compare-Others; exit 0 }
curl.exe -sSL --fail --retry 3 -o official.exe "https://github.com/$env:GITHUB_REPOSITORY/releases/download/v1.15.0/ZainScanner-Setup-1.15.0.exe"
$asset = gh api "repos/$env:GITHUB_REPOSITORY/releases?per_page=50" --jq '[.[] | select(.draft and (.tag_name|startswith("test-"))) | {t: .tag_name, c: .created_at, a: [.assets[] | select(.name|test("^ZainScannerTest-Setup-.*exe$"))]} | select(.a|length>0)] | sort_by(.c) | last | "\(.t) \(.a[0].id)"'
if (-not $asset) { Write-Error "no test-* draft found"; exit 1 }
$tag, $id = $asset.Trim('"').Split(" ")
Write-Host "«ZainScanner Test» from draft $tag"
curl.exe -sSL --fail --retry 3 -H "Authorization: Bearer $env:GH_TOKEN" -H "Accept: application/octet-stream" -o testcopy.exe "https://api.github.com/repos/$env:GITHUB_REPOSITORY/releases/assets/$id"
Install (Resolve-Path official.exe)
Install (Resolve-Path testcopy.exe)
Snapshot | ConvertTo-Json | Set-Content $state
Install (Get-ChildItem setup -Recurse -Filter *Setup*.exe | Select-Object -First 1).FullName
Entries | Select-Object DisplayName, DisplayVersion, InstallLocation | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
if (@(Entries).Count -ne 3) { Write-Error "the three copies are not side by side"; exit 1 }
Compare-Others
$mine = (Entries | Where-Object DisplayName -like "*Cheques*").InstallLocation
"CHEQUES_EXE=$(Join-Path $mine 'ZainScannerChequesTest.exe')" >> $env:GITHUB_ENV
# a printer that writes a PDF file by itself, so the millimetres can be measured
New-Item -ItemType Directory -Force C:\cheque-out | Out-Null
Add-PrinterPort -Name C:\cheque-out\cheque.pdf
Add-Printer -Name ChequePrinter -DriverName "Microsoft Print To PDF" -PortName C:\cheque-out\cheque.pdf
