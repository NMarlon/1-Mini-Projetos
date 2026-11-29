# Relatório F4 — P-08 / T-P08-004b · probe cru estável + settings fail-closed

Data: 2026-11-29
Executor: OpenCode
Identidade de commit: `EXECUTOR-P08 <p08@2gestor.local>`
Escopo: eliminar o flake de `test_raw_stdio_one_line_json_no_extra_stdout` e tornar
`settings.json` corrompido **fail-closed**. Sem features novas, sem login/Graph reais.

---

## 1. Status

- Suíte **37/37 em 3 execuções** (as três coladas abaixo).
- Probe cru rodou **10/10** vezes isolado, sem `StopIteration`.
- `settings.json` com JSON inválido → escrita e delete bloqueados; leitura segue;
  arquivo **não** é sobrescrito; aviso no `stderr` e na UI.
- `/health` 200; 7 tools no `tools/list`; `opencode mcp list` → `✓ todo connected`.
- Commit só da pasta, identidade `EXECUTOR-P08`, **sem push**.

## 2. O que mudou

### `tests/test_mcp.py` — probe cru determinístico
- `subprocess.run(input=...)` trocado por `Popen` com `stdin`/`stdout` interativos:
  escreve `initialize`, espera a resposta `id=1` (timeout 30 s), escreve
  `notifications/initialized` + `tools/list`, espera `id=3`, só então fecha o stdin.
- Thread leitora drena `stdout` para uma fila; cada linha é `json.loads` — a checagem
  de "todo stdout é JSON, nada extra" continua valendo para todas as linhas vistas.
- `stderr` vai para arquivo (evita pipe cheio) e entra nas mensagens de falha.
- Causa do flake registrada: mandar as três mensagens de uma vez e fechar o stdin
  fazia o servidor encerrar por EOF antes de responder `tools/list`.

### `todo_core.py` — settings fail-closed
- `load_settings()`:
  - ausente → `{allow_write: True, allow_delete: True}` e cria o arquivo (inalterado);
  - válido → exatamente o que está no arquivo (inalterado);
  - JSON inválido / não-objeto / ilegível → `{allow_write: False, allow_delete: False}`,
    aviso no `stderr` (uma vez por versão do arquivo) e **sem regravar**.
- Novos auxiliares: `INVALID_SETTINGS`, `INVALID_SETTINGS_MESSAGE`, `_parse_settings`,
  `_warn_invalid_settings` (dedupe por `mtime_ns` + tamanho) e `settings_problem()`
  (mensagem curta para a UI/​MCP sem reinterpretar o arquivo).
- `save_settings()` inalterado: é o caminho explícito de correção (UI).

### `mcp_server.py`
- `_access_blocked()`: com `settings_problem()` ativo devolve
  `Configuração de acesso inválida; escrita bloqueada até corrigir. Abra o Agendador
  To Do e salve as opções de acesso da IA de novo.` em vez do genérico
  "Escrita desativada no app" (que ficaria enganoso numa corrupção).
- As 4 tools de escrita já consultam `_access_blocked()` a cada chamada; nada mais mudou.

### `app.py`
- `ai_access_card()` mostra
  `Configuração de acesso inválida; escrita bloqueada até corrigir` + detalhe
  (`settings.json está corrompido (JSON inválido).`) e pede para salvar as opções.
- Nenhuma página regrava o arquivo sozinha; só o POST `/config/ai-access`.

### Testes (mantidos em **37**)
- A cobertura de corrupção entrou no teste existente de settings, renomeado para
  `test_settings_roundtrip_and_corrupted_fail_closed` (o brief exige 37/37; criar
  método novo daria 38). Ele cobre: fail-closed no `load_settings`, aviso no `stderr`,
  arquivo intacto, as **4 tools de escrita** retornando erro com a mensagem nova e
  `todo_list_tasks` (leitura) funcionando, sem PATCH/DELETE no Graph fake.

## 3. Provas

### 3.1 Suíte 3×

```
run1 exit=0
run2 exit=0
run3 exit=0
Ran 37 tests in 7.954s
OK
Ran 37 tests in 8.295s
OK
Ran 37 tests in 7.564s
OK
```

(execuções anteriores, também 37/37: `7.295s`, `8.977s`, `9.600s` e
`7.032s`, `7.563s`, `7.180s` — todas `OK`)

### 3.2 Probe cru isolado, 10 execuções

```
Ran 1 test in 1.096s
OK
OK OK OK OK OK OK OK OK OK OK
```

### 3.3 Settings corrompido (app real, porta 8899, `TODO_HOME` temporário)

```
health=200
{"status": "ok", "app": "agendador-todo", "phase": "F3", "port": 8899,
 "client_id_configured": true, "logged_in": false, ...}
UI:    Configuração de acesso inválida; escrita bloqueada até corrigir
detalhe: settings.json está corrompido (JSON inválido). Salve as opções abaixo ...
arquivo após GET /: { corrompido      (não foi sobrescrito)
```

Arquivo ausente (mesmo app): sem banner, badges `ligada`, arquivo criado com os
dois `true`.

### 3.4 MCP

```
$ opencode mcp list
✓ todo  connected
```

`tools/list` por stdio (teste): 7 nomes = 3 leitura + 4 escrita, com
`readOnlyHint`/`destructiveHint` corretos.

## 4. Aceite

- [x] 37/37 em 3 execuções seguidas.
- [x] Probe cru: resposta de cada `id` esperada com timeout; stdout 100% JSON.
- [x] Corrupção bloqueia as 4 tools de escrita, com mensagem acionável.
- [x] Leitura continua funcionando com settings corrompido.
- [x] Arquivo corrompido não é regravado automaticamente; aviso em stderr e na UI.
- [x] Ausente/​válido mantêm o comportamento anterior.
- [x] `/health` 200, 7 tools, `todo connected`.
- [x] Commit só da pasta, `EXECUTOR-P08`, sem push.

## 5. Limites / notas

- Sem login real e sem Graph real (fake local, como nas fases anteriores).
- O aviso no `stderr` é deduplicado por versão do arquivo; se o arquivo for
  corrompido de novo com o mesmo tamanho e `mtime`, o aviso pode não repetir —
  a UI continua mostrando o banner em toda página.
- `phase` no `/health` segue `F3` (não foi tocado; fora do escopo).
- `opencode` não está no `PATH` deste ambiente; usado
  `.../ai.opencode.desktop/resources/opencode-cli.exe mcp list`.

## 6. Próximo passo

1. Marlon pode seguir para o teste real de escrita (T-P08-004) sem flake na suíte.
2. Se a UI mostrar o banner de configuração inválida, basta salvar as opções de
   acesso para regravar `settings.json`.
