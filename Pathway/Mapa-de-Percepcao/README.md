# Mapa de Percepção — Pathway / MKT 120

Gerador determinístico de mapas de percepção (quadrantes) a partir de um único
arquivo de dados. Saída: **PNG 2400×1800 + SVG** por mapa, no estilo do gabarito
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

- `x` e `y` vão de **-10 a +10**, com 0 no centro. Primeiro número = `x` (horizontal),
  segundo = `y` (vertical).
- Cada mapa declara os rótulos dos polos (`horizontal.negativo/positivo`,
  `vertical.negativo/positivo`); o código não decide semântica.
- Cada ponto: `nome` (aparece dentro da bolha, quebrado em até 2 linhas),
  `x`, `y`, e opcionalmente `cor` (`#RRGGBB`) e `tamanho` (multiplicador do diâmetro).

## O que é teste e o que é real

- **Mapa 1** (`01-preco-qualidade`) usa exatamente os números de exemplo do Marlon:
  Empresa A (7, 7), Empresa C (-3, 3), Empresa B (-8, -8).
- **Mapas 2–6** usam pontos aleatórios fixos (seed única na criação) só para provar o
  desenho dos seis pares. Serão substituídos pelos nomes e notas reais.

## Reinstalar do zero

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Requisito fixado: `matplotlib==3.11.2` (mesma versão ⇒ PNG byte a byte idêntico).

## Estado (2026-11-28)

T-PTH-001 entregue e medida: 6 PNG 2400×1800 + 6 SVG, md5 dos PNG estável entre
execuções, posições das bolhas conferidas contra o JSON. Aguardando do Marlon os
nomes reais (Tech Finder + concorrentes) e as notas de cada ponto.
