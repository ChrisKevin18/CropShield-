Set-Location -LiteralPath $PSScriptRoot
if (Test-Path .dev-deps) {
    $env:PYTHONPATH = "$PSScriptRoot\.dev-deps;$PSScriptRoot\.test-deps;$PSScriptRoot"
}
$env:TF_NUM_INTEROP_THREADS = '2'
$env:TF_NUM_INTRAOP_THREADS = '6'
python local_dashboard.py
