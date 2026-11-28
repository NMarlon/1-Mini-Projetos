# Mapa de Percepção — Pathway / MKT 120

Gerador determinístico de mapas de percepção (quadrantes) a partir de um único
arquivo de dados. Saída: **PNG 2400×1600 + SVG** por mapa, no estilo do gabarito
`briefs/refs/referencia-quadrantes.png`.

## Como usar

1. Edite `dados/entrada.json` (é a única fonte dos pontos — o script não sorteia nada).
2. Rode, na pasta do projeto:

   ```
   .\.venv\Scripts\python.exe src\mapa_percepcao.py
   ```

3. Os arquivos saem em `saida/`, um par por mapa: `NN-id.png` e `NN-id.svg`.
   Opcional: `--entrada <arquivo.json>` e `--saida <pasta>`.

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

## Mapas de 2026-11-28 (dados do Marlon, notas cruas)

| # | Par | FileFuse | Cores com Dicas | MitAi |
|---|---|---|---|---|
| 1 | Qualidade × Preço | 8,10 | 6,8 | 7,5 |
| 2 | Funcionalidade × Preço | 10,10 | 4,6 | 9,5 |
| 3 | Preço × Segurança e Confiabilidade | 10,8 | 10,9 | 9,5 |
| 4 | Utilidade Gratuita × Funções Pagas | 10,10 | 9,3 | 7,9 |
| 5 | Visual × Desempenho | 9,8 | 6,7 | 8,7 |

O par "preço vs. desempenho" não foi desenhado: o Marlon não passou notas.

## Reinstalar do zero

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Requisito fixado: `matplotlib==3.11.2` (mesma versão ⇒ PNG e SVG idênticos byte a byte).

## Estado (2026-11-28)

T-PTH-001 a T-PTH-006 concluídas e medidas: 5 PNG 2400×1600 + 5 SVG,
determinísticos, 20/20 pontas de seta fora das bolhas, posições conferidas pixel a
pixel. Parecer visual final: **pronto para entregar** (8,0–9,0). Aguardando o
Marlon validar e, se quiser, passar as notas do par "preço vs. desempenho".
