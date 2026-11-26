"""Protocolo de backend TTS."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

NETWORK_ERROR_MESSAGE = (
    "Sem conexão com a internet. O app precisa de internet para gerar as vozes. "
    "Verifique sua conexão e tente de novo."
)


class TTSBackendError(RuntimeError):
    """Falha permanente ao sintetizar um chunk."""


class TTSNetworkError(TTSBackendError):
    """Falha de conexão: não adianta repetir a tentativa."""


@dataclass
class SynthesisResult:
    path: Path
    duration: float
    cached: bool
    attempts: int


class TTSBackend(Protocol):
    name: str

    def cache_key(self, text: str) -> str: ...

    async def synthesize(self, text: str, force: bool = False) -> SynthesisResult: ...
