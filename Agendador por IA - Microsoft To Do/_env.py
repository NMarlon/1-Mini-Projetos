"""Limpeza de sys.path para o venv do projeto vencer.

O harness do OpenCode exporta PYTHONPATH apontando para o site-packages do
Hermes; sem isso, imports de terceiros podem resolver fora do .venv. Este
módulo só usa a stdlib e deve ser importado antes de qualquer dependência.
"""
from __future__ import annotations

import os
import sys


def scrub() -> None:
    raw = os.environ.get("PYTHONPATH")
    if not raw:
        return
    for entry in raw.split(os.pathsep):
        if not entry:
            continue
        try:
            while entry in sys.path:
                sys.path.remove(entry)
        except ValueError:
            pass


scrub()
