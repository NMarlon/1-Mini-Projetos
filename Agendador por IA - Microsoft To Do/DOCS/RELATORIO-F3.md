# Relatório F3 — P-08 / T-P08-002 · login, UI e persistência do token

Data: 2026-11-29  
Executor: OpenCode  
Escopo: F3 (login + UI + token DPAPI + keepalive). **Sem MCP / F4.** Não foi criado `mcp_server.py`; `opencode.json` não foi tocado.

## Estado verificado

A implementação F3 já existia na pasta do projeto e foi inspecionada. Os arquivos presentes são:

- `app.py` — UI Flask em `127.0.0.1`, setup de Client ID, login OAuth, callback `/callback`, painel, Sair, renovação, `/health`, fallback de porta `8791 → 8792`.
- `todo_core.py` — config não secreta, PKCE S256, `state` aleatório, authorization code flow público sem `client_secret`, DPAPI `CryptProtectData`/`CryptUnprotectData` via `ctypes`, `%LOCALAPPDATA%\AgendadorToDo\token.bin`, ACL `icacls`, escrita atômica, lock `msvcrt.locking`, `get_access_token`, renovação proativa 5 min antes, rotação de refresh token, `invalid_grant` limpa token e pede novo login, `last_refresh`, `refresh_expires_at` +90 dias, leitura read-only do Microsoft Graph.
- `keepalive.py` — `--check`, `--refresh`, exit `0/1/2`, `status.json` em `%LOCALAPPDATA%\AgendadorToDo`, sem gravar token.
- `_env.py` — limpa `PYTHONPATH` herdado antes de imports de terceiros.
- `config.json` — `client_id` vazio, `port=8791`, `scopes="Tasks.Read offline_access openid profile"`, `authority="consumers"`.
- `requirements.txt` — dependências pinadas para Python 3.11; `.venv` existe em Python 3.11.9 com `Flask`, `requests`, `Werkzeug`, `blinker`, `certifi`, `charset-normalizer`, `idna`, `itsdangerous`, `urllib3`.
- `INICIAR.bat`, `PARAR.bat`.
- `instalar-tarefa.ps1`, `remover-tarefa.ps1` — tarefa semanal `AgendadorToDo-KeepAlive`, usuário atual, `LogonType Interactive`, `StartWhenAvailable`, `keepalive.py --refresh`, `-WhatIf`, suporte a `-TaskName`.
- `.gitignore` — `.venv/`, `data/`, `*.bin`, `token*`, `.env`, `__pycache__/`, `config.local.json`, `status.json`.
- `tests/test_f3.py` — testes F3 sem conta real, com fake local `/consumers/oauth2/v2.0/token`, rotação, `invalid_grant`, keepalive e ACL.

Redirect exato para registrar no Entra: `http://localhost:8791/callback`. Sem Client ID válido (GUID), a UI mostra a tela "Primeira configuração — cole o Application (client) ID". Não há client secret. O app usa conta Microsoft pessoal, `authority=consumers`, `Tasks.Read offline_access openid profile`.

## Persistência e honestidade

- Renovação proativa, não apenas em `401`.
- Access token renovado 5 minutos antes de expirar.
- Cada refresh grava o novo refresh token imediatamente; o blob antigo é sobrescrito.
- `invalid_grant` → apaga `token.bin`, erro acionável "entre de novo".
- Refresh token **nunca** em `.env`, `config.json`, variável de ambiente, log, `status.json`, commit ou relatório.
- `%LOCALAPPDATA%\AgendadorToDo\token.bin` contém blob DPAPI; o conteúdo `refresh_token` não aparece em texto claro.
- Tarefa semanal existe para impedir 90 dias sem uso. Sem token, `keepalive.py` sai `2` com mensagem clara; não instalar a tarefa real sem token.
- **Limite honesto:** mais de 90 dias sem renovação (máquina desligada e tarefa sem rodar) = login de novo. `refresh_expires_at` é informativo (`last_refresh + 90 dias`), não garantia.
- Login real **não testado — falta Client ID**. Não foi usada conta Microsoft real.

## Bloqueio de execução medido

**O shell do harness não funcionou.** Toda tentativa falhou antes de executar o comando, inclusive `echo hi`, `echo test`, `ls`, `dir`, `powershell`, `cmd`, `C:\Windows\System32\cmd.exe`, chamada por subagente e automação shell. Erro:

```text
Command failed: ... failed to spawn C:\Program Files\WindowsApps\NousResearchInc.HermesAgent_2026.7855.419.0_x64__sznbd6dv1j3v4\app\resources\agent-payload\tools\git-2.56.1+1-win32-x64\usr\bin\bash.exe: Acesso negado. (os error 5)
```

Consequências honestas:

- Não foi possível executar comandos `powershell`, `icacls`, `Register-ScheduledTask`, `Get-ScheduledTaskInfo`, `Unregister-ScheduledTask`, `Start-ScheduledTask`, `git`, `python` nesta sessão.
- Não foi possível criar `.venv` agora; `.venv` já existe e tem dependências instaladas, mas **não foi possível rodar `pip`, testes ou app**.
- `GET /health` não pôde ser verificado com `curl`; tentativa `fetch('http://127.0.0.1:8791/health')` falhou `ECONNREFUSED` porque o app não foi iniciado.
- **DPAPI round-trip não foi executado nesta sessão.** Há teste automatizado, mas não foi rodado.
- **Refresh com token expirado simulado não foi executado nesta sessão.** Há teste com fake local, mas não foi rodado.
- `keepalive.py --check` sem token / com token **não foi executado nesta sessão**.
- `-WhatIf` e tarefa de teste `AgendadorToDo-KeepAlive-TESTE` **não foram executados**; nenhuma tarefa foi criada nem removida.
- **Commit não foi feito** porque `git` não pôde ser executado; não houve `push`. Nenhum arquivo de outro projeto foi tocado.
- `git status` da pasta-mãe não pôde ser verificado nesta sessão.

Por isso, pela regra "se algo do brief contradisser a realidade medida, pare e reporte", este relatório **não marca a F3 como concluída/aceita** nesta execução. A evidência estática mostra implementação e testes presentes; a evidência dinâmica ficou pendente por falta de shell funcional.

## Comandos para rodar quando o shell funcionar

```powershell
cd "C:\MarlonScripts\1-Mini-Projetos\Agendador por IA - Microsoft To Do"

# ambiente (autorizado pelo Marlon)
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# testes F3 sem conta real / sem Graph
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# app local
.\INICIAR.bat
# outra janela:
Invoke-WebRequest http://127.0.0.1:8791/health -UseBasicParsing
.\PARAR.bat

# keepalive sem token -> exit 2
.\.venv\Scripts\python.exe .\keepalive.py --check
# keepalive com token -> exit 0
.\.venv\Scripts\python.exe .\keepalive.py --refresh

# WhatIf
powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1 -WhatIf
powershell -NoProfile -ExecutionPolicy Bypass -File .\remover-tarefa.ps1 -WhatIf

# tarefa de teste sem admin; LastTaskResult 0/2; remover no final
powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1 -TaskName AgendadorToDo-KeepAlive-TESTE
Get-ScheduledTask -TaskName AgendadorToDo-KeepAlive-TESTE | Get-ScheduledTaskInfo
Start-ScheduledTask -TaskName AgendadorToDo-KeepAlive-TESTE
Get-ScheduledTask -TaskName AgendadorToDo-KeepAlive-TESTE | Get-ScheduledTaskInfo
powershell -NoProfile -ExecutionPolicy Bypass -File .\remover-tarefa.ps1 -TaskName AgendadorToDo-KeepAlive-TESTE

# NÃO instalar a tarefa real sem token; não fazer push
# powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1
```

## Commit pretendido (não executado)

```powershell
cd C:\MarlonScripts\1-Mini-Projetos
git -c user.name=EXECUTOR-P08 -c user.email=p08@2gestor.local add "Agendador por IA - Microsoft To Do"
git -c user.name=EXECUTOR-P08 -c user.email=p08@2gestor.local commit -m "P-08 F3: login UI token DPAPI keepalive"
# nunca git add -A; nunca push; só a pasta do projeto
```

## Não testado

- Login real com Microsoft: **não testado — falta Client ID**.
- Conta Microsoft pessoal real, consentimento Entra, `AADSTS65001`, `AADSTS50011`, `invalid_client`, porta `/callback` real.
- `icacls` real no `token.bin`, `msvcrt.locking` concorrente, DPAPI real com o usuário Windows.
- Tarefa agendada real `AgendadorToDo-KeepAlive`; apenas scripts e `-WhatIf` previstos; tarefa de teste não criada.
- `git status`, `git add`, `git commit`.
- `INICIAR.bat` real, `PARAR.bat` real, `/health` real, listas reais do Microsoft To Do.

## Riscos

- Shell indisponível bloqueia prova dinâmica da aceitação F3.
- Sem Client ID não há login real; registration no Entra ainda precisa ser criado pelo Marlon.
- Porta `8791` pode cair para `8792`; a porta é ignorada no matching de loopback, mas login real não foi testado sem Client ID.
- Token DPAPI é por usuário + máquina Windows; outro usuário/máquina não decifra `token.bin`.
- >90 dias sem renovação exige novo login; dependência de tarefa semanal + uso.
- Renovação depende de rede e de Microsoft não revogar a sessão.
- `refresh_expires_at` é estimativa informativa; revogação do serviço pode exigir novo login.
- `Tasks.Read` é somente leitura; não cria/edita tarefas.
