# Criação de Imagens para Slides — estado

**Estado:** 2026-12-10 15:10 · rota gratuita FLUX.1 Kontext em uso; slide 6 pronto,
slides 7–10 aguardando o reset da cota anônima do ZeroGPU (2 min/dia = 2 chamadas/dia).

## Rota gratuita FLUX.1 Kontext (10/12, tarde)

- Brief: `briefs/2026-12-10-imagens-slides-v2.md`.
- Script: `scripts/gerar_imagens.py` (um arquivo; prompts literais do brief,
  recorte central + LANCZOS, `--apenas N`, contato 1600 px, 3 tentativas com 60 s,
  imprime `imagens/slideNN.png WxH`). Testado: dimensões e contato conferidos.
- Space: `black-forest-labs/FLUX.1-Kontext-dev`, `/infer`, anônimo.
- **Cota medida (docs oficiais):** anônimo = 2 min de GPU/dia; cada chamada reserva
  60 s; reset 24 h após o primeiro uso do dia. Já consumidas 2 chamadas hoje
  (teste do Hermes + slide 6) → `You have exceeded your ZeroGPU runs limit`.
- **Slide 6 entregue:** `imagens/slide06.png` 810×1698, rosto inteiro, sem texto,
  sem marca d'água, 46,8 s.
- **Pendentes:** 7, 8, 9 e 10 (precisam de ~2 dias de cota anônima, 2 por dia).
- **Retomada:** `scripts/retomar_pendentes.ps1` gera até 2 slides faltantes por
  execução; automação `Retomar slides 7-10 (cota ZeroGPU)` (a cada 6 h, expira em
  4 dias) chama esse script. Sem token HF não há como acelerar pela via gratuita.

```text
Estado anterior (manhã de 10/12): vãos medidos; geração bloqueada por falta de
crédito nas APIs (DeepSeek sem imagem, Gemini 402, OpenRouter 0, Pollinations
descartado). Essas rotas seguem pagas/descartadas.
```

Projeto pedido pelo Marlon em 10/12: gerar imagens para os slides 6 a 10 da
apresentação Pathway, na proporção exata dos vãos já reservados no deck, sem
cobrir texto.

## Fonte

- Deck: https://docs.google.com/presentation/d/1KHV13GQelEh-NBdXCYiLDoH1Z2bwnfReJfR9luRIl2A
- Export usado para medir (somente leitura): `/export/pptx` (7,6 MB) e `/export/pdf`.
- Renders das 12 páginas em `_referencia/slide01..12.png`; mídias originais do
  pacote copiadas para `_referencia/image1.jpg`, `image2.png`, `image3.jpg`, `image8.png`.
- Retrato de referência do Marlon (anexo de 10/12):
  `%LOCALAPPDATA%/hermes/profiles/manager-developer-hermes/cache/documents/native-inputs/fd4662a6.../dashboard_20261210_131147_07c2279f_Marlon_Profissional_Colorful_tie_4f4b51.jpg`

## Medido no arquivo (não é inferência)

Slide 16:9, 10 × 5,625 in. Slides 6 a 10 têm retângulos **sem preenchimento e sem
borda** — são os vãos reservados para imagem. Dimensões lidas do `slideN.xml`:

| Slide | Vão | x, y (in) | largura × altura (in) | proporção | px @300 dpi |
|---|---|---|---|---|---|
| 6 | faixa esquerda | -0,02, -0,02 | 2,70 × 5,66 | 0,477 | 810 × 1698 |
| 7 | bloco direito | 5,43, 0,79 | 4,20 × 4,04 | 1,039 | 1260 × 1212 |
| 8 | coluna esquerda | 0,69, 0,42 | 2,62 × 4,61 | 0,568 | 786 × 1383 |
| 8 | coluna direita | 7,83, -0,02 | 2,17 × 5,66 | 0,383 | 651 × 1698 |
| 9 | faixa esquerda | -0,02, -0,02 | 2,70 × 5,66 | 0,477 | 810 × 1698 |
| 10 | faixa esquerda | -0,02, -0,02 | 2,70 × 5,66 | 0,477 | 810 × 1698 |

Texto começa em x = 2,86 (slide 6), 3,26 (9 e 10), 3,57 (8) e termina em 4,71 (7).
Nenhuma imagem encosta no texto se respeitar o retângulo.

## Linguagem visual existente (slides 2–5)

- Fundo ciano chapado (~#00B5C7), texto branco, linhas finas verde-lima.
- Slide 2: ilustração vetorial plana, fundo creme.
- Slides 4 e 5: arte conceitual/fotografia com o rosto do Marlon (terno escuro,
  camisa branca, gravata azul e dourada) — imagens 864×1152 e 2048×1094 no pacote.
- Portanto "imagem equivalente" = peça autoral com o mesmo vocabulário, não clipart.

## Bloqueio medido hoje

**DeepSeek (10/12, pedido do Marlon):** não tem modo de imagem. Medido com a chave
válida do perfil (`saldo USD 5,54`): `GET /models` lista `deepseek-flash` e
`deepseek-v4-pro` com `output_modalities: ["text"]`; `POST /images/generations`
responde **404 Not Found**. A documentação oficial confirma: visão é entrada,
saída é texto. O crédito de US$ 5,54 não serve para gerar imagem.

Observação: o `.env` global do Hermes tem uma chave DeepSeek **inválida** (401); a
válida está no `.env` dos perfis (ctm-p06, jessica-p03, manager-developer-hermes,
painel-p05).

| Rota | Resultado real |
|---|---|
| Gemini API (chave `GOOGLE_API_KEY` do `.env`) | **HTTP 402** em `gemini-3-pro-image`, `3-pro-image-preview`, `3.1-flash-image`, `3.1-flash-lite-image`, `2.5-flash-image`: "prepayment credits are depleted" |
| OpenRouter (`OPENROUTER_API_KEY`) | créditos 0 (`total_credits: 0`) |
| NVIDIA NIM | 33 modelos, nenhum de imagem |
| Pollinations clássico | só `sana`; limite 1 imagem/45 s; `flux` 503 |
| Pollinations novo | exige chave (`401`) |
| GPU local | sem `nvidia-smi`; sem diffusers/ComfyUI |

Conclusão: **nenhuma rota de geração funciona sem uma ação do Marlon** (recarga
ou conta). Sem isso, OpenCode não tem como criar a imagem — e sem API eu também não.

## Entrega de 10/12 (banco de imagens gratuito)

Decisão do Marlon: entregar hoje com banco de imagens grátis, sem o rosto, e refazer
depois no Gemini free. Fonte: **StockSnap.io (CC0, uso comercial livre)**. Recorte
central + LANCZOS para a proporção exata de cada vão; nenhuma tem texto legível nem
marca d'água (conferido por visão, painel a painel).

| Arquivo | px | Conteúdo | StockSnap |
|---|---|---|---|
| `imagens/slide06.png` | 810×1698 | duas pessoas do outro lado da mesa, mãos na mesa (mediação) | `women-meeting_8KB2HJOQAB` |
| `imagens/slide07.png` | 1260×1212 | microfone em palco, bokeh quente | `music-microphone_H8UBNZ7GK1` |
| `imagens/slide08.png` | 651×1698 | luminária macro acesa em fundo azul (atenção/foco) | `office-desk_WDUTVSMPXQ` |
| `imagens/slide09.png` | 810×1698 | rastros de luz ciano (rede/agentes) | `light-abstract_V9L6XXK3LB` |
| `imagens/slide10.png` | 810×1698 | fachada corporativa em degraus (hierarquia) | `modern-architecture_5KVKHWWVEB` |

`imagens/contato.png` é a folha de contato. `imagens/alternativa-slide06-rosto-kontext.png`
é o slide 6 gerado pelo Space FLUX.1 Kontext **com o rosto do Marlon** (melhor peça
da rodada, guardada para quando ele quiser misturar).

Limitação conhecida, medida: três fontes são horizontais (960×634/640), então o
recorte vertical para 810×1698 amplia ~2,6×. Em tela de slide isso passa; em
impressão grande, não.

## Cota do Hugging Face (por que a rota com rosto parou)

`black-forest-labs/FLUX.1-Kontext-dev` funcionou na primeira imagem (48 s, 880×1168,
sem marca d'água, rosto 8/10) e então respondeu
`You have exceeded your ZeroGPU runs limit` — cota anônima por IP. Um token HF
gratuito libera mais cota; não existe token na máquina.

**Fechamento da sessão do executor.** O run terminou com exit 0 e relatório: slide 6
gerado, 7–10 bloqueados por cota. Ele havia criado `scripts/retomar_pendentes.ps1`
com a intenção de rodar "a cada 6 h" — não há tarefa agendada no Windows nem
automação no OpenCode, então nada rodava sozinho; o commit `a398e72` remove o script
para não sobrescrever a entrega com uma segunda geração de estilo diferente.

## Rota em uso (10/12, decisão do Marlon)

Ordem dada: tentar de graça primeiro; se não ficar bom, buscar imagens gratuitas na
internet; o rosto dele pode ficar para depois ("qualquer coisa eu crio depois com o
gemini quando ele reiniciar o plano free").

| Rota | Medição |
|---|---|
| Pollinations clássico (`sana`, `flux`) | funciona, mas **marca d'água "pollinations.ai"**, 576–635 px e **não aceita foto de referência** |
| **HF Space `black-forest-labs/FLUX.1-Kontext-dev`** | **escolhida**: 48 s/imagem, 880×1168, sem marca d'água, mantém o rosto (8/10) |
| Cota ZeroGPU anônima do HF | ~1 imagem e bloqueia: "exceeded your ZeroGPU quota (240s requested vs. -120s left)"; token HF daria mais cota |

Primeira imagem entregue (`imagens/slide06.png`, 810×1698) pelo OpenCode.

## Decisões do Marlon (10/12)

| # | Pergunta | Resposta |
|---|---|---|
| 1 | Rota de geração | Perguntou "não tem pelo OpenCode Go?" — medido: **não**. Catálogo de imagem da OpenCode Zen existe (`gemini-nano-banana-3`, `gpt-image-2.5`, `grok-imagine`, `nano-banana-2.1`), mas a API responde 402: "billed from your balance, not your Go subscription. Your balance is empty". Crédito segue pendente. |
| 2 | Estilo | **Foto realista**, como o slide 4 |
| 3 | Entrega | **Só os PNG** no tamanho exato + folha de contato |
| 4 | Slide 8 | **Só a coluna da direita** (2,17 × 5,66 in) — cinco imagens no total |

## Plano (para aprovação)

1. Marlon libera a rota de geração (recarga no AI Studio é a mais barata e a que
   reproduz o estilo dos slides 3–5).
2. OpenCode escreve `scripts/gerar_imagens.py` neste projeto: lê a chave do `.env`,
   recebe um JSON de prompts, chama o modelo de imagem, recorta para a proporção
   exata do vão, salva em `imagens/slideNN.png` e monta `imagens/contato.png`.
3. Eu confiro: dimensão em px de cada arquivo = tabela acima, nenhuma imagem com
   texto embutido, composição sem elemento importante nas bordas de corte.
4. Entrega: arquivos + folha de contato. Inserir no Google Slides só com pedido.

## Perguntas abertas

- Q1 rota de geração (pagamento/conta) — bloqueia tudo.
- Q2 estilo por slide.
- Q3 entregar arquivo ou inserir no deck.
- Q4 slide 8 tem dois vãos: uma ou duas imagens.

## Observação de conteúdo (não é escopo)

Slide 6 soma 1 + 1 + 2 h nos bullets e mostra "5 horas" no canto; slides 8, 9 e 10
têm o mesmo tipo de soma declarada ("deu bem mais horas do que isso"). Só registro —
não mexo em texto do deck.

## Contrato

- Hermes (gestor) não escreve código: script é brief ao OpenCode.
- Segredo só em `.env`, nunca no chat, no brief ou no commit.
