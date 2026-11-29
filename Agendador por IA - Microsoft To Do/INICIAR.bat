@echo off
setlocal
cd /d "%~dp0"
rem O harness do OpenCode exporta PYTHONPATH; limpar evita imports fora do .venv.
set "PYTHONPATH="

if not exist ".venv\Scripts\python.exe" (
  echo ERRO: .venv nao encontrado.
  echo Rode:
  echo   py -3.11 -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)

rem Se o app ja estiver no ar, so abre o navegador.
for %%P in (8791 8792) do (
  curl.exe -s -f -o NUL "http://127.0.0.1:%%P/health" >NUL 2>&1
  if not errorlevel 1 (
    echo Agendador To Do ja esta rodando em http://127.0.0.1:%%P/
    start "" "http://127.0.0.1:%%P/"
    exit /b 0
  )
)

start "Agendador To Do" ".venv\Scripts\python.exe" app.py
echo Agendador To Do iniciando em http://127.0.0.1:8791/ ...
echo O navegador abre automaticamente em alguns segundos.
echo Para encerrar, rode PARAR.bat ou feche a janela "Agendador To Do".
endlocal
