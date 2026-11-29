# P-08 / F3 — instala a tarefa semanal de keepalive do token.
# Sem admin: tarefa do usuário atual, LogonType Interactive.
#
# Uso:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1 -WhatIf
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1 -TaskName AgendadorToDo-KeepAlive-TESTE
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$TaskName = 'AgendadorToDo-KeepAlive',
    [ValidateSet('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')]
    [string]$DayOfWeek = 'Sunday',
    [string]$At = '12:00'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$keepalive = Join-Path $root 'keepalive.py'

if (-not (Test-Path -LiteralPath $python)) {
    throw ".venv nao encontrado em '$python'. Rode o setup do README/relatorio."
}
if (-not (Test-Path -LiteralPath $keepalive)) {
    throw "keepalive.py nao encontrado em '$keepalive'."
}

$action = New-ScheduledTaskAction `
    -Execute $python `
    -Argument ('"' + $keepalive + '" --refresh') `
    -WorkingDirectory $root

$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $DayOfWeek -At $At

$principal = New-ScheduledTaskPrincipal `
    -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive `
    -RunLevel Limited

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10)

$description = 'Renova semanalmente o refresh token do Agendador To Do (P-08). Exit 0 = renovado, 2 = precisa de login, 1 = erro.'

if ($PSCmdlet.ShouldProcess($TaskName, 'Register-ScheduledTask (semanal, usuario atual, Interactive)')) {
    Register-ScheduledTask `
        -TaskName $TaskName `
        -Action $action `
        -Trigger $trigger `
        -Principal $principal `
        -Settings $settings `
        -Description $description `
        -Force | Out-Null
    Write-Host "Tarefa '$TaskName' instalada: $DayOfWeek as $At, executando keepalive.py --refresh."
    Write-Host "Usuario: $env:USERDOMAIN\$env:USERNAME | LogonType: Interactive | StartWhenAvailable: sim"
}
else {
    Write-Host "[WhatIf] Criaria a tarefa '$TaskName' ($DayOfWeek $At) executando:"
    Write-Host "  `"$python`" `"$keepalive`" --refresh"
    Write-Host "  Usuario: $env:USERDOMAIN\$env:USERNAME | LogonType: Interactive | StartWhenAvailable: sim"
}
