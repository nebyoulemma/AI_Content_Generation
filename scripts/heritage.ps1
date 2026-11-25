<#
.SYNOPSIS
Windows PowerShell task runner equivalent to Makefile commands for The Heritage Short.

.EXAMPLE
.\scripts\heritage.ps1 film
.\scripts\heritage.ps1 shot -Shot 4
.\scripts\heritage.ps1 narration -Force
#>
param(
    [Parameter(Position = 0)]
    [ValidateSet("setup", "validate", "smoke-test", "compare-voices", "narration", "radio-cut", "keyframes", "shots", "music", "film", "shot", "report", "clean-cache", "test", "help")]
    [string]$Command = "help",
    [string]$Storyboard = "",
    [int]$Shot = 0,
    [switch]$Force,
    [switch]$Draft
)

$ErrorActionPreference = "Stop"

if ($Command -eq "help") {
    Write-Host "Available commands:"
    Write-Host "  .\scripts\heritage.ps1 setup          - Create directories and validate environment"
    Write-Host "  .\scripts\heritage.ps1 validate       - Validate storyboard.json and FFmpeg"
    Write-Host "  .\scripts\heritage.ps1 smoke-test     - Test Gemini, Cloudflare, Kaggle, FFmpeg"
    Write-Host "  .\scripts\heritage.ps1 narration      - Generate Amharic narration WAVs and timing"
    Write-Host "  .\scripts\heritage.ps1 radio-cut      - Build audio + subtitle prototype"
    Write-Host "  .\scripts\heritage.ps1 keyframes      - Generate character ref and 9 keyframes"
    Write-Host "  .\scripts\heritage.ps1 shots          - Render 9 moving shots (Wan or Ken Burns)"
    Write-Host "  .\scripts\heritage.ps1 music          - Generate 3 instrumental candidates"
    Write-Host "  .\scripts\heritage.ps1 film           - Run complete end-to-end film pipeline"
    Write-Host "  .\scripts\heritage.ps1 shot -Shot 4   - Regenerate single shot keyframe & motion"
    Write-Host "  .\scripts\heritage.ps1 test           - Run automated pytest suite"
    Write-Host "  .\scripts\heritage.ps1 report         - Summarize runs.jsonl and exports"
    Write-Host "  .\scripts\heritage.ps1 clean-cache    - Clear content-hash cache manifests"
    exit 0
}

if ($Command -eq "test") {
    uv run pytest -v
    exit $LASTEXITCODE
}

$extra = @()
if ($Storyboard -ne "") { $extra += "--storyboard", $Storyboard }
if ($Shot -gt 0) { $extra += "--shot", $Shot }
if ($Force) { $extra += "--force" }
if ($Draft) { $extra += "--draft" }

if ($Command -eq "shot") {
    if ($Shot -le 0) {
        Write-Error "Please specify -Shot <1..9>, e.g.: .\scripts\heritage.ps1 shot -Shot 4"
        exit 1
    }
    uv run python -m pipeline.cli keyframes --shot $Shot @extra
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    uv run python -m pipeline.cli shots --shot $Shot @extra
    exit $LASTEXITCODE
}

uv run python -m pipeline.cli $Command @extra
exit $LASTEXITCODE
