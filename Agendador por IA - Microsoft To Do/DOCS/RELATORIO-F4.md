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
