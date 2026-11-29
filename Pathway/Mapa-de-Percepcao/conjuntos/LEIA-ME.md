# Conjuntos de mapas

Cada pasta é um conjunto fechado: `entrada.json` + `saida/` (PNG e SVG).

| Pasta | O que é | Situação |
|---|---|---|
| `2026-11-28-filefuse-cores-mitai/` | 5 mapas de três produtos próprios | arquivado — a S03 devolveu: o mapa pedia a marca Tech Finder + 2 concorrentes |
| `2026-11-29-techfinder-claude-repomix/` | 1 mapa: Tech Finder × Claude × Repomix em utilidade gratuita × funções pagas | gerado; falta a parte C da S03 |

Para criar um conjunto novo: copie um `entrada.json` para
`conjuntos/<data>-<nome>/entrada.json`, edite os mapas e rode:

```
.\.venv\Scripts\python.exe src\mapa_percepcao.py --entrada conjuntos\<data>-<nome>\entrada.json --saida conjuntos\<data>-<nome>\saida
```
