"""Launcher: ambiente limpo (B07) e varredura rápida de portas (B04)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pdf_tts.launcher as launcher


def test_sanitize_environment_drops_foreign_pdf_tts(tmp_path: Path, monkeypatch) -> None:
    fake = tmp_path / "fake"
    (fake / "pdf_tts").mkdir(parents=True)
    (fake / "pdf_tts" / "__init__.py").write_text("", encoding="utf-8")
    other = tmp_path / "outro-pacote"
    other.mkdir()

    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(fake), str(other)]))
    monkeypatch.setenv("PYTHONHOME", str(fake))
    monkeypatch.setenv("PYTHONSTARTUP", str(fake / "startup.py"))
    monkeypatch.setattr(sys, "path", list(sys.path))
    sys.path.insert(0, str(other))
    sys.path.insert(0, str(fake))

    removed = launcher._sanitize_environment()

    assert set(removed) == {"PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"}
    assert "PYTHONPATH" not in os.environ
    assert "PYTHONHOME" not in os.environ
    assert "PYTHONSTARTUP" not in os.environ
    assert str(fake) not in sys.path
    assert str(other) not in sys.path
    import pdf_tts  # noqa: PLC0415 - confirma que o pacote do projeto segue importável

    assert pdf_tts.__file__ is not None


def test_find_existing_instance_checks_last_port_first(monkeypatch) -> None:
    calls: list[int] = []

    def fake_health(port: int, timeout: float = launcher.PORT_TIMEOUT) -> dict:
        calls.append(port)
        return {"app": launcher.APP_ID} if port == 8790 else {}

    monkeypatch.setattr(launcher, "_read_last_port", lambda: 8790)
    monkeypatch.setattr(launcher, "_health", fake_health)

    assert launcher._find_existing_instance() == 8790
    assert calls == [8790]


def test_find_existing_instance_keeps_full_range(monkeypatch) -> None:
    calls: list[int] = []

    def fake_health(port: int, timeout: float = launcher.PORT_TIMEOUT) -> dict:
        calls.append(port)
        return {}

    monkeypatch.setattr(launcher, "_read_last_port", lambda: None)
    monkeypatch.setattr(launcher, "_health", fake_health)

    assert launcher._find_existing_instance() is None
    assert calls == list(range(8765, 8796))
