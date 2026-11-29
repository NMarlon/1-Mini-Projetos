"""UI local do Agendador To Do (P-08 / T-P08-004).

Flask em 127.0.0.1 (8791, fallback 8792). Inclui o controle de acesso da IA
(settings.json) e a lista "Últimas alterações" (audit.jsonl).
"""
from __future__ import annotations

import _env  # noqa: F401  (limpa PYTHONPATH antes de imports de terceiros)

import argparse
import atexit
import html
import json
import os
import threading
import time
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, Response, redirect, request
from werkzeug.serving import make_server

import todo_core as core

PENDING_TTL_SECONDS = 600
_pending: dict[str, dict[str, Any]] = {}
_pending_lock = threading.Lock()


# --------------------------------------------------------------------------
# HTML
# --------------------------------------------------------------------------
CSS = """
:root { color-scheme: light dark; --bg:#f4f5f7; --card:#fff; --ink:#1d2430;
        --muted:#5b6675; --line:#dfe3e8; --accent:#0f6cbd; --accent2:#0b548f;
        --ok:#0f7b3f; --warn:#9a5b00; --bad:#a4262c; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#14181f; --card:#1d232c; --ink:#e8ecf1; --muted:#a7b1bf;
          --line:#303845; --accent:#4aa3df; --accent2:#77bdf0; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:15px/1.55 "Segoe UI", system-ui, sans-serif; }
header { background:var(--card); border-bottom:1px solid var(--line);
         padding:14px 22px; display:flex; align-items:center; gap:14px;
         flex-wrap:wrap; }
header h1 { font-size:17px; margin:0; font-weight:650; }
header .spacer { flex:1; }
main { max-width: 940px; margin: 26px auto 60px; padding: 0 18px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px;
        padding:22px 24px; margin-bottom:18px; }
h2 { font-size:19px; margin:0 0 12px; }
h3 { font-size:15px; margin:20px 0 8px; }
p { margin:9px 0; }
.muted { color:var(--muted); }
.small { font-size:13px; }
code, .mono { font-family: ui-monospace, Consolas, monospace; font-size:13px; }
.code { background:rgba(127,127,127,.13); padding:9px 11px; border-radius:8px;
        display:block; overflow-wrap:anywhere; margin:8px 0; }
.btn { display:inline-block; background:var(--accent); color:#fff; border:0;
       border-radius:8px; padding:10px 17px; font-size:15px; font-weight:600;
       cursor:pointer; text-decoration:none; }
.btn:hover { background:var(--accent2); }
.btn.secondary { background:transparent; color:var(--accent); border:1px solid var(--accent); }
.btn.danger { background:var(--bad); }
.btn.small { padding:6px 11px; font-size:13px; }
.btn:disabled { opacity:.62; cursor:wait; }
.btn.secondary:disabled { background:transparent; }
input[type=text] { width:100%; padding:10px 12px; font-size:15px;
       border:1px solid var(--line); border-radius:8px; background:var(--bg);
       color:var(--ink); font-family: ui-monospace, Consolas, monospace; }
label { display:block; font-weight:600; margin:14px 0 6px; }
.notice { border-left:4px solid var(--accent); padding:11px 14px; border-radius:8px;
          background:rgba(15,108,189,.08); margin:12px 0; }
.notice.ok { border-color:var(--ok); background:rgba(15,123,63,.09); }
.notice.bad { border-color:var(--bad); background:rgba(164,38,44,.09); }
.notice.warn { border-color:var(--warn); background:rgba(154,91,0,.10); }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr));
        gap:12px; margin:14px 0; }
.kv { border:1px solid var(--line); border-radius:10px; padding:11px 13px; }
.kv .k { font-size:12px; text-transform:uppercase; letter-spacing:.04em;
         color:var(--muted); }
.kv .v { font-weight:600; margin-top:3px; overflow-wrap:anywhere; }
table { width:100%; border-collapse:collapse; margin-top:10px; }
th, td { text-align:left; padding:9px 8px; border-bottom:1px solid var(--line); }
th { font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }
td.num, th.num { text-align:right; }
.badge { display:inline-block; font-size:12px; font-weight:600; padding:2px 8px;
         border-radius:99px; background:rgba(15,108,189,.14); color:var(--accent); }
.badge.ok { background:rgba(15,123,63,.14); color:var(--ok); }
.badge.off { background:rgba(164,38,44,.14); color:var(--bad); }
.actions { display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-top:16px; }
pre.detail { white-space:pre-wrap; overflow-wrap:anywhere; background:rgba(127,127,127,.12);
             padding:12px; border-radius:8px; font-size:12.5px; }
ol li, ul li { margin:6px 0; }
footer { text-align:center; color:var(--muted); font-size:12px; padding:0 0 30px; }
"""


def render(title: str, body: str, logged_in: bool = False, status: int = 200) -> Response:
    nav = ""
    if logged_in:
        nav = (
            '<a class="btn secondary small" href="/">Atualizar</a>'
            '<form method="post" action="/logout" style="margin:0">'
            '<button class="btn danger small" type="submit">Sair</button></form>'
        )
    page = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Agendador To Do</title><style>{CSS}</style></head>
<body>
<header><h1>Agendador To Do</h1><span class="badge">P-08 · F3</span>
<span class="spacer"></span>{nav}</header>
<main>{body}</main>
<footer>App local em 127.0.0.1 · token protegido por DPAPI · sem client secret</footer>
</body></html>"""
    return Response(page, status=status, mimetype="text/html; charset=utf-8")


def tutorial_block() -> str:
    """Tutorial "Como conectar (uma vez)" — mesma âncora em todas as telas."""
    config = core.load_config()
    client_line = (
        "Este projeto <strong>já está configurado</strong> com o Client ID "
        f"<code>{html.escape(config.client_id)}</code> em <code>config.json</code>. "
        "O tutorial serve para <strong>recriar o registro em outra máquina</strong> "
        "ou <strong>conferir as permissões</strong> do registro atual."
        if config.client_configured
        else
        "Este projeto ainda não tem Client ID salvo. Use o tutorial abaixo para criar "
        "o registro e depois cole o <strong>ID do aplicativo (cliente)</strong> na "
        "tela de setup."
    )
    return f"""
<div class="card" id="como-conectar">
  <h2>Como conectar (uma vez)</h2>
  <p>{client_line}</p>
  <div class="notice">
    O app registration fica na sua <strong>conta pessoal</strong> (Microsoft), no
    <strong>Diretório Padrão</strong>. Não use conta corporativa/escolar.
  </div>
  <ol class="small">
    <li>Abra <code>https://entra.microsoft.com</code> com a <strong>conta pessoal</strong>,
        no <strong>Diretório Padrão</strong>.</li>
    <li><strong>Registros de aplicativo → Novo registro</strong>.</li>
    <li>Nome: <code>Agendador To Do (local)</code>; tipo de conta:
        <strong>Somente contas pessoais da Microsoft</strong>.</li>
    <li>Redirect URI: plataforma <strong>Aplicativos móveis e de desktop</strong> →
        <code>http://localhost:{config.port}/callback</code>.</li>
    <li><strong>Registrar</strong>; copie o <strong>ID do aplicativo (cliente)</strong>.</li>
    <li><strong>Autenticação → Permitir fluxos de cliente público: Sim</strong> →
        <strong>Salvar</strong>.</li>
    <li><strong>Permissões de API → Microsoft Graph → Delegadas</strong>:
        <code>Tasks.ReadWrite</code>, <code>User.Read</code>,
        <code>offline_access</code>, <code>openid</code>, <code>profile</code>.</li>
    <li>Colar o Client ID na tela de setup (ou conferir o que já está em
        <code>config.json</code>).</li>
  </ol>
  <p class="small muted">A porta é ignorada no matching de loopback (RFC 8252), então
     se o app subir em 8792 o mesmo registro continua valendo; o path
     <code>/callback</code> precisa ser igual. A tela de consentimento pode dizer
     “app não verificado” — é esperado para um app pessoal.</p>
</div>
"""


def tutorial_page() -> Response:
    body = f"""
{tutorial_block()}
<div class="actions"><a class="btn" href="/">Voltar</a></div>
"""
    return render("Como conectar", body)


AI_ACTION_LABELS = {
    "create": "Criada",
    "update": "Editada",
    "complete": "Concluída",
    "delete": "Apagada",
}


def ai_access_card(settings: dict[str, bool]) -> str:
    """Checkboxes de permissão da IA (lidos/gravados em settings.json)."""
    write_checked = " checked" if settings.get("allow_write", True) else ""
    delete_checked = " checked" if settings.get("allow_delete", True) else ""
    problem = core.settings_problem()
    invalid_notice = ""
    if problem:
        invalid_notice = (
            '<div class="notice bad"><strong>Configuração de acesso inválida; '
            "escrita bloqueada até corrigir</strong>"
            f'<div class="small">{html.escape(problem)} Salve as opções abaixo '
            "para regravar o arquivo.</div></div>"
        )
    write_badge = (
        '<span class="badge ok">ligada</span>'
        if settings.get("allow_write", True)
        else '<span class="badge off">bloqueada</span>'
    )
    delete_badge = (
        '<span class="badge ok">ligada</span>'
        if settings.get("allow_delete", True)
        else '<span class="badge off">bloqueado</span>'
    )
    return f"""
<div class="card" id="acesso-ia">
  <h2>Acesso da IA (MCP)</h2>
  <p class="small muted">O OpenCode fala com o Microsoft To Do por um servidor MCP
     local. As opções valem já na próxima chamada, sem reiniciar nada.</p>
  {invalid_notice}
  <form method="post" action="/config/ai-access">
    <label style="display:flex; gap:10px; align-items:flex-start;">
      <input type="checkbox" name="allow_write" value="on"{write_checked}
             style="margin-top:4px">
      <span>IA pode criar/editar/concluir {write_badge}</span>
    </label>
    <label style="display:flex; gap:10px; align-items:flex-start;">
      <input type="checkbox" name="allow_delete" value="on"{delete_checked}
             style="margin-top:4px">
      <span>IA pode apagar {delete_badge}</span>
    </label>
    <div class="notice warn">
      Com estas opções ligadas, o OpenCode pode alterar/apagar tarefas reais.
      Desmarque para bloquear.
    </div>
    <div class="actions">
      <button class="btn" type="submit">Salvar acesso da IA</button>
    </div>
  </form>
</div>
"""


def audit_card(limit: int = core.AUDIT_MAX_READ) -> str:
    """Últimas alterações feitas pela IA (audit.jsonl), mais recentes primeiro."""
    entries = core.read_audit(limit)
    if not entries:
        table = '<p class="muted">Nenhuma alteração registrada ainda.</p>'
    else:
        rows = []
        for item in reversed(entries):
            action = AI_ACTION_LABELS.get(
                item.get("action", ""), item.get("action", "") or "—"
            )
            title = item.get("title") or item.get("task_id") or "(sem título)"
            rows.append(
                "<tr>"
                f"<td class=\"small\">{html.escape(core.human_time(item.get('at', '')))}</td>"
                f"<td>{html.escape(action)}</td>"
                f"<td>{html.escape(title)}</td>"
                "</tr>"
            )
        table = (
            "<table><thead><tr><th>Quando</th><th>Ação</th><th>Tarefa</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
        )
    return f"""
<div class="card" id="ultimas-alteracoes">
  <h2>Últimas alterações</h2>
  <p class="small muted">Registro local (até {limit} linhas de
     <code>audit.jsonl</code>). Só hora, ação e título — nunca token ou conteúdo
     completo da tarefa.</p>
  {table}
</div>
"""


def setup_page(port: int, error: str = "", value: str = "") -> Response:
    redirect_uri = f"http://localhost:{port}/callback"
    notice = ""
    if error:
        notice = f'<div class="notice bad">{html.escape(error)}</div>'
    body = f"""
<div class="card">
  <h2>Primeira configuração — cole o Application (client) ID</h2>
  <p>Este app usa <strong>public client + PKCE</strong>: não existe client secret.
     O único dado necessário é o <em>Application (client) ID</em> (um GUID) do app
     registration no Entra.</p>
  {notice}
  <form method="post" action="/setup">
    <label for="client_id">Application (client) ID</label>
    <input id="client_id" name="client_id" type="text" spellcheck="false"
           autocomplete="off" placeholder="00000000-0000-0000-0000-000000000000"
           value="{html.escape(value)}" required>
    <div class="actions"><button class="btn" type="submit">Salvar Client ID</button></div>
  </form>
  <p class="small muted">O Client ID não é segredo (public client) e fica em
     <code>config.json</code>. A redirect URI esperada é
     <code>{html.escape(redirect_uri)}</code> — detalhes no tutorial abaixo.</p>
</div>
{ai_access_card(core.load_settings())}
{tutorial_block()}
"""
    return render("Configuração", body)


def login_page(port: int, error: str = "", detail: str = "") -> Response:
    notice = ""
    if error:
        notice = f'<div class="notice bad"><strong>{html.escape(error)}</strong></div>'
    details = ""
    if detail:
        details = f'<pre class="detail">{html.escape(detail)}</pre>'
    body = f"""
<div class="card">
  <h2>Entrar com a conta Microsoft</h2>
  <p>O login abre no seu navegador e volta para
     <code>http://localhost:{port}/callback</code>. O escopo pedido é
     <strong>leitura e escrita</strong> de tarefas (<code>Tasks.ReadWrite</code>)
     e <code>User.Read</code> (para mostrar o e-mail da conta).
     Quem pode escrever é controlado pelas opções de acesso da IA abaixo.</p>
  {notice}{details}
  <div class="actions">
    <form method="get" action="/login" style="margin:0"
          onsubmit="var b=document.getElementById('login-btn');
                    b.disabled=true; b.textContent='Entrando…';">
      <button class="btn" id="login-btn" type="submit">Entrar com Microsoft</button>
    </form>
    <a class="btn secondary" href="/setup">Trocar Client ID</a>
    <a class="btn secondary" href="#como-conectar">Como conectar</a>
  </div>
  <p class="small muted">Clique uma vez: o botão fica desativado enquanto a janela
     da Microsoft abre. Se ela não abrir, recarregue esta página e tente de novo.</p>
</div>

{ai_access_card(core.load_settings())}
{tutorial_block()}
"""
    return render("Entrar", body)


def dashboard_page(
    port: int,
    status: dict[str, Any],
    lists: list[dict[str, Any]] | None,
    error: str = "",
    renewed: bool = False,
) -> Response:
    account = status.get("account") or "(conta não identificada)"
    settings = core.load_settings()
    auto = status.get("auto_renew")
    badge = (
        '<span class="badge ok">ativa</span>'
        if auto
        else '<span class="badge off">inativa</span>'
    )
    notices = ""
    if renewed:
        notices += (
            '<div class="notice ok">Token renovado agora. O refresh token novo já '
            "substituiu o anterior em <code>token.bin</code>.</div>"
        )
    if error:
        notices += f'<div class="notice bad">{html.escape(error)}</div>'
    if status.get("error"):
        notices += f'<div class="notice bad">{html.escape(status["error"])}</div>'

    if lists is None:
        table = '<p class="muted">As listas não puderam ser carregadas agora.</p>'
    elif not lists:
        table = '<p class="muted">A conta não tem listas no Microsoft To Do.</p>'
    else:
        rows = []
        for item in lists:
            shared = " <span class=\"badge\">compartilhada</span>" if item["is_shared"] else ""
            rows.append(
                "<tr>"
                f"<td>{html.escape(item['display_name'])}{shared}</td>"
                f"<td class=\"mono small\">{html.escape(item['id'])}</td>"
                f"<td class=\"mono small\">{html.escape(item['well_known'])}</td>"
                "</tr>"
            )
        table = (
            "<table><thead><tr><th>Lista</th><th>ID</th>"
            "<th>wellKnownListName</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table>"
        )

    body = f"""
<div class="card">
  <h2>Conta conectada</h2>
  {notices}
  <div class="grid">
    <div class="kv"><div class="k">E-mail</div>
      <div class="v">{html.escape(account)}</div></div>
    <div class="kv"><div class="k">Renovação automática</div>
      <div class="v">{badge} — 5 min antes de expirar</div></div>
    <div class="kv"><div class="k">Última renovação</div>
      <div class="v">{html.escape(core.human_time(status.get("last_refresh", "")))}</div></div>
    <div class="kv"><div class="k">Refresh válido até (estimado)</div>
      <div class="v">{html.escape(core.human_time(status.get("refresh_expires_at", "")))}</div></div>
  </div>
  <p class="small muted">A estimativa de 90 dias é informativa: cada renovação grava um
     refresh token novo. Usar ao menos 1× a cada 90 dias mantém a sessão; sem uso por
     90 dias, será preciso entrar de novo.</p>
  <div class="actions">
    <form method="post" action="/renovar" style="margin:0">
      <button class="btn secondary small" type="submit">Renovar token agora</button>
    </form>
    <a class="btn secondary small" href="/">Atualizar listas</a>
    <a class="btn secondary small" href="/como-conectar">Como conectar</a>
  </div>
</div>

{ai_access_card(settings)}

<div class="card">
  <h2>Listas do Microsoft To Do</h2>
  <p class="small muted">Lista única e rápida via Graph (<code>Tasks.ReadWrite</code>):
     nome, id e <code>wellKnownListName</code>, sem contar tarefas lista por lista.
     Para contagem sob demanda, use a tool <code>todo_list_lists</code> com
     <code>include_counts=true</code>.</p>
  {table}
</div>

{audit_card()}
"""
    return render("Painel", body, logged_in=True)


def error_page(title: str, message: str, detail: str = "") -> Response:
    detail_html = f'<pre class="detail">{html.escape(detail)}</pre>' if detail else ""
    body = f"""
<div class="card">
  <h2>{html.escape(title)}</h2>
  <div class="notice bad">{html.escape(message)}</div>
  {detail_html}
  <div class="actions"><a class="btn" href="/">Voltar</a></div>
</div>
"""
    return render("Erro", body, status=400)


def _oauth_hint(error: str, description: str) -> str:
    text = f"{error} {description}".lower()
    if "server_error" in text or "temporarily_unavailable" in text:
        return (
            "A Microsoft devolveu um erro temporário (server_error). Se a "
            "primeira tentativa já concluiu o login, volte ao painel e clique "
            "em Atualizar; evite clicar em 'Entrar' duas vezes."
        )
    if "aadsts65001" in text or "consent" in text:
        return (
            "A Microsoft exige consentimento para as permissões. No Entra, confira "
            "Tasks.ReadWrite + User.Read + offline_access/openid/profile em API "
            "permissions (Delegadas) e tente de novo."
        )
    if "aadsts50011" in text or "redirect" in text:
        return (
            "A Redirect URI não confere. Registre exatamente a URI mostrada na tela "
            "de configuração (path /callback)."
        )
    if "invalid_client" in text:
        return (
            "O Client ID foi recusado. Confira se é o Application (client) ID do app "
            "de contas pessoais e salve de novo."
        )
    return "Não foi possível concluir o login. Veja o detalhe abaixo."


# --------------------------------------------------------------------------
# Flask
# --------------------------------------------------------------------------
def create_app() -> Flask:
    app = Flask(__name__)
    app.config["ACTUAL_PORT"] = core.load_config().port
    app.config["JSON_AS_ASCII"] = False

    def cfg() -> core.Config:
        return core.load_config()

    def actual_port() -> int:
        return int(app.config.get("ACTUAL_PORT") or core.DEFAULT_PORT)

    @app.get("/health")
    def health() -> Response:
        config = cfg()
        state = core.token_status()
        payload = {
            "status": "ok",
            "app": "agendador-todo",
            "phase": "F3",
            "port": actual_port(),
            "client_id_configured": config.client_configured,
            "logged_in": bool(state["logged_in"]),
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        return Response(
            json.dumps(payload, ensure_ascii=False),
            mimetype="application/json",
        )

    @app.get("/favicon.ico")
    def favicon() -> Response:
        return Response(status=204)

    @app.get("/")
    def index() -> Response:
        config = cfg()
        if not config.client_configured:
            return setup_page(actual_port())
        state = core.token_status()
        if not state["logged_in"]:
            return login_page(actual_port(), error=state.get("error", ""))

        def load(force: bool = False) -> list[dict[str, Any]]:
            token = core.get_access_token(config, force_refresh=force)
            return core.list_todo_lists(token, include_counts=False)

        error = ""
        lists: list[dict[str, Any]] | None = None
        try:
            lists = load()
        except core.GraphAuthError as exc:
            try:
                lists = load(force=True)
            except core.ReauthRequired as again:
                return login_page(actual_port(), error=str(again))
            except core.TodoError as again:
                error = f"{exc} Renovação forçada também falhou: {again}"
        except core.ReauthRequired as exc:
            return login_page(actual_port(), error=str(exc))
        except core.NotLoggedIn as exc:
            return login_page(actual_port(), error=str(exc))
        except core.TodoError as exc:
            error = str(exc)
        state = core.token_status() or state
        return dashboard_page(
            actual_port(),
            state,
            lists,
            error=error,
            renewed=request.args.get("renovado") == "1",
        )

    @app.get("/setup")
    def setup_get() -> Response:
        return redirect("/")

    @app.get("/como-conectar")
    def como_conectar() -> Response:
        return tutorial_page()

    @app.post("/config/ai-access")
    def ai_access() -> Response:
        try:
            core.save_settings(
                allow_write=request.form.get("allow_write") == "on",
                allow_delete=request.form.get("allow_delete") == "on",
            )
        except OSError as exc:
            return error_page(
                "Falha ao salvar",
                f"Não consegui escrever settings.json: {exc}",
            )
        return redirect("/")

    @app.post("/setup")
    def setup_post() -> Response:
        value = (request.form.get("client_id") or "").strip()
        if not core.valid_client_id(value):
            response = setup_page(
                actual_port(),
                error="Isso não parece um GUID. Cole o Application (client) ID completo.",
                value=value,
            )
            response.status_code = 400
            return response
        config = cfg()
        changed = bool(config.client_id) and config.client_id.lower() != value.lower()
        config.client_id = value
        try:
            core.save_config(config)
        except OSError as exc:
            return error_page("Falha ao salvar", f"Não consegui escrever config.json: {exc}")
        if changed:
            with core.token_lock():
                core.delete_token()
        return redirect("/")

    @app.get("/login")
    def login() -> Response:
        config = cfg()
        if not config.client_configured:
            return redirect("/")
        state = core.create_state()
        verifier, challenge = core.create_pkce()
        redirect_uri = config.redirect_uri(actual_port())
        with _pending_lock:
            now = time.time()
            for key in [k for k, v in _pending.items() if now - v["created"] > PENDING_TTL_SECONDS]:
                _pending.pop(key, None)
            _pending[state] = {
                "verifier": verifier,
                "redirect_uri": redirect_uri,
                "created": now,
            }
        return redirect(core.authorize_url(config, state, challenge, redirect_uri))

    @app.get("/callback")
    def callback() -> Response:
        if request.args.get("error"):
            error = request.args.get("error", "")
            description = request.args.get("error_description", "")
            detail_lines = [f"error: {error or '(vazio)'}"]
            detail_lines.append(
                f"error_description: {description}"
                if description
                else "error_description: (a Microsoft não enviou detalhe)"
            )
            return error_page(
                "Login recusado",
                _oauth_hint(error, description),
                "\n".join(detail_lines),
            )
        state = request.args.get("state", "")
        code = request.args.get("code", "")
        with _pending_lock:
            pending = _pending.pop(state, None)
        if not pending:
            return error_page(
                "Estado inválido ou expirado",
                "O retorno do login não corresponde a nenhuma tentativa desta sessão. "
                "Clique em 'Entrar com Microsoft' de novo.",
            )
        if not code:
            return error_page("Código ausente", "A Microsoft não devolveu o code.")
        config = cfg()
        if not config.client_configured:
            return setup_page(actual_port(), error="Client ID não configurado.")
        try:
            record = core.exchange_code(
                config, code, pending["redirect_uri"], pending["verifier"]
            )
            try:
                me = core.fetch_me(record.access_token)
                record.account = me.get("email") or me.get("display_name") or ""
            except core.TodoError:
                pass  # o token vale; o e-mail pode ser descoberto no painel depois
            with core.token_lock():
                core.save_token(record)
        except core.OAuthError as exc:
            hint = _oauth_hint(exc.error, exc.description)
            return error_page("Falha ao trocar o código", hint, str(exc))
        except core.TodoError as exc:
            return error_page("Falha ao salvar o token", str(exc))
        return redirect("/")

    @app.post("/logout")
    def logout() -> Response:
        with core.token_lock():
            core.delete_token()
        return redirect("/")

    @app.post("/renovar")
    def renovar() -> Response:
        config = cfg()
        try:
            with core.token_lock():
                record = core.load_token()
                if record is None:
                    raise core.NotLoggedIn("Sem token salvo. Entre de novo.")
                new_record = core.refresh_record(record, config)
                core.save_token(new_record)
        except core.ReauthRequired as exc:
            return login_page(actual_port(), error=str(exc))
        except core.TodoError as exc:
            state = core.token_status()
            return dashboard_page(
                actual_port(), state, None, error=f"Renovação falhou: {exc}"
            )
        return redirect("/?renovado=1")

    return app


# --------------------------------------------------------------------------
# Runtime
# --------------------------------------------------------------------------
def write_runtime(port: int) -> None:
    payload = {
        "pid": os.getpid(),
        "port": port,
        "url": f"http://127.0.0.1:{port}/",
        "started_at": core.iso_now(),
    }
    try:
        core.atomic_write_bytes(
            core.runtime_path(),
            (json.dumps(payload, indent=2) + "\n").encode("utf-8"),
        )
    except OSError:
        pass


def clear_runtime() -> None:
    path = core.runtime_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if int(data.get("pid") or 0) == os.getpid():
            path.unlink(missing_ok=True)
    except (OSError, ValueError):
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agendador To Do — UI local (F3)")
    parser.add_argument("--no-browser", action="store_true", help="não abre o navegador")
    parser.add_argument("--port", type=int, default=None, help="porta (default: config.json)")
    args = parser.parse_args(argv)

    config = core.load_config()
    app = create_app()
    candidates = [args.port or config.port]
    if config.port == core.DEFAULT_PORT and not args.port:
        candidates.append(core.DEFAULT_PORT + 1)
    candidates = list(dict.fromkeys(candidates))

    server = None
    errors: list[str] = []
    for port in candidates:
        try:
            server = make_server("127.0.0.1", port, app, threaded=True)
            break
        except OSError as exc:
            errors.append(f"{port}: {exc}")
    if server is None:
        print("ERRO: não consegui abrir a porta. Detalhes:")
        for line in errors:
            print("  " + line)
        return 1

    actual = int(server.server_port)
    app.config["ACTUAL_PORT"] = actual
    write_runtime(actual)
    atexit.register(clear_runtime)
    url = f"http://127.0.0.1:{actual}/"
    print(f"Agendador To Do — UI em {url}")
    print(f"Callback esperado: {config.redirect_uri(actual)}")
    print("Pressione Ctrl+C ou rode PARAR.bat para encerrar.")
    if actual != config.port:
        print(
            f"AVISO: porta {config.port} ocupada; usando {actual}. "
            "A porta é ignorada no matching de loopback, então o registro "
            f"http://localhost:{config.port}/callback continua valendo."
        )
    if not args.no_browser:
        def open_browser() -> None:
            try:
                webbrowser.open(url, new=2)
            except Exception:
                pass

        threading.Timer(1.0, open_browser).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
