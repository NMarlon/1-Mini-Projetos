# Brief — T-PTH-005 · Setas visíveis, bolhas delineadas e título com folga

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Depende de:** T-PTH-004 (commit `db82147`). **Última correção antes da entrega.**

## 1. CONTEXTO JÁ VERIFICADO (não re-investigue)

Parecer visual independente sobre os 5 PNG finais (2400×1600) achou, com medição de
pixel:
1. **02 — seta direita ausente:** MitAi em (1640,800) cobre x 1530–1750; a ponta do
   eixo está em 1750 e o pixel (1748,800) é lilás. Nenhum preto em x 1700–1750.
2. **03 — seta esquerda ausente:** MitAi em (760,800) cobre x 650–870; ponta em 650.
3. **03 — bolhas "coladas":** FileFuse (650,470) e Cores (650,360), centros a 110 px,
   raio 110 → sobreposição de 50%, sem contorno: a bolha de baixo parece cortada.
4. **05 — FileFuse × MitAi** a 155,6 px (22% de área coberta), mesmo problema.
5. **01/02 — título a 10 px da bolha** (0,6% da altura) — lê-se como encostado.
6. **Setas com 44 px (4% do eixo)** contra ~7% no gabarito; rótulos de polo a ~9 px
   da ponta.
7. **Efeito colateral do zorder:** as bolhas em `zorder=3` cobrem os eixos em
   `zorder=2`; o comentário do código diz "bolhas abaixo dos eixos" e o código faz o
   contrário.

Nada disso é dados: os pontos, nomes, cores, ids e textos estão certos. Mexa **só**
no desenho.

## 2. MUDANÇAS EXATAS

1. **Eixos acima das bolhas:** bolhas em `zorder` abaixo dos eixos; os dois eixos
   (com as 4 setas) sempre visíveis. Nomes acima de tudo.
2. **Halo branco nos nomes:** `path_effects.withStroke` (branco, ~3 pt) no texto
   dentro da bolha, para o traço do eixo (que passa pelo MitAi em y=5) não cortar a
   leitura.
3. **Contorno branco fino nas bolhas** (~2 pt, `edgecolor` branco): onde duas bolhas
   se sobrepõem (03 e 05) o contorno separa os círculos — deixa de parecer "bolha
   cortada". Nos mapas sem sobreposição o contorno é invisível no fundo branco.
4. **Ponta de seta maior:** comprimento da ponta **65–75 px** (≈ 6,5% do eixo de
   1040 px), mantendo a haste fina. Ajuste `mutation_scale`/`arrowstyle` até medir.
5. **Título com folga:** área de dados **5,2 in (1040 px)**; `FOLGA_TITULO_IN`
   calibrada para **folga bolha × título ≥ 50 px** e **margem inferior do título
   ≥ 60 px**. Topo do quadrado com margem ≥ 150 px.
6. Diâmetro das bolhas continua **2,0 unidades** (20% do eixo, como o gabarito).
   Escala 0–10, cruz em (5,5), canvas 2400×1600, tudo o mais igual.

## 3. CRITÉRIO DE ACEITE (prove com comando e saída)

1. Geração: exit 0, 10 caminhos; 5 PNG 2400×1600 + 5 SVG.
2. Duas execuções → md5 idêntico nos 10 arquivos.
3. **As 4 pontas de cada mapa com tinta preta visível:** para cada mapa e cada ponta
   do eixo, contar pixels escuros (`r,g,b < 80`) numa caixa de 12×12 px centrada na
   ponta; exigir **> 0** nas 16 pontas (4 por mapa × 5 mapas). Cole a tabela.
4. **Folga bolha × título ≥ 50 px** em todos; margem inferior do título ≥ 60 px.
5. **Nomes:** caixas sem interseção, dentro da bolha, nenhuma bolha cobrindo rótulo
   de polo (repita a tabela da T-PTH-004).
6. Bbox de conteúdo ≥ 60 px nas 4 bordas; posições efetivas dos pontos inalteradas.
7. Commit assinado, caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "fix(pathway-mapa): eixos acima das bolhas, contorno e halo; título com folga" -- <caminhos>`

## 4. RELATÓRIO

`briefs/2026-11-28-pth-t005-relatorio.md` com os campos de sempre e as tabelas dos
itens 3–5.

## 5. RESTRIÇÕES

- Só `src/mapa_percepcao.py`, `saida/` e o relatório. **Não** altere
  `dados/entrada.json`, `DOCS/`, `README.md`, `AGENTS.md`, outros projetos.
- Sem `push`, sem instalação. Se algo contradisser o brief, pare e reporte.
