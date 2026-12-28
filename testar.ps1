# Roda toda a verificação: backend, painel e ponta a ponta. Uso: ./testar.ps1
# Precisa do Docker ligado. Usa o banco bellorah_test, que é apagado pelos testes.
$ErrorActionPreference = "Continue"
$failed = @()

function Invoke-Step($name, $folder, $command) {
    Write-Host "`n== $name ==" -ForegroundColor Cyan
    Push-Location (Join-Path $PSScriptRoot $folder)
    Invoke-Expression $command
    if ($LASTEXITCODE -ne 0) { $script:failed += $name }
    Pop-Location
}

Invoke-Step "Contêineres" "." "docker compose up -d --wait"
if ($failed) { Write-Host "Sem os contêineres não há como testar." -ForegroundColor Red; exit 1 }
Invoke-Step "Lint do backend" "backend" "uv run ruff check ."
Invoke-Step "Formato do backend" "backend" "uv run ruff format --check ."
Invoke-Step "Testes do backend" "backend" "uv run pytest -q"
Invoke-Step "Tipos do painel" "web" "npm run typecheck"
Invoke-Step "Lint do painel" "web" "npm run lint"
Invoke-Step "Ponta a ponta" "web" "npm run e2e"

if ($failed) {
    Write-Host "`nFalhou: $($failed -join ', ')" -ForegroundColor Red
    exit 1
}
Write-Host "`nTudo passou." -ForegroundColor Green
