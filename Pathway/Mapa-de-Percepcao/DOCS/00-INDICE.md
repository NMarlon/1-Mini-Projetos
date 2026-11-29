# 00 — Índice

Projeto: `Pathway\Mapa-de-Percepcao` — gerador de mapas de percepção (MKT 120, S03 B).

| Arquivo | O que é |
|---|---|
| `DOCS/01-ESCOPO.md` | o que o projeto entrega e o formato dos dados |
| `DOCS/02-OPCOES-TECNICAS.md` | opções pesquisadas e a decisão (matplotlib) |
| `DOCS/03-TAREFAS.md` | fila `T-PTH-*` com estado e evidência |
| `briefs/` | briefs emitidos ao OpenCode e relatórios |
| `briefs/refs/referencia-quadrantes.png` | gabarito visual enviado pelo Marlon |
| `conjuntos/<pasta>/entrada.json` | **fonte única** dos pontos |
| `conjuntos/<pasta>/saida/` | PNG 2400×1600 + SVG, um par por mapa |
| `src/mapa_percepcao.py` | gerador (escrito pelo OpenCode) |

Regra de ouro: o número que está no mapa veio do JSON. Nada é inventado no código.
