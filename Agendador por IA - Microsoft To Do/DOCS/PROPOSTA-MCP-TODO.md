# Proposta — MCP Microsoft To Do (P-08)

**Projeto:** Agendador por IA
**Tarefa:** T-P08-001 — pesquisa e proposta
**Executor:** OpenCode
**Data:** 2026-11-29
**Natureza:** pesquisa documental. Nada foi instalado, configurado ou implementado.

---

## Aviso de método e de divergência

**Acesso web:** sim, verificado nesta sessão (HTTP 200 nas fontes citadas). Toda a pesquisa foi
documental, sem chamada autenticada ao Graph.

**Divergência medida em relação ao brief (não adaptada em silêncio):** o brief pede o formato de
config local do OpenCode com os campos `type`, `command`, `environment` e `enabled`. A versão
instalada nesta máquina é o **OpenCode 2.4.2** (`%LOCALAPPDATA%\Programs\ai.opencode.desktop\resources\opencode-cli.exe --version`
→ `opencode v2.4.2`). Nessa versão:

- O formato documentado e vigente é `mcp.servers.<nome>` e o campo de desligamento é **`disabled`**
  (`false` = ligado). A doc do V2 diz textualmente: *"V2 does not place server names directly under
  `mcp`"* e *"Use `disabled`, not an `enabled` field"*;
- O formato plano `mcp.<nome>` (com `enabled`) **ainda é aceito** pelo schema, mas está marcado como
  `deprecated` no `https://opencode.ai/config.json`, e é o que o exemplo real do workspace
  (`C:\MarlonScripts\Jessica Haguiwara\opencode.json`, servidor `browser`, chaves `type`/`command`/`enabled`)
  usa.

Por isso a seção 3 mostra **as duas formas**, com a versão em que cada uma foi verificada, e recomenda
a forma V2. Nenhum outro ponto do brief conflitou com a realidade medida.

---

## 1. API — Microsoft Graph To Do v1.0

Base: `https://graph.microsoft.com/v1.0`. Versão estável (`v1.0`); a `beta` não é necessária para
leitura de listas e tarefas.

### 1.1 Endpoints úteis para a v1 (somente leitura)

| Operação | Requisição | Observação |
|---|---|---|
| Listar listas | `GET /me/todo/lists` | devolve `todoTaskList[]` |
| Ler uma lista | `GET /me/todo/lists/{listId}` | metadados da lista |
| Listar tarefas | `GET /me/todo/lists/{listId}/tasks` | devolve `todoTask[]` |
| Detalhe da tarefa | `GET /me/todo/lists/{listId}/tasks/{taskId}` | propriedades e relacionamentos |
| Checklist da tarefa | `GET /me/todo/lists/{listId}/tasks/{taskId}/checklistItems` | chamada separada |

Fonte: [To Do API overview](https://learn.microsoft.com/en-us/graph/todo-concept-overview),
[List lists](https://learn.microsoft.com/en-us/graph/api/todo-list-lists?view=graph-rest-1.0),
[List tasks](https://learn.microsoft.com/en-us/graph/api/todotasklist-list-tasks?view=graph-rest-1.0),
[Get task](https://learn.microsoft.com/en-us/graph/api/todotask-get?view=graph-rest-1.0),
[List checklistItems](https://learn.microsoft.com/en-us/graph/api/todotask-list-checklistitems?view=graph-rest-1.0).

### 1.2 Campos que interessam

`todoTask` ([referência](https://learn.microsoft.com/en-us/graph/api/resources/todotask?view=graph-rest-1.0)):

| Campo | Tipo | Uso na UI/MCP |
|---|---|---|
| `id` | string | chave; **muda quando a tarefa é movida de lista** |
| `title` | string | título |
| `status` | `notStarted` \| `inProgress` \| `completed` \| `waitingOnOthers` \| `deferred` | filtro "abertas/concluídas" |
| `importance` | `low` \| `normal` \| `high` | ordenação/destaque |
| `dueDateTime` | `dateTimeTimeZone` | prazo (objeto `{dateTime, timeZone}`, **não** é instante ISO puro) |
| `completedDateTime` | `dateTimeTimeZone` | quando foi concluída |
| `createdDateTime`, `lastModifiedDateTime` | DateTimeOffset (UTC) | ordenação e cache |
| `body` | `itemBody` | notas |
| `categories` | string[] | etiquetas |
| `isReminderOn`, `reminderDateTime`, `startDateTime`, `recurrence` | — | úteis em fase futura |
| `hasAttachments` | bool | indicador |

`todoTaskList`: `id`, `displayName`, `isOwner`, `isShared`, `wellKnownListName`
(`none`, `defaultList`, `flaggedEmails`).

`checklistItem` ([referência](https://learn.microsoft.com/en-us/graph/api/resources/checklistitem?view=graph-rest-1.0)):
`id`, `displayName`, `isChecked`, `createdDateTime`, `checkedDateTime`.

**Ponto de atenção:** `checklistItems` é relacionamento, não vem no `GET .../tasks`. A doc de
`todoTask` só documenta `$expand` para propriedades estendidas; **não há `$expand=checklistItems`
documentado** para `get task`. Portanto o desenho deve assumir uma chamada extra por tarefa
(N+1) ou carregar checklist sob demanda no detalhe. Isso está na lista de unknowns (seção 8).

### 1.3 Paginação

Server-side paging: quando há mais páginas, a resposta traz `@odata.nextLink`. É obrigatório seguir
a URL inteira até ela sumir; não se deve extrair `$skiptoken`/`$skip` para montar outra requisição.
`$top` existe, mas o tamanho máximo por página depende da API e não está documentado para To Do.
Fonte: [Paging Microsoft Graph data](https://learn.microsoft.com/en-us/graph/paging).

Consequência para o MCP: toda listagem precisa de um laço de `nextLink`, com teto de páginas
(ex.: 20) para não travar uma tool call.

### 1.4 Throttling

- Excesso → **HTTP 429** com header `Retry-After`; a resposta traz `error.code = TooManyRequests`.
- Regra: esperar o `Retry-After` e repetir; se não houver header, backoff exponencial.
- Limite global publicado: **130.000 requisições / 10 s por app em todos os tenants**. A página de
  limites por serviço **não traz uma seção de To Do** — ou seja, não há limite específico publicado
  para To Do (unknown, seção 8).
Fonte: [Graph throttling guidance](https://learn.microsoft.com/en-us/graph/throttling).

Para uso pessoal (uma conta, leitura sob demanda) o risco é baixo; ainda assim o cliente deve
tratar 429 e cachear respostas por alguns minutos.

### 1.5 Permissões: `Tasks.Read` × `Tasks.ReadWrite`

| Permissão (delegada) | Permite | Necessária na v1? |
|---|---|---|
| `Tasks.Read` | ler listas e tarefas do usuário, inclusive compartilhadas; **não** cria, altera nem apaga | **sim** |
| `Tasks.ReadWrite` | criar, ler, atualizar e apagar listas/tarefas | não (escrita fora de escopo) |
| `Tasks.Read.All` | todas as tarefas do tenant, sem usuário | não (é permissão de aplicativo, exige admin) |

`Tasks.Read` delegada: **admin consent = No** e **disponível para consentimento em contas pessoais
Microsoft**. Escopo pedido no login: `Tasks.Read offline_access openid profile`.
Fonte: [Microsoft Graph permissions reference](https://learn.microsoft.com/en-us/graph/permissions-reference)
(entrada `Tasks.Read`, id `f45671fb-e0fe-4b4b-be20-3d3ce43f1bcb`).

---

## 2. Login — Authorization Code + PKCE (public client, loopback)

### 2.1 Fluxo escolhido

1. App gera `code_verifier` aleatório e `code_challenge = BASE64URL(SHA256(verifier))`, mais um
   `state` aleatório.
2. Abre o navegador do sistema em
   `https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize` com
   `response_type=code`, `client_id`, `redirect_uri=http://localhost:8765/callback`,
   `scope=Tasks.Read offline_access openid profile`, `state`, `code_challenge`,
   `code_challenge_method=S256`.
3. Usuário entra na conta pessoal e consente.
4. Microsoft redireciona para o loopback com `?code=...&state=...`; o app confere o `state`.
5. `POST https://login.microsoftonline.com/consumers/oauth2/v2.0/token` com
   `grant_type=authorization_code`, `code`, `redirect_uri`, `client_id`, `code_verifier` — **sem
   `client_secret`**. Public clients não usam segredo.
6. Guarda `refresh_token`; usa `access_token` como `Authorization: Bearer` no Graph.
7. Renovação: `grant_type=refresh_token` com o mesmo `client_id`, sem segredo.

Fonte: [Microsoft identity platform and OAuth 2.0 authorization code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow).

**Por que `consumers`:** conta pessoal (outlook/hotmail/live). A authority aceita `common`,
`organizations`, `consumers` ou um tenant id; para MSA pura, `consumers` é o valor correto.
Fonte: [Microsoft identity platform endpoints](https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols).

**Conta pessoal exige tenant?** Sim, para existir o *app registration*: ao entrar no Entra com uma
conta pessoal, ela passa a ter um **Default Directory** (tenant próprio, criado automaticamente).
O app registration mora nesse diretório, mas como o público é "Personal accounts only", o login
**não** usa o tenant id — usa `consumers`. O `Directory (tenant) ID` que aparece no portal não entra
no fluxo.

### 2.2 Redirect URI em loopback

- `http://` só é aceito para `localhost`; é o caso de app nativo em desenvolvimento local.
- **A porta é ignorada** no matching de URIs de localhost (RFC 8252): `http://localhost/MyApp` casa
  com `http://localhost:5000/MyApp`. O **path**, porém, é comparado.
- Não se deve registrar várias URIs de localhost que só diferem na porta.
- A doc recomenda `127.0.0.1` em vez de `localhost`, **mas o portal não aceita `http://127.0.0.1`
  pela caixa de texto** — só via manifest (`replyUrlsWithType`, tipo nativo). Para reduzir atrito,
  a proposta usa `http://localhost:8765/callback` fixo (porta fixa evita qualquer ambiguidade).
Fonte: [Redirect URI (reply URL) best practices and limitations](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url).

### 2.3 Tempo de vida dos tokens

- **Access token:** padrão variável entre **60 e 90 minutos** (média 75) — o `expires_in` do token
  response deve ser a fonte de verdade.
- **Refresh token:** a doc de auth code diz que, para web/native, **não há lifetime especificado**;
  pode expirar, ser revogado ou perder privilégios. A página de token lifetimes (políticas do Entra)
  registra `MaxInactiveTime = 90 dias` e `MaxAge = until-revoked` como defaults **do Entra ID**.
  Para MSA pura o comportamento pode divergir — tratar como "expira um dia, sem aviso" e ter
  mensagem clara de "faça login de novo".
Fontes: [auth code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow),
[Configurable token lifetimes](https://learn.microsoft.com/en-us/entra/identity-platform/configurable-token-lifetimes).

Implicação prática: o MCP **não pode** assumir refresh válido para sempre. Se o refresh falhar, a
tool retorna erro acionável ("abra INICIAR.bat e entre de novo"), nunca um stack trace.

### 2.4 Passo a passo exato no Entra (para o Marlon executar)

Tempo estimado: **~10 minutos**. Fazer uma única vez.

1. Abrir `https://entra.microsoft.com` e entrar com a **conta pessoal** (a mesma do To Do).
2. No canto superior, abrir o ícone de engrenagem (**Settings**) → **Directories**. Se existir
   "Default Directory", selecioná-lo. Se o portal oferecer criar um diretório, aceitar o padrão
   (ele é criado junto com a conta; não é preciso assinatura para usar o app registration).
3. No menu lateral: **Entra ID → App registrations → New registration**.
4. **Name:** `Agendador To Do (local)` (qualquer nome; aparece na tela de consentimento).
5. **Supported account types:** escolher **"Personal Microsoft accounts only"**. (Não escolher
   "single tenant" nem "multitenant": o login é MSA.)
6. Em **Redirect URI**, na lista de plataformas escolher **"Public client/native (mobile & desktop)"**
   — em algumas versões do portal o rótulo aparece como **"Mobile and desktop applications"** — e
   digitar exatamente: `http://localhost:8765/callback`.
7. Clicar **Register**.
8. Na tela **Overview**, copiar o **Application (client) ID** (GUID). É o único dado que o projeto
   precisa. **Não** é segredo; pode ficar em arquivo de config.
9. Menu **Manage → Authentication**:
   - conferir que a Redirect URI `http://localhost:8765/callback` está listada em "Mobile and
     desktop applications";
   - em **Advanced settings → Allow public client flows**, marcar **Yes**;
   - **Save**. (Para auth code + PKCE em loopback o toggle não é estritamente obrigatório, mas é o
     que a doc de public client manda configurar e evita surpresa se depois usarmos device code.)
10. Menu **Manage → API permissions → Add a permission → Microsoft Graph → Delegated permissions**:
    - marcar **`Tasks.Read`**;
    - em **OpenId permissions**, marcar **`offline_access`**, **`openid`** e **`profile`**;
    - **Add permissions**.
11. **Consentimento:** com conta pessoal não existe "admin consent" de tenant. O consentimento é
    dado por você na primeira vez que o app abrir o navegador. Se o botão *Grant admin consent*
    estiver disponível, pode usar; não é obrigatório.
12. **Conferência final:** *Overview* mostra o client ID; *Authentication* mostra a redirect e
    "Allow public client flows: Yes"; *API permissions* mostra `Tasks.Read` (e os escopos OpenID).
13. **Opcional (só se quiser 127.0.0.1):** *Manage → Manifest* → em `replyUrlsWithType`, adicionar
    `{"url": "http://127.0.0.1:8765/callback", "type": "InstalledClient"}` → **Save**. A caixa
    normal do portal recusa `http://127.0.0.1`; o manifest aceita.

Referências do passo a passo:
[Register an application](https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-register-app),
[Configure desktop apps that call web APIs](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-desktop-app-configuration),
[reply URL](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url).

---

## 3. MCP — protocolo, SDK, transporte e configuração no OpenCode

### 3.1 Versões atuais (verificadas em 29/11/2026)

| Peça | Versão | Fonte |
|---|---|---|
| Protocolo MCP | **2026-07-28** (current) | [Versioning](https://modelcontextprotocol.io/specification/versioning) |
| SDK Python (`mcp`) | **2.3.0** (requer Python ≥ 3.10) | PyPI `mcp` |
| SDK TypeScript (`@modelcontextprotocol/sdk`) | **1.32.2** | npm |
| OpenCode instalado | **2.4.2** | `opencode-cli.exe --version` |
| Python local | 3.11.9 (e 3.15 disponível) | `python --version` / `py -0p` |

**Mudança importante no SDK Python 2.x:** `FastMCP` foi renomeado para **`MCPServer`**
(`from mcp.server import MCPServer`); o caminho antigo `mcp.server.fastmcp` não existe mais. O SDK
2.x fala o protocolo 2026-07-28, que **remove o handshake `initialize`** e usa um probe
`server/discover`. A doc de migração é explícita.
Fontes: [What's new in v2](https://py.sdk.modelcontextprotocol.io/whats-new/),
[Building servers (v1)](https://py.sdk.modelcontextprotocol.io/v1/server/),
[First steps (v2)](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/).

Recomendação: **Python + `mcp` 2.x**, pelo motivo prático de o login (MSAL/loopback) e o Graph já
serem naturais em Python neste workspace, e por o servidor ser pequeno.

### 3.2 Transporte stdio

- O host (OpenCode) **lança o processo** e fala pelos pipes; nada escuta em porta.
- Mensagens JSON-RPC 2.0 **delimitadas por newline**, UTF-8, cada mensagem em uma linha.
- **stdout é só protocolo.** Qualquer `print()` quebra o servidor. Logs vão para **stderr**.
- `mcp.run()` sem argumentos = stdio.
Fonte: [MCP transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports),
[real host / stdio](https://py.sdk.modelcontextprotocol.io/get-started/real-host/).

No Windows, definir `PYTHONUTF8=1` no ambiente do servidor evita que o stdout saia em cp1252.

### 3.3 Configuração local no OpenCode 2.4.2 — forma vigente (recomendada)

Arquivo de **projeto** `opencode.json` (ou `opencode.jsonc`) na raiz do projeto:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "todo": {
        "type": "local",
        "command": [
          "C:\\MarlonScripts\\1-Mini-Projetos\\Agendador por IA - Microsoft To Do\\.venv\\Scripts\\python.exe",
          "C:\\MarlonScripts\\1-Mini-Projetos\\Agendador por IA - Microsoft To Do\\mcp_server.py"
        ],
        "cwd": "C:\\MarlonScripts\\1-Mini-Projetos\\Agendador por IA - Microsoft To Do",
        "environment": {
          "PYTHONUTF8": "1",
          "TODO_HOME": "C:\\Users\\Marlon\\AppData\\Local\\AgendadorToDo"
        },
        "disabled": false,
        "codemode": false,
        "timeout": { "startup": 20000 }
      }
    }
  }
}
```

Campos (schema `https://opencode.ai/config.json`, consultado em 29/11/2026):

| Campo | Obrigatório | Efeito |
|---|---|---|
| `type` | sim | `"local"` |
| `command` | sim | **array**: executável + argumentos |
| `cwd` | não | diretório do processo (default: workspace) |
| `environment` | não | strings somadas ao ambiente herdado; aceita `{env:NOME}` |
| `disabled` | não | `true` não conecta; default `false` |
| `codemode` | não | default `true`; `false` expõe as tools diretamente em vez de via Code Mode |
| `timeout` | não | objeto `{startup, catalog, execution}` em ms |
| `protocol` | não | `auto` (default) \| `legacy` \| `2026-07-28` |
| `pool` | não | compartilha conexão entre diretórios |

Fonte: [OpenCode — MCP servers](https://opencode.ai/docs/mcp-servers/).

Notas de campo:
- **Não existe `enabled` nesta forma.** Para "ligado", omitir `disabled` ou pôr `false`.
- `timeout.startup` maior que 5 s é recomendável: um Python que importa MSAL/Graph pode passar do
  default em máquina fria.
- `codemode: false` é escolha de UX: com 3 tools simples, expor direto reduz camadas e facilita o
  teste. Com `true` (default), o modelo as chama por script, como acontece com o MCP `browse` desta
  sessão.

### 3.4 Forma legada (aceita, mas deprecated) — a que usa `enabled`

Ainda válida no 2.4.2 e usada no exemplo real do workspace (servidor `browser`):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "todo": {
      "type": "local",
      "command": ["...\\python.exe", "...\\mcp_server.py"],
      "environment": { "PYTHONUTF8": "1" },
      "enabled": true
    }
  }
}
```

O schema aceita `enabled` aqui, mas marca o bloco plano como `deprecated`. **Usar apenas se algo da
forma nova falhar**; caso contrário, ficar com `mcp.servers` + `disabled`.

### 3.5 Onde a config deve morar

| Local | Arquivo | Quando usar |
|---|---|---|
| Global | `C:\Users\Marlon\.config\opencode\opencode.jsonc` | conector pessoal, útil em qualquer projeto |
| Projeto | `<projeto>\opencode.json` | ligado ao código/documentação deste projeto |

Precedência: a config de projeto sobrepõe a global; um objeto de servidor com o mesmo nome
**substitui o objeto inteiro** (repetir todos os campos, ou usar nomes diferentes).

**Decisão:** começar no **projeto** durante a fase 2 (fácil de revisar, desligar e versionar junto do
código) e, depois do aceite, **promover para a global** se o Marlon quiser consultar o To Do de
dentro de outros projetos. Motivo: é um conector de dado pessoal, não uma dependência do código —
mas promover cedo demais faz todo sessão pagar o custo de subir o servidor.

### 3.6 Teste por stdio sem o OpenCode (probe JSON-RPC)

Com o servidor em 2026-07-28, o probe é `server/discover` (o `initialize` é da era antiga). Uma
linha JSON, depois fechar o stdin:

```powershell
$req = '{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"probe","version":"0.1.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}'
$req | & "C:\...\.venv\Scripts\python.exe" "C:\...\mcp_server.py"
```

Resposta esperada (campos essenciais):

```json
{"jsonrpc":"2.0","id":1,"result":{"resultType":"complete","supportedVersions":["2026-07-28"],
 "capabilities":{"tools":{}},"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"...","version":"..."}}}}
```

Depois, na mesma sessão (ou em novo pipe), `tools/list`:

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28"}}}
```

Critérios do probe: resposta em **uma linha**, stdout sem texto extra, três tools listadas
(`todo_list_lists`, `todo_list_tasks`, `todo_get_task`), e nada de traceback no stdout.

Se o cliente for antigo e mandar `initialize`, o servidor 2.x responde no modo legacy — é o que o
`protocol: "auto"` do OpenCode negocia. Fontes:
[server/discover](https://modelcontextprotocol.io/specification/2026-07-28/server/discover),
[protocol versions (SDK)](https://py.sdk.modelcontextprotocol.io/protocol-versions/).

---

## 4. Três arquiteturas comparadas

### (A) Pacote Python único: UI web + MCP stdio lendo o token do disco

`app.py` (UI em `127.0.0.1:8765`) e `mcp_server.py` (stdio) compartilham `todo_core.py`
(login, token store, cliente Graph). O token fica num arquivo protegido por DPAPI em
`%LOCALAPPDATA%\AgendadorToDo`.

### (B) UI web + serviço HTTP local dono do token; MCP fino chamando o serviço

Um serviço residente (ex.: `127.0.0.1:8766`) é o único que fala com o Graph e guarda/renova o token.
A UI e o MCP são clientes HTTP desse serviço.

### (C) Servidor MCP open-source existente + UI local só para o login

Usar um servidor pronto (`microsoft-todo-mcp-server`, `@mag-cie/mcp-microsoft-todo`,
`microsoft-todo-mcp`) e uma UI mínima que grava o token no cache dele — ou abdicar da UI e usar o
login por device code do próprio pacote.

| Critério | (A) pacote único | (B) serviço local | (C) OSS + UI |
|---|---|---|---|
| Peças móveis | 1 venv, 2 entrypoints, 1 arquivo de token | serviço residente + UI + MCP + IPC autenticado | pacote npm + cache dele + UI (formato de cache de terceiro) |
| Corrida de refresh token | **existe** (UI e MCP podem renovar juntos); mitigável com lock de arquivo + re-leitura | **não existe** (dono único) | não existe (processo único), mas o cache é do pacote |
| UX "abrir, logar, funcionar" | **boa**: `INICIAR.bat` → navegador → consentir → pronto | pior: exige serviço sempre no ar antes do OpenCode | ruim para o pedido: device code, código na tela, "primeira chamada trava" |
| Segurança do token | DPAPI por usuário; processo do usuário | token só na memória do serviço; porém porta local sem auth é superfície nova | cache JSON em texto claro no home (um deles), escopo `Tasks.ReadWrite` (escrita) |
| Esforço | médio (1 linguagem, ~4 arquivos) | alto (2 deployáveis + auth local) | baixo no início, alto para adaptar ao requisito |
| Risco de manutenção | baixo/médio (código próprio, pequeno) | alto (mais estados, mais falhas) | alto (upstream, supply chain npm, breaking changes) |

Evidências de (C): `jordanburke/microsoft-todo-mcp-server` (121★, TypeScript) exige app no Azure **e
um client secret** — conflita com "public client sem segredo"; `MAG-Cie/mcp-microsoft-todo` (23★,
MIT) promete "zero Azure setup", usa **device code** e cacheia token em
`~/.mcp-microsoft-todo/token-cache.json`; `fabienbutz/microsoft-todo-mcp` (17★, MIT) usa por padrão
o client ID público *Microsoft Graph Command Line Tools* e escopo **`Tasks.ReadWrite`**, com opção
de client ID próprio. Todos fogem do desenho pedido (app próprio + loopback + somente leitura) sem
fork.

---

## 5. Recomendação

**Arquitetura (A)**, com uma regra de escrita única para o token.

Por quê:

1. É a única que entrega o UX pedido ("abrir, logar, funcionar") sem exigir um daemon.
2. Mantém **um só app registration**, **um só escopo** (`Tasks.Read`) e **zero segredo**.
3. O custo real de (A) — a corrida de refresh — é pequeno e resolvível sem serviço: lock de arquivo
   (`msvcrt.locking` ou lock file com `O_EXCL`), renovação apenas quando o access token expirou, e
   **re-leitura do token depois de obter o lock**. Se ainda assim houver disputa, o pior caso é um
   erro de refresh → mensagem "entre de novo", não perda de dado.
4. (B) troca um problema pequeno por um problema operacional grande (serviço precisa estar vivo
   antes do OpenCode, porta local precisa de auth, duas configs).
5. (C) não cumpre o requisito de privacidade/escopo e amarra o projeto a terceiros.

**Fica de fora da v1:** escrita (criar/concluir tarefa), múltiplas contas, sincronização incremental
(`delta`), notificações, empacotamento `.exe`, agendamento/lembretes, Google Agenda.

Tools previstas (todas com `readOnlyHint: true`):

| Tool | Entrada | Saída |
|---|---|---|
| `todo_list_lists` | — | listas com `id`, `displayName`, `wellKnownListName`, `isShared` |
| `todo_list_tasks` | `list_id`, `include_completed=false`, `limit=50` | tarefas com os campos da seção 1.2 + `has_more` |
| `todo_get_task` | `list_id`, `task_id`, `include_checklist=true` | tarefa + `checklistItems` |

---

## 6. Segurança

### 6.1 Onde guardar o refresh token no Windows

| Opção | Como funciona | Veredito |
|---|---|---|
| **DPAPI (user scope)** em arquivo | `CryptProtectData` com escopo do usuário; o blob só é decifrável pelo mesmo usuário na mesma máquina | **escolhida** |
| ACL de arquivo (`icacls`) | nega outros usuários, mas qualquer processo do próprio usuário lê | insuficiente sozinha; usar **junto** |
| Windows Credential Manager (`keyring`) | DPAPI por baixo, API simples | boa, mas o blob tem limite (~2,5 KB) e um cache MSAL pode passar disso |

Desenho: `%LOCALAPPDATA%\AgendadorToDo\token.bin` (blob DPAPI, modo usuário) + `token.lock` +
`icacls` restringindo a pasta ao usuário. Nada de token em variável de ambiente (aparece em lista de
processos) nem em `opencode.json`.
Fonte DPAPI: [CryptProtectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata).

Limite honesto do modelo de ameaça: DPAPI protege contra outro usuário, disco/backup copiado e
sincronização acidental; **não** protege contra malware rodando como o Marlon.

### 6.2 O que nunca vai para o repo

- `refresh_token`, `access_token`, cache MSAL, `token.bin`, `token.lock`.
- Qualquer `.env` com segredo.
- O **client ID** não é segredo (public client) e pode ficar em config; **client secret não existe**
  neste desenho.

`.gitignore` do projeto deve cobrir: `.venv/`, `data/`, `*.bin`, `token*`, `.env`, `__pycache__/`.
O repo pai já ignora parte disso; conferir antes de criar os arquivos.

### 6.3 Como provar que não vazou

1. `git check-ignore -v "Agendador por IA - Microsoft To Do/data/token.bin"` → mostra a regra que
   bloqueia.
2. `git ls-files | Select-String -Pattern "token|\.bin|\.env"` → vazio (ou só docs).
3. `git log --all -S "refresh_token" --oneline` → vazio.
4. `Select-String -Path .\**\*.py,.\**\*.json -Pattern "refresh_token|access_token"` (fora de
   `.venv`) → só a documentação.
5. Depois de um eventual push: GitHub push protection / secret scanning ligados no repo.

### 6.4 Rotação se vazar

1. Revogar o acesso do app na conta: `https://account.microsoft.com` → **Privacidade** → "Apps e
   serviços que podem acessar seus dados" → remover o app. (O caminho exato do menu pode variar;
   conferir na hora.)
2. Apagar `token.bin` local.
3. Fazer login de novo — o novo consentimento emite novo refresh token; o antigo deixa de valer.
4. Se o vazamento envolveu o **client ID** (não é segredo), não é necessário recriar o app; se o
   app registration em si foi comprometido, criar outro e trocar o ID na config.
5. Registrar o incidente na doc do projeto.

---

## 7. Plano de implementação em 2 fases

### Fase 1 — Login + UI (sem MCP)

Entregáveis: `.venv`, `requirements.txt`, `app.py`, `todo_core.py`, `INICIAR.bat`, `.gitignore`,
`DOCS/` atualizado.

Critérios de aceite (verificáveis):

1. `INICIAR.bat` abre `http://127.0.0.1:8765` e mostra "Entrar com Microsoft".
2. Clicar abre o navegador do sistema no login Microsoft; após consentir, a UI mostra o e-mail da
   conta e a lista de listas do To Do com a contagem de tarefas.
3. Fechar e reabrir o app (e reiniciar o PC) mantém a sessão, sem novo login.
4. `token.bin` existe em `%LOCALAPPDATA%\AgendadorToDo`, e um `Select-String` no arquivo **não**
   encontra `refresh_token` (conteúdo cifrado).
5. "Sair" apaga o token e a UI volta ao estado deslogado.
6. Nenhum arquivo com token aparece em `git status`.

### Fase 2 — MCP + wiring

Entregáveis: `mcp_server.py`, 3 tools, config do OpenCode, registro na doc.

Critérios de aceite:

1. Probe `server/discover` responde `supportedVersions: ["2026-07-28"]` e `tools/list` retorna as 3
   tools, sem texto extra no stdout.
2. `opencode mcp list` mostra `todo` conectado (ou status equivalente na UI).
3. No OpenCode, o pedido "liste minhas listas do Microsoft To Do" retorna as listas reais; "mostre
   as tarefas abertas da lista X" retorna títulos, status e prazos coerentes com o app do To Do.
4. Com `token.bin` removido, a tool falha com mensagem clara ("abra INICIAR.bat e faça login"), sem
   traceback cru.
5. Desligar o servidor na config (`disabled: true`) faz o OpenCode subir normalmente sem ele.

---

## 8. Riscos e unknowns

### Riscos

| # | Risco | Impacto | Mitigação |
|---|---|---|---|
| 1 | Divergência `enabled` × `disabled` (brief × 2.4.2) | config inválida se copiada ao pé da letra | seção 3.3/3.4; usar `mcp.servers` + `disabled` |
| 2 | Corrida de refresh (A) | login perdido esporádico | lock + re-leitura; renovar só se expirado |
| 3 | `print()` acidental no servidor | MCP morre silenciosamente | logs só em stderr; probe no aceite |
| 4 | Refresh token expirado/revogado | leitura para de funcionar | erro acionável + fluxo de re-login |
| 5 | N+1 de `checklistItems` | lentidão em listas grandes | checklist só no detalhe; cache curto |
| 6 | Porta 8765 ocupada | login não completa | checar porta no `INICIAR.bat`, como no padrão Terabox |
| 7 | `$top`/`$filter` com suporte parcial em `/tasks` | filtro no servidor não confiável | filtrar no cliente na v1 |
| 8 | App "não verificado" na tela de consentimento | susto no primeiro login | esperado para app pessoal; documentar |
| 9 | `codemode` default `true` muda a forma de chamada | confusão no teste | `codemode: false` na v1 |
| 10 | Supply chain (se optar por C) | execução de código de terceiro com escopo de escrita | não usar C |

### O que **não** consegui confirmar

1. Se uma conta pessoal **sem assinatura Azure** consegue criar app registration hoje. A doc de
   quickstart lista "Azure account with an active subscription" como pré-requisito, mas também diz
   que o **Default Directory** serve. Provável que funcione; **não testado** (seria ação autenticada).
2. Tamanho default/máximo de página de `GET /me/todo/lists/{id}/tasks`.
3. Se `$filter`/`$orderby` funcionam em `/tasks` (a doc diz "some OData query parameters").
4. Se `$expand=checklistItems` funciona em `get task` (não documentado).
5. Lifetime real do refresh token para MSA pura (a doc diz "não especificado").
6. Limite de throttling específico de To Do (não publicado).
7. Comportamento em runtime do `mcp.servers` + `disabled` no 2.4.2: confirmei schema e doc, **não**
   executei um servidor local para ver o status.
8. Rótulo exato em português do portal para a plataforma "Mobile and desktop applications".

---

## 9. Passos manuais do Marlon (numerados, com tempo)

1. **Criar o app no Entra** — seguir a seção 2.4, itens 1 a 12. **~10 min**.
2. **Copiar o Application (client) ID** e me enviar (ou colar em `DOCS/` como anotação, sem segredo).
   **~1 min**.
3. **Aprovar a criação do `.venv` e a instalação de dependências** na fase 1 (`msal`, `requests` ou
   `httpx`, `flask`/`fastapi`, `mcp`, `pywin32`). **~2 min** (a execução é minha).
4. **Fazer o primeiro login** quando a UI abrir: entrar na conta pessoal, ler a tela de consentimento
   (vai pedir "Ler suas tarefas e listas de tarefas") e aceitar. **~3 min**.
5. **Conferir a UI**: listas aparecem? contagem bate com o app do To Do? **~2 min**.
6. **Aprovar a config do OpenCode** (bloco da seção 3.3 no `opencode.json` do projeto) e reiniciar o
   OpenCode. **~2 min**.
7. **Teste de aceite no OpenCode**: pedir a lista de listas e as tarefas de uma lista; comparar com o
   app. **~5 min**.

Total: **~25 min**, dos quais ~10 são só o Entra.

---

## Fontes

1. https://learn.microsoft.com/en-us/graph/todo-concept-overview
2. https://learn.microsoft.com/en-us/graph/api/todotasklist-list-tasks?view=graph-rest-1.0
3. https://learn.microsoft.com/en-us/graph/api/todo-list-lists?view=graph-rest-1.0
4. https://learn.microsoft.com/en-us/graph/api/resources/todotask?view=graph-rest-1.0
5. https://learn.microsoft.com/en-us/graph/api/todotask-get?view=graph-rest-1.0
6. https://learn.microsoft.com/en-us/graph/api/todotask-list-checklistitems?view=graph-rest-1.0
7. https://learn.microsoft.com/en-us/graph/paging
8. https://learn.microsoft.com/en-us/graph/throttling
9. https://learn.microsoft.com/en-us/graph/permissions-reference
10. https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow
11. https://learn.microsoft.com/en-us/entra/identity-platform/scenario-desktop-app-configuration
12. https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-register-app
13. https://learn.microsoft.com/en-us/entra/identity-platform/reply-url
14. https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols
15. https://learn.microsoft.com/en-us/entra/identity-platform/configurable-token-lifetimes
16. https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata
17. https://opencode.ai/docs/mcp-servers/
18. https://opencode.ai/docs/config
19. https://opencode.ai/config.json
20. https://modelcontextprotocol.io/specification/versioning
21. https://modelcontextprotocol.io/specification/2026-07-28/server/discover
22. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports
23. https://py.sdk.modelcontextprotocol.io/v1/server/
24. https://py.sdk.modelcontextprotocol.io/whats-new/
25. https://py.sdk.modelcontextprotocol.io/get-started/real-host/
26. https://pypi.org/project/mcp/
27. https://www.npmjs.com/package/@modelcontextprotocol/sdk
28. https://github.com/jordanburke/microsoft-todo-mcp-server
29. https://github.com/MAG-Cie/mcp-microsoft-todo
30. https://github.com/fabienbutz/microsoft-todo-mcp
