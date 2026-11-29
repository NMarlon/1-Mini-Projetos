"""Núcleo do Agendador To Do (P-08 / F3).

Responsabilidades:
- config não secreta (config.json);
- authorization code + PKCE, public client, sem client secret;
- token store DPAPI (escopo do usuário) + ACL + escrita atômica + lock;
- renovação proativa (5 min antes) com rotação do refresh token;
- leitura de listas/tarefas do Microsoft Graph (somente leitura).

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
DEFAULT_SCOPES = "Tasks.Read offline_access openid profile"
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


def list_todo_lists(access_token: str) -> list[dict[str, Any]]:
    lists, _ = _paginate("/me/todo/lists?$top=100", access_token)
    result: list[dict[str, Any]] = []
    for item in lists:
        list_id = str(item.get("id") or "")
        if not list_id:
            continue
        total, open_count, truncated = count_list_tasks(access_token, list_id)
        result.append(
            {
                "id": list_id,
                "display_name": str(item.get("displayName") or "(sem nome)"),
                "well_known": str(item.get("wellKnownListName") or "none"),
                "is_shared": bool(item.get("isShared")),
                "total": total,
                "open": open_count,
                "truncated": truncated,
            }
        )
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
