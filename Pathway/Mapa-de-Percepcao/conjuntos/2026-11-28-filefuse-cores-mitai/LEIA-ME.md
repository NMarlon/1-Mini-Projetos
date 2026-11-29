# Conjunto 2026-11-28 — FileFuse, Cores com Dicas, MitAi

Primeiro conjunto do gerador: 5 mapas com três produtos do próprio Marlon.
Guardado como histórico.

**Por que está arquivado:** a instrutora devolveu a atividade da S03. O mapa
precisava da **marca escolhida na semana 1 (Tech Finder)** e de **pelo menos dois
concorrentes reais**; este conjunto mostra três produtos (FileFuse, Cores com
Dicas, MitAi). O conjunto corrigido será o próximo.

- `entrada.json` — notas cruas de 0 a 10 e definição dos eixos.
- `saida/` — 5 PNG 2400×1600 + 5 SVG.

## Notas originais

| # | Par | FileFuse | Cores com Dicas | MitAi |
|---|---|---|---|---|
| 1 | Qualidade × Preço | 8,10 | 6,8 | 7,5 |
| 2 | Funcionalidade × Preço | 10,10 | 4,6 | 9,5 |
| 3 | Preço × Segurança e Confiabilidade | 10,8 | 10,9 | 9,5 |
| 4 | Utilidade Gratuita × Funções Pagas | 10,10 | 9,3 | 7,9 |
| 5 | Visual × Desempenho | 9,8 | 6,7 | 8,7 |

## Regerar

```
.\.venv\Scripts\python.exe src\mapa_percepcao.py --entrada conjuntos\2026-11-28-filefuse-cores-mitai\entrada.json --saida conjuntos\2026-11-28-filefuse-cores-mitai\saida
```
