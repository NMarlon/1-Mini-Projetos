"""Launcher da interface local do Pathway PDF TTS."""

from __future__ import annotations

import faulthandler
import json
import logging
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

from pdf_tts.config import ROOT

APP_ID = "pathway-pdf-tts"
APP_VERSION = "0.3.1"
PORT_START = 8765
PORT_END = 8795
PORT_TIMEOUT = 0.15
LAST_PORT_FILE = ROOT / "cache" / "last-port.txt"
_LOG_HANDLE = None
_CRASH_HANDLE = None
_LOGGING_READY = False


def _stream_ok(stream) -> bool:
    if stream is None:
        return False
    try:
        stream.flush()
    except (OSError, ValueError):
        return False
    return True


def _ensure_streams() -> None:
    """No .exe com --noconsole, sys.stdout/stderr são None; uvicorn exige streams."""
    global _LOG_HANDLE
    if _stream_ok(sys.stdout) and _stream_ok(sys.stderr):
        return
    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    if _LOG_HANDLE is None:
        _LOG_HANDLE = (log_dir / "launcher.log").open("a", encoding="utf-8", buffering=1)
    if not _stream_ok(sys.stdout):
        sys.stdout = _LOG_HANDLE
    if not _stream_ok(sys.stderr):
        sys.stderr = _LOG_HANDLE


def _sanitize_environment() -> list[str]:
    """Remove caminhos de terceiros que sequestram o pacote ``pdf_tts`` (B07)."""
    raw_pythonpath = os.environ.get("PYTHONPATH", "")
    path_entries = {
        os.path.normcase(os.path.abspath(item))
        for item in raw_pythonpath.split(os.pathsep)
        if item.strip()
    }

    removed_env = []
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"):
        if os.environ.pop(name, None) is not None:
            removed_env.append(name)

    package_dir = Path(__file__).resolve().parent
    kept: list[str] = []
    for entry in sys.path:
        if entry:
            normalized = os.path.normcase(os.path.abspath(entry))
            if normalized in path_entries:
                continue
        try:
            candidate = (Path(entry or ".") / "pdf_tts").resolve()
        except (OSError, RuntimeError):
            kept.append(entry)
            continue
        if candidate.is_dir() and candidate != package_dir:
            continue
        kept.append(entry)
    if len(kept) != len(sys.path):
        sys.path[:] = kept
    return removed_env


def _configure_logging() -> None:
    global _CRASH_HANDLE, _LOGGING_READY
    if _LOGGING_READY:
        return
    _LOGGING_READY = True
    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(getattr(handler, "_pathway_tts", False) for handler in root.handlers):
        handler = RotatingFileHandler(
            log_dir / "app.log",
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        handler._pathway_tts = True  # type: ignore[attr-defined]
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        root.addHandler(handler)
    _CRASH_HANDLE = (log_dir / "crash.log").open("a", encoding="utf-8", buffering=1)
    faulthandler.enable(_CRASH_HANDLE)


def _free_port(start: int = PORT_START) -> int:
    for port in range(start, PORT_END + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError("Não encontrei uma porta livre para a interface.")


def _read_last_port() -> int | None:
    try:
        value = int(LAST_PORT_FILE.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return value if PORT_START <= value <= PORT_END else None


def _write_last_port(port: int) -> None:
    try:
        LAST_PORT_FILE.parent.mkdir(parents=True, exist_ok=True)
        LAST_PORT_FILE.write_text(f"{port}\n", encoding="utf-8")
    except OSError:
        pass


def _health(port: int, timeout: float = PORT_TIMEOUT) -> dict:
    url = f"http://127.0.0.1:{port}/api/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            if response.status != 200:
                return {}
            return json.loads(response.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - porta livre ou outro serviço
        return {}


def _find_existing_instance() -> int | None:
    last = _read_last_port()
    candidates = ([last] if last is not None else []) + [
        port for port in range(PORT_START, PORT_END + 1) if port != last
    ]
    for port in candidates:
        data = _health(port)
        if data.get("app") == APP_ID:
            return port
    return None


def _wait_health(port: int, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _health(port, timeout=0.8).get("ok"):
            return True
        time.sleep(0.3)
    return False


def open_url(url: str) -> None:
    """Abre o navegador sem passar por cmd.exe (evita janelas de console)."""
    if os.name == "nt":
        os.startfile(url)  # noqa: S606 - URL local
    else:
        webbrowser.open(url)


def open_output_folder() -> None:
    output = ROOT / "output"
    output.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.startfile(str(output))  # noqa: S606 - pasta local do projeto


def run_serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    _ensure_streams()
    _configure_logging()
    import uvicorn

    logging.getLogger("pdf_tts.launcher").info("servidor manual em http://%s:%s", host, port)
    uvicorn.run("pdf_tts.api:app", host=host, port=port, log_level="warning")


def _show_existing_message(url: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        print(f"O Pathway PDF TTS já está aberto em {url}")
        return
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(
        "Pathway PDF TTS",
        f"O Pathway PDF TTS já está aberto.\n\nA interface foi aberta no navegador:\n{url}",
    )
    root.destroy()


def _show_splash():
    """Janela imediata de abertura; o Tk real só é criado no fim (B04)."""
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        return None
    root = tk.Tk()
    root.title("Pathway PDF TTS")
    root.geometry("480x160")
    root.resizable(False, False)
    root.configure(padx=22, pady=18)
    label = ttk.Label(
        root,
        text="Abrindo o Pathway PDF TTS…",
        font=("Segoe UI", 13, "bold"),
        wraplength=430,
    )
    label.pack(anchor="w")
    hint = ttk.Label(root, text="Procurando uma janela já aberta…", wraplength=430)
    hint.pack(anchor="w", pady=(10, 0))
    root.update_idletasks()
    root.update()
    return root, label, hint


def _splash_message(splash, text: str) -> None:
    if splash is None:
        return
    root, _label, hint = splash
    try:
        hint.configure(text=text)
        root.update_idletasks()
        root.update()
    except Exception:  # noqa: BLE001 - janela já fechada
        pass


def _close_splash(splash) -> None:
    if splash is None:
        return
    try:
        splash[0].destroy()
    except Exception:  # noqa: BLE001 - janela já fechada
        pass


def _splash_error(splash, text: str) -> None:
    if splash is None:
        print(text)
        return
    try:
        import tkinter as tk  # noqa: F401 - mantém a janela viva
        from tkinter import ttk
    except ImportError:
        print(text)
        return
    root, label, hint = splash
    try:
        label.configure(text=text, foreground="#b42318")
        hint.configure(text="Feche esta janela e abra o programa novamente.")
        ttk.Button(root, text="Fechar", command=root.destroy).pack(anchor="e", pady=(14, 0))
        root.update_idletasks()
        root.mainloop()
    except Exception:  # noqa: BLE001 - janela já fechada
        print(text)


def run_gui() -> int:
    _ensure_streams()
    _configure_logging()
    _sanitize_environment()
    logger = logging.getLogger("pdf_tts.launcher")

    splash = _show_splash()
    try:
        existing = _find_existing_instance()
        if existing:
            url = f"http://127.0.0.1:{existing}/"
            logger.info("instância já aberta na porta %s", existing)
            _write_last_port(existing)
            _close_splash(splash)
            open_url(url)
            _show_existing_message(url)
            return 0

        import uvicorn

        _splash_message(splash, "Preparando o servidor…")
        port = _free_port()
        config = uvicorn.Config("pdf_tts.api:app", host="127.0.0.1", port=port, log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, name="pathway-tts-server", daemon=True)
        thread.start()
        _write_last_port(port)
        logger.info("servidor iniciado na porta %s", port)

        url = f"http://127.0.0.1:{port}/"
        _splash_message(splash, "Iniciando a interface. Isso pode levar alguns segundos…")
        if not _wait_health(port):
            logger.error("a interface não respondeu na porta %s", port)
            _splash_error(
                splash,
                "Não foi possível iniciar a interface. Feche esta janela e abra o "
                "programa novamente.",
            )
            return 1
        _close_splash(splash)
        open_url(url)
    except Exception as exc:  # noqa: BLE001 - mostramos na janela em vez de sumir
        logger.exception("falha ao abrir a interface")
        _splash_error(
            splash,
            f"Não foi possível iniciar a interface.\n\n{exc}",
        )
        return 1

    try:
        import tkinter as tk
        from tkinter import messagebox, ttk
    except ImportError:
        print(f"Pathway PDF TTS rodando em {url}. Feche esta janela para encerrar.")
        try:
            thread.join()
        except KeyboardInterrupt:
            pass
        return 0

    root = tk.Tk()
    root.title("Pathway PDF TTS")
    root.geometry("500x300")
    root.resizable(False, False)
    root.configure(padx=18, pady=16)

    ttk.Label(
        root,
        text="Pathway PDF TTS está rodando",
        font=("Segoe UI", 16, "bold"),
    ).pack(anchor="w")
    ttk.Label(
        root,
        text="A interface abriu no navegador. Mantenha esta janela aberta enquanto usa o app.",
        wraplength=450,
    ).pack(anchor="w", pady=(6, 8))
    warning = ttk.Label(
        root,
        text="Se você fechar esta janela, o navegador perde a conexão.",
        foreground="#b42318",
        wraplength=450,
    )
    warning.pack(anchor="w", pady=(0, 10))
    ttk.Label(root, text=url, foreground="#2457d6").pack(anchor="w", pady=(0, 14))

    status = ttk.Label(root, text="Servidor ativo.", foreground="#087443")
    status.pack(anchor="w", pady=(0, 8))

    buttons = ttk.Frame(root)
    buttons.pack(fill="x", pady=(8, 0))
    ttk.Button(buttons, text="Abrir interface", command=lambda: open_url(url)).pack(
        side="left", padx=(0, 8)
    )
    ttk.Button(buttons, text="Abrir pasta dos áudios", command=open_output_folder).pack(
        side="left", padx=(0, 8)
    )
    ttk.Button(buttons, text="Sair", command=root.destroy).pack(side="left")

    def check_server() -> None:
        if not thread.is_alive():
            status.configure(text="O servidor parou. Feche e abra o app novamente.", foreground="#b42318")
        else:
            root.after(3000, check_server)

    def on_close() -> None:
        if not messagebox.askokcancel(
            "Fechar o Pathway PDF TTS?",
            "Se fechar agora, o navegador perde a conexão e uma conversão em andamento será interrompida.\n\n"
            "Deseja realmente fechar?",
        ):
            return
        server.should_exit = True
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.after(3000, check_server)
    root.mainloop()
    server.should_exit = True
    logger.info("app encerrado")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_gui())
