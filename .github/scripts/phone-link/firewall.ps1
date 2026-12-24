# CI only: what does Windows Firewall do when a program in a user's own folder starts listening?
# The "phone" is a container: its packets come in through a network card, so the firewall sees them
# (a program on this same computer would not be filtered).
# -Exe: the program that listens, -Start: script block that starts it and returns the address.
param([string]$Exe, [string]$Url, [string]$Out, [string]$Step)
function Rules { Get-NetFirewallApplicationFilter -Program $Exe -ErrorAction SilentlyContinue | Get-NetFirewallRule |
  ForEach-Object { "   rule: $($_.DisplayName) | $($_.Direction) | $($_.Action) | $($_.Profile) | enabled $($_.Enabled) | $($_.PolicyStoreSource)" } }
function Shot($name) {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  $r = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $b = New-Object System.Drawing.Bitmap $r.Width, $r.Height
  try { ([System.Drawing.Graphics]::FromImage($b)).CopyFromScreen(0, 0, 0, 0, $b.Size); $b.Save("$Out\$name.png") } catch { "no picture: $_" } }
"== $Step"
Shot $Step
$r = Rules; if ($r) { $r } else { "   no rule for this program" }
$code = docker run --rm $env:PHONE_IMAGE curl.exe -s -o NUL -m 8 -w "%{http_code}" $Url
"   phone gets: $code   (200 = page opens, 000 = blocked)"
