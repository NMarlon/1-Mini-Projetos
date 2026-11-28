# Relatório — T-PTH-004 · corrigir colisão bolha × título

**Data:** 2026-11-28 · **Executor:** OpenCode · **Brief:**
`briefs/2026-11-28-pth-t004-corrige-titulo.md`
**Depende de:** T-PTH-003 (commit `24ec16c`), medido.
**Commit desta tarefa:** o commit que contém este arquivo
(`git log -1 --format='%H %s' -- Pathway/Mapa-de-Percepcao/briefs/2026-11-28-pth-t004-relatorio.md`),
assinado por `EXECUTOR-PTH <pth@2gestor.local>`.

## RESULTADO

`CONCLUÍDO COM UMA RESSALVA` — a área de dados passou de 6,0 para 5,5 in
(1100 px), com margens verticais iguais de 250 px. A bolha em `y=0` agora
termina **10 px acima** do topo da caixa do título nos mapas `01` e `02`
(antes invadia 42 px); nos demais a folga é de 340 px ou mais. Os 7 critérios
de aceite foram medidos e passam.

**Ressalva (desvio do brief):** a mudança literal pedida — só `LADO_IN` 6,0 →
5,5 e `FOLGA_TITULO_IN` atual (0,39) — **não** cumpre o item 3. A margem
vertical não entra nessa conta: o raio da bolha cai de 120 para 110 px e o
topo do título continua a 78 px da base, resultando em **−32 px** de folga
(medição feita em memória antes de editar o arquivo). Para atender ao critério
explícito de ≥ 10 px, subi `FOLGA_TITULO_IN` de 0,39 para **0,60 in** (120 px),
o menor valor que resolve. O rodapé do título fica em ~72 px (≥ 60 px). Como o
executor roda sem canal interativo, não foi possível consultar o gestor antes;
a decisão está registrada em `riscos` para ratificação.

## status

- Critérios 1–7 do brief: **atendidos** (o 7 depende do commit abaixo).
- Item 3: folgas de **10,00 / 10,00 / 560,00 / 340,00 / 780,00 px**.
- Nomes: todos continuam em **11 pt** (o piso de 8 pt não foi necessário).
- Desvio consciente: `FOLGA_TITULO_IN` 0,39 → 0,60 (ver RESULTADO e `riscos`).

## arquivos_alterados

- `src/mapa_percepcao.py`
  - `LADO_IN`: 6,0 → **5,5 in** (1100 px).
  - `FOLGA_BASE_IN`: 1,0 → **1,25 in**, para margens verticais iguais
    (250 px base / 250 px topo) na figura de 1600 px.
  - `FOLGA_TITULO_IN`: 0,39 → **0,60 in** (120 px). Desvio justificado no
    RESULTADO: sem ele o item 3 fica em −32 px.
  - Comentários de geometria e do título atualizados para os novos números.
  - Nenhuma mudança de dados, textos, ids, cores, título, fontes ou validação.
- `saida/`: os 5 PNG e 5 SVG regravados (mesmos 10 nomes, nenhum arquivo novo
  ou removido).
- `briefs/2026-11-28-pth-t004-relatorio.md` (este arquivo).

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

# medição de posições, caixas, bolhas, título e pixels
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t004.py

# estado e commit
git status --short
git diff -- src/mapa_percepcao.py
git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "style(pathway-mapa): área de dados 5,5 in — bolha não toca mais o título" -- <caminhos>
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

### 2. Arquivos de saída e determinismo

`saida/` tem exatamente 10 arquivos (5 PNG + 5 SVG). Os 5 PNG são
**2400×1600**; os 5 SVG são **864×576 pt**.

Duas execuções seguidas:

```
IDENTICOS entre as 2 execucoes (5 PNG + 5 SVG)
B34262245A585345D7F0A9070278C9E6  01-qualidade-preco.png
D44F2D4354498DBC89788AA0ED44AA59  01-qualidade-preco.svg
82CDE7496A0662DB509212EBD3301321  02-funcionalidade-preco.png
89461F806D56678C28E97712D7FC09C2  02-funcionalidade-preco.svg
EDD3CFBD407D376E5EC4AB3D6B750CFA  03-preco-seguranca.png
C1AA354BADBF6EE8AA7C1BAE26F20039  03-preco-seguranca.svg
749BEA2DDE7F9277C1739388F4938DC2  04-utilidade-funcoes.png
7A700A3849A9AA021D8C1E9505E739C9  04-utilidade-funcoes.svg
431E28ACAD56D87B637701F9654492C6  05-visual-desempenho.png
0AA717E461CFF26208027DBA320E0738  05-visual-desempenho.svg
```

O SVG continua sem `<dc:date>`.

### 3. Bolha × caixa do título (item 3)

Medição no canvas a 200 dpi: fundo da bolha mais baixa = `centro_y − raio`;
topo do título = `y1` da caixa `get_window_extent()`. Folga = fundo − topo.

| mapa | base do quadrado (px) | raio (px) | fundo da bolha (px) | topo do título (px) | folga (px) |
|---|---|---|---|---|---|
| 01-qualidade-preco | 250 | 110 | 140 | 130 | **10,00** |
| 02-funcionalidade-preco | 250 | 110 | 140 | 130 | **10,00** |
| 03-preco-seguranca | 250 | 110 | 690 | 130 | **560,00** |
| 04-utilidade-funcoes | 250 | 110 | 470 | 130 | **340,00** |
| 05-visual-desempenho | 250 | 110 | 910 | 130 | **780,00** |

Todas as folgas ≥ 10 px. Comparação com a T-PTH-003: em `01`/`02` era
**−42 px** (bolha de 120 px sobre um título a 78 px da base); agora é **+10 px**
(bolha de 110 px sobre um título a 120 px da base).

### 4. Rótulos legíveis (mesma tabela da T-PTH-003)

- (a) menor separação entre caixas de nome (positivo = sem cruzamento);
- (b) folga = raio − (distância do centro à caixa + meia diagonal); ≥ 0 = nome
  dentro da bolha;
- (c) folga = distância do centro da bolha à caixa do polo − (raio + 4 px);
  > 0 = bolha não cobre o rótulo.

| mapa | (a) nomes (px) | (b) nome na bolha (px) | (c) bolha × polo (px) |
|---|---|---|---|
| 01-qualidade-preco | 167,3 | 20,64 | 97,18 |
| 02-funcionalidade-preco | 428,8 | 20,64 | 4,80 |
| 03-preco-seguranca | 114,2 | 4,52 | 4,80 |
| 04-utilidade-funcoes | 228,9 | 20,64 | 4,80 |
| 05-visual-desempenho | 79,8 | 4,52 | 191,17 |

Nenhuma interseção de nome com nome; todos os nomes dentro da própria bolha;
nenhuma bolha alcança rótulo de polo. Todos os nomes foram desenhados em
**11 pt** (nenhum precisou reduzir). Os números caíram ~8% em relação à
T-PTH-003 porque a escala (px por unidade) caiu de 120 para 110 px.

### 5. Bbox de conteúdo não-branco (px)

| mapa | bbox (x0,y0)-(x1,y1) | E | D | T | B |
|---|---|---|---|---|---|
| 01-qualidade-preco | (315,205)-(2055,1526) | 315 | 344 | 205 | 73 |
| 02-funcionalidade-preco | (214,205)-(2157,1526) | 214 | 242 | 205 | 73 |
| 03-preco-seguranca | (250,205)-(2151,1526) | 250 | 248 | 205 | 73 |
| 04-utilidade-funcoes | (158,140)-(2213,1526) | 158 | 186 | 140 | 73 |
| 05-visual-desempenho | (395,205)-(2000,1526) | 395 | 399 | 205 | 73 |

Todas as margens ≥ 60 px. A menor é a inferior (73 px, rodapé do título em
todos). O topo do `04` (140 px) é a bolha em `(10,10)`.

### 6. Posição efetiva de cada ponto (inalterada)

```
01  FileFuse (8,10) -> (8,0) invertido y | Cores (6,8) -> (6,2) | MitAi (7,5) -> (7,5)
02  FileFuse (10,10) -> (10,0) invertido y | Cores (4,6) -> (4,4) | MitAi (9,5) -> (9,5)
03  FileFuse (10,8) -> (0,8) invertido x | Cores (10,9) -> (0,9) | MitAi (9,5) -> (1,5)
04  FileFuse (10,10) -> (10,10) | Cores (9,3) -> (9,3) | MitAi (7,9) -> (7,9)
05  FileFuse (9,8) -> (9,8) | Cores (6,7) -> (6,7) | MitAi (8,7) -> (8,7)
```

Idêntica à tabela da T-PTH-003; nenhum dado foi tocado.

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
`style(pathway-mapa): área de dados 5,5 in — bolha não toca mais o título`.
Nada de `push`.

## nao_testado

- Comparação pixel a pixel com o gabarito: a conferência foi pelas métricas
  geométricas e pelo bbox.
- Abertura dos SVGs em navegador/Illustrator: validei `width`/`height`
  (864×576 pt) e a geração determinística.
- Impressão em papel/PDF: fora do escopo.

## riscos

1. **Desvio do brief (requer ratificação).** `FOLGA_TITULO_IN` foi de 0,39
   para 0,60 in. O brief mandava manter o valor atual, mas com 0,39 o item 3
   reprova (−32 px): 0,39 in = 78 px e o raio da bolha é 110 px. Não havia
   outro parâmetro de geometria livre dentro do brief que resolvesse (o raio
   vem de 2,0 unidades × 5,5 in; o título é 20 pt; a margem vertical não afeta
   a distância relativa). Se o gestor preferir manter 0,39, o item 3 precisa
   ser rebaixado ou o quadrado reduzido a ~3,4 in.
2. **Rodapé com pouca sobra.** A margem inferior é 73 px (era 65 px na
   T-PTH-003; o título ficou 42 px mais abaixo da base). Passa do critério
   ≥ 60, mas sobra pouca folga se o título mudar de tamanho ou de texto.
3. **Folga bolha × polo = 4,80 px** nos mapas `02`, `03` e `04` (era 5,60 px
   na T-PTH-003; caiu junto com a escala). Passa do critério (> 4 px), mas é o
   ponto mais apertado do conjunto.
4. **`AGENTS.md` ainda diz “PNG (2400×1800)”** na regra 5 (pré-existente; o
   brief proíbe alterar `AGENTS.md`). Decisão do gestor.
5. `git diff --check` acusa espaços no fim de linhas dos SVG gerados pelo
   Matplotlib (paths multilinha), como na T-PTH-003. Característica do gerador.

## proximo_passo

1. Gestor ratifica (ou não) a `FOLGA_TITULO_IN` = 0,60 in e mede o commit com
   a identidade `GESTOR-PTH`.
2. Se 0,60 for aprovado, atualizar a regra 5 de `AGENTS.md` para 2400×1600 e
   registrar a folga do título como parâmetro do layout.
3. Marlon valida as 5 imagens; o encontro bolha/título em `01`/`02` está
   eliminado por 10 px.
4. Se o sexto par (preço vs. desempenho) receber notas, basta acrescentar o
   mapa em `dados/entrada.json` e rodar o gerador.

## Onde está registrado

- Brief: `briefs/2026-11-28-pth-t004-corrige-titulo.md`
- Este relatório: `briefs/2026-11-28-pth-t004-relatorio.md`
- Código: `src/mapa_percepcao.py`
- Saídas: `saida/01-qualidade-preco.*` … `saida/05-visual-desempenho.*`
- Histórico: `git log --oneline -- Pathway/Mapa-de-Percepcao`
