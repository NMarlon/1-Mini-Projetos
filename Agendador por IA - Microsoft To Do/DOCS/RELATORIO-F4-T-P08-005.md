# Relatório F4 — P-08 / T-P08-005 · painel rápido + User.Read + anti-duplo-clique

Data: 2026-11-29
Executor: OpenCode
Identidade de commit: `EXECUTOR-P08 <p08@2gestor.local>`
Escopo: tirar o N+1 do painel, incluir `User.Read` no escopo e impedir o
duplo-clique no login. **Nenhuma escrita real no Graph**, sem login novo, sem
renovar/apagar o token real.

---

## RESULTADO

**Concluído.** `GET /` com as **39 listas reais** respondeu em **1,563 s** e
**1,665 s** (duas leituras, limite < 3 s). Suíte **37/37**. `User.Read` está no
`config.json` e na URL de autorização (teste offline). Botão de login desabilita
no submit e mostra “Entrando…”. Callback mostra `error` + `error_description`.
`opencode mcp list` → `✓ todo connected`. Commit local só da pasta, sem push.

## status

- Painel: fast path com **uma única** chamada `GET /me/todo/lists?$top=100`.
- Contagem por lista virou opção explícita (`include_counts=true`), fora do
  caminho crítico do painel e do default do MCP.
- Escopo real: `Tasks.ReadWrite User.Read offline_access openid profile`.
- Login: formulário com botão desabilitado + “Entrando…” no submit.
- Erro OAuth: detalhe sempre mostra `error` e `error_description` (com aviso
  quando a Microsoft não manda descrição) e dica específica para `server_error`.
- App do Marlon na **8791 não foi tocado**; a medição usou **8899** e foi encerrada.

## arquivos_alterados

- `todo_core.py`
  - `list_todo_lists(access_token, include_counts=False)`: default só a listagem;
    `include_counts=true` preserva `total/open/truncated`.
  - `DEFAULT_SCOPES` alinhado ao escopo real (inclui `Tasks.ReadWrite` e `User.Read`).
- `mcp_server.py`
  - `todo_list_lists(include_counts: bool = False)` repassa a opção ao núcleo;
    descrição documenta o custo de `include_counts=true`.
- `app.py`
  - `GET /` chama `include_counts=False`.
  - Painel mostra **nome, id e wellKnownListName**, sem colunas de contagem.
  - Login: `<form method="get" action="/login">` com botão desabilitado e texto
    “Entrando…” no `onsubmit`; CSS `.btn:disabled`.
  - Callback: detalhe `error:` + `error_description:` (ou aviso de ausência);
    `_oauth_hint` ganhou caso `server_error`/`temporarily_unavailable`.
  - Tutorial e textos citam `User.Read`.
- `config.json`
  - `scopes` = `Tasks.ReadWrite User.Read offline_access openid profile`.
- `tests/test_f3.py`
  - Fixtures com o escopo novo; `test_pkce_and_authorize_url` valida
    `Tasks.ReadWrite` **e** `User.Read` na URL de autorização.
- `tests/test_mcp.py`
  - `test_todo_list_lists_fields` valida o default rápido (sem `total/open`,
    uma chamada de listas, nenhum `/tasks`) e as contagens via
    `include_counts=true`.
- `DOCS/RELATORIO-F4-T-P08-005.md` (este relatório).

## comandos_executados

```powershell
# suíte (3 execuções)
.venv/Scripts/python.exe -m unittest discover -s tests
# run1: Ran 37 tests in 8.240s  OK
# run2: Ran 37 tests in 7.678s  OK
# run3: Ran 37 tests in 8.833s  OK

# medição real só de leitura, token real, porta 8899
.venv/Scripts/python.exe app.py --port 8899 --no-browser
# (em outro processo)
# /health -> 200 logged_in True port 8899
# GET / (leitura 1) -> 200, 1.563 s, 39 listas
# GET / (leitura 2) -> 200, 1.665 s, 39 listas
taskkill /PID <pid_do_8899> /F          # encerra só a instância 8899

"$LOCALAPPDATA/Programs/ai.opencode.desktop/resources/opencode-cli.exe" mcp list
# ✓ todo  connected
```

Checagem offline da UI (sem Graph):

```text
login_markers True   # 'Entrando…', id="login-btn", disabled=true, User.Read
callback_status 400
callback_detail True # 'error: server_error' e 'error_description: boom'
callback_hint True   # dica para a primeira tentativa já concluída
```

## evidencia

```text
health 200 logged_in True port 8899
read1 status 200 seconds 1.563 lists 39
read2 status 200 seconds 1.665 lists 39
```

- Nenhum nome de lista/tarefa foi impresso; só status, tempo e contagem.
- A instância 8899 usou o `token.bin` real já salvo (sem `TODO_HOME` fake).
  O access token ainda estava válido (`access_valid True`), então **não houve
  refresh** durante a medição.
- `runtime.json` real foi salvo em backup antes da medição e restaurado depois;
  a porta 8791 continuou LISTENING durante e após o teste.
- Graph: somente `GET /me/todo/lists` (e `/tasks` apenas no teste fake com
  `include_counts=true`). Nenhum POST/PATCH/DELETE real.

## nao_testado

- **Re-login real com `User.Read`**: não foi feito (proibido pelo brief). A
  validação é offline: o `scope` da URL de autorização agora contém `User.Read`.
  Enquanto o token atual não for renovado por novo login, `account` segue vazio
  (cosmético) e o `/me` continua falhando por falta de `User.Read` no token.
- **App real na 8791 com o código novo**: a instância em execução continua com o
  código antigo em memória; só verá o painel rápido/anti-duplo-clique depois de
  reiniciar (`PARAR.bat` + `INICIAR.bat`).
- Escrita real (create/update/complete/delete): fora do escopo e não executada.

## riscos

- O token atual não tem `User.Read`: até o próximo login o e-mail aparece como
  “(conta não identificada)”. Listas e escrita seguem funcionando.
- O painel deixou de mostrar contagens. Quem quiser contagem usa a tool
  `todo_list_lists` com `include_counts=true` (uma chamada por lista, lento com
  39 listas).
- O processo MCP já conectado ao OpenCode pode manter o schema antigo da tool
  (`todo_list_lists` sem `include_counts`) até o servidor ser reiniciado; o
  arquivo e o `mcp list` já refletem a versão nova.
- O formulário desabilita o botão no navegador; se o `/login` falhar antes de
  redirecionar, é preciso recarregar a página para tentar de novo (comportamento
  intencional para evitar clique duplo).

## proximo_passo

1. Marlon reinicia o app (8791) para carregar o painel rápido e o login protegido.
2. No próximo login, consentir `User.Read`; o e-mail deve aparecer no painel.
3. Só então retomar o teste real de escrita (T-P08-004), se desejado.
