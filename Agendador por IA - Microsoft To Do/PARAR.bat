@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
powershell -NoProfile -ExecutionPolicy Bypass -Command "$stopped=$false; $f=Join-Path $env:LOCALAPPDATA 'AgendadorToDo\runtime.json'; if(Test-Path $f){ try { $j=Get-Content $f -Raw | ConvertFrom-Json; if($j.pid){ $proc=Get-Process -Id ([int]$j.pid) -ErrorAction Stop; if($proc.ProcessName -like 'python*'){ Stop-Process -Id $proc.Id -Force; Write-Host ('Processo ' + $proc.Id + ' encerrado.'); $stopped=$true } } } catch {} }; if(-not $stopped){ foreach($p in 8791,8792){ Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | ForEach-Object { $proc=Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue; if($proc -and $proc.ProcessName -like 'python*'){ Stop-Process -Id $proc.Id -Force; Write-Host ('Processo ' + $proc.Id + ' na porta ' + $p + ' encerrado.'); $stopped=$true } } } }; if(-not $stopped){ Write-Host 'Agendador To Do nao estava rodando.' }"
if exist "%LOCALAPPDATA%\AgendadorToDo\runtime.json" del /f /q "%LOCALAPPDATA%\AgendadorToDo\runtime.json"
endlocal
