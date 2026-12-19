# P-01 · Hermes-Mobile — caderno do gestor

**Estado:** 2026-12-19 · **em manutenção** — app oficial Android Hermes Mobile (Nous
Research) configurado em `https://marlon-dell-pc.tail6ded59.ts.net:8444` (Direct,
Method=Password, username `admin`; senha fora do git em
`C:\Users\Marlon\hermes-mobile-acesso.txt`); projeto reativado só para este ajuste e
de volta à manutenção. Antes (08/12): **B aplicado** — STT local nos dois perfis,
motor testado no PC; GPT-Live segue bloqueado na chave OpenAI (Q-049).

## Pedido do DEV (08/12, nas palavras dele)

> "o Hermes Agent tem uma função de live que por alguma razão não está funcionando
> no Mobile Hermes, que eu uso configurado com Tailscale para com o computador.
> Investigue e verifique como corrigir isso. Faz um plano. Então implemente.
> Claro, usando o OpenCode."

## O que é o "Live" neste app

O cliente mobile usa o renderer do Desktop. A única função "Live" desse renderer é o
**GPT-Live** — o motor de voz full-duplex do compositor (`Voice chat engine`), que
delega o trabalho ao Hermes. Existe também **Live Transcription** (STT em streaming).
Os dois dependem de chave de provedor; nenhum é código do projeto Hermes-Mobile.

## Evidência medida (2026-12-08, sem alterar nada)

| Fato | Como foi medido |
|---|---|
| O celular está conectado hoje | `agent.log`: WebSocket aceito de `100.66.158.57` às 10:01–10:11; sessão `20261208_101121_a3429a`, `source=desktop` |
| O app é o Mono Hermes 0.4.0, com o menu GPT-Live | APK em `Downloads/mono-hermes-0.4.0-release.apk`; bundle `actions-lkNUO1UC.js` contém `voiceEngineLive`, `GPT-Live (full-duplex, delegates to Hermes)` e `Needs an OpenAI API key` |
| GPT-Live está **indisponível** no perfil da sessão e no default | `resolve_gpt_live_status()` → `{"mode":"chained","available":false,"reason":"no OpenAI API key (set OPENAI_API_KEY or voice.gpt_live.api_key)","model":"gpt-live-1","voice":"marin"}` |
| Não há chave OpenAI em lugar nenhum | `voice.gpt_live.api_key` vazio; `.env` de todos os perfis sem `OPENAI_API_KEY`/`VOICE_TOOLS_OPENAI_KEY`; `auth.json` sem credencial `openai-api`; variáveis de ambiente do Windows ausentes |
| A UI desabilita o item quando não há chave | renderer: `disabled = n || !available`; texto `voiceEngineLiveNeedsKey` = "Needs an OpenAI API key" |
| O fallback "chained" também está quebrado | `stt.provider=deepinfra` nos dois perfis e **sem** `DEEPINFRA_API_KEY`; `tts.provider=edge` (sem chave, ok); `faster-whisper 1.2.1` instalado |
| `:8444` (Webapp) está fora | `webapp.enabled:false`, `public_url` vazio, nada escutando em `127.0.0.1:9120`; `webapp-dist` de 11/11 contra servidor 0.23.5. **Não é o caminho em uso** — o app fala com `:8443` → `hermes serve` `:80` |

## Conclusão

O "Live" não está quebrado por bug de código. O servidor recusa o GPT-Live porque
**não existe chave OpenAI** no perfil que o app usa. A chave é a única peça que o
gestor não pode produzir: é decisão de custo do DEV (US$ 0,05 por minuto de sessão,
tempo ocioso incluso). Sem ela, a UI mostra GPT-Live desabilitado e cai no modo
"chained" — que, hoje, também falha porque o STT aponta para DeepInfra sem chave.

## Plano (uma escolha, três caminhos)

**A · GPT-Live (o "Live" de verdade).** O DEV adiciona uma chave OpenAI direta ao
`.env` do perfil `manager-developer-hermes` (e/ou do default). O proxy de áudio do
Nous não serve — o modo é *direct-key only*. Depois o OpenCode: confere o status,
define `voice.voice_chat_mode=gpt-live` (opcional; o app também troca), valida
`available:true`, testa uma sessão no celular e atualiza a doc do P-01.

**B · Sem custo.** Trocar `stt.provider` de `deepinfra` para `local`
(faster-whisper já instalado; modelo `base`, idioma `pt`). Faz a voz normal
(STT → Hermes → Edge TTS) funcionar. GPT-Live continua indisponível.

**C · Os dois.** B agora, para a voz funcionar hoje; A quando a chave existir.

## Execução (2026-12-08)

- **B foi aplicado como default** porque o formulário da Q-049 expirou sem resposta
  (regra do workspace: default reversível e segue).
- Briefs: `briefs/2026-12-08-p01-t001-voz-local.md` e `...-t001b-correcao-doc.md`.
- OpenCode: commit `af46fc7` (config + docs) e `a89a75f` (correção medição x hipótese),
  autor `OPENCODE-P01`.
- **Medição independente do gestor:** `hermes config get stt.provider` e
  `hermes -p manager-developer-hermes config get stt.provider` → `local`;
  `voice.voice_chat_mode` → `chained`; transcrição local do WAV de guarda →
  `Teste de voz do Hermes.` em **2,65 s** (`language=pt`, prob 1.0). Modelo em cache
  (142 MB). Repo pai sem arquivo nosso fora dos commits.
- **Não testado:** a chamada autenticada de voz a partir do celular.

## Pergunta aberta

**Q-049:** A (chave OpenAI + GPT-Live) segue aberta. O default **B** já está aplicado;
se o DEV quiser A, a chave entra por `.env`, nunca pelo chat.

## Riscos e limites

- O `hermes serve` (`:80`) atende esta própria sessão. Reiniciá-lo derruba o chat do
  celular por alguns segundos; a config de STT é lida por chamada, então B não exige
  restart.
- Chave em `.env` é segredo: não vai para git, print, doc ou chat.
- Modelo local baixa ~150 MB no primeiro uso e usa CPU; o teste real é no celular.
- **Não testado:** uma sessão GPT-Live de ponta a ponta, porque não há chave.

## Ajuste 2026-12-19 — app oficial Hermes Mobile (login por senha)

- App oficial Android Hermes Mobile (Nous Research) conectado ao Hermes do PC via
  Tailscale em `https://marlon-dell-pc.tail6ded59.ts.net:8444`, Direct, Method=Password,
  username `admin`.
- Login gravado em `dashboard.basic_auth` do perfil default (username `admin`, hash
  scrypt e secret de assinatura), via `hermes -p default webapp password --username
  admin --password-stdin`; gateway reiniciado para aplicar.
- Senha forte fora do git em `C:\Users\Marlon\hermes-mobile-acesso.txt` (não entra em
  doc, chat nem commit).
- Projeto reativado só para este ajuste e de volta à manutenção.

### Verificação do login (2026-12-19 19:47, gestor)

- `POST /auth/password-login` com `admin` + senha do arquivo → HTTP **200** em
  `http://127.0.0.1:9120` e em `https://marlon-dell-pc.tail6ded59.ts.net:8444`;
  com o cookie, `/api/status`, `/api/profiles`, `/api/profiles/sessions/sidebar` e `/`
  responderam **200**.
- `dashboard-auth.log`: `login_success`, provider `basic`, `user_id=admin`.
- Hermes v1.0.5, gateway rodando; `auth_providers: ["basic"]`;
  `hermes webapp --status` = `Serving at http://127.0.0.1:9120`.
- Tailscale Serve intacto: `:8444 → 127.0.0.1:9120`, `:8443 → :80`, `:443 → OpenCode`,
  `:10000 → 8642`. Plugin `hermes-mobile-app-connector` instalado e habilitado.
- Último acesso do celular nos logs: 17/12 19:58, IP `100.66.158.57`, usuário antigo
  `hermes`. O celular ainda não autenticou com o login novo.
- **Não testado:** login pelo app oficial no aparelho (não há celular na sessão).
  OAuth do Nous não está ativo (`hermes portal status` = not logged in), então o app
  anuncia só o método por senha.
