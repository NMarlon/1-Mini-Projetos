# Brief — imagens dos slides 6 a 10 (rota gratuita FLUX.1 Kontext)

**Data:** 2026-12-10 · **projeto:** `C:/MarlonScripts/1-Mini-Projetos/Criação de Imagens para Slides`
**executor:** OpenCode · **gestor:** Hermes · **custo:** R$ 0 (Hugging Face Space público)

## Objetivo

Gerar cinco imagens fotorrealistas mantendo o rosto do Marlon (referência em
`_referencia/marlon_retrato.jpg`), no tamanho exato dos vãos dos slides 6, 7, 8
(coluna direita), 9 e 10, sem cobrir texto e sem marca d'água.

## CONTEXTO JÁ VERIFICADO (não re-investigue)

- Deck e renders: `_referencia/slide01..12.png` (o slide 4 é a referência de estilo).
- Rota: **Hugging Face Space `black-forest-labs/FLUX.1-Kontext-dev`**, API Gradio
  `/infer`, acesso anônimo. Testado agora: 48,4 s por imagem, saída **880 × 1168**
  (3:4), **sem marca d'água**, sem texto, rosto preservado (semelhança 8/10 com o
  retrato).
- Python a usar (é o que tem `gradio_client` e `Pillow`):
  `C:\Users\Marlon\AppData\Local\Programs\Python\Python311\python.exe`
  (`gradio_client` 2.7.2 já instalado; não reinstale).
- Chamada que funciona (assinatura exata):
  `Client('black-forest-labs/FLUX.1-Kontext-dev').predict(input_image=handle_file(<retrato>), prompt=<texto>, seed=<int>, randomize_seed=False, guidance_scale=2.5, steps=28, api_name='/infer')`
  → devolve `(caminho_webp, seed)`; o primeiro elemento é um `str` com o caminho.
- Vãos medidos no `slideN.xml` do `.pptx` (deck 10 × 5,625 in; retângulos sem
  preenchimento):

| Slide | Vão | in (x, y, w, h) | proporção | saída exigida |
|---|---|---|---|---|
| 6 | faixa esquerda | -0,02, -0,02, 2,70, 5,66 | 0,4770 | **810 × 1698** |
| 7 | bloco direito | 5,43, 0,79, 4,20, 4,04 | 1,0396 | **1260 × 1212** |
| 8 | coluna direita | 7,83, -0,02, 2,17, 5,66 | 0,3834 | **651 × 1698** |
| 9 | faixa esquerda | -0,02, -0,02, 2,70, 5,66 | 0,4770 | **810 × 1698** |
| 10 | faixa esquerda | -0,02, -0,02, 2,70, 5,66 | 0,4770 | **810 × 1698** |

- Pollinations foi testado e descartado: marca d'água "pollinations.ai", 576 px e
  não aceita foto de referência. Não volte para lá.

## O que criar

`scripts/gerar_imagens.py` — Python, um arquivo:

1. lê os cinco prompts abaixo como constantes (dict por slide);
2. para cada slide: chama o Space, pega o webp devolvido;
3. **recorte central** do webp para a proporção do vão e **resize LANCZOS** para os
   pixels da tabela (nunca esticar; nunca cortar de um canto);
4. salva `imagens/slide06.png` … `slide10.png` (PNG RGB);
5. monta `imagens/contato.png`: as cinco miniaturas em fila horizontal, 1600 px de
   largura, nome do arquivo abaixo de cada uma;
6. aceita `--apenas 7` para refazer um slide;
7. imprime no fim, uma por linha: `imagens/slideNN.png <largura>x<altura>`;
8. em erro do Space, espera 60 s e tenta de novo **duas vezes**; persistindo, para,
   imprime o erro e sai com código 1 (não troque de serviço).

## Prompts (usar literalmente)

Bloco de estilo, prefixo de todos:
> Keep the same man, same face, same identity as the reference photo: late twenties,
> short dark curly hair, light beard stubble, olive skin, dark navy suit, white shirt,
> blue-and-gold paisley tie. Photorealistic editorial photograph, 35mm, f/2, warm
> window light with cool teal shadows, shallow depth of field, natural skin texture,
> muted sand-and-teal palette. No text, no letters, no logos, no watermark anywhere;
> screens and papers stay abstract and unreadable. Keep the head in the upper third
> and the subject centered in the middle 70% of the frame; keep hands out of frame.

**6 — Gestão de Conflitos**
> Show him seated at the short end of a wooden meeting table, leaning forward with an
> open, listening posture. Two young men in white shirts sit facing each other along
> the table, seen from behind and slightly blurred; he is guiding them, calm and
> attentive. Wood-paneled office, warm daylight from the left.

**7 — Apresentação**
> Show him standing on a small stage, mid-gesture with one open hand, warm confident
> expression, speaking to an audience that appears only as soft blurred silhouettes at
> the bottom edge of the frame. A slim microphone on a stand at his left. Dark backdrop
> with a soft teal glow. Waist-up, full torso visible, generous empty space above the
> head and below the chest.

**8 — Atenção na comunicação com a IA** (vão muito estreito)
> Show him at night at a wooden desk, leaning toward an open laptop, chin resting on
> one fist, eyes on the screen, concentrated but relaxed. The laptop screen glows soft
> teal, its interface abstract. An open notebook with illegible marks lies beside the
> keyboard. Place him exactly in the center of the frame with quiet, uncluttered
> background on both sides — the image will be cropped to a very narrow vertical slice.

**9 — IA gestora de IA executora**
> Show him at a dual-monitor workstation in a dim office, standing half-turned,
> pointing with a pen at the right-hand screen, which shows an abstract diagram: one
> node above a single node below, thin teal lines, unreadable labels. The left screen
> shows blurred code with no readable characters. Cool monitor glow on his face, warm
> desk lamp from the right.

**10 — GERENTES**
> Show him in a modern office in front of a glass wall where a soft teal projection
> shows a simple hierarchy of connected cards: one card on top, two below it, three at
> the bottom, linked by thin lines, all labels unreadable. He looks at it with arms
> folded, quietly satisfied. Side light from the left, dark room.

## Proibido

- Editar o deck do Google Slides ou qualquer arquivo de `_referencia/`.
- Imprimir ou commitar `.env` (não é necessário neste brief; não há segredo).
- Marca d'água, texto legível, moldura, assinatura dentro da imagem.
- Esticar imagem ou cortar fora do centro.
- Trocar de provedor/serviço se o Space falhar: pare e reporte.
- `git add -A` ou tocar arquivo de outro projeto.

## Critério de aceite (verificável pelo gestor)

1. `python scripts/gerar_imagens.py` termina com código 0 e imprime as cinco dimensões.
2. Dimensões reais (Pillow) iguais à tabela, exatamente:
   810×1698, 1260×1212, 651×1698, 810×1698, 810×1698.
3. Cinco PNG em `imagens/` + `contato.png`; nenhuma marca d'água nem texto legível.
4. O rosto aparece inteiro, sem corte de testa/queixo.
5. `git status` não lista `.env`; commit com identidade
   `OPENCODE-SLIDES <slides@2gestor.local>`.

## Contrato de retorno

`RESULTADO / status / arquivos_alterados / comandos_executados / evidencia /
nao_testado / riscos / proximo_passo`

Na evidência, cole a saída real do script (as cinco linhas `arquivo WxH`) e o
`git log -1 --format="%an <%ae> %s"`.
