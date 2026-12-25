param([switch]$ApplyMigrations, [switch]$FullInfrastructure)
. (Join-Path $PSScriptRoot 'common.ps1')

Write-Section 'LLMOps Lab local setup'
if (-not (Test-Path (Join-Path $RepoRoot '.env'))) {
    Copy-Item (Join-Path $RepoRoot '.env.example') (Join-Path $RepoRoot '.env')
    Write-Host 'Created ignored .env from .env.example.'
}
Assert-Prerequisites
Write-Host "Repository: $RepoRoot"
Write-Host "Virtual environment: OK"
Write-Host "Local .env: present and ignored"

if ($FullInfrastructure) {
    Invoke-Compose @('up', '-d')
    foreach ($port in @(5432, 6333, 6379)) {
        if (-not (Wait-TcpPort '127.0.0.1' $port 30)) { throw "Required local service did not become reachable on port $port." }
    }
    Sync-DatabaseConfiguration | Out-Null
    $env:PYTHONPATH = $RepoRoot
    Invoke-ApplicationPython "from app.core.config import settings; from app.persistence.database import Database; db=Database(settings); assert db.check(), 'PostgreSQL authentication failed'; db.close(); print('postgresql_authentication=ok')"
    if (-not (Test-QdrantReady)) { throw 'Qdrant did not report readiness.' }
    if (-not (Test-RedisReady)) { throw 'Redis did not respond to PING.' }
    Write-Host 'Qdrant readiness: OK'
    Write-Host 'Redis readiness: OK'
} else {
    Write-Host 'Lightweight profile selected; PostgreSQL, Qdrant and Redis were not started.'
}
Write-Host "Groq API key: $(if (Get-LocalEnvValue 'GROQ_API_KEY') {'PRESENT'} else {'MISSING'})"
Write-Host "OpenRouter API key: $(if (Get-LocalEnvValue 'OPENROUTER_API_KEY') {'PRESENT'} else {'MISSING'})"
Write-Host 'Hosted eligibility remains controlled by explicit verification flags; no hosted request is made.'

if ($ApplyMigrations -and -not $FullInfrastructure) {
    Write-Host 'Migrations require -FullInfrastructure so the configured PostgreSQL target is explicit.' -ForegroundColor Yellow
    throw 'Use setup.ps1 -FullInfrastructure -ApplyMigrations for PostgreSQL migrations.'
}
if ($ApplyMigrations) {
    Push-Location $RepoRoot
    try { & $VenvPython '-m' 'alembic' 'upgrade' 'head' } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'Alembic upgrade failed; no fallback backend was used.' }
    Write-Host 'Alembic upgrade: head applied.'
} else {
    Write-Host 'Migrations not applied. Re-run with -ApplyMigrations to upgrade explicitly.' -ForegroundColor Yellow
}
