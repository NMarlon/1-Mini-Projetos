# 10 — Tarefas do projeto

Última atualização: **2026-12-08**

> **Para a próxima IA:** encontre a tarefa 🟡, leia o “como proceder” e
> continue. Atualize o status e faça commit ao terminar.

---

## Legenda

| Símbolo | Significado |
|---|---|
| 🟢 | Feito e validado |
| 🟡 | Em andamento |
| 🔴 | Bloqueado |
| ⚪ | Não iniciado |

---

## Fase 0 — Estrutura e documentação base

**Status:** 🟢

- [x] Criar `Hermes-Mobile/`.
- [x] Criar `.gitignore`.
- [x] Criar `README.md`.
- [x] Criar `AGENTS.md`.
- [x] Criar `DOCS/00` a `DOCS/12`.
- [x] Commit inicial.

**Como proceder se precisar refazer:** copiar a estrutura de
`DOCS/00-INDICE.md`; manter o padrão do projeto OpenCode.

---

## Fase 1 — Auth + `hermes serve` local

**Status:** 🟢

- [x] Criar `scripts/lib/common.ps1`.
- [x] Criar `scripts/Configurar-Hermes.ps1`.
- [x] Gerar usuário/senha/hash/secret.
- [x] Gravar no `.env` com backup e ACL.
- [x] Definir `dashboard.public_url`.
- [x] Subir `hermes serve` em `127.0.0.1:80`.
- [x] Validar `/api/status` com `auth_required: true` e `auth_providers`.
- [x] Validar login local.
- [x] Criar `scripts/Status-Diagnostico.ps1`.
- [x] Corrigir `model.default` de `deepseek-flash` para `deepseek-v4.1-flash`.
- [x] Commit.

**Evidências:** ver `DOCS/12-VERIFICACAO-E-TESTES.md` (2026-11-16 — Fase 1).

**Critério de aceite:**

```json
{
  "version": "0.23.3",
  "auth_required": true,
  "auth_providers": ["basic"],
  "profiles": ["..."]
}
```

**Como proceder:**

1. Ler `DOCS/02-ARQUITETURA-E-CONEXAO.md` (ADRs 002, 004, 005).
2. Rodar `hermes config get dashboard.public_url`.
3. Ver `DOCS/04-SCRIPTS-E-COMANDOS.md` seção 3.
4. Se o servidor não subir, ver `DOCS/06-TROUBLESHOOTING.md` seção 2.

---

## Fase 2 — Tailscale Serve `:8443`

**Status:** 🟢 (concluída em 2026-11-20)

- [x] Criar `scripts/Configurar-Tailscale.ps1`.
- [x] Criar handler `:8443 → 127.0.0.1:80`.
- [x] Confirmar que `:443 → 127.0.0.1:28894` continua.
- [x] Testar `/api/status` via HTTPS.
- [x] Testar login via HTTPS.
- [x] Commit.

**Evidência (2026-11-20):** `tailscale serve status` mostra três rotas ativas —
`443 → 127.0.0.1:28894` (OpenCode), `8443 → 127.0.0.1:80` (Hermes) e
`8444 → 127.0.0.1:9120` (Webapp).

**Critério de aceite:**

```powershell
tailscale serve status
# deve mostrar 443 (OpenCode) e 8443 (Hermes)
curl.exe -s https://marlon-dell-pc.tail6ded59.ts.net:8443/api/status
# JSON com auth_required: true
```

---

## Fase 3 — Autostart + scripts operacionais

**Status:** 🟢

- [x] Criar `scripts/Iniciar-Servidor.ps1`.
- [x] Criar `scripts/Iniciar-Mobile.ps1`.
- [x] Criar `scripts/Parar-Mobile.ps1`.
- [x] Criar `scripts/Instalar-Autostart.ps1`.
- [x] Criar `scripts/Remover-Autostart.ps1`.
- [x] Criar `scripts/Ver-Credenciais.ps1`.
- [x] Criar `scripts/Manter-Acordado.ps1` (não rodar).
- [x] Criar `scripts/Instalar-Tudo.ps1`.
- [x] Testar parar/subir e autostart.
- [x] Commit.

**Evidências:** ver `DOCS/12-VERIFICACAO-E-TESTES.md` (2026-11-16 — Fase 3).

**Critério de aceite:**

- `Get-ScheduledTask -TaskName "Hermes Mobile - Servidor"` existe.
- Após `Parar-Mobile.ps1` + `Iniciar-Servidor.ps1`, a URL volta.
- `Ver-Credenciais.ps1 -Revelar` mostra a senha.

---

## Fase 4 — Validação no celular e fechamento

**Status:** 🟢 (PC) / 🟡 (celular — ação humana pendente)

- [x] Gerar checklist do Pomelu (`DOCS/13-CHECKLIST-CELULAR.md`).
- [x] Testar a URL no PC (HTTPS + WebSocket + agente).
- [x] Preencher `DOCS/12-VERIFICACAO-E-TESTES.md` com evidências.
- [x] Atualizar `DOCS/09-ERROS-E-APRENDIZADOS.md`.
- [x] Atualizar `DOCS/01-VISAO-GERAL.md` (estado atual).
- [x] Atualizar `AGENTS.md` (data/estado).
- [x] Verificar que não há segredo no Git.
- [ ] **Ação humana:** instalar o Pomelu no celular e conectar.
- [x] Commit final.

**Próximo passo humano:** seguir `DOCS/13-CHECKLIST-CELULAR.md`.

---

## Fase 5 — Webapp oficial + gateway estável

**Status:** 🟢

- [x] Copiar renderer do app instalado para `webapp-dist`.
- [x] Gravar `HERMES_WEBAPP_DIST` no `.env`.
- [x] Ligar `webapp.enabled` no gateway (9120) e `public_url` 8444.
- [x] Instalar o gateway como login item (`Hermes_Gateway.vbs`).
- [x] Publicar `:8444` no Tailscale Serve.
- [x] Validar login e HTML do webapp (`__HERMES_UI_SURFACE__`).
- [x] Atualizar `Status-Diagnostico.ps1` e `Iniciar-Mobile.ps1`.
- [x] Commit.

**Evidências:** ver `DOCS/12-VERIFICACAO-E-TESTES.md` (2026-11-17 — Fase 5).

---

## Fase 6 — Mono Hermes (opcional)

**Status:** 🟡 (conecta; aviso de versão)

- [x] Instalar Mono Hermes v0.4.0 (APK GitHub).
- [x] Conectar em `:8443` com usuário/senha.
- [x] Migrar `hermes serve` para `127.0.0.1:80` para aceitar
  `Origin: http://localhost` do WebView.
- [x] Testar WebSocket com `Origin: http://localhost` → OK.
- [x] Validar login/WebSocket/sessão.
- [ ] Acompanhar release do app compatível com 0.23.x.
- [ ] Opcional: usar o Webapp `:8444` para o workspace completo.

**Decisão:** o aviso de versão é informativo; o Webapp é a rota alinhada.

---

## Fase 7 — Watchdog / resiliência a updates

**Status:** 🟢

- [x] Diagnosticar o 502 do Mono Hermes (serve caído após update da Store).
- [x] Subir o `hermes serve` e validar `/api/status` local/público.
- [x] Validar o WSS com `Origin: http://localhost`.
- [x] Criar `Instalar-Watchdog.ps1` (tarefa a cada 5 min).
- [x] Integrar o watchdog ao `Instalar-Autostart.ps1`.
- [x] Documentar em `06`, `09`, `10`, `12` e `AGENTS.md`.
- [ ] Confirmar no celular que o Mono Hermes reconectou.

**Evidências:** ver `DOCS/12-VERIFICACAO-E-TESTES.md` (2026-11-24).

---

## Estado final (2026-11-24)

| Item | Estado |
|---|---|
| PC / servidor | 🟢 `hermes serve` 0.23.3 em 80 (PID 23344) |
| Tailscale 8443 | 🟢 ativo (Pomelu/Mono Hermes) |
| Tailscale 8444 | 🟢 ativo (Webapp) |
| Auth | 🟢 basic (scrypt) |
| OpenCode 443 | 🟢 preservado |
| Autostart | 🟢 Tarefa `Hermes Mobile - Servidor` + Startup `Hermes_Gateway.vbs` |
| Watchdog | 🟢 Tarefa `Hermes Mobile - Watchdog` a cada 5 min |
| Gateway | 🟢 `gateway_running: true`, `overall: ok` |
| Webapp | 🟢 login/HTML/serve 200 |
| Agente via HTTPS/WSS | 🟢 respondeu `OK` |
| Pomelu no celular | 🟢 conectado |
| Mono Hermes | 🟡 conecta; aviso de versão (0.22 vs 0.23.3) |
| Plugin de push | ⚪ parkeada (decisão do Marlon em 20/11/2026) |

---

## Fase 5 — Plugin Pomelu (parkeada)

**Status:** ⚪ parkeada (decisão do Marlon em 2026-11-20)

- [ ] Avaliar o plugin `ateymoori/pomelu-hermes-plugin`.
- [ ] Instalar `hermes plugins install ateymoori/pomelu-hermes-plugin --enable`.
- [ ] Rodar `hermes pomelu setup`.
- [ ] Reiniciar o `hermes serve`.
- [ ] Testar push com o app fechado.
- [ ] Documentar em `DOCS/11-BACKLOG-E-IDEIAS.md`.

**Decisão do Marlon em 16/11/2026:** deixar no backlog.
**Decisão do Marlon em 20/11/2026:** parkear — fica para depois, sem ação no momento.

---

## Tarefas avulsas

### T-01 — Investigar `install out of sync`

**Status:** ⚪

- O `hermes` imprime aviso em todo comando.
- `hermes doctor` mostra o runtime staged ativo.
- **Não** rodar update/rebuild sem backup (REGRA 13).
- Ideia: `hermes update` em uma janela com backup do `.env` e da home.

### T-02 — Revisar o plugin de push

**Status:** ⚪

- Ler `ateymoori/pomelu-hermes-plugin` e o `relay/`.
- Verificar o que sai da máquina.
- Decidir com o Marlon.

### T-03 — Documentar o Desktop coexistindo

**Status:** ⚪

- Testar abrir o Hermes Desktop enquanto o `hermes serve` do projeto roda.
- Verificar se ele anexa ao mesmo servidor ou sobe outro.
- Documentar em `02-ARQUITETURA`.

### T-04 — Voz no celular: STT local e diagnóstico do GPT-Live

**Status:** ✅ 2026-12-08 (config + motor local no PC; falta o teste no celular)

- [x] Trocar `stt.provider` de `deepinfra` para `local` nos dois perfis.
- [x] Confirmar `local` em `hermes config get` e no perfil
  `manager-developer-hermes`.
- [x] Provar o motor local: `faster_whisper 1.2.1` +
  `ctranslate2 4.8.3` importam; WAV SAPI (pt-BR) transcrito como
  `Teste de voz do Hermes.`
- [x] Registrar que a primeira transcrição baixa ~150 MB (141 MB medidos)
  e que **não** é preciso reiniciar o `hermes serve`.
- [x] Documentar em `06-TROUBLESHOOTING.md` seção 13 e
  `09-ERROS-E-APRENDIZADOS.md` E030.
- [ ] Testar a voz no celular (a primeira transcrição baixa o modelo; o teste
  do motor local foi feito no PC).
- [ ] **Pendência:** GPT-Live segue bloqueado por falta de chave OpenAI
  (custo US$ 0,05/min; decisão do Marlon). Não habilitar sem autorização.

**Evidência:** `hermes config set stt.provider local` aplicado nos dois
perfis; transcrição real do WAV retornou o texto acima.
