# Relatório — T-PTH-008 · mapa da S03 com Tech Finder, Claude e Repomix

**Data:** 2026-11-29 · **Executor:** OpenCode · **Brief:**
`briefs/2026-11-29-pth-t008-mapa-techfinder.md`
**Commit desta tarefa:** `ae83006` — `feat(pathway-mapa): conjunto S03 com Tech
Finder, Claude e Repomix (utilidade gratuita x funções pagas)`, assinado por
`EXECUTOR-PTH <pth@2gestor.local>`.

## RESULTADO

`CONCLUÍDO` — o conjunto novo `conjuntos/2026-11-29-techfinder-claude-repomix/`
tem **um mapa só**, com os três pontos nas notas do brief, e gera **1 PNG
2400×1600 + 1 SVG**, determinísticos (duas execuções, md5 idêntico). As posições
efetivas são exatamente `(8,9)`, `(2,10)` e `(9,9)`, sem inversão de eixo. Os
nomes ficam dentro das próprias bolhas (folga mínima **8,3 px**) e não se cruzam
(separação Tech Finder × Repomix **12,3 px**); as duas bolhas a 1 unidade têm o
contorno branco contínuo entre elas (faixa de **5–8 px**). Nenhuma bolha encosta
nas quatro pontas do eixo (folga mínima **208,0 px**) e todas as margens de
conteúdo passam de 60 px (mínimo **73 px**, no rodapé do título).

Nenhuma linha de `src/` foi alterada: os md5 do PNG e do SVG saem do gerador no
estado em que ele estava (T-PTH-006/007).

**Observação de leitura (não é falha de critério):** o nome de Tech Finder é
largo (`Tech Finder - FileFuse.exe`, 8,5 pt em duas linhas) e, como as duas bolhas
estão a 1 unidade, a ponta direita do texto fica sobre o trecho do disco azul que
o verde cobre — o traço do nome atravessa a faixa branca do contorno. O texto
continua **dentro do círculo azul** (folga 8,3 px) e **12,3 px à esquerda** do
nome Repomix; é o deslocamento máximo que o anti-colisão permite sem tirar o nome
da bolha. Detalhe em **riscos 1**.

## status

Critérios do brief §3:

| # | Critério | Situação | Medida |
|---|---|---|---|
| 1 | exit 0, imprime 2 caminhos | **atendido** | `exit=0`, PNG + SVG impressos |
| 2 | 1 PNG 2400×1600 (canto branco) + 1 SVG | **atendido** | 2 arquivos; PNG 2400×1600; 4 cantos (255,255,255); SVG 864×576 pt |
| 3 | duas execuções → md5 idêntico | **atendido** | `IDENTICOS` nos 2 arquivos |
| 4 | posições `(8,9)`, `(2,10)`, `(9,9)` | **atendido** | sem `inverter`; efetivas iguais às brutas |
| 5 | nomes dentro das bolhas, sem cruzar; contorno separa Tech × Repomix | **atendido** | folga mín. 8,3 px; separação 12,3 px; faixa branca 5–8 px |
| 6 | sem bolha nas 4 pontas; título com folga; margens ≥ 60 px | **atendido** | folga mín. 208,0 px; título 992 px abaixo das bolhas; margens 94/122/169/73 px |
| 7 | `git status --short` só com o conjunto novo | **atendido** | antes do commit: só o conjunto novo + 2 untracked antigos |
| 8 | commit assinado, caminho explícito | **atendido** | `ae83006`, 3 arquivos, `EXECUTOR-PTH` |

- Conjunto: **1 mapa**, id `01-utilidade-funcoes-pagas`, título e polos exatos do
  brief; **sem** `inverter` em nenhum eixo.
- Pontos: Tech Finder `(8,9)` `#8ED7F3`, Claude `(2,10)` `#CBA3E9`, Repomix
  `(9,9)` `#A9E5A2`.
- Bolha: diâmetro geométrico **208 px = 2,0 unidades**; contorno branco 2 pt.
- Saída: **2 arquivos**, `01-utilidade-funcoes-pagas.png` e `.svg`.

## arquivos_alterados

- `conjuntos/2026-11-29-techfinder-claude-repomix/entrada.json` (novo, UTF-8 sem
  BOM, 784 bytes): um mapa com os dados exatos do brief.
- `conjuntos/2026-11-29-techfinder-claude-repomix/saida/01-utilidade-funcoes-pagas.png`
  (novo, 2400×1600, 97.488 bytes).
- `conjuntos/2026-11-29-techfinder-claude-repomix/saida/01-utilidade-funcoes-pagas.svg`
  (novo, 864×576 pt, 76.419 bytes).
- `briefs/2026-11-29-pth-t008-relatorio.md` (este arquivo; **fora do commit** de
  código — documentação é commit do gestor, conforme `AGENTS.md`).

Não tocados: `src/mapa_percepcao.py`, `conjuntos/2026-11-28-filefuse-cores-mitai/`,
`DOCS/`, `README.md`, `AGENTS.md`, `conjuntos/LEIA-ME.md` e outros projetos.

## comandos_executados

```powershell
# geração (exit 0, 2 caminhos)
$env:PYTHONPATH=""
.\.venv\Scripts\python.exe src\mapa_percepcao.py --entrada conjuntos\2026-11-29-techfinder-claude-repomix\entrada.json --saida conjuntos\2026-11-29-techfinder-claude-repomix\saida

# determinismo: hashes, nova execução, comparação
$a = Get-ChildItem conjuntos\2026-11-29-techfinder-claude-repomix\saida\* | Sort-Object Name | Get-FileHash -Algorithm MD5
.\.venv\Scripts\python.exe src\mapa_percepcao.py --entrada conjuntos\2026-11-29-techfinder-claude-repomix\entrada.json --saida conjuntos\2026-11-29-techfinder-claude-repomix\saida
$b = Get-ChildItem conjuntos\2026-11-29-techfinder-claude-repomix\saida\* | Sort-Object Name | Get-FileHash -Algorithm MD5
Compare-Object $a $b -Property Path,Hash

# medidas de posição, nomes, bolhas, pontas, margens
.\.venv\Scripts\python.exe C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t008.py

# estado e commit
git status --short
git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "feat(pathway-mapa): conjunto S03 com Tech Finder, Claude e Repomix (utilidade gratuita x funções pagas)" -- conjuntos/2026-11-29-techfinder-claude-repomix
```

Observação de ambiente: o shell exporta `PYTHONPATH` de outro Python; usei
`$env:PYTHONPATH=""` nas medições. O gerador sanitiza `sys.path` sozinho.

## evidencia

### 1. Geração e determinismo

```
conjuntos\2026-11-29-techfinder-claude-repomix\saida\01-utilidade-funcoes-pagas.png
conjuntos\2026-11-29-techfinder-claude-repomix\saida\01-utilidade-funcoes-pagas.svg
exit=0   (2 caminhos, 1 PNG + 1 SVG)
```

`saida/` tem exatamente 2 arquivos. Duas execuções seguidas:

```
IDENTICOS entre as 2 execucoes (1 PNG + 1 SVG)
6C454D8074456A2450DB64798BCFAEE6  01-utilidade-funcoes-pagas.png
B737574CA3FFCFAD136BB87061204DBC  01-utilidade-funcoes-pagas.svg
```

O PNG é 2400×1600 e os quatro cantos são `(255,255,255)`; o SVG tem
`width="864pt" height="576pt"`, `stroke: #ffffff` com `stroke-width: 2` nas
bolhas e nenhum `<dc:date>` (o `metadata={"Date": None}` do gerador).

### 2. Posições efetivas e distâncias

Sem `inverter` (as duas notas são "quanto"):

| ponto | bruto | efetivo | centro no PNG |
|---|---|---|---|
| Tech Finder - FileFuse.exe | (8,9) | **(8,9)** | (1512, 374) |
| Claude | (2,10) | **(2,10)** | (888, 270) |
| Repomix | (9,9) | **(9,9)** | (1616, 374) |

Distâncias entre centros: Tech Finder × Claude **6,083 u = 632,6 px**; Tech
Finder × Repomix **1 u = 104,0 px**; Claude × Repomix **7,071 u = 735,4 px**.
A sobreposição Tech × Repomix é a esperada (104 px < 208 px de diâmetro).

### 3. Nomes: dentro da bolha, sem cruzar, contorno branco

| ponto | linhas | fonte | caixa do nome (px) | folga até a borda da própria bolha |
|---|---|---|---|---|
| Tech Finder - FileFuse.exe | `Tech Finder -` / `FileFuse.exe` | 8,5 pt | (1420,6, 348,6)–(1568,5, 399,4) | **8,3 px** |
| Claude | `Claude` | 11,0 pt | (836,6, 254,7)–(939,4, 285,3) | 50,4 px |
| Repomix | `Repomix` | 11,0 pt | (1580,8, 358,7)–(1709,9, 389,3) | **8,3 px** |

- Folga = raio (104 px) − (distância do centro ao centro do nome + meia diagonal
  da caixa). Todos positivos: **nome inteiro dentro do próprio círculo**.
- Separação entre caixas de nome: Tech Finder × Repomix **12,3 px** (dx=12,3,
  dy=0); Tech Finder × Claude 485,3 px; Claude × Repomix 645,6 px. **Nenhum
  cruzamento** — a menor separação é positiva.
- Deslocamento anti-colisão: Tech Finder **−17,5 px** (−0,168 u) e Repomix
  **+29,4 px** (+0,282 u) no eixo x, afastando-se um do outro.
- Contorno branco entre as duas bolhas sobrepostas, varrendo a linha vertical
  entre elas (faixa branca contínua, 5–8 px): y=410 → 1516–1520; y=420 →
  1521–1525; y=430 → 1526–1531; y=440 → 1533–1538; y=450 → 1542–1548; y=460 →
  1554–1561. O branco **separa** o azul do verde em toda a altura do encontro.

### 4. Pontas do eixo, título e margens

Pontas geométricas (as mesmas da T-006): esquerda (597,790), direita (1803,790),
baixo (1200,1310), topo (1200,270). Distância da ponta à borda da bolha mais
próxima: **491,9 / 352,1 / 882,6 / 208,0 px**. O pixel exato de cada ponta é
cinza de antialias ou branco (201,201,201), (253,253,253), (255,255,255),
(217,217,217) — **nenhuma cor de bolha** em cima das setas.

- Título: bbox `y=1470..1526`, `x=255..2147`; topo das bolhas mais baixas em
  y=478 → **folga vertical 992 px**; rodapé do título a **73 px** da borda.
- Bbox de tinta do PNG: `(94,169)–(2277,1526)` → margens **E 94 / D 122 / T 169
  / B 73 px**, todas ≥ 60 px.
- O PNG não tem corte: Claude, no topo (y=10), sobe até y=169, dentro da figura.

### 5. Repositório

Antes do commit, `git status --short`:

```
?? ../MKT 120/                                (pré-existente, não deste projeto)
?? conjuntos/2026-11-29-techfinder-claude-repomix/
?? ../../Reconhecedor de Rostos de  Imagens/  (pré-existente, não deste projeto)
```

Commit com caminho explícito e identidade `EXECUTOR-PTH`:

```
[main ae83006] feat(pathway-mapa): conjunto S03 com Tech Finder, Claude e Repomix (utilidade gratuita x funções pagas)
 3 files changed, 2324 insertions(+)
 create mode 100644 .../conjuntos/2026-11-29-techfinder-claude-repomix/entrada.json
 create mode 100644 .../conjuntos/2026-11-29-techfinder-claude-repomix/saida/01-utilidade-funcoes-pagas.png
 create mode 100644 .../conjuntos/2026-11-29-techfinder-claude-repomix/saida/01-utilidade-funcoes-pagas.svg
```

Depois do commit, `git status --short` mostra só os dois diretórios untracked
antigos de outros projetos (este relatório ainda não estava no disco no momento
do `status`; ele fica untracked para o gestor commitar a documentação). Sem
`push`.

## nao_testado

- Abertura do SVG em navegador/Illustrator: validei `width`/`height` (864×576 pt),
  ausência de `<dc:date>` e o `stroke: #ffffff` de 2 pt nas bolhas; não abri o
  arquivo em aplicativo externo.
- Comparação pixel a pixel com o gabarito `briefs/refs/referencia-quadrantes.png`:
  a conferência foi por geometria, bbox e varredura de pixels, como nas tarefas
  anteriores.
- Impressão em papel/PDF e leitura em tela pequena: fora do escopo. A inspeção
  visual foi feita no PNG inteiro e num recorte 3× da região Tech × Repomix.
- O conjunto não foi comparado com os mapas arquivados da S03 antiga (o brief
  proíbe tocar no conjunto arquivado).

## riscos

1. **Nome longo sobre o contorno do vizinho (visual, critério 5 passa na
   medida).** O texto de Tech Finder (147,9 px de largura em 8,5 pt) fica dentro
   do círculo azul (folga 8,3 px), mas a metade direita cai sobre o trecho que o
   disco verde cobre e sobre a faixa branca do contorno. O nome não cruza o do
   Repomix (12,3 px de separação) e o halo mantém a leitura; ainda assim, o
   hífen final fica encostado no divisor e pode ser lido como "Tech Finder -
   Repomix". O anti-colisão já usou o deslocamento máximo que mantém o nome
   dentro da bolha (−17,5 px); com bolhas a 1 unidade e esse nome, não há
   geometria que deixe o texto inteiramente no azul visível. `src/` está fora do
   escopo desta tarefa; se o Marlon quiser, o ajuste é de dado (nome mais curto,
   ex.: `Tech Finder`) ou de regra no gerador.
2. **Claude no topo do eixo.** O centro em y=10 faz a bolha subir 104 px acima
   da ponta superior (y=270); a ponta continua livre (folga 208 px) e o topo do
   PNG tem 169 px de margem. É consequência direta da nota 10, não um erro de
   posicionamento.
3. **Nome com `.exe`.** O rótulo foi transcrito exatamente como o brief passou
   (`Tech Finder - FileFuse.exe`), por isso a quebra em duas linhas e a fonte
   menor (8,5 pt). Se a entrega da S03 pedir o nome comercial sem extensão, é
   mudança de dado do Marlon, não do gerador.
4. **Determinismo depende do `svg.hashsalt` fixo** já existente no gerador;
   confirmado nesta máquina (duas execuções, md5 idêntico). Em outra versão de
   Matplotlib o md5 pode mudar, mas o desenho não.
5. O relatório não foi incluído no commit (o brief manda commitar só
   `conjuntos/2026-11-29-techfinder-claude-repomix`); fica para o commit de
   documentação do gestor.

## proximo_passo

1. Gestor mede o commit `ae83006` e commita este relatório com a identidade
   `GESTOR-PTH`.
2. Marlon valida o PNG: os três pontos nas posições combinadas, o contorno
   branco separando Tech Finder e Repomix e o nome de Tech Finder legível.
3. Se o Marlon preferir o rótulo sem `- FileFuse.exe` (ou em uma linha), basta
   editar `entrada.json` e rodar o mesmo comando; nenhuma mudança de código.
4. Opcional para uma próxima tarefa: registrar no `conjuntos/LEIA-ME.md` a nova
   pasta na tabela (hoje ele só lista o conjunto arquivado); o brief não pediu e
   o arquivo não foi tocado.

## Onde está registrado

- Brief: `briefs/2026-11-29-pth-t008-mapa-techfinder.md`
- Este relatório: `briefs/2026-11-29-pth-t008-relatorio.md`
- Dados: `conjuntos/2026-11-29-techfinder-claude-repomix/entrada.json`
- Saídas: `conjuntos/2026-11-29-techfinder-claude-repomix/saida/01-utilidade-funcoes-pagas.{png,svg}`
- Medições: `C:\Users\Marlon\AppData\Local\Temp\opencode\medir_t008.py`
- Histórico: `git log --oneline -- Pathway/Mapa-de-Percepcao` (commit `ae83006`)
