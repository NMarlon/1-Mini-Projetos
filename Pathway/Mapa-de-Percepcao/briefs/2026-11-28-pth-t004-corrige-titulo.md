# Brief — T-PTH-004 · corrigir colisão bolha × título

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Depende de:** T-PTH-003 (commit `24ec16c`), medido.

## 1. CONTEXTO JÁ VERIFICADO (não re-investigue)

- O relatório da T-PTH-003 registra o risco 1: nos mapas `01-qualidade-preco` e
  `02-funcionalidade-preco`, a bolha do ponto em `y=0` tem raio 120 px e invade
  ~42 px a faixa do título (desenhado em zorder 5, mas sobre a bolha).
- **Não mexa em dados, textos, ids, cores, título nem validação.** Só geometria.

## 2. MUDANÇA EXATA

- `LADO_IN` do quadrado de dados: **6,0 → 5,5 in** (1100 px). Mantenha o quadrado
  centralizado na horizontal e verticalmente com margens iguais (250 px topo/base
  na figura de 1600 px). O resto dos parâmetros continua: canvas 2400×1600, escala
  0..10, cruz em (5,5), diâmetro de bolha 2,0 unidades, rótulos 13 pt, título 20 pt,
  `FOLGA_TITULO_IN` atual.
- Nada de novo recurso.

## 3. CRITÉRIO DE ACEITE (prove com comando e saída)

1. `.venv\Scripts\python.exe src\mapa_percepcao.py` → exit 0, 10 caminhos.
2. 5 PNG **2400×1600** + 5 SVG; duas execuções → md5 idêntico (PNG e SVG).
3. **Nenhuma bolha toca a caixa do título**: para cada mapa, distância vertical
   entre o fundo da bolha mais baixa e o topo da caixa do título **≥ 10 px**
   (informe a folga de cada mapa).
4. Nomes continuam legíveis: (a) caixas de nome sem interseção; (b) nome dentro
   da própria bolha; (c) bolha não cobre rótulo de polo. Repita a tabela da
   T-PTH-003 com os novos números.
5. Bbox de conteúdo não-branco com ≥ 60 px nas 4 bordas.
6. Posições efetivas dos pontos inalteradas (mesma tabela da T-PTH-003).
7. Commit assinado, caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "style(pathway-mapa): área de dados 5,5 in — bolha não toca mais o título" -- <caminhos>`

## 4. RELATÓRIO

`briefs/2026-11-28-pth-t004-relatorio.md` com os campos de sempre e a tabela do item 3.

## 5. RESTRIÇÕES

- Só `src/mapa_percepcao.py`, `saida/` e o relatório. **Não** altere
  `dados/entrada.json`, `DOCS/`, `README.md`, `AGENTS.md`, outros projetos.
- Sem `push`, sem instalação. Se algo contradisser o brief, pare e reporte.
