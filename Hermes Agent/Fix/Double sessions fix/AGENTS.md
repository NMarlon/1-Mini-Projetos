# AGENTS.md — P-14 · Hermes Agent · Fix · Double sessions fix

- Somente esta pasta pertence a este projeto; não altere outros projetos do repo.
- Código/scripts deste projeto são escritos pelo OpenCode; o registro de estado no `GESTOR.md` é feito só pelo gestor.
- Nunca escreva em `C:\Users\Marlon\AppData\Local\hermes` (config, DB, logs) — somente leitura.
- Nunca instale dependências: scripts em Python 3.11 usam apenas a stdlib.
- Commits: `git -c user.name="OPENCODE-P14" -c user.email="p14@2gestor.local" commit --only -m "..." -- <caminhos>` (sem `git add -A`, sem `commit -a`, sem `--amend`).
- Não faça `push`.
- Não altere nem pare processos do Hermes (`gateway`, `serve`, `Hermes Agent.exe`).
