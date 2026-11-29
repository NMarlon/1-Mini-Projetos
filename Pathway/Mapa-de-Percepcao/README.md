# Mapa de Percepção — Pathway / MKT 120

Gerador determinístico de mapas de percepção (quadrantes) a partir de um único
arquivo de dados. Saída: **PNG 2400×1600 + SVG** por mapa, no estilo do gabarito
`briefs/refs/referencia-quadrantes.png`.

## Como usar

1. Cada conjunto vive em `conjuntos/<data>-<nome>/`, com `entrada.json` e `saida/`.
   Edite o `entrada.json` do conjunto (é a única fonte dos pontos — o script não sorteia).
2. Rode, na pasta do projeto:

   ```
   .\.venv\Scripts\python.exe src\mapa_percepcao.py --entrada conjuntos\<pasta>\entrada.json --saida conjuntos\<pasta>\saida
   ```

3. Os arquivos saem em `conjuntos/<pasta>/saida/`, um par por mapa: `NN-id.png` e `NN-id.svg`.

## Formato dos dados

- `x` e `y` vão de **0 a 10**, com o cruzamento em **(5, 5)**. 10 = polo positivo
  do eixo, 0 = polo negativo.
- Cada mapa declara os rótulos (`horizontal.negativo/positivo`,
  `vertical.negativo/positivo`).
- `"inverter": true` em um eixo = **nota alta vale o polo negativo**. Hoje é usado
  só no preço: nota 10 = preço mais acessível (FileFuse é gratuito e tirou 10),
  e o mapa continua com "Preço Baixo" embaixo e "Preço Alto" em cima, como no
  gabarito. O JSON guarda a nota crua; só o desenho converte.
- Ponto: `nome` (dentro da bolha, quebrado em até 2 linhas), `x`, `y`, e
  opcionalmente `cor` (`#RRGGBB`) e `tamanho` (multiplicador do diâmetro).

## Regras de desenho que já estão no código

- Bolha padrão: **2,0 unidades** de diâmetro (20% do eixo).
- Todas as bolhas são desenhadas antes de todos os nomes (bolha não cobre nome).
- Se dois pontos ficam a menos de 2,6 unidades, o nome desliza até 0,45 unidade
  no sentido oposto ao vizinho mais próximo, sem sair da própria bolha.
- Eixo horizontal vai de **-0,8 a 10,8** (a ponta fica além de qualquer bolha);
  o traço dos dois eixos é desenhado só fora dos discos — some atrás da bolha, sem
  vão branco, e reaparece na borda.

## Conjuntos

| Pasta | O que é | Situação |
|---|---|---|
| `conjuntos/2026-11-28-filefuse-cores-mitai/` | 5 mapas de três produtos próprios | arquivado — a S03 devolveu: o mapa pedia a marca Tech Finder + 2 concorrentes |
| `conjuntos/2026-11-29-techfinder-claude-repomix/` | 1 mapa: Tech Finder × Claude × Repomix em utilidade gratuita × funções pagas | gerado; falta a parte C da S03 |

## Reinstalar do zero

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Requisito fixado: `matplotlib==3.11.2` (mesma versão ⇒ PNG e SVG idênticos byte a byte).

## Estado (2026-11-29)

T-PTH-001 a T-PTH-006 concluídas e medidas; o conjunto 2026-11-28 foi arquivado em
`conjuntos/`. T-PTH-008: mapa da S03 gerado com Tech Finder, Claude e Repomix
(`ae83006`); falta a parte C (3 razões + SWOT) e a reentrega no Canvas.
