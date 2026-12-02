# ======================================================================
# Remover-Tray.ps1 - tira este projeto do hub TrayProjects.
#
# Nao apaga a pasta tray\ do projeto. Se o registro ficar vazio, remove o
# VBS do Startup e para o hub. Os servicos do projeto seguem intocados.
# ======================================================================
param([string]$Manifest = '')

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tray_core.ps1')

Initialize-TrayDirs
if (-not $Manifest) { $Manifest = Join-Path $PSScriptRoot 'manifest.json' }
$m = Read-TrayManifest $Manifest

$reg = Remove-TrayRegistryEntry $m.id
Remove-TrayPidEntry $m.id
$restantes = @($reg.projetos).Count

if ($restantes -eq 0) {
    $startup = [Environment]::GetFolderPath('Startup')
    $vbs = Join-Path $startup 'TrayProjects.vbs'
    if (Test-Path -LiteralPath $vbs) { Remove-Item -LiteralPath $vbs -Force }

    $procs = @()
    try {
        $procs = Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -and ($_.CommandLine -like '*TrayProjects\app\hub.ps1*') }
    } catch { }
    foreach ($p in $procs) {
        try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop } catch { }
    }
    Write-Output 'OK  registro vazio: VBS do Startup removido e hub parado.'
} else {
    Write-Output ('OK  projeto removido do hub. Restam {0} projeto(s); o hub rele o registro ao abrir o menu.' -f $restantes)
}
Write-Output ('    pasta tray\ preservada em {0}' -f $PSScriptRoot)
