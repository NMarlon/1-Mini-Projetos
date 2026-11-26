"""API local da interface one-click do Pathway PDF TTS."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Annotated, Any

import edge_tts
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf.errors import FileNotDecryptedError
from starlette.concurrency import run_in_threadpool

from pdf_tts.config import ROOT, load_projects
from pdf_tts.discover import Discovery, discover_pdf
from pdf_tts.generic import ConvertOptions, cache_key_for_pdf
from pdf_tts.jobs import JobManager

logger = logging.getLogger("pdf_tts.api")

APP_ID = "pathway-pdf-tts"
APP_VERSION = "0.3.1"
MAX_UPLOAD_BYTES = 500 * 1024 * 1024
UPLOAD_CHUNK = 1024 * 1024

PASSWORD_MESSAGE = (
    "Este PDF está protegido por senha. Remova a senha (ou salve uma cópia sem "
    "proteção) e envie de novo."
)

KB = 1024
MB = 1024 * KB
GB = 1024 * MB

WEB_DIR = Path(__file__).parent / "web"
UPLOAD_DIR = ROOT / "input" / "uploads"
ANALYSIS_DIR = ROOT / "cache" / "uploads"
LOG_DIR = ROOT / "logs"
LOG_FILES = {"app.log", "launcher.log", "crash.log", "launcher-error.log"}
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Pathway PDF TTS", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
manager = JobManager(ROOT / "cache" / "jobs.db")


class ChapterIn(BaseModel):
    title: str = ""
    start_page: int = Field(ge=1)
    end_page: int = Field(ge=1)


class JobIn(BaseModel):
    upload_id: str
    chapter_mode: str = "auto"
    chapter_size: int = 10
    chapters: list[ChapterIn] | None = None
    content_mode: str = "auto"
    profile: str = "auto"
    voice: str | None = None
    rate: str | None = None


class ReanalyzeIn(BaseModel):
    upload_id: str
    profile: str = "auto"


def _valid_profile(profile: str) -> str:
    return profile if profile in {"auto", "pathway", "generic"} else "auto"


def _valid_content_mode(mode: str) -> str:
    if mode not in {"auto", "all", "raw"}:
        raise HTTPException(status_code=400, detail="Modo de conteúdo inválido.")
    return mode


def estimate_required_bytes(pages: int) -> int:
    """Espaço aproximado para converter um livro de ``pages`` páginas.

    A medição da auditoria deu ~2,8 GB de pico para 113 páginas. A regra
    abaixo (0,5 GB + 20 MB/página, mínimo 1 GB) cobre esse caso com folga.
    """
    return max(GB, int(0.5 * GB) + 20 * MB * max(0, int(pages)))


def _human_bytes(value: int) -> str:
    """Formata bytes escolhendo a unidade (B/KB/MB abaixo de 1 GB, GB acima)."""
    if value < KB:
        return f"{value} B"
    if value < MB:
        return f"{value / KB:.1f} KB".replace(".", ",")
    if value < GB:
        return f"{value / MB:.1f} MB".replace(".", ",")
    return f"{value / GB:.1f} GB".replace(".", ",")


def _disk_free_bytes() -> int:
    return shutil.disk_usage(ROOT).free


def _check_disk_space(pages: int) -> None:
    need = estimate_required_bytes(pages)
    free = _disk_free_bytes()
    if free < need:
        raise HTTPException(
            status_code=507,
            detail=(
                "Espaço em disco insuficiente. Este livro precisa de cerca de "
                f"{_human_bytes(need)} livres e há {_human_bytes(free)}. "
                "Libere espaço e tente de novo."
            ),
        )


def _pdf_read_error(exc: BaseException, action: str = "ler") -> str:
    text = str(exc)
    lowered = text.lower()
    if (
        isinstance(exc, FileNotDecryptedError)
        or "not been decrypted" in lowered
        or "protegido por senha" in lowered
        or "password" in lowered
    ):
        return PASSWORD_MESSAGE
    return f"Não foi possível {action} o PDF: {text}"


def _dir_size(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
        except OSError:
            continue
    return total


def _clean_auto_caches(cache_root: Path, active_keys: set[str]) -> tuple[int, list[str]]:
    """Apaga caches ``auto_*`` que não pertencem a um job em andamento."""
    if not cache_root.exists():
        return 0, []
    freed = 0
    removed: list[str] = []
    for child in sorted(cache_root.iterdir()):
        if not child.is_dir() or not child.name.startswith("auto_"):
            continue
        if child.name in active_keys:
            continue
        size = _dir_size(child)
        try:
            shutil.rmtree(child)
        except OSError:
            logger.warning("não foi possível apagar o cache %s", child)
            continue
        freed += size
        removed.append(child.name)
    return freed, removed


def _fix_title(discovery: Discovery, original: str) -> None:
    title = discovery.title.strip()
    if (
        not title
        or len(title) < 3
        or title.isdigit()
        or re.fullmatch(r"[0-9a-f-]{8,}", title, re.IGNORECASE)
    ):
        discovery.title = Path(original).stem


async def _save_upload(file: UploadFile, target: Path) -> int:
    size = 0
    header = b""
    with target.open("wb") as handle:
        while True:
            chunk = await file.read(UPLOAD_CHUNK)
            if not chunk:
                break
            if not header:
                header = chunk[:5]
            size += len(chunk)
            if size > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail="O PDF passa de 500 MB; divida o arquivo antes de converter.",
                )
            handle.write(chunk)
    if size < 1000:
        raise HTTPException(status_code=400, detail="O arquivo parece vazio ou inválido.")
    if header != b"%PDF-":
        raise HTTPException(status_code=400, detail="O arquivo enviado não é um PDF válido.")
    return size


def _analysis_payload(discovery: Discovery, original: str) -> dict[str, Any]:
    payload = discovery.to_dict()
    payload["original_name"] = original
    return payload


def _write_analysis(upload_id: str, discovery: Discovery, original: str) -> Path:
    analysis_path = ANALYSIS_DIR / f"{upload_id}.json"
    analysis_path.write_text(
        json.dumps(_analysis_payload(discovery, original), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return analysis_path


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "app": APP_ID, "version": APP_VERSION}


@app.get("/api/logs/{name}")
def get_log(name: str, download: bool = False) -> FileResponse:
    """Abre ou baixa um log conhecido, sem expor caminhos arbitrários."""
    if name not in LOG_FILES:
        raise HTTPException(status_code=404, detail="Log não encontrado.")
    path = (LOG_DIR / name).resolve()
    if LOG_DIR.resolve() not in path.parents or not path.exists():
        raise HTTPException(status_code=404, detail="Log não encontrado.")
    return FileResponse(
        path,
        media_type="text/plain; charset=utf-8",
        filename=name if download else None,
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/defaults")
def defaults() -> dict[str, Any]:
    project_defaults, _ = load_projects()
    return {
        "voice": project_defaults.get("voice", "pt-BR-FranciscaNeural"),
        "rate": project_defaults.get("rate", "-5%"),
        "chapter_size": 10,
        "profile": "auto",
    }


@app.post("/api/analyze")
async def analyze(
    file: Annotated[UploadFile, File()],
    chapter_mode: Annotated[str, Form()] = "auto",
    chapter_size: Annotated[int, Form()] = 10,
    profile: Annotated[str, Form()] = "auto",
) -> dict[str, Any]:
    original = Path(file.filename or "documento.pdf").name
    if not original.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")
    profile = _valid_profile(profile)
    _check_disk_space(0)

    upload_id = uuid.uuid4().hex[:12]
    target = UPLOAD_DIR / f"{upload_id}.pdf"
    started = time.time()
    try:
        size = await _save_upload(file, target)
        logger.info(
            "upload recebido id=%s nome=%r tamanho=%.1fMB perfil=%s",
            upload_id,
            original,
            size / (1024 * 1024),
            profile,
        )
        discovery = await run_in_threadpool(
            discover_pdf,
            target,
            chapter_mode,
            chapter_size,
            None,
            profile,
        )
        _check_disk_space(discovery.total_pages)
    except HTTPException:
        target.unlink(missing_ok=True)
        raise
    except Exception as exc:  # noqa: BLE001 - devolvemos mensagem amigável
        target.unlink(missing_ok=True)
        logger.exception("falha ao analisar upload id=%s nome=%r", upload_id, original)
        raise HTTPException(status_code=400, detail=_pdf_read_error(exc)) from exc

    _fix_title(discovery, original)
    analysis_path = _write_analysis(upload_id, discovery, original)
    logger.info(
        "análise ok id=%s páginas=%d capítulos=%d estrutura=%s perfil=%s segundos=%.1f",
        upload_id,
        discovery.total_pages,
        len(discovery.chapters),
        discovery.structure,
        discovery.profile_used,
        time.time() - started,
    )
    return {
        "upload_id": upload_id,
        "filename": original,
        "analysis_path": str(analysis_path),
        "discovery": discovery.to_dict(),
    }


@app.post("/api/reanalyze")
async def reanalyze(request: ReanalyzeIn) -> dict[str, Any]:
    pdf_path = UPLOAD_DIR / f"{request.upload_id}.pdf"
    analysis_path = ANALYSIS_DIR / f"{request.upload_id}.json"
    if not pdf_path.exists() or not analysis_path.exists():
        raise HTTPException(status_code=404, detail="Upload não encontrado; envie o PDF novamente.")
    profile = _valid_profile(request.profile)
    previous = json.loads(analysis_path.read_text(encoding="utf-8"))
    original = str(previous.get("original_name") or pdf_path.name)
    started = time.time()
    try:
        discovery = await run_in_threadpool(
            discover_pdf,
            pdf_path,
            "auto",
            10,
            None,
            profile,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("falha na reanálise id=%s", request.upload_id)
        raise HTTPException(status_code=400, detail=_pdf_read_error(exc, "reler")) from exc
    _fix_title(discovery, original)
    _write_analysis(request.upload_id, discovery, original)
    logger.info(
        "reanálise id=%s perfil=%s estrutura=%s capítulos=%d segundos=%.1f",
        request.upload_id,
        profile,
        discovery.structure,
        len(discovery.chapters),
        time.time() - started,
    )
    return {"upload_id": request.upload_id, "filename": original, "discovery": discovery.to_dict()}


@app.post("/api/jobs")
def create_job(request: JobIn) -> dict[str, Any]:
    pdf_path = UPLOAD_DIR / f"{request.upload_id}.pdf"
    analysis_path = ANALYSIS_DIR / f"{request.upload_id}.json"
    if not pdf_path.exists() or not analysis_path.exists():
        raise HTTPException(status_code=404, detail="Upload não encontrado; envie o PDF novamente.")
    discovery = Discovery.from_dict(json.loads(analysis_path.read_text(encoding="utf-8")))
    _check_disk_space(discovery.total_pages)
    manual = None
    chapter_mode = request.chapter_mode
    if chapter_mode == "manual":
        if not request.chapters:
            raise HTTPException(status_code=400, detail="Informe os capítulos manuais.")
        manual = [chapter.model_dump() for chapter in request.chapters]
    options = ConvertOptions(
        chapter_mode=chapter_mode,
        chapter_size=request.chapter_size,
        manual_chapters=manual,
        content_mode=_valid_content_mode(request.content_mode),
        profile=_valid_profile(request.profile),
        voice=request.voice,
        rate=request.rate,
    )
    job_id = manager.create(pdf_path, analysis_path, discovery, options)
    logger.info("job criado id=%s upload=%s modo=%s", job_id, request.upload_id, options.content_mode)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    job = manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job não encontrado.")
    result = dict(job)
    result.pop("options_json", None)
    result.pop("coverage_json", None)
    options = json.loads(job.get("options_json") or "{}")
    result["options"] = options
    try:
        result["coverage"] = json.loads(job.get("coverage_json") or "null")
    except json.JSONDecodeError:
        result["coverage"] = None
    output_dir = job.get("output_dir")
    if output_dir and Path(output_dir).exists():
        result["files"] = sorted(path.name for path in Path(output_dir).glob("*.mp3"))
        result["files"] += sorted(path.name for path in Path(output_dir).glob("*.m4b"))
        result["files"] += sorted(path.name for path in Path(output_dir).glob("*.srt"))
    else:
        result["files"] = []
    return result


@app.get("/api/jobs")
def list_jobs() -> dict[str, Any]:
    jobs = []
    for job in manager.list():
        jobs.append(
            {
                "id": job["id"],
                "pdf_name": job["pdf_name"],
                "title": job["title"],
                "status": job["status"],
                "stage": job["stage"],
                "current": job["current"],
                "total": job["total"],
                "created_at": job["created_at"],
                "output_dir": job["output_dir"],
            }
        )
    return {"jobs": jobs}


@app.post("/api/cache/clean")
def clean_cache() -> dict[str, Any]:
    """Limpa caches de livros que não estão sendo convertidos agora."""
    active_keys: set[str] = set()
    for job in manager.list(10_000):
        if job["status"] not in {"queued", "running"}:
            continue
        try:
            active_keys.add(cache_key_for_pdf(Path(job["pdf_path"])))
        except OSError:
            continue
    freed, removed = _clean_auto_caches(ROOT / "cache", active_keys)
    logger.info("limpeza de cache: %d bytes em %d pasta(s)", freed, len(removed))
    return {
        "freed_bytes": freed,
        "freed_human": _human_bytes(freed),
        "removed": removed,
    }


@app.post("/api/open-folder")
def open_folder(payload: dict[str, str]) -> dict[str, Any]:
    job_id = payload.get("job_id", "")
    job = manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job não encontrado.")
    output_dir = job.get("output_dir")
    if not output_dir or not Path(output_dir).exists():
        raise HTTPException(status_code=404, detail="A pasta de saída ainda não existe.")
    path = Path(output_dir).resolve()
    output_root = (ROOT / "output").resolve()
    if output_root not in path.parents and path != output_root:
        raise HTTPException(status_code=400, detail="Pasta fora da área permitida.")
    if os.name == "nt":
        os.startfile(str(path))  # noqa: S606 - caminho validado e local
    else:
        raise HTTPException(status_code=400, detail="Abrir pasta é suportado apenas no Windows.")
    return {"ok": True, "path": str(path)}


@app.get("/api/voices")
async def voices() -> dict[str, Any]:
    try:
        catalog = await edge_tts.list_voices()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"Edge TTS indisponível: {exc}") from exc
    pt_br = [
        {
            "name": voice.get("ShortName"),
            "gender": voice.get("Gender"),
            "locale": voice.get("Locale"),
        }
        for voice in catalog
        if str(voice.get("Locale", "")).lower() == "pt-br"
    ]
    return {"voices": sorted(pt_br, key=lambda item: str(item["name"]))}
