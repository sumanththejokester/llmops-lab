param([Parameter(Mandatory=$true)][string]$OutputDirectory, [string]$DatabaseUrl = $env:LLMOPS_DATABASE_URL)
$ErrorActionPreference = 'Stop'
if (-not $DatabaseUrl) { throw 'Provide -DatabaseUrl or LLMOPS_DATABASE_URL.' }
$target = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Force -Path $target | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$dump = Join-Path $target "llmops-$stamp.dump"
& pg_dump --format=custom --file=$dump $DatabaseUrl
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed with exit code $LASTEXITCODE" }
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $dump).Hash
$revision = (& alembic current 2>$null | Out-String).Trim()
@{ application_version=$(if ($env:LLMOPS_APPLICATION_VERSION) {$env:LLMOPS_APPLICATION_VERSION} else {'unknown'}); backup=$dump; sha256=$hash; schema_revision=$revision; created_at=(Get-Date).ToUniversalTime().ToString('o') } | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 (Join-Path $target "$stamp.manifest.json")
Write-Output $dump
