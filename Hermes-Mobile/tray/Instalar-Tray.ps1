# ======================================================================
# Instalar-Tray.ps1 - registra este projeto no hub TrayProjects.
#
# 1. copia o nucleo/hub para %LOCALAPPDATA%\TrayProjects\app (caminho estavel)
# 2. registra o manifest.json em registry.json (dedupe por id)
# 3. cria/atualiza o VBS de autostart no Startup
# 4. sobe o hub agora, oculto
#
# Nada do servico do projeto e alterado. Rodar de novo e seguro.
# ======================================================================
param([string]$Manifest = '')

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tray_core.ps1')

Initialize-TrayDirs
if (-not $Manifest) { $Manifest = Join-Path $PSScriptRoot 'manifest.json' }
$m = Read-TrayManifest $Manifest

# 1) nucleo estavel
$app = Get-TrayAppDir
$iconsApp = Join-Path $app 'icons'
New-Item -ItemType Directory -Force -Path $iconsApp | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'tray_core.ps1') -Destination (Join-Path $app 'tray_core.ps1') -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'hub.ps1') -Destination (Join-Path $app 'hub.ps1') -Force
$hubIcon = Join-Path $PSScriptRoot 'icons\hub.ico'
if (Test-Path -LiteralPath $hubIcon) {
    Copy-Item -LiteralPath $hubIcon -Destination (Join-Path $iconsApp 'hub.ico') -Force
}

# 2) registro
$reg = Add-TrayRegistryEntry $m

# 3) autostart VBS (oculto)
$startup = [Environment]::GetFolderPath('Startup')
$vbs = Join-Path $startup 'TrayProjects.vbs'
$hubPath = Join-Path $app 'hub.ps1'
$cmd = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File ""{0}""' -f $hubPath
$content = 'Set sh = CreateObject("WScript.Shell")' + "`r`n" + 'sh.Run "' + $cmd + '", 0, False' + "`r`n"
[IO.File]::WriteAllText($vbs, $content, (New-Object Text.ASCIIEncoding))

# 4) baseline da agenda (a primeira coleta ocorre apos o intervalo)
if ($m.agenda) {
    $s = Get-TrayState
    if (-not $s.agenda.ContainsKey($m.id)) {
        $s.agenda[$m.id] = (Get-Date).ToString('o')
        Write-TrayJson (Get-TrayStatePath) $s
    }
}

# 5) subir o hub se ainda nao estiver ativo (via wscript, totalmente solto do console)
$started = $false
if (-not (Test-TrayHubRunning)) {
    try {
        $wscript = Join-Path $env:WINDIR 'System32\wscript.exe'
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $wscript
        $psi.Arguments = '"' + $vbs + '"'
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        [System.Diagnostics.Process]::Start($psi) | Out-Null
        $started = $true
    } catch {
        Write-TrayLog 'hub' ('falha ao subir o hub: {0}' -f $_.Exception.Message)
    }
}

Write-TrayLog 'hub' ('instalado: {0} ({1})' -f $m.id, $m.nome)
Write-Output ('OK  projeto registrado: {0} ({1})' -f $m.nome, $m.id)
Write-Output ('    registry : {0} ({1} projeto(s))' -f (Get-TrayRegistryPath), @($reg.projetos).Count)
Write-Output ('    startup  : {0}' -f $vbs)
Write-Output ('    hub      : {0}' -f $(if ($started) { 'iniciado agora' } else { 'ja estava ativo' }))
