"""Keepalive do refresh token (P-08 / F3).

Uso:
    python keepalive.py --check     # não renova; exit 0 logado, 2 sem token, 1 erro
    python keepalive.py --refresh   # força renovação; exit 0/2/1

Grava %LOCALAPPDATA%\\AgendadorToDo\\status.json (sem token).
"""
from __future__ import annotations

import _env  # noqa: F401  (limpa PYTHONPATH antes de imports de terceiros)

import argparse
import sys

import todo_core as core


def _status(message: str, ok: bool = False, mode: str = "check") -> None:
    state = core.token_status()
    core.write_status(
        ok=ok,
        mode=mode,
        account=state.get("account", ""),
        last_refresh=state.get("last_refresh", ""),
        message=message,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Keepalive do token do Agendador To Do")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="só verifica se há token")
    group.add_argument("--refresh", action="store_true", help="força a renovação")
    args = parser.parse_args(argv)
    mode = "refresh" if args.refresh else "check"

    try:
        config = core.load_config()
    except core.TodoError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        _status(str(exc), ok=False, mode=mode)
        return 1

    if not config.client_configured:
        message = (
            "Client ID não configurado. Abra INICIAR.bat e conclua a tela de setup."
        )
        print(message, file=sys.stderr)
        _status(message, ok=False, mode=mode)
        return 2

    try:
        record = core.load_token()
    except core.TokenStoreError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        _status(str(exc), ok=False, mode=mode)
        return 1

    if record is None:
        message = (
            "Sem token. Abra INICIAR.bat e clique em 'Entrar com Microsoft'."
        )
        print(message, file=sys.stderr)
        _status(message, ok=False, mode=mode)
        return 2

    if args.check:
        state = core.token_status()
        print(
            "Logado: "
            f"{state.get('account') or '(conta não identificada)'} | "
            f"última renovação: {core.human_time(state.get('last_refresh', ''))} | "
            f"refresh estimado até: {core.human_time(state.get('refresh_expires_at', ''))}"
        )
        _status("Token presente e legível.", ok=True, mode=mode)
        return 0

    # --refresh
    if not config.client_configured:
        message = (
            "Client ID não configurado. Abra INICIAR.bat e conclua a tela de setup."
        )
        print(message, file=sys.stderr)
        _status(message, ok=False, mode=mode)
        return 2

    try:
        core.get_access_token(config, force_refresh=True)
    except core.NotLoggedIn as exc:
        print(str(exc), file=sys.stderr)
        _status(str(exc), ok=False, mode=mode)
        return 2
    except core.ReauthRequired as exc:
        print(str(exc), file=sys.stderr)
        _status(str(exc), ok=False, mode=mode)
        return 2
    except core.OAuthError as exc:
        message = (
            "Falha de rede/servidor ao renovar; o token atual foi preservado. "
            f"Detalhe: {exc}"
        )
        print(f"ERRO: {message}", file=sys.stderr)
        _status(message, ok=False, mode=mode)
        return 1
    except core.TodoError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        _status(str(exc), ok=False, mode=mode)
        return 1

    state = core.token_status()
    print(
        "Token renovado. "
        f"Conta: {state.get('account') or '(não identificada)'} | "
        f"renovado em: {core.human_time(state.get('last_refresh', ''))} | "
        f"refresh estimado até: {core.human_time(state.get('refresh_expires_at', ''))}"
    )
    _status("Token renovado com sucesso.", ok=True, mode=mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
