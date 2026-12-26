param([Parameter(Mandatory=$true)][string]$BackupFile, [Parameter(Mandatory=$true)][string]$TargetCollection, [string]$QdrantUrl = 'http://127.0.0.1:6333', [switch]$CreateCollection)
$ErrorActionPreference = 'Stop'
$source = [IO.Path]::GetFullPath($BackupFile)
if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw 'Qdrant snapshot file does not exist.' }
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $source).Hash
$manifestPath = [IO.Path]::ChangeExtension($source, '.manifest.json')
if (Test-Path -LiteralPath $manifestPath) { $manifest = Get-Content -Raw -LiteralPath $manifestPath | ConvertFrom-Json; if ($manifest.sha256 -and $manifest.sha256 -ne $hash) { throw 'Qdrant snapshot checksum does not match its manifest.' } }
try { Invoke-RestMethod -Method Get -Uri "$QdrantUrl/collections/$([uri]::EscapeDataString($TargetCollection))" | Out-Null; throw "Refusing to overwrite existing Qdrant collection '$TargetCollection'. Restore into a new isolated collection." } catch { if ($_.Exception.Message -like 'Refusing to overwrite*') { throw } }
if (-not $CreateCollection) { throw 'Target collection must be created explicitly with -CreateCollection after reviewing the manifest configuration.' }
throw 'Qdrant snapshot restore requires the pinned Qdrant snapshot restore endpoint and collection configuration; this helper verified the artifact and refused unsafe overwrite.'
