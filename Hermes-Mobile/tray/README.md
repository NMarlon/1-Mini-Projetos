# Tray do Hermes Mobile (P-01)

Pasta autossuficiente: nao depende de Python, venv, hub ou de outro projeto.
O runtime e PowerShell 5.1 + WinForms (`NotifyIcon`); os `.ico` ja estao
commitados e nao sao gerados em tempo de execucao.

## Projeto sozinho (standalone)

Duplo clique em `Iniciar-Tray.vbs`.

- Abre um icone do projeto na bandeja, sem console.
- Mostra o estado, abre `http://127.0.0.1/`, reinicia/para o servico,
  liga/desliga o autostart e abre a pasta de logs.
- `hermes.exe` e resolvido por `Get-Command hermes` e, se faltar, pelo pacote
  `NousResearchInc.HermesAgent_*` em `C:\Program Files\WindowsApps`.
- Se o servico estiver fora do ar e o autostart estiver ligado, o watchdog
  reinicia com backoff de 5 s / 15 s / 60 s / 5 min.
- Se o hub (`Local\TrayProjectsHub`) estiver ativo, o standalone encerra para
  nao duplicar icone.

## Situacao no dia da instalacao (02/12/2026)

O `hermes serve` da porta 80 ja estava no ar (PID 16144), iniciado pelo app
Hermes. O tray **nao mata** esse processo: o menu mostra
`no ar (externo)` e esconde `Parar servico`. Depois do proximo logon, com as
tarefas antigas desabilitadas, o tray inicia e assume o processo. O
gerenciamento (parar/reiniciar) pelo tray fica **pendente de reboot** e nao foi
testado matando o servidor do celular.

As tarefas `Hermes Mobile - Servidor` e `Hermes Mobile - Watchdog` foram
desabilitadas (nao apagadas); os XML estao em
`%LOCALAPPDATA%\TrayProjects\backup`.

## Hub (varios projetos)

Rode uma vez, em cada projeto:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Instalar-Tray.ps1
```

O instalador grava o nucleo em `%LOCALAPPDATA%\TrayProjects\app`, registra este
manifesto em `%LOCALAPPDATA%\TrayProjects\registry.json`, cria
`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\TrayProjects.vbs`
e sobe o hub oculto. Com um projeto, o hub usa o icone/menu do projeto; com
dois ou mais, um icone de hub lista os projetos e cada um abre o submenu.

Para sair:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Remover-Tray.ps1
```

O `tray\` do projeto nao e apagado; o servico nao e alterado. Se o registro
ficar vazio, o VBS do Startup e removido e o hub e encerrado.

## Dados e logs

Tudo em `%LOCALAPPDATA%\TrayProjects`:

| Arquivo | Conteudo |
|---|---|
| `registry.json` | projetos registrados no hub |
| `state.json` | autostart e ultima execucao da agenda |
| `pids.json` | processos iniciados pelo tray (dono do "Parar") |
| `logs\hermes-mobile.log` | transicoes do tray/watchdog |
| `logs\hub.log` | eventos do hub |

O menu `Abrir pasta de logs` leva direto para `logs`.

## Contrato do `manifest.json`

- `id`, `nome`: identidade no hub (dedupe por `id`).
- `icone` / `icone_off`: caminhos relativos ao manifesto.
- `abrir`: URL do menu; use `"auto"` para usar a URL extraida do health.
- `health.tipo`: `http` (URL fixa) ou `command` (roda argv e extrai a URL por
  `regex`; o primeiro grupo deve ser a porta).
- `servico.iniciar`: lista argv (sem shell).
- `servico.cwd`: diretorio de trabalho; `{project}` = pasta do projeto.
- `servico.processo_match`: regex da linha de comando que confirma que o PID da
  porta e o servico deste projeto (usado para "Parar"/"Reiniciar").
- `servico.timeout_s`: carencia antes de uma nova tentativa do watchdog.
- `agenda.a_cada_min` / `agenda.comando` / `agenda.log`: tarefa periodica
  executada pelo tray (substitui a tarefa agendada repetitiva).

Tokens aceitos em qualquer string: `{project}`, `{python}`, `{pythonw}`,
`{powershell}`, `{hermes-exe}`, `{opencode-cli}` e `%VARS%` do ambiente.

## Icones

`icons/app.ico` e `icons/app-off.ico` foram gerados uma vez com Pillow por
`tools/gerar_icones.py`, que nao e chamado pelo tray. `icons/hub.ico` e igual em
todos os projetos.

## Rollback

1. `schtasks /change /tn "Hermes Mobile - Servidor" /enable`
2. `schtasks /change /tn "Hermes Mobile - Watchdog" /enable`
3. `powershell -File .\Remover-Tray.ps1`
4. Encerrar o hub pelo menu ou `taskkill` no PID do `powershell.exe` do hub.
5. Nenhum servico do projeto foi alterado; a pasta `tray\` pode ficar.
