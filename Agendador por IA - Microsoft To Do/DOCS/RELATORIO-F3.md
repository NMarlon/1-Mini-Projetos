# Relatório F3 — P-08 / T-P08-002 · login, UI e persistência do token

Data: 2026-11-29  
Executor: OpenCode  
Identidade de commit: `EXECUTOR-P08 <p08@2gestor.local>`
Escopo: **F3 fase 1**. **Sem MCP / F4.** Não foi criado `mcp_server.py`; `opencode.json` não foi tocado.

---

## 1. O que foi feito

### Arquitetura (A) aprovada

Pacote Python único; `app.py` + `todo_core.py`; UI em `127.0.0.1`; token DPAPI;
`Tasks.Read`; authority `consumers`; **sem client secret**.

### `todo_core.py`

- **Config não secreta** (`config.json`): `client_id`, `port`, `scopes`,
  `authority`. `client_id` vazio por default. Validação de GUID para o Client ID.
- **Authorization code + PKCE**:
  - `code_verifier` aleatório (43–128), `code_challenge = BASE64URL(SHA256(verifier))`,
    `code_challenge_method=S256`;
  - `state` aleatório (`secrets.token_urlsafe(32)`), guardado em memória na app e
    conferido no `/callback` (com TTL de 10 min);
  - `authorize` em
    `https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize`;
  - `token` em `https://login.microsoftonline.com/consumers/oauth2/v2.0/token`,
    `grant_type=authorization_code`, `code_verifier`, **sem `client_secret`**;
  - renovação `grant_type=refresh_token`, mesmo `client_id`, sem segredo;
  - scopes padrão `Tasks.Read offline_access openid profile`; `redirect_uri`
    `http://localhost:<porta>/callback`.
- **Token store DPAPI**:
  - `CryptProtectData` / `CryptUnprotectData` via `ctypes`, **escopo do usuário**
    (não `CRYPTPROTECT_LOCAL_MACHINE`), `CRYPTPROTECT_UI_FORBIDDEN`, entropia fixa;
  - arquivo `%LOCALAPPDATA%\AgendadorToDo\token.bin`;
  - **escrita atômica**: temp no mesmo diretório + `os.fsync` + `os.replace`;
  - **ACL via `icacls`**: `/inheritance:r`, `/grant:r USUARIO:(OI)(CI)F`;
  - **lock entre processos**: `msvcrt.locking(fd, LK_LOCK, 1)` / `LK_UNLCK` sobre
    `token.lock`, com **re-leitura do token dentro do lock**;
  - `get_access_token()` renova **5 min antes** (`REFRESH_WINDOW_SECONDS=300`),
    não só em 401; `force_refresh` suportado;
  - **rotação**: cada refresh grava o novo refresh token imediatamente e sobrescreve
    o blob; o antigo não sobrevive; resposta sem novo refresh token reusa o atual;
  - `invalid_grant` (e `interaction_required`/`consent_required`/`login_required`)
    → **apaga `token.bin`** e levanta `ReauthRequired` acionável ("entre de novo");
  - erros de rede/5xx **não** apagam o token;
  - **nunca** grava token em `.env`, `config.json`, variável de ambiente, `status.json`
    ou log; `token_status()` nunca devolve token.
- **Status**: `account`, `last_refresh`, `refresh_expires_at` (`last_refresh + 90 dias`,
  informativo), `access_expires_at`, `auto_renew`, `logged_in`.
- **Microsoft Graph (somente leitura)**: `GET /me`, `GET /me/todo/lists`,
  `GET /me/todo/lists/{id}/tasks`, paginação `@odata.nextLink`, `$select`,
  `Retry-After` em 429, `nextLink` cap; contagem de tarefas total e abertas por lista.
- `_env.py` limpa `PYTHONPATH` herdado antes de imports de terceiros (o harness
  exporta um site-packages que contaminaria o `.venv`).

### `app.py` (Flask, `127.0.0.1`, sem MCP)

- **Sem Client ID válido** → tela de setup **"Cole o Application (client) ID"**
  com validação de GUID, passo a passo do Entra e a **redirect exata**
  `http://localhost:8791/callback` (path comparado; porta ignorada no matching
  de loopback); `POST /setup` rejeita GUID inválido (HTTP 400); trocar Client ID
  com token existente descarta o token anterior.
- **Botão "Entrar com Microsoft"** → `GET /login` monta PKCE + `state`, abre o
  navegador no `authorize` da Microsoft; **`/callback`** valida `state`, troca `code`,
  grava token (com e-mail da conta), erro claro (`error`, `error_description`, dicas
  `AADSTS65001` consentimento, `AADSTS50011` redirect, `invalid_client`, estado
  inválido/expirado, `no_refresh_token`, rede).
- **Logado**: e-mail da conta, **listas do To Do com contagem de tarefas**
  (total + abertas), **renovação automática ativa/inativa**, última renovação,
  estimativa de +90 dias, botão **Renovar token agora** (força refresh com rotação),
  botão **Sair** (`POST /logout`, apaga `token.bin`); link "Atualizar listas".
- `GET /health` → **HTTP 200 JSON** (`status`, `port`, `client_id_configured`,
  `logged_in`, `phase`, `time`).
- **Porta**: `8791` (não 8765, que é do Terabox); fallback **`8792`** se ocupada;
  avisa; `runtime.json` (pid/porta) em `%LOCALAPPDATA%\AgendadorToDo`.
- Sem CSRF token porque app local de usuário único; `state` do OAuth protege o callback.

### `keepalive.py`

- `--check`: **não renova**; exit **0** logado, **2** sem token, **1** erro.
- `--refresh`: força renovação; exit **0/2/1** com motivo; `ReauthRequired` → 2;
  rede/servidor → 1 preservando token.
- Grava **`status.json`** em `%LOCALAPPDATA%\AgendadorToDo`:
  `ok`, `mode`, `account`, `last_refresh`, `refresh_expires_at`, `checked_at`,
  `message`; **sem token**.
- Sem token → mensagem clara apontando `INICIAR.bat` / "Entrar com Microsoft".

### `INICIAR.bat` / `PARAR.bat`

- `INICIAR.bat`: `cd /d %~dp0`, limpa `PYTHONPATH`, valida `.venv`, se já estiver no
  ar abre o navegador, `start` app, **abre `http://127.0.0.1:<porta>`** (app também
  `webbrowser.open`); verifica `curl /health`.
- `PARAR.bat`: mata pid de `runtime.json` (só `python*`), fallback listener 8791/8792,
  remove `runtime.json`.

### `instalar-tarefa.ps1` / `remover-tarefa.ps1`

- Tarefa **semanal `AgendadorToDo-KeepAlive`** (`-DayOfWeek Sunday -At 12:00`,
  ajustável), **usuário atual**, `-LogonType Interactive`, `-RunLevel Limited`,
  **`-StartWhenAvailable`**, `-AllowStartIfOnBatteries`,
  `-DontStopIfGoingOnBatteries`, `ExecutionTimeLimit 10 min`, `-Force`,
  **`-WhatIf`** (`SupportsShouldProcess`), `-TaskName`.
- Action: `.venv\Scripts\python.exe "keepalive.py" --refresh`, `WorkingDirectory` projeto.
- **Sem admin.** **Tarefa real `AgendadorToDo-KeepAlive` não foi instalada** (sem token).
- `remover-tarefa.ps1` remove por `-TaskName`, idempotente, `-WhatIf`.

### `.venv`, `requirements.txt`, `.gitignore`

- `.venv` Python **3.11.9**; `requirements.txt` pinado (`Flask==3.1.3`, `Werkzeug==3.1.9`,
  `requests==2.34.2`, `blinker==1.9.0`, `itsdangerous==2.2.0`, `Jinja2`/`MarkupSafe`
  transitivos via Flask, `certifi`, `charset-normalizer`, `idna`, `urllib3`); DPAPI via
  **`ctypes`, sem `pywin32`**; UI Flask + stdlib.
- `.gitignore`: `.venv/`, `data/`, `*.bin`, `token*`, `.env`, `__pycache__/`,
  `config.local.json`, `status.json`, `runtime.json`, `logs/`, `*.log`.
- `config.json` (não secreto) versionado; **nenhum token** versionado.

### `tests/test_f3.py`

8 testes, **sem conta real e sem Graph**, estado temporário (`TODO_HOME`/`TODO_CONFIG`):
DPAPI round-trip + anti-texto-claro; PKCE + authorize; **refresh renova e substitui**
(fake local `POST /consumers/oauth2/v2.0/token`); `force_refresh`; `invalid_grant`
limpa + erro; access válido não chama rede; `keepalive --check` 2/0 + `status.json`;
localização + `icacls`. **Sem `print` de segredo.**

---

## 2. Comandos executados (evidência medida nesta sessão)

```powershell
# ambiente autorizado
py -3.11 -m venv .venv
$env:PYTHONPATH=$null
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install flask requests
.\.venv\Scripts\python.exe -m pip install --ignore-installed requests==2.34.2
.\.venv\Scripts\python.exe -m pip freeze
# Python 3.11.9; .venv Python 3.11.9; PYTHONPATH limpo (harness injetava site-packages)

# testes
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_f3.py -v
# → Ran 8 tests in ~1.2s, OK
.\.venv\Scripts\python.exe -m py_compile todo_core.py app.py keepalive.py _env.py tests\test_f3.py

# app + acceptance 1
cmd /c INICIAR.bat
curl.exe -s http://127.0.0.1:8791/health
# → 200 {"status":"ok","app":"agendador-todo","phase":"F3","port":8791,
#   "client_id_configured":false,"logged_in":false,...}
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8791/
# → 200; marcadores: "Application (client) ID", "http://localhost:8791/callback",
#   tela de setup presente; sem "Entrar com Microsoft" sem Client ID
cmd /c PARAR.bat
# → processo encerrado; sem listener 8791/8792

# app isolado + setup (não toca config.json do projeto)
# TODO_HOME + TODO_CONFIG temp; POST /setup client_id inválido → 400 + mensagem
# POST /setup GUID válido → redirect; / → "Entrar com Microsoft"
# GET /login → 302 Location https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize?
#   client_id=...&response_type=code&redirect_uri=http%3A%2F%2Flocalhost%3A8791%2Fcallback&
#   response_mode=query&scope=Tasks.Read+offline_access+openid+profile&state=...&
#   code_challenge=...&code_challenge_method=S256

# acceptance 2 — DPAPI round-trip + anti-texto-claro (TODO_HOME temp)
# token_file=...\token.bin
# roundtrip_refresh_match=True  roundtrip_account_match=True
# blob_len=588  contains_refresh_token_string=False
# contains_secret_bytes=False  contains_access_bytes=False  contains_plain_json=False
icacls <tmp-dir>   # DESKTOP-P05PR2E\Marlon:(OI)(CI)(F)   [inheritance removida]

# acceptance 3 — refresh com expirado simulado (fake local; teste unittest)
# get_access_token → 'access-new'; refresh_token old-rt → refresh-new;
# blob antigo sobrescrito; 'old-rt' não aparece no arquivo; force_refresh → refresh-newer;
# invalid_grant → token.bin removido + ReauthRequired "entre de novo"

# acceptance 4 — keepalive sem token / com token
.\.venv\Scripts\python.exe .\keepalive.py --check
# → exit 2; "Sem token. Abra INICIAR.bat e clique em 'Entrar com Microsoft'."
#   (estado real sem token em %LOCALAPPDATA%\AgendadorToDo; também exit 2 sem Client ID)
# TODO_HOME temp + token fake + TODO_CONFIG GUID:
.\.venv\Scripts\python.exe .\keepalive.py --check
# → exit 0; "Logado: marlon@example.com ..."
# status.json gerado em %LOCALAPPDATA%\AgendadorToDo sem token

# acceptance 5 — tarefa de teste (sem admin)
powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1 -WhatIf
# → What if ... Register-ScheduledTask ... Sem criar tarefa
#   (tarefa real não existe depois do -WhatIf)
powershell -NoProfile -ExecutionPolicy Bypass -File .\instalar-tarefa.ps1 -TaskName AgendadorToDo-KeepAlive-TESTE
Get-ScheduledTask -TaskName AgendadorToDo-KeepAlive-TESTE
# → State Ready; Trigger MSFT_TaskWeeklyTrigger; Principal MSFT_TaskPrincipal2
Get-ScheduledTaskInfo -TaskName AgendadorToDo-KeepAlive-TESTE
# → LastTaskResult=267011 (SCHED_S_TASK_HAS_NOT_RUN), NumberOfMissedRuns=0, NextRunTime=...
Start-ScheduledTask -TaskName AgendadorToDo-KeepAlive-TESTE
Get-ScheduledTaskInfo -TaskName AgendadorToDo-KeepAlive-TESTE
# → LastRunTime=agora; LastTaskResult=2 (sem token); State Ready
#   status.json ok=false "Sem token..."
powershell -NoProfile -ExecutionPolicy Bypass -File .\remover-tarefa.ps1 -TaskName AgendadorToDo-KeepAlive-TESTE
# → removida; não lista; repetição: "nada a remover"
Get-ScheduledTask -TaskName AgendadorToDo-KeepAlive*   # → nenhuma tarefa
# usuário: DESKTOP-P05PR2E\Marlon; LogonType Interactive; StartWhenAvailable
```

### `.gitignore` / git

```powershell
git check-ignore -v .venv data data/token.bin token.bin __pycache__/x.pyc .env config.local.json status.json runtime.json logs
# todas ignoradas pelo .gitignore do projeto
git ls-files | Select-String -Pattern 'token|\.bin|\.env'   # → vazio
# %LOCALAPPDATA%\AgendadorToDo\token.bin não existe no real; não há token.bin no repo
```

---

## 3. Regras de persistência (Marlon)

- **Renovação proativa**, nunca só no 401: `get_access_token` renova 5 min antes; keepalive semanal.
- Cada refresh grava o **novo** refresh token **imediatamente**; o antigo é sobrescrito; lock + re-leitura.
- Tarefa semanal `AgendadorToDo-KeepAlive` impede 90 dias sem uso; **sem token** sai **2** com mensagem clara.
- **Limite honesto:** >90 dias sem renovação (máquina desligada + tarefa sem rodar) = **login de novo**.
- **Nunca** guardar token em `.env`, `config.json`, variável de ambiente ou log; `status.json` não tem token.
- DPAPI protege contra **outro usuário**, disco/backup copiado e sync acidental; **não** contra malware
  rodando como o próprio Marlon. Token é por usuário + máquina.

---

## 4. Não testado / não medido

- **Login real com Microsoft: não testado — falta Client ID.** Não foi criado app registration no Entra;
  nenhuma conta Microsoft pessoal real foi usada; não houve consentimento real.
- `AADSTS65001`, `AADSTS50011`, `invalid_client`, `no_refresh_token`, `/callback` real da Microsoft,
  porta ignorada no matching de loopback com Client ID real: **não testado**.
- **Microsoft Graph com token real**, listas reais, contagem real, paginação real, 429 real,
  e-mail real da conta: **não testado**. Contagem via Graph coberta por leitura de código + testes sem Graph.
- **Tarefa real `AgendadorToDo-KeepAlive` não foi instalada** (sem token). Só a de teste
  `AgendadorToDo-KeepAlive-TESTE`, criada/`Get-ScheduledTaskInfo`/rodada/removida.
- **`invalid_grant` real da Microsoft** não testado; simulado com fake local. `invalid_grant` real pós-90 dias
  desconhecido; limite documentado.
- **Concorrência real** do `msvcrt.locking` entre processos não estressada; desenho + re-leitura.
- **DPAPI entre máquinas/usuários** não testado (deveria falhar ao decifrar). `icacls` testado; não há
  teste com outro usuário Windows.
- `refresh_expires_at` = +90 dias informativo; revogação do serviço/re-login interativo não medidos.
- **MCP / F4** fora de escopo; OpenCode não configurado; `mcp_server.py`/`opencode.json` não tocados.
- `INICIAR.bat` no ambiente do Marlon após `PARAR.bat` etc. testado aqui; não em máquina "fria" sem venv
  (script só imprime instrução).
- `git push` **não** executado; commit só da pasta do projeto com identidade `EXECUTOR-P08`.

---

## 5. Riscos

1. **Sem Client ID não há login**; app registration é manual no Entra (conta pessoal + Personal only +
   redirect `http://localhost:8791/callback` + `Allow public client flows` + `Tasks.Read`/`offline_access`/
   `openid`/`profile`); app pode aparecer como "não verificado".
2. Porta 8791 pode cair para **8792**; porta ignorada no matching de loopback, mas login real não testado.
3. Refresh exige rede; revogação pelo serviço ou >90 dias sem uso exige novo login.
4. `Tasks.Read` somente leitura; nada cria/edita tarefas.
5. DPAPI + ACL não protege contra malware como o usuário.
6. Renovação atômica + lock reduz corrida, mas não prova under stress.
7. Contagem trunca em 50 páginas (5000 itens) por lista; marca `+`.
8. `PYTHONPATH` injetado precisa ser limpo (app/bat limpam; `_env.py` defensivo).

---

## 6. Próximo passo

1. Marlon cria o app registration no Entra e cola o **Application (client) ID** na tela de setup.
2. `INICIAR.bat`, **Entrar com Microsoft**, consentir `Tasks.Read` + OpenID.
3. Validar listas/contagem, `status.json`, `keepalive.py --refresh`, instalar tarefa real
   `instalar-tarefa.ps1` (só com token), `-WhatIf`.
4. Só então **F4** (MCP `mcp_server.py`, `opencode.json` `mcp.servers`, 3 tools read-only).
