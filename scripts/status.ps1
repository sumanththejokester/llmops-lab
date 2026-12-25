. (Join-Path $PSScriptRoot 'common.ps1')

Write-Section 'LLMOps Lab status'
Assert-Prerequisites
Write-Host 'Docker:'
docker info --format '  engine={{.ServerVersion}}'
Invoke-Compose @('ps')

$env:PYTHONPATH = $RepoRoot
try { Invoke-ApplicationPython "from app.core.config import settings; from app.persistence.database import Database; db=Database(settings); print('postgresql_authentication=' + ('ok' if db.check() else 'failed')); db.close(); print('persistence_backend=' + settings.persistence_backend); print('vector_backend=' + settings.vector_backend); print('coordination_backend=' + settings.coordination_backend); print('job_backend=' + settings.job_backend); print('execution_mode=' + __import__('os').getenv('LLMOPS_EXECUTION_MODE','embedded'))" } catch { Write-Host 'PostgreSQL authentication: FAILED' -ForegroundColor Red }

Push-Location $RepoRoot
try {
    $migration = & $VenvPython '-m' 'alembic' 'current' 2>&1
    if ($LASTEXITCODE -eq 0) { Write-Host "Alembic: $($migration | Select-Object -Last 1)" } else { Write-Host 'Alembic: FAILED' -ForegroundColor Red }
} finally { Pop-Location }
Write-Host "Qdrant readiness: $(if (Test-QdrantReady) {'OK'} else {'FAILED'})"
Write-Host "Redis readiness: $(if (Test-RedisReady) {'OK'} else {'FAILED'})"
Write-Host "Ollama TCP: $(if (Test-TcpPort '127.0.0.1' 11434) {'OK'} else {'UNAVAILABLE'})"
Write-Host "FastAPI live: $(if (Test-HttpEndpoint 'http://127.0.0.1:8000/health/live') {'OK'} else {'UNAVAILABLE'})"
if (Test-HttpEndpoint 'http://127.0.0.1:8000/health/ready') { (Invoke-RestMethod 'http://127.0.0.1:8000/health/ready') | ConvertTo-Json -Compress | Write-Host } else { Write-Host 'FastAPI readiness: UNAVAILABLE' }
Write-Host "Managed worker: $(if (Get-ManagedProcess 'worker' 'app.worker') {'RUNNING'} else {'NOT RUNNING'})"
Write-Host "Streamlit port: $(if (Test-TcpPort '127.0.0.1' 8501) {'LISTENING'} else {'NOT LISTENING'})"
Write-Host "Groq API key: $(if (Get-LocalEnvValue 'GROQ_API_KEY') {'PRESENT'} else {'MISSING'})"
Write-Host "OpenRouter API key: $(if (Get-LocalEnvValue 'OPENROUTER_API_KEY') {'PRESENT'} else {'MISSING'})"
