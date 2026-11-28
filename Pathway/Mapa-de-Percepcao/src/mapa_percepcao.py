#!/usr/bin/env python
"""Gerador de mapas de percepção (MKT 120, S03 B).

Lê ``dados/entrada.json`` e grava, para cada mapa, um PNG 2400x1600 e um SVG
em ``saida/``, no estilo do gabarito ``briefs/refs/referencia-quadrantes.png``.

O JSON é a fonte única dos pontos: este script não sorteia nem inventa dados.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# O projeto roda sempre no .venv local. Se o shell exportar um PYTHONPATH de
# outro Python, as dependências do .venv devem continuar tendo prioridade.
_RAIZ_VENV = str(Path(sys.prefix).resolve()).lower()
sys.path[:] = [
    entrada
    for entrada in sys.path
    if "site-packages" not in entrada.lower()
    or str(Path(entrada).resolve()).lower().startswith(_RAIZ_VENV)
]

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch
from matplotlib.textpath import TextPath

# --- Geometria (polegadas / unidades de dados) ------------------------------

FIG_LARGURA_IN = 12.0
FIG_ALTURA_IN = 8.0           # 2400x1600 px a 200 dpi (3:2, como o gabarito)
DPI = 200
LADO_IN = 6.0                 # lado do quadrado de dados (aspect igual) = 1200 px
FOLGA_BASE_IN = 1.0           # base do quadrado acima do rodapé; 1,0 in sobra no topo
FOLGA_TITULO_IN = 0.34        # topo do título abaixo da base do quadrado
LIMITE = 10.5                 # área de dados: -10.5..+10.5
PONTA = 10.4                  # ponta das setas (unidades de dados)
DIAMETRO_UNIDADES = 4.6       # diâmetro padrão da bolha (~22% do eixo)
ARCO = DIAMETRO_UNIDADES / 2.0

# --- Estilo ----------------------------------------------------------------

PALETA = [
    "#8ED7F3",  # azul-claro
    "#F7B99C",  # salmão
    "#CBA3E9",  # lilás
    "#A9E5A2",  # verde-claro
    "#F3E38B",  # amarelo-claro
    "#F4AFC8",  # rosa-claro
    "#9FC7E8",  # azul-médio
]
COR_TEXTO = "#333333"
COR_TITULO = "#222222"
COR_EIXO = "#000000"
FONTE = "DejaVu Sans"

TAM_TITULO = 20.0
TAM_POLO = 13.0
TAM_NOME = 11.0

_ID_VALIDO = re.compile(r"^[A-Za-z0-9._-]+$")


# --- Validação -------------------------------------------------------------


class ErroDados(Exception):
    """Erro de conteúdo do JSON, reportado sem traceback."""


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise ErroDados(mensagem)


def _carregar(caminho: Path) -> list[dict]:
    try:
        texto = caminho.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ErroDados(f"arquivo de entrada não encontrado: {caminho}") from None
    except OSError as erro:
        raise ErroDados(f"não foi possível ler {caminho}: {erro}") from None

    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ErroDados(
            f"JSON inválido em {caminho} (linha {erro.lineno}, coluna {erro.colno}): {erro.msg}"
        ) from None

    _exigir(isinstance(dados, dict), "o JSON deve ser um objeto com a chave 'mapas'")
    mapas = dados.get("mapas")
    _exigir(isinstance(mapas, list) and mapas, "a chave 'mapas' deve ser uma lista não vazia")

    vistos: set[str] = set()
    for indice, mapa in enumerate(mapas, start=1):
        onde = f"mapas[{indice - 1}]"
        _exigir(isinstance(mapa, dict), f"{onde} deve ser um objeto")

        mapa_id = mapa.get("id")
        _exigir(isinstance(mapa_id, str) and mapa_id, f"{onde}.id deve ser texto não vazio")
        _exigir(_ID_VALIDO.match(mapa_id) is not None, f"{onde}.id inválido: {mapa_id!r}")
        _exigir(mapa_id not in vistos, f"id repetido: {mapa_id}")
        vistos.add(mapa_id)

        _exigir(
            isinstance(mapa.get("titulo"), str) and mapa["titulo"].strip(),
            f"{onde}.titulo deve ser texto não vazio",
        )

        for eixo in ("horizontal", "vertical"):
            rotulos = mapa.get(eixo)
            _exigir(isinstance(rotulos, dict), f"{onde}.{eixo} deve ser um objeto")
            for polo in ("negativo", "positivo"):
                _exigir(
                    isinstance(rotulos.get(polo), str) and rotulos[polo].strip(),
                    f"{onde}.{eixo}.{polo} deve ser texto não vazio",
                )

        pontos = mapa.get("pontos")
        _exigir(isinstance(pontos, list) and pontos, f"{onde}.pontos deve ser uma lista não vazia")
        for numero, ponto in enumerate(pontos, start=1):
            onde_ponto = f"{onde}.pontos[{numero - 1}]"
            _exigir(isinstance(ponto, dict), f"{onde_ponto} deve ser um objeto")
            _exigir(
                isinstance(ponto.get("nome"), str) and ponto["nome"].strip(),
                f"{onde_ponto}.nome deve ser texto não vazio",
            )
            for eixo in ("x", "y"):
                valor = ponto.get(eixo)
                _exigir(
                    isinstance(valor, (int, float)) and not isinstance(valor, bool),
                    f"{onde_ponto}.{eixo} deve ser numérico",
                )
                _exigir(-10 <= valor <= 10, f"{onde_ponto}.{eixo} fora de -10..10: {valor}")
            if "cor" in ponto:
                cor = ponto["cor"]
                _exigir(
                    isinstance(cor, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", cor) is not None,
                    f"{onde_ponto}.cor deve ser hex #RRGGBB",
                )
            if "tamanho" in ponto:
                tamanho = ponto["tamanho"]
                _exigir(
                    isinstance(tamanho, (int, float))
                    and not isinstance(tamanho, bool)
                    and tamanho > 0,
                    f"{onde_ponto}.tamanho deve ser numérico positivo",
                )

    return mapas


# --- Texto -----------------------------------------------------------------


def _largura_pt(texto: str, tamanho: float, negrito: bool = False) -> float:
    fonte = FontProperties(family=FONTE, weight="bold" if negrito else "normal")
    return TextPath((0, 0), texto, size=tamanho, prop=fonte).get_extents().width


def _dividir_nome(nome: str) -> list[str]:
    """Quebra o nome em até 2 linhas, equilibrando o comprimento."""
    palavras = nome.split()
    if len(palavras) < 2:
        return [nome]
    melhor = None
    for corte in range(1, len(palavras)):
        linhas = [" ".join(palavras[:corte]), " ".join(palavras[corte:])]
        chave = (max(len(linha) for linha in linhas), -corte)
        if melhor is None or chave < melhor[0]:
            melhor = (chave, linhas)
    return melhor[1]


def _ajustar_fonte(linhas: list[str], diametro_pt: float) -> float:
    """Diminui a fonte até o texto caber com folga dentro da bolha."""
    tamanho = TAM_NOME
    while tamanho > 6.0:
        largura = max(_largura_pt(linha, tamanho) for linha in linhas)
        altura = tamanho * (1.0 + 1.15 * (len(linhas) - 1))
        if largura <= 0.72 * diametro_pt and altura <= 0.78 * diametro_pt:
            return tamanho
        tamanho -= 0.5
    return tamanho


# --- Desenho ---------------------------------------------------------------


def desenhar(mapa: dict, png: Path, svg: Path) -> None:
    fig = plt.figure(figsize=(FIG_LARGURA_IN, FIG_ALTURA_IN), dpi=DPI, facecolor="white")
    retangulo = [
        (FIG_LARGURA_IN - LADO_IN) / 2.0 / FIG_LARGURA_IN,
        FOLGA_BASE_IN / FIG_ALTURA_IN,
        LADO_IN / FIG_LARGURA_IN,
        LADO_IN / FIG_ALTURA_IN,
    ]
    eixo = fig.add_axes(retangulo)
    eixo.set_xlim(-LIMITE, LIMITE)
    eixo.set_ylim(-LIMITE, LIMITE)
    eixo.set_aspect("equal")
    eixo.set_axis_off()

    # Dois eixos pretos com seta nas quatro pontas.
    for inicio, fim in (((-PONTA, 0), (PONTA, 0)), ((0, -PONTA), (0, PONTA))):
        eixo.add_patch(
            FancyArrowPatch(
                inicio,
                fim,
                arrowstyle="<|-|>",
                mutation_scale=32,
                linewidth=1.8,
                color=COR_EIXO,
                shrinkA=0,
                shrinkB=0,
                joinstyle="miter",
                capstyle="butt",
                clip_on=False,
                zorder=2,
            )
        )

    # Bolhas (abaixo dos eixos, para as setas nunca sumirem).
    diametro_pt_base = DIAMETRO_UNIDADES / (2.0 * LIMITE) * LADO_IN * 72.0
    for indice, ponto in enumerate(mapa["pontos"]):
        tamanho = float(ponto.get("tamanho", 1.0))
        diametro_pt = diametro_pt_base * tamanho
        cor = ponto.get("cor") or PALETA[indice % len(PALETA)]
        eixo.scatter(
            [ponto["x"]],
            [ponto["y"]],
            s=diametro_pt**2,
            c=[cor],
            edgecolors="none",
            linewidths=0,
            clip_on=False,
            zorder=3,
        )

        linhas = _dividir_nome(ponto["nome"])
        tamanho_fonte = _ajustar_fonte(linhas, diametro_pt)
        eixo.text(
            ponto["x"],
            ponto["y"],
            "\n".join(linhas),
            ha="center",
            va="center",
            multialignment="center",
            fontsize=tamanho_fonte,
            fontfamily=FONTE,
            color=COR_TEXTO,
            linespacing=1.15,
            clip_on=False,
            zorder=4,
        )

    # Rótulos dos polos, fora das pontas das setas.
    rotulos = [
        (mapa["horizontal"]["negativo"], -0.004, 0.5, "right", "center"),
        (mapa["horizontal"]["positivo"], 1.004, 0.5, "left", "center"),
        (mapa["vertical"]["positivo"], 0.5, 1.006, "center", "bottom"),
        (mapa["vertical"]["negativo"], 0.5, -0.006, "center", "top"),
    ]
    for texto, x, y, alinhamento_h, alinhamento_v in rotulos:
        eixo.text(
            x,
            y,
            texto,
            transform=eixo.transAxes,
            ha=alinhamento_h,
            va=alinhamento_v,
            fontsize=TAM_POLO,
            fontweight="bold",
            fontfamily=FONTE,
            color=COR_EIXO,
            clip_on=False,
            zorder=5,
        )

    # Título abaixo do gráfico. O offset vem da folga em polegadas dividida pelo
    # lado do quadrado: 0,34 in = 68 px sob a base, longe do rótulo do polo
    # inferior; o texto de 20 pt ocupa ~57 px e deixa ~75 px até o rodapé.
    eixo.text(
        0.5,
        -FOLGA_TITULO_IN / LADO_IN,
        mapa["titulo"],
        transform=eixo.transAxes,
        ha="center",
        va="top",
        fontsize=TAM_TITULO,
        fontweight="bold",
        fontfamily=FONTE,
        color=COR_TITULO,
        clip_on=False,
        zorder=5,
    )

    fig.savefig(png, dpi=DPI, facecolor="white")
    fig.savefig(svg, facecolor="white", metadata={"Date": None})
    plt.close(fig)


# --- CLI -------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera mapas de percepção em PNG e SVG.")
    parser.add_argument("--entrada", type=Path, default=Path("dados/entrada.json"))
    parser.add_argument("--saida", type=Path, default=Path("saida"))
    args = parser.parse_args(argv)

    try:
        mapas = _carregar(args.entrada)
        args.saida.mkdir(parents=True, exist_ok=True)
        for mapa in mapas:
            png = args.saida / f"{mapa['id']}.png"
            svg = args.saida / f"{mapa['id']}.svg"
            desenhar(mapa, png, svg)
            print(png)
            print(svg)
    except ErroDados as erro:
        print(f"ERRO: {erro}", file=sys.stderr)
        return 2
    except OSError as erro:
        print(f"ERRO: não foi possível gravar a saída: {erro}", file=sys.stderr)
        return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
