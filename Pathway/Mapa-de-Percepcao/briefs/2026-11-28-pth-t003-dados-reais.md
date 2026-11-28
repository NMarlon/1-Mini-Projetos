# Brief — T-PTH-003 · Dados reais (5 mapas) e escala 0–10

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Depende de:** T-PTH-001 (`7f14c83`) e T-PTH-002 (`da61865`), ambos medidos.
Leia `AGENTS.md` antes. **Esta é a entrega final do Marlon: ele quer as imagens prontas.**

## 1. CONTEXTO JÁ VERIFICADO (não re-investigue)

- Gerador em `src/mapa_percepcao.py`, canvas 2400×1600, determinístico, saída em `saida/`.
- O Marlon entregou os dados reais de **3 empresas em 5 pares de atributos**. O sexto par
  ("preço vs. desempenho") **não tem notas** — não crie imagem para ele.
- Ele pediu que o desenho fique quase idêntico ao gabarito
  `briefs/refs/referencia-quadrantes.png`, **mas** as notas dele são de 0 a 10
  (10 = melhor percepção). No preço, 10 significa **preço melhor/mais acessível**
  (FileFuse é gratuito e tirou 10) — por isso o eixo de preço entra **invertido**,
  para o mapa continuar com o sentido do gabarito (topo = Preço Alto).
- Não invente nada: os nomes e números abaixo são os do Marlon.

## 2. MUDANÇAS

### 2.1 Escala 0–10
- `xlim`/`ylim` = **0..10**, `aspect` igual, cruz no ponto **(5, 5)**.
- As duas linhas de eixo (com seta nas 4 pontas) vão de 0 a 10, passando por 5.
- Rótulos dos polos: fora das pontas, como hoje (`negativo` no lado 0, `positivo` no 10).
- Validação do JSON passa a exigir `x` e `y` em **0..10**.
- A bolha fica com **diâmetro 2,0 unidades** (20% da largura do eixo — próximo do
  gabarito). Ponto em 0 ou 10 pode avançar até 1 unidade para fora do quadrado; a
  margem branca da figura (600 px por lado) comporta; `clip_on=False` como hoje.

### 2.2 Eixo invertido (preço)
- Cada eixo (`horizontal`/`vertical`) aceita o campo opcional **`"inverter": true`**.
- Com `inverter`, a posição de desenho é `10 - nota`; sem ele, é a nota.
- O JSON guarda as **notas cruas** do Marlon; só o desenho converte.
- Aceite de sanidade: no mapa `01`, FileFuse (nota 10 em preço) fica em `y=0` (base,
  "Preço Baixo"); MitAi (nota 5) fica em `y=5`.

### 2.3 Bolhas e rótulos (dados reais são próximos)
- Desenhe **todas as bolhas primeiro e todos os nomes depois** (hoje o laço desenha
  bolha+nome por ponto, e uma bolha posterior cobre o nome anterior).
- Para evitar nome em cima de nome: se o ponto tem vizinho a menos de **2,6 unidades**
  (1,3 × diâmetro), desloque o nome no sentido **oposto ao vizinho mais próximo**, em
  até **0,45 unidades**, mantendo o texto dentro da própria bolha.
- Fonte do nome continua 11 pt com redução automática até 8 pt para caber.

## 3. DADOS FINAIS — `dados/entrada.json`

Estrutura igual à atual (id, titulo, horizontal, vertical, pontos), com `inverter` nos
eixos de preço e `cor` fixa por empresa em todos os mapas:

| Empresa | Cor |
|---|---|
| FileFuse | `#8ED7F3` (azul) |
| Cores com Dicas | `#F7B99C` (salmão) |
| MitAi | `#CBA3E9` (lilás) |

**As notas são (primeiro = atributo 1 da tabela, segundo = atributo 2), sem descrição:**

| id | título | horizontal (0→10) | vertical (0→10) | notas |
|---|---|---|---|---|
| `01-qualidade-preco` | Mapa de Percepção de Qualidade vs. Preço | Qualidade Baixa / Qualidade Alta | Preço Baixo / Preço Alto, **inverter** | FileFuse 8,10 · Cores com Dicas 6,8 · MitAi 7,5 |
| `02-funcionalidade-preco` | Mapa de Percepção de Funcionalidade vs. Preço | Funcionalidade Baixa / Funcionalidade Alta | Preço Baixo / Preço Alto, **inverter** | FileFuse 10,10 · Cores com Dicas 4,6 · MitAi 9,5 |
| `03-preco-seguranca` | Mapa de Percepção de Preço vs. Segurança e Confiabilidade | Preço Baixo / Preço Alto, **inverter** | Segurança Baixa / Segurança Alta | FileFuse 10,8 · Cores com Dicas 10,9 · MitAi 9,5 |
| `04-utilidade-funcoes` | Mapa de Percepção de Utilidade Gratuita vs. Funções Pagas | Utilidade Gratuita Baixa / Utilidade Gratuita Alta | Poucas Funções Pagas / Muitas Funções Pagas | FileFuse 10,10 · Cores com Dicas 9,3 · MitAi 7,9 |
| `05-visual-desempenho` | Mapa de Percepção de Visual vs. Desempenho | Visual Fraco / Visual Forte | Desempenho Baixo / Desempenho Alto | FileFuse 9,8 · Cores com Dicas 6,7 · MitAi 8,7 |

Exemplo de um eixo invertido:

```json
"vertical": { "negativo": "Preço Baixo", "positivo": "Preço Alto", "inverter": true }
```

## 4. SAÍDA

- **Apague** os 12 arquivos antigos de `saida/` (6 PNG + 6 SVG) e grave **5 PNG + 5 SVG**
  com os novos ids (`01-qualidade-preco` … `05-visual-desempenho`).
- PNG **2400×1600**, fundo branco; SVG `864×576 pt`.

## 5. CRITÉRIO DE ACEITE (prove com comando e saída)

1. `.venv\Scripts\python.exe src\mapa_percepcao.py` → exit 0, 10 caminhos.
2. `saida/` com exatamente **5 PNG 2400×1600** (canto branco) e 5 SVG; nenhum arquivo
   antigo sobrando.
3. Duas execuções → md5 dos 5 PNG **e** dos 5 SVG idênticos (o `Date: None` do SVG já
   está no código; mantenha).
4. Para cada mapa, imprimir a posição efetiva de cada ponto (nota → posição). Conferir:
   `01` FileFuse `(8,0)`; `02` FileFuse `(10,0)`; `03` FileFuse `(0,8)` e Cores `(0,9)`;
   `04` FileFuse `(10,10)`; `05` FileFuse `(9,8)`.
5. **Rótulos legíveis:** para cada mapa, calcular as caixas de texto e provar que
   (a) nenhuma caixa de nome cruza outra (interseção > 0 px);
   (b) cada nome cabe dentro da própria bolha (distância do centro + meia diagonal da
   caixa ≤ raio);
   (c) nenhuma bolha cobre rótulo de polo (distância centro da bolha à caixa do rótulo
   > raio + 4 px). Cole a menor folga de cada mapa.
6. Bbox de conteúdo não-branco com **≥ 60 px** de margem nas 4 bordas.
7. `git status --short` sem alteração fora de `Pathway/Mapa-de-Percepcao/`.
8. Commit assinado, caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "feat(pathway-mapa): mapas finais com os dados do Marlon (5 pares, escala 0-10)" -- <caminhos>`

## 6. RELATÓRIO

`briefs/2026-11-28-pth-t003-relatorio.md` com os campos de sempre
(`RESULTADO / status / arquivos_alterados / comandos_executados / evidencia /
nao_testado / riscos / proximo_passo / Onde está registrado`).

## 7. RESTRIÇÕES

- Só `src/mapa_percepcao.py`, `dados/entrada.json` e `saida/`. **Não** altere
  `DOCS/`, `README.md`, `AGENTS.md` nem outros projetos.
- Não faça `push`; não instale nada.
- Se algo contradisser este brief, **pare e reporte**.
