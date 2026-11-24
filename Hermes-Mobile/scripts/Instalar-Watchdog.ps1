# ======================================================================
# Instalar-Watchdog.ps1
#
# O QUE FAZ:
#   Cria/remove a Tarefa Agendada "Hermes Mobile - Watchdog", que roda
#   a cada N minutos e garante o `hermes serve` na porta local.
#   O Iniciar-Servidor.ps1 e idempotente: se o servidor estiver de pe,
#   ele sai sem fazer nada; se estiver caido, sobe em background.
#
# QUANDO RODAR:
#   - Instalacao: chamado pelo Instalar-Autostart.ps1.
#   - Manualmente para criar/remover o watchdog.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File .\scripts\Instalar-Watchdog.ps1
#   powershell -ExecutionPolicy Bypass -File .\scripts\Instalar-Watchdog.ps1 -Remover
#   powershell -ExecutionPolicy Bypass -File .\scripts\Instalar-Watchdog.ps1 -IntervaloMinutos 10
# ======================================================================

[CmdletBinding()]
param(
    [int]$Porta = 80,
    [int]$IntervaloMinutos = 5,
    [switch]$Remover
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\lib\common.ps1"

Write-Head "Watchdog do servidor Hermes"

$taskName = 'Hermes Mobile - Watchdog'

if ($Remover) {
    $existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
        Write-Ok ("Tarefa '{0}' removida." -f $taskName)
    } else {
        Write-Warn2 ("Tarefa '{0}' nao existe." -f $taskName)
    }
    exit 0
}

if ($IntervaloMinutos -lt 1) {
    Write-Err2 "IntervaloMinutos deve ser >= 1."
    exit 1
}

$script = Join-Path (Get-ProjectRoot) 'scripts\Iniciar-Servidor.ps1'
if (-not (Test-Path -LiteralPath $script)) {
    Write-Err2 ("Script nao encontrado: {0}" -f $script)
    exit 1
}

$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

try {
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument ("-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"{0}`" -Porta {1}" -f $script, $Porta)

    $trigger = New-ScheduledTaskTrigger -Once -At ((Get-Date).AddMinutes(1)) `
        -RepetitionInterval (New-TimeSpan -Minutes $IntervaloMinutos) `
        -RepetitionDuration (New-TimeSpan -Days 3650)

    $settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable `
        -MultipleInstances IgnoreNew `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 10)

    $principal = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
        -Settings $settings -Principal $principal -Force | Out-Null

    Write-Ok ("Tarefa '{0}' criada (a cada {1} min, porta {2})." -f $taskName, $IntervaloMinutos, $Porta)
} catch {
    Write-Err2 ("Nao foi possivel criar a tarefa: {0}" -f $_.Exception.Message)
    exit 1
}

# Roda uma vez agora para validar (idempotente).
& $script -Porta $Porta

$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($task) {
    Write-Ok ("Estado atual: {0}" -f $task.State)
}
