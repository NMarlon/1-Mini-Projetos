# 02 — Opções técnicas (pesquisa de 2026-11-28)

O problema é desenhar um **mapa de percepção** estático, determinístico, com controle
fino de texto dentro de bolha e exportação em imagem para colar no `.docx` da disciplina.

| Opção | O que é | Prós | Contras |
|---|---|---|---|
| **matplotlib** (escolhida) | biblioteca de plotagem científica em Python | offline; determinística; controle exato de eixos, setas, bolhas e texto; exporta PNG e SVG; instalação simples (`pip install matplotlib`) | não tem função pronta de "mapa de percepção" — o desenho é montado à mão (poucas dezenas de linhas) |
| Pillow (PIL) | desenho raster de baixo nível | já instalado no Python global (13.0.0); zero dependência nova | texto/centralização e antialiasing exigem mais código; SVG não sai |
| Plotly + Kaleido | gráficos declarativos, export estático | visual pronto; HTML interativo opcional | Kaleido 1.x exige Chrome/Chromium instalado; peso grande para uma imagem estática |
| `quadrant-gen` (PyPI) | lib pronta de gráfico de quadrantes (CSV → base64 PNG) | rápida para protótipo | pensada para web/base64, rótulos e estilo pouco controláveis; dependência de terceiro pequena |
| SVG à mão | escrever o SVG direto, converter para PNG | vetor puro, sem dependência | converter SVG→PNG exige rasterizador extra; iteração mais lenta |

**Decisão:** matplotlib, dentro de `.venv` do projeto, gerando **PNG 2400×1800 + SVG**.
Motivo: nenhum navegador envolvido, resultado idêntico a cada execução, e o SVG serve
para impressão/entrega acadêmica se o PNG não bastar. Pillow fica como plano B se a
instalação do matplotlib falhar; nesse caso o brief é refeito, não improvisado.

**Fontes consultadas:** documentação do matplotlib (bubble chart / `scatter` e `s`),
documentação do Plotly para export estático (`write_image` + Kaleido), página do
`quadrant-gen` no PyPI e o guia de mapa de percepção (eixos sem números e sem escala —
percepção não tem unidade).

**Observação de ambiente:** o Python global desta máquina (3.11.9) **não** tem
matplotlib; Pillow sim. Por isso o projeto cria `.venv` próprio e fixa a versão em
`requirements.txt`.
