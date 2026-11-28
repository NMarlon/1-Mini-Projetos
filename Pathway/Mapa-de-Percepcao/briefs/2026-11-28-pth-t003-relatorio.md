# Relatório — T-PTH-003 · Dados reais (5 mapas) e escala 0–10

**Data:** 2026-11-28 · **Executor:** OpenCode · **Brief:**
`briefs/2026-11-28-pth-t003-dados-reais.md`
**Depende de:** T-PTH-001 (commit `7f14c83`) e T-PTH-002 (commit `da61865`).
**Commit desta tarefa:** o commit que contém este arquivo
(`git log -1 --format='%H %s' -- Pathway/Mapa-de-Percepcao/briefs/2026-11-28-pth-t003-relatorio.md`),
assinado por `EXECUTOR-PTH <pth@2gestor.local>`.

## RESULTADO

`CONCLUÍDO` — os 5 pares com notas do Marlon viraram 5 PNG 2400×1600 e 5 SVG
864×576 pt. A escala passou a 0..10 com cruz em (5,5), o eixo de preço é
desenhado invertido (nota crua no JSON), as bolhas têm 2,0 unidades de
diâmetro e todos os nomes são desenhados depois de todas as bolhas. Os 12
arquivos antigos de `saida/` foram removidos. Os 8 critérios de aceite foram
medidos e passam (evidências abaixo).

## status

- Critérios 1–8 do brief: **atendidos**.
- Nomes: todos couberam em **11 pt**; o piso de 8 pt existe como salvaguarda e
  não foi necessário.
- Ponto de atenção visual: nos mapas `01` e `02` a bolha em `y=0` invade a
  faixa do título (overhang permitido de 1 unidade). O título é desenhado em
  `zorder=5`, acima da bolha, e continua legível; ver `riscos`.

## arquivos_alterados

- `src/mapa_percepcao.py`
  - `EIXO_MIN = 0`, `EIXO_MAX = 10`, `EIXO_CENTRO = 5`: `xlim`/`ylim` 0..10 e
    setas de 0 a 10 passando pelo centro.
  - `DIAMETRO_UNIDADES`: 4,6 → **2,0** (20% do eixo; 240 px de diâmetro).
  - `TAM_NOME_MIN = 8`: redução automática do nome para até 8 pt.
  - `_posicao_efetiva()`: aplica `inverter` por eixo (`10 - nota`) só no
    desenho; o JSON continua com as notas cruas.
  - Validação: `x`/`y` agora em **0..10**; `inverter`, quando presente, tem de
    ser booleano.
  - `_layout_rotulos()`: calcula o vizinho mais próximo; com distância < 2,6
    unidades desloca o nome no sentido oposto, até 0,45 unidade e sem sair da
    bolha (folga de 0,08 unidade para a caixa real do texto).
  - `_construir()`: separa a montagem da figura do `savefig` e devolve os
    artistas usados na medição. Bolhas primeiro, nomes depois.
  - Rótulos dos polos horizontais afastados de 0,004 para 0,008 do eixo (dão
    folga à bolha que encosta na ponta); verticais idem.
  - Título: `FOLGA_TITULO_IN` 0,34 → **0,39** (78 px sob a base, ~65 px de
    margem inferior).
- `dados/entrada.json`: substituído pelos 5 mapas e notas do Marlon, com
  `inverter: true` nos eixos de preço e cor fixa por empresa
  (`#8ED7F3`, `#F7B99C`, `#CBA3E9`). O sexto par (preço vs. desempenho) não
  foi criado.
- `saida/`: removidos os 12 arquivos antigos (`01-preco-qualidade`,
  `02-funcionalidade-preco`, `03-preco-desempenho`, `04-preco-seguranca`,
  `05-utilidade-funcoes`, `06-visual-desempenho`, PNG+SVG) e gravados
  5 PNG + 5 SVG novos. O id `02-funcionalidade-preco` coincide com um nome
  antigo, então o Git mostra esse par como modificado; os demais antigos
  aparecem como removidos.
- `briefs/2026-11-28-pth-t003-relatorio.md` (este arquivo).

Não tocados: `DOCS/`, `README.md`, `AGENTS.md`, outros projetos.

## comandos_executados

```powershell
# geração (exit 0, 10 caminhos)
.venv\Scripts\python.exe src\mapa_percepcao.py

# determinismo: duas execuções + MD5 dos 5 PNG e dos 5 SVG
.venv\Scripts\python.exe src\mapa_percepcao.py
$a = Get-ChildItem saida\*.png, saida\*.svg | Sort-Object Name | Get-FileHash -Algorithm MD5
.venv\Scripts\python.exe src\mapa_percepcao.py
$b = Get-ChildItem saida\*.png, saida\*.svg | Sort-Object Name | Get-FileHash -Algorithm MD5
Compare-Object $a $b -Property Path,Hash

# medição de posições, caixas de texto, bolhas, polos e pixels
.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t003.py

# validação de erros (x=11 e inverter não booleano)
.venv\Scripts\python.exe -c "<script temporário com _carregar>"

# estado do repositório
git status --short
git diff --check -- Pathway/Mapa-de-Percepcao
```

Observação de ambiente: o shell exporta `PYTHONPATH` de outro Python; nas
medições usei `$env:PYTHONPATH=""`. O gerador sanitiza `sys.path` sozinho e roda
sem esse ajuste.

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

### 2. Arquivos de saída

`saida/` tem exatamente 10 arquivos (5 PNG + 5 SVG), nenhum antigo sobrando.

| mapa | PNG | canto (0,0) | SVG |
|---|---|---|---|
| 01-qualidade-preco | 2400×1600 | (255,255,255) | 864×576 pt |
| 02-funcionalidade-preco | 2400×1600 | (255,255,255) | 864×576 pt |
| 03-preco-seguranca | 2400×1600 | (255,255,255) | 864×576 pt |
| 04-utilidade-funcoes | 2400×1600 | (255,255,255) | 864×576 pt |
| 05-visual-desempenho | 2400×1600 | (255,255,255) | 864×576 pt |

O SVG continua sem `<dc:date>` (`metadata={"Date": None}`).

### 3. Determinismo (duas execuções seguidas)

```
IDENTICOS entre as 2 execucoes (5 PNG + 5 SVG)
50D27161B3294FA0DD193FA403A1B028  01-qualidade-preco.png
0AE41B1D6C52485C95CC0F09FD097119  01-qualidade-preco.svg
2520F890236A5CF16B7ED481E5C8FD1C  02-funcionalidade-preco.png
17356B8A734673EDFAE3973C7B4313A2  02-funcionalidade-preco.svg
8AF4801C7A11EBF5EAFC34967C27BA72  03-preco-seguranca.png
1AF9423E8A649FF02867652EB6AAEAF5  03-preco-seguranca.svg
65C6815FB7218B6206AC6E46DA036377  04-utilidade-funcoes.png
76FE7A3CFD4373482F0085E9FBE83081  04-utilidade-funcoes.svg
1660B0306A7A4198FB932630D7EB048B  05-visual-desempenho.png
0A4D07351E62838BE992255DBB5F16B3  05-visual-desempenho.svg
```

### 4. Posição efetiva de cada ponto (nota → desenho)

```
01  FileFuse (8,10) -> (8,0) invertido y | Cores (6,8) -> (6,2) | MitAi (7,5) -> (7,5)
02  FileFuse (10,10) -> (10,0) invertido y | Cores (4,6) -> (4,4) | MitAi (9,5) -> (9,5)
03  FileFuse (10,8) -> (0,8) invertido x | Cores (10,9) -> (0,9) | MitAi (9,5) -> (1,5)
04  FileFuse (10,10) -> (10,10) | Cores (9,3) -> (9,3) | MitAi (7,9) -> (7,9)
05  FileFuse (9,8) -> (9,8) | Cores (6,7) -> (6,7) | MitAi (8,7) -> (8,7)
```

Conferência pedida: `01` FileFuse `(8,0)`; `02` FileFuse `(10,0)`; `03`
FileFuse `(0,8)` e Cores `(0,9)`; `04` FileFuse `(10,10)`; `05` FileFuse
`(9,8)`.

### 5. Rótulos legíveis

Medição feita no canvas a 200 dpi: raio da bolha = 120,0 px; caixas de texto
obtidas com `get_window_extent()`.

- (a) menor separação entre caixas de nome (positivo = sem cruzamento);
- (b) folga = raio − (distância do centro à caixa + meia diagonal); ≥ 0 = nome
  dentro da bolha;
- (c) folga = distância do centro da bolha à caixa do polo − (raio + 4 px);
  > 0 = bolha não cobre o rótulo.

| mapa | (a) nomes (px) | (b) nome na bolha (px) | (c) bolha × polo (px) |
|---|---|---|---|
| 01-qualidade-preco | 187,3 | 30,64 | 117,19 |
| 02-funcionalidade-preco | 478,8 | 30,64 | 5,60 |
| 03-preco-seguranca | 142,6 | 5,32 | 5,60 |
| 04-utilidade-funcoes | 258,9 | 30,64 | 6,57 |
| 05-visual-desempenho | 105,8 | 5,32 | 210,01 |

Nenhuma interseção de nome com nome; todos os nomes dentro da própria bolha;
nenhuma bolha alcança rótulo de polo.

### 6. Bbox de conteúdo não-branco (px)

| mapa | bbox (x0,y0)-(x1,y1) | E | D | T | B |
|---|---|---|---|---|---|
| 01-qualidade-preco | (264,154)-(2106,1534) | 264 | 293 | 154 | 65 |
| 02-funcionalidade-preco | (163,154)-(2208,1534) | 163 | 191 | 154 | 65 |
| 03-preco-seguranca | (250,154)-(2151,1534) | 250 | 248 | 154 | 65 |
| 04-utilidade-funcoes | (107,80)-(2264,1534) | 107 | 135 | 80 | 65 |
| 05-visual-desempenho | (344,154)-(2051,1534) | 344 | 348 | 154 | 65 |

Todas as margens ≥ 60 px. O topo do `04` (80 px) é a bolha em `(10,10)`; a
margem inferior de 65 px é o título em todos.

### 7. Validação

```
x=11 -> mapas[0].pontos[0].x fora de 0..10: 11
inverter=texto -> mapas[0].vertical.inverter deve ser booleano
```

### 8. Repositório

Antes do commit (`git status --short`):

```
 M Pathway/Mapa-de-Percepcao/dados/entrada.json
 D Pathway/Mapa-de-Percepcao/saida/01-preco-qualidade.png
 D Pathway/Mapa-de-Percepcao/saida/01-preco-qualidade.svg
 M Pathway/Mapa-de-Percepcao/saida/02-funcionalidade-preco.png
 M Pathway/Mapa-de-Percepcao/saida/02-funcionalidade-preco.svg
 D Pathway/Mapa-de-Percepcao/saida/03-preco-desempenho.png
 ...
 M Pathway/Mapa-de-Percepcao/src/mapa_percepcao.py
?? Pathway/Mapa-de-Percepcao/saida/01-qualidade-preco.png
...
?? "Pathway/MKT 120/"                     (pré-existente, não deste projeto)
?? "Reconhecedor de Rostos de  Imagens/"  (pré-existente, não deste projeto)
```

Nada alterado fora de `Pathway/Mapa-de-Percepcao/`. As duas pastas não
rastreadas já existiam antes da tarefa e não foram tocadas nem commitadas.

## nao_testado

- Comparação pixel a pixel com o gabarito: a conferência foi visual e pelas
  métricas de posição, caixas e margens.
- Abertura dos SVGs em navegador/Illustrator: validei `width`/`height`
  (864×576 pt) e a geração determinística.
- Impressão em papel/PDF: fora do escopo.

## riscos

1. **Título × bolha em `01` e `02`.** O ponto em `y=0` tem bolha de raio 120 px
   e o título começa a 122 px do rodapé, então a bolha entra ~42 px na faixa do
   título. O título é desenhado por cima (`zorder=5`) e permanece legível; as
   alternativas (clipe/bolha menor, quadrado menor ou título menor) contrariam
   o brief ou o layout aprovado no T-PTH-002. Fica registrado para o gestor.
2. **`AGENTS.md` ainda diz “PNG (2400×1800)”** na regra 5. O brief manda alterar
   só `src/`, `dados/` e `saida/`, então não mexi; é documentação para o gestor.
3. **Folga mínima bolha × polo = 5,60 px** (mapas `02` e `03`). Passa do
   critério (> 4 px), mas é o ponto mais apertado do conjunto; novos rótulos de
   polo mais longos ou bolhas maiores exigiriam revisar o afastamento.
4. `git diff --check` acusa espaços no fim de linhas dos SVG gerados pelo
   Matplotlib (paths multilinha). É característica do gerador; editar à mão
   quebraria o determinismo e a próxima execução desfaria.

## proximo_passo

1. Gestor mede este relatório e o commit com a identidade `GESTOR-PTH`.
2. Atualizar a regra 5 de `AGENTS.md` para 2400×1600 (decisão do gestor).
3. Marlon valida as 5 imagens; se quiser eliminar o encontro bolha/título em
   `01`/`02`, decidir entre reduzir o quadrado ou aceitar a bolha recortada.
4. Se o sexto par (preço vs. desempenho) receber notas, basta acrescentar o
   mapa em `dados/entrada.json` e rodar o gerador.

## Onde está registrado

- Brief: `briefs/2026-11-28-pth-t003-dados-reais.md`
- Este relatório: `briefs/2026-11-28-pth-t003-relatorio.md`
- Código: `src/mapa_percepcao.py`
- Dados: `dados/entrada.json`
- Saídas: `saida/01-qualidade-preco.*` … `saida/05-visual-desempenho.*`
- Histórico: `git log --oneline -- Pathway/Mapa-de-Percepcao`
