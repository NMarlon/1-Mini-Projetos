# ======================================================================
# tray.ps1 - modo standalone: um icone para este projeto.
# Chamado por Iniciar-Tray.vbs (wscript, janela 0). Nao abre console.
# Se o hub estiver ativo, encerra para nao duplicar icone.
# ======================================================================
param([string]$ManifestPath = '')

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tray_core.ps1')

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

Initialize-TrayDirs
if (-not $ManifestPath) { $ManifestPath = Join-Path $PSScriptRoot 'manifest.json' }
$manifest = Read-TrayManifest $ManifestPath

if (Test-TrayHubRunning) {
    Write-TrayLog $manifest.id 'hub ativo na bandeja; standalone nao inicia'
    return
}

$mutex = New-TrayMutex ('Local\TrayProject_' + ($manifest.id -replace '[^\w]', '_'))
if (-not $mutex) {
    Write-TrayLog $manifest.id 'ja existe uma instancia standalone deste projeto'
    return
}

$notify = New-Object System.Windows.Forms.NotifyIcon
$menu = New-Object System.Windows.Forms.ContextMenuStrip
$notify.ContextMenuStrip = $menu

$script:Notify = $notify
$script:Menu = $menu
$script:Mani = $manifest
$script:IconOn = Get-TrayIcon (Resolve-TrayPath $manifest.icone $manifest)
$script:IconOff = Get-TrayIcon (Resolve-TrayPath $manifest.icone_off $manifest)
if (-not $script:IconOn) { $script:IconOn = [System.Drawing.SystemIcons]::Application }
if (-not $script:IconOff) { $script:IconOff = $script:IconOn }

function Update-TrayUi {
    $rt = Get-TrayRuntime $script:Mani
    if ($rt.Up -eq $false) { $script:Notify.Icon = $script:IconOff }
    else { $script:Notify.Icon = $script:IconOn }
    $state = 'no ar'
    if ($rt.Up -eq $false) { $state = 'fora do ar' }
    $text = $script:Mani.nome + ' - ' + $state
    if ($text.Length -gt 63) { $text = $text.Substring(0, 63) }
    $script:Notify.Text = $text
}

function Exit-Tray {
    try { $script:Notify.Visible = $false } catch { }
    [System.Windows.Forms.Application]::Exit()
}

$menu.add_Opening({
        Add-TrayProjectMenu -Menu $script:Menu -Manifest $script:Mani -OnExit { Exit-Tray } -OnChanged { Update-TrayUi }
    })

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 10000
$timer.add_Tick({
        Invoke-TrayWatchdog -Manifests @($script:Mani) -Notify $script:Notify
        Update-TrayUi
    })

$notify.Visible = $true
try {
    Invoke-TrayWatchdog -Manifests @($manifest) -Notify $notify
    Update-TrayUi
    $timer.Start()
    Write-TrayLog $manifest.id ('standalone iniciado (pid {0})' -f $PID)
    [System.Windows.Forms.Application]::Run()
} finally {
    try { $timer.Stop() } catch { }
    try { $notify.Visible = $false } catch { }
    try { $notify.Dispose() } catch { }
    try { $mutex.ReleaseMutex() } catch { }
    try { $mutex.Dispose() } catch { }
    Write-TrayLog $manifest.id 'standalone encerrado'
}
