# Build and run all Backoff-enabled Pure ALOHA, Slotted ALOHA & CSMA/CD simulations into simulations/results_beb10_4.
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

Write-Host "=== [1/2] Generating Makefile and compiling csmacd_aloha.exe ===" -ForegroundColor Cyan
$BuildScript = @"
set -euo pipefail
export OMNETPP_ROOT="$OmnetRootMsys"
export PATH="`$OMNETPP_ROOT/bin:/clang64/bin:/usr/bin:`$PATH"
export OMNETPP_CONFIGFILE="`$OMNETPP_ROOT/Makefile.inc"
cd "$ProjectMsys"
opp_makemake -f --deep -o csmacd_aloha -Isrc -X simulations -X scripts -X goal -X figures -X doc -X backup_truoc_dong_bo
make -j4 MODE=release
"@
($BuildScript -replace "`r", "") | & $BashExe -l -s
if ($LASTEXITCODE -ne 0) {
    throw "Build failed with exit code $LASTEXITCODE"
}

Write-Host "=== [2/2] Running OMNeT++ Cmdenv parameter sweeps (Backoff ON) ===" -ForegroundColor Cyan
$ResultsDir = Join-Path $ProjectRoot "simulations\results_beb10_4"
if (Test-Path (Join-Path $ResultsDir "*.sca")) {
    # Never delete or mix with earlier results
    throw "Results already exist in $ResultsDir. Move them elsewhere before running again."
}
New-Item -ItemType Directory -Path $ResultsDir -Force | Out-Null

$Configs = @(
    "PureAloha_Main", "SlottedAloha_Main", "CsmaCd_Main",
    "PureAloha_CompareN", "SlottedAloha_CompareN", "CsmaCd_CompareN",
    "CsmaCd_CompareA", "CsmaCd_CompareBEB", "CsmaCd_TheoryRefA",
    "CsmaCd_Stability",
    "PureAloha_Demo", "SlottedAloha_Demo", "CsmaCd_Demo"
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

Write-Host "=== Done! Results saved under simulations/results_beb10_4/ ===" -ForegroundColor Green
