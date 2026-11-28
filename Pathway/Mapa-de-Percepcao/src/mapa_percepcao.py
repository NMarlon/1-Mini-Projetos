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

# SVG determinístico: o backend sorteia um salt para os ids dos marcadores a
# cada processo; com o salt fixo, duas execuções geram o mesmo md5.
matplotlib.rcParams["svg.hashsalt"] = "pathway-mapa-percepcao"

import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch
from matplotlib.textpath import TextPath

# --- Geometria (polegadas / unidades de dados) ------------------------------

FIG_LARGURA_IN = 12.0
FIG_ALTURA_IN = 8.0           # 2400x1600 px a 200 dpi (3:2, como o gabarito)
DPI = 200
LADO_IN = 5.2                 # lado do quadrado de dados (aspect igual) = 1040 px
FOLGA_BASE_IN = 1.45          # base do quadrado a 290 px do rodapé; topo a 270 px
FOLGA_TITULO_IN = 0.80        # topo do título 160 px sob a base; bolha (104 px) deixa 56 px
EIXO_MIN = 0.0                # notas do Marlon: 0..10
EIXO_MAX = 10.0
EIXO_CENTRO = (EIXO_MIN + EIXO_MAX) / 2.0
EIXO_EXT_H = 0.8              # setas horizontais de -0,8 a 10,8 (ponta fora da bolha)
FOLGA_ROTULO_H_PX = 20.0      # folga entre a ponta horizontal e o rótulo do polo
DIAMETRO_UNIDADES = 2.0       # 20% da largura do eixo, como no gabarito
RAIO_UNIDADES = DIAMETRO_UNIDADES / 2.0
LIMITE_VIZINHO = 2.6          # 1,3 x diâmetro
DESLOCAMENTO_MAX = 0.45       # deslocamento máximo do nome (unidades)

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
TAM_NOME_MIN = 8.0

# Camadas: bolhas em zorder 3; o eixo em zorder 4, desenhado por cima mas só
# nos trechos fora dos discos (_intervalos_visiveis). O efeito é o pedido — o
# traço some atrás do disco — e o contorno branco de 2 pt não abre vão na linha
# onde uma bolha tangencia o eixo (02 e 05). Nomes acima de tudo, com halo
# branco; rótulos de polo e título também acima das bolhas.
ZORDER_BOLHA = 3
ZORDER_EIXO = 4
ZORDER_NOME = 5
ZORDER_ROTULO = 6

HALO_NOME_PT = 3.0            # contorno branco do nome (o eixo não o corta mais)
CONTORNO_BOLHA_PT = 2.0       # separa bolhas sobrepostas (03 e 05)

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
            if "inverter" in rotulos:
                _exigir(
                    isinstance(rotulos["inverter"], bool),
                    f"{onde}.{eixo}.inverter deve ser booleano",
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
                _exigir(EIXO_MIN <= valor <= EIXO_MAX,
                        f"{onde_ponto}.{eixo} fora de {EIXO_MIN:g}..{EIXO_MAX:g}: {valor}")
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
    """Diminui a fonte até o texto caber com folga dentro da bolha (mín. 8 pt)."""
    tamanho = TAM_NOME
    while True:
        largura = max(_largura_pt(linha, tamanho) for linha in linhas)
        altura = tamanho * (1.0 + 1.15 * (len(linhas) - 1))
        if largura <= 0.72 * diametro_pt and altura <= 0.78 * diametro_pt:
            return tamanho
        if tamanho <= TAM_NOME_MIN:
            return tamanho
        tamanho = max(TAM_NOME_MIN, tamanho - 0.5)


def _meia_diagonal_unidades(linhas: list[str], tamanho: float) -> float:
    """Meia diagonal da caixa do nome, em unidades de dados."""
    largura_pt = max(_largura_pt(linha, tamanho) for linha in linhas)
    altura_pt = tamanho * (1.0 + 1.15 * (len(linhas) - 1))
    pt_por_unidade = LADO_IN * 72.0 / (EIXO_MAX - EIXO_MIN)
    return 0.5 * (largura_pt**2 + altura_pt**2) ** 0.5 / pt_por_unidade


# --- Desenho ---------------------------------------------------------------


def _posicao_efetiva(mapa: dict, ponto: dict) -> tuple[float, float]:
    """Converte as notas cruas (0..10) na posição de desenho, invertendo se pedido."""
    x = float(ponto["x"])
    y = float(ponto["y"])
    if mapa["horizontal"].get("inverter"):
        x = EIXO_MAX - x
    if mapa["vertical"].get("inverter"):
        y = EIXO_MAX - y
    return x, y


def _layout_rotulos(mapa: dict, diametro_pt_base: float) -> tuple[list[tuple[float, float]], list[dict]]:
    """Calcula posições efetivas e o deslocamento de cada nome.

    Todas as bolhas são desenhadas antes dos nomes; aqui só se decide onde o
    nome fica. Se há vizinho a menos de 2,6 unidades, o nome anda no sentido
    oposto ao vizinho mais próximo, no máximo 0,45 unidades e sem sair da bolha.
    """
    pontos = mapa["pontos"]
    posicoes = [_posicao_efetiva(mapa, ponto) for ponto in pontos]
    rotulos: list[dict] = []

    for indice, ponto in enumerate(pontos):
        tamanho_bolha = float(ponto.get("tamanho", 1.0))
        diametro_pt = diametro_pt_base * tamanho_bolha
        linhas = _dividir_nome(ponto["nome"])
        tamanho_fonte = _ajustar_fonte(linhas, diametro_pt)
        meia_diagonal = _meia_diagonal_unidades(linhas, tamanho_fonte)
        x, y = posicoes[indice]

        vizinho = None
        menor_distancia = float("inf")
        for outro in range(len(pontos)):
            if outro == indice:
                continue
            distancia = (
                (x - posicoes[outro][0]) ** 2 + (y - posicoes[outro][1]) ** 2
            ) ** 0.5
            if distancia < menor_distancia:
                menor_distancia = distancia
                vizinho = outro

        deslocamento_x = 0.0
        deslocamento_y = 0.0
        if vizinho is not None and 0.0 < menor_distancia < LIMITE_VIZINHO:
            raio = RAIO_UNIDADES * tamanho_bolha
            maximo = max(0.0, raio - meia_diagonal - 0.08)
            passo = min(DESLOCAMENTO_MAX, maximo)
            deslocamento_x = (x - posicoes[vizinho][0]) / menor_distancia * passo
            deslocamento_y = (y - posicoes[vizinho][1]) / menor_distancia * passo

        rotulos.append(
            {
                "linhas": linhas,
                "tamanho_fonte": tamanho_fonte,
                "x": x + deslocamento_x,
                "y": y + deslocamento_y,
                "deslocamento": (deslocamento_x, deslocamento_y),
            }
        )

    return posicoes, rotulos


def _intervalos_visiveis(
    posicoes: list[tuple[float, float]], raios: list[float], horizontal: bool
) -> list[tuple[float, float]]:
    """Trechos do eixo horizontal/vertical que ficam fora de todos os discos.

    O eixo é desenhado por cima das bolhas mas só nos trechos visíveis: dentro
    do disco não há traço, então o disco fica limpo e o contorno branco não é
    cortado. No ponto em que uma bolha tangencia o eixo (mapas 02 e 05) o corte
    tem largura zero e a linha continua inteira.
    """
    if horizontal:
        inicio = EIXO_MIN - EIXO_EXT_H
        fim = EIXO_MAX + EIXO_EXT_H
        dados = [(x, abs(y - EIXO_CENTRO), raio) for (x, y), raio in zip(posicoes, raios)]
    else:
        inicio, fim = EIXO_MIN, EIXO_MAX
        dados = [(y, abs(x - EIXO_CENTRO), raio) for (x, y), raio in zip(posicoes, raios)]

    cortes = []
    for ao_longo, distancia, raio in dados:
        if distancia < raio:
            meia = (raio * raio - distancia * distancia) ** 0.5
            cortes.append((max(inicio, ao_longo - meia), min(fim, ao_longo + meia)))
    cortes.sort()

    intervalos: list[tuple[float, float]] = []
    atual = inicio
    for a, b in cortes:
        if b <= atual:
            continue
        if a > atual:
            intervalos.append((atual, a))
        atual = max(atual, b)
    if atual < fim:
        intervalos.append((atual, fim))
    return intervalos


def _desenhar_eixos(
    eixo, posicoes: list[tuple[float, float]], raios: list[float]
) -> None:
    """Dois eixos pretos com seta nas quatro pontas, cortados nos discos.

    O horizontal vai de -0,8 a 10,8 (a ponta fica 83 px além do 0 e do 10,
    longe da bolha que encosta na borda); o vertical continua 0..10, porque
    nenhuma bolha chega perto das pontas dele. O cruzamento continua em (5,5).
    Ponta medida em 71 px (6,8% do eixo de 1040 px), haste fina de 1,8 pt.

    Cada trecho é desenhado como seta quando tem ponta; trechos do meio, que
    não teriam ponta, saem como linha simples.
    """
    for horizontal in (True, False):
        intervalos = _intervalos_visiveis(posicoes, raios, horizontal)
        for indice, (a, b) in enumerate(intervalos):
            primeiro = indice == 0
            ultimo = indice == len(intervalos) - 1
            if primeiro and ultimo:
                estilo = "<|-|>"
            elif primeiro:
                estilo = "<|-"
            elif ultimo:
                estilo = "-|>"
            else:
                estilo = None

            if horizontal:
                inicio, fim = (a, EIXO_CENTRO), (b, EIXO_CENTRO)
            else:
                inicio, fim = (EIXO_CENTRO, a), (EIXO_CENTRO, b)

            if estilo is None:
                eixo.plot(
                    [inicio[0], fim[0]],
                    [inicio[1], fim[1]],
                    color=COR_EIXO,
                    linewidth=1.8,
                    solid_capstyle="butt",
                    clip_on=False,
                    zorder=ZORDER_EIXO,
                )
                continue

            eixo.add_patch(
                FancyArrowPatch(
                    inicio,
                    fim,
                    arrowstyle=f"{estilo},head_length=0.4,head_width=0.12",
                    mutation_scale=56,
                    linewidth=1.8,
                    color=COR_EIXO,
                    shrinkA=0,
                    shrinkB=0,
                    joinstyle="miter",
                    capstyle="butt",
                    clip_on=False,
                    zorder=ZORDER_EIXO,
                )
            )


def _construir(mapa: dict) -> dict:
    fig = plt.figure(figsize=(FIG_LARGURA_IN, FIG_ALTURA_IN), dpi=DPI, facecolor="white")
    retangulo = [
        (FIG_LARGURA_IN - LADO_IN) / 2.0 / FIG_LARGURA_IN,
        FOLGA_BASE_IN / FIG_ALTURA_IN,
        LADO_IN / FIG_LARGURA_IN,
        LADO_IN / FIG_ALTURA_IN,
    ]
    eixo = fig.add_axes(retangulo)
    eixo.set_xlim(EIXO_MIN, EIXO_MAX)
    eixo.set_ylim(EIXO_MIN, EIXO_MAX)
    eixo.set_aspect("equal")
    eixo.set_axis_off()

    diametro_pt_base = DIAMETRO_UNIDADES / (EIXO_MAX - EIXO_MIN) * LADO_IN * 72.0
    posicoes, rotulos = _layout_rotulos(mapa, diametro_pt_base)
    raios = [RAIO_UNIDADES * float(ponto.get("tamanho", 1.0)) for ponto in mapa["pontos"]]
    _desenhar_eixos(eixo, posicoes, raios)

    # Depois as bolhas (zorder 3). O eixo deixa livre o disco inteiro, então a
    # bolha aparece limpa, sem traço atravessando o nome. O contorno branco fino
    # separa bolhas sobrepostas.
    for indice, ponto in enumerate(mapa["pontos"]):
        tamanho = float(ponto.get("tamanho", 1.0))
        diametro_pt = diametro_pt_base * tamanho
        cor = ponto.get("cor") or PALETA[indice % len(PALETA)]
        eixo.scatter(
            [posicoes[indice][0]],
            [posicoes[indice][1]],
            s=diametro_pt**2,
            c=[cor],
            edgecolors="white",
            linewidths=CONTORNO_BOLHA_PT,
            clip_on=False,
            zorder=ZORDER_BOLHA,
        )

    # Depois todos os nomes, para nenhuma bolha cobrir um nome já escrito.
    halo = [path_effects.withStroke(linewidth=HALO_NOME_PT, foreground="white")]
    for info in rotulos:
        info["artista"] = eixo.text(
            info["x"],
            info["y"],
            "\n".join(info["linhas"]),
            ha="center",
            va="center",
            multialignment="center",
            fontsize=info["tamanho_fonte"],
            fontfamily=FONTE,
            color=COR_TEXTO,
            linespacing=1.15,
            path_effects=halo,
            clip_on=False,
            zorder=ZORDER_NOME,
        )

    # Rótulos dos polos, fora das pontas das setas. Os horizontais andam para
    # logo depois das novas pontas (folga de 20 px); os verticais não mudam.
    px_por_unidade = LADO_IN * DPI / (EIXO_MAX - EIXO_MIN)
    folga_rotulo_h = FOLGA_ROTULO_H_PX / px_por_unidade
    x_polo_neg = (EIXO_MIN - EIXO_EXT_H - folga_rotulo_h) / (EIXO_MAX - EIXO_MIN)
    x_polo_pos = (EIXO_MAX + EIXO_EXT_H + folga_rotulo_h) / (EIXO_MAX - EIXO_MIN)
    definicoes_polos = [
        (mapa["horizontal"]["negativo"], x_polo_neg, 0.5, "right", "center"),
        (mapa["horizontal"]["positivo"], x_polo_pos, 0.5, "left", "center"),
        (mapa["vertical"]["positivo"], 0.5, 1.008, "center", "bottom"),
        (mapa["vertical"]["negativo"], 0.5, -0.008, "center", "top"),
    ]
    textos_polo = []
    for texto, x, y, alinhamento_h, alinhamento_v in definicoes_polos:
        textos_polo.append(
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
                zorder=ZORDER_ROTULO,
            )
        )

    # Título abaixo do gráfico. 0,80 in = 160 px sob a base: a bolha de 1
    # unidade de raio (104 px) deixa 56 px de folga. O texto de 20 pt ocupa
    # ~58 px e ainda sobra margem até o rodapé (≥ 60 px).
    texto_titulo = eixo.text(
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
        zorder=ZORDER_ROTULO,
    )

    return {
        "fig": fig,
        "eixo": eixo,
        "posicoes": posicoes,
        "rotulos": rotulos,
        "polos": textos_polo,
        "titulo": texto_titulo,
        "diametro_pt_base": diametro_pt_base,
    }


def desenhar(mapa: dict, png: Path, svg: Path) -> None:
    construcao = _construir(mapa)
    fig = construcao["fig"]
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
