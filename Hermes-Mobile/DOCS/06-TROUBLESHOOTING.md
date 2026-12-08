# 06 — Troubleshooting

Última atualização: **2026-12-08**

> Antes de qualquer coisa, rode:
> `powershell -ExecutionPolicy Bypass -File .\scripts\Status-Diagnostico.ps1 -SalvarEmLog`

---

## 1. O Pomelu não conecta

### Sintoma: “Connection failed” / timeout

**Causas prováveis:**

1. Tailscale do celular desconectado.
2. PC dormindo/desligado.
3. `hermes serve` não está rodando.
4. Tailscale Serve `:8443` não está configurado.
5. URL errada no app.

**Verificar no PC:**

```powershell
tailscale status
tailscale serve status
Get-NetTCPConnection -LocalPort 80 -State Listen
curl.exe -s http://127.0.0.1:80/api/status
curl.exe -s https://marlon-dell-pc.tail6ded59.ts.net:8443/api/status
```

**Correção:**

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Iniciar-Mobile.ps1
```

No celular: abrir o Tailscale e confirmar que `a32-de-marlon` aparece
conectado.

### Sintoma: “HTTP 502” depois de uma atualização do Hermes

O **502** vem do Tailscale Serve: o proxy está de pé, mas o backend
(`hermes serve` em `127.0.0.1:80`) não está escutando. O OpenCode em `:443`
continua funcionando, então **não é o Tailscale**.

**Confira no PC:**

```powershell
hermes serve --status
Get-NetTCPConnection -LocalPort 80 -State Listen
curl.exe -s -o NUL -w "%{http_code}" http://127.0.0.1:80/api/status
curl.exe -s -o NUL -w "%{http_code}" https://marlon-dell-pc.tail6ded59.ts.net:8443/api/status
```

- `hermes serve --status` vazio + porta 80 sem listener = serve caído.
- Logs da tarefa: `logs/task-servidor-*.log` (o último registro costuma
  mostrar o build antigo do Hermes).

**Causa comum:** a Microsoft Store atualiza o Hermes, encerra o processo
antigo e a tarefa de autostart (que só roda no logon) não o reinicia.

**Correção:**

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Iniciar-Mobile.ps1
```

Depois confirme o 200 local e público, e teste o WebSocket com
`logs\teste-origin.py` se o app ainda reclamar. O **watchdog** (tarefa
`Hermes Mobile - Watchdog`, a cada 5 min) corrige isso sozinho nas próximas
vezes. Para conferir/instalar:

```powershell
Get-ScheduledTask -TaskName "Hermes Mobile - Watchdog"
powershell -ExecutionPolicy Bypass -File .\scripts\Instalar-Watchdog.ps1
```

### Sintoma: “401 / Invalid credentials”

- Usuário/senha errados.
- A senha foi rotacionada e o app ainda tem a antiga.
- O `HERMES_DASHBOARD_BASIC_AUTH_USERNAME` não confere.

**Correção:**

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Ver-Credenciais.ps1 -Revelar
```

No Pomelu, remover o servidor e adicionar de novo.

### Sintoma: “400 Host refused”

O `dashboard.public_url` não corresponde ao host usado pelo app.

- Confira o valor:
  `hermes config get dashboard.public_url`
- Deve ser exatamente
  `https://marlon-dell-pc.tail6ded59.ts.net:8443`.
- Se o nome do PC mudou, atualize e reinicie.

### Sintoma: “Gateway too old” / versão

O Pomelu exige Hermes **0.21.5+**. Confira:

```powershell
curl.exe -s https://marlon-dell-pc.tail6ded59.ts.net:8443/api/status
```

Se a versão for menor, atualize o Hermes (com backup e autorização).

### Sintoma: conecta mas o WebSocket cai

- Verifique se o Tailscale Serve está proxying WebSocket (ele suporta).
- Veja `hermes logs --since 30m`.
- Teste a URL no navegador do celular: deve aparecer a tela de login do
  dashboard.

## 2. O servidor não sobe

### Sintoma: `hermes serve` falha ao iniciar

Verifique o log:

```powershell
Get-ChildItem "$env:LOCALAPPDATA\HermesMobile\logs" | Sort-Object LastWriteTime -Descending | Select-Object -First 3
Get-Content <log> -Tail 80
```

Causas comuns:

| Erro | Causa | Correção |
|---|---|---|
| `auth provider required` | `dashboard.public_url` setado sem auth | Rode `Configurar-Hermes.ps1` |
| `address already in use` | Porta 80 ocupada | Use `-Porta 9121` ou pare o processo |
| `Webapp build failed` | `--skip-build` ausente | Use `--skip-build` (o script já usa) |
| `install out of sync` | Aviso pré-existente da Store | Não impede; não rode update sem backup |

### Sintoma: porta 80 ocupada pelo Desktop

```powershell
hermes serve --status
Get-NetTCPConnection -LocalPort 80 -State Listen
```

- Se for o Desktop, **não mate**. Use outra porta:
  `Iniciar-Mobile.ps1 -Porta 9121` e
  `tailscale serve --bg --https=8443 http://127.0.0.1:9121`.

## 3. Tailscale Serve

### Sintoma: `Serve is not enabled on your tailnet`

O recurso Serve precisa ser aprovado uma vez no tailnet. O comando imprime
um link `https://login.tailscale.com/f/serve?...`; abra e aprove.

### Sintoma: `tailscale serve status` não mostra 8443

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Configurar-Tailscale.ps1
tailscale serve status --json
```

### Sintoma: HTTPS não funciona

Fallback privado (ainda dentro do tailnet):

```powershell
tailscale serve --bg --http=8443 http://127.0.0.1:80
```

A URL fica `http://marlon-dell-pc.tail6ded59.ts.net:8443` (sem TLS). O
Pomelu aceita, mas o microfone/PWA podem não funcionar. Prefira HTTPS.

### Sintoma: o 443 do OpenCode quebrou

```powershell
tailscale serve status
```

Deve mostrar `:443 → 127.0.0.1:28894`. Se não, restaure pelo projeto do
OpenCode (`Iniciar-Mobile.ps1` de lá) ou rode:

```powershell
tailscale serve --bg --https=443 http://127.0.0.1:28894
```

**Nunca** rode `tailscale serve reset` sem entender o que será removido.

## 4. Autostart

### Sintoma: após reiniciar, o Pomelu não conecta

```powershell
Get-ScheduledTask -TaskName "Hermes Mobile - Servidor"
Get-ScheduledTaskInfo -TaskName "Hermes Mobile - Servidor"
```

- `State` deve ser `Ready`/`Running`.
- Veja o log em `logs/task-servidor-*.log`.
- Rode `Instalar-Autostart.ps1` de novo se a tarefa sumiu.
- Confira o watchdog: `Get-ScheduledTask -TaskName "Hermes Mobile - Watchdog"`.
  Ele roda a cada 5 min e garante o serve em `127.0.0.1:80`.
- **Atenção:** a tarefa pode ficar `Running` enquanto o servidor roda.
  `Stop-ScheduledTask` não garante matar o processo filho; use
  `Parar-Mobile.ps1` para parar pelo PID da porta.

### Sintoma: a tarefa roda mas o servidor não sobe

- O caminho da pasta mudou? Reinstale o autostart.
- O `hermes` não está no PATH do usuário? Use o caminho absoluto do
  `hermes.exe` no script.
- Veja o log do `Iniciar-Servidor.ps1`.

## 5. PC dormindo

Se o PC suspender, o celular perde o acesso. O projeto **não altera energia**
(REGRA 14). Opções:

- Manter o PC na tomada e configurar o Windows manualmente.
- Rodar `Manter-Acordado.ps1 -Ativar` **somente com autorização**.

## 6. Hermes atualizado

Após atualizar o Hermes:

1. `Status-Diagnostico.ps1`
2. Testar `/api/status` e login.
3. Rodar `Iniciar-Mobile.ps1` (a Store pode ter matado o serve).
4. Se o Pomelu recusar a versão, veja se há atualização do app.
5. Se o protocolo mudou, registre em `09-ERROS-E-APRENDIZADOS.md`.

## 7. Modelo rejeitado pelo provider

### Sintoma

O agente responde com erro parecido com:

```text
HTTP 400: Model deepseek-flash isn't included in OpenCode Go.
```

### Causa

O `model.default` do `config.yaml` aponta para um alias que o provider não
aceita mais (ex.: `deepseek-flash` em vez de `deepseek-v4.1-flash`).

### Correção

```powershell
# Backup
Copy-Item "$env:LOCALAPPDATA\hermes\config.yaml" `
  "$env:LOCALAPPDATA\HermesMobile\backups\config-$(Get-Date -Format yyyyMMdd-HHmmss).yaml"

# Ajustar o padrão
hermes config set model.default deepseek-v4.1-flash

# Conferir
hermes config get model
hermes status
```

Depois reinicie o `hermes serve` (`Parar-Mobile.ps1` + `Iniciar-Mobile.ps1`)
e teste um prompt curto.

Para trocar só a sessão (sem persistir), use o slash command no chat:

```text
/model deepseek-v4.1-flash --provider opencode-go
```

### Como evitar

- Após trocar de plano/provider, valide com um prompt curto.
- O `Status-Diagnostico.ps1` mostra o modelo atual? Ainda não; veja
  `hermes status`.
- Não edite `config.yaml` à mão sem backup.

## 8. Webapp (8444) não abre

### Sintoma: 502 / timeout em `https://...:8444`

1. Confira o gateway e o webapp:
   ```powershell
   hermes gateway status
   Get-NetTCPConnection -LocalPort 9120 -State Listen
   curl.exe -s http://127.0.0.1:9120/api/status
   tailscale serve status
   ```
2. Se 9120 não estiver escutando:
   ```powershell
   hermes gateway start
   # ou
   powershell -ExecutionPolicy Bypass -File .\scripts\Configurar-Webapp.ps1
   ```
3. Se `HERMES_WEBAPP_DIST` estiver ausente ou sem `index.html`:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\Configurar-Webapp.ps1 -Forcar
   ```
4. Veja `%LOCALAPPDATA%\hermes\logs\gateway.log`.

### Sintoma: login funciona, mas a tela fica em branco

- Recopie o renderer (`Configurar-Webapp.ps1 -Forcar`) — pode ser de uma
  versão anterior do Hermes.
- Abra o console do Chrome e veja se algum `assets/*.js` deu 404.
- Se persistir, use o Pomelu em `:8443` e registre em
  `09-ERROS-E-APRENDIZADOS.md`.

## 9. Aviso de versão no Mono Hermes

O Mono Hermes v0.4.0 foi construído para Hermes **0.22.0**. No servidor
**0.23.3** ele mostra um aviso de versão (informativo, dispensável). Não há
release mais nova do app até 24/11/2026.

- Se o chat/sessões funcionarem, ignore o aviso.
- Para o workspace completo e alinhado, use o **Webapp `:8444`**.
- Acompanhe novas releases: <https://github.com/Monoperro0207/mono-hermes/releases>

## 10. Gateway intermitente

### Sintoma: “Gateway” vermelho/offline no Desktop ou Mono Hermes

O gateway de mensageria pode estar parado ou rodando manualmente. Confira:

```powershell
hermes gateway status
```

Se estiver “Running manually”, instale como item de login:

```powershell
hermes gateway install --force --start-on-login
```

Se o UAC for pedido e você não aprovar, o Hermes usa a pasta Startup
(`Hermes_Gateway.vbs`), o que também resolve.

## 11. Logs úteis

```powershell
hermes logs --since 1h
hermes logs errors
Get-Content "$env:LOCALAPPDATA\HermesMobile\logs\servidor-*.log" -Tail 100
```

## 12. Reset de emergência

```powershell
# Parar só o servidor deste projeto
powershell -ExecutionPolicy Bypass -File .\scripts\Parar-Mobile.ps1

# Remover o handler 8443
tailscale serve --https=8443 off

# Reconfigurar tudo
powershell -ExecutionPolicy Bypass -File .\scripts\Instalar-Tudo.ps1
```

## 13. Voz / “Live” no celular

### Sintoma: o botão “Live” (GPT-Live) fica desabilitado

`resolve_gpt_live_status()` devolve:

```json
{"available": false, "reason": "no OpenAI API key (set OPENAI_API_KEY or voice.gpt_live.api_key)"}
```

**Causa:** o GPT-Live usa a API da OpenAI **direta** (chave própria), não o
proxy do Nous. O custo é de **US$ 0,05/min**, e por isso o recurso está
bloqueado por decisão de custo do DEV (Q-049). Não é bug do app nem da
conexão Tailscale.

**Correção:** nenhuma por enquanto. Para habilitar seria preciso criar uma
chave OpenAI e configurar `OPENAI_API_KEY` (ou `voice.gpt_live.api_key`),
com autorização do Marlon. **Não** habilite por conta própria.

### Risco: a voz normal (chained) não tinha provedor de transcrição

Medido na config (não testado de ponta a ponta no celular): o `stt.provider`
estava em `deepinfra` **sem** `DEEPINFRA_API_KEY` no `.env`, na config ou no
pool. Se o modo `chained` fosse usado, a transcrição falharia.

**Correção aplicada em 2026-12-08 (nos dois perfis):**

```powershell
hermes config set stt.provider local
hermes -p manager-developer-hermes config set stt.provider local
hermes config get stt.provider                          # local
hermes -p manager-developer-hermes config get stt.provider  # local
```

- Usa o **faster-whisper 1.2.1** (já embutido no payload, com
  `ctranslate2 4.8.3`); nada a instalar.
- `stt.local.model = base`, `language = pt`.
- A **primeira** transcrição baixa o modelo (~150 MB; medido: 141 MB em
  `C:\Users\Marlon\.cache\huggingface\hub\models--Systran--faster-whisper-base`).
  As seguintes usam o cache.
- **Não** precisa reiniciar o `hermes serve`: o `load_config` invalida o
  cache por mtime, então a mudança vale na próxima chamada.

**Evidência do motor local (sem tocar no serve):** WAV sintetizado com SAPI
(voz `Microsoft Maria Desktop`, pt-BR) transcrito com
`WhisperModel("base", device="cpu", compute_type="int8")` e `language="pt"`
devolveu `Teste de voz do Hermes.`

> Observação (medida em 2026-12-08): o
> `tools\python-3.14.9+...\python.exe` do payload executa normalmente fora do
> MSIX. Quem não executa é o `venv\Scripts\python.exe` do payload, porque o
> `pyvenv.cfg` aponta para o caminho de build (`C:\runner\...`). Para testar o
> motor local, use o Python de `tools\` com `PYTHONPATH` apontando para
> `pm-runtime\Lib\site-packages`, `venv\Lib\site-packages` e `hermes-agent`;
> alternativa: um venv de
> `%LOCALAPPDATA%\hermes\installs\*\environments\*\venv`.
