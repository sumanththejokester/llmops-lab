$ErrorActionPreference = 'Stop'

$script:RepoRoot = Split-Path -Parent $PSScriptRoot
$script:VenvPython = Join-Path $script:RepoRoot '.venv\Scripts\python.exe'
$script:RuntimeDir = Join-Path $script:RepoRoot 'data\runtime'
$script:LogDir = Join-Path $script:RepoRoot 'logs'
$script:ComposeFiles = @(
    '-f', (Join-Path $script:RepoRoot 'docker-compose.postgres.yml'),
    '-f', (Join-Path $script:RepoRoot 'docker-compose.qdrant.yml'),
    '-f', (Join-Path $script:RepoRoot 'docker-compose.redis.yml')
)
$script:ComposeProject = 'llmops-lab'

function Write-Section([string]$Text) {
    Write-Host "`n== $Text ==" -ForegroundColor Cyan
}

function Assert-Prerequisites {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI is required.' }
    if (-not (Test-Path $script:VenvPython)) { throw "Project virtual environment is missing: $script:VenvPython" }
    if (-not (Test-Path (Join-Path $script:RepoRoot '.env'))) {
        throw 'Missing .env. Run scripts/setup.ps1 to create local configuration from .env.example.'
    }
    New-Item -ItemType Directory -Force -Path $script:RuntimeDir, $script:LogDir | Out-Null
}

function Get-LocalEnvValue([string]$Name) {
    $line = Get-Content (Join-Path $script:RepoRoot '.env') | Where-Object { $_ -match "^\s*$([regex]::Escape($Name))\s*=" } | Select-Object -Last 1
    if (-not $line) { return $null }
    $value = ($line -split '=', 2)[1].Trim()
    if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
        return $value.Substring(1, $value.Length - 2)
    }
    return $value
}

function Set-LocalEnvValue([string]$Name, [string]$Value) {
    $envPath = Join-Path $script:RepoRoot '.env'
    $lines = @(Get-Content $envPath)
    $pattern = "^\s*$([regex]::Escape($Name))\s*="
    $replacement = "$Name=$Value"
    $found = $false
    $lines = @($lines | ForEach-Object {
        if ($_ -match $pattern) { $found = $true; $replacement } else { $_ }
    })
    if (-not $found) { $lines += $replacement }
    Set-Content -Path $envPath -Value $lines -Encoding utf8
}

function Get-PostgresContainerConfiguration {
    $raw = docker inspect llmops-lab-postgres-1 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $raw) { return $null }
    $inspect = $raw | ConvertFrom-Json
    $environment = @{}
    foreach ($entry in $inspect[0].Config.Env) {
        $parts = $entry -split '=', 2
        if ($parts.Count -eq 2) { $environment[$parts[0]] = $parts[1] }
    }
    if (-not $environment['POSTGRES_USER'] -or -not $environment['POSTGRES_DB'] -or -not $environment['POSTGRES_PASSWORD']) { return $null }
    return [pscustomobject]@{ User = $environment['POSTGRES_USER']; Database = $environment['POSTGRES_DB']; Password = $environment['POSTGRES_PASSWORD'] }
}

function Sync-DatabaseConfiguration {
    $container = Get-PostgresContainerConfiguration
    if (-not $container) { return $false }
    $current = Get-LocalEnvValue 'LLMOPS_DATABASE_URL'
    if (-not $current -or $current -match 'change-me(@|$)|llmops_dev') {
        $encodedPassword = [uri]::EscapeDataString($container.Password)
        Set-LocalEnvValue 'LLMOPS_DATABASE_URL' "postgresql+psycopg://$($container.User):$encodedPassword@127.0.0.1:5432/$($container.Database)"
        Write-Host 'Updated ignored .env database URL from the running PostgreSQL container configuration.'
        return $true
    }
    return $false
}

function Invoke-Compose([string[]]$Arguments) {
    Push-Location $script:RepoRoot
    try { & docker compose '--project-name' $script:ComposeProject @script:ComposeFiles @Arguments } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw "Docker Compose failed with exit code $LASTEXITCODE." }
}

function Test-TcpPort([string]$HostName, [int]$Port, [int]$TimeoutMs = 1500) {
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync($HostName, $Port)
        if (-not $task.Wait($TimeoutMs)) { return $false }
        return $client.Connected
    } catch { return $false } finally { $client.Dispose() }
}

function Wait-TcpPort([string]$HostName, [int]$Port, [int]$TimeoutSeconds = 30) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        if (Test-TcpPort $HostName $Port) { return $true }
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
    return $false
}

function Test-HttpEndpoint([string]$Uri, [int]$TimeoutSeconds = 3) {
    try { Invoke-RestMethod -Uri $Uri -TimeoutSec $TimeoutSeconds | Out-Null; return $true } catch { return $false }
}

function Test-QdrantReady {
    return Test-HttpEndpoint 'http://127.0.0.1:6333/readyz'
}

function Test-RedisReady {
    try {
        $reply = docker exec llmops-lab-redis-1 redis-cli ping 2>$null
        return ($LASTEXITCODE -eq 0 -and ($reply | Select-Object -Last 1) -eq 'PONG')
    } catch { return $false }
}

function Get-PidFile([string]$Name) { return (Join-Path $script:RuntimeDir "$Name.pid") }

function Get-ManagedProcess([string]$Name, [string]$CommandMarker) {
    $pidPath = Get-PidFile $Name
    if (-not (Test-Path $pidPath)) { return $null }
    $processId = [int](Get-Content $pidPath | Select-Object -First 1)
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    if ($process -and $process.CommandLine -like "*$CommandMarker*") { return $process }
    Remove-Item $pidPath -Force -ErrorAction SilentlyContinue
    return @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*$CommandMarker*" } | Select-Object -First 1)
}

function Start-ManagedProcess([string]$Name, [string[]]$Arguments, [string]$CommandMarker) {
    if (Get-ManagedProcess $Name $CommandMarker) { Write-Host "$Name is already managed and running."; return }
    $stdout = Join-Path $script:LogDir "$Name.stdout.log"
    $stderr = Join-Path $script:LogDir "$Name.stderr.log"
    $process = Start-Process -FilePath $script:VenvPython -ArgumentList $Arguments -WorkingDirectory $script:RepoRoot -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    Set-Content -Path (Get-PidFile $Name) -Value $process.Id -Encoding ascii
    Write-Host "Started $Name (PID $($process.Id))."
}

function Stop-ManagedProcess([string]$Name, [string]$CommandMarker) {
    $processes = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*$CommandMarker*" })
    if (-not $processes) { Write-Host "$Name is not managed by this profile."; return }
    foreach ($process in ($processes | Sort-Object ProcessId -Descending)) {
        Stop-Process -Id ([int]$process.ProcessId) -ErrorAction SilentlyContinue
    }
    Remove-Item (Get-PidFile $Name) -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped $Name process tree ($($processes.Count) process(es))."
}

function Invoke-ApplicationPython([string]$Code) {
    Push-Location $script:RepoRoot
    try { & $script:VenvPython '-c' $Code } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw "Application Python check failed with exit code $LASTEXITCODE." }
}
