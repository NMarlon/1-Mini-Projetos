# Relatório — T-PTH-006 · setas fora das bolhas e linha de eixo limpa

**Data:** 2026-11-28 · **Executor:** OpenCode · **Brief:**
`briefs/2026-11-28-pth-t006-eixo-estendido.md`
**Depende de:** T-PTH-005 (commit `b0685b2`), medido.
**Commit desta tarefa:** o commit que contém este arquivo
(`git log -1 --format='%H %s' -- Pathway/Mapa-de-Percepcao/briefs/2026-11-28-pth-t006-relatorio.md`),
assinado por `EXECUTOR-PTH <pth@2gestor.local>`.

## RESULTADO

`CONCLUÍDO` — o eixo horizontal vai de **-0,8 a 10,8**, os rótulos dos polos
horizontais ficaram **20 px** depois das novas pontas, e as bolhas deixaram de
ser atravessadas pelo traço. As 20 pontas (4 × 5) têm tinta preta a menos de
3 px da ponta e **zero** pixel de cor de bolha num raio de 10 px; a menor folga
ponta × bolha é **84,1 px** (era 0 nos mapas 02 e 03). A varredura de y=5 mostra
a linha escura em todos os trechos fora dos discos, com **vão interno zero**, e
**zero** pixel escuro atrás dos discos.

Nenhum dado mudou: `dados/entrada.json` tem o mesmo hash do HEAD
(`f76dd41…`) e a tabela de posições efetivas é idêntica à T-PTH-003/005.

**Desvio do brief, medido e justificado (item 2 de §2):** a variante literal
("zorder da bolha > zorder do eixo", contorno de 2 pt por cima do traço) abre um
**vão branco de 49 px** no eixo onde uma bolha **tangencia** a linha — 4 pontos:
`01` eixo V em y=2, `02` eixo H em x=4, `02` eixo V em y=4 e `05` eixo V em y=7
(todas as bolhas "Cores com Dicas", centro a exatamente 1 unidade do eixo).
Medido na variante literal com o próprio gerador (script
`medir_variante_literal.py`). Para cumprir "**sem vão branco**" (critério 3)
sem mexer no contorno nem no diâmetro, o eixo passou a ser desenhado **por cima
das bolhas, mas só nos trechos fora dos discos** (`_intervalos_visiveis`): o
efeito visual é exatamente o pedido — disco limpo, traço atrás do disco,
reaparecendo na borda — e a tangência deixa de abrir vão. Detalhes em
**arquivos_alterados** e **riscos 1**.

## status

- Critérios 1–7: **atendidos** (o 7 depende do commit abaixo).
- Eixo horizontal: **-0,8..10,8** (ponta a 83 px de 0 e de 10), cruzamento em
  (5,5); eixo vertical **0..10** (inalterado).
- Rótulos horizontais: **20 px** depois da ponta (`x = ±10,9923` unidades).
- Pontas: 20/20 com tinta; comprimento **71 px**, base **44 px** (idêntico à
  T-005); menor distância tinta × ponta **2 px**.
- Linha do eixo: trechos visíveis **100% escuros**, vão interno **0 px**;
  borda do disco × tinta = **1 px**; atrás do disco = **0** pixel escuro.
- Folga bolha × título: mínimo **56,00 px**; rodapé do título **71,7 px**.
- Margem lateral dos rótulos horizontais: mínimo **90,8 px** (mapa 04).
- Nomes: menor separação **79,9 px**; nome dentro da bolha **≥ 4,04 px**;
  bolha × rótulo de polo **≥ 4,32 px**.
- Bolhas: diâmetro geométrico **208 px = 2,0 unidades** (203 px de cor na linha
  do centro, porque o contorno branco de 2 pt é centrado no raio); contorno
  **2 pt**; sem sobreposição nova.

## arquivos_alterados

- `src/mapa_percepcao.py`
  - Novas constantes `EIXO_EXT_H = 0.8` (setas horizontais de -0,8 a 10,8) e
    `FOLGA_ROTULO_H_PX = 20.0` (folga do rótulo após a ponta).
  - Nova `_intervalos_visiveis(posicoes, raios, horizontal)`: devolve os trechos
    do eixo fora de todos os discos (corte por `sqrt(r² - d²)`; tangência =
    corte de largura zero, logo linha inteira).
  - Nova `_desenhar_eixos(eixo, posicoes, raios)`: desenha cada trecho visível
    com `FancyArrowPatch` (ponta onde há ponta) ou linha simples (trechos do
    meio). Estilo da seta, `mutation_scale`, `linewidth=1.8`, `shrinkA/B=0`,
    `capstyle="butt"`, `clip_on=False` e zorder inalterados.
  - `ZORDER_BOLHA=3`, `ZORDER_EIXO=4`, `ZORDER_NOME=5`, `ZORDER_ROTULO=6`: o
    eixo é desenhado **por cima**, mas recortado nos discos. É o desvio medido
    do "zorder da bolha > zorder do eixo" (ver RESULTADO e riscos 1): com o
    eixo atrás, o contorno branco de 2 pt de uma bolha tangente apaga 49 px de
    linha (4 casos reais neste conjunto de dados). Ordem exigida pelo brief:
    contorno 2 pt em todas as bolhas e nenhum vão branco no eixo — as duas só
    coexistem com o recorte.
  - Rótulos dos polos horizontais: `x_polo_neg/x_polo_pos` calculados a partir
    da ponta (`EIXO_EXT_H` + `FOLGA_ROTULO_H_PX / px_por_unidade`) em fração de
    eixo: **-0,09923** e **1,09923**. Verticais intocados (`0.5, ±0.008`).
  - Comentários de camadas, do eixo, das bolhas e do halo atualizados.
  - Nenhuma mudança de dados, textos, ids, cores, título, fontes, validação,
    `LADO_IN`, `FOLGA_BASE_IN`, `FOLGA_TITULO_IN`, `DIAMETRO_UNIDADES`,
    `CONTORNO_BOLHA_PT` ou `HALO_NOME_PT`.
- `saida/`: os 5 PNG e 5 SVG regravados (mesmos 10 nomes, nenhum arquivo novo
  ou removido).
- `briefs/2026-11-28-pth-t006-relatorio.md` (este arquivo).

Não tocados: `dados/entrada.json`, `DOCS/`, `README.md`, `AGENTS.md`, outros
projetos.

## comandos_executados

```powershell
# geração (exit 0, 10 caminhos)
$env:PYTHONPATH=""
.venv\Scripts\python.exe src\mapa_percepcao.py

# determinismo: hash de uma execução, nova execução, comparação
$a = Get-ChildItem saida\*.png, saida\*.svg | Sort-Object Name | Get-FileHash -Algorithm MD5
.venv\Scripts\python.exe src\mapa_percepcao.py
$b = Get-ChildItem saida\*.png, saida\*.svg | Sort-Object Name | Get-FileHash -Algorithm MD5
Compare-Object $a $b -Property Path,Hash

# medidas dos itens 2–6 (pontas, varredura y=5, caixas, posições)
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t006.py

# variante literal do brief (vão de 49 px na tangência) — justificativa
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_variante_literal.py

# estado e commit
git status --short
git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "fix(pathway-mapa): eixo horizontal estendido e bolhas acima da linha" -- <caminhos>
```

Observação de ambiente: o shell exporta `PYTHONPATH` de outro Python; usei
`$env:PYTHONPATH=""` nas medições. O gerador sanitiza `sys.path` sozinho.

## evidencia

### 1. Geração e determinismo

```
saida\01-qualidade-preco.png
saida\01-qualidade-preco.svg
saida\02-funcionalidade-preco.png
saida\02-funcionalidade-preco.svg
saida\03-preco-seguranca.png
saida\03-preco-seguranca.svg
saida\04-utilidade-funcoes.png
saida\04-utilidade-funcoes.svg
saida\05-visual-desempenho.png
saida\05-visual-desempenho.svg
exit=0   (10 caminhos, 5 PNG + 5 SVG)
```

`saida/` tem exatamente 10 arquivos. Os 5 PNG são **2400×1600**; os 5 SVG são
**864×576 pt**, sem `<dc:date>`, com `stroke: #ffffff` nas bolhas.

Duas execuções seguidas:

```
IDENTICOS entre as 2 execucoes (5 PNG + 5 SVG)
41E17FAE66447D5ECAF95E401AC27F0D  01-qualidade-preco.png
8DD676909AABC7DAE8B3EB2463E1DA0B  01-qualidade-preco.svg
A68B72157124233F431F3629EBBC2CC8  02-funcionalidade-preco.png
2E12E937E24EBB9F37825E31E0F780DA  02-funcionalidade-preco.svg
618F6B75865C26AC31D71BC714D86F28  03-preco-seguranca.png
DAF73BB30C065960C5D91BC1631F7028  03-preco-seguranca.svg
7BEBF8BD61B7EBD24E96D640F8A41C35  04-utilidade-funcoes.png
988EEFD46ED5AFB9BE82BDA9610EC428  04-utilidade-funcoes.svg
E848FDB6CEB6486F76EB4016ACB80F2D  05-visual-desempenho.png
C64D30A968531315B212C05510AAB97C  05-visual-desempenho.svg
```

Os 10 md5 não mudaram depois de uma edição só de comentário — confirmação
extra do determinismo.

### 2. As 20 pontas: tinta preta, nenhuma bolha em cima

Convenção: "escuros 9×9" = pixels com `r,g,b < 80` na caixa de **9×9 px
centrada na ponta** (é a tolerância de ±4 px do brief; o pixel exato da ponta é
antialiased, por isso ele pode sair cinza). "Tinta→ponta" = distância do pixel
escuro mais próximo até a ponta geométrica. "4 px dentro" = RGB do pixel 4 px
para dentro do eixo. "Cor de bolha r≤10" = pixels coloridos (saturação > 25) no
disco de raio 10 px. "Folga até a bolha" = distância da ponta à borda do disco
mais próximo.

Pontas horizontais em x=**597** (esq.) e x=**1803** (dir.), y=790; verticais em
x=1200, y=**1310** (baixo) e y=**270** (topo); iguais nos 5 mapas.

| mapa | ponta | x | y | escuros 9×9 | tinta→ponta | RGB a 4 px dentro | cor de bolha r≤10 | folga até a bolha |
|---|---|---|---|---|---|---|---|---|
| 01 | esquerda | 597 | 790 | 6 | 2 px | (0,0,0) | **0** | 660,9 px |
| 01 | direita | 1803 | 790 | 4 | 3 px | (0,0,0) | **0** | 291,5 px |
| 01 | baixo | 1200 | 1310 | 4 | 3 px | (3,3,3) | **0** | 437,5 px |
| 01 | topo | 1200 | 270 | 6 | 2 px | (0,0,0) | **0** | 146,6 px |
| 02 | esquerda | 597 | 790 | 6 | 2 px | (0,0,0) | **0** | 402,0 px |
| 02 | direita | 1803 | 790 | 4 | 3 px | (0,0,0) | **0** | **84,1 px** |
| 02 | baixo | 1200 | 1310 | 4 | 3 px | (3,3,3) | **0** | 508,9 px |
| 02 | topo | 1200 | 270 | 6 | 2 px | (0,0,0) | **0** | 344,2 px |
| 03 | esquerda | 597 | 790 | 6 | 2 px | (0,0,0) | **0** | **84,1 px** |
| 03 | direita | 1803 | 790 | 4 | 3 px | (0,0,0) | **0** | 915,2 px |
| 03 | baixo | 1200 | 1310 | 4 | 3 px | (3,3,3) | **0** | 422,7 px |
| 03 | topo | 1200 | 270 | 6 | 2 px | (0,0,0) | **0** | 577,7 px |
| 04 | esquerda | 597 | 790 | 6 | 2 px | (0,0,0) | **0** | 816,8 px |
| 04 | direita | 1803 | 790 | 4 | 3 px | (0,0,0) | **0** | 161,2 px |
| 04 | baixo | 1200 | 1310 | 4 | 3 px | (3,3,3) | **0** | 120,3 px |
| 04 | topo | 1200 | 270 | 6 | 2 px | (0,0,0) | **0** | 428,2 px |
| 05 | esquerda | 597 | 790 | 6 | 2 px | (0,0,0) | **0** | 638,9 px |
| 05 | direita | 1803 | 790 | 4 | 3 px | (0,0,0) | **0** | 265,7 px |
| 05 | baixo | 1200 | 1310 | 4 | 3 px | (3,3,3) | **0** | 206,0 px |
| 05 | topo | 1200 | 270 | 6 | 2 px | (0,0,0) | **0** | 651,2 px |

**20/20 pontas com tinta preta e 0 pixel de cor de bolha em r≤10 px.** A ponta
que antes caía dentro do lilás (`02` direita) tem agora **84,1 px** de folga;
`03` esquerda idem. Comprimento da cabeça em todas: **71 px**, base **44 px**
(mesma régua da T-005), haste 1,8 pt.

### 3. Linha do eixo limpa (varredura de y=5)

Trechos visíveis calculados pelo próprio gerador (`_intervalos_visiveis`):
`[ini, fim, comprimento, pixels escuros, maior vão, maior vão interno]`, em px,
com 8 px de recuo nas pontas para o vão interno. Escuro = `r,g,b < 80`.

| mapa | trechos visíveis (px) | escuros | vão interno | atrás do disco | borda do disco → tinta |
|---|---|---|---|---|---|
| 01 | 597–1304 (708 px); 1512–1803 (292 px) | 705/708; 289/292 | **0** | 0 px em MitAi (2 linhas de 161 px) | 1 px |
| 02 | 597–1512 (916 px); 1720–1803 (84 px) | 913/916; 81/84 | **0** | 0 px em MitAi (2×161 px); "Cores com Dicas" é tangente, não passa por trás | 1 px |
| 03 | 597–680 (84 px); 888–1803 (916 px) | 81/84; 913/916 | **0** | 0 px em MitAi (2×161 px) | 1 px |
| 04 | 597–1803 (1207 px) | 1202/1207 | **0** | — (nenhuma bolha cruza y=5) | — |
| 05 | 597–1803 (1207 px) | 1202/1207 | **0** | — | — |

Os 2–3 px não escuros de cada trecho são só as pontas do trecho (antialias da
ponta da seta e da borda do disco); **no interior o vão é 0**. Onde o disco
cobre, o traço não existe (0 pixel escuro nas linhas a ±50 px do centro, dentro
do disco) e a linha reaparece **1 px** depois da borda. O eixo vertical também
foi conferido ponta a ponta (coluna x=1200, y=270..1310): 1036/1041 escuros,
vão interno **0** nos 5 mapas — inclusive nas tangências de `01` (y=2), `02`
(y=4) e `05` (y=7).

Variante literal do brief (bolha/contorno acima do eixo inteiro), medida com o
próprio gerador:

```
01 Cores com Dicas  tangente ao eixo V em y=2: maior vao branco no x=5 dentro do disco = 49 px
02 Cores com Dicas  tangente ao eixo H em x=4: maior vao branco no y=5 dentro do disco = 49 px
02 Cores com Dicas  tangente ao eixo V em y=4: maior vao branco no x=5 dentro do disco = 49 px
05 Cores com Dicas  tangente ao eixo V em y=7: maior vao branco no x=5 dentro do disco = 49 px
```

### 4. Folga bolha × título, rodapé e margens dos rótulos

| mapa | folga bolha × título | rodapé do título | margem H esquerda | margem H direita |
|---|---|---|---|---|
| 01-qualidade-preco | **56,00 px** | 71,7 px | 248,8 px | 277,8 px |
| 02-funcionalidade-preco | **56,00 px** | 71,7 px | 146,6 px | 175,6 px |
| 03-preco-seguranca | 576,00 px | 71,7 px | 338,8 px | 367,8 px |
| 04-utilidade-funcoes | 368,00 px | 71,7 px | **90,8 px** | **119,8 px** |
| 05-visual-desempenho | 784,00 px | 71,7 px | 330,8 px | 333,9 px |

Todos ≥ 50 px de folga, rodapé ≥ 60 px e margem lateral ≥ 60 px (o mais
apertado é o 04, com **90,8 px** — antes eram 8,3 px de fresta na ponta). No
PNG, a margem de tinta é 94 px à esquerda e 122 px à direita no 04.

### 5. Nomes e rótulos de polo

- (a) menor separação entre caixas de nome (positivo = sem cruzamento);
- (b) folga = raio − (distância do centro à caixa + meia diagonal); ≥ 0 = nome
  dentro da bolha;
- (c) folga = distância do centro da bolha à caixa do polo − (raio + 4 px);
  > 0 = bolha não cobre o rótulo.

| mapa | (a) nomes | (b) nome na bolha | (c) bolha × polo |
|---|---|---|---|
| 01-qualidade-preco | 158,5 px | 23,22 px | 85,18 px |
| 02-funcionalidade-preco | 406,8 px | 23,22 px | 99,20 px |
| 03-preco-seguranca | 108,1 px | 4,04 px | 99,20 px |
| 04-utilidade-funcoes | 210,9 px | 23,22 px | 4,32 px |
| 05-visual-desempenho | 79,9 px | 4,04 px | 212,32 px |

Nenhuma interseção de nome com nome; todos os nomes dentro da própria bolha;
nenhuma bolha alcança rótulo de polo. O caso mais apertado, 4,32 px no `04`, é
`MitAi` (7,9) contra "Muitas Funções Pagas" (polo vertical) — mesmo par e mesmo
valor da T-005, e é folga positiva.

### 6. Posições efetivas e dados

```
01  FileFuse (8,10) -> (8,0) invertido y | Cores (6,8) -> (6,2) | MitAi (7,5) -> (7,5)
02  FileFuse (10,10) -> (10,0) invertido y | Cores (4,6) -> (4,4) | MitAi (9,5) -> (9,5)
03  FileFuse (10,8) -> (0,8) invertido x | Cores (10,9) -> (0,9) | MitAi (9,5) -> (1,5)
04  FileFuse (10,10) -> (10,10) | Cores (9,3) -> (9,3) | MitAi (7,9) -> (7,9)
05  FileFuse (9,8) -> (9,8) | Cores (6,7) -> (6,7) | MitAi (8,7) -> (8,7)
```

`git diff -- dados/entrada.json` vazio e o blob é o mesmo do HEAD:
`git hash-object dados/entrada.json` = `git rev-parse HEAD:./dados/entrada.json`
= `f76dd41c8677b1ef79080bb02e8a7167a943a7e2`.

Bbox de tinta no PNG (margens E/D/T/B em px):

| mapa | bbox (x0,y0)-(x1,y1) | E | D | T | B |
|---|---|---|---|---|---|
| 01-qualidade-preco | (250,226)-(2119,1526) | 250 | 280 | 226 | 73 |
| 02-funcionalidade-preco | (149,226)-(2221,1526) | 149 | 178 | 226 | 73 |
| 03-preco-seguranca | (250,226)-(2151,1526) | 250 | 248 | 226 | 73 |
| 04-utilidade-funcoes | (94,169)-(2277,1526) | 94 | 122 | 169 | 73 |
| 05-visual-desempenho | (331,226)-(2064,1526) | 331 | 335 | 226 | 73 |

### 7. Repositório

Antes do commit (`git status --short`):

```
 M Pathway/Mapa-de-Percepcao/saida/01-qualidade-preco.png
 M Pathway/Mapa-de-Percepcao/saida/01-qualidade-preco.svg
 M Pathway/Mapa-de-Percepcao/saida/02-funcionalidade-preco.png
 M Pathway/Mapa-de-Percepcao/saida/02-funcionalidade-preco.svg
 M Pathway/Mapa-de-Percepcao/saida/03-preco-seguranca.png
 M Pathway/Mapa-de-Percepcao/saida/03-preco-seguranca.svg
 M Pathway/Mapa-de-Percepcao/saida/04-utilidade-funcoes.png
 M Pathway/Mapa-de-Percepcao/saida/04-utilidade-funcoes.svg
 M Pathway/Mapa-de-Percepcao/saida/05-visual-desempenho.png
 M Pathway/Mapa-de-Percepcao/saida/05-visual-desempenho.svg
 M Pathway/Mapa-de-Percepcao/src/mapa_percepcao.py
?? Pathway/Mapa-de-Percepcao/briefs/2026-11-28-pth-t006-relatorio.md
?? Pathway/MKT 120/                     (pré-existente, não deste projeto)
?? Reconhecedor de Rostos de  Imagens/  (pré-existente, não deste projeto)
```

Commit com caminhos explícitos e identidade `EXECUTOR-PTH`, mensagem
`fix(pathway-mapa): eixo horizontal estendido e bolhas acima da linha`.
Nada de `push`.

## nao_testado

- Comparação pixel a pixel com o gabarito: a conferência foi pelas métricas
  geométricas, pela tabela das pontas, pela varredura do eixo e pelo bbox.
- Abertura dos SVGs em navegador/Illustrator: validei `width`/`height`
  (864×576 pt), ausência de `<dc:date>`, `stroke: #ffffff` nas bolhas e a
  geração determinística. Os eixos viraram 1 ou 2 `<path>` por eixo (trechos
  visíveis), sem `clipPath` — não há recurso novo de SVG para o navegador
  interpretar.
- Impressão em papel/PDF: fora do escopo.
- Leitura em tela pequena: inspeção visual em recortes 2–4× e em visão geral
  reduzida a 1200×800.

## riscos

1. **Desvio medido do item 2 de §2 (zorder).** O brief pede "zorder da bolha >
   zorder do eixo"; implementei o **efeito** (traço atrás do disco) com o eixo
   por cima e recortado nos discos, porque a variante literal apaga **49 px** de
   linha em 4 tangências reais (`01` V/y=2, `02` H/x=4, `02` V/y=4, `05` V/y=7)
   — o contorno branco de 2 pt cobre o traço exatamente no ponto de tangência.
   Com o recorte: disco limpo, nenhum vão branco, contorno 2 pt intacto em todas
   as bolhas, setas fora delas. Se o gestor preferir a literalidade do zorder,
   é remover o recorte (uma chamada em `_desenhar_eixos`) e aceitar os 4 vãos.
2. **A ponta horizontal fica a 83 px da bolha que encosta no 0/10** (0,8 unidade
   do brief). Como a cabeça mede 71 px, sobram só **12 px** de haste entre a
   bolha e a base da seta em `02` direita e `03` esquerda. É a geometria pedida;
   se quiser mais haste, só aumentando a extensão (hoje 0,8) ou reduzindo a
   cabeça (hoje 71 px, exigida na T-005).
3. **Rótulo de polo × bolha = 4,32 px** no `04` (`MitAi` × "Muitas Funções
   Pagas"). Passa (> 0) e é o mesmo valor da T-005; o par não foi tocado nesta
   tarefa.
4. **A bolha "Cores com Dicas" tangencia o eixo em 3 mapas** (`01` V/y=2, `02`
   H/x=4 e V/y=4, `05` V/y=7) por coincidência dos dados (centro a exatamente
   1 unidade). Com o recorte a linha passa inteira; qualquer mudança futura na
   regra de contorno/zorder pode trazer o vão de volta — o teste
   `medir_variante_literal.py` documenta o número.
5. **`AGENTS.md` ainda diz "PNG (2400×1800)"** na regra 5 (pré-existente; o
   brief proíbe alterar `AGENTS.md`). Decisão do gestor.
6. `git diff --check` acusa espaços no fim de linhas dos SVG gerados pelo
   Matplotlib (paths multilinha), como nas tarefas anteriores. `src/mapa_percepcao.py`
   passa limpo.

## proximo_passo

1. Gestor mede o commit com a identidade `GESTOR-PTH` e ratifica o recorte do
   eixo nos discos (risco 1), que é o único desvio de implementação.
2. Marlon valida as 5 imagens: as 4 setas aparecem fora das bolhas, o disco do
   MitAi não tem mais traço atravessando o nome e a linha do eixo está contínua.
3. Se o gestor quiser mais haste entre a bolha e a cabeça da seta, uma rodada
   curta ajustando `EIXO_EXT_H` (hoje 0,8) e remedindo as pontas.
4. Atualizar `AGENTS.md` (regra 5: 2400×1600) numa tarefa de documentação.

## Onde está registrado

- Brief: `briefs/2026-11-28-pth-t006-eixo-estendido.md`
- Este relatório: `briefs/2026-11-28-pth-t006-relatorio.md`
- Código: `src/mapa_percepcao.py`
- Saídas: `saida/01-qualidade-preco.*` … `saida/05-visual-desempenho.*`
- Medições: `C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t006.py`,
  `medir_variante_literal.py`
- Histórico: `git log --oneline -- Pathway/Mapa-de-Percepcao`

## Fechamento T-PTH-007 (2026-11-28)

O brief T-PTH-007 foi emitido supondo que a execução da T-006 tinha morrido no
timeout antes de gravar este relatório e commitar. No início desta rodada o
disco estava de fato com o código e as 10 saídas, e este arquivo ainda não
aparecia no `git status`. Durante a verificação, porém, a execução original
concluiu e criou o commit `12840e9`
(`fix(pathway-mapa): eixo horizontal estendido e bolhas acima da linha`), que já
continha `src/mapa_percepcao.py`, as 10 saídas e a primeira versão deste
relatório. Ou seja: houve uma corrida entre as duas execuções, não uma perda de
trabalho.

Esta rodada **não redesenhou nem editou o código**: reexecutou o gerador, mediu
o estado atual de forma independente e acrescentou esta nota. Resultados da
remedição (script `fechar_t006.py`, mesma geometria e mesmos critérios do
brief T-006 §3):

- geração exit 0, 10 caminhos; duas execuções → **md5 idêntico nos 10 arquivos**
  (mesmos hashes da tabela §1);
- **20/20 pontas** com tinta preta e **0** pixel de cor de bolha em raio de
  10 px; pixel a ±4 px na direção da haste = RGB (0,0,0) ou (3,3,3);
- eixo horizontal em y = 5: **0** pixel branco (≥240) em 996/996 e 1205/1205
  amostras dos trechos visíveis; **0** pixel escuro dentro dos discos fora da
  caixa do nome; linha reaparece 2 px e 4 px além da borda;
- folga bolha × título **56,00 px**, rodapé do título **71,7 px**, margem
  lateral mínima dos rótulos **90,8 px** (mapa 04);
- nomes sem interseção (mínimo **79,9 px**), todos dentro da própria bolha e
  nenhuma bolha sobre rótulo de polo (folgas positivas); posições efetivas
  idênticas às da tabela §6 e `dados/entrada.json` sem diff;
- bbox de tinta: E/D/T/B = **94 / 122 / 169 / 73 px** (todas ≥ 60).

Conclusão: a T-PTH-006 passa integralmente no estado atual; nenhuma correção de
desenho foi necessária. O commit final desta rodada (caminhos explícitos,
identidade `EXECUTOR-PTH`) atualiza este relatório com a nota de fechamento;
`12840e9` permanece no histórico com o código e as saídas. `git status --short`
termina limpo, exceto os dois diretórios pré-existentes de outros projetos.
Sem `push`.
