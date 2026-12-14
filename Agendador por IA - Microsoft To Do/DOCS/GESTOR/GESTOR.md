# P-08 · Agendador por IA — Microsoft To Do

**Estado:** 2026-11-29 · F1 (pesquisa) despachada ao OpenCode; nada implementado.
**Perfil:** esta sessão atua como gestor do P-08 (definição do Marlon em 29/11); não há perfil Hermes dedicado.
**Repositório:** `C:\MarlonScripts\1-Mini-Projetos\Agendador por IA - Microsoft To Do` (pasta dentro do repo `1-Mini-Projetos`; sem repo próprio).
**Plano:** `DOCS/08-GERENTE/PLANO-AGENDADOR-IA-2026-11-29.md`.
**Escritor:** OpenCode, um por vez.

## Objetivo

MCP que liga o OpenCode ao Microsoft To Do do Marlon, com login feito por ele no navegador
local e UI simples. v1 somente leitura. Google Agenda é projeto separado, em pasta irmã.

## Decisões (29/11)

- Conta Microsoft **pessoal** (outlook/hotmail/live) — resposta do Marlon.
- **App próprio no Entra** (Client ID), sem MCP de terceiro — resposta do Marlon.
- v1 **somente leitura** (`Tasks.Read`, `User.Read`, `offline_access`).
- Pasta só do To Do; Google em pasta irmã, outro gestor.
- Pesquisa primeiro; implementação só depois da proposta aprovada.

## Sessões

### 2026-11-29 — abertura e F1

- Plano registrado e aprovado em chat (15:55).
- T-P08-001 aberta; brief `briefs/2026-11-29-p08-t001-pesquisa-mcp-todo.md`; despacho ao
  OpenCode às 15:55, exit 0.
- Entrega: `DOCS/PROPOSTA-MCP-TODO.md` — 614 linhas, 30 fontes (40 URLs únicas), commit
  `3d7031d` (EXECUTOR-P08). Nenhum código criado.
- **Medição independente (29/11 16:00):** arquivo **34.069 B / 614 linhas**; `git show --stat`
  mostra só a proposta; OpenCode **v2.4.2** e PyPI `mcp` **2.3.0** conferem com a proposta;
  config global usa `mcp.servers` (`repowise`, `browse`). **T-P08-001 aceita.**
- **Divergência do brief (erro meu):** eu pedi o campo `enabled`; no 2.4.2 o formato vigente é
  `mcp.servers` + `disabled` — o bloco plano com `enabled` está deprecated. O executor parou e
  documentou em vez de adaptar em silêncio; correto. Vale a seção 3.3 da proposta.
- **Correção de aceite:** a proposta sugere a porta **8765**, que é a do Terabox Auto-Backuper.
  F3 usa **8791** (ou a primeira livre) e registra `http://localhost:8791/callback`; a porta é
  ignorada no matching de loopback (RFC 8252), então não é bloqueio.
- **Recomendação aceita:** arquitetura **(A)** — pacote Python único (`app.py` + `mcp_server.py`
  + `todo_core.py`), token DPAPI em `%LOCALAPPDATA%\AgendadorToDo`, lock de arquivo,
  `Tasks.Read` delegado, `consumers` como authority.

### 2026-11-29 — F3 (login + UI + keep-alive)

- Despacho #1 às 16:17: wrapper saiu **exit 1** com log de **0 B** — o serviço de fundo do
  OpenCode estava parado. O filho **não morreu junto**: criou a base do app entre 16:19 e 16:23
  (`app.py`, `todo_core.py`, `keepalive.py`, `tests/`, `.venv`), mas não commitou nem reportou.
- Probe read-only com `--standalone` às 16:25: **exit 0**, resposta correta em 7 s. Canal provado.
- Despacho #2 às 16:26 com `--standalone`; único escritor (processo do #1 morto). Sem porta 8791
  aberta, sem tarefa agendada e sem token no disco — nada a limpar.
- Lição registrada na skill `cli-agent-delegation`: exit 1 com log vazio = serviço parado;
  reenviar com `--standalone` **depois** de conferir se o filho anterior escreveu no repo.
- **Medição independente (29/11 16:35):** `unittest` **8/8 OK** em 1,4 s; app `--no-browser` →
  `/health` **200** (`{"status":"ok","phase":"F3","client_id_configured":false,"logged_in":false}`),
  `/` **200** com a tela de setup; tarefa `AgendadorToDo-KeepAlive-TESTE` instalada,
  `Start-ScheduledTask` → `LastTaskResult=**2**` e removida; porta 8791 sem listener após o teste.
- **Defeito de ambiente corrigido:** o `.venv` do projeto não tinha `markupsafe`/`jinja2`/`click`
  (o `pip` resolvia do venv do Hermes via `PYTHONPATH`). Instalei no venv do projeto com
  `PYTHONPATH` limpo. `requirements.txt` não pina as transitivas — não bloqueia, mas fica
  registrado para a F4.
- **Entrega commitada:** `2b57b93` (EXECUTOR-P08) — 13 arquivos, 2.073 linhas. Commitei em nome
  do executor porque o shell dele estava bloqueado (skill §5).
- **F3 aceita com ressalva:** login real **não testado** — falta o Client ID do Entra.
- **Shell do executor:** ele procura `bash.exe` no PATH e acha o bash do Hermes sob
  `C:\Program Files\WindowsApps\...` (access denied). O wrapper só coloca `Git\cmd` na frente.
  A F4 será despachada com `Git\bin` + `SHELL` no PATH da chamada; se não bastar, vira brief
  para corrigir `scripts/oc-brief.ps1`.
- **Probe de shell com o PATH corrigido (16:38):** `git version 2.56.0.windows.4` voltou do
  shell do executor — canal utilizável para a F4.

### 2026-11-29 — F4 (MCP + wiring)

- T-P08-003 aberta; brief `briefs/2026-11-29-p08-t003-mcp-wiring.md`; despacho às 16:46 com
  `Git\bin` no PATH, `SHELL` do Git e `--standalone`.
- Escopo: 3 tools de leitura, `mcp_server.py`, `opencode.json`, testes com Graph fake e
  `opencode mcp list`. Login real continua pendente do Client ID.
- **F4 parcial (16:55):** run parou em `exit 1`. **23/25 testes**; falha única:
  `mcp_server.py` usa `core.LOGIN_MESSAGE`, que não existe em `todo_core.py`;
  `requirements.txt` ficou sem `mcp==2.3.0`. Código preservado no commit WIP `1ef018e`
  (EXECUTOR-P08). Fix pronto em `briefs/2026-11-29-p08-t003b-mcp-fix.md`.
- **Bloqueio de cota (16:58):** `~/.local/share/opencode/log/opencode.log` mostra
  `AI.Error.QuotaExceeded: Free usage limit reached`; o CLI/serviço está no **modelo grátis**,
  não no plano Go. `~/.config/opencode` está **vazio desde 16:24** (antes tinha
  `opencode.jsonc` com `model` e `mcp.servers`). Sem restaurar o Go no app, nenhum run novo
  executa — o fix não pode ser despachado agora.
- **Colisão de arquivo (16:58):** o commit `fbb9f18` do GESTOR-P09 levou junto a minha
  atualização de status da T-P08-003 no `04-TAREFAS.md`. O conteúdo confere no HEAD, mas a
  assinatura é dele; não reescrevo histórico, registro aqui. Próxima vez: hunk isolado antes
  de qualquer commit em arquivo compartilhado.

### 2026-11-29 — Entra: tentativa no tenant errado (16:50)

- Marlon abriu o Entra logado na conta **corporativa do Instituto Presbiteriano Mackenzie**
  (tenant `51da9440-…`, domínio `mackenzie365.onmicrosoft.com`) e colou o **tenant ID** e o
  **user object ID** (`42599058-…`). **Nenhum dos dois é o Application (client) ID.**
- Nada foi criado. O caminho correto é a conta **pessoal**, no **Default Directory** dela; o
  app registration do P-08 não pertence ao tenant da instituição (admin e políticas deles).
- Se o To Do que ele quer conectar for o da conta Mackenzie (corporativa), o escopo muda:
  exige app no tenant da instituição e consentimento do admin. **Confirmar antes.**
- Instrução corrigida em `08-GERENTE/PARA-O-MARLON.md`, item 8.

### 2026-11-29 — Escrita no To Do aprovada (18:20)

- Decisões do Marlon: **sem janela de tempo**; escopo **`Tasks.ReadWrite`**; default **acesso
  total** (leitura + escrita + delete); **checkbox no app** para limitar a IA no futuro;
  delete com confirmação.
- Desenho: `ai_access` = `full` (default) / `read_write` (sem delete) / `read`; caixas
  “IA pode criar/editar/concluir” e “IA pode apagar”; delete marcado `destructiveHint` e
  registrado em `audit.jsonl`; tools de escrita só quando o modo permite.
- App registration: adicionar `Tasks.ReadWrite` delegado (ação do Marlon, item 10).
- Client ID correto: `780ad287-54c0-483b-884b-6855eee704a8` (app no Diretório Padrão).
- **Bloqueio:** OpenCode CLI no modelo grátis (`Free usage limit reached`, último probe 18:09);
  sem o Go, nada é despachado. Pacote na fila: fix F4 + tutorial no app + Client ID + escopo
  `Tasks.ReadWrite` + tools de escrita/delete + checkboxes.

### 2026-11-29 — OpenCode Go restaurado (18:23)

- O CLI estava no modelo free por falta do config global (E-045). Escrevi
  `~/.config/opencode/opencode.jsonc` com `model` e `small_model` =
  `opencode-go/deepseek-v4.1-flash`; o probe com `--standalone` voltou **OK** (não é mais free).
- A causa e a lição estão em `DOCS/03-ERROS-E-APRENDIZADOS.md` (E-045): o wrapper não repassa
  `--model`; o config global resolve sem tocar no wrapper.
- **T-P08-003c** despachada às 18:24 (`fix F4 + tutorial no app + Client ID + escopo
  ReadWrite`), `--standalone`; log `oc-20261129-182445.log`. As tools de escrita/delete ficam
  para a T-P08-004.
- **F4 aceita (18:32):** **25/25 testes**; `/health` 200 com `client_id_configured:true`;
  `/` e `/como-conectar` 200 com tutorial e `Tasks.ReadWrite`; `opencode mcp list` →
  `✓ todo connected`; commit `03a7ecb`. O run corrigiu o brief (23/25 era o WIP; o import do
  `mcp_server` escondia 17 testes) e restaurou funções F4 de `be7d8d9`.
- **T-P08-004 despachada (18:36):** tools de escrita/delete, checkboxes `allow_write`/
  `allow_delete` e audit; brief `briefs/2026-11-29-p08-t004-write.md`; Graph fake; sem login
  real. Depois dela, o Marlon faz o login e a conexão fica viva.
- **T-P08-004 entregue (18:40):** commit `795b022`; **37/37 em retry**, 7 tools, MCP conectado,
  checkboxes e audit. Uma execução da suíte falhou no probe cru (flake do teste, não do app);
  estabilizador `t004b` despachado. O app está pronto para o login real do Marlon.
- **T-P08-004 aceita (18:47):** **37/37 em 3 execuções**; probe cru 10/10; settings inválido
  fail-closed; commit `2d63630`. App estável e pronto; falta o login do Marlon.
- **Login real (18:55):** token salvo e válido até fev/2027; `keepalive --check` exit 0;
  `list_todo_lists` leu **39 listas** reais; `/health` → `logged_in: true`. O “server_error” foi
  uma segunda tentativa; o token da primeira está salvo.
- **Problemas achados:** `/` >60 s porque conta tarefas das 39 listas (N+1); `account` vazio
  porque o app chama `/me` sem pedir `User.Read`; duplo clique no login gera a segunda tentativa.
- **T-P08-005 despachada (19:00):** listas sem contagem, `User.Read`, anti-duplo-clique,
  medição read-only em 8899; brief `briefs/2026-11-29-p08-t005-performance.md`.
- **T-P08-005 aceita (19:12):** **37/37 ×2**; `/` com 39 listas em **1,77 s / 1,61 s** (8899,
  token real, read-only); `User.Read` no escopo; anti-duplo-clique; commit `0e77f03`.
- **Tarefa semanal instalada (19:10):** `AgendadorToDo-KeepAlive`, domingo 12:00;
  `Start-ScheduledTask` → **`LastTaskResult=0`**; token renovado, válido até fev/2027.
- **Pendências:** reiniciar o app na 8791 para carregar o código novo; re-login opcional para
  `User.Read` (e-mail); teste real de escrita (criar → concluir → apagar) aguardando ok do Marlon.

## Persistência da conexão (pedido do Marlon, 29/11 16:05)

"Manter o MCP/conexão ativo o máximo possível; não precisa logar sempre no To Do."

- **Fato medido** na doc da Microsoft (`https://learn.microsoft.com/en-us/entra/identity-platform/refresh-tokens`):
  o refresh token padrão dura **90 dias** para app nativo (nosso caso; SPA seria 24 h) e
  **se substitui por um novo a cada uso**. Renovando pelo menos 1× a cada 90 dias, a sessão se
  mantém — sujeita a revogação pelo serviço.
- **Desenho:** refresh proativo no `todo_core` (5 min antes de expirar), gravação imediata do
  novo token e remoção do antigo; tarefa semanal `AgendadorToDo-KeepAlive` (interativa, usuário
  logado, `StartWhenAvailable`) força uma renovação. Se ficar >90 dias sem máquina/renovação,
  cai no login de novo — limite honesto.
- O MCP é stdio: não fica residente; o OpenCode o lança a cada uso e não pede login. O que
  precisa sobreviver é o token.

## Aberto

- **F2 (Marlon):** criar o app no Entra (~10 min, §2.4) e devolver o **Application (client) ID**.
  O app terá uma tela para colar o Client ID; não precisa editar arquivo à mão.
- **F3 (executando):** login + UI + token store + keep-alive, com o Client ID configurável.
  A prova de login real fica pendente do Client ID.
- F4 (MCP + wiring) e F5 (medição) — depois da F3.

## Escalonamento

(nada)
