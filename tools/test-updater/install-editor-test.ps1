# ZainScanner Editor Test: installs or updates the newest private draft "editor-<n>".
# Small update when it can: only the files that changed since the installed build (patch zip
# made by CI), checked file by file; otherwise the full installer. Asks before every download.
# Separate copy: own AppId/folder/shortcut. NEVER touches ZainScanner or ZainScanner Test.
# Needs gh CLI signed in as the repo owner (drafts are private) + curl.exe.
param([switch]$Force)
$ErrorActionPreference = "Stop"
$Repo  = "seniormohammed1995-hue/AboZainScanner-Releases"
$Stem  = "ZainScannerEditorTest"
$AppId = "{5C1E8D27-93A4-4F60-B2D8-E61A7C04F9B3}_is1"   # Editor Test copy only
$Cache = Join-Path $env:LOCALAPPDATA "ZainScannerEditorTest-installer"
$State = Join-Path $Cache "installed-build.txt"
Add-Type -AssemblyName System.Windows.Forms
$Rtl = [System.Windows.Forms.MessageBoxOptions]::RtlReading -bor [System.Windows.Forms.MessageBoxOptions]::RightAlign
$Title = "زين سكانر - تجربة المحرر"
function Ask($t) { ([System.Windows.Forms.MessageBox]::Show($t, $Title, "YesNo", "Question", "Button1", $Rtl)) -eq "Yes" }
function Say($t) { [System.Windows.Forms.MessageBox]::Show($t, $Title, "OK", "Information", "Button1", $Rtl) | Out-Null }
function MB($b) { "{0:N1}" -f ($b / 1MB) }

function Find-Install {
  foreach ($root in "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall",
                    "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall") {
    $k = Join-Path $root $AppId
    if (Test-Path $k) { $p = Get-ItemProperty $k; if ($p.DisplayName -like "*Editor Test*") { return $p } }
  }
  return $null
}

function Get-Asset($a) {
  New-Item -ItemType Directory -Force $Cache | Out-Null
  $dest = Join-Path $Cache $a.name
  if ((Test-Path $dest) -and (Get-Item $dest).Length -eq $a.size) { return $dest }
  $tok = (gh auth token).Trim()
  for ($i = 1; $i -le 5; $i++) {
    & curl.exe -L --fail -C - --retry 3 -H "Authorization: Bearer $tok" -H "Accept: application/octet-stream" `
      -o $dest "https://api.github.com/repos/$Repo/releases/assets/$($a.id)"
    if ((Test-Path $dest) -and (Get-Item $dest).Length -eq $a.size) { return $dest }
    Start-Sleep -Seconds 3
  }
  throw "التحميل ما خلصش. دوس الملف تاني وهيكمّل من مكان ما وقف."
}

function Test-Files($listPath, $dir) {
  $want = (Get-Content $listPath -Raw -Encoding utf8 | ConvertFrom-Json).files
  foreach ($prop in $want.PSObject.Properties) {
    $path = Join-Path $dir ($prop.Name -replace '/', '\')
    if (-not (Test-Path -LiteralPath $path)) { return $false }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLower() -ne $prop.Value) { return $false }
  }
  return $true
}

function Install-Patch($zipAsset, $listAsset, $dir) {
  $zip = Get-Asset $zipAsset
  $list = Get-Asset $listAsset
  $tmp = Join-Path $env:TEMP ("zain-editor-patch-" + [guid]::NewGuid().ToString("N"))
  try {
    Expand-Archive -Path $zip -DestinationPath $tmp
    $info = Get-Content (Join-Path $tmp "patch.json") -Raw | ConvertFrom-Json
    Get-Process $Stem -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 1
    foreach ($f in $info.deleted) { Remove-Item -Force -LiteralPath (Join-Path $dir $f) -ErrorAction SilentlyContinue }
    $src = Join-Path $tmp "files"
    if (Test-Path $src) {
      Get-ChildItem -Recurse -File $src | ForEach-Object {
        $to = Join-Path $dir $_.FullName.Substring($src.Length + 1)
        New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
        Copy-Item -Force -LiteralPath $_.FullName -Destination $to
      }
    }
    return (Test-Files $list $dir)
  } finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
}

try {
  $all = gh api "repos/$Repo/releases?per_page=50" | ConvertFrom-Json
  $rels = $all | Where-Object { $_.draft -and $_.tag_name -like "editor-*" } | Sort-Object { [datetime]$_.created_at } -Descending
  $rel = $rels | Where-Object { $_.assets | Where-Object { $_.name -like "$Stem-Setup-*.exe" } } | Select-Object -First 1
  if (-not $rel) { Say "النسخة لسه ما اتبنتش. جرّب تاني بعد شوية."; exit }
  $a = $rel.assets | Where-Object { $_.name -like "$Stem-Setup-*.exe" } | Select-Object -First 1
  $installed = Find-Install
  $last = if (Test-Path $State) { (Get-Content $State -Raw).Trim() } else { "" }
  if ($installed -and $last -eq $a.name -and -not $Force) {
    $exe = Join-Path $installed.InstallLocation "$Stem.exe"
    if (Test-Path $exe) { Start-Process $exe }
    Say "عندك آخر نسخة بالفعل. فتحتهالك."
    exit
  }
  $done = $false
  if ($installed -and $installed.InstallLocation) {
    # which build is installed: the saved name, else the build whose file list matches the disk
    $from = $null
    if ($last -match '-([0-9a-f]{7,})\.exe$') { $from = $Matches[1] }
    if (-not $from) {
      foreach ($r in $rels | Where-Object { $_.id -ne $rel.id }) {
        $l = $r.assets | Where-Object { $_.name -like "$Stem-files-*.json" } | Select-Object -First 1
        if ($l -and (Test-Files (Get-Asset $l) $installed.InstallLocation)) {
          if ($l.name -match '-files-([0-9a-f]{7,})\.json$') { $from = $Matches[1] }
          break
        }
      }
    }
    $patch = if ($from) { $rel.assets | Where-Object { $_.name -like "$Stem-patch-$from-to-*.zip" } | Select-Object -First 1 }
    $list = $rel.assets | Where-Object { $_.name -like "$Stem-files-*.json" } | Select-Object -First 1
    if ($patch -and $list) {
      if (-not (Ask ("فيه نسخة جديدة من تجربة المحرر.`n`nتحديث صغير: {0} ميجا بس (بدل {1} ميجا).`n`nأحمّلها دلوقتي؟" -f (MB $patch.size), (MB $a.size)))) { exit }
      $done = Install-Patch $patch $list $installed.InstallLocation
    }
  }
  if (-not $done) {
    if (-not (Ask ("هينزل نسخة تجربة المحرر كاملة ({0} ميجا) ويتثبت جنب النسختين التانيين من غير ما يلمسهم. نكمّل؟" -f (MB $a.size)))) { exit }
    $dest = Get-Asset $a
    Get-Process $Stem -ErrorAction SilentlyContinue | Stop-Process -Force
    # desktop shortcut only: no right-click entries, no PDF viewer association
    $p = Start-Process -FilePath $dest -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /TASKS="desktopicon"' -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "التثبيت وقف (كود $($p.ExitCode))." }
  }
  Set-Content -Path $State -Value $a.name -Encoding utf8
  Get-ChildItem $Cache -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -ne "installed-build.txt" -and $rel.assets.name -notcontains $_.Name } | Remove-Item -Force -ErrorAction SilentlyContinue
  $now = Find-Install
  $exe = if ($now -and $now.InstallLocation) { Join-Path $now.InstallLocation "$Stem.exe" } else { Join-Path $env:LOCALAPPDATA "Programs\ZainScanner Editor Test\$Stem.exe" }
  if (Test-Path $exe) { Start-Process $exe }
} catch { Say ("حصلت مشكلة: " + $_.Exception.Message) }
