# Relatório F4 — P-08 / T-P08-003c · correção da F4, tutorial no app e Client ID real

Data: 2026-11-29
Executor: OpenCode
Identidade de commit: `EXECUTOR-P08 <p08@2gestor.local>`
Escopo: corrigir a suíte F4, publicar o tutorial no app e configurar o Client ID +
`Tasks.ReadWrite`. **Sem tools de escrita** (T-P08-004) e **sem login real**.

---

## 1. Status

- **F4 fechada**: `25/25` testes OK (8 da F3 preservados).
- App sobe com `client_id_configured: true`; `/` mostra tutorial + botão de login.
- `opencode mcp list` → `✓ todo connected`; probe stdio cru lista 3 tools e, sem token,
  devolve `Abra INICIAR.bat e faça login no Agendador To Do.`
- Nenhum segredo versionado; commit local feito, **sem push**.
- **Desvio medido vs. brief** (registrado): o brief dizia “23/25, falha única em
  `LOGIN_MESSAGE`”. Na medição, o `import mcp_server` quebrava já na linha 31 e o
  unittest coletava apenas 9 casos (8 F3 + 1 erro de import), escondendo os 17 da F4.
  Além do `LOGIN_MESSAGE`, faltavam em `todo_core.py` as funções F4 (`_with_refresh`,
  `list_tasks`, `get_task`, `TASK_SELECT`, `DEFAULT_TASK_LIMIT`, `DEFAULT_MAX_PAGES`),
  removidas em `fae8d7a` (“manter todo_core F3-only”). Restauradas de `be7d8d9`,
  preservando o tratamento seguro de `invalid_grant` da F3.

## 2. O que mudou

### `todo_core.py`
- `LOGIN_MESSAGE = "Abra INICIAR.bat e faça login no Agendador To Do."` como **fonte
  única** (MCP importa o mesmo nome).
- Bloco F4 restaurado: `_with_refresh` (401 → 1 refresh forçado → `ReauthRequired`),
  `list_tasks` (filtro de concluídas no cliente, `$select` enxuto, `nextLink`,
  `limit`/`max_pages`, `has_more`) e `get_task` (detalhe + `/checklistItems` separado).
- `imports`: `Callable`, `quote`.
- Nada de escrita/delete no Graph.

### `requirements.txt`
- `mcp==2.3.0` adicionado; comentário atualizado para F4 (MCP stdio).

### `config.json`
- `client_id` = `780ad287-54c0-483b-884b-6855eee704a8`.
- `scopes` = `Tasks.ReadWrite offline_access openid profile`.
- `port` 8791 e `authority` `consumers` mantidos.

### `app.py`
- Bloco **“Como conectar (uma vez)”** com 8 passos (Entra, Diretório Padrão, conta
  pessoal, registro, redirect `http://localhost:8791/callback`, public client flows,
  permissões delegadas `Tasks.ReadWrite`/`offline_access`/`openid`/`profile`, colar ID).
- Aviso explícito de que **este app já está configurado** com o Client ID; tutorial
  serve para recriar em outra máquina ou conferir permissões.
- Bloco presente em setup e login; rota `GET /como-conectar` e link “Como conectar”
  no painel de status.
- Textos de escopo e dica de consentimento atualizados para `Tasks.ReadWrite`
  (a UI continua só lendo nesta fase).

## 3. Evidência medida

```text
.venv/Scripts/python.exe -m unittest discover -s tests -v
→ Ran 25 tests in 6.385s — OK

GET /health (app em 127.0.0.1:8791, --no-browser)
→ 200 {"status":"ok","app":"agendador-todo","phase":"F3","port":8791,
   "client_id_configured":true,"logged_in":false,...}

GET /            → 200; marcadores: "Como conectar (uma vez)", "Entrar com Microsoft",
                   "Tasks.ReadWrite", Client ID, "http://localhost:8791/callback"
GET /como-conectar → 200; bloco "Como conectar (uma vez)" presente

opencode mcp list (opencode-cli v2.4.2, na pasta do projeto)
→ ✓ todo  connected

probe stdio cru (initialize + tools/list)
→ 3 tools: todo_list_lists, todo_list_tasks, todo_get_task (readOnlyHint=true)
probe tools/call todo_list_lists sem token
→ isError=true; "Abra INICIAR.bat e faça login no Agendador To Do."
```

Observação operacional: após editar `todo_core.py`, o servidor do OpenCode continuou
exibindo o traceback antigo em `mcp list` (cache do processo). Um toque no
`opencode.json` forçou o reload; o arquivo foi restaurado ao conteúdo original
(`git diff` vazio) e o status passou a `connected`.

## 4. Testes

- `tests/test_f3.py`: 8/8 (DPAPI, PKCE, refresh com rotação, force refresh,
  `invalid_grant`, sem rede, keepalive, ACL).
- `tests/test_mcp.py`: 17/17 (3 tools read-only, campos, `$select`, filtro de
  concluídas, limite, paginação, checklist, sem token, 401→1 refresh, 429,
  somente GET, stdio SDK e stdio cru).
- Total: **25/25**.

## 5. Aceite

- [x] 25/25 testes.
- [x] `/health` 200 com `client_id_configured: true`.
- [x] Tutorial visível em setup/login e acessível em `/como-conectar` + link no status.
- [x] `opencode mcp list` mostra `todo` conectado.
- [x] Probe lista 3 tools; sem token → mensagem de login.
- [x] Nenhum segredo no repo (só Client ID público em `config.json`).
- [x] Commit só da pasta do projeto, sem push.

## 6. Não medido / limites

- **Login real não executado** (Marlon fará); consentimento e `Tasks.ReadWrite` reais
  não validados. O app registration pode ainda não ter a permissão delegada.
- Nenhuma tool de escrita/delete implementada (fica para T-P08-004).
- Graph real não usado; toda a leitura F4 foi contra fake local.
- `mcp list` mostrou cache do servidor após edição; resolvido com reload de config.

## 7. Riscos

1. Se `Tasks.ReadWrite` não estiver em **Permissões de API → Delegadas** no Entra, o
   consentimento falha (`AADSTS65001`); a tela de erro aponta o caminho.
2. Token emitido antes da troca de escopo continua com `Tasks.Read` até novo login.
3. Porta 8791 pode cair para 8792; loopback ignora a porta, mas o path `/callback`
   precisa ser idêntico.
4. `mcp list` pode exibir status antigo até o servidor recarregar a config.

## 8. Próximo passo

1. Marlon conclui a permissão delegada `Tasks.ReadWrite` no app registration e faz o
   login real por `INICIAR.bat`.
2. Validar listas reais e o probe sem token → com token.
3. Só então T-P08-004 (tools de escrita), com confirmação explícita e testes de
   somente-leitura preservados.

---

# Parte 2 — T-P08-004 · Escrita no To Do (tools + modos + audit)

Data: 2026-11-29
Executor: OpenCode
Identidade de commit: `EXECUTOR-P08 <p08@2gestor.local>`
Escopo: 4 tools de escrita no MCP, bloqueios por `settings.json` local, auditoria
`audit.jsonl` e controles no app. **Sem login real e sem Graph real** (fake local).

## 1. Status

- **37/37** testes OK (8 da F3 + 29 da F4).
- 7 tools no servidor: 3 de leitura preservadas + `todo_create_task`,
  `todo_update_task`, `todo_complete_task`, `todo_delete_task`.
- `settings.json` em `%LOCALAPPDATA%\AgendadorToDo` criado com
  `allow_write=true` e `allow_delete=true`; lido **a cada chamada** (sem cache).
- `opencode mcp list` → `✓ todo connected`.
- Nenhum token em `audit.jsonl`, log ou resposta de tool.
- Commit local, sem push.

## 2. O que mudou

### `todo_core.py`
- `settings_path()`, `load_settings()` (sem cache, cria defaults se faltar),
  `save_settings()`, `DEFAULT_SETTINGS`.
- `audit_path()`, `audit(action, list_id, task_id, title)`,
  `read_audit(limit=20)` — JSONL com `at` UTC, ação, IDs e título; falha de
  auditoria não derruba a operação.
- `_graph_request(method, url, access_token, json_body, attempts=3)`:
  401 → um `force_refresh` e nova tentativa; 429 → `Retry-After` (1–10 s);
  204/sem corpo → `{}`; 403/404 com dica acionável; nenhum header/token em log.
- `create_task` (POST, título obrigatório, `body`/`due_date`/`importance`
  opcionais), `update_task` (PATCH só com `title|body|dueDateTime|importance`),
  `complete_task` (PATCH `status=completed`), `delete_task` (DELETE →
  `{"deleted": true}`).
- Validações: título vazio, `importance` fora de low/normal/high, data vazia,
  campo desconhecido e PATCH sem campos retornam `GraphError` curto.

### `mcp_server.py`
- 4 tools novas com `_access_blocked()` lendo `settings.json` antes do token:
  `allow_write=false` → “Escrita desativada no app…”; `allow_delete=false` →
  “Exclusão desativada no app. Ligue 'IA pode apagar'…”.
- `ToolAnnotations(readOnlyHint=False)` nas 4; `destructiveHint=True` só no delete.
- Descrições mandam confirmar antes de apagar e explicam `due_date`/`importance`.
- Instruções do servidor atualizadas; versão 1.1.0; logs só em stderr.

### `app.py`
- Card **“Acesso da IA (MCP)”** com os checkboxes “IA pode criar/editar/concluir”
  e “IA pode apagar” (marcados conforme `settings.json`, default ligados) e o
  aviso “Com estas opções ligadas, o OpenCode pode alterar/apagar tarefas reais.
  Desmarque para bloquear.”
- `POST /config/ai-access` grava `settings.json` (redireciona para `/`).
- Card **“Últimas alterações”** com as 20 linhas de `audit.jsonl` (hora, ação,
  título), mais recentes primeiro. Visível no painel logado.
- Card de acesso também aparece em setup e login; tutorial mantém
  `Tasks.ReadWrite`; textos de “nesta fase só lê” removidos.

### `tests/test_mcp.py`
- Fake Graph agora aceita GET/POST/PATCH/DELETE, guarda corpo e tarefas, e
  devolve 401/429 uma vez também na escrita.
- 12 testes novos (settings, bloqueios, fluxo full + audit, título vazio,
  update sem campos, 401/429 de escrita, leitura no modo full).
- Probes stdio ajustados para 7 tools e annotations.

## 3. Evidência medida

```text
.venv/Scripts/python.exe -m unittest discover -s tests
→ Ran 37 tests in 7.132s — OK

probe stdio (initialize + tools/list), sem token:
→ 7 tools; readOnly=True nas 3 de leitura; todo_delete_task destructive=True

GET /health (app de teste em 127.0.0.1:8899, --no-browser)
→ 200 {"status":"ok","app":"agendador-todo","client_id_configured":true,...}
GET /        → 200; checkboxes name="allow_write"/"allow_delete" e o aviso
GET /        → 200; tutorial "Como conectar (uma vez)" + Tasks.ReadWrite

POST /config/ai-access sem campos → 302; settings {false,false}
POST /config/ai-access ambos      → 302; settings {true,true}

opencode mcp list → ✓ todo connected
%LOCALAPPDATA%\AgendadorToDo\settings.json → {"allow_write": true, "allow_delete": true}
```

## 4. Testes

- `tests/test_f3.py`: 8/8 (inalterado).
- `tests/test_mcp.py`: 29/29, incluindo:
  - 3 leituras preservadas (campos, `$select`, filtro, paginação, checklist);
  - bloqueio total com `allow_write=false` (nenhum POST/PATCH/DELETE);
  - create/update/complete OK e delete bloqueado com `allow_delete=false`;
  - fluxo full com audit na ordem `create → update → complete → delete`;
  - título vazio e update sem campos não chamam o Graph;
  - 401 força 1 refresh e repete; 429 espera `Retry-After` e repete;
  - settings round-trip, defaults criados e leitura sem cache;
  - audit sem `access-old`/`access-refreshed`/`Bearer`/`Authorization`;
  - stdio SDK e stdio cru listando 7 tools.
- Total: **37/37**.

## 5. Aceite

- [x] Todos os testes OK (37/37).
- [x] Leitura (`allow_write=false`) bloqueia as 4 tools de escrita; Graph sem escrita.
- [x] Delete só com `allow_delete=true`; mensagem acionável quando desligado.
- [x] Audit com create/update/complete/delete na ordem e sem segredo.
- [x] 7 tools registradas; probe stdio confirma.
- [x] `opencode mcp list` → `todo connected`.
- [x] `/health` 200 e `/` 200 com os checkboxes.
- [x] `settings.json` real criado fora do repo com os dois `true`.
- [x] Commit só da pasta, sem push.

## 6. Não medido / limites

- **Login real e Graph real não usados**: consentimento `Tasks.ReadWrite`, criação
  real e delete real não validados nesta tarefa.
- O processo do OpenCode que já estava conectado mantém a lista antiga de tools
  até reconectar o MCP; o probe stdio independente (e o teste) já vê as 7.
- “Confirmação antes de apagar” é instrução no prompt/descrição da tool + audit;
  não há trava técnica além de `allow_delete`.
- `settings.json` corrompido cai nos defaults (True) e é regravado no próximo
  POST da UI; não há fail-closed automático.
  → **corrigido em T-P08-004b** (fail-closed + aviso na UI/stderr, sem regravar):
  ver [`RELATORIO-F4-T-P08-004b.md`](RELATORIO-F4-T-P08-004b.md).
- App rodou para verificação em 8899 (8791 não estava em uso); a instância de
  teste foi encerrada e `runtime.json` removido.

## 7. Riscos

1. Sem `Tasks.ReadWrite` delegada no Entra, o 403/consentimento aparece no login
   ou na primeira escrita; as mensagens apontam o caminho.
2. Token antigo com `Tasks.Read` continua bloqueando escrita até novo login.
3. `allow_write`/`allow_delete` são globais (não por lista); um agente com acesso
   total pode apagar qualquer tarefa se `allow_delete` estiver ligado.
4. O fake Graph não reproduz regras reais de `dueDateTime` (fração de segundo,
   fuso); a primeira escrita real deve ser uma tarefa de teste.
5. MCP conectado antes da edição não recarrega tools sozinho.

## 8. Próximo passo

1. Marlon confirma `Tasks.ReadWrite` (Delegadas) e faz login real por `INICIAR.bat`.
2. Criar uma tarefa de teste e concluir; conferir “Últimas alterações”.
3. Apagar a tarefa de teste só depois de confirmar que `allow_delete` está ligado.
4. Avaliar no futuro: limites por lista, reabrir tarefa concluída e tools de lista
   (fora do escopo desta fase).
