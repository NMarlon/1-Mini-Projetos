# Relatório — T-PTH-002 · Proporção fiel ao gabarito (v2)

**Data:** 2026-11-28 · **Executor:** OpenCode · **Brief:**
`briefs/2026-11-28-pth-t002-proporcao-gabarito.md`
**Depende de:** T-PTH-001 (commit `7f14c83`) · **Commit desta tarefa:** o commit
imediatamente acima deste arquivo no histórico (`git log -1 --format='%H %s'`),
assinado por `EXECUTOR-PTH <pth@2gestor.local>`.

## RESULTADO

`CONCLUÍDO` — canvas em 3:2 (2400×1600 px / 864×576 pt), área de dados quadrada de
6,0 in com 1,0 in de folga em cima e embaixo, título a 20 pt com folga calculada
(~75 px do rodapé) e margens laterais ≥ 112 px nos seis mapas. Dados, textos,
paleta, bolhas, nomes de saída, CLI e validação não mudaram.

## status

- Aceite 1–7 do brief: **todos atendidos** (evidências abaixo).
- Rótulos dos polos permaneceram em **13 pt** — nenhum precisou ser reduzido
  (o menor margem lateral medido foi 112 px, acima do mínimo de 90 px).

## arquivos_alterados

- `src/mapa_percepcao.py`
  - `FIG_ALTURA_IN`: 9.0 → **8.0** (2400×1600 px a 200 dpi).
  - `LADO_IN`: 6.6 → **6.0** (1200 px).
  - `FOLGA_BASE_IN = 1.0` (novo): base do quadrado a 1,0 in do rodapé; sobram
    1,0 in livres até o topo (12×8 − 6 = 2 in).
  - `FOLGA_TITULO_IN = 0.34` (novo): topo do título a 68 px sob a base do
    quadrado; substitui o antigo offset fixo de −0,098, que ficava a só ~13 px
    do rodapé na figura nova.
  - `TAM_TITULO`: 15 → **20 pt**.
  - Docstring do módulo: 2400x1800 → 2400x1600.
  - `fig.savefig(svg, ..., metadata={"Date": None})`: o SVG gravava
    `<dc:date>` com o instante da execução, então qualquer re-execução deixava
    `saida/*.svg` “modificados” sem mudança visual. Sem essa linha, o gestor
    rodaria o gerador para medir e veria 6 SVG alterados. O desenho do SVG não
    muda (só sai o campo de data).
- `saida/*.png` e `saida/*.svg` (6 + 6) regenerados.
- `briefs/2026-11-28-pth-t002-relatorio.md` (este arquivo).

Não tocados: `dados/entrada.json`, `DOCS/`, `README.md`, `AGENTS.md`, outros projetos.

## comandos_executados

```powershell
# geração (exit 0, 12 caminhos)
.venv\Scripts\python.exe src\mapa_percepcao.py

# determinismo: duas execuções + MD5 dos 6 PNG
.venv\Scripts\python.exe src\mapa_percepcao.py
Get-ChildItem saida\*.png | Get-FileHash -Algorithm MD5
.venv\Scripts\python.exe src\mapa_percepcao.py
Get-ChildItem saida\*.png | Get-FileHash -Algorithm MD5
Compare-Object $r1 $r2

# medição de pixels (script temporário, fora do repo)
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t002.py saida

# estado do repositório
git status --short
```

Observação de ambiente: o shell exporta um `PYTHONPATH` de outro Python; nas
medições usei `$env:PYTHONPATH=""`. O gerador já sanitiza `sys.path` sozinho e
roda sem esse ajuste.

## evidencia

### 1. Geração

```
saida\01-preco-qualidade.png
saida\01-preco-qualidade.svg
...
saida\06-visual-desempenho.svg
exit=0   (12 caminhos, 6 PNG + 6 SVG)
```

### 2. Tamanho, canto e SVG

| mapa | PNG | canto (0,0) | SVG |
|---|---|---|---|
| 01-preco-qualidade | 2400×1600 | (255,255,255) | 864×576 pt |
| 02-funcionalidade-preco | 2400×1600 | (255,255,255) | 864×576 pt |
| 03-preco-desempenho | 2400×1600 | (255,255,255) | 864×576 pt |
| 04-preco-seguranca | 2400×1600 | (255,255,255) | 864×576 pt |
| 05-utilidade-funcoes | 2400×1600 | (255,255,255) | 864×576 pt |
| 06-visual-desempenho | 2400×1600 | (255,255,255) | 864×576 pt |

### 3. Determinismo (duas execuções seguidas)

```
81ACBF058502924F6D5C71D6EEBDAD99 01-preco-qualidade.png
6DCCFE58AA621D5F6D58C065E90B4A5D 02-funcionalidade-preco.png
967E9A7BA0220D5FA2459E4D3D034818 03-preco-desempenho.png
8D13E156F0CCAAA79A4BE3848432A11C 04-preco-seguranca.png
995F68F662601A5BA63C37064D63C4CD 05-utilidade-funcoes.png
551F403560A0D8F1B8C8FF15C4E8779D 06-visual-desempenho.png
IDENTICOS entre as 2 execucoes
```

SVG: com `metadata={"Date": None}`, os 6 também saíram idênticos entre as duas
execuções (`SVG IDENTICOS entre as 2 execucoes`); depois de commitar, rodar o
gerador de novo deixa `git status` sem nenhum arquivo de `saida/` alterado.

### 4. Bbox de pixel não-branco e margens (px)

Critério: E/D ≥ 90 em `05`; todas as bordas ≥ 60 em todos.

| mapa | bbox (x0,y0)-(x1,y1) | E | D | T | B |
|---|---|---|---|---|---|
| 01-preco-qualidade | (269,157)-(2101,1524) | 269 | 298 | 157 | 75 |
| 02-funcionalidade-preco | (168,157)-(2203,1524) | 168 | 196 | 157 | 75 |
| 03-preco-desempenho | (360,157)-(2011,1524) | 360 | 388 | 157 | 75 |
| 04-preco-seguranca | (250,157)-(2151,1524) | 250 | 248 | 157 | 75 |
| 05-utilidade-funcoes | (112,155)-(2259,1524) | **112** | **140** | 155 | 75 |
| 06-visual-desempenho | (349,157)-(2046,1524) | 349 | 353 | 157 | 75 |

O `05` melhorou de 52 px para 112 px na borda esquerda (o eixo de dados agora
começa em 600 px e não em 470 px). O título não é mais o elemento mais próximo
do rodapé por acidente: a margem inferior de 75 px é intencional e igual nos seis.

Blocos de texto no rodapé (y0–y1), mostrando a separação rótulo/título:
`(1407,1443)` = "Poucas Funções Pagas" e `(1468,1524)` = título → folga de 25 px.

### 5. Mapa 1 — pontos e ordem de grade preservados

`dados/entrada.json` intacto (`git diff` vazio). No PNG: **A (7,7)** em cima à
direita, **C (−3,3)** a oeste-noroeste do centro, **B (−8,−8)** no canto inferior
esquerdo — mesma grade de antes; só a escala mudou (6,0 in em vez de 6,6 in).

### 6. Repositório

Durante a tarefa (`git status --short` antes do commit):

```
 M saida/01-preco-qualidade.png      M saida/01-preco-qualidade.svg
 M saida/02-funcionalidade-preco.png M saida/02-funcionalidade-preco.svg
 M saida/03-preco-desempenho.png     M saida/03-preco-desempenho.svg
 M saida/04-preco-seguranca.png      M saida/04-preco-seguranca.svg
 M saida/05-utilidade-funcoes.png    M saida/05-utilidade-funcoes.svg
 M saida/06-visual-desempenho.png    M saida/06-visual-desempenho.svg
 M src/mapa_percepcao.py
?? "../MKT 120/"                      (pré-existente, não é deste projeto)
?? "../../Reconhecedor de Rostos de  Imagens/"  (pré-existente)
```

Depois do commit, com o gerador rodado mais uma vez:

```
?? "../MKT 120/"
?? "../../Reconhecedor de Rostos de  Imagens/"
```

Ou seja: nada alterado fora de `Pathway/Mapa-de-Percepcao/`, e a própria pasta
do projeto fica limpa ao re-executar. As duas pastas não rastreadas já apareciam
antes de qualquer edição e não foram tocadas nem commitadas.

## nao_testado

- Comparação pixel a pixel com o gabarito (o brief pede proporção/margens, não
  sobreposição). A conferência foi visual em `01` e `05` mais as métricas acima.
- Visualização dos SVGs em navegador/Illustrator: validei apenas `width`/`height`
  (864×576 pt) e a geração sem erro.
- Impressão em papel / PDF: fora do escopo.

## riscos

1. **`AGENTS.md` do projeto ainda diz "PNG (2400×1800)"** na regra 5. O brief
   manda alterar só `src/mapa_percepcao.py`, então não mexi; fica para o gestor
   atualizar a regra (é documentação, não código).
2. O título de 20 pt é ~80% da largura no mapa `05` (título mais longo). Cabe com
   112/140 px de margem, mas um título futuro bem mais longo pode estourar —
   nenhum limite automático de largura de título foi introduzido (o brief não pede).
3. `saida/*.svg` já estavam modificados em relação ao commit `7f14c83` antes desta
   tarefa (só `<dc:date>`); o campo foi fixado, então o problema não volta.

## proximo_passo

1. Gestor mede este relatório e o commit com a identidade `GESTOR-PTH`.
2. Atualizar a regra 5 de `AGENTS.md` para 2400×1600 (decisão do gestor).
3. Se o Marlon aprovar o visual, trocar `Empresa A..D` pelos nomes reais em
   `dados/entrada.json` (fora do escopo desta tarefa).

## Onde está registrado

- Brief: `briefs/2026-11-28-pth-t002-proporcao-gabarito.md`
- Este relatório: `briefs/2026-11-28-pth-t002-relatorio.md`
- Código: `src/mapa_percepcao.py`
- Saídas: `saida/01..06-*.png` e `.svg`
- Histórico: `git log --oneline -- Pathway/Mapa-de-Percepcao`
