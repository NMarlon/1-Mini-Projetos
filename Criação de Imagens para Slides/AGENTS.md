# AGENTS.md — Criação de Imagens para Slides

Projeto do Marlon: gerar as imagens dos slides 6 a 10 de uma apresentação do
Pathway. O deck está no Google Slides, fora deste repositório; aqui vivem os
insumos e as imagens produzidas.

## Papéis

- **Gestor (Hermes):** mede os vãos no deck, define o que cada imagem mostra,
  confere as dimensões e aprova. Não escreve código.
- **Executor (OpenCode):** escreve `scripts/gerar_imagens.py`, roda, entrega os
  arquivos em `imagens/` e commita o que produziu.

## Regras

1. **Segredo só em `.env`** (`OPENCODE_GO_API_KEY`). Nunca imprimir, nunca commitar,
   nunca colar em relatório. O `.env` já existe e está no `.gitignore`.
2. **Não editar o deck do Google Slides.** A entrega é arquivo de imagem.
3. **Não inventar texto dentro da imagem.** Nada de palavra legível, logo, marca
   d'água ou assinatura — o texto do slide é do deck, não da foto.
4. **Proporção manda.** Cada arquivo tem largura × altura exatas (tabela no brief).
   Recortar para a proporção do vão e redimensionar; nunca esticar.
5. **Rosto do Marlon** vem de `_referencia/marlon_retrato.jpg`; o estilo vem de
   `_referencia/image2.png` (foto realista já usada no slide 4).
6. **Commit só dos arquivos deste projeto**, com identidade própria:
   `git -c user.name="OPENCODE-SLIDES" -c user.email="slides@2gestor.local" commit`.
   Nada de `git add -A`.
7. `_referencia/slide*.png` são renders do deck para conferência: não apagar.

## Entrega

`imagens/slide06.png`, `slide07.png`, `slide08.png`, `slide09.png`, `slide10.png`
e `imagens/contato.png` (folha de contato). O script imprime as dimensões reais de
cada arquivo ao final.
