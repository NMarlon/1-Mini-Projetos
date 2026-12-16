# DIAGNÓSTICO — Hermes Agent travando com 2+ sessões simultâneas

**Medido em:** 16/12/2026, 11:20–12:05 (local, UTC-03:00)
**Versão instalada:** Hermes Agent **v0.23.5 stable** (MSIX Microsoft Store,
`NousResearchInc.HermesAgent_2026.7946.591.0_x64__sznbd6dv1j3v4`), `code_sha`
`a428f5344f777ccafe389c79d5b09384abef1437`.

## 1. Sintoma (fato — logs)

`%LOCALAPPDATA%\hermes\logs\desktop.log`, 16/12 **11:01–11:11**, enquanto a sessão
`20261215_033237_ca5dcc` do perfil `researcher` rodava turno com **~330–407 mil tokens**
de contexto (API calls de 4,7 s a 202,6 s):

- 5 × `Resume failed: Error: request timed out after 30s: session.resume`
  (11:01:33, 11:04:40, 11:05:16, 11:07:11, 11:08:59)
- 6 × `GET /api/sessions/20261120_214356_fe6f21/messages?profile=manager-developer-hermes&limit=120&order=latest&include_compacted=true`
  → `Timed out connecting to Hermes backend after 30000ms` (11:06:16 → 11:11:00)
- 7 × `GET /api/model/info` → timeout 5 s (11:03:38–11:03:54, 11:07:20)
- `[backend] using bundled payload` às 11:03:58 e 11:14:15 (o app refez o backend na
  janela); `gui.log` "Dashboard binding to 127.0.0.1" às 10:59 e 11:14.

`logs/gui.log`: 256 linhas `event loop stalled NNs (GIL pressure suspected)` no histórico;
47 ≥ 30 s (as de 16 001 s e 21 545 s coincidem com suspensão da máquina — não são GIL);
220 < 60 s, mediana 7,9 s.

## 2. Arquitetura local (medido)

- **Um gateway para todos os perfis** (`gateway.multiplex_profiles: true`): PID 18912,
  `hermes_cli.main --profile default gateway run --quiet`, desde 08/12 22:53:54;
  `served_profiles` = 9 (default, ctm-p06, filefuse, jessica-p03, manager-developer-hermes,
  matematico, painel-p05, pdf-tts, researcher); 716–736 MB RSS; **145–161 threads**;
  **183,2 CPU-s em 97,4 s ≈ 188 % de um núcleo** com 2 agentes ativos (medição 11:41).
- **1 web server** `hermes serve --host 127.0.0.1 --port 80 --skip-build`: PID 22084
  (filho do launcher 8668), ~478 MB, 75 threads, 51,7 % de um núcleo. O Desktop fala
  com `127.0.0.1:80`; o gateway escuta 9120 (+2 portas).
- **3 pares fantasma de `hermes serve`** (PIDs 32448→1632, 35516→14260, 24296→24904;
  de 09/12 22:34–22:37; 3–4 MB; sem porta escutando) — removidos hoje (ver `SOLUCAO.md`).

## 3. Carga e configuração (medido)

- Sessão do `researcher` (`20261215_033237_ca5dcc`) com 329 K → 407 K tokens de entrada
  por chamada; compressão automática em 15/12 03:26→03:32 durou ~5,5 min ("Context
  compression still streaming after 300s", ceiling 600 s).
- `auxiliary.compression.context_length: 65500` em 6 configs (default, ctm-p06,
  jessica-p03, matematico, painel-p05, pdf-tts): o log mostra `auto-lowered session
  threshold` nesses perfis — o limiar de compressão cai para ~65 K tokens (o main model
  tem threshold de 750 000 tokens — `logs/agent.log` 19/11). ⇒ compressões muito mais
  frequentes nesses perfis. *[Removido hoje.]*
- `approvals.timeout: 9999999` em 7 perfis (acima do teto 4 294 966): a cada ~1 s,
  durante espera de aprovação, `_get_approval_timeout()` (`tools/approval_context.py:344`)
  loga `approvals.timeout=9999999 exceeds the platform-safe maximum...`:
  **16 265 linhas** no manager e **5 643** no researcher (16/12). *[Corrigido hoje para
  999999, igual à raiz.]*
- Bancos (WAL): manager `state.db` **365,6 MB** + WAL **67,1 MB** — messages 139,8 MB,
  messages_fts_trigram 123,7 MB, state_meta 54,7 MB (590 chaves; top =
  `gateway.admission.result.v1.<id>` de 0,5–0,85 MB cada); raiz **422 MB**; jessica-p03
  59,6; matematico 33,5; pdf-tts 28,2; painel-p05 26,6; researcher 12,2; ctm-p06 11,5;
  filefuse 0,9.
- MCP servers: 3 cadastrados em cada config (google-calendar, kaggle, microsoft-todo),
  **nenhum habilitado**. 64 plugins descobertos, 60 habilitados.
- Sessão CLI antiga `20260604_125535_55acda` (perfil default, "💼 ProfissionalMarlon",
  criada 04/06/2026, pinned=1) tem binding `gateway.history_control.v1.…` de outro
  Windows (`C:\Users\marlo\AppData\Local\hermes`, SID S-1-5-21-2487434573-2138033908-951639585-1001;
  o usuário atual é S-1-5-21-3405096363-254880942-367740969-1001). Cada PATCH de sidebar
  do Desktop é recusado (`permission_denied`, 403) e repetido a cada 10–20 s:
  **8 220** ocorrências no desktop.log (104 em 16/12).

## 4. Upstream (GitHub NousResearch/hermes-agent, consultado 16/12 via API)

| Issue / PR | Estado | O quê |
|---|---|---|
| **#153727** | aberta | gateway multiplexado com fome de GIL: `session.resume` 30 s, `ws write slow (loop stalled >10s)`, watchdog exit 75. Comentário de 02/12 mediu a mesma v0.23.5 (`a428f534`). Mitigações mergeadas no 1.0.x: #162300, #162761, #165612, #167590, #169848 |
| **#149903** | aberta | degradação do event loop sob carga concorrente: RSS 500 MB → 8–12,5 GB, 100–341 threads |
| **#159239** | aberta | `/compress` manual vira `session.mutate` no lane serial do WS → resume/control/mensagens em **outras** sessões estouram 30 s (summary de 40–130 s); #168742 reduz a duração |
| **#150103** | aberta | `session.create` fora de `_LONG_HANDLERS` (roda inline no reader do WS) → Desktop congela minutos sob carga; sem fix |
| **PR #148737** | aberto, não mergeado | `_session_resume_lock` global espera o `history_lock` de um chat ocupado → resume de outras sessões trava |
| **#167456** | aberta | Windows: writer contention + GIL stalls → restarts; mitig. #162761, #166910, #163913 |
| **#164882** | aberta | read pool de 24 permits para ~100 state.db; mitig. #164622, #164625, #167010, #167427 |
| **#167938** | aberta | routing-index rewrite → **#162669 mergeado** (grava diff) |
| **#166507** | aberta | sidebar re-parseia config.yaml → **#167042 mergeado** (cache) |
| **#168783** | aberta | gateway ocioso usa 24–29 % de um núcleo; parcial (#165786, #162760, #169691) |

Versões: local `a428f53` (28/11). Estável atual **v1.0.5** (`e84079c`, 16/12 13:28 UTC =
10:28 local; 358 PRs desde 1.0.4; **12 529 commits** à frente do local).
`gateway.multiplex_profiles: false` não é topologia suportada (o código ignora — comentário
"ONLY supported topology" em `config_defaults.py`). `hermes update` CLI recusa: a instalação
é o bundle do app ("Manage updates from within the desktop app").

## 5. Causa — medido × inferido

**Medido:** todas as sessões de todos os perfis vivem em **um processo Python** (gateway PID
18912). Com 2 agentes ativos (um deles com ~400 mil tokens), esse processo usou **188 % de
um núcleo** e o Desktop ficou 30 s sem resposta em `session.resume`, `GET …/messages` e
`/api/model/info` — o mesmo padrão dos issues #153727/#149903, na mesma versão.

**Inferido:** o congelamento é contenção de processo único (GIL + writer lock do state.db +
pool de RPC), agravada por (a) contexto gigante na sessão vizinha, (b) compressão frequente
forçada pelo `context_length: 65500` em 6 perfis, (c) locks globais de resume e
`session.create` inline ainda não corrigidos na 0.23.5, (d) bancos muito grandes.
**Não** é o "SQLite database is locked" que o Gemini levantou: esse erro só aparece em 26/11
no `errors.log` (7 vezes).

**Não testado:** reprodução controlada com duas sessões nossas; o limiar exato de contexto
que dispara o sintoma; o efeito isolado de cada correção (a atualização para 1.0.5 não foi
aplicada ainda).
