#!/usr/bin/env python
"""Gera as imagens dos slides 6 a 10 do deck Pathway.

Rota: Hugging Face Space publico `black-forest-labs/FLUX.1-Kontext-dev`
(API Gradio `/infer`, acesso anonimo, custo zero). A foto de referencia do
Marlon vai como `input_image`; o resultado e recortado no centro para a
proporcao exata do vao do slide e redimensionado com LANCZOS.

Uso:
    python scripts/gerar_imagens.py            # os cinco slides + contato
    python scripts/gerar_imagens.py --apenas 7 # refaz so o slide 7
    python scripts/gerar_imagens.py --apenas 6 8

Saida: imagens/slide06.png ... slide10.png (PNG RGB) e imagens/contato.png.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from gradio_client import Client, handle_file

RAIZ = Path(__file__).resolve().parent.parent
REFERENCIA = RAIZ / "_referencia" / "marlon_retrato.jpg"
PASTA_SAIDA = RAIZ / "imagens"

SPACE = "black-forest-labs/FLUX.1-Kontext-dev"
API = "/infer"
GUIDANCE_SCALE = 2.5
STEPS = 28
TENTATIVAS = 3  # 1 chamada + 2 novas tentativas
ESPERA_SEGUNDOS = 60

# Prefixo de estilo, identico em todos os prompts (ver brief).
ESTILO = (
    "Keep the same man, same face, same identity as the reference photo: late "
    "twenties, short dark curly hair, light beard stubble, olive skin, dark navy "
    "suit, white shirt, blue-and-gold paisley tie. Photorealistic editorial "
    "photograph, 35mm, f/2, warm window light with cool teal shadows, shallow "
    "depth of field, natural skin texture, muted sand-and-teal palette. No text, "
    "no letters, no logos, no watermark anywhere; screens and papers stay "
    "abstract and unreadable. Keep the head in the upper third and the subject "
    "centered in the middle 70% of the frame; keep hands out of frame."
)

# Prompt especifico de cada slide, literal do brief.
CENAS = {
    6: (
        "Show him seated at the short end of a wooden meeting table, leaning "
        "forward with an open, listening posture. Two young men in white shirts "
        "sit facing each other along the table, seen from behind and slightly "
        "blurred; he is guiding them, calm and attentive. Wood-paneled office, "
        "warm daylight from the left."
    ),
    7: (
        "Show him standing on a small stage, mid-gesture with one open hand, "
        "warm confident expression, speaking to an audience that appears only "
        "as soft blurred silhouettes at the bottom edge of the frame. A slim "
        "microphone on a stand at his left. Dark backdrop with a soft teal glow. "
        "Waist-up, full torso visible, generous empty space above the head and "
        "below the chest."
    ),
    8: (
        "Show him at night at a wooden desk, leaning toward an open laptop, chin "
        "resting on one fist, eyes on the screen, concentrated but relaxed. The "
        "laptop screen glows soft teal, its interface abstract. An open notebook "
        "with illegible marks lies beside the keyboard. Place him exactly in the "
        "center of the frame with quiet, uncluttered background on both sides "
        "- the image will be cropped to a very narrow vertical slice."
    ),
    9: (
        "Show him at a dual-monitor workstation in a dim office, standing "
        "half-turned, pointing with a pen at the right-hand screen, which shows "
        "an abstract diagram: one node above a single node below, thin teal "
        "lines, unreadable labels. The left screen shows blurred code with no "
        "readable characters. Cool monitor glow on his face, warm desk lamp "
        "from the right."
    ),
    10: (
        "Show him in a modern office in front of a glass wall where a soft teal "
        "projection shows a simple hierarchy of connected cards: one card on "
        "top, two below it, three at the bottom, linked by thin lines, all "
        "labels unreadable. He looks at it with arms folded, quietly satisfied. "
        "Side light from the left, dark room."
    ),
}

# Pixels exatos de cada vao (medidos no slideN.xml do .pptx a 300 dpi).
TAMANHOS = {
    6: (810, 1698),   # faixa esquerda, 2,70 x 5,66 in
    7: (1260, 1212),  # bloco direito, 4,20 x 4,04 in
    8: (651, 1698),   # coluna direita, 2,17 x 5,66 in
    9: (810, 1698),   # faixa esquerda, 2,70 x 5,66 in
    10: (810, 1698),  # faixa esquerda, 2,70 x 5,66 in
}

# Seeds fixas: mesma entrada -> mesma imagem em qualquer maquina.
SEEDS = {6: 60606, 7: 70707, 8: 80808, 9: 90909, 10: 101010}

_cliente = None


def log(msg: str) -> None:
    print(msg, flush=True)


def caminho_saida(slide: int) -> Path:
    return PASTA_SAIDA / f"slide{slide:02d}.png"


def obter_cliente() -> Client:
    """Cria o cliente Gradio uma vez; recria se a sessao cair."""
    global _cliente
    if _cliente is None:
        log(f"conectando em {SPACE} ...")
        _cliente = Client(SPACE)
    return _cliente


def caminho_do_resultado(resultado) -> str:
    """O Space devolve (arquivo, seed); o arquivo vem como str ou dict."""
    primeiro = resultado[0] if isinstance(resultado, (tuple, list)) else resultado
    if isinstance(primeiro, str):
        return primeiro
    if isinstance(primeiro, dict) and primeiro.get("path"):
        return primeiro["path"]
    raise RuntimeError(f"retorno inesperado do Space: {resultado!r}")


def gerar_no_space(prompt: str, seed: int) -> tuple[str, str]:
    """Chama /infer com 2 novas tentativas (60 s entre elas)."""
    global _cliente
    ultimo_erro: Exception | None = None

    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resultado = obter_cliente().predict(
                input_image=handle_file(str(REFERENCIA)),
                prompt=prompt,
                seed=seed,
                randomize_seed=False,
                guidance_scale=GUIDANCE_SCALE,
                steps=STEPS,
                api_name=API,
            )
            caminho = caminho_do_resultado(resultado)
            seed_usada = resultado[1] if isinstance(resultado, (tuple, list)) else "?"
            return caminho, str(seed_usada)
        except Exception as erro:  # erro de rede, fila cheia, Space dormindo...
            ultimo_erro = erro
            _cliente = None
            if tentativa < TENTATIVAS:
                log(
                    f"  tentativa {tentativa}/{TENTATIVAS} falhou: {erro} "
                    f"- aguardando {ESPERA_SEGUNDOS}s"
                )
                time.sleep(ESPERA_SEGUNDOS)

    raise RuntimeError(f"Space falhou {TENTATIVAS} vezes: {ultimo_erro}") from ultimo_erro


def recorte_central(imagem: Image.Image, largura: int, altura: int) -> Image.Image:
    """Recorta no centro para a proporcao alvo e redimensiona com LANCZOS."""
    alvo = largura / altura
    w, h = imagem.size
    if w / h > alvo:  # larga demais: tira das laterais
        nova_w = max(1, round(h * alvo))
        x = (w - nova_w) // 2
        caixa = (x, 0, x + nova_w, h)
    else:  # alta demais: tira do topo e da base
        nova_h = max(1, round(w / alvo))
        y = (h - nova_h) // 2
        caixa = (0, y, w, y + nova_h)
    return imagem.crop(caixa).resize((largura, altura), Image.LANCZOS)


def processar_slide(slide: int) -> Path:
    prompt = f"{ESTILO} {CENAS[slide]}"
    largura, altura = TAMANHOS[slide]
    destino = caminho_saida(slide)

    log(f"slide {slide}: gerando {largura}x{altura} (seed {SEEDS[slide]}) ...")
    inicio = time.time()
    caminho_webp, seed_usada = gerar_no_space(prompt, SEEDS[slide])

    with Image.open(caminho_webp) as bruta:
        original = bruta.size
        convertida = bruta.convert("RGB")
    final = recorte_central(convertida, largura, altura)

    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    final.save(destino, format="PNG", optimize=True)

    log(
        f"slide {slide}: webp {original[0]}x{original[1]} -> "
        f"{final.size[0]}x{final.size[1]} em {time.time() - inicio:.1f}s "
        f"(seed devolvida {seed_usada})"
    )
    return destino


def fonte(tamanho: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for nome in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    return ImageFont.load_default(size=tamanho)


def montar_contato(slides: list[int]) -> Path:
    """Fila horizontal de miniaturas, 1600 px de largura, nome embaixo."""
    LARGURA = 1600
    MARGEM = 24
    ESPACO = 24
    LEGENDA = 46
    FUNDO = (245, 242, 236)
    TEXTO = (26, 26, 26)

    abertas: list[tuple[str, Image.Image]] = []
    for slide in slides:
        caminho = caminho_saida(slide)
        if not caminho.exists():
            raise FileNotFoundError(f"falta {caminho} para montar o contato")
        with Image.open(caminho) as im:
            abertas.append((caminho.name, im.convert("RGB").copy()))

    util = LARGURA - 2 * MARGEM - ESPACO * (len(abertas) - 1)
    soma_proporcoes = sum(im.width / im.height for _, im in abertas)
    altura_miniatura = max(1, round(util / soma_proporcoes))

    larguras = [
        max(1, round(altura_miniatura * im.width / im.height)) for _, im in abertas
    ]
    larguras[-1] = LARGURA - MARGEM - sum(larguras[:-1]) - ESPACO * (len(abertas) - 1)

    tela = Image.new(
        "RGB", (LARGURA, altura_miniatura + LEGENDA + 2 * MARGEM), FUNDO
    )
    desenho = ImageDraw.Draw(tela)
    rotulo = fonte(20)

    x = MARGEM
    for (nome, imagem), largura in zip(abertas, larguras):
        miniatura = imagem.resize((largura, altura_miniatura), Image.LANCZOS)
        tela.paste(miniatura, (x, MARGEM))
        desenho.text(
            (x + largura / 2, MARGEM + altura_miniatura + 12),
            nome,
            fill=TEXTO,
            font=rotulo,
            anchor="ma",
        )
        x += largura + ESPACO

    destino = PASTA_SAIDA / "contato.png"
    tela.save(destino, format="PNG", optimize=True)
    log(f"contato: {destino.name} {tela.width}x{tela.height} ({len(abertas)} imagens)")
    return destino


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera as imagens dos slides 6 a 10 via FLUX.1 Kontext (HF Space)."
    )
    parser.add_argument(
        "--apenas",
        type=int,
        nargs="+",
        metavar="N",
        choices=sorted(TAMANHOS),
        help="refaz apenas os slides indicados (ex.: --apenas 7)",
    )
    args = parser.parse_args(argv)

    slides = sorted(args.apenas) if args.apenas else sorted(TAMANHOS)
    faltando = [s for s in sorted(TAMANHOS) if not caminho_saida(s).exists()]
    if args.apenas and faltando:
        log(
            "aviso: ainda nao existe "
            + ", ".join(f"slide{s:02d}.png" for s in faltando)
            + "; o contato so sera montado quando os cinco existirem"
        )

    if not REFERENCIA.exists():
        log(f"erro: referencia ausente em {REFERENCIA}")
        return 1

    try:
        for slide in slides:
            processar_slide(slide)
    except Exception as erro:
        log(f"erro: {erro}")
        return 1

    completos = [s for s in sorted(TAMANHOS) if caminho_saida(s).exists()]
    if len(completos) == len(TAMANHOS):
        try:
            montar_contato(completos)
        except Exception as erro:
            log(f"erro ao montar o contato: {erro}")
            return 1

    log("")
    for slide in slides:
        caminho = caminho_saida(slide)
        with Image.open(caminho) as im:
            largura, altura = im.size
        log(f"imagens/{caminho.name} {largura}x{altura}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
