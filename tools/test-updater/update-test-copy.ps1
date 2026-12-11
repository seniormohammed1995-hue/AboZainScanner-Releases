# ZainScanner Test updater v2: asks before downloading, resumes cut downloads, downloads only the changed files when it can.
# Installs the newest PRIVATE test build (draft release test-<n> in AboZainScanner-Releases).
# NEVER touches the official ZainScanner (different AppId, folder and exe).
# Needs: gh CLI signed in as the repo owner (drafts are only visible to him) + curl.exe (Windows 10/11).
param([switch]$Force)
$ErrorActionPreference = "Stop"
$Repo   = "seniormohammed1995-hue/AboZainScanner-Releases"
$TestId = "{B7D3C2A9-41F6-4E8B-9C5A-7E2D1F0A3B64}_is1"   # test edition only
$Home2  = Join-Path $env:LOCALAPPDATA "ZainScannerTest-updater"
$Cache  = Join-Path $Home2 "downloads"
$State  = Join-Path $Home2 "last-test-build.txt"
$OldState = Join-Path $env:LOCALAPPDATA "ZainScanner Test\last-test-build.txt"

function Find-TestInstall {
  foreach ($root in "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall",
                    "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall",
                    "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall") {
    $k = Join-Path $root $TestId
    if (Test-Path $k) {
      $p = Get-ItemProperty $k
      if ($p.DisplayName -like "*Test*") { return $p }   # safety: only the TEST copy
    }
  }
  return $null
}

function MB($bytes) { "{0:N1}" -f ($bytes / 1MB) }

# download with progress; a cut download continues where it stopped next time (-C -)
function Get-Asset($asset) {
  New-Item -ItemType Directory -Force $Cache | Out-Null
  $dest = Join-Path $Cache $asset.name
  if ((Test-Path $dest) -and (Get-Item $dest).Length -eq $asset.size) { return $dest }   # already here
  $tok = (gh auth token).Trim()
  for ($try = 1; $try -le 5; $try++) {
    & curl.exe -L --fail -C - --retry 3 -H "Authorization: Bearer $tok" -H "Accept: application/octet-stream" `
      -o $dest "https://api.github.com/repos/$Repo/releases/assets/$($asset.id)"
    if ((Test-Path $dest) -and (Get-Item $dest).Length -eq $asset.size) { return $dest }
    Write-Host "النت فصل، بكمّل من مكان ما وقف ($try)..." -ForegroundColor Yellow
    Start-Sleep -Seconds 3
  }
  throw "التحميل ما خلصش. دوس الاختصار تاني وهيكمّل من مكان ما وقف."
}

function Ask($text) {
  $a = Read-Host "$text  (y = أيوه / n = لأ)"
  return ($a -match '^(y|yes|ا|اه|أيوه|ايوه|نعم)$')
}

function Install-Full($asset, $installed) {
  $setup = Get-Asset $asset
  Get-Process ZainScannerTest -ErrorAction SilentlyContinue | Stop-Process -Force
  if ($installed) {
    Write-Host "بشيل النسخة التجريبية القديمة..." -ForegroundColor Cyan
    $un = ($installed.UninstallString -replace '"', '')
    if ($un -notlike "*ZainScanner Test*") { throw "مسار الإزالة مش للنسخة التجريبية: $un" }
    Start-Process -FilePath $un -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait
    Start-Sleep -Seconds 2
  }
  Write-Host "بسطّب الجديدة..." -ForegroundColor Cyan
  $p = Start-Process -FilePath $setup -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER" -Wait -PassThru
  if ($p.ExitCode -ne 0) { throw "التسطيب رجّع خطأ $($p.ExitCode)" }
}

# true when every file of a build's list is on disk with the same content
function Test-Files($listPath, $installDir) {
  $want = (Get-Content $listPath -Raw -Encoding utf8 | ConvertFrom-Json).files
  foreach ($prop in $want.PSObject.Properties) {
    $path = Join-Path $installDir ($prop.Name -replace '/', '\')
    if (-not (Test-Path -LiteralPath $path)) { return $false }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLower() -ne $prop.Value) { return $false }
  }
  return $true
}

# small update: only the files that changed since the installed build; checked file by file
function Install-Patch($patchAsset, $listAsset, $installDir) {
  $zip  = Get-Asset $patchAsset
  $list = Get-Asset $listAsset
  $tmp = Join-Path $env:TEMP ("zain-patch-" + [guid]::NewGuid().ToString("N"))
  try {
    Expand-Archive -Path $zip -DestinationPath $tmp
    $info = Get-Content (Join-Path $tmp "patch.json") -Raw | ConvertFrom-Json
    Get-Process ZainScannerTest -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 1
    foreach ($f in $info.deleted) { Remove-Item -Force -LiteralPath (Join-Path $installDir $f) -ErrorAction SilentlyContinue }
    $src = Join-Path $tmp "files"
    if (Test-Path $src) {
      Get-ChildItem -Recurse -File $src | ForEach-Object {
        $rel = $_.FullName.Substring($src.Length + 1)
        $to = Join-Path $installDir $rel
        New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
        Copy-Item -Force -LiteralPath $_.FullName -Destination $to
      }
    }
    Write-Host "براجع الملفات..." -ForegroundColor Cyan
    return (Test-Files $list $installDir)
  } finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
  }
}

try {
  New-Item -ItemType Directory -Force $Home2 | Out-Null
  if (-not (Test-Path $State) -and (Test-Path $OldState)) { Copy-Item $OldState $State }

  Write-Host "بدور على آخر نسخة تجريبية..." -ForegroundColor Cyan
  $rels = gh api "repos/$Repo/releases?per_page=50" | ConvertFrom-Json
  $rel = $rels | Where-Object { $_.draft -and $_.tag_name -like "test-*" -and
                                ($_.assets | Where-Object { $_.name -like "ZainScannerTest-Setup-*.exe" }) } |
         Sort-Object { [datetime]$_.created_at } -Descending | Select-Object -First 1
  if (-not $rel) { throw "مفيش نسخة تجريبية للويندوز على GitHub لسه." }
  $setupAsset = $rel.assets | Where-Object { $_.name -like "ZainScannerTest-Setup-*.exe" } | Select-Object -First 1
  Write-Host ("آخر نسخة: {0}  ({1})" -f $setupAsset.name, $rel.tag_name)

  $installed = Find-TestInstall
  $last = if (Test-Path $State) { (Get-Content $State -Raw).Trim() } else { "" }
  if ($installed -and $last -eq $setupAsset.name -and -not $Force) {
    Write-Host "دي نفس النسخة المتسطبة عندك. مفيش تحميل، بفتحها." -ForegroundColor Green
  } else {
    # small patch from the installed build, when CI made one
    $patch = $null; $listAsset = $null
    if ($installed -and $last -match '-([0-9a-f]{7,})\.exe$') {
      $from = $Matches[1]
      $patch = $rel.assets | Where-Object { $_.name -like "ZainScannerTest-patch-$from-to-*.zip" } | Select-Object -First 1
      $listAsset = $rel.assets | Where-Object { $_.name -like "ZainScannerTest-files-*.json" } | Select-Object -First 1
    }
    $done = $false
    if ($patch -and $listAsset -and $installed.InstallLocation) {
      # the patch only fits if the installed files are exactly the build it starts from
      $fromList = $rels | ForEach-Object { $_.assets } | Where-Object { $_.name -eq "ZainScannerTest-files-$from.json" } | Select-Object -First 1
      if (-not $fromList -or -not (Test-Files (Get-Asset $fromList) $installed.InstallLocation)) { $patch = $null }
    }
    if ($patch -and $listAsset -and $installed.InstallLocation) {
      if (-not (Ask ("تحديث صغير: {0} ميجا بس (بدل {1} ميجا). أحمّل؟" -f (MB $patch.size), (MB $setupAsset.size)))) { throw "تمام، مفيش تحميل." }
      $done = Install-Patch $patch $listAsset $installed.InstallLocation
      if (-not $done) { Write-Host "التحديث الصغير ما ركبش مظبوط، هنزّل النسخة كاملة." -ForegroundColor Yellow }
    }
    if (-not $done) {
      if (-not (Ask ("النسخة كاملة: {0} ميجا. أحمّل؟" -f (MB $setupAsset.size)))) { throw "تمام، مفيش تحميل." }
      Install-Full $setupAsset $installed
    }
    Set-Content -Path $State -Value $setupAsset.name -Encoding utf8
    # keep the cache small: only files of the build that is now installed
    Get-ChildItem $Cache -File -ErrorAction SilentlyContinue |
      Where-Object { $rel.assets.name -notcontains $_.Name } | Remove-Item -Force -ErrorAction SilentlyContinue
  }

  $now = Find-TestInstall
  $exe = if ($now -and $now.InstallLocation) { Join-Path $now.InstallLocation "ZainScannerTest.exe" } else { "" }
  if (-not $exe -or -not (Test-Path $exe)) { $exe = Join-Path $env:LOCALAPPDATA "Programs\ZainScanner Test\ZainScannerTest.exe" }
  Write-Host "تمام. بفتح زين سكانر التجريبي." -ForegroundColor Green
  Start-Process $exe
  Start-Sleep -Seconds 2
} catch {
  Write-Host ($_.Exception.Message) -ForegroundColor Red
  Read-Host "دوس Enter للقفل"
}
