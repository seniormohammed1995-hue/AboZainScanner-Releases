# Does the installed app survive opening a PDF? Installs $Setup, opens a made-up PDF twice (as the first
# file of a new start, with --view like a double click, then handed to a copy that is already open), and prints ALIVE or CRASHED.
param([Parameter(Mandatory)][string]$Setup, [Parameter(Mandatory)][string]$Pdf, [string]$Label = "", [string]$Dir = "C:\zs-open")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$UIA = [System.Windows.Automation.AutomationElement]
function Tabs($id) {   # proves the file really opened: its name is on a tab
  $mine = New-Object System.Windows.Automation.PropertyCondition($UIA::ProcessIdProperty, $id)
  $names = foreach ($w in $UIA::RootElement.FindAll("Children", $mine)) {
    $w.FindAll("Descendants", [System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object { $_.Current.Name } }
  Write-Host "OPEN $Label file tab on screen: $([bool]($names -match 'sample'))"
}
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
$p = Start-Process -FilePath (Resolve-Path $Setup) -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=$Dir" -PassThru; $null = $p.Handle
if (-not $p.WaitForExit(240000) -or $p.ExitCode) { Write-Error "setup failed"; exit 1 }
Start-Sleep -Seconds 12
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$exe = "$Dir\AboZainScanner.exe"
$app = Start-Process -FilePath $exe -PassThru; $null = $app.Handle
Start-Sleep -Seconds 15; $app.Refresh()
Write-Host "OPEN $Label empty window: $(if ($app.HasExited) { "CRASHED code $($app.ExitCode)" } else { 'ALIVE' })"
$second = Start-Process -FilePath $exe -ArgumentList "--view", "`"$Pdf`"" -PassThru; $null = $second.Handle
Start-Sleep -Seconds 12; $app.Refresh()
Tabs $app.Id
$handed = if ($app.HasExited) { "CRASHED code 0x{0:X}" -f $app.ExitCode } else { "ALIVE '$($app.MainWindowTitle)'" }
Write-Host "OPEN $Label PDF given to the open window: $handed"
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$app = Start-Process -FilePath $exe -ArgumentList "--view", "`"$Pdf`"" -PassThru; $null = $app.Handle
Start-Sleep -Seconds 20; $app.Refresh()
Tabs $app.Id
$first = if ($app.HasExited) { "CRASHED code 0x{0:X}" -f $app.ExitCode } else { "ALIVE '$($app.MainWindowTitle)'" }
Write-Host "OPEN $Label PDF by double click: $first"
Get-Content "$env:LOCALAPPDATA\AboZain Scanner\logs\crash.log" -Tail 14 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "crash: $_" }
Remove-Item "$env:LOCALAPPDATA\AboZain Scanner\logs\crash.log" -ErrorAction SilentlyContinue
Get-Process AboZainScanner -ErrorAction SilentlyContinue | Stop-Process -Force
