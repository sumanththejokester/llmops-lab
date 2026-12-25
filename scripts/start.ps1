param([switch]$SkipMigrations)
. (Join-Path $PSScriptRoot 'common.ps1')

Write-Section 'LLMOps Lab startup'
Assert-Prerequisites
if ($SkipMigrations) { & (Join-Path $PSScriptRoot 'setup.ps1') -FullInfrastructure } else { & (Join-Path $PSScriptRoot 'setup.ps1') -FullInfrastructure -ApplyMigrations }
if ($LASTEXITCODE -ne 0) { throw 'Setup failed; application processes were not started.' }
$ollamaAvailable = Test-TcpPort '127.0.0.1' 11434
if ($ollamaAvailable) { Write-Host 'Ollama: available; existing service reused.' } else { Write-Host 'Ollama: unavailable; local model operations will be unavailable.' -ForegroundColor Yellow }

$env:PYTHONPATH = $RepoRoot
if (-not (Test-HttpEndpoint 'http://127.0.0.1:8000/health/live')) {
    Start-ManagedProcess 'api' @('-m','uvicorn','app.api.main:app','--host','127.0.0.1','--port','8000') 'uvicorn app.api.main:app'
    $deadline = (Get-Date).AddSeconds(30)
    while ((Get-Date) -lt $deadline -and -not (Test-HttpEndpoint 'http://127.0.0.1:8000/health/live')) { Start-Sleep -Milliseconds 500 }
}
if (-not (Test-HttpEndpoint 'http://127.0.0.1:8000/health/live')) { throw 'FastAPI did not become ready.' }

if (-not (Get-ManagedProcess 'worker' 'app.worker')) {
    Start-ManagedProcess 'worker' @('-m','app.worker','--worker-id','local-worker','--concurrency','1') 'app.worker'
}
if (-not (Test-TcpPort '127.0.0.1' 8501)) {
    Start-ManagedProcess 'streamlit' @('-m','streamlit','run','app/dashboard/main.py','--server.address','127.0.0.1','--server.port','8501','--server.headless','true') 'streamlit run app/dashboard/main.py'
}
Start-Sleep -Seconds 2
$deadline = (Get-Date).AddSeconds(30)
$ready = $null
do {
    try { $ready = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/ready' -TimeoutSec 5 } catch { $ready = $null }
    if ($ready -and $ready.status -eq 'ready' -and $ready.dependencies.worker_ready) { break }
    Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $deadline)
if (-not $ready -or $ready.status -ne 'ready' -or -not $ready.dependencies.worker_ready) {
    throw 'FastAPI or the independent worker did not become ready within 30 seconds; inspect scripts/status.ps1 and logs.'
}
Write-Host 'API: http://127.0.0.1:8000'
Write-Host 'Dashboard: http://127.0.0.1:8501'
Write-Host 'Worker: local-worker, concurrency=1'
