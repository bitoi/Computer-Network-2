# Launch OMNeT++ 6.4.0 Qtenv GUI for the csmacd_aloha simulation.
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts/launch_qtenv.ps1
#   powershell -ExecutionPolicy Bypass -File scripts/launch_qtenv.ps1 -Config CsmaCd_Demo
param(
    [string]$Config = ""
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$OmnetRootWin = "D:\Apps\omnetpp-6.4.0-windows-x86_64\omnetpp-6.4.0"
$BashExe = Join-Path $OmnetRootWin "tools\win32.x86_64\usr\bin\bash.exe"

if (-not (Test-Path $BashExe)) {
    throw "OMNeT++ MSYS2 bash not found at: $BashExe"
}

$OmnetRootMsys = "/d/Apps/omnetpp-6.4.0-windows-x86_64/omnetpp-6.4.0"
$ProjectDrive = $ProjectRoot.Substring(0, 1).ToLower()
$ProjectRest = $ProjectRoot.Substring(2).Replace("\", "/")
$ProjectMsys = "/$ProjectDrive$ProjectRest"

$ConfigArg = if ([string]::IsNullOrWhiteSpace($Config)) { "" } else { "-c `"$Config`"" }

$env:MSYSTEM = "CLANG64"

$LaunchScript = @"
set -eo pipefail
cd "$ProjectMsys"
source "$OmnetRootMsys/setenv"
./csmacd_aloha.exe -u Qtenv -n src:simulations -f simulations/omnetpp.ini $ConfigArg
"@

($LaunchScript -replace "`r", "") | & $BashExe -l -s
exit $LASTEXITCODE
