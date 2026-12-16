# SOLUÇÃO — Hermes Agent multi-sessão

## Aplicado em 16/12 (reversível; backup em `evidencias/backups/configs-20261216-1155/` — fora do git: os configs trazem tokens; `.gitignore`)

| # | Mudança | Como | Rollback | Efeito |
|---|---|---|---|---|
| 1 | Removido `auxiliary.compression.context_length: 65500` de default, ctm-p06, jessica-p03, matematico, painel-p05, pdf-tts | edição de linha validada com `yaml.safe_load` (o `hermes config unset` recusa a chave: não está no schema) | copiar o arquivo do backup de volta | deixa de haver `auto-lowered session threshold` (~65 K → limiar real do modelo, 750 K): menos compressões nesses perfis |
| 2 | `approvals.timeout` 9999999 → **999999** em manager-developer-hermes, researcher, ctm-p06, filefuse, jessica-p03, painel-p05, pdf-tts (raiz já era 999999) | `hermes -p <p> config set approvals.timeout 999999` (confirmado em cada um) | `hermes -p <p> config set approvals.timeout 9999999` (ou backup) | parou o warning `approvals.timeout=…` a 1/s (16 265 linhas no manager + 5 643 no researcher em 16/12); último às 11:58 (manager) e 11:51 (researcher) |
| 3 | Mortos 3 pares fantasma de `hermes serve` (PIDs 32448/1632, 35516/14260, 24296/24904; de 09/12, sem porta) | `taskkill /PID <pai> /T /F` | app/`hermes serve` recria se precisar | resta só o par real 8668→22084; `:80` = 22084; `/api/health` 200 em 8,6 ms |

### Medições (`scripts/medir.py`, 12 amostras × 5 s; summaries em `evidencias/`)

| | baseline 11:41 | depois 12:01 |
|---|---|---|
| `active_agents` | 2 | **1** (a sessão researcher terminou) |
| `/api/status` mediana (máx) | 1 137 ms (2 030) | 827 ms (1 332) |
| `/api/model/info` mediana | 53 ms | 60 ms |
| `/api/health` mediana | 10,5 ms | 12,9 ms |
| gateway RSS / threads | 727 MB / 149 (pico 161) | 707 MB / 130 (pico 136) |
| gateway CPU | 188 % de um núcleo | 111 % |
| serve RSS / threads / CPU | 478 MB / 75 / 51,7 % | 478 MB / 73 / 43,7 % |

**Ressalva:** a 2ª medição pegou **1** agente ativo, não 2 — não é comparação
maçã-com-maçã; vale como retrato do estado, não como prova do efeito das correções.

## Pendente — exige o Marlon ou janela com o app fechado

1. **Atualizar o Hermes Agent para ≥ v1.0.5** — ✅ FEITO 16/12 13:2x (app em v1.0.5, pacote
   8388.516.0). **Falta reiniciar o gateway antigo** (PID 18912, 0.23.5): `hermes gateway
   restart -y --detach` para o 1.0.5 migrar o schema (`gui.log`: "state.db is behind
   SCHEMA_SQL … no such column: sessions.project_id … Restart that gateway").
   (Como era:)
   atualizações (ou a oferta de update do próprio app; MSIX troca pacote + runtime juntos).
   Se der erro `0x80073D02`: fechar o `python.exe` do gateway e clicar Atualizar de novo
   (corrigido a partir de 1.0.3, #168133). Traz ~15 mitigações parciais (GIL, read pool,
   routing index, config reparse, idle CPU); os 3 mecanismos centrais (#153727, #150103,
   #159239) seguem abertos — não espere sumir de todo. `hermes update` pela CLI não funciona
   nesta instalação (bundle do app).
2. **Higiene dos bancos (com o app fechado, backup antes):** `hermes -p <perfil> sessions
   optimize` (merge FTS + VACUUM, sem alterar dado) e `prune` de sessões antigas; limpar
   `state_meta` `gateway.admission.result.v1.*` antigos (54,7 MB no manager) — antes,
   conferir no código o ciclo de vida dessas chaves. Ganho esperado: menos tempo de
   escrita/checkpoint segurando o writer lock.
3. **Binding antigo da sessão `20260604_125535_55acda`** (SID/home de outro Windows): PATCH
   de sidebar → 403 em loop (1 req/10–20 s). Opção A: reescrever o `gateway.history_control.v1.…`
   para o SID/home atuais (app fechado + backup); opção B: deixar (ruído pequeno). Decidir.
4. **Opcional, não recomendado:** `gateway.loop_watchdog_max_strikes` 3→6 só adia o restart
   do watchdog; não mexe na causa.

## Regra de uso para multi-sessão (enquanto os bugs upstream estiverem abertos)

1. **Sessão por tarefa**; encerrar/arquivar as que terminaram (o gateway mantém sessões
   vivas em memória; 16 é o teto LRU).
2. **Não rodar duas sessões de contexto gigante ao mesmo tempo** (ex.: 400 mil tokens).
   Uma sessão dessas custa ~400 mil tokens de entrada *por chamada* e satura o processo único
   de todos os perfis. Antes de abrir outra grande, comprima ou comece sessão nova.
3. **Na 0.23.5, evite `/compress` manual enquanto usa outra janela** (#159239: o compress
   segura o lane serial do WS por 40–130 s para as outras sessões).
4. Se aparecer `request timed out after 30s: session.resume`, a sessão não se perdeu: é o
   gateway saturado pela sessão vizinha. Espere a outra terminar e tente de novo — cada
   clique é mais um RPC na fila.
