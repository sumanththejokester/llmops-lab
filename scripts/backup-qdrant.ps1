param([Parameter(Mandatory=$true)][string]$Collection, [Parameter(Mandatory=$true)][string]$OutputDirectory, [string]$QdrantUrl = 'http://127.0.0.1:6333')
$ErrorActionPreference = 'Stop'
$target = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Force -Path $target | Out-Null
$response = Invoke-RestMethod -Method Post -Uri "$QdrantUrl/collections/$Collection/snapshots"
$source = $response.result.name
Invoke-WebRequest -Uri "$QdrantUrl/collections/$Collection/snapshots/$source" -OutFile (Join-Path $target $source) | Out-Null
@{collection=$Collection; snapshot=$source; created_at=(Get-Date).ToUniversalTime().ToString('o')} | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $target "$source.manifest.json")
