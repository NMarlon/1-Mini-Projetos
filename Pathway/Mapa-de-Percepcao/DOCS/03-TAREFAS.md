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
- Parecer visual independente final: *(em curso)*.

## Pendente do Marlon

1. Validar as 5 imagens.
2. Passar as notas do par **"preço vs. desempenho"**, se quiser o sexto mapa — sem
   notas ele não é desenhado.
3. Conferir FileFuse em **"funções pagas" = 10** apesar de ser "totalmente free".
   Ficou literal nos mapas 04; se for 0, é uma linha no JSON e uma reexecução.

