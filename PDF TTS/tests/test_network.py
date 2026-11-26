"""Falha de rede na síntese deve ser rápida e em português (B01)."""

from __future__ import annotations

import asyncio
import time
from pathlib import Path

import pytest

import pdf_tts.tts.edge as edge_module
from pdf_tts.build import _synthesize_unique
from pdf_tts.state import StateStore
from pdf_tts.tts.base import NETWORK_ERROR_MESSAGE, TTSNetworkError
from pdf_tts.tts.edge import EdgeBackend


class _OfflineCommunicate:
    def __init__(self, *_args, **_kwargs) -> None:
        pass

    async def save(self, _path: str) -> None:
        raise OSError("network is unreachable")


class _OfflineBackend:
    voice = "falsa"

    async def synthesize(self, _text: str, force: bool = False):
        raise OSError("network is unreachable")


def test_offline_synthesis_fails_fast(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(edge_module.edge_tts, "Communicate", _OfflineCommunicate)
    backend = EdgeBackend(
        "pt-BR-FranciscaNeural",
        "-5%",
        cache_root=tmp_path / "cache",
        retries=5,
        timeout=30.0,
    )

    started = time.time()
    with pytest.raises(TTSNetworkError) as error:
        asyncio.run(backend.synthesize("Texto único para não bater no cache."))
    elapsed = time.time() - started

    assert str(error.value) == NETWORK_ERROR_MESSAGE
    assert elapsed < 20


def test_build_propagates_offline_oserror(tmp_path: Path) -> None:
    unique = {"k": {"text": "texto", "lesson_id": "S01", "chunk_id": "c1"}}
    with StateStore(tmp_path / "state.db") as state:
        started = time.time()
        with pytest.raises(TTSNetworkError) as error:
            asyncio.run(_synthesize_unique(_OfflineBackend(), state, unique, force=False))
        elapsed = time.time() - started
    assert str(error.value) == NETWORK_ERROR_MESSAGE
    assert elapsed < 20
