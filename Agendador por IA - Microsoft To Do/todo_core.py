"""Núcleo do Agendador To Do (P-08 / F3).

Responsabilidades:
- config não secreta (config.json);
- authorization code + PKCE, public client, sem client secret;
- token store DPAPI (escopo do usuário) + ACL + escrita atômica + lock;
- renovação proativa (5 min antes) com rotação do refresh token;
- leitura de listas/tarefas do Microsoft Graph;
- escrita de tarefas (criar/editar/concluir/apagar) com auditoria local.

Nada aqui grava token em texto claro, em variável de ambiente ou em log.
"""
from __future__ import annotations

import _env  # noqa: F401  (limpa PYTHONPATH antes de imports de terceiros)

import ctypes
import base64
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.parse import quote, urlencode

import requests

APP_NAME = "AgendadorToDo"
PROJECT_DIR = Path(__file__).resolve().parent

LOGIN_BASE = "https://login.microsoftonline.com"
GRAPH_BASE = "https://graph.microsoft.com/v1.0"
DEFAULT_AUTHORITY = "consumers"
# Fonte única da mensagem acionável de sessão inválida (UI, keepalive, MCP).
LOGIN_MESSAGE = "Abra INICIAR.bat e faça login no Agendador To Do."
DEFAULT_SCOPES = "Tasks.ReadWrite User.Read offline_access openid profile"
DEFAULT_PORT = 8791

REFRESH_LIFETIME_DAYS = 90
REFRESH_WINDOW_SECONDS = 300  # renova 5 min antes de expirar

GUID_RE = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")

_REAUTH_ERRORS = {
    "invalid_grant",
    "interaction_required",
    "consent_required",
    "login_required",
}


# --------------------------------------------------------------------------
# Erros acionáveis
# --------------------------------------------------------------------------
class TodoError(Exception):
    """Erro base do projeto."""


class ConfigError(TodoError):
    pass


class NotLoggedIn(TodoError):
    pass


class ReauthRequired(TodoError):
    """Refresh token inválido/revogado: o usuário precisa entrar de novo."""


class TokenStoreError(TodoError):
    pass


class OAuthError(TodoError):
    def __init__(self, error: str, description: str = "", status: int | None = None):
        self.error = error
        self.description = description
        self.status = status
        super().__init__(f"{error}: {description}" if description else error)


class GraphError(TodoError):
    pass


class GraphAuthError(GraphError):
    pass


# --------------------------------------------------------------------------
# Caminhos e config
# --------------------------------------------------------------------------
def config_path() -> Path:
    """config.json do projeto. TODO_CONFIG é aceito para testes (path, não segredo)."""
    override = os.environ.get("TODO_CONFIG")
    return Path(override).expanduser() if override else (PROJECT_DIR / "config.json")


def data_dir() -> Path:
    """Pasta de dados. TODO_HOME é aceito apenas para testes/isolamento de path."""
    override = os.environ.get("TODO_HOME")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        raise TodoError("LOCALAPPDATA não definido; não sei onde guardar o token.")
    return Path(base) / APP_NAME


def token_path() -> Path:
    return data_dir() / "token.bin"


def lock_path() -> Path:
    return data_dir() / "token.lock"


def status_path() -> Path:
    return data_dir() / "status.json"


def runtime_path() -> Path:
    return data_dir() / "runtime.json"


def valid_client_id(value: str) -> bool:
    return bool(GUID_RE.match((value or "").strip()))


@dataclass
class Config:
    client_id: str = ""
    port: int = DEFAULT_PORT
    scopes: str = DEFAULT_SCOPES
    authority: str = DEFAULT_AUTHORITY

    def __post_init__(self) -> None:
        self.client_id = (self.client_id or "").strip()
        self.scopes = (self.scopes or DEFAULT_SCOPES).strip()
        self.authority = (self.authority or DEFAULT_AUTHORITY).strip().strip("/")
        try:
            self.port = int(self.port)
        except (TypeError, ValueError):
            self.port = DEFAULT_PORT

    @property
    def client_configured(self) -> bool:
        return valid_client_id(self.client_id)

    def redirect_uri(self, port: int | None = None) -> str:
        return f"http://localhost:{port or self.port}/callback"


def load_config() -> Config:
    path = config_path()
    if not path.exists():
        return Config()
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"config.json ilegível: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("config.json deve conter um objeto JSON.")
    return Config(
        client_id=str(raw.get("client_id", "")),
        port=raw.get("port", DEFAULT_PORT),
        scopes=str(raw.get("scopes", DEFAULT_SCOPES)),
        authority=str(raw.get("authority", DEFAULT_AUTHORITY)),
    )


def save_config(cfg: Config) -> None:
    payload = {
        "client_id": cfg.client_id.strip(),
        "port": cfg.port,
        "scopes": cfg.scopes,
        "authority": cfg.authority,
    }
    atomic_write_bytes(
        config_path(),
        (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    )


# --------------------------------------------------------------------------
# DPAPI (CryptProtectData / CryptUnprotectData), escopo do usuário
# --------------------------------------------------------------------------
_ENTROPY = b"AgendadorToDo/v1"
_CRYPTPROTECT_UI_FORBIDDEN = 0x1

if os.name == "nt":
    from ctypes import wintypes

    class _DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB),
        wintypes.LPCWSTR,
        ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DATA_BLOB),
    ]
    _crypt32.CryptProtectData.restype = wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB),
        ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DATA_BLOB),
    ]
    _crypt32.CryptUnprotectData.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p


def _blob(data: bytes) -> tuple["_DATA_BLOB", ctypes.Array[Any]]:
    buf = ctypes.create_string_buffer(data, len(data))
    return _DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def dpapi_protect(data: bytes, description: str = "AgendadorToDo token") -> bytes:
    if os.name != "nt":
        raise TodoError("DPAPI só existe no Windows.")
    in_blob, _in_buf = _blob(data)
    entropy, _ent_buf = _blob(_ENTROPY)
    out = _DATA_BLOB()
    ok = _crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        description,
        ctypes.byref(entropy),
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(out),
    )
    if not ok:
        raise OSError(ctypes.get_last_error(), "CryptProtectData falhou")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        _kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


def dpapi_unprotect(blob: bytes) -> bytes:
    if os.name != "nt":
        raise TodoError("DPAPI só existe no Windows.")
    in_blob, _in_buf = _blob(blob)
    entropy, _ent_buf = _blob(_ENTROPY)
    out = _DATA_BLOB()
    description = wintypes.LPWSTR()
    ok = _crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        ctypes.byref(description),
        ctypes.byref(entropy),
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(out),
    )
    if description:
        _kernel32.LocalFree(ctypes.cast(description, ctypes.c_void_p))
    if not ok:
        raise OSError(ctypes.get_last_error(), "CryptUnprotectData falhou")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        _kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


# --------------------------------------------------------------------------
# Arquivo: escrita atômica, ACL, lock
# --------------------------------------------------------------------------
def atomic_write_bytes(path: Path, data: bytes) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def harden_acl(path: Path) -> bool:
    """Restringe o caminho ao usuário atual via icacls. Não fatal."""
    if os.name != "nt":
        return False
    user = os.environ.get("USERNAME")
    if not user:
        return False
    path = Path(path)
    grant = f"{user}:(OI)(CI)F" if path.is_dir() else f"{user}:F"
    try:
        proc = subprocess.run(
            ["icacls", str(path), "/inheritance:r", "/grant:r", grant],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=20,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def ensure_data_dir() -> Path:
    directory = data_dir()
    created = not directory.exists()
    directory.mkdir(parents=True, exist_ok=True)
    if created:
        harden_acl(directory)
    return directory


@contextmanager
def token_lock() -> Iterator[None]:
    """Lock exclusivo entre processos (UI, keepalive, futura MCP)."""
    ensure_data_dir()
    path = lock_path()
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.fstat(fd).st_size == 0:
            os.write(fd, b"\0")
        os.lseek(fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt

                os.lseek(fd, 0, os.SEEK_SET)
                try:
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
    finally:
        os.close(fd)


# --------------------------------------------------------------------------
# Token store
# --------------------------------------------------------------------------
@dataclass
class TokenRecord:
    refresh_token: str
    access_token: str = ""
    token_type: str = "Bearer"
    expires_at: float = 0.0
    account: str = ""
    last_refresh: str = ""
    refresh_expires_at: str = ""
    scopes: str = ""
    client_id: str = ""

    def is_access_valid(self, min_seconds: int = REFRESH_WINDOW_SECONDS) -> bool:
        return bool(self.access_token) and (self.expires_at - time.time()) > min_seconds


def save_token(record: TokenRecord) -> None:
    """Cifra e grava o token. Sobrescreve o blob anterior (refresh antigo some)."""
    ensure_data_dir()
    payload = json.dumps(asdict(record), ensure_ascii=False).encode("utf-8")
    atomic_write_bytes(token_path(), dpapi_protect(payload))


def load_token() -> TokenRecord | None:
    path = token_path()
    if not path.exists():
        return None
    try:
        raw = dpapi_unprotect(path.read_bytes())
    except OSError as exc:
        raise TokenStoreError(
            "token.bin não pôde ser decifrado (outro usuário/máquina ou arquivo "
            f"corrompido): {exc}. Apague o arquivo e entre de novo."
        ) from exc
    try:
        data = json.loads(raw.decode("utf-8"))
        refresh = str(data.get("refresh_token") or "")
        if not refresh:
            raise ValueError("refresh_token ausente")
        return TokenRecord(
            refresh_token=refresh,
            access_token=str(data.get("access_token") or ""),
            token_type=str(data.get("token_type") or "Bearer"),
            expires_at=float(data.get("expires_at") or 0.0),
            account=str(data.get("account") or ""),
            last_refresh=str(data.get("last_refresh") or ""),
            refresh_expires_at=str(data.get("refresh_expires_at") or ""),
            scopes=str(data.get("scopes") or ""),
            client_id=str(data.get("client_id") or ""),
        )
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise TokenStoreError(f"token.bin inválido: {exc}. Entre de novo.") from exc


def delete_token() -> bool:
    try:
        token_path().unlink()
        return True
    except FileNotFoundError:
        return False


# --------------------------------------------------------------------------
# Configurações locais (settings.json) — lidas a cada chamada, sem cache
# --------------------------------------------------------------------------
DEFAULT_SETTINGS: dict[str, bool] = {"allow_write": True, "allow_delete": True}
# Fail-closed: arquivo existente mas ilegível/corrompido bloqueia escrita e delete.
INVALID_SETTINGS: dict[str, bool] = {"allow_write": False, "allow_delete": False}
INVALID_SETTINGS_MESSAGE = (
    "Configuração de acesso inválida; escrita bloqueada até corrigir"
)
# Última versão de settings.json já avisada no stderr (evita poluir o log do MCP).
_SETTINGS_WARNED: tuple[str, int, int] | None = None


def settings_path() -> Path:
    return data_dir() / "settings.json"


def _coerce_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on", "sim"}
    return default


def _parse_settings(text: str) -> dict[str, bool] | None:
    """Converte o texto de settings.json; None se não for um objeto JSON válido."""
    try:
        raw = json.loads(text)
    except ValueError:
        return None
    if not isinstance(raw, dict):
        return None
    return {
        "allow_write": _coerce_bool(
            raw.get("allow_write"), DEFAULT_SETTINGS["allow_write"]
        ),
        "allow_delete": _coerce_bool(
            raw.get("allow_delete"), DEFAULT_SETTINGS["allow_delete"]
        ),
    }


def _settings_signature(path: Path) -> tuple[str, int, int] | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return (str(path), stat.st_mtime_ns, stat.st_size)


def _warn_invalid_settings(path: Path, why: str) -> None:
    """Aviso acionável no stderr; uma vez por versão do arquivo."""
    global _SETTINGS_WARNED
    signature = _settings_signature(path)
    if signature is not None and signature == _SETTINGS_WARNED:
        return
    _SETTINGS_WARNED = signature
    print(
        f"AVISO {APP_NAME}: {path} inválido ({why}); escrita e exclusão "
        "bloqueadas até corrigir o arquivo.",
        file=sys.stderr,
        flush=True,
    )


def settings_problem() -> str:
    """'' quando settings.json falta ou é válido; mensagem curta se está corrompido.

    A UI usa isto para avisar o Marlon sem precisar reinterpretar o arquivo.
    """
    path = settings_path()
    if not path.exists():
        return ""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:
        return f"Não consegui ler settings.json ({exc.__class__.__name__})."
    if _parse_settings(text) is None:
        return "settings.json está corrompido (JSON inválido)."
    return ""


def load_settings() -> dict[str, bool]:
    """Lê settings.json agora (sem cache).

    - ausente    -> os dois True (default do app; cria o arquivo);
    - válido     -> exatamente o que está no arquivo;
    - corrompido -> os dois False (fail-closed), aviso no stderr e o arquivo
      NÃO é sobrescrito (o Marlon corrige e as opções voltam ao normal).
    """
    path = settings_path()
    if not path.exists():
        settings = dict(DEFAULT_SETTINGS)
        save_settings(**settings)
        return settings
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:
        _warn_invalid_settings(path, exc.__class__.__name__)
        return dict(INVALID_SETTINGS)
    parsed = _parse_settings(text)
    if parsed is None:
        _warn_invalid_settings(path, "JSON inválido")
        return dict(INVALID_SETTINGS)
    return parsed


def save_settings(allow_write: bool = True, allow_delete: bool = True) -> None:
    ensure_data_dir()
    payload = {"allow_write": bool(allow_write), "allow_delete": bool(allow_delete)}
    atomic_write_bytes(
        settings_path(),
        (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    )


# --------------------------------------------------------------------------
# Auditoria (audit.jsonl) — só metadados, nunca token/header/corpo
# --------------------------------------------------------------------------
AUDIT_MAX_READ = 20
_AUDIT_FIELDS = ("at", "action", "list_id", "task_id", "title")


def audit_path() -> Path:
    return data_dir() / "audit.jsonl"


def audit(action: str, list_id: str, task_id: str, title: str = "") -> None:
    """Anexa uma linha JSONL. Falha de auditoria não derruba a operação."""
    entry = {
        "at": iso_now(),
        "action": str(action or ""),
        "list_id": str(list_id or ""),
        "task_id": str(task_id or ""),
        "title": str(title or ""),
    }
    try:
        ensure_data_dir()
        line = json.dumps(entry, ensure_ascii=False, separators=(",", ":"))
        with audit_path().open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
    except OSError:
        pass


def read_audit(limit: int = AUDIT_MAX_READ) -> list[dict[str, str]]:
    """Últimas `limit` linhas do audit.jsonl, em ordem cronológica."""
    path = audit_path()
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    entries: list[dict[str, str]] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if isinstance(data, dict):
            entries.append({field: str(data.get(field) or "") for field in _AUDIT_FIELDS})
    return entries[-_as_int(limit, AUDIT_MAX_READ, 1):]


# --------------------------------------------------------------------------
# OAuth 2.0 authorization code + PKCE
# --------------------------------------------------------------------------
def create_pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest())
        .rstrip(b"=")
        .decode("ascii")
    )
    return verifier, challenge


def create_state() -> str:
    return secrets.token_urlsafe(32)


def authorize_url(
    config: Config,
    state: str,
    challenge: str,
    redirect_uri: str,
) -> str:
    params = {
        "client_id": config.client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "response_mode": "query",
        "scope": config.scopes,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return (
        f"{LOGIN_BASE}/{config.authority}/oauth2/v2.0/authorize?"
        + urlencode(params)
    )


def _post_token(authority: str, payload: dict[str, str]) -> dict[str, Any]:
    url = f"{LOGIN_BASE}/{authority}/oauth2/v2.0/token"
    try:
        response = requests.post(
            url,
            data=payload,
            timeout=30,
            headers={"Accept": "application/json"},
        )
    except requests.RequestException as exc:
        raise OAuthError("network_error", f"Falha de rede ao falar com a Microsoft: {exc}") from exc
    try:
        body = response.json()
    except ValueError:
        body = {}
    if response.status_code >= 400 or "error" in body:
        raise OAuthError(
            str(body.get("error") or f"http_{response.status_code}"),
            str(body.get("error_description") or response.text[:400]),
            response.status_code,
        )
    if not body.get("access_token"):
        raise OAuthError("invalid_response", "A resposta não trouxe access_token.")
    return body


def _record_from_response(
    body: dict[str, Any],
    config: Config,
    previous: TokenRecord | None = None,
) -> TokenRecord:
    now = datetime.now(timezone.utc)
    refresh_token = str(body.get("refresh_token") or "")
    if not refresh_token and previous is not None:
        refresh_token = previous.refresh_token
    if not refresh_token:
        raise OAuthError(
            "no_refresh_token",
            "A Microsoft não devolveu refresh_token. Confira o escopo "
            "'offline_access' no config.json e no app registration.",
        )
    try:
        expires_in = int(body.get("expires_in") or 3600)
    except (TypeError, ValueError):
        expires_in = 3600
    return TokenRecord(
        refresh_token=refresh_token,
        access_token=str(body.get("access_token") or ""),
        token_type=str(body.get("token_type") or "Bearer"),
        expires_at=time.time() + expires_in,
        account=(previous.account if previous else ""),
        last_refresh=iso_now(now),
        refresh_expires_at=iso_now(now + timedelta(days=REFRESH_LIFETIME_DAYS)),
        scopes=str(body.get("scope") or (previous.scopes if previous else config.scopes)),
        client_id=config.client_id,
    )


def exchange_code(
    config: Config,
    code: str,
    redirect_uri: str,
    code_verifier: str,
) -> TokenRecord:
    body = _post_token(
        config.authority,
        {
            "grant_type": "authorization_code",
            "client_id": config.client_id,
            "code": code,
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
            "scope": config.scopes,
        },
    )
    return _record_from_response(body, config)


def refresh_record(record: TokenRecord, config: Config) -> TokenRecord:
    """Troca o refresh token por um novo par. Em invalid_grant, apaga o token."""
    try:
        body = _post_token(
            config.authority,
            {
                "grant_type": "refresh_token",
                "client_id": config.client_id,
                "refresh_token": record.refresh_token,
            },
        )
    except OAuthError as exc:
        if exc.error in _REAUTH_ERRORS:
            try:
                delete_token()
            except OSError:
                pass
            raise ReauthRequired(
                "A sessão da Microsoft expirou ou foi revogada (invalid_grant). "
                "Abra INICIAR.bat e clique em 'Entrar com Microsoft' novamente "
                "(entre de novo)."
            ) from exc
        raise
    return _record_from_response(body, config, previous=record)


def get_access_token(config: Config, force_refresh: bool = False) -> str:
    """Devolve access token válido; renova proativamente 5 min antes de expirar."""
    with token_lock():
        record = load_token()
        if record is None:
            raise NotLoggedIn(
                "Sem token salvo. Abra INICIAR.bat e clique em 'Entrar com Microsoft'."
            )
        if not force_refresh and record.is_access_valid():
            return record.access_token
        new_record = refresh_record(record, config)
        save_token(new_record)
        return new_record.access_token


def token_status() -> dict[str, Any]:
    """Status para a UI/keepalive. Nunca devolve o token."""
    empty = {
        "logged_in": False,
        "account": "",
        "last_refresh": "",
        "refresh_expires_at": "",
        "access_expires_at": "",
        "auto_renew": False,
        "error": "",
    }
    try:
        record = load_token()
    except TokenStoreError as exc:
        empty["error"] = str(exc)
        return empty
    if record is None:
        return empty
    refresh_expires = record.refresh_expires_at
    if not refresh_expires and record.last_refresh:
        try:
            last = datetime.fromisoformat(record.last_refresh)
            refresh_expires = iso_now(last + timedelta(days=REFRESH_LIFETIME_DAYS))
        except ValueError:
            refresh_expires = ""
    return {
        "logged_in": True,
        "account": record.account,
        "last_refresh": record.last_refresh,
        "refresh_expires_at": refresh_expires,
        "access_expires_at": (
            datetime.fromtimestamp(record.expires_at, timezone.utc).isoformat()
            if record.expires_at
            else ""
        ),
        "auto_renew": bool(record.refresh_token),
        "error": "",
    }


def write_status(
    *,
    ok: bool,
    mode: str,
    account: str = "",
    last_refresh: str = "",
    message: str = "",
) -> None:
    payload = {
        "ok": bool(ok),
        "mode": mode,
        "account": account,
        "last_refresh": last_refresh,
        "refresh_expires_at": token_status().get("refresh_expires_at", ""),
        "checked_at": iso_now(),
        "message": message,
    }
    try:
        atomic_write_bytes(
            status_path(),
            (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        )
    except OSError:
        pass


# --------------------------------------------------------------------------
# Microsoft Graph (somente leitura)
# --------------------------------------------------------------------------
def _graph_get(url: str, access_token: str, attempts: int = 3) -> dict[str, Any]:
    if not url.startswith("http"):
        url = GRAPH_BASE + url
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }
    for attempt in range(attempts):
        try:
            response = requests.get(url, headers=headers, timeout=30)
        except requests.RequestException as exc:
            raise GraphError(f"Falha de rede ao falar com o Graph: {exc}") from exc
        if response.status_code == 401:
            raise GraphAuthError(
                "O Graph recusou o token (401). Ele pode ter expirado; a renovação "
                "automática deve resolver na próxima tentativa."
            )
        if response.status_code == 429 and attempt < attempts - 1:
            try:
                wait = float(response.headers.get("Retry-After", "2"))
            except ValueError:
                wait = 2.0
            time.sleep(min(max(wait, 1.0), 10.0))
            continue
        if response.status_code >= 400:
            detail = ""
            try:
                detail = response.json().get("error", {}).get("message", "")
            except ValueError:
                detail = response.text[:300]
            raise GraphError(f"Graph HTTP {response.status_code}: {detail}")
        try:
            return response.json()
        except ValueError as exc:
            raise GraphError("O Graph devolveu uma resposta que não é JSON.") from exc
    raise GraphError("O Graph continuou limitando (429) após as tentativas.")


def _paginate(
    first_url: str, access_token: str, max_pages: int = 50
) -> tuple[list[dict[str, Any]], bool]:
    items: list[dict[str, Any]] = []
    url: str | None = first_url
    pages = 0
    while url and pages < max_pages:
        data = _graph_get(url, access_token)
        value = data.get("value")
        if isinstance(value, list):
            items.extend(value)
        url = data.get("@odata.nextLink")
        pages += 1
    return items, bool(url)


def fetch_me(access_token: str) -> dict[str, str]:
    data = _graph_get(
        "/me?$select=displayName,mail,userPrincipalName", access_token
    )
    return {
        "display_name": str(data.get("displayName") or ""),
        "email": str(data.get("mail") or data.get("userPrincipalName") or ""),
    }


def count_list_tasks(access_token: str, list_id: str) -> tuple[int, int, bool]:
    tasks, truncated = _paginate(
        f"/me/todo/lists/{list_id}/tasks?$select=id,status&$top=100",
        access_token,
    )
    open_count = sum(1 for task in tasks if task.get("status") != "completed")
    return len(tasks), open_count, truncated


def _with_refresh(
    operation: Callable[..., Any], access_token: str, *args: Any, **kwargs: Any
) -> Any:
    """Roda uma leitura Graph; em 401 renova com force_refresh e tenta 1× mais.

    Se a renovação forçada falhar ou o 401 persistir, levanta ReauthRequired.
    """
    try:
        return operation(access_token, *args, **kwargs)
    except GraphAuthError:
        fresh = _force_refresh_access_token()
        try:
            return operation(fresh, *args, **kwargs)
        except GraphAuthError as exc:
            raise ReauthRequired(LOGIN_MESSAGE) from exc


def _force_refresh_access_token() -> str:
    """Renova o token uma vez via get_access_token(force_refresh=True)."""
    try:
        return get_access_token(load_config(), force_refresh=True)
    except ReauthRequired:
        raise
    except NotLoggedIn as exc:
        raise ReauthRequired(LOGIN_MESSAGE) from exc


def list_todo_lists(
    access_token: str, include_counts: bool = False
) -> list[dict[str, Any]]:
    """Lista as listas do To Do. Por padrão, uma única chamada ao Graph.

    include_counts=False (default): só `GET /me/todo/lists?$top=100` — sem
    contar tarefas de cada lista (N+1). include_counts=True mantém o
    comportamento antigo (total/open/truncated por lista) fora do caminho
    crítico do painel/MCP.
    """
    lists, _ = _paginate("/me/todo/lists?$top=100", access_token)
    result: list[dict[str, Any]] = []
    for item in lists:
        list_id = str(item.get("id") or "")
        if not list_id:
            continue
        entry: dict[str, Any] = {
            "id": list_id,
            "display_name": str(item.get("displayName") or "(sem nome)"),
            "well_known": str(item.get("wellKnownListName") or "none"),
            "is_shared": bool(item.get("isShared")),
        }
        if include_counts:
            total, open_count, truncated = count_list_tasks(access_token, list_id)
            entry["total"] = total
            entry["open"] = open_count
            entry["truncated"] = truncated
        result.append(entry)
    return result


# Campos enxutos pedidos na listagem de tarefas (F4 / MCP).
TASK_SELECT = (
    "id,title,status,importance,dueDateTime,completedDateTime,"
    "createdDateTime,lastModifiedDateTime"
)
DEFAULT_TASK_LIMIT = 50
DEFAULT_MAX_PAGES = 10


def _as_int(value: Any, default: int, minimum: int = 1) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, number)


def _list_tasks_once(
    access_token: str,
    list_id: str,
    *,
    include_completed: bool,
    limit: int,
    max_pages: int,
) -> dict[str, Any]:
    quoted = quote(list_id, safe="")
    url: str | None = (
        f"/me/todo/lists/{quoted}/tasks?$select={TASK_SELECT}&$top=100"
    )
    matching: list[dict[str, Any]] = []
    pages = 0
    while url and pages < max_pages:
        data = _graph_get(url, access_token)
        value = data.get("value")
        if isinstance(value, list):
            for task in value:
                if not isinstance(task, dict):
                    continue
                if include_completed or task.get("status") != "completed":
                    matching.append(task)
        url = data.get("@odata.nextLink")
        pages += 1
    # `url` não vazio = restaram páginas não lidas (teto de páginas atingido).
    truncated = bool(url)
    has_more = len(matching) > limit or truncated
    return {"tasks": matching[:limit], "has_more": has_more}


def list_tasks(
    access_token: str,
    list_id: str,
    include_completed: bool = True,
    limit: int = DEFAULT_TASK_LIMIT,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> dict[str, Any]:
    """Lista tarefas de uma lista. Filtro de concluídas no cliente; segue nextLink.

    Devolve {"tasks": [...], "has_more": bool}. $select enxuto.
    401 → uma tentativa com renovação forçada; se falhar, ReauthRequired.
    """
    if not list_id:
        raise GraphError("list_id vazio; informe o id da lista.")
    return _with_refresh(
        _list_tasks_once,
        access_token,
        list_id,
        include_completed=bool(include_completed),
        limit=_as_int(limit, DEFAULT_TASK_LIMIT, 1),
        max_pages=_as_int(max_pages, DEFAULT_MAX_PAGES, 1),
    )


def _get_task_once(
    access_token: str,
    list_id: str,
    task_id: str,
    *,
    include_checklist: bool,
) -> dict[str, Any]:
    base = (
        f"/me/todo/lists/{quote(list_id, safe='')}/tasks/{quote(task_id, safe='')}"
    )
    task = _graph_get(base, access_token)
    result: dict[str, Any] = dict(task)
    if include_checklist:
        checklist, _ = _paginate(base + "/checklistItems", access_token)
        result["checklistItems"] = checklist
    return result


def get_task(
    access_token: str,
    list_id: str,
    task_id: str,
    include_checklist: bool = True,
) -> dict[str, Any]:
    """Detalhe de uma tarefa + checklist (chamada separada em /checklistItems).

    Sem $expand inventado. 401 → renovação forçada uma vez; se falhar, ReauthRequired.
    """
    if not list_id:
        raise GraphError("list_id vazio; informe o id da lista.")
    if not task_id:
        raise GraphError("task_id vazio; informe o id da tarefa.")
    return _with_refresh(
        _get_task_once,
        access_token,
        list_id,
        task_id,
        include_checklist=bool(include_checklist),
    )


# --------------------------------------------------------------------------
# Microsoft Graph — escrita de tarefas (F4 / T-P08-004)
# --------------------------------------------------------------------------
IMPORTANCE_VALUES = {"low", "normal", "high"}
UPDATABLE_FIELDS = ("title", "body", "dueDateTime", "importance")


def _graph_error_detail(response: requests.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text[:300]
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            parts = (str(error.get("code") or ""), str(error.get("message") or ""))
            text = " ".join(part for part in parts if part)
            if text:
                return text
        if isinstance(error, str) and error:
            return error
    return str(body)[:300]


def _graph_request(
    method: str,
    url: str,
    access_token: str,
    json_body: dict[str, Any] | None = None,
    attempts: int = 3,
) -> dict[str, Any]:
    """Chamada Graph com método arbitrário.

    401 → um `force_refresh` e nova tentativa (uma única vez).
    429 → espera `Retry-After` e repete até `attempts`.
    204/sem corpo → `{}`. Erros viram mensagens acionáveis.
    """
    if not url.startswith("http"):
        url = GRAPH_BASE + url
    method = method.upper()
    token = access_token
    refreshed = False
    attempt = 0
    while attempt < attempts:
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        try:
            response = requests.request(
                method, url, headers=headers, json=json_body, timeout=30
            )
        except requests.RequestException as exc:
            raise GraphError(f"Falha de rede ao falar com o Graph: {exc}") from exc
        if response.status_code == 401:
            if refreshed:
                raise GraphAuthError(
                    "O Graph recusou o token (401) mesmo após renovar. Abra "
                    "INICIAR.bat e clique em 'Entrar com Microsoft' de novo."
                )
            refreshed = True
            token = _force_refresh_access_token()
            continue
        if response.status_code == 429:
            attempt += 1
            if attempt < attempts:
                try:
                    wait = float(response.headers.get("Retry-After", "2"))
                except ValueError:
                    wait = 2.0
                time.sleep(min(max(wait, 1.0), 10.0))
                continue
            raise GraphError(
                "O Graph continuou limitando (429) após as tentativas. "
                "Tente de novo em instantes."
            )
        if response.status_code == 403:
            raise GraphError(
                "O Graph recusou por permissão (403). Confira se o app "
                "registration tem Tasks.ReadWrite (Delegadas) e entre de novo."
            )
        if response.status_code == 404:
            raise GraphError(
                "Não encontrei a lista ou a tarefa (404). Confira list_id/task_id."
            )
        if response.status_code >= 400:
            raise GraphError(
                f"Graph HTTP {response.status_code}: {_graph_error_detail(response)}"
            )
        if response.status_code == 204 or not response.content:
            return {}
        try:
            return response.json()
        except ValueError as exc:
            raise GraphError("O Graph devolveu uma resposta que não é JSON.") from exc
    raise GraphError("O Graph continuou limitando (429) após as tentativas.")


def _task_url(list_id: str, task_id: str | None = None) -> str:
    base = f"/me/todo/lists/{quote(list_id, safe='')}/tasks"
    return base if task_id is None else f"{base}/{quote(task_id, safe='')}"


def _require_list_id(list_id: str) -> None:
    if not (list_id or "").strip():
        raise GraphError("list_id vazio; informe o id da lista.")


def _require_task_id(task_id: str) -> None:
    if not (task_id or "").strip():
        raise GraphError("task_id vazio; informe o id da tarefa.")


def _task_title(value: Any) -> str:
    title = str(value or "").strip()
    if not title:
        raise GraphError("O título da tarefa é obrigatório e não pode ser vazio.")
    return title


def _task_body(value: Any) -> dict[str, str]:
    if isinstance(value, dict):
        content = str(value.get("content") or "")
        content_type = str(value.get("contentType") or "text") or "text"
    else:
        content = str(value or "")
        content_type = "text"
    if not content.strip():
        raise GraphError("O corpo da tarefa não pode ser vazio.")
    return {"content": content, "contentType": content_type}


def _task_due(value: Any) -> dict[str, str]:
    if isinstance(value, dict):
        date_time = str(value.get("dateTime") or "").strip()
        time_zone = str(value.get("timeZone") or "UTC").strip() or "UTC"
    else:
        date_time = str(value or "").strip()
        time_zone = "UTC"
    if not date_time:
        raise GraphError(
            "Data vazia; use AAAA-MM-DD ou data/hora ISO 8601 (ex.: 2026-12-01T09:00:00)."
        )
    if date_time.endswith("Z"):  # Graph espera hora local + timeZone
        date_time = date_time[:-1]
    if len(date_time) == 10:  # AAAA-MM-DD
        date_time += "T00:00:00"
    return {"dateTime": date_time, "timeZone": time_zone}


def _task_importance(value: Any) -> str:
    importance = str(value or "").strip().lower()
    if importance not in IMPORTANCE_VALUES:
        raise GraphError("importance inválida; use low, normal ou high.")
    return importance


def create_task(
    access_token: str,
    list_id: str,
    title: str,
    body: str | dict[str, Any] | None = None,
    due_date: Any = None,
    importance: str | None = None,
) -> dict[str, Any]:
    """POST /me/todo/lists/{listId}/tasks. Título é obrigatório."""
    _require_list_id(list_id)
    payload: dict[str, Any] = {"title": _task_title(title)}
    if body is not None:
        payload["body"] = _task_body(body)
    if due_date is not None:
        payload["dueDateTime"] = _task_due(due_date)
    if importance is not None:
        payload["importance"] = _task_importance(importance)
    task = _graph_request(
        "POST", _task_url(list_id), access_token, json_body=payload
    )
    audit("create", list_id, str(task.get("id") or ""), payload["title"])
    return task


def update_task(
    access_token: str,
    list_id: str,
    task_id: str,
    fields: dict[str, Any],
) -> dict[str, Any]:
    """PATCH da tarefa; aceita title, body, dueDateTime e importance."""
    _require_list_id(list_id)
    _require_task_id(task_id)
    if not isinstance(fields, dict) or not fields:
        raise GraphError(
            "Nenhum campo para atualizar. Use title, body, dueDateTime ou importance."
        )
    unknown = sorted(set(fields) - set(UPDATABLE_FIELDS))
    if unknown:
        raise GraphError(
            "Campo não aceito: "
            + ", ".join(unknown)
            + ". Use title, body, dueDateTime ou importance."
        )
    payload: dict[str, Any] = {}
    if "title" in fields:
        payload["title"] = _task_title(fields["title"])
    if "body" in fields:
        payload["body"] = _task_body(fields["body"])
    if "dueDateTime" in fields:
        payload["dueDateTime"] = _task_due(fields["dueDateTime"])
    if "importance" in fields:
        payload["importance"] = _task_importance(fields["importance"])
    task = _graph_request(
        "PATCH", _task_url(list_id, task_id), access_token, json_body=payload
    )
    audit(
        "update",
        list_id,
        task_id,
        str(task.get("title") or payload.get("title") or ""),
    )
    return task


def complete_task(
    access_token: str, list_id: str, task_id: str
) -> dict[str, Any]:
    """PATCH {"status": "completed"} e devolve a tarefa atualizada."""
    _require_list_id(list_id)
    _require_task_id(task_id)
    task = _graph_request(
        "PATCH", _task_url(list_id, task_id), access_token,
        json_body={"status": "completed"},
    )
    audit("complete", list_id, task_id, str(task.get("title") or ""))
    return task


def delete_task(
    access_token: str,
    list_id: str,
    task_id: str,
    title: str = "",
) -> dict[str, bool]:
    """DELETE da tarefa. `title` serve só para o registro de auditoria."""
    _require_list_id(list_id)
    _require_task_id(task_id)
    _graph_request("DELETE", _task_url(list_id, task_id), access_token)
    audit("delete", list_id, task_id, title)
    return {"deleted": True}


# --------------------------------------------------------------------------
# Utilidades de data
# --------------------------------------------------------------------------
def iso_now(moment: datetime | None = None) -> str:
    moment = moment or datetime.now(timezone.utc)
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds")


def human_time(iso_value: str) -> str:
    if not iso_value:
        return "—"
    try:
        moment = datetime.fromisoformat(iso_value)
    except ValueError:
        return iso_value
    return moment.astimezone().strftime("%d/%m/%Y %H:%M")
