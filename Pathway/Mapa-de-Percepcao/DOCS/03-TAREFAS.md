# 03 — Tarefas (T-PTH)

Legenda: 🟢 feito e medido · 🟡 em andamento · 🔴 bloqueado · ⚪ não iniciado

## T-PTH-001 · Gerador de mapas + teste com 6 pares 🟢

- Brief `briefs/2026-11-28-pth-t001-mapa-percepcao-teste.md`; commit `7f14c83`.
- Teste com 6 pares e dados de exemplo (5 aleatórios + o exemplo do Marlon).
- Medido: 6 PNG 2400×1800 + 6 SVG; md5 estável; centroides exatos; nada cortado.
- Substituído pelos dados reais na T-PTH-003.

## T-PTH-002 · Proporção 3:2, título e margens fiéis ao gabarito 🟢

- Brief `briefs/2026-11-28-pth-t002-proporcao-gabarito.md`; commit `da61865`.
- Canvas 2400×1600 (3:2), quadrado de dados 6,0 in, título 20 pt, margens laterais
  maiores. SVG passou a ser reprodutível (`Date: None`).
- Parecer visual independente: mapa 1 nota 9/10; apontou título proporcionalmente
  menor e rótulo longo a 52 px da borda no mapa 05 → endereçado.

## T-PTH-003 · Dados reais e escala 0–10 🟢

- Brief `briefs/2026-11-28-pth-t003-dados-reais.md`; commit `24ec16c`.
- 5 mapas com as notas do Marlon; 6º par ("preço vs. desempenho") sem notas, não
  desenhado. Escala 0–10 com cruz em (5,5); `"inverter": true` nos eixos de preço
  (nota 10 = mais acessível), mantendo "Preço Alto" no topo como no gabarito.
- Medido: 5 PNG 2400×1600 + 5 SVG; posições efetivas conferidas; determinístico.
- Defeito encontrado pelo próprio relatório: bolha em `y=0` invadia ~42 px do
  título nos mapas 01 e 02 → virou T-PTH-004.

## T-PTH-004 · Colisão bolha × título 🟢

- Brief `briefs/2026-11-28-pth-t004-corrige-titulo.md`; commit `db82147`.
- Área de dados 6,0 → **5,5 in**; `FOLGA_TITULO_IN` 0,39 → **0,60 in** (o executor
  mostrou que a conta do brief não fechava e aplicou a menor correção que cumpre o
  aceite — desvio registrado no relatório dele).
- **Medição do gestor (28/11 14:20, na fonte):**
  - `git log`: `db82147`, assinatura `EXECUTOR-PTH`.
  - execução independente `.venv/Scripts/python.exe src/mapa_percepcao.py` → exit 0;
    segunda execução → **md5 idêntico nos 10 arquivos** (5 PNG + 5 SVG).
  - `saida/`: **5 PNG 2400×1600** (canto branco) + **5 SVG**.
  - centroides: exatos em 01, 02 e 04; em 03 FileFuse desloca 34 px e em 05
    FileFuse 12 px **porque as bolhas se sobrepõem de propósito** (pontos próximos).
  - folga bolha × título: **12 px** nos mapas 01/02; ≥ 342 px nos demais.
  - margens mínimas do conteúdo: E 158 · D 187 · T 140 · B 73 px.
  - `dados/entrada.json` intocado desde a T-PTH-003.
- Parecer visual #2: apontou setas escondidas nos mapas 02/03, eixo atravessando a
  bolha com vão branco do halo, e título a 10 px → T-PTH-005.

## T-PTH-005 · Setas visíveis, contorno e halo 🟢

- Brief `briefs/2026-11-28-pth-t005-setas-e-contorno.md`; commit `b0685b2`.
- Eixos acima das bolhas, contorno branco de 2 pt, halo branco nos nomes, ponta de
  seta de 44 → 71 px, área de dados 5,2 in e folga de título de 56 px.
- Parecer visual #3: as 4 pontas apareceram, mas nos mapas 02/03 a cabeça da seta
  ficou **dentro** da bolha (MitAi a 1 unidade da ponta) e o eixo ainda atravessava
  a bolha; a sobreposição 03/05 continuava sem leitura clara → T-PTH-006.

## T-PTH-006 · Eixo horizontal estendido e traço fora dos discos 🟢

- Brief `briefs/2026-11-28-pth-t006-eixo-estendido.md`; commits `12840e9` (código +
  saídas + relatório) e `cadb905` (fechamento; a primeira execução caiu no timeout do
  canal e terminou durante a rodada de fechamento — nada se perdeu).
- Eixo horizontal de **-0,8 a 10,8** (pontas fora das bolhas); o traço de cada eixo é
  desenhado só nos trechos fora dos discos (some atrás da bolha, sem vão branco);
  bolhas em `zorder` abaixo do eixo.
- **Medição do gestor (28/11 15:15, na fonte):**
  - execução independente → exit 0; duas execuções → md5 idêntico nos 10 arquivos.
  - **20/20 pontas** com tinta preta e **0** pixel de cor de bolha a 10 px da ponta.
  - eixo horizontal contínuo fora dos discos (28 px escuros por amostra em y=5);
    dentro do disco o traço some, como projetado.
  - título a 60 px da bolha (mineração própria; executor mediu 56 px);
  - margens mínimas: E 94 · D 123 · T 170 · B 73 px.
  - posições e `dados/entrada.json` inalterados.
- Parecer visual final (4ª revisão, 28/11 15:20): **pronto para entregar** — notas
  9,0 · 8,0 · 8,5 · 9,0 · 8,0; as 4 setas fora das bolhas, eixo sem vão branco,
  título e nomes OK. Nits não bloqueantes: halo branco de 2–4 px nos nomes e haste
  de 12–13 px nas setas dos mapas 02/03.

## T-PTH-008 · Revisão da S03 — marca Tech Finder + 2 concorrentes 🟡

> A partir de 29/11, dados e saídas vivem em `conjuntos/<pasta>/`; os caminhos
> citados nas T-PTH-001..006 são do layout antigo (histórico).

- **Feedback da instrutora (29/11):** o mapa precisava da **marca escolhida na
  semana 1 (Tech Finder)** e de **dois concorrentes reais**; o entregue mostra três
  produtos (FileFuse, Cores com Dicas, MitAi). Também faltou a parte C: 3 razões
  para o posicionamento + como ele se conecta à SWOT, e a relação mapa × SWOT
  (≥ 100 palavras).
- **Dados recebidos (29/11):** Tech Finder (FileFuse.exe) 8,9 · Claude 2,10 ·
  Repomix 9,9, no par utilidade gratuita × funções pagas.
- **Mapa gerado:** `conjuntos/2026-11-29-techfinder-claude-repomix/` — 1 PNG
  2400×1600 + 1 SVG; commit `ae83006`; md5 2/2 igual em duas execuções; posições
  (8,9), (2,10) e (9,9); contorno branco entre Tech Finder e Repomix.
- **Ressalva visual:** o rótulo "Tech Finder - FileFuse.exe" é largo (8,5 pt) e a
  metade direita cruza o contorno branco do Repomix; é legível (12,3 px do nome
  vizinho), mas o rótulo "Tech Finder" resolveria. É mudança de dado, não de código.
- **Falta:** a parte C (3 razões + SWOT + relação mapa × SWOT, ≥ 100 palavras) e a
  reentrega no Canvas.

## Pendente do conjunto arquivado (histórico)

1. Validar as 5 imagens.
2. Passar as notas do par **"preço vs. desempenho"**, se quiser o sexto mapa — sem
   notas ele não é desenhado.
3. Conferir FileFuse em **"funções pagas" = 10** apesar de ser "totalmente free".
   Ficou literal nos mapas 04; se for 0, é uma linha no JSON e uma reexecução.
4. Opcional (não bloqueia): o parecer visual deixou dois nits cosméticos — halo
   branco de 2–4 px nos nomes e haste de 12–13 px nas setas dos mapas 02/03.

