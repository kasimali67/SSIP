<#
.SYNOPSIS
  Stop the EnigmaDoc demo servers started by scripts/start-demo.ps1 (ports 8000 and 3000).
#>
$Root = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root ".tmp\demo-pids.txt"

if (Test-Path $PidFile) {
    foreach ($id in Get-Content $PidFile) {
        $process = Get-Process -Id $id -ErrorAction SilentlyContinue
        if ($process) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
    }
    Remove-Item $PidFile -ErrorAction SilentlyContinue
}

# npm starts node as a child process: also stop whatever still listens on the demo ports.
foreach ($port in 8000, 3000) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}
Write-Host "EnigmaDoc demo stopped."
