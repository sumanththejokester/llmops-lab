param([switch]$Infrastructure)
. (Join-Path $PSScriptRoot 'common.ps1')

Write-Section 'LLMOps Lab shutdown'
Assert-Prerequisites
Stop-ManagedProcess 'streamlit' 'streamlit run app/dashboard/main.py'
Stop-ManagedProcess 'worker' 'app.worker'
Stop-ManagedProcess 'api' 'uvicorn app.api.main:app'
if ($Infrastructure) {
    Invoke-Compose @('down')
    Write-Host 'LLMOps Lab PostgreSQL, Qdrant and Redis containers stopped; named volumes preserved.'
    Write-Host 'Graph RAG containers were not addressed.'
} else {
    Write-Host 'Infrastructure containers remain running. Use -Infrastructure to stop only the LLMOps Compose services.'
}
