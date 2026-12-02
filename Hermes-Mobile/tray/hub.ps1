# ======================================================================
# hub.ps1 - modo hub: um icone para todos os projetos registrados.
# Copiado para %LOCALAPPDATA%\TrayProjects\app\hub.ps1 pelo Instalar-Tray.ps1.
# Um projeto registrado -> icone/menu do projeto.
# Dois ou mais -> icone de hub + item por projeto (submenu).
# ======================================================================
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tray_core.ps1')

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

Initialize-TrayDirs

$mutex = New-TrayMutex 'Local\TrayProjectsHub'
if (-not $mutex) {
    Write-TrayLog 'hub' 'ja existe um hub ativo; instancia extra encerrada'
    return
}

$notify = New-Object System.Windows.Forms.NotifyIcon
$menu = New-Object System.Windows.Forms.ContextMenuStrip
$notify.ContextMenuStrip = $menu

$script:HubNotify = $notify
$script:HubMenu = $menu
$script:HubIcon = Get-TrayIcon (Join-Path (Get-TrayAppDir) 'icons\hub.ico')
if (-not $script:HubIcon) { $script:HubIcon = [System.Drawing.SystemIcons]::Application }

function Get-HubProjectIcon {
    param($Manifest)
    $icon = Get-TrayIcon (Resolve-TrayPath $Manifest.icone $Manifest)
    if (-not $icon) { $icon = $script:HubIcon }
    return $icon
}

function Exit-Hub {
    try { $script:HubNotify.Visible = $false } catch { }
    [System.Windows.Forms.Application]::Exit()
}

function Set-HubText {
    param([string]$Text)
    if ($Text.Length -gt 63) { $Text = $Text.Substring(0, 63) }
    $script:HubNotify.Text = $Text
}

function Update-HubMenu {
    $m = $script:HubMenu
    $m.Items.Clear()
    $projects = @(Get-TrayRegisteredManifests)

    if ($projects.Count -eq 0) {
        $script:HubNotify.Icon = $script:HubIcon
        Set-HubText 'TrayProjects - sem projetos'
        $header = New-Object System.Windows.Forms.ToolStripMenuItem
        $header.Text = 'Nenhum projeto instalado'
        $header.Enabled = $false
        [void]$m.Items.Add($header)
        [void]$m.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
        $refresh = New-Object System.Windows.Forms.ToolStripMenuItem
        $refresh.Text = 'Atualizar lista'
        $refresh.Add_Click({ param($s, $e) Update-HubMenu })
        [void]$m.Items.Add($refresh)
        $logs = New-Object System.Windows.Forms.ToolStripMenuItem
        $logs.Text = 'Abrir pasta de logs'
        $logs.Add_Click({ param($s, $e) Open-TrayFolder (Get-TrayLogsDir) })
        [void]$m.Items.Add($logs)
        [void]$m.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
        $exit = New-Object System.Windows.Forms.ToolStripMenuItem
        $exit.Text = 'Sair do hub'
        $exit.Add_Click({ param($s, $e) Exit-Hub })
        [void]$m.Items.Add($exit)
        return
    }

    if ($projects.Count -eq 1) {
        $p = $projects[0]
        $script:HubNotify.Icon = Get-HubProjectIcon $p
        Set-HubText ('TrayProjects - ' + $p.nome)
        Add-TrayProjectMenu -Menu $m -Manifest $p -OnExit { Exit-Hub }
        return
    }

    $script:HubNotify.Icon = $script:HubIcon
    Set-HubText ('TrayProjects - ' + $projects.Count + ' projetos')

    foreach ($p in $projects) {
        $st = Get-TrayProjectStatus $p
        $item = New-Object System.Windows.Forms.ToolStripMenuItem
        $item.Text = ('{0} - {1}' -f $p.nome, $st.Text)
        $sub = New-Object System.Windows.Forms.ContextMenuStrip
        Add-TrayProjectMenu -Menu $sub -Manifest $p
        $item.DropDown = $sub
        [void]$m.Items.Add($item)
    }

    [void]$m.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
    $refresh = New-Object System.Windows.Forms.ToolStripMenuItem
    $refresh.Text = 'Atualizar lista'
    $refresh.Add_Click({ param($s, $e) Update-HubMenu })
    [void]$m.Items.Add($refresh)

    $logs = New-Object System.Windows.Forms.ToolStripMenuItem
    $logs.Text = 'Abrir pasta de logs'
    $logs.Add_Click({ param($s, $e) Open-TrayFolder (Get-TrayLogsDir) })
    [void]$m.Items.Add($logs)

    [void]$m.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
    $exit = New-Object System.Windows.Forms.ToolStripMenuItem
    $exit.Text = 'Sair do hub'
    $exit.Add_Click({ param($s, $e) Exit-Hub })
    [void]$m.Items.Add($exit)
}

$menu.add_Opening({ Update-HubMenu })

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 10000
$timer.add_Tick({
        $projects = @(Get-TrayRegisteredManifests)
        Invoke-TrayWatchdog -Manifests $projects -Notify $script:HubNotify
    })

Update-HubMenu
$notify.Visible = $true
try {
    $projects = @(Get-TrayRegisteredManifests)
    Invoke-TrayWatchdog -Manifests $projects -Notify $notify
    $timer.Start()
    Write-TrayLog 'hub' ('hub iniciado (pid {0}, {1} projeto(s))' -f $PID, $projects.Count)
    [System.Windows.Forms.Application]::Run()
} finally {
    try { $timer.Stop() } catch { }
    try { $notify.Visible = $false } catch { }
    try { $notify.Dispose() } catch { }
    try { $mutex.ReleaseMutex() } catch { }
    try { $mutex.Dispose() } catch { }
    Write-TrayLog 'hub' 'hub encerrado'
}
