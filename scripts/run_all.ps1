# Build and run all Backoff-enabled Pure ALOHA, Slotted ALOHA & CSMA/CD simulations, then plot S vs G.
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

$env:MSYSTEM = "CLANG64"

Write-Host "=== [1/3] Generating Makefile and compiling csmacd_aloha.exe ===" -ForegroundColor Cyan
$BuildScript = @"
set -euo pipefail
export OMNETPP_ROOT="$OmnetRootMsys"
export PATH="`$OMNETPP_ROOT/bin:/clang64/bin:/usr/bin:`$PATH"
export OMNETPP_CONFIGFILE="`$OMNETPP_ROOT/Makefile.inc"
cd "$ProjectMsys"
opp_makemake -f --deep -o csmacd_aloha -Isrc -X simulations -X scripts -X goal -X figures
make -j4 MODE=release
"@
($BuildScript -replace "`r", "") | & $BashExe -l -s
if ($LASTEXITCODE -ne 0) {
    throw "Build failed with exit code $LASTEXITCODE"
}

Write-Host "=== [2/3] Running OMNeT++ Cmdenv parameter sweeps (Backoff ON) ===" -ForegroundColor Cyan
$ResultsDir = Join-Path $ProjectRoot "simulations\results"
if (Test-Path $ResultsDir) {
    Remove-Item -Path (Join-Path $ResultsDir "*") -Force -ErrorAction SilentlyContinue
}
else {
    New-Item -ItemType Directory -Path $ResultsDir -Force | Out-Null
}

$Configs = @(
    "PureAloha_Main",
    "SlottedAloha_Main",
    "CsmaCd_Main",
    "PureAloha_CompareN",
    "SlottedAloha_CompareN",
    "CsmaCd_CompareN"
)

foreach ($cfg in $Configs) {
    Write-Host "  -> Running config: $cfg" -ForegroundColor Yellow
    $RunScript = @"
set -euo pipefail
export OMNETPP_ROOT="$OmnetRootMsys"
export PATH="`$OMNETPP_ROOT/bin:/clang64/bin:/usr/bin:`$PATH"
cd "$ProjectMsys"
./csmacd_aloha.exe -u Cmdenv -n src:simulations -f simulations/omnetpp.ini -c $cfg
"@
    ($RunScript -replace "`r", "") | & $BashExe -l -s
    if ($LASTEXITCODE -ne 0) {
        throw "Simulation config $cfg failed with exit code $LASTEXITCODE"
    }
}

Write-Host "=== [3/3] Plotting 3-protocol S vs G figures and verifying results ===" -ForegroundColor Cyan
Push-Location $ProjectRoot
try {
    python scripts/plot_results.py
    if ($LASTEXITCODE -ne 0) {
        throw "Plotting/verification script failed with exit code $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}

Write-Host "=== Done! Figures saved under figures/ ===" -ForegroundColor Green
