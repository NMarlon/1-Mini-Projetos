"""Testes básicos da API local."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

import pdf_tts.api as api_module
from pdf_tts.api import app, estimate_required_bytes
from pdf_tts.generic import cache_key_for_pdf


def _pdf(path: Path) -> Path:
    styles = getSampleStyleSheet()
    heading = ParagraphStyle("H", parent=styles["Heading1"], fontSize=24, leading=30)
    body = ParagraphStyle("B", parent=styles["BodyText"], fontSize=11, leading=15)
    document = SimpleDocTemplate(str(path), pagesize=A4)
    document.build(
        [
            Paragraph("Capítulo 1 — Abertura", heading),
            Paragraph("Este é um texto de teste com conteúdo suficiente para extração.", body),
        ]
    )
    return path


def test_health_and_defaults() -> None:
    client = TestClient(app)
    health = client.get("/api/health").json()
    assert health["ok"] is True
    assert health["app"] == "pathway-pdf-tts"
    assert health["version"] == "0.3.1"
    defaults = client.get("/api/defaults").json()
    assert defaults["voice"].startswith("pt-BR-")
    assert defaults["rate"] == "-5%"
    assert defaults["profile"] == "auto"


def test_index_and_assets() -> None:
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_analyze_pdf(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "teste.pdf")
    client = TestClient(app)
    with pdf.open("rb") as handle:
        response = client.post(
            "/api/analyze",
            files={"file": ("Teste.pdf", handle, "application/pdf")},
            data={"chapter_mode": "auto", "chapter_size": "10", "profile": "auto"},
        )
    assert response.status_code == 200, response.text
    payload = response.json()
    discovery = payload["discovery"]
    assert discovery["total_pages"] == 1
    assert discovery["chapters"]
    assert discovery["text_pages"] == 1
    assert discovery["profile"] == "auto"

    reanalysis = client.post(
        "/api/reanalyze",
        json={"upload_id": payload["upload_id"], "profile": "generic"},
    )
    assert reanalysis.status_code == 200, reanalysis.text
    updated = reanalysis.json()["discovery"]
    assert updated["profile"] == "generic"
    assert updated["chapters"]


def test_rejects_invalid_content_mode(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "modo.pdf")
    client = TestClient(app)
    with pdf.open("rb") as handle:
        response = client.post(
            "/api/analyze",
            files={"file": ("Modo.pdf", handle, "application/pdf")},
        )
    upload_id = response.json()["upload_id"]
    job = client.post(
        "/api/jobs",
        json={
            "upload_id": upload_id,
            "chapter_mode": "auto",
            "content_mode": "invalido",
        },
    )
    assert job.status_code == 400


def test_logs_are_limited_to_known_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(api_module, "LOG_DIR", tmp_path)
    (tmp_path / "app.log").write_text("linha de teste\n", encoding="utf-8")
    client = TestClient(app)
    response = client.get("/api/logs/app.log")
    assert response.status_code == 200
    assert "linha de teste" in response.text
    download = client.get("/api/logs/app.log?download=1")
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]
    assert client.get("/api/logs/segredo.txt").status_code == 404


def test_estimate_required_bytes_has_floor_and_growth() -> None:
    assert estimate_required_bytes(0) == 1024**3
    assert estimate_required_bytes(1) == 1024**3
    assert estimate_required_bytes(113) == int(0.5 * 1024**3) + 20 * 1024**2 * 113
    assert estimate_required_bytes(1000) > estimate_required_bytes(113)


def test_analyze_rejects_low_disk(tmp_path: Path, monkeypatch) -> None:
    pdf = _pdf(tmp_path / "disco.pdf")
    monkeypatch.setattr(api_module, "_disk_free_bytes", lambda: 100 * 1024 * 1024)
    client = TestClient(app)
    with pdf.open("rb") as handle:
        response = client.post(
            "/api/analyze",
            files={"file": ("Disco.pdf", handle, "application/pdf")},
        )
    assert response.status_code == 507
    detail = response.json()["detail"]
    assert detail.startswith("Espaço em disco insuficiente. Este livro precisa de cerca de")
    assert "Libere espaço e tente de novo." in detail


def test_create_job_rejects_low_disk(tmp_path: Path, monkeypatch) -> None:
    pdf = _pdf(tmp_path / "job-disco.pdf")
    client = TestClient(app)
    with pdf.open("rb") as handle:
        analysis = client.post(
            "/api/analyze",
            files={"file": ("JobDisco.pdf", handle, "application/pdf")},
        )
    upload_id = analysis.json()["upload_id"]
    monkeypatch.setattr(api_module, "_disk_free_bytes", lambda: 100 * 1024 * 1024)
    response = client.post("/api/jobs", json={"upload_id": upload_id})
    assert response.status_code == 507
    assert "Espaço em disco insuficiente" in response.json()["detail"]


def test_encrypted_pdf_returns_friendly_password_message(tmp_path: Path) -> None:
    pdf = tmp_path / "protegido.pdf"
    source = _pdf(tmp_path / "base.pdf")
    writer = PdfWriter()
    for page in PdfReader(str(source)).pages:
        writer.add_page(page)
    writer.encrypt("segredo")
    with pdf.open("wb") as handle:
        writer.write(handle)

    client = TestClient(app)
    with pdf.open("rb") as handle:
        response = client.post(
            "/api/analyze",
            files={"file": ("Protegido.pdf", handle, "application/pdf")},
        )
    assert response.status_code == 400
    assert response.json()["detail"] == api_module.PASSWORD_MESSAGE
    assert "File has not been decrypted" not in response.text


def test_cache_clean_removes_only_idle_job_caches(tmp_path: Path, monkeypatch) -> None:
    cache_root = tmp_path / "cache"
    pdf = tmp_path / "ativo.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    active_key = cache_key_for_pdf(pdf)
    active = cache_root / active_key / "wav"
    active.mkdir(parents=True)
    (active / "a.wav").write_bytes(b"a" * 100)
    stale = cache_root / "auto_estale" / "work"
    stale.mkdir(parents=True)
    (stale / "b.wav").write_bytes(b"b" * 200)

    monkeypatch.setattr(api_module, "ROOT", tmp_path)
    monkeypatch.setattr(
        api_module.manager,
        "list",
        lambda limit=50: [{"status": "running", "pdf_path": str(pdf)}],
    )

    client = TestClient(app)
    response = client.post("/api/cache/clean")
    assert response.status_code == 200
    payload = response.json()
    assert payload["freed_bytes"] == 200
    assert payload["freed_human"] == "200 B"
    assert active.exists()
    assert not (cache_root / "auto_estale").exists()


def test_human_bytes_picks_unit_and_pt_br_decimal() -> None:
    assert api_module._human_bytes(0) == "0 B"
    assert api_module._human_bytes(512) == "512 B"
    assert api_module._human_bytes(2048) == "2,0 KB"
    assert api_module._human_bytes(24_713_830) == "23,6 MB"
    assert api_module._human_bytes(247_138_300) == "235,7 MB"
    assert api_module._human_bytes(3_000_000_000) == "2,8 GB"
