# Relatório — T-PTH-005 · setas visíveis, bolhas delineadas e título com folga

**Data:** 2026-11-28 · **Executor:** OpenCode · **Brief:**
`briefs/2026-11-28-pth-t005-setas-e-contorno.md`
**Depende de:** T-PTH-004 (commit `db82147`), medido.
**Commit desta tarefa:** o commit que contém este arquivo
(`git log -1 --format='%H %s' -- Pathway/Mapa-de-Percepcao/briefs/2026-11-28-pth-t005-relatorio.md`),
assinado por `EXECUTOR-PTH <pth@2gestor.local>`.

## RESULTADO

`CONCLUÍDO` — as 6 mudanças do brief foram aplicadas e os 7 critérios de
aceite foram medidos e passam. As 4 pontas de cada um dos 5 mapas (20 pontas)
têm tinta preta no centro (8 px escuros em cada caixa 12×12), a ponta da seta
mede **71 px** (6,8% do eixo de 1040 px), a menor folga bolha × título é
**56 px** e o rodapé do título fica a **71,7 px** da borda.

Nenhum dado foi tocado: ids, títulos, atributos, polos, nomes, notas, cores e a
tabela de posições efetivas são idênticos à T-PTH-003/T-PTH-004.

## status

- Critérios 1–7: **atendidos** (o 7 depende do commit abaixo).
- Eixos (com as 4 setas) desenhados **acima** das bolhas; nomes acima de tudo.
- Pontas de seta: **71 px** de comprimento, 44 px de base, haste de 1,8 pt.
- Folga bolha × título: **56,00 / 56,00 / 576,00 / 368,00 / 784,00 px**.
- Margem inferior do título: **71,7 px** (caixa do texto) / **73 px** (tinta).
- Topo do quadrado: **270 px** da borda (≥ 150 exigido).
- Bolhas: diâmetro **208 px = 2,0 unidades** (104 px por unidade).
- Nomes em 11 pt; nenhum precisou do piso de 8 pt.

## arquivos_alterados

- `src/mapa_percepcao.py`
  - `LADO_IN`: 5,5 → **5,2 in** (1040 px).
  - `FOLGA_BASE_IN`: 1,25 → **1,45 in** (290 px): quadrado de 270 a 1310 px,
    topo com 270 px de margem.
  - `FOLGA_TITULO_IN`: 0,60 → **0,80 in** (160 px): 160 − 104 = **56 px** de
    folga entre a bolha mais baixa e o topo do título.
  - Novas constantes de camada `ZORDER_BOLHA=2`, `ZORDER_EIXO=3`,
    `ZORDER_NOME=4`, `ZORDER_ROTULO=5`, mais `HALO_NOME_PT=3.0` e
    `CONTORNO_BOLHA_PT=2.0`; o comentário que dizia "bolhas abaixo dos eixos"
    (com o código fazendo o contrário) foi corrigido junto com o código.
  - Setas: `arrowstyle="<|-|>,head_length=0.4,head_width=0.12"`,
    `mutation_scale=56` (medido: 71 px × 44 px de base). Haste segue com 1,8 pt.
  - Bolhas: `edgecolors="white"`, `linewidths=2.0`, `zorder=ZORDER_BOLHA`
    (antes `"none"`/0/3).
  - Nomes: `path_effects=[withStroke(linewidth=3, foreground="white")]`,
    `zorder=ZORDER_NOME`.
  - `matplotlib.rcParams["svg.hashsalt"] = "pathway-mapa-percepcao"` — ver
    **riscos 1**. Mudança fora da lista do brief, necessária para o critério 2.
  - Comentários de geometria, do título e das camadas atualizados.
  - Nenhuma mudança de dados, textos, ids, cores, título, fontes ou validação.
- `saida/`: os 5 PNG e 5 SVG regravados (mesmos 10 nomes, nenhum arquivo novo
  ou removido).
- `briefs/2026-11-28-pth-t005-relatorio.md` (este arquivo).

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

# medidas geométricas (fontes, caixas, título, bbox de tinta)
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t005.py

# pontas: pixels escuros em 12x12 e comprimento da seta
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_pontas.py

# posições efetivas (inalteradas)
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\posicoes_t005.py

# estado e commit
git status --short
git diff -- src/mapa_percepcao.py
git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "fix(pathway-mapa): eixos acima das bolhas, contorno e halo; título com folga" -- <caminhos>
```

Observação de ambiente: o shell exporta `PYTHONPATH` de outro Python; nas
medições usei `$env:PYTHONPATH=""`. O gerador sanitiza `sys.path` sozinho.

## evidencia

### 1. Geração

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
**864×576 pt** e continuam sem `<dc:date>`.

### 2. Determinismo (duas execuções seguidas)

```
IDENTICOS entre as 2 execucoes (5 PNG + 5 SVG)
10AB2D7FB2608FEA022C770A0EA5720E  01-qualidade-preco.png
D6C4B8821C760E349FFC03AFD79AA6C3  01-qualidade-preco.svg
96E30F1A550ECA72A266CFD7378F8BB4  02-funcionalidade-preco.png
498D3A335AD67509EE420080CA009D40  02-funcionalidade-preco.svg
050250D936178791F7534A383464C4DA  03-preco-seguranca.png
E2665E4718F6E5D6C91609BF93CE37EA  03-preco-seguranca.svg
399EA54331E83C881EEB7F2B9FA79645  04-utilidade-funcoes.png
9CEF3C9015271F284D8F20AD5E6D729E  04-utilidade-funcoes.svg
CC96C86C74ECBE305AC166E9EBE535F7  05-visual-desempenho.png
906923BF2FE3394591C6B6325E60149C  05-visual-desempenho.svg
```

Sem o `svg.hashsalt` fixo o critério **falhava**: os SVGs saíam com ids de
marcador diferentes a cada processo (`id="md4762a76f9"` × `id="m38f2d8f97a"`),
com o resto do arquivo idêntico. Fixado o salt, o md5 fecha nas 10 saídas.

### 3. As 20 pontas com tinta preta

Caixa de 12×12 px centrada na ponta (`x, y` em pixels do PNG, origem no canto
superior esquerdo); conta pixels com `r,g,b < 80`. Comprimento = base da seta
até o primeiro pixel escuro da ponta; largura = extensão escura na base.

| mapa | ponta | x | y | escuros 12×12 | comprimento (px) | base (px) |
|---|---|---|---|---|---|---|
| 01 | esquerda | 680 | 790 | 8 | 71 | 44 |
| 01 | direita | 1720 | 790 | 8 | 71 | 44 |
| 01 | baixo | 1200 | 1310 | 8 | 71 | 44 |
| 01 | topo | 1200 | 270 | 8 | 71 | 44 |
| 02 | esquerda | 680 | 790 | 8 | 71 | 44 |
| 02 | direita | 1720 | 790 | 8 | 71 | 44 |
| 02 | baixo | 1200 | 1310 | 8 | 71 | 44 |
| 02 | topo | 1200 | 270 | 8 | 71 | 44 |
| 03 | esquerda | 680 | 790 | 8 | 71 | 44 |
| 03 | direita | 1720 | 790 | 8 | 71 | 44 |
| 03 | baixo | 1200 | 1310 | 8 | 71 | 44 |
| 03 | topo | 1200 | 270 | 8 | 71 | 44 |
| 04 | esquerda | 680 | 790 | 8 | 71 | 44 |
| 04 | direita | 1720 | 790 | 8 | 71 | 44 |
| 04 | baixo | 1200 | 1310 | 8 | 71 | 44 |
| 04 | topo | 1200 | 270 | 8 | 71 | 44 |
| 05 | esquerda | 680 | 790 | 8 | 71 | 44 |
| 05 | direita | 1720 | 790 | 8 | 71 | 44 |
| 05 | baixo | 1200 | 1310 | 8 | 71 | 44 |
| 05 | topo | 1200 | 270 | 8 | 71 | 44 |

**20/20 pontas com tinta preta** (8 px cada). As duas que a T-PTH-005 apontou
como ausentes (`02` direita e `03` esquerda, ambas sob o lilás do MitAi) agora
têm o mesmo resultado das demais. O brief fala em "16 pontas (4 por mapa ×
5 mapas)"; 4 × 5 = **20**, e as 20 estão na tabela e passam.

Comprimento da ponta: 71 px = **6,8%** do eixo de 1040 px (alvo 65–75 px;
gabarito citado em ~7%). Antes: 44 px (4%).

### 4. Folga bolha × título e margem inferior

Fundo da bolha mais baixa = `centro_y − 104`; topo do título = `y1` da caixa
`get_window_extent()`; rodapé = `y0` da mesma caixa, em relação à borda
inferior do canvas (1600 px).

| mapa | base do quadrado (px) | raio (px) | fundo da bolha (px) | topo do título (px) | folga (px) | rodapé do título (px) |
|---|---|---|---|---|---|---|
| 01-qualidade-preco | 1310 | 104 | 186 | 130 | **56,00** | **71,7** |
| 02-funcionalidade-preco | 1310 | 104 | 186 | 130 | **56,00** | **71,7** |
| 03-preco-seguranca | 1310 | 104 | 706 | 130 | **576,00** | **71,7** |
| 04-utilidade-funcoes | 1310 | 104 | 498 | 130 | **368,00** | **71,7** |
| 05-visual-desempenho | 1310 | 104 | 914 | 130 | **784,00** | **71,7** |

Todas as folgas ≥ 50 px (mínimo 56, na T-PTH-004 era 10 px) e o rodapé do
título ≥ 60 px. Medido na tinta do PNG, a menor margem inferior é **73 px**
(linha do texto, sem o espaço de descendente). Topo do quadrado: **270 px**
(≥ 150).

### 5. Rótulos legíveis (mesma tabela da T-PTH-004)

- (a) menor separação entre caixas de nome (positivo = sem cruzamento);
- (b) folga = raio − (distância do centro à caixa + meia diagonal); ≥ 0 = nome
  dentro da bolha;
- (c) folga = distância do centro da bolha à caixa do polo − (raio + 4 px);
  > 0 = bolha não cobre o rótulo.

| mapa | (a) nomes (px) | (b) nome na bolha (px) | (c) bolha × polo (px) |
|---|---|---|---|
| 01-qualidade-preco | 158,5 | 23,22 | 85,18 |
| 02-funcionalidade-preco | 406,8 | 23,22 | 4,32 |
| 03-preco-seguranca | 108,1 | 4,04 | 4,32 |
| 04-utilidade-funcoes | 210,9 | 23,22 | 4,32 |
| 05-visual-desempenho | 79,9 | 4,04 | 179,88 |

Nenhuma interseção de nome com nome; todos os nomes dentro da própria bolha;
nenhuma bolha alcança rótulo de polo (4,32 px é a menor folga — o rótulo começa
8,3 px além da ponta e a bolha termina na ponta).

### 6. Bbox de conteúdo não-branco (px) e posições

| mapa | bbox (x0,y0)-(x1,y1) | E | D | T | B |
|---|---|---|---|---|---|
| 01-qualidade-preco | (345,226)-(2024,1526) | 345 | 375 | 226 | 73 |
| 02-funcionalidade-preco | (244,226)-(2126,1526) | 244 | 273 | 226 | 73 |
| 03-preco-seguranca | (250,226)-(2151,1526) | 250 | 248 | 226 | 73 |
| 04-utilidade-funcoes | (189,169)-(2182,1526) | 189 | 217 | 169 | 73 |
| 05-visual-desempenho | (425,226)-(1969,1526) | 425 | 430 | 226 | 73 |

Todas as margens ≥ 60 px. A menor é a inferior (73 px, rodapé do título). O
topo do `04` (169 px) é a bolha em `(10,10)`.

Posições efetivas (idênticas à T-PTH-003/T-PTH-004; nada de dados mudou):

```
01  FileFuse (8,10) -> (8,0) invertido y | Cores (6,8) -> (6,2) | MitAi (7,5) -> (7,5)
02  FileFuse (10,10) -> (10,0) invertido y | Cores (4,6) -> (4,4) | MitAi (9,5) -> (9,5)
03  FileFuse (10,8) -> (0,8) invertido x | Cores (10,9) -> (0,9) | MitAi (9,5) -> (1,5)
04  FileFuse (10,10) -> (10,10) | Cores (9,3) -> (9,3) | MitAi (7,9) -> (7,9)
05  FileFuse (9,8) -> (9,8) | Cores (6,7) -> (6,7) | MitAi (8,7) -> (8,7)
```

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
?? Pathway/MKT 120/                     (pré-existente, não deste projeto)
?? Reconhecedor de Rostos de  Imagens/  (pré-existente, não deste projeto)
```

Commit com caminhos explícitos e identidade `EXECUTOR-PTH`, mensagem
`fix(pathway-mapa): eixos acima das bolhas, contorno e halo; título com folga`.
Nada de `push`.

## nao_testado

- Comparação pixel a pixel com o gabarito: a conferência foi pelas métricas
  geométricas, pela tabela das pontas e pelo bbox.
- Abertura dos SVGs em navegador/Illustrator: validei `width`/`height`
  (864×576 pt), a presença do `stroke: #ffffff` nas bolhas e no halo dos nomes
  e a geração determinística.
- Impressão em papel/PDF: fora do escopo.
- Leitura em tela pequena: as inspeções visuais foram feitas em recortes 2× e
  em visão geral reduzida a 1200×800.

## riscos

1. **Mudança fora da lista do brief (necessária para o critério 2).** Fixei
   `svg.hashsalt`. Sem ele, o backend SVG sorteia um salt por processo e os
   ids dos marcadores mudam entre execuções — os 5 SVG saem com md5 diferente,
   o que reprova "duas execuções → md5 idêntico nos 10 arquivos". A mudança é
   só de metadado de id (o desenho não muda) e é o único jeito previsto pela
   API do Matplotlib para o SVG ser reprodutível. A T-PTH-004 relatou SVGs
   idênticos sem esse ajuste; aqui a diferença apareceu já na primeira
   comparação (só as linhas `id=`/`xlink:href` divergiam).
2. **Fresta rótulo de polo × ponta continua ~8 px.** O item 6 do contexto
   lista "rótulos de polo a ~9 px da ponta", mas §2 não inclui mover o rótulo;
   mantive `1.008`/`-0.008` como estava. No gabarito a fresta equivale a
   ~30 px na escala de 1040 px. Se o gestor quiser, é uma linha (ex.: 1.024).
   Não mexi para não ampliar o escopo de "MUDANÇAS EXATAS".
3. **Folga bolha × polo = 4,32 px** nos mapas `02`, `03` e `04` (era 4,80 px).
   Passa (> 0, sem cobrir o rótulo), mas é o ponto mais apertado do conjunto e
   cai junto com a escala. Aumentar a fresta (risco 2) também alivia este item.
4. **O brief cita "16 pontas (4 por mapa × 5 mapas)".** 4 × 5 = 20; medi e
   reportei as 20. Se o número "16" tiver outro significado, o critério precisa
   ser redefinido.
5. **A bolha do MitAi em `02` tangencia a ponta direita** (centro em x=9,
   raio 104, ponta em x=10). Com o eixo acima da bolha a seta aparece, e o
   pixel da ponta é preto (8 px escuros), mas não há folga horizontal: se o
   raio voltar a crescer, a ponta é coberta de novo.
6. **`AGENTS.md` ainda diz "PNG (2400×1800)"** na regra 5 (pré-existente; o
   brief proíbe alterar `AGENTS.md`). Decisão do gestor.
7. `git diff --check` acusa espaços no fim de linhas dos SVG gerados pelo
   Matplotlib (paths multilinha), como nas tarefas anteriores. Característica
   do gerador; `src/mapa_percepcao.py` passa limpo.

## proximo_passo

1. Gestor mede o commit com a identidade `GESTOR-PTH` e ratifica (ou não) o
   `svg.hashsalt` e a manutenção da fresta de ~8 px dos rótulos de polo.
2. Marlon valida as 5 imagens: as 4 pontas aparecem, as bolhas de `03` e `05`
   não parecem mais cortadas e o título respira.
3. Se o gestor quiser a fresta do gabarito, uma linha em `definicoes_polos`
   (1.008 → ~1.024) e outra rodada curta de medição.
4. Atualizar `AGENTS.md` (regra 5: 2400×1600) numa tarefa de documentação.

## Onde está registrado

- Brief: `briefs/2026-11-28-pth-t005-setas-e-contorno.md`
- Este relatório: `briefs/2026-11-28-pth-t005-relatorio.md`
- Código: `src/mapa_percepcao.py`
- Saídas: `saida/01-qualidade-preco.*` … `saida/05-visual-desempenho.*`
- Medições: `C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t005.py`,
  `medir_pontas.py`, `posicoes_t005.py`
- Histórico: `git log --oneline -- Pathway/Mapa-de-Percepcao`
