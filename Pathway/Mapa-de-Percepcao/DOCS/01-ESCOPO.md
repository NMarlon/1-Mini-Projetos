# 01 — Escopo

**Origem:** pedido do Marlon em 2026-11-28, dentro do Pathway. O material de referência
é o plano de marketing de MKT 120, S03, parte B (arquivo
`Pathway\MKT 120\S03 SWOT\MARLON - MKT 120 (Fall 2025) - Marketing Plan - Tech Finder.docx`):
a disciplina pede **um mapa de percepção** com dois eixos que representam dois
benefícios-chave, contendo a própria marca e **pelo menos dois concorrentes**.

**O que este projeto entrega:** um gerador determinístico que lê `dados/entrada.json`
e desenha, para cada par de atributos, um mapa no estilo do gabarito
(`briefs/refs/referencia-quadrantes.png`): fundo branco, dois eixos pretos com setas
nas quatro pontas, rótulos nos polos, bolhas coloridas com o nome dentro e título
embaixo. Saída em PNG 2400×1800 e SVG.

**Os seis pares pedidos pelo Marlon:**

| # | Mapa | Horizontal (baixo → alto) | Vertical (baixo → alto) |
|---|---|---|---|
| 1 | Preço vs. Qualidade | Qualidade | Preço |
| 2 | Funcionalidade vs. Preço | Funcionalidade | Preço |
| 3 | Preço vs. Desempenho | Preço | Desempenho |
| 4 | Preço vs. Segurança e Confiabilidade | Preço | Segurança |
| 5 | Utilidade Gratuita vs. Funções Pagas | Utilidade Gratuita | Funções Pagas |
| 6 | Visual vs. Desempenho | Visual | Desempenho |

**Formato do dado:** cada ponto tem `nome`, `x` e `y`, ambos em **-10..10** com 0 no
centro. Primeiro número = horizontal, segundo = vertical. O mapa declara os rótulos
dos polos; o código não decide semântica.

**Fase atual:** teste com dados de exemplo — mapa 1 com os números que o Marlon deu
(Empresa A 7,7 · Empresa C -3,3 · Empresa B -8,-8), mapas 2–6 com pontos aleatórios
determinísticos. Depois ele entrega os nomes reais (Tech Finder e concorrentes) e as
coordenadas de cada ponto; o teste é substituído pelo dado real, sem mexer no código.

**Fora de escopo:** gerar imagem "artística" por IA; interatividade web; usar marca real
sem o Marlon mandar; publicar em qualquer lugar.
