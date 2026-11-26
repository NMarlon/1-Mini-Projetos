"""E054: tqdm não pode derrubar a síntese quando o stream morre."""

from __future__ import annotations

import pdf_tts.build as build_module


class _BrokenStream:
    def flush(self) -> None:
        raise OSError(22, "Invalid argument")

    def write(self, text: str) -> int:
        raise OSError(22, "Invalid argument")


def test_progress_stream_falls_back_when_stderr_is_broken(monkeypatch) -> None:
    monkeypatch.setattr(build_module.sys, "stderr", _BrokenStream())
    assert build_module._progress_stream() is None
    progress = build_module._make_progress(3, "teste")
    build_module._advance_progress(progress, 1, 0)
    progress.close()


def test_progress_stream_uses_working_stderr(monkeypatch) -> None:
    monkeypatch.setattr(build_module.sys, "stderr", None)
    assert build_module._progress_stream() is None
