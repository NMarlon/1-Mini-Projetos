# P-08 / F3 — remove a tarefa semanal de keepalive.
#
# Uso:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\remover-tarefa.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\remover-tarefa.ps1 -WhatIf
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\remover-tarefa.ps1 -TaskName AgendadorToDo-KeepAlive-TESTE
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$TaskName = 'AgendadorToDo-KeepAlive'
)

$ErrorActionPreference = 'Stop'
$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if (-not $task) {
    Write-Host "Tarefa '$TaskName' nao existe; nada a remover."
    return
}

if ($PSCmdlet.ShouldProcess($TaskName, 'Unregister-ScheduledTask')) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host "Tarefa '$TaskName' removida."
}
else {
    Write-Host "[WhatIf] Removeria a tarefa '$TaskName'."
}
