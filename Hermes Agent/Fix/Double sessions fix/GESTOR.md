# GESTOR — Hermes Agent · Fix · Double sessions fix

**Estado:** 2026-12-16 15:25 · **concluído e medido** — diagnóstico fechado, 3 correções de config/processo, update v1.0.5 + gateway reiniciado (schema migrado), binding 403 corrigido, medição pós-update. Pendência opcional: `sessions optimize` (exige app fechado).

## Objetivo do DEV (nas palavras dele)

Descobrir por que o Hermes Agent trava quando se usa **duas ou mais sessões ao mesmo tempo**,
pesquisar e encontrar a solução, para usar o poder multi-sessão do Hermes. Delegar ao OpenCode
tudo o que puder ser código; manter a lista de tarefas atualizada. Pasted content (ideias do
Gemini) é ponto de partida, não prova.

Pasta do projeto: `C:\MarlonScripts\1-Mini-Projetos\Hermes Agent\Fix\Double sessions fix`.
Regra de escopo (14/12): nada específico do projeto na pasta `2-Gestor`; lá só fica o registro
(painel P-14 em `DOCS/02-PROJETOS.md` e a tarefa `T-P14-001` em `DOCS/04-TAREFAS.md`).

## Decisões

| # | Decisão | Quem |
|---|---|---|
| D1 | Projeto mora em `1-Mini-Projetos/Hermes Agent/Fix/Double sessions fix`; caderno aqui | Marlon, 16/12 |
| D2 | Plano primeiro, depois executar (autorizado no mesmo pedido: "Faça um plano, então depois resolva") | Marlon, 16/12 |
| D3 | Código/ferramenta de medição = brief ao OpenCode; leitura, medição e operação = gestor | regra do workspace |

## Contexto verificado (medido em 16/12/2026, 11:20–11:45 local — não re-investigar)

### Sintoma registrado no log (o travamento)

`C:\Users\Marlon\AppData\Local\hermes\logs\desktop.log`, janela 11:01–11:11 de 16/12, enquanto a
sessão do perfil `researcher` (`20261215_033237_ca5dcc`) rodava turno com **~400 mil tokens** de
contexto (API calls de 4,7 s a 202,6 s; tools de 2 a 45 s):

- 5 × `Resume failed: Error: request timed out after 30s: session.resume` (11:01:33 → 11:08:59)
- 6 × `GET /api/sessions/20261120_214356_fe6f21/messages?profile=manager-developer-hermes&limit=120&order=latest&include_compacted=true` → timeout 30 s (11:06:16 → 11:11:00)
- 7 × `GET /api/model/info` → timeout 5 s (11:03:38–11:03:54, 11:07:20)
- o app reinicia o backend nesse período: `[backend] using bundled payload` às 11:03:58 e 11:14:15; `gui.log` mostra "Dashboard binding to 127.0.0.1" às 10:59 e 11:14

`logs/gui.log`: 256 linhas `event loop stalled NNs (GIL pressure suspected)` no histórico; 47 com
≥30 s (as gigantes de 16 mil s e 21 mil s são suspensão da máquina, não GIL); 220 abaixo de 60 s,
mediana 7,9 s.

`desktop.log` também tem, só em 16/12: **104 × `PATCH /api/sessions/20260604_125535_55acda` → 403
permission_denied** (8220 no total) e 17 timeouts de conexão com o backend.

### Arquitetura local (o que está rodando)

- **Hermes Agent v0.23.5 stable** (MSIX Microsoft Store,
  `C:\Program Files\WindowsApps\NousResearchInc.HermesAgent_2026.7946.591.0_x64__sznbd6dv1j3v4`),
  `code_sha` = `a428f5344f777ccafe389c79d5b09384abef1437` (gateway_state.json).
- **Um único gateway multiplexando os 9 perfis** (`gateway.multiplex_profiles: true`):
  PID 18912, `hermes_cli.main --profile default gateway run --quiet`, desde 08/12 22:53:54,
  **~700–760 MB RSS, 141 threads, 285.849 s de CPU acumulados**; medido 14,36 CPU-s em 5 s
  (≈ 2,9 núcleos) com **2 agentes ativos** às 11:34. `served_profiles`: default, ctm-p06,
  filefuse, jessica-p03, manager-developer-hermes, matematico, painel-p05, pdf-tts, researcher.
- **1 web server na porta 80**: PID 22084 (`hermes serve --host 127.0.0.1 --port 80 --skip-build`),
  desde 08/12 19:39, ~477 MB, ~0,6 núcleo. O gateway escuta 9120 (+2 portas).
- **3 pares fantasma de `hermes serve --port 80`** (PIDs 32448→1632, 35516→14260, 24296→24904),
  de 09/12 22:34–22:37, python filho com 3–4 MB, **sem porta escutando** (porta 80 é do 22084).
- `gateway.api_server.max_concurrent_runs: 10`; `max_live_sessions: 16`.

### Bancos (`profiles/*/state.db`, todos em WAL)

| Perfil | state.db | WAL | Observação |
|---|---|---|---|
| manager-developer-hermes | 365,6 MB | 67,1 MB | 39.480 mensagens · messages 140 MB · trigram FTS 124 MB · **state_meta 54,7 MB** (590 chaves, top: `gateway.admission.result.v1.<id>` de 0,5–0,85 MB cada) |
| default (= `state.db` da raiz) | 422,0 MB | 4,3 MB | |
| jessica-p03 | 59,6 MB | 5,9 MB | |
| matematico | 33,5 MB | 2,2 MB | |
| pdf-tts | 28,2 MB | 4,8 MB | |
| painel-p05 | 26,6 MB | 5,5 MB | |
| researcher | 12,2 MB | 2,9 MB | sessão ativa com ~400 mil tokens de contexto |
| ctm-p06 | 11,5 MB | 4,2 MB | |
| filefuse | 0,9 MB | 2,2 MB | |

`errors.log` (raiz): 95 ocorrências de `database is locked` / `WriterMutexTimeout` / `StoreContention`,
concentradas em 26/11 (7 naquele dia); hoje o log não mostra essa classe.

### Configuração relevante

- **`auxiliary.compression.context_length: 65500`** em 6 configs: raiz, ctm-p06, jessica-p03,
  matematico, painel-p05, pdf-tts. (Não está em manager-developer-hermes, filefuse, researcher.)
  Skill `hermes-session-recovery` §5: esse valor força o limiar de compressão ("auto-lowered") e
  causa rotate/compressão frequente. `logs/agent.log` tem 23 linhas `auto-lowered`.
- `tools.approval.timeout: 9999999` → `tools.approval: approvals.timeout=9999999 exceeds the
  platform-safe maximum; clamping to 4294966s` **a cada ~1 s** durante espera de aprovação:
  4.405 linhas só no researcher em 16/12, milhares no manager.
- 64 plugins descobertos, 60 habilitados. MCP servers da raiz: google-calendar, kaggle,
  microsoft-todo — `enabled: false`.

### Upstream (GitHub `NousResearch/hermes-agent`, consultado 16/12 via API)

- **#153727** (aberto, atualizado 13/12) — "Multiplexed gateway event loop is GIL-starved com 15
  perfis": `session.resume` 30 s, `ws write slow (loop stalled >10s)`, exit 75 do watchdog.
  Comentário de 13/12 confirma recorrência em suporte; cita #164882 (read pool de 24 permits para
  ~100 state.db), **#167456 (Windows: writer contention + GIL stalls → restarts)**, #167719
  (orphan sweep por perfil disputa o writer lock), #167938, #166507, #168783 (gateway ocioso usa
  24–29% de um núcleo), #165309, #167209. Workaround citado: subir
  `gateway.loop_watchdog_max_strikes` (3→6) — só atrasa o restart, não corrige a fome de GIL.
  Comentário de 02/12 mediu exatamente **v0.23.5 source `a428f534...`** (o mesmo instalado).
- **#149903** (aberto) — degradação do event loop sob carga concorrente: RSS 500 MB → 8–12,5 GB,
  100–341 threads, `session.resume` travando.
- **#159239** (aberto) — `/compress` manual vira `session.mutate` aguardado no lane serial do WS;
  enquanto isso `session.resume`, `session.control.read` e envio de mensagem em **outras** sessões
  estouram 30 s. Relacionados #145737, #147666.
- **#150103** (aberto) — `session.create` roda inline no reader do WS (fora de `_LONG_HANDLERS`) →
  Desktop congela minutos sob carga; fix local sugerido: pôr `session.create` em `_LONG_HANDLERS`.
- **PR #148737** (aberto) — `_session_resume_lock` global segura o resume de outras sessões
  enquanto espera o `history_lock` de um chat ocupado.
- **#159388** — loop de retry `gateway_other_session` do Desktop fomeia o gateway.
- **Releases**: v1.0.5 (16/12 13:28 UTC = 10:28 local; "358 PRs desde v1.0.4"), v1.0.4 (14/12),
  v1.0.3 (12/12). A instalação local é **v0.23.5** — lacuna grande; a conferir o que corrige.

## Hipótese de trabalho (a validar contra os releases/PRs)

O travamento não é um lock único de SQLite: é **fome de GIL / contenção de um gateway multiplexado
num só processo** (9 perfis, 141 threads, ~760 MB) agravada por:
(a) sessões com contexto gigante (400 mil tokens) rodando API calls e tools de dezenas de segundos;
(b) bancos enormes (365–422 MB; state_meta 54,7 MB de resultados de admission nunca limpos);
(c) compressão frequente forçada por `context_length: 65500` (e compressão bloqueando o lane serial);
(d) locks globais de resume/session.create no WS reader;
(e) lixo de processos `hermes serve` duplicados e loop de PATCH 403 do Desktop.
O Gemini descreveu a classe certa (SQLite/GIL/conflito de processos), mas não a causa medida daqui.

## Plano (fases)

- **F0 (feito)** — pasta, caderno, registro P-14/T-P14-001 no 2-Gestor, commit.
- **F1 — Fechar o diagnóstico** — cruzar com o que v1.0.x corrigiu (subagente de pesquisa);
  identificar a sessão `20260604_125535_55acda` e o loop de 403; conferir onde `tools.approval.timeout`
  está (config de qual perfil); medir o gateway sob carga (harness → brief OpenCode).
- **F2 — Opções de correção (prós/contras) e decisão** — atualizar app (Store) para v1.0.5 se as
  correções de resume/GIL/serial lane estiverem nela; remover `context_length: 65500`; higiene dos
  bancos com backup (prune/vacuum; `state_meta` admission results antigos); matar processos
  fantasma; corrigir `approvals.timeout`; reduzir `max_live_sessions`; encerrar sessões ociosas.
  Nada aplicado sem medição antes/depois e rollback escrito.
- **F3 — Verificação medida** — harness (brief OpenCode) mede latência API + CPU/threads + estado
  antes/depois, com 2 sessões ativas.
- **F4 — Documento final e relatório** — `DOCS/DIAGNOSTICO.md` + `DOCS/SOLUCAO.md` aqui e relatório.

## Riscos / perguntas abertas

- Atualização do app MSIX depende do Marlon (Microsoft Store) ou de instalador — decidir com ele.
- Higiene de banco mexe em arquivo vivo: exige app fechado, backup consistente (sqlite backup API)
  e rollback.
- Custo de tokens: a sessão `researcher` com 400 mil tokens é caríssima (contexto × chamadas).
  Incentivar comprimir/encerrar sessões grandes — alinhado à prioridade de custo do DEV.

## Sessão 16/12 — resultados (F1–F3)

- Diagnóstico completo em `DOCS/DIAGNOSTICO.md`; solução, rollback e regras de uso em
  `DOCS/SOLUCAO.md`. Causa medida: gateway único multiplexando 9 perfis num processo
  (188 % de um núcleo com 2 agentes ativos; ~400 K tokens na sessão `researcher`) ⇒
  timeouts de 30 s no Desktop (`session.resume`, `GET …/messages`, `/api/model/info`) —
  classe dos issues abertos #153727/#149903/#159239/#150103 e PR #148737.
- Medidor (brief ao OpenCode, commit `3713d2c`, identidade `OPENCODE-P14`):
  `scripts/medir.py`; baseline em `evidencias/medicao-baseline-20261216.*` (2 agentes);
  depois em `evidencias/medicao-depois-20261216.*` (1 agente — não maçã-com-maçã).
- Aplicado: (1) removido `auxiliary.compression.context_length: 65500` de 6 configs;
  (2) `approvals.timeout` 9999999 → 999999 em 7 perfis; (3) mortos 3 pares fantasma de
  `hermes serve`. Backups em `evidencias/backups/configs-20261216-1155/`.
- Subagentes (16/12): upstream 0.23.5→v1.0.5 (12 529 commits; ~15 mitigações parciais;
  issues centrais seguem abertas; `multiplex_profiles: false` não é suportado);
  `20260604_125535_55acda` = sessão CLI do perfil default com binding de outro Windows
  (SID `…-2487434573-…`; atual `…-3405096363-…`) → PATCH 403 em loop;
  `approvals.timeout` vem de `approvals.timeout` nos configs de perfil.
- Pendente (Marlon/janela com app fechado): update Store → ≥ v1.0.5; `sessions optimize`
  + prune + limpeza de `state_meta` (54,7 MB); corrigir/ignorar o binding da sessão antiga.

## Pós-atualização (16/12 13:35) — estado e próximos passos

- App atualizado pelo Marlon: `hermes --version` = **v1.0.5 · stable**; pacote novo
  `NousResearchInc.HermesAgent_2026.8388.516.0_x64__sznbd6dv1j3v4`. Configs migradas
  (`_config_version` 59 em default/manager/researcher; 54 nos outros — migram ao carregar);
  `context_length` continua ausente e `approvals.timeout` = 999999 (não regrediu).
- **O gateway antigo continua vivo**: PID 18912 (pacote antigo 7946), `gateway_state.json`
  com `code_version 0.23.5`; `gui.log` tem 177× `WARNING … state.db is behind SCHEMA_SQL …
  (no such column: sessions.project_id), and a running gateway owns it … Restart that
  gateway (\`hermes gateway restart\`)`. `desktop.log` 13:03: "An update is finishing — Hermes
  will start automatically when it completes…". ⇒ **falta reiniciar o gateway** para o 1.0.5
  migrar o schema.
- 403 loop da sessão `20260604_125535_55acda` continua pós-update (21× até 13:38) — esperado,
  binding antigo ainda no DB.
- Próximos passos: (1) `hermes gateway restart -y --detach` (migra schema no start); (2)
  verificar gateway novo (PID/versão, warning sumiu, `sessions.project_id` existe); (3)
  `hermes -p <perfil> sessions optimize` (e prune se fizer sentido) — agora é só isso que
  falta da higiene; (4) limpar `state_meta` admission results antigos; (5) corrigir o
  binding da sessão antiga; (6) re-rodar `scripts/medir.py`; (7) atualizar docs/relatório e
  fechar T-P14-001 se o Marlon confirmar o uso.
- `execute_code` do Hermes ficou quebrado após o update (kernel runner no temp antigo não
  existe mais: WinError 2) — usar `terminal` com `python -c` nesta sessão.
- 13:45 — `hermes gateway restart -y --detach` (CLI 1.0.5) **não** reiniciou o 18912
  (o turno foi interrompido às 13:43; gateway seguiu com o PID de 08/12; só houve um
  `unserved/re-served` do perfil manager). 13:50 — agendado processo destacado via WMI
  (fora da árvore do gateway): espera 45 s → `Stop-Process -Id 18912 -Force` → 6 s →
  `hermes gateway ensure` → 30 s → `hermes gateway status`, tudo em `logs/p14-restart.log`.
  **Conferir no retorno:** `gateway_state.json` com pid novo e `code_version 1.0.5`;
  warning `behind SCHEMA_SQL` sumiu do `gui.log`; `sessions.project_id` existe em
  `state.db`; se o chat ficar `paused: unknown_execution`, seguir §1–4 da skill
  (`hermes -p manager-developer-hermes sessions discard <chat> --admission <id> --yes`).

## Pós-restart (16/12 13:49–15:25) — resultado

- **Gateway novo no ar**: PID **29436**, `code_version 1.0.5`, `code_sha`
  `e84079c39520fd83a678a41cbeaab2c01dc4c114`, start 13:49:49, 9 perfis. O processo WMI
  destacado (13:48:47) matou o 18912 às 13:49:34 e o `hermes gateway ensure` subiu o novo
  (`logs/p14-restart.log`: "Gateway process running (PID: 29436)", done 13:52:11).
- **Schema migrado**: coluna `sessions.project_id` presente nos 9 `state.db`; último
  `behind SCHEMA_SQL` às 13:50:02; depois `web_server: session relay: gateway reachable`
  13:50:47; desktop loga "Hermes gateway is ready" / "connection recovered". Após o restart:
  **0** timeouts de desktop.log (o único `session.resume` 30 s das 13:44:54 foi na tentativa
  frustrada com o gateway antigo).
- **403 em loop corrigido**: backup da raiz `state.db` em
  `evidencias/backups/state-db-default-20261216-1522.sqlite` (422 MB, fora do git);
  `gateway.history_control.v1.20260604_125535_55acda` regravado para
  `["C:\Users\Marlon\AppData\Local\hermes","sid:S-1-5-21-3405096363-254880942-367740969-1001"]`
  (era `C:\Users\marlo\…` + `sid:S-1-5-21-2487434573-…`). Último 403 às **15:20:46**; 3+ min
  sem novo (antes: 1 a cada 10–20 s; total 8.491). Rollback: regravar o valor antigo do
  backup.
- **Medição pós-update** (`evidencias/medicao-pos-update-20261216.*`, `active_agents=1`):
  `/api/status` mediana **303 ms** (máx 541) · `/api/model/info` 49 ms · `/api/health` 15 ms ·
  gateway 721 MB, 117,5 threads (pico 122), 10,7 % CPU · serve 313 MB, 24 threads, 9,5 %.
  Comparação: baseline 11:41 (2 agentes) 1.137 ms / 727 MB / 149 threads / 188 % CPU;
  "depois" 12:01 (1 agente) 827 ms / 707 MB / 130 threads / 111 %. Serve bem mais leve
  (478 → 313 MB; 75 → 24 threads).
- **Fica pendente, opcional**: `hermes -p <p> sessions optimize` (merge FTS + VACUUM) exige
  todos os detentores parados; `--force` avisa que reescrever com writer vivo pode deixar
  agentes recusando turnos — não usar. Fazer numa janela com o app fechado, se o Marlon
  quiser. Os `state_meta` `gateway.admission.result.v1.*` (manager: 454 chaves, 51 MB) são
  resultado retido por design (idempotência de replay), saem só com prune de sessões — não
  mexer.
- **T-P14-001: concluída.**

## Lista de tarefas

- [x] F0 — estrutura + caderno + registro
- [x] F1 — diagnóstico fechado (upstream 1.0.x; 403 loop; approval timeout; baseline)
- [x] F2 — correções de baixo risco aplicadas (configs + processos)
- [x] F3 — medido antes/depois (ressalva: depois com 1 agente)
- [x] F4 — update v1.0.5 + restart do gateway + schema migrado + binding 403 + medição
      pós-update + relatório final (opcional: `sessions optimize` com o app fechado)
