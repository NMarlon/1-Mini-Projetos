# ======================================================================
# tray_core.ps1 - nucleo do TrayProjects (PowerShell 5.1 + WinForms).
#
# Vendorizado em cada projeto. Nao depende de Python nem de venv.
# Modo standalone: tray.ps1 (um icone do projeto)
# Modo hub:        hub.ps1  (um icone com a lista de projetos)
#
# Dados do usuario ficam em %LOCALAPPDATA%\TrayProjects:
#   registry.json  projetos instalados no hub
#   state.json     autostart/agenda por projeto
#   pids.json      processos iniciados pelo tray
#   logs\          um log por projeto + hub.log
# ======================================================================

$ErrorActionPreference = 'Stop'

# ---------------------------------------------------------------- paths
function Get-TrayRoot { Join-Path $env:LOCALAPPDATA 'TrayProjects' }
function Get-TrayAppDir { Join-Path (Get-TrayRoot) 'app' }
function Get-TrayLogsDir { Join-Path (Get-TrayRoot) 'logs' }
function Get-TrayRegistryPath { Join-Path (Get-TrayRoot) 'registry.json' }
function Get-TrayStatePath { Join-Path (Get-TrayRoot) 'state.json' }
function Get-TrayPidsPath { Join-Path (Get-TrayRoot) 'pids.json' }

function Initialize-TrayDirs {
    foreach ($p in @((Get-TrayRoot), (Get-TrayAppDir), (Get-TrayLogsDir))) {
        if (-not (Test-Path -LiteralPath $p)) {
            New-Item -ItemType Directory -Force -Path $p | Out-Null
        }
    }
}

# ---------------------------------------------------------------- json
function Read-TrayJson {
    param([string]$Path, $Default = $null)
    if (-not (Test-Path -LiteralPath $Path)) { return $Default }
    try {
        $raw = [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
        if (-not $raw -or -not $raw.Trim()) { return $Default }
        return ($raw | ConvertFrom-Json)
    } catch {
        return $Default
    }
}

function Write-TrayJson {
    param([string]$Path, $Object)
    $json = $Object | ConvertTo-Json -Depth 10
    $dir = Split-Path -Parent $Path
    if ($dir -and -not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    [IO.File]::WriteAllText($Path, $json, (New-Object Text.UTF8Encoding($false)))
}

function ConvertTo-TrayHashtable {
    param($Object)
    if ($null -eq $Object) { return $null }
    if ($Object -is [System.Collections.IDictionary]) {
        $h = @{}
        foreach ($key in @($Object.Keys)) {
            $h[$key] = ConvertTo-TrayHashtable $Object[$key]
        }
        return $h
    }
    if ($Object -is [System.Management.Automation.PSCustomObject]) {
        $h = @{}
        foreach ($prop in $Object.PSObject.Properties) {
            $h[$prop.Name] = ConvertTo-TrayHashtable $prop.Value
        }
        return $h
    }
    if ($Object -is [System.Collections.IEnumerable] -and -not ($Object -is [string])) {
        $list = @()
        foreach ($item in $Object) { $list += ,(ConvertTo-TrayHashtable $item) }
        return $list
    }
    return $Object
}

# ---------------------------------------------------------------- log
function Write-TrayLog {
    param([string]$Name, [string]$Message)
    try {
        Initialize-TrayDirs
        if (-not $Name) { $Name = 'tray' }
        $Name = ($Name -replace '[^\w\-\.]+', '_')
        $file = Join-Path (Get-TrayLogsDir) ($Name + '.log')
        if ((Test-Path -LiteralPath $file) -and (Get-Item -LiteralPath $file).Length -gt 5MB) {
            Move-Item -LiteralPath $file -Destination ($file + '.1') -Force
        }
        $line = '{0} [{1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Name, $Message
        Add-Content -LiteralPath $file -Value $line -Encoding UTF8
    } catch { }
}

# ---------------------------------------------------------------- tools
function Resolve-TrayPython {
    param([bool]$Windowed = $false)
    $name = 'python.exe'
    if ($Windowed) { $name = 'pythonw.exe' }
    $known = Join-Path $env:LOCALAPPDATA ('Programs\Python\Python311\' + $name)
    if (Test-Path -LiteralPath $known) { return $known }
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $name
}

function Get-TrayPowerShell {
    $p = Join-Path $PSHOME 'powershell.exe'
    if (Test-Path -LiteralPath $p) { return $p }
    try { return (Get-Process -Id $PID).Path } catch { return 'powershell.exe' }
}

function Get-TrayHermesExe {
    $cmd = Get-Command hermes.exe -ErrorAction SilentlyContinue
    if ($cmd -and (Test-Path -LiteralPath $cmd.Source)) { return $cmd.Source }
    $root = 'C:\Program Files\WindowsApps'
    $dirs = @()
    try { $dirs = Get-ChildItem -LiteralPath $root -Directory -Filter 'NousResearchInc.HermesAgent_*' -ErrorAction SilentlyContinue | Sort-Object Name -Descending } catch { }
    foreach ($d in $dirs) {
        $candidate = Join-Path $d.FullName 'app\resources\agent-payload\bin\hermes.exe'
        if (Test-Path -LiteralPath $candidate) { return $candidate }
    }
    return $null
}

function Get-TrayOpenCodeCli {
    $base = Join-Path $env:APPDATA 'ai.opencode.desktop\cli'
    if (-not (Test-Path -LiteralPath $base)) { return $null }
    $dirs = Get-ChildItem -LiteralPath $base -Directory -ErrorAction SilentlyContinue
    $sorted = $dirs | Sort-Object {
        $v = ($_.Name -split '-')[0]
        try { [version]$v } catch { [version]'0.0.0' }
    } -Descending
    foreach ($d in $sorted) {
        $candidate = Join-Path $d.FullName 'opencode-cli.exe'
        if (Test-Path -LiteralPath $candidate) { return $candidate }
    }
    return $null
}

function Expand-TrayToken {
    param([string]$Value, $Manifest)
    if ($null -eq $Value) { return $Value }
    $v = [string]$Value
    if ($Manifest -and $Manifest._project) { $v = $v.Replace('{project}', $Manifest._project) }
    $v = $v.Replace('{pythonw}', (Resolve-TrayPython $true))
    $v = $v.Replace('{python}', (Resolve-TrayPython $false))
    $v = $v.Replace('{powershell}', (Get-TrayPowerShell))
    $hermes = Get-TrayHermesExe
    if ($hermes) { $v = $v.Replace('{hermes-exe}', $hermes) }
    $cli = Get-TrayOpenCodeCli
    if ($cli) { $v = $v.Replace('{opencode-cli}', $cli) }
    return [Environment]::ExpandEnvironmentVariables($v)
}

function Resolve-TrayExecutable {
    param([string]$File)
    if (-not $File) { return $File }
    if ([IO.Path]::IsPathRooted($File)) { return $File }
    $cmd = Get-Command $File -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $File
}

function Resolve-TrayPath {
    param([string]$Value, $Manifest)
    if (-not $Value) { return $null }
    $v = Expand-TrayToken $Value $Manifest
    if (-not [IO.Path]::IsPathRooted($v)) { $v = Join-Path $Manifest._dir $v }
    return $v
}

function ConvertTo-TrayArgString {
    param([string[]]$Arguments)
    if (-not $Arguments) { return '' }
    $parts = @()
    foreach ($a in $Arguments) {
        if ($null -eq $a) { continue }
        if ($a -eq '') { $parts += '""'; continue }
        if ($a -match '[\s"]') {
            $inner = $a.Replace('"', '\"')
            if ($inner -match '\\+$') { $inner = $inner + '\' }
            $parts += ('"' + $inner + '"')
        } else {
            $parts += $a
        }
    }
    return ($parts -join ' ')
}

# ---------------------------------------------------------------- manifest
function Read-TrayManifest {
    param([string]$Path)
    $full = (Resolve-Path -LiteralPath $Path -ErrorAction Stop).Path
    $raw = [IO.File]::ReadAllText($full, [Text.Encoding]::UTF8)
    $m = $raw | ConvertFrom-Json
    if (-not $m.id) { throw "manifesto sem id: $full" }
    $dir = Split-Path -Parent $full
    $project = $dir
    if ((Split-Path -Leaf $dir) -ieq 'tray') { $project = Split-Path -Parent $dir }
    $m | Add-Member -NotePropertyName '_path' -NotePropertyValue $full -Force
    $m | Add-Member -NotePropertyName '_dir' -NotePropertyValue $dir -Force
    $m | Add-Member -NotePropertyName '_project' -NotePropertyValue $project -Force
    return $m
}

# ---------------------------------------------------------------- health
function Test-TrayHttp {
    param([string]$Url, [int]$TimeoutSec = 2)
    $ms = [Math]::Max(500, $TimeoutSec * 1000)
    try {
        $req = [Net.HttpWebRequest]::Create($Url)
        $req.Method = 'GET'
        $req.Timeout = $ms
        $req.ReadWriteTimeout = $ms
        $req.UserAgent = 'TrayProjects/1.0'
        $req.AllowAutoRedirect = $true
        $resp = $req.GetResponse()
        $code = [int]$resp.StatusCode
        $resp.Close()
        return [pscustomobject]@{ Up = ($code -lt 500); Code = $code; Detail = ("HTTP {0}" -f $code) }
    } catch {
        $we = $_.Exception
        if (($we -isnot [Net.WebException]) -and ($we.InnerException -is [Net.WebException])) { $we = $we.InnerException }
        if (($we -is [Net.WebException]) -and $we.Response) {
            $code = 0
            try { $code = [int]$we.Response.StatusCode } catch { }
            try { $we.Response.Close() } catch { }
            return [pscustomobject]@{ Up = ($code -gt 0 -and $code -lt 500); Code = $code; Detail = ("HTTP {0}" -f $code) }
        }
        return [pscustomobject]@{ Up = $false; Code = 0; Detail = $we.Message }
    }
}

function Invoke-TrayCapture {
    param([string]$File, [string[]]$Arguments, [string]$WorkDir, [int]$TimeoutSec = 10)
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $File
    if ($Arguments -and $Arguments.Count -gt 0) { $psi.Arguments = ConvertTo-TrayArgString $Arguments }
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    if ($WorkDir -and (Test-Path -LiteralPath $WorkDir)) { $psi.WorkingDirectory = $WorkDir }
    try { $p = [System.Diagnostics.Process]::Start($psi) } catch {
        return @{ Code = -1; Out = ''; Err = $_.Exception.Message }
    }
    $outTask = $p.StandardOutput.ReadToEndAsync()
    $errTask = $p.StandardError.ReadToEndAsync()
    if (-not $p.WaitForExit($TimeoutSec * 1000)) {
        try { $p.Kill() } catch { }
        try { [void]$p.WaitForExit(2000) } catch { }
        return @{ Code = -1; Out = ''; Err = 'timeout' }
    }
    try { $p.WaitForExit() } catch { }
    return @{ Code = $p.ExitCode; Out = $outTask.Result; Err = $errTask.Result }
}

function Get-TrayProjectHealth {
    param($Manifest)
    if (-not $Manifest.health) {
        return [pscustomobject]@{ Up = $false; Detail = 'sem health'; Url = $null; Port = $null }
    }
    $h = $Manifest.health
    if ($h.tipo -eq 'command') {
        if (-not $h.comando -or @($h.comando).Count -eq 0) {
            return [pscustomobject]@{ Up = $false; Detail = 'health.command sem comando'; Url = $null; Port = $null }
        }
        $argv = @($h.comando | ForEach-Object { Expand-TrayToken ([string]$_) $Manifest })
        $file = Resolve-TrayExecutable $argv[0]
        $rest = @()
        if ($argv.Count -gt 1) { $rest = $argv[1..($argv.Count - 1)] }
        $to = 10
        if ($h.timeout_s) { $to = [int]$h.timeout_s }
        $r = Invoke-TrayCapture -File $file -Arguments $rest -WorkDir $Manifest._dir -TimeoutSec $to
        $text = [string]$r.Out + "`n" + [string]$r.Err
        $url = $null
        $port = $null
        if ($h.regex) {
            $mm = [regex]::Match($text, [string]$h.regex)
            if ($mm.Success) {
                $url = $mm.Value
                if ($mm.Groups.Count -gt 1 -and $mm.Groups[1].Value) { $port = [int]$mm.Groups[1].Value }
            }
        }
        $detail = 'sem URL (exit {0})' -f $r.Code
        if ($url) { $detail = '{0} (exit {1})' -f $url, $r.Code }
        return [pscustomobject]@{ Up = [bool]($url -and $port); Detail = $detail; Url = $url; Port = $port }
    }
    $url = Expand-TrayToken ([string]$h.url) $Manifest
    $to = 2
    if ($h.timeout_s) { $to = [int]$h.timeout_s }
    $r = Test-TrayHttp -Url $url -TimeoutSec $to
    $port = $null
    $mm = [regex]::Match($url, ':(\d+)')
    if ($mm.Success) { $port = [int]$mm.Groups[1].Value }
    elseif ($url -match '^https?://[^/:]+(/|$)') { $port = 80 }
    return [pscustomobject]@{ Up = $r.Up; Detail = $r.Detail; Url = $url; Port = $port }
}

function Get-TrayOpenUrl {
    param($Manifest, $Health)
    if ($Manifest.abrir -and $Manifest.abrir -ne 'auto') {
        return (Expand-TrayToken ([string]$Manifest.abrir) $Manifest)
    }
    if ($Health -and $Health.Url) { return $Health.Url }
    return $null
}

# ---------------------------------------------------------------- pids
function Get-TrayPids {
    $d = Read-TrayJson (Get-TrayPidsPath) @{ entradas = @() }
    $h = ConvertTo-TrayHashtable $d
    if (-not $h) { $h = @{} }
    if (-not $h.entradas) { $h.entradas = @() }
    return $h
}

function Save-TrayPids { param($Data) Write-TrayJson (Get-TrayPidsPath) $Data }

function Get-TrayPidEntry {
    param([string]$Id)
    $h = Get-TrayPids
    $found = @($h.entradas | Where-Object { $_.id -eq $Id })
    if ($found.Count -gt 0) { return $found[0] }
    return $null
}

function Set-TrayPidEntry {
    param($Entry)
    $h = Get-TrayPids
    $h.entradas = @($h.entradas | Where-Object { $_.id -ne $Entry.id })
    $h.entradas += $Entry
    Save-TrayPids $h
}

function Remove-TrayPidEntry {
    param([string]$Id)
    $h = Get-TrayPids
    $h.entradas = @($h.entradas | Where-Object { $_.id -ne $Id })
    Save-TrayPids $h
}

function Test-TrayPidAlive {
    param($ProcessId)
    if (-not $ProcessId) { return $false }
    return [bool](Get-Process -Id ([int]$ProcessId) -ErrorAction SilentlyContinue)
}

function Get-TrayCommandLine {
    param($ProcessId)
    try {
        $p = Get-CimInstance Win32_Process -Filter ("ProcessId={0}" -f $ProcessId) -ErrorAction Stop
        return $p.CommandLine
    } catch { return $null }
}

function Get-TrayPortOwnerPid {
    param($Port)
    if (-not $Port) { return $null }
    try {
        $c = Get-NetTCPConnection -LocalPort ([int]$Port) -State Listen -ErrorAction Stop | Select-Object -First 1
        if ($c) { return [int]$c.OwningProcess }
    } catch { }
    try {
        $line = netstat -ano | Select-String (':' + $Port + '\s+\S+\s+LISTENING\s+(\d+)') | Select-Object -First 1
        if ($line) {
            $mm = [regex]::Match($line.Line, ':' + $Port + '\s+\S+\s+LISTENING\s+(\d+)')
            if ($mm.Success) { return [int]$mm.Groups[1].Value }
        }
    } catch { }
    return $null
}

function Test-TrayProcessMatch {
    param($ProcessId, $Manifest, $Entry)
    if (-not (Test-TrayPidAlive $ProcessId)) { return $false }
    $pattern = $null
    if ($Manifest.servico -and $Manifest.servico.processo_match) { $pattern = $Manifest.servico.processo_match }
    if ($pattern) {
        $cl = Get-TrayCommandLine $ProcessId
        if ($cl -and ($cl -match $pattern)) { return $true }
        return $false
    }
    if ($Entry -and $Entry.exe) {
        $p = Get-Process -Id ([int]$ProcessId) -ErrorAction SilentlyContinue
        if ($p -and $p.ProcessName -ieq [IO.Path]::GetFileNameWithoutExtension($Entry.exe)) { return $true }
    }
    return $false
}

function Test-TrayProjectOwned {
    param($Manifest)
    $e = Get-TrayPidEntry $Manifest.id
    if (-not $e) { return $false }
    $target = $e.server_pid
    if (-not (Test-TrayPidAlive $target)) { $target = $e.pid }
    if (-not (Test-TrayPidAlive $target)) {
        return $false
    }
    $ok = Test-TrayProcessMatch $target $Manifest $e
    if (-not $ok) { return $false }
    return $true
}

function Update-TrayServerPid {
    param($Manifest, $Health)
    $e = Get-TrayPidEntry $Manifest.id
    if (-not $e) { return }
    if (-not $Health.Port) { return }
    $owner = Get-TrayPortOwnerPid $Health.Port
    if (-not $owner) { return }
    if (-not (Test-TrayProcessMatch $owner $Manifest $e)) { return }
    if (($e.server_pid -ne $owner) -or ($e.port -ne $Health.Port)) {
        $e.server_pid = $owner
        $e.port = $Health.Port
        Set-TrayPidEntry $e
        Write-TrayLog $Manifest.id ("pid do servidor na porta {0}: {1}" -f $Health.Port, $owner)
    }
}

# ---------------------------------------------------------------- state
function Get-TrayState {
    $d = Read-TrayJson (Get-TrayStatePath) @{ autostart = @{}; agenda = @{} }
    $h = ConvertTo-TrayHashtable $d
    if (-not $h) { $h = @{} }
    if (-not $h.autostart) { $h.autostart = @{} }
    if (-not $h.agenda) { $h.agenda = @{} }
    return $h
}

function Get-TrayAutostart {
    param($Manifest)
    $s = Get-TrayState
    if ($s.autostart.ContainsKey($Manifest.id)) { return [bool]$s.autostart[$Manifest.id] }
    if ($null -ne $Manifest.autostart_padrao) { return [bool]$Manifest.autostart_padrao }
    return $true
}

function Set-TrayAutostart {
    param($Manifest, [bool]$Value)
    $s = Get-TrayState
    $s.autostart[$Manifest.id] = [bool]$Value
    Write-TrayJson (Get-TrayStatePath) $s
    Write-TrayLog $Manifest.id ('autostart={0}' -f $Value)
}

function Get-TrayAgendaLast {
    param([string]$Id)
    $s = Get-TrayState
    if ($s.agenda.ContainsKey($Id)) {
        try { return [datetime]::Parse([string]$s.agenda[$Id]) } catch { }
    }
    return $null
}

function Set-TrayAgendaLast {
    param([string]$Id)
    $s = Get-TrayState
    $s.agenda[$Id] = (Get-Date).ToString('o')
    Write-TrayJson (Get-TrayStatePath) $s
}

function Test-TrayAgendaDue {
    param($Manifest)
    if (-not $Manifest.agenda) { return $false }
    $min = 0
    if ($Manifest.agenda.a_cada_min) { $min = [int]$Manifest.agenda.a_cada_min }
    if ($min -le 0) { return $false }
    $last = Get-TrayAgendaLast $Manifest.id
    if (-not $last) { return $true }
    return (((Get-Date) - $last).TotalMinutes -ge $min)
}

# ---------------------------------------------------------------- actions
function Start-TrayProjectService {
    param($Manifest)
    $svc = $Manifest.servico
    if (-not $svc -or -not $svc.iniciar -or @($svc.iniciar).Count -eq 0) {
        Write-TrayLog $Manifest.id 'manifesto sem servico.iniciar'
        return $false
    }
    $argv = @($svc.iniciar | ForEach-Object { Expand-TrayToken ([string]$_) $Manifest })
    $file = Resolve-TrayExecutable $argv[0]
    $rest = @()
    if ($argv.Count -gt 1) { $rest = $argv[1..($argv.Count - 1)] }
    $cwd = $Manifest._project
    if ($svc.cwd) {
        $cwd = Expand-TrayToken ([string]$svc.cwd) $Manifest
        if (-not (Test-Path -LiteralPath $cwd)) {
            Write-TrayLog $Manifest.id ('cwd inexistente, usando o projeto: {0}' -f $cwd)
            $cwd = $Manifest._project
        }
    }
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $file
    if ($rest.Count -gt 0) { $psi.Arguments = ConvertTo-TrayArgString $rest }
    $psi.WorkingDirectory = $cwd
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
    Write-TrayLog $Manifest.id ('iniciando: {0} {1} (cwd {2})' -f $file, (ConvertTo-TrayArgString $rest), $cwd)
    try {
        $p = [System.Diagnostics.Process]::Start($psi)
    } catch {
        Write-TrayLog $Manifest.id ('falha ao iniciar: {0}' -f $_.Exception.Message)
        return $false
    }
    Set-TrayPidEntry @{
        id = $Manifest.id
        pid = $p.Id
        server_pid = $p.Id
        exe = $file
        started = (Get-Date).ToString('o')
        port = $null
    }
    Write-TrayLog $Manifest.id ('processo iniciado pid={0}' -f $p.Id)
    return $true
}

function Stop-TrayProjectService {
    param($Manifest)
    if (-not (Test-TrayProjectOwned $Manifest)) {
        Write-TrayLog $Manifest.id 'parar ignorado: processo externo (nao foi o tray que iniciou)'
        return $false
    }
    $e = Get-TrayPidEntry $Manifest.id
    $target = $e.server_pid
    if (-not (Test-TrayPidAlive $target)) { $target = $e.pid }
    try {
        Stop-Process -Id ([int]$target) -Force -ErrorAction Stop
        Write-TrayLog $Manifest.id ('parado pid={0}' -f $target)
    } catch {
        Write-TrayLog $Manifest.id ('falha ao parar pid {0}: {1}' -f $target, $_.Exception.Message)
    }
    Remove-TrayPidEntry $Manifest.id
    return $true
}

function Restart-TrayProjectService {
    param($Manifest)
    if (-not (Test-TrayProjectOwned $Manifest)) {
        Write-TrayLog $Manifest.id 'reiniciar ignorado: processo externo'
        return $false
    }
    Stop-TrayProjectService $Manifest | Out-Null
    Start-Sleep -Milliseconds 400
    return (Start-TrayProjectService $Manifest)
}

function Invoke-TrayAgenda {
    param($Manifest, [string]$Reason = 'agenda')
    $a = $Manifest.agenda
    if (-not $a -or -not $a.comando -or @($a.comando).Count -eq 0) { return $false }
    $argv = @($a.comando | ForEach-Object { Expand-TrayToken ([string]$_) $Manifest })
    $file = Resolve-TrayExecutable $argv[0]
    $rest = @()
    if ($argv.Count -gt 1) { $rest = $argv[1..($argv.Count - 1)] }
    $logPath = Join-Path (Get-TrayLogsDir) ($Manifest.id + '-agenda.log')
    if ($a.log) {
        $logPath = Expand-TrayToken ([string]$a.log) $Manifest
        if (-not [IO.Path]::IsPathRooted($logPath)) { $logPath = Join-Path $Manifest._project $logPath }
    }
    $dir = Split-Path -Parent $logPath
    if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $all = @($file) + @($rest)
    $quoted = @($all | ForEach-Object { "'" + ([string]$_ -replace "'", "''") + "'" })
    $ps = '& ' + ($quoted -join ' ') + " *> '" + ($logPath -replace "'", "''") + "'"
    $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($ps))
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = Get-TrayPowerShell
    $psi.Arguments = '-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand ' + $enc
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
    if ($Manifest._project -and (Test-Path -LiteralPath $Manifest._project)) { $psi.WorkingDirectory = $Manifest._project }
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    try {
        $p = [System.Diagnostics.Process]::Start($psi)
        if (-not $script:TrayDrainTasks) { $script:TrayDrainTasks = @() }
        $script:TrayDrainTasks += $p.StandardOutput.ReadToEndAsync()
        $script:TrayDrainTasks += $p.StandardError.ReadToEndAsync()
        Set-TrayAgendaLast $Manifest.id
        Write-TrayLog $Manifest.id ('agenda ({0}): {1}' -f $Reason, $ps)
        return $true
    } catch {
        Write-TrayLog $Manifest.id ('falha na agenda: {0}' -f $_.Exception.Message)
        return $false
    }
}

# ---------------------------------------------------------------- watchdog
$script:TrayRuntime = @{}

function Get-TrayRuntime {
    param($Manifest)
    if (-not $script:TrayRuntime.ContainsKey($Manifest.id)) {
        $script:TrayRuntime[$Manifest.id] = @{
            Up = $null
            Attempt = 0
            NextTry = (Get-Date)
            StartingUntil = (Get-Date)
            Notified = $false
        }
    }
    return $script:TrayRuntime[$Manifest.id]
}

function Invoke-TrayWatchdog {
    param($Manifests, $Notify)
    foreach ($m in @($Manifests)) {
        $rt = Get-TrayRuntime $m
        $h = Get-TrayProjectHealth $m
        if ($h.Up) {
            if ($rt.Up -eq $false) { Write-TrayLog $m.id 'servico voltou (health ok)' }
            $rt.Up = $true
            $rt.Attempt = 0
            $rt.NextTry = (Get-Date)
            $rt.Notified = $false
            Update-TrayServerPid $m $h
        } else {
            if ($rt.Up -ne $false) { Write-TrayLog $m.id ('servico fora do ar: {0}' -f $h.Detail) }
            $rt.Up = $false
            if (-not $rt.Notified -and $Notify) {
                try {
                    $Notify.ShowBalloonTip(5000, ($m.nome + ' fora do ar'), ($h.Detail + ' - tentando reiniciar'), [System.Windows.Forms.ToolTipIcon]::Warning)
                } catch { }
                $rt.Notified = $true
            }
            if ((Get-TrayAutostart $m) -and $m.servico -and ($m.servico.gerenciar -ne $false)) {
                $now = Get-Date
                if (($now -ge $rt.StartingUntil) -and ($now -ge $rt.NextTry)) {
                    Write-TrayLog $m.id 'watchdog: iniciando servico'
                    Start-TrayProjectService $m | Out-Null
                    $delays = @(5, 15, 60, 300)
                    $idx = [Math]::Min($rt.Attempt, $delays.Count - 1)
                    $grace = 60
                    if ($m.servico.timeout_s) { $grace = [Math]::Max(30, [int]$m.servico.timeout_s) }
                    $rt.StartingUntil = $now.AddSeconds($grace)
                    $rt.NextTry = $now.AddSeconds([Math]::Max($delays[$idx], 5))
                    $rt.Attempt = $rt.Attempt + 1
                }
            }
        }
        if ($m.agenda -and (Test-TrayAgendaDue $m)) {
            Invoke-TrayAgenda $m 'agenda' | Out-Null
        }
    }
}

# ---------------------------------------------------------------- registry
function Get-TrayRegistry {
    $d = Read-TrayJson (Get-TrayRegistryPath) @{ projetos = @() }
    $h = ConvertTo-TrayHashtable $d
    if (-not $h) { $h = @{} }
    if (-not $h.projetos) { $h.projetos = @() }
    return $h
}

function Add-TrayRegistryEntry {
    param($Manifest)
    $h = Get-TrayRegistry
    $h.projetos = @($h.projetos | Where-Object { $_.id -ne $Manifest.id })
    $h.projetos += @{
        id = $Manifest.id
        nome = $Manifest.nome
        manifest = $Manifest._path
        instalado = (Get-Date).ToString('o')
    }
    Write-TrayJson (Get-TrayRegistryPath) $h
    return $h
}

function Remove-TrayRegistryEntry {
    param([string]$Id)
    $h = Get-TrayRegistry
    $h.projetos = @($h.projetos | Where-Object { $_.id -ne $Id })
    Write-TrayJson (Get-TrayRegistryPath) $h
    return $h
}

function Get-TrayRegisteredManifests {
    $out = @()
    foreach ($p in (Get-TrayRegistry).projetos) {
        if ($p.manifest -and (Test-Path -LiteralPath $p.manifest)) {
            try { $out += Read-TrayManifest $p.manifest }
            catch { Write-TrayLog 'hub' ('manifesto invalido: {0}' -f $p.manifest) }
        } else {
            Write-TrayLog 'hub' ('manifesto ausente: {0}' -f $p.manifest)
        }
    }
    return @($out)
}

# ---------------------------------------------------------------- mutex
function New-TrayMutex {
    param([string]$Name)
    $created = $false
    try {
        $m = [System.Threading.Mutex]::new($true, $Name, [ref]$created)
        if (-not $created) {
            try { $m.Dispose() } catch { }
            return $null
        }
        return $m
    } catch {
        return $null
    }
}

function Test-TrayHubRunning {
    $m = $null
    try {
        if ([System.Threading.Mutex]::TryOpenExisting('Local\TrayProjectsHub', [ref]$m)) {
            try { $m.Dispose() } catch { }
            return $true
        }
    } catch { }
    return $false
}

# ---------------------------------------------------------------- ui helpers
$script:TrayIconCache = @{}

function Get-TrayIcon {
    param([string]$Path)
    if (-not $Path -or -not (Test-Path -LiteralPath $Path)) { return $null }
    if (-not $script:TrayIconCache.ContainsKey($Path)) {
        try { $script:TrayIconCache[$Path] = New-Object System.Drawing.Icon($Path) } catch { return $null }
    }
    return $script:TrayIconCache[$Path]
}

function Open-TrayUrl {
    param([string]$Url)
    if (-not $Url) { return }
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $Url
        $psi.UseShellExecute = $true
        [System.Diagnostics.Process]::Start($psi) | Out-Null
    } catch { }
}

function Open-TrayFolder {
    param([string]$Path)
    if (-not $Path) { return }
    if (-not (Test-Path -LiteralPath $Path)) { New-Item -ItemType Directory -Force -Path $Path | Out-Null }
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = 'explorer.exe'
        $psi.Arguments = '"' + $Path + '"'
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        [System.Diagnostics.Process]::Start($psi) | Out-Null
    } catch { }
}

function Get-TrayProjectStatus {
    param($Manifest)
    $h = Get-TrayProjectHealth $Manifest
    $owned = Test-TrayProjectOwned $Manifest
    $text = 'no ar (externo)'
    if (-not $h.Up) { $text = 'fora do ar' }
    elseif ($owned) { $text = 'no ar' }
    return [pscustomobject]@{
        Up = $h.Up
        Owned = $owned
        Url = (Get-TrayOpenUrl $Manifest $h)
        Port = $h.Port
        Detail = $h.Detail
        Text = $text
    }
}

function Add-TrayProjectMenu {
    param($Menu, $Manifest, [scriptblock]$OnExit = $null, [scriptblock]$OnChanged = $null)
    $Menu.Items.Clear()
    $st = Get-TrayProjectStatus $Manifest

    $header = New-Object System.Windows.Forms.ToolStripMenuItem
    $header.Text = ('{0} - {1}' -f $Manifest.nome, $st.Text)
    $header.Enabled = $false
    [void]$Menu.Items.Add($header)

    $abrir = New-Object System.Windows.Forms.ToolStripMenuItem
    $abrir.Text = 'Abrir no navegador'
    $abrir.Enabled = [bool]($st.Up -and $st.Url)
    $url = $st.Url
    if ($st.Up -and $url) {
        $abrir.Add_Click({ param($s, $e) Open-TrayUrl $url }.GetNewClosure())
    }
    [void]$Menu.Items.Add($abrir)

    $reiniciar = New-Object System.Windows.Forms.ToolStripMenuItem
    $reiniciar.Text = 'Reiniciar servico'
    $reiniciar.Enabled = [bool]$st.Owned
    $reiniciar.Add_Click({
            param($s, $e)
            Restart-TrayProjectService $Manifest | Out-Null
            if ($OnChanged) { & $OnChanged }
        }.GetNewClosure())
    [void]$Menu.Items.Add($reiniciar)

    if ($st.Owned) {
        $parar = New-Object System.Windows.Forms.ToolStripMenuItem
        $parar.Text = 'Parar servico'
        $parar.Add_Click({
                param($s, $e)
                Stop-TrayProjectService $Manifest | Out-Null
                if ($OnChanged) { & $OnChanged }
            }.GetNewClosure())
        [void]$Menu.Items.Add($parar)
    }

    if ($Manifest.agenda) {
        $coletar = New-Object System.Windows.Forms.ToolStripMenuItem
        $coletar.Text = 'Coletar agora'
        $coletar.Add_Click({
                param($s, $e)
                Invoke-TrayAgenda $Manifest 'manual' | Out-Null
                if ($OnChanged) { & $OnChanged }
            }.GetNewClosure())
        [void]$Menu.Items.Add($coletar)
    }

    [void]$Menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))

    $auto = New-Object System.Windows.Forms.ToolStripMenuItem
    $auto.Text = 'Iniciar com o Windows'
    $auto.Checked = (Get-TrayAutostart $Manifest)
    $auto.Add_Click({
            param($s, $e)
            Set-TrayAutostart $Manifest (-not (Get-TrayAutostart $Manifest))
            if ($OnChanged) { & $OnChanged }
        }.GetNewClosure())
    [void]$Menu.Items.Add($auto)

    $logs = New-Object System.Windows.Forms.ToolStripMenuItem
    $logs.Text = 'Abrir pasta de logs'
    $logs.Add_Click({ param($s, $e) Open-TrayFolder (Get-TrayLogsDir) }.GetNewClosure())
    [void]$Menu.Items.Add($logs)

    if ($OnExit) {
        [void]$Menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
        $sair = New-Object System.Windows.Forms.ToolStripMenuItem
        $sair.Text = 'Sair'
        $sair.Add_Click({ param($s, $e) & $OnExit }.GetNewClosure())
        [void]$Menu.Items.Add($sair)
    }
}

function Start-TrayHiddenPowerShell {
    param([string]$ScriptPath)
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = Get-TrayPowerShell
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "' + $ScriptPath + '"'
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    # drena os pipes para o processo pai poder sair sem esperar o filho
    if (-not $script:TrayDrainTasks) { $script:TrayDrainTasks = @() }
    $script:TrayDrainTasks += $p.StandardOutput.ReadToEndAsync()
    $script:TrayDrainTasks += $p.StandardError.ReadToEndAsync()
    return $p
}
