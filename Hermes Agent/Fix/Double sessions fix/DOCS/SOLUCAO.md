# SOLUÇÃO — Hermes Agent multi-sessão

Tudo aplicado e medido em 16/12/2026. Backups fora do git em `evidencias/backups/`
(`.gitignore`): `configs-20261216-1155/` (9 config.yaml antes das edições) e
`state-db-default-20261216-1522.sqlite` (raiz `state.db`, 422 MB, antes do binding).

## Aplicado (ordem cronológica)

| # | Mudança | Como | Rollback |
|---|---|---|---|
| 1 | Removido `auxiliary.compression.context_length: 65500` de default, ctm-p06, jessica-p03, matematico, painel-p05, pdf-tts | edição de linha validada com `yaml.safe_load` (o `hermes config unset` recusa a chave: não está no schema) | copiar o config do backup `configs-20261216-1155/` |
| 2 | `approvals.timeout` 9999999 → **999999** em manager-developer-hermes, researcher, ctm-p06, filefuse, jessica-p03, painel-p05, pdf-tts (raiz já era 999999) | `hermes -p <p> config set approvals.timeout 999999` | `config set approvals.timeout 9999999` ou o backup |
| 3 | Mortos 3 pares fantasma de `hermes serve` (PIDs 32448/1632, 35516/14260, 24296/24904; de 09/12, sem porta escutando) | `taskkill /PID <pai> /T /F` | o app/`hermes serve` recria se precisar |
| 4 | **App atualizado para v1.0.5** (Microsoft Store, pelo Marlon, ~13:2x) — pacote `NousResearchInc.HermesAgent_2026.8388.516.0_x64__sznbd6dv1j3v4` | Store → Biblioteca → Atualizar | reinstalar a versão anterior pela Store |
| 5 | **Gateway antigo reiniciado** (PID 18912, 0.23.5, de 08/12 → PID **29436**, `code_version 1.0.5`, `code_sha e84079c…`) — processo WMI destacado: kill 18912 → `hermes gateway ensure` → status (`logs/p14-restart.log`; feito 13:49:34–13:52:11) | — (o gateway novo **migrou o schema**: `sessions.project_id` nos 9 DBs; warning `behind SCHEMA_SQL` parou às 13:50:02; desktop "gateway is ready" / "connection recovered") |
| 6 | **Binding antigo da sessão `20260604_125535_55acda`** corrigido: `gateway.history_control.v1.…` de `["C:\\Users\\marlo\\…","sid:S-1-5-21-2487434573-…"]` para `["C:\\Users\\Marlon\\AppData\\Local\\hermes","sid:S-1-5-21-3405096363-254880942-367740969-1001"]` (raiz `state.db`, um UPDATE) | backup antes em `evidencias/backups/state-db-default-20261216-1522.sqlite`; último 403 às 15:20:46, depois 0 (antes: 1 a cada 10–20 s; 8 491 no total) | regravar o valor antigo do backup |

O item 4/5 — o porquê: o 1.0.5 roda sobre o schema novo; com o gateway antigo vivo, o
`web_server` novo avisava `state.db is behind SCHEMA_SQL (no such column: sessions.project_id)
… Restart that gateway`. `hermes gateway restart --detach` da CLI nova não derrubou o 18912
(interrompeu o turno e só desanexou/religou o perfil); o restart funcionou com o processo
WMI destacado (fora da árvore do gateway).

## Medições (`scripts/medir.py`, 12 amostras × 5 s; summaries em `evidencias/`)

| | baseline 11:41 | depois 12:01 | pós-update 15:23 |
|---|---|---|---|
| `active_agents` | 2 | **1** | 1 |
| `/api/status` mediana (máx) | 1 137 ms (2 030) | 827 ms (1 332) | **303 ms (541)** |
| `/api/model/info` mediana | 53 ms | 60 ms | 49 ms |
| `/api/health` mediana | 10,5 ms | 12,9 ms | 15,2 ms |
| gateway RSS / threads | 727 MB / 149 (pico 161) | 707 MB / 130 (pico 136) | 721 MB / 117,5 (pico 122) |
| gateway CPU | 188 % de um núcleo | 111 % | 10,7 % (ocioso) |
| serve RSS / threads / CPU | 478 MB / 75 / 51,7 % | 478 MB / 73 / 43,7 % | **313 MB / 24 / 9,5 %** |

**Ressalvas:** as três medições não têm carga idêntica (baseline com 2 agentes; as outras
com 1). Após o restart: **0** timeouts em `desktop.log` (o único `session.resume` 30 s às
13:44:54 foi na tentativa frustrada com o gateway antigo). O Marlon relatou "mudou muita
coisa, ficou muito bom" logo após o update.

## Pendente — opcional (exige janela com o app fechado)

- **`hermes -p <p> sessions optimize`** (merge FTS + VACUUM) por perfil: exige todos os
  detentores de `state.db` parados; o `--force` avisa que reescrever com writer vivo pode
  deixar agentes recusando turnos — não usar. Ganho: encolher os DBs grandes (manager 369 MB,
  raiz 422 MB) e o tempo de escrita/checkpoint. Fica para quando o Marlon fechar o Hermes.
- Os `state_meta` `gateway.admission.result.v1.*` (manager: 454 chaves, 51 MB) são resultado
  retido por design (idempotência de replay de turno) — saem só com prune de sessões; não
  mexer à mão. `prune` de sessões antigas é decisão do Marlon (apaga histórico).
- Não recomendado: `gateway.loop_watchdog_max_strikes` 3→6 só adia restart do watchdog.

## Regra de uso para multi-sessão (os bugs upstream #153727/#150103/#159239 seguem abertos)

1. **Sessão por tarefa**; encerrar/arquivar as que terminaram (o gateway mantém sessões
   vivas em memória; 16 é o teto LRU).
2. **Não rodar duas sessões de contexto gigante ao mesmo tempo** (ex.: 400 mil tokens).
   Uma sessão dessas custa ~400 mil tokens de entrada *por chamada* e satura o processo único
   de todos os perfis. Antes de abrir outra grande, comprima ou comece sessão nova.
3. Evitar `/compress` manual de sessão gigante enquanto usa outra janela (#159239 aberto; o
   #168742 reduz a duração).
4. Se aparecer `request timed out after 30s: session.resume`, a sessão não se perdeu: é o
   gateway saturado pela sessão vizinha. Espere a outra terminar e tente de novo — cada
   clique é mais um RPC na fila.
