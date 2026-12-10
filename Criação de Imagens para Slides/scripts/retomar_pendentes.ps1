# Retoma a geracao dos slides faltantes quando a cota anonima do ZeroGPU reseta.
# A cota anonima e de 2 min/dia e cada chamada /infer reserva 60 s, portanto
# este lote gera no maximo 2 slides por execucao. Roda via automacao do OpenCode.

param([switch]$DryRun)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$python = "C:\Users\Marlon\AppData\Local\Programs\Python\Python311\python.exe"

$faltam = @()
foreach ($slide in 6, 7, 8, 9, 10) {
    $arquivo = Join-Path $raiz ("imagens\slide{0:D2}.png" -f $slide)
    if (-not (Test-Path $arquivo)) { $faltam += $slide }
}

if ($faltam.Count -eq 0) {
    Write-Output "nada pendente: os cinco slides existem"
    exit 0
}

$lote = @($faltam | Select-Object -First 2)
Write-Output ("pendentes: " + ($faltam -join ", ") + " | tentando: " + ($lote -join ", "))

if ($DryRun) { exit 0 }

Set-Location $raiz
& $python "scripts\gerar_imagens.py" --apenas @lote 2>&1 |
    Tee-Object -FilePath (Join-Path $raiz "logs\retomada.log") -Append
exit $LASTEXITCODE
