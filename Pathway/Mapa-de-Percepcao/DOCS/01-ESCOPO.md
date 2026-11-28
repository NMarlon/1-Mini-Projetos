# 01 — Escopo

**Origem:** pedido do Marlon em 2026-11-28, dentro do Pathway. Referência: MKT 120,
S03, parte B (`Pathway\MKT 120\S03 SWOT\MARLON - MKT 120 (Fall 2025) - Marketing
Plan - Tech Finder.docx`). A disciplina pede **um mapa de percepção** com dois eixos
de benefícios, contendo a própria marca e **pelo menos dois concorrentes**.

**O que este projeto entrega:** um gerador determinístico que lê `dados/entrada.json`
e desenha, para cada par de atributos, um mapa no estilo do gabarito
(`briefs/refs/referencia-quadrantes.png`): fundo branco, dois eixos pretos com setas
nas quatro pontas, rótulos nos polos, bolhas pastéis com o nome dentro e título
embaixo. Saída em **PNG 2400×1600** e SVG.

**Os cinco mapas com dados reais (28/11):**

| # | Mapa | Horizontal (0 → 10) | Vertical (0 → 10) | Notas (x, y) |
|---|---|---|---|---|
| 1 | Qualidade vs. Preço | Qualidade Baixa / Alta | Preço Baixo / Alto (invertido) | FileFuse 8,10 · Cores com Dicas 6,8 · MitAi 7,5 |
| 2 | Funcionalidade vs. Preço | Funcionalidade Baixa / Alta | Preço Baixo / Alto (invertido) | FileFuse 10,10 · Cores com Dicas 4,6 · MitAi 9,5 |
| 3 | Preço vs. Segurança e Confiabilidade | Preço Baixo / Alto (invertido) | Segurança Baixa / Alta | FileFuse 10,8 · Cores com Dicas 10,9 · MitAi 9,5 |
| 4 | Utilidade Gratuita vs. Funções Pagas | Utilidade Gratuita Baixa / Alta | Poucas / Muitas Funções Pagas | FileFuse 10,10 · Cores com Dicas 9,3 · MitAi 7,9 |
| 5 | Visual vs. Desempenho | Visual Fraco / Forte | Desempenho Baixo / Alto | FileFuse 9,8 · Cores com Dicas 6,7 · MitAi 8,7 |

O sexto exemplo da disciplina, **"preço vs. desempenho", não tem notas** — não foi
desenhado e não será inventado. Se o Marlon passar as notas, basta acrescentar um
mapa em `dados/entrada.json` e rodar o gerador.

**Formato do dado:** `x` e `y` de **0 a 10**, com o cruzamento em (5, 5). O primeiro
número é o eixo horizontal e o segundo o vertical. Cada eixo declara os rótulos dos
polos. O campo `"inverter": true` marca o eixo em que **nota alta vale o polo
negativo** — hoje só o preço, porque a nota do Marlon é "qualidade do preço"
(10 = gratuito/mais acessível) e o mapa mantém o sentido do gabarito
("Preço Alto" no topo / à direita).

**Fora de escopo:** gerar imagem "artística" por IA; interatividade web; usar marca
real sem o Marlon mandar; publicar em qualquer lugar.
