# Reproduce the APMCM 2026 Problem A results from this package.
#
#   .\reproduce.ps1                 # data check + every stage that does not need training
#   .\reproduce.ps1 -Full           # also train the six ensemble members (GPU, about 1.1 h)
#   .\reproduce.ps1 -Stage 10_tables
#
# Every stage stops the script on the first non-zero exit code and appends its
# output to logs\<stage>.log.  Nothing is written outside this folder.

param(
    [switch]$Full,
    [string]$Stage = "",
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
New-Item -ItemType Directory -Force -Path "logs" | Out-Null

if ($Python -eq "") {
    $candidates = @(
        (Get-Command python -ErrorAction SilentlyContinue).Source
    )
    foreach ($c in $candidates) { if ($c -and (Test-Path $c)) { $Python = $c; break } }
}
if (-not $Python) { throw "No Python found. Pass -Python C:\path\to\python.exe" }

function Run-Stage([string]$name, [string[]]$argv) {
    Write-Host "`n=== $name ===" -ForegroundColor Cyan
    $log = Join-Path "logs" "$name.log"
    # PowerShell 5.1 turns native stderr into terminating errors under Stop;
    # Python emits a harmless UserWarning on stderr, so scope this call to Continue.
    $oldEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $Python @argv 2>&1 | Tee-Object -FilePath $log
    $ErrorActionPreference = $oldEAP
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: $name (exit $LASTEXITCODE). See logs\$name.log" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

$stages = [ordered]@{
    "00_verify_inputs" = @("verify_inputs.py", "--strict")
    "01_build_cache"   = @("code\00a_build_cache.py")
    "02_audit"         = @("code\00b_audit.py")
    "02b_build_pop"   = @("code\00d_build_pop.py")
    "02c_build_dem_hz" = @("code\00c_build_dem.py", "--region", "hengzhou", "--dem", "data\public\DEM")
    "02d_build_dem_train" = @("code\00c_build_dem.py", "--region", "training", "--dem", "data\aux\dem_tiles")
    "03_train"         = @("code\01_p1_train.py", "--variant", "early7", "--seed", "2026", "--epochs", "40")
    "04_eval"          = @("code\08_p1_eval_all.py")
    "05_ensemble"      = @("code\14b_ensemble_v3.py")
    "05b_ensemble_paper" = @("code\14_ensemble.py")
    "06_grading"       = @("code\03_p2_grading.py")
    "07_transfer"      = @("code\04_p3_hengzhou.py")
    "08_exposure"      = @("code\05_p4_exposure.py")
    "09_siting"        = @("code\06_p5_opt.py")
    "10_figures"       = @("code\07_figures.py")
    "11_figures_p1"    = @("code\09_figures_p1p2.py")
    "12_tables"        = @("code\10_tables.py")
    "13_numbers"       = @("code\11_numbers.py")
    "14_ledger"        = @("code\12_ledger.py")
    "15_verify"        = @("code\verify_numbers.py")
}

if ($Stage -ne "") {
    if (-not $stages.Contains($Stage)) { throw "Unknown stage '$Stage'. Known: $($stages.Keys -join ', ')" }
    Run-Stage $Stage $stages[$Stage]
    exit 0
}

# The paper's V3_SIX ensemble is six members: early7 and dual_cross, seeds 2026-2028,
# each trained for up to 40 epochs with early stopping (best epoch 6-38 in the paper).
$trainConfigs = @(
    @("early7", 2026, ""), @("early7", 2027, ""), @("early7", 2028, ""),
    @("dual_concat", 2026, ""), @("dual_concat", 2027, ""), @("dual_concat", 2028, ""),
    @("dual_cross", 2026, ""), @("dual_cross", 2027, ""), @("dual_cross", 2028, ""),
    @("early7", 2026, "_v3"), @("early7", 2027, "_v3"), @("early7", 2028, "_v3"),
    @("dual_cross", 2026, "_v3"), @("dual_cross", 2027, "_v3"), @("dual_cross", 2028, "_v3")
)

foreach ($name in $stages.Keys) {
    if ($name -eq "03_train") {
        if (-not $Full) { Write-Host "skip 03_train (use -Full)" -ForegroundColor DarkGray; continue }
        foreach ($c in $trainConfigs) {
            $suffix = if ($c.Count -ge 3) { $c[2] } else { "" }
            $tag = "$($c[0])_s$($c[1])$suffix"
            if (-not (Test-Path "work\p1_probs_$tag.npz")) {
                if (-not (Test-Path "work\p1_$($tag)_best.pt")) {
                    if ($suffix -eq "_v3") {
                        Run-Stage "03_train_$tag" @("code\01b_p1_train_v2.py", "--variant", $c[0], "--seed", $c[1], "--epochs", "40", "--alpha", "0.7", "--beta", "0.3", "--tag", $tag)
                    } else {
                        Run-Stage "03_train_$tag" @("code\01_p1_train.py", "--variant", $c[0], "--seed", $c[1], "--epochs", "40", "--tag", $tag)
                    }
                }
                Run-Stage "03_eval_$tag" @("code\02_p1_eval.py", "--tag", $tag, "--variant", $c[0])
            } else {
                Write-Host "skip $tag (probabilities already present)" -ForegroundColor DarkGray
            }
        }
        continue
    }
    if ($name -eq "02c_build_dem_hz" -and -not (Test-Path "data\public\DEM")) {
        Write-Host "skip $name (data\public\DEM not present)" -ForegroundColor DarkGray; continue
    }
    if ($name -eq "02d_build_dem_train" -and -not (Test-Path "data\aux\dem_tiles")) {
        Write-Host "skip $name (run code\00e_fetch_dem.py once to fetch the ten training tiles)" -ForegroundColor DarkGray; continue
    }
    if ($name -in @("04_eval", "05_ensemble", "05b_ensemble_paper", "06_grading", "07_transfer", "08_exposure", "09_siting", "10_figures") -and -not $Full) {
        $ck = Get-ChildItem "work\*.pt" -ErrorAction SilentlyContinue
        if (-not $ck) { Write-Host "skip $name (no checkpoints in work\; use -Full)" -ForegroundColor DarkGray; continue }
    }
    if ($name -eq "11_figures_p1" -and -not (Test-Path "work\train_sar1_s2026.jsonl")) {
        Write-Host "skip 11_figures_p1 (training log jsonl not present in this package; use the shipped figures/)" -ForegroundColor DarkGray
        continue
    }
    Run-Stage $name $stages[$name]
}

Write-Host "`nAll requested stages finished." -ForegroundColor Green
