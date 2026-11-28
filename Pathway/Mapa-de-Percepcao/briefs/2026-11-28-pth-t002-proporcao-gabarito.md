# Brief — T-PTH-002 · Proporção fiel ao gabarito (v2)

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Depende de:** T-PTH-001 (commit `7f14c83`), já medido. Leia `AGENTS.md` antes.

## 1. CONTEXTO JÁ VERIFICADO (não re-investigue)

- O gerador já funciona e é determinístico: `src/mapa_percepcao.py`, 6 mapas, saída
  PNG+SVG em `saida/`.
- Um parecer visual independente contra o gabarito
  (`briefs/refs/referencia-quadrantes.png`, 551×358, proporção ~1,54:1) apontou:
  1. título proporcionalmente menor que o gabarito (~2,2% da altura contra ~3,9%);
  2. figura em 4:3 (2400×1800) contra ~1,5:1 do gabarito;
  3. no mapa `05-utilidade-funcoes`, o rótulo esquerdo começa a 52 px da borda
     (assimetria percebida como descuido).
- **Não mexa em `dados/entrada.json` nem nos pontos.** Esta tarefa é só geometria/estilo.

## 2. OBJETIVO (um só)

Ajustar o desenho para ficar mais fiel ao gabarito, sem mudar dados, textos ou pontos.

## 3. MUDANÇAS EXATAS

1. **Canvas 2400×1600 px** (12×8 in a 200 dpi), proporção 3:2.
2. **Área de dados quadrada de 6,0 in (1200 px)**, centralizada na horizontal; base do
   quadrado a **1,0 in** do rodapé da figura e **1,0 in** livre até o topo. Mantenha
   `xlim/ylim` em -10,5..+10,5, `aspect` igual, os dois eixos com seta nas quatro pontas
   e o cruzamento no centro.
3. **Título: 20 pt** (era 15), negrito, centralizado abaixo do gráfico, com **≥ 60 px**
   de margem até a borda inferior (o offset atual de -0,098 deixa o título perto demais
   do rodapé quando a figura encolhe; recalcule).
4. **Rótulos dos polos: 13 pt** como estão. Com a área menor, todos devem caber com
   **margem ≥ 90 px** nas bordas esquerda/direita (o mais longo tem ~480 px e a margem
   lateral passa a 600 px). Se algum ainda estourar, reduza **só aquele** rótulo até
   caber, mínimo 12 pt — nunca corte texto.
5. Nada mais muda: paleta, bolhas (diâmetro 4,6 unidades), textos, nomes de saída,
   estrutura do JSON, validação, CLI.

## 4. ARQUIVOS

- Alterar só `src/mapa_percepcao.py`.
- Regenerar `saida/*.png` e `saida/*.svg` (6 + 6).
- Relatório novo: `briefs/2026-11-28-pth-t002-relatorio.md`.

## 5. CRITÉRIO DE ACEITE (prove com comando e saída)

1. `.venv\Scripts\python.exe src\mapa_percepcao.py` → exit 0, 12 caminhos.
2. 6 PNG, todos **2400×1600**, canto `(0,0)` branco; 6 SVG (`864×576 pt`).
3. Rodar duas vezes → md5 dos 6 PNG idêntico entre execuções.
4. Bbox de todo pixel não-branco de cada PNG com **≥ 60 px** de margem nas quatro
   bordas; nos mapas com rótulos longos (`05-utilidade-funcoes`), margem esquerda e
   direita **≥ 90 px**.
5. Mapa 1 continua com os mesmos pontos e títulos; posições relativas preservadas
   (mesma ordem de grade: A em cima à direita, C a oeste-noroeste do centro, B no canto
   inferior esquerdo).
6. `git status --short` sem alteração fora de `Pathway/Mapa-de-Percepcao/`.
7. Commit assinado com caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "style(pathway-mapa): proporção 3:2 e título/margens fiéis ao gabarito" -- <caminhos>`
   e reporte o hash.

## 6. RELATÓRIO

Grave `briefs/2026-11-28-pth-t002-relatorio.md` com:
`RESULTADO / status / arquivos_alterados / comandos_executados / evidencia /
nao_testado / riscos / proximo_passo / Onde está registrado`.

## 7. RESTRIÇÕES

- Não toque em `dados/entrada.json`, `DOCS/`, `README.md` nem em outros projetos.
- Não faça `push`. Não instale nada novo (o `.venv` já tem matplotlib 3.11.2).
- Se algo contradisser este brief, pare e reporte.
