# 03 — Tarefas (T-PTH)

Legenda: 🟢 feito e medido · 🟡 em andamento · 🔴 bloqueado · ⚪ não iniciado

## T-PTH-001 · Gerador de mapas + teste com os 6 pares 🟡

- **Brief:** `briefs/2026-11-28-pth-t001-mapa-percepcao-teste.md`
- **Dir:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
- **Executor:** OpenCode (canal `scripts/oc-brief.ps1`)
- **Feito (gestor, 28/11):** escopo e formato de dados definidos; 6 pares registrados;
  gabarito copiado para `briefs/refs/`; opções técnicas pesquisadas; brief emitido.
- **Aceite:** 6 PNG de 2400×1800 + 6 SVG; mapa 1 com os pontos de exemplo do Marlon
  (A 7,7 · C -3,3 · B -8,-8); reexecução com md5 igual nos PNG; `git status` limpo fora
  do projeto; commit assinado pelo executor.
- **Medição do gestor (28/11 13:38, na fonte):**
  - commit do executor `7f14c83` (17 arquivos, 7.624 inserções), assinatura
    `EXECUTOR-PTH`; nenhum arquivo alheio tocado no repo.
  - `./.venv/Scripts/python.exe src/mapa_percepcao.py` → exit **0**, 12 caminhos.
  - `saida/`: **6 PNG** 2400×1800 (canto branco) + **6 SVG** (864×648 pt).
  - determinismo: md5 dos 6 PNG idêntico antes/depois da minha execução
    (`01-preco-qualidade.png` = `dc1a442dc453c172fcbb97e89e870fac`).
  - mapa 1: centroides medidos A (1640,460) · C (1011,711) · B (697,1403) = esperado
    pela transformação x,y→pixel, desvio 0 px.
  - setas: 420–450 px escuros nas 4 pontas; cruzamento 276 px; título na faixa
    inferior; margem mínima do conteúdo colorido até a borda = 253 px (nada cortado).
  - JSON: mapa 1 exato (A 7,7 · C -3,3 · B -8,-8); mapas 2–6 com 4 pontos em -10..10.
  - dependência fixada: `matplotlib==3.11.2`.
- **Aberto:** parecer visual contra o gabarito (subagente com visão) — em curso.
- **Pendente do Marlon:** nomes reais (Tech Finder + concorrentes) e coordenadas exatas
  de cada ponto para a versão final.
