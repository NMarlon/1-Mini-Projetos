"""Testes da fila de jobs: progresso, erro amigável, log e cache wav."""

from __future__ import annotations

import json
import time
import types
from pathlib import Path

import pdf_tts.jobs as jobs_module
from pdf_tts.discover import Chapter, Discovery
from pdf_tts.generic import ConvertOptions
from pdf_tts.jobs import JobManager, _friendly_error, _should_update
from pdf_tts.tts.base import NETWORK_ERROR_MESSAGE, TTSBackendError, TTSNetworkError


def _discovery(pdf: Path) -> Discovery:
    return Discovery(
        pdf=pdf,
        title="Livro de teste",
        total_pages=1,
        text_pages=1,
        text_page_numbers=[1],
        image_only_pages=[],
        body_size=10.0,
        chapters=[Chapter(number=1, title="Parte 01", start_page=1, end_page=1)],
        structure="fallback",
        confidence="baixa",
        profile="auto",
        profile_used="fallback",
        warnings=[],
    )


def _wait(manager: JobManager, job_id: str, statuses: set[str], timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    job = manager.get(job_id) or {}
    while time.time() < deadline:
        job = manager.get(job_id) or {}
        if job.get("status") in statuses:
            return job
        time.sleep(0.05)
    return job


def _create_job(manager: JobManager, tmp_path: Path, discovery: Discovery) -> str:
    pdf = tmp_path / "livro.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    analysis = tmp_path / "analysis.json"
    analysis.write_text(json.dumps(discovery.to_dict()), encoding="utf-8")
    return manager.create(pdf, analysis, discovery, ConvertOptions())


def test_should_update_throttles_synthesis_but_not_assembly() -> None:
    last = {"stage": "sintetizando", "current": 10, "message": "c10"}
    assert _should_update("sintetizando", 11, 100, last, "c10") is False
    assert _should_update("sintetizando", 15, 100, last, "c10") is True
    assert _should_update("sintetizando", 100, 100, last, "c10") is True
    assert _should_update("sintetizando", 11, 100, last, "outra mensagem") is True

    assembly = {"stage": "montando", "current": 2, "message": "montando capítulo 2 de 9"}
    assert _should_update("montando", 2, 10, assembly, "montando capítulo 2 de 9") is True
    assert _should_update("montando", 3, 10, assembly, "montando capítulo 3 de 9") is True
    assert _should_update("extraindo", 0, 1, {"stage": "", "current": -1}, "lendo") is True


def test_friendly_error_hides_network_traceback() -> None:
    assert _friendly_error(TTSNetworkError("falhou")) == NETWORK_ERROR_MESSAGE
    assert "tentativas" not in _friendly_error(TTSBackendError("falha após 5 tentativas"))
    assert _friendly_error(ValueError("PDF protegido por senha.")) == "PDF protegido por senha."
    assert "RuntimeError" not in _friendly_error(RuntimeError("deu ruim"))


def test_failed_job_writes_log_and_clean_message(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(jobs_module, "ROOT", tmp_path)

    def explode(*_args, **_kwargs):
        raise RuntimeError("falha proposital")

    monkeypatch.setattr(jobs_module, "convert_pdf", explode)
    manager = JobManager(tmp_path / "cache" / "jobs.db")
    job_id = _create_job(manager, tmp_path, _discovery(tmp_path / "livro.pdf"))

    job = _wait(manager, job_id, {"error"})
    assert job["status"] == "error"
    assert "RuntimeError:" not in job["message"]
    assert f"Detalhes técnicos em logs/job-{job_id}.log." in job["message"]
    log_file = tmp_path / "logs" / f"job-{job_id}.log"
    assert log_file.exists()
    assert "Traceback" in log_file.read_text(encoding="utf-8")
    manager.connection.close()


def test_successful_job_removes_wav_cache(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(jobs_module, "ROOT", tmp_path)
    cache_dir = tmp_path / "cache" / "auto_teste"
    wav_dir = cache_dir / "wav"
    wav_dir.mkdir(parents=True)
    (wav_dir / "a.wav").write_bytes(b"wav")

    project = types.SimpleNamespace(cache_dir=cache_dir)

    def fake_convert(*_args, **_kwargs):
        return {
            "project": project,
            "coverage": {"chunks": 3},
            "output_dir": tmp_path / "output" / "livro",
            "manifest": tmp_path / "manifest.json",
        }

    monkeypatch.setattr(jobs_module, "convert_pdf", fake_convert)
    manager = JobManager(tmp_path / "cache" / "jobs.db")
    job_id = _create_job(manager, tmp_path, _discovery(tmp_path / "livro.pdf"))

    job = _wait(manager, job_id, {"done"})
    assert job["status"] == "done"
    assert not wav_dir.exists()
    manager.connection.close()
