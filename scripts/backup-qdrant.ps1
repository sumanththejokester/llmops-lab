param([Parameter(Mandatory=$true)][string]$Collection, [Parameter(Mandatory=$true)][string]$OutputDirectory, [string]$QdrantUrl = 'http://127.0.0.1:6333')
$ErrorActionPreference = 'Stop'
$target = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Force -Path $target | Out-Null
$response = Invoke-RestMethod -Method Post -Uri "$QdrantUrl/collections/$Collection/snapshots"
$source = $response.result.name
$snapshotPath = Join-Path $target $source
Invoke-WebRequest -Uri "$QdrantUrl/collections/$Collection/snapshots/$source" -OutFile $snapshotPath | Out-Null
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $snapshotPath).Hash
$collectionInfo = Invoke-RestMethod -Method Get -Uri "$QdrantUrl/collections/$Collection"
@{application_version=$(if ($env:LLMOPS_APPLICATION_VERSION) {$env:LLMOPS_APPLICATION_VERSION} else {'unknown'}); schema_revision=$(if ($env:LLMOPS_SCHEMA_REVISION) {$env:LLMOPS_SCHEMA_REVISION} else {'unknown'}); collection=$Collection; snapshot=$source; sha256=$hash; collection_configuration=$collectionInfo.result.config; created_at=(Get-Date).ToUniversalTime().ToString('o')} | ConvertTo-Json -Depth 20 | Set-Content -Encoding utf8 (Join-Path $target "$source.manifest.json")
