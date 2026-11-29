"""Servidor MCP stdio do Agendador To Do (P-08 / T-P08-004).

- Transporte stdio; sem porta. stdout é só protocolo JSON-RPC; logs em stderr.
- Reusa todo_core: token DPAPI + renovação em get_access_token; NÃO cria outro store.
- 3 tools de leitura: todo_list_lists, todo_list_tasks, todo_get_task.
- 4 tools de escrita: todo_create_task, todo_update_task, todo_complete_task,
  todo_delete_task (delete é destrutivo e só roda com allow_delete=true).
- settings.json (%LOCALAPPDATA%\\AgendadorToDo) é lido a cada chamada, sem cache:
  allow_write=false bloqueia as 4; allow_delete=false bloqueia só o delete.
- Sem token / ReauthRequired → erro acionável LOGIN_MESSAGE, sem traceback.
- GraphError → mensagem curta. Nada de print() fora do protocolo.

Rodar:  .venv/Scripts/python.exe mcp_server.py   (PYTHONUTF8=1)
"""
from __future__ import annotations

import _env  # noqa: F401  (limpa PYTHONPATH antes de imports de terceiros)

import json
import logging
import os
import sys

# Pedido no env pelo opencode.json; aqui é setdefault (não reconfigura stdout,
# que a transporte stdio reclama como binário).
os.environ.setdefault("PYTHONUTF8", "1")

import todo_core as core  # noqa: E402

from mcp.server import MCPServer  # noqa: E402
from mcp_types import CallToolResult, TextContent, ToolAnnotations  # noqa: E402

SERVER_NAME = "agendador-todo"
SERVER_VERSION = "1.1.0"
LOGIN_MESSAGE = core.LOGIN_MESSAGE

# readOnlyHint: true nas 3 tools de leitura.
READ_ONLY = ToolAnnotations(readOnlyHint=True)
# Escrita aditiva (criar/editar/concluir): readOnlyHint=false, destructiveHint=false.
WRITE_ADDITIVE = ToolAnnotations(readOnlyHint=False, destructiveHint=False)
# Delete: destrutivo de verdade.
WRITE_DESTRUCTIVE = ToolAnnotations(readOnlyHint=False, destructiveHint=True)

ESCRITA_BLOQUEADA = (
    "Escrita desativada no app. Abra o Agendador To Do e marque "
    "'IA pode criar/editar/concluir' para liberar."
)
DELETE_BLOQUEADO = (
    "Exclusão desativada no app. Ligue 'IA pode apagar' se quiser que a IA "
    "exclua tarefas."
)

# Logs em stderr; nunca stdout.
logging.basicConfig(
    stream=sys.stderr,
    level=os.environ.get("MCP_LOG_LEVEL", "WARNING").upper(),
    format="%(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("agendador-todo.mcp")


def _stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _ok(payload: object) -> CallToolResult:
    """Resultado de sucesso: JSON compacto em uma linha + structuredContent."""
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    structured = payload if isinstance(payload, dict) else None
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        structuredContent=structured,
        isError=False,
    )


def _err(message: str) -> CallToolResult:
    """Erro acionável/curto; nunca traceback cru."""
    return CallToolResult(
        content=[TextContent(type="text", text=message)],
        isError=True,
    )


def _run(operation):
    """Executa `operation(token) -> payload` mapeando erros sem vazar traceback.

    `operation` recebe um access token válido (renovação proativa no núcleo).
    """
    try:
        config = core.load_config()
        token = core.get_access_token(config)
        payload = operation(token)
    except (core.NotLoggedIn, core.ReauthRequired, core.TokenStoreError):
        return _err(LOGIN_MESSAGE)
    except core.GraphAuthError:
        # Não deve chegar aqui (o núcleo renova e tenta 1×), mas se chegar: login.
        return _err(LOGIN_MESSAGE)
    except core.GraphError as exc:
        return _err(_short(exc))
    except core.TodoError as exc:
        return _err(_short(exc))
    except Exception as exc:  # noqa: BLE001  (nunca traceback cru na tool)
        log.warning("erro inesperado na tool: %s", exc)
        return _err(_short(exc))
    return _ok(payload)


def _short(exc: Exception, limit: int = 300) -> str:
    """Mensagem curta, uma linha, sem traceback."""
    message = str(exc).strip() or exc.__class__.__name__
    message = " ".join(message.split())
    if len(message) > limit:
        message = message[: limit - 1] + "…"
    return message


def _access_blocked(need_delete: bool = False) -> str:
    """Lê settings.json agora. Devolve a mensagem de bloqueio ou "" se liberado."""
    try:
        settings = core.load_settings()
    except (core.TodoError, OSError) as exc:
        return (
            "Não consegui ler as configurações locais "
            f"({_short(exc)}). Abra o Agendador To Do e salve as opções de novo."
        )
    # Corrupção é fail-closed no núcleo; a mensagem aqui diz o que corrigir.
    if core.settings_problem():
        return (
            f"{core.INVALID_SETTINGS_MESSAGE}. Abra o Agendador To Do e salve as "
            "opções de acesso da IA de novo."
        )
    if not settings.get("allow_write", True):
        return ESCRITA_BLOQUEADA
    if need_delete and not settings.get("allow_delete", True):
        return DELETE_BLOQUEADO
    return ""


server = MCPServer(
    name=SERVER_NAME,
    version=SERVER_VERSION,
    instructions=(
        "Microsoft To Do: leitura (todo_list_lists, todo_list_tasks, "
        "todo_get_task) e escrita (todo_create_task, todo_update_task, "
        "todo_complete_task, todo_delete_task). As de escrita podem estar "
        "bloqueadas nas opções do app Agendador To Do. Para apagar, confirme "
        "com o usuário antes (é irreversível). Sem token, peça ao usuário: abra "
        "INICIAR.bat e faça login no Agendador To Do."
    ),
)


@server.tool(
    name="todo_list_lists",
    title="Listar listas do Microsoft To Do",
    description=(
        "Lista todas as listas de tarefas do Microsoft To Do do usuário (somente "
        "leitura). Devolve id, display_name, well_known, is_shared. Por padrão "
        "é rápido (uma única chamada); include_counts=true acrescenta total, "
        "open e truncated por lista (uma chamada extra por lista, mais lento). "
        "Use o id retornado em todo_list_tasks. Não modifica nada."
    ),
    annotations=READ_ONLY,
)
def todo_list_lists(include_counts: bool = False) -> CallToolResult:
    # list_todo_lists não é reescrita; a renovação-401 vem do _with_refresh do núcleo.
    return _run(
        lambda token: {
            "lists": core._with_refresh(
                core.list_todo_lists, token, include_counts=include_counts
            )
        }
    )


@server.tool(
    name="todo_list_tasks",
    title="Listar tarefas de uma lista",
    description=(
        "Lista tarefas de uma lista do Microsoft To Do (somente leitura). "
        "Campos: id,title,status,importance,dueDateTime,completedDateTime,"
        "createdDateTime,lastModifiedDateTime. include_completed=false esconde "
        "tarefas 'completed'. limit=teto de itens (default 50); max_pages=teto de "
        "páginas seguidas em @odata.nextLink (default 10). Devolve "
        "{\"tasks\": [...], \"has_more\": bool}. list_id vem de todo_list_lists."
    ),
    annotations=READ_ONLY,
)
def todo_list_tasks(
    list_id: str,
    include_completed: bool = False,
    limit: int = core.DEFAULT_TASK_LIMIT,
    max_pages: int = core.DEFAULT_MAX_PAGES,
) -> CallToolResult:
    def operation(token: str) -> dict:
        return core.list_tasks(
            token,
            list_id,
            include_completed=include_completed,
            limit=limit,
            max_pages=max_pages,
        )

    return _run(operation)


@server.tool(
    name="todo_get_task",
    title="Detalhe de uma tarefa",
    description=(
        "Lê uma tarefa específica do Microsoft To Do (somente leitura) por "
        "list_id + task_id. include_checklist=true (default) faz chamada separada "
        "em /checklistItems e devolve 'checklistItems' (id,displayName,isChecked,"
        "createdDateTime,checkedDateTime). Sem $expand. list_id/task_id vêm de "
        "todo_list_lists/todo_list_tasks."
    ),
    annotations=READ_ONLY,
)
def todo_get_task(
    list_id: str,
    task_id: str,
    include_checklist: bool = True,
) -> CallToolResult:
    def operation(token: str) -> dict:
        return core.get_task(
            token, list_id, task_id, include_checklist=include_checklist
        )

    return _run(operation)


@server.tool(
    name="todo_create_task",
    title="Criar tarefa no Microsoft To Do",
    description=(
        "Cria uma tarefa numa lista do Microsoft To Do. title é obrigatório. "
        "body=texto simples (opcional); due_date=AAAA-MM-DD ou ISO 8601 "
        "(opcional); importance=low|normal|high (opcional). Devolve a tarefa "
        "criada. Exige 'IA pode criar/editar/concluir' ligado no app."
    ),
    annotations=WRITE_ADDITIVE,
)
def todo_create_task(
    list_id: str,
    title: str,
    body: str | None = None,
    due_date: str | None = None,
    importance: str | None = None,
) -> CallToolResult:
    blocked = _access_blocked()
    if blocked:
        return _err(blocked)

    def operation(token: str) -> dict:
        return core.create_task(
            token,
            list_id,
            title,
            body=body,
            due_date=due_date,
            importance=importance,
        )

    return _run(operation)


@server.tool(
    name="todo_update_task",
    title="Editar tarefa no Microsoft To Do",
    description=(
        "Edita uma tarefa existente (PATCH) por list_id + task_id. Informe ao "
        "menos um campo: title, body (texto), due_date (AAAA-MM-DD ou ISO 8601) "
        "ou importance (low|normal|high). Devolve a tarefa atualizada. Exige "
        "'IA pode criar/editar/concluir' ligado no app."
    ),
    annotations=WRITE_ADDITIVE,
)
def todo_update_task(
    list_id: str,
    task_id: str,
    title: str | None = None,
    body: str | None = None,
    due_date: str | None = None,
    importance: str | None = None,
) -> CallToolResult:
    blocked = _access_blocked()
    if blocked:
        return _err(blocked)

    fields: dict[str, object] = {}
    if title is not None:
        fields["title"] = title
    if body is not None:
        fields["body"] = body
    if due_date is not None:
        fields["dueDateTime"] = due_date
    if importance is not None:
        fields["importance"] = importance

    def operation(token: str) -> dict:
        return core.update_task(token, list_id, task_id, fields)

    return _run(operation)


@server.tool(
    name="todo_complete_task",
    title="Concluir tarefa no Microsoft To Do",
    description=(
        "Marca a tarefa como concluída (status=completed) por list_id + task_id. "
        "Devolve a tarefa atualizada. Para reabrir, edite no app do To Do. Exige "
        "'IA pode criar/editar/concluir' ligado no app."
    ),
    annotations=WRITE_ADDITIVE,
)
def todo_complete_task(list_id: str, task_id: str) -> CallToolResult:
    blocked = _access_blocked()
    if blocked:
        return _err(blocked)

    def operation(token: str) -> dict:
        return core.complete_task(token, list_id, task_id)

    return _run(operation)


@server.tool(
    name="todo_delete_task",
    title="Apagar tarefa no Microsoft To Do",
    description=(
        "APAGA a tarefa de verdade (DELETE) por list_id + task_id. Irreversível. "
        "Confirme com o usuário antes de chamar. title é opcional e serve só "
        "para o registro de auditoria. Só funciona com 'IA pode apagar' ligado "
        "no app."
    ),
    annotations=WRITE_DESTRUCTIVE,
)
def todo_delete_task(
    list_id: str, task_id: str, title: str = ""
) -> CallToolResult:
    blocked = _access_blocked(need_delete=True)
    if blocked:
        return _err(blocked)

    def operation(token: str) -> dict:
        return core.delete_task(token, list_id, task_id, title=title)

    return _run(operation)


def main() -> None:
    _stderr(
        f"{SERVER_NAME} MCP stdio iniciando (leitura + escrita; stdout=protocolo)"
    )
    try:
        server.run(transport="stdio")
    except KeyboardInterrupt:  # pragma: no cover
        pass


if __name__ == "__main__":
    main()
