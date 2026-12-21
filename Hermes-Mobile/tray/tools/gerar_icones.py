"""Gera os icones .ico do TrayProjects (executar uma vez, nao no runtime).

Uso: python gerar_icones.py <pasta_de_saida>
Saida: app.ico/app-off.ico de cada projeto e hub.ico.
Nao e chamado pelo tray; os .ico gerados sao commitados.
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

S = 256
SIZES = [(16, 16), (32, 32), (48, 48), (64, 64)]


def font(size):
    for name in ("arialbd.ttf", "segoeuib.ttf", "calibrib.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def canvas(bg):
    im = Image.new("RGBA", (S, S), bg)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, S - 5, S - 5), radius=52, outline=(255, 255, 255, 38), width=4)
    return im, d


def hermes():
    im, d = canvas("#0B1F3A")
    d.arc((46, 46, 210, 210), start=200, end=340, fill="#3B82F6", width=16)
    d.text((128, 126), "H", font=font(150), fill="white", anchor="mm")
    return im


def painel():
    im, d = canvas("#0B2E1F")
    bars = [(70, 150), (112, 96), (154, 60)]
    for x, h in bars:
        d.rounded_rectangle((x, 196 - h, x + 44, 196), radius=10, fill="#22C55E")
    d.rectangle((60, 204, 196, 210), fill="#22C55E")
    return im


def vigia():
    im, d = canvas("#2A1A05")
    d.arc((44, 74, 212, 182), start=200, end=340, fill="#F59E0B", width=14)
    d.arc((44, 74, 212, 182), start=20, end=160, fill="#F59E0B", width=14)
    d.ellipse((100, 100, 156, 156), fill="#F59E0B")
    d.ellipse((116, 116, 140, 140), fill="#2A1A05")
    return im


def opencode():
    im, d = canvas("#1E1B2E")
    d.text((128, 128), "</>", font=font(112), fill="#8B5CF6", anchor="mm")
    return im


def hub():
    im, d = canvas("#111827")
    colors = ["#3B82F6", "#22C55E", "#F59E0B", "#8B5CF6"]
    left, top, gap, cell = 56, 56, 18, 63
    for i, color in enumerate(colors):
        x = left + (i % 2) * (cell + gap)
        y = top + (i // 2) * (cell + gap)
        d.rounded_rectangle((x, y, x + cell, y + cell), radius=12, fill=color)
    return im


def off(base):
    im = base.copy().convert("RGBA")
    # escurece levemente e desenha anel + barra vermelhos (visivel em 16px)
    overlay = Image.new("RGBA", (S, S), (0, 0, 0, 90))
    im = Image.alpha_composite(im, overlay)
    d = ImageDraw.Draw(im)
    d.ellipse((12, 12, S - 13, S - 13), outline="#DC2626", width=18)
    d.line((64, 192, 192, 64), fill="#DC2626", width=20)
    return im


def save(im, path):
    # Frames PNG no ICO nao sao lidos por System.Drawing.Icon (GDI+/PowerShell 5.1) em 16-64 px;
    # os frames tem de ser DIB/BMP (bitmap_format="bmp").
    im.save(path, format="ICO", sizes=SIZES, bitmap_format="bmp")
    print("ok", path)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "icons")
    symbol = sys.argv[2] if len(sys.argv) > 2 else "all"
    out = os.path.abspath(out)
    os.makedirs(out, exist_ok=True)
    items = {
        "hermes": hermes(),
        "painel": painel(),
        "vigia": vigia(),
        "opencode": opencode(),
    }
    if symbol == "all":
        for name, im in items.items():
            save(im, os.path.join(out, name + ".ico"))
            save(off(im), os.path.join(out, name + "-off.ico"))
    else:
        if symbol not in items:
            raise SystemExit("simbolo desconhecido: " + symbol)
        im = items[symbol]
        save(im, os.path.join(out, "app.ico"))
        save(off(im), os.path.join(out, "app-off.ico"))
    save(hub(), os.path.join(out, "hub.ico"))


if __name__ == "__main__":
    main()
