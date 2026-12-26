param([Parameter(Mandatory=$true)][string]$BackupFile, [Parameter(Mandatory=$true)][string]$TargetDatabaseUrl)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $BackupFile -PathType Leaf)) { throw 'Backup file does not exist.' }
$targetName = ([uri]$TargetDatabaseUrl).AbsolutePath.Trim('/').Split('/')[-1]
if ($targetName -notmatch '(^|[-_])restore([-_]|$)|phase56') { throw 'Refusing restore: target database name must explicitly identify an isolated phase56/restore database.' }
$manifestPath = Join-Path (Split-Path -Parent ([IO.Path]::GetFullPath($BackupFile))) (([IO.Path]::GetFileNameWithoutExtension($BackupFile)) + '.manifest.json')
if (Test-Path -LiteralPath $manifestPath) { $manifest = Get-Content -Raw -LiteralPath $manifestPath | ConvertFrom-Json; if ($manifest.sha256 -and $manifest.sha256 -ne (Get-FileHash -Algorithm SHA256 -LiteralPath $BackupFile).Hash) { throw 'PostgreSQL backup checksum does not match its manifest.' } }
& pg_restore --clean --if-exists --no-owner --dbname=$TargetDatabaseUrl $BackupFile
if ($LASTEXITCODE -ne 0) { throw "pg_restore failed with exit code $LASTEXITCODE" }
Write-Output 'Restore completed into the explicitly supplied target database.'
