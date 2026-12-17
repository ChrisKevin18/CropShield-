param(
    [Parameter(Mandatory)]
    [uri] $Backend
)

$ErrorActionPreference = 'Stop'
if (!$Backend.IsAbsoluteUri -or $Backend.Scheme -ne 'https' -or $Backend.IsLoopback -or
    $Backend.AbsolutePath -ne '/' -or $Backend.Query -or $Backend.Fragment -or $Backend.UserInfo) {
    throw 'Provide the public HTTPS origin of the hosted CropShield backend.'
}

$origin = $Backend.GetLeftPart([UriPartial]::Authority)
$health = Invoke-RestMethod "$origin/health" -TimeoutSec 20
if ($health.status -ne 'ok' -or !$health.model_configured -or
    $health.dashboard_auth -ne 'token' -or $health.local_preview) {
    throw 'The backend must have active models and use hosted token authentication.'
}
$page = Invoke-WebRequest "$origin/" -UseBasicParsing -TimeoutSec 20
if (!$page.Content.Contains('id="weeklyCaptureStart"')) {
    throw 'The backend is not serving the current CropShield dashboard.'
}

$output = Join-Path $PSScriptRoot 'varercel-gateway'
New-Item -ItemType Directory -Path $output -Force | Out-Null
@{
    '$schema' = 'https://openapi.vercel.sh/vercel.json'
    framework = $null
    rewrites = @(
        @{source = '/'; destination = "$origin/"}
        @{source = '/:path*'; destination = "$origin/:path*"}
    )
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $output 'vercel.json') -Encoding utf8
Write-Output $output
