"""Testes F4 (P-08 / T-P08-003) — servidor MCP + wiring, sem conta real, sem Graph.

Graph fake local; `core.GRAPH_BASE` aponta para ele; `TokenRecord` de teste via
`core.save_token`; `core.LOGIN_BASE` aponta para um fake de token local.

Rodar:
    .venv/Scripts/python.exe -m unittest discover -s tests -v

Prova que só há chamadas GET no Graph (nenhuma escrita no To Do).
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TMP_ROOT = Path(tempfile.mkdtemp(prefix="todof4-"))
os.environ["TODO_HOME"] = str(TMP_ROOT / "home")
os.environ["TODO_CONFIG"] = str(TMP_ROOT / "config.json")
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"
os.environ["PYTHONUTF8"] = "1"

FAKE_GUID = "11111111-2222-3333-4444-555555555555"
(TMP_ROOT / "config.json").write_text(
    json.dumps(
        {
            "client_id": FAKE_GUID,
            "port": 8791,
            "scopes": "Tasks.Read offline_access openid profile",
            "authority": "consumers",
        }
    ),
    encoding="utf-8",
)

import todo_core as core  # noqa: E402
import mcp_server  # noqa: E402

LISTS = [
    {
        "id": "list-1",
        "displayName": "Trabalho",
        "wellKnownListName": "defaultList",
        "isShared": False,
    },
    {
        "id": "list-2",
        "displayName": "Pessoal",
        "wellKnownListName": "none",
        "isShared": True,
    },
]

TASKS_LIST1 = [
    {
        "id": "task-1",
        "title": "Escrever relatório",
        "status": "notStarted",
        "importance": "high",
        "dueDateTime": {"dateTime": "2026-12-01T09:00:00.0000000", "timeZone": "UTC"},
        "completedDateTime": None,
        "createdDateTime": "2026-11-20T10:00:00Z",
        "lastModifiedDateTime": "2026-11-21T10:00:00Z",
    },
    {
        "id": "task-2",
        "title": "Reunião semanal",
        "status": "inProgress",
        "importance": "normal",
        "dueDateTime": {"dateTime": "2026-11-30T14:00:00.0000000", "timeZone": "UTC"},
        "completedDateTime": None,
        "createdDateTime": "2026-11-19T10:00:00Z",
        "lastModifiedDateTime": "2026-11-22T10:00:00Z",
    },
    {
        "id": "task-3",
        "title": "Tarefa já concluída",
        "status": "completed",
        "importance": "low",
        "dueDateTime": None,
        "completedDateTime": {"dateTime": "2026-11-25T18:00:00.0000000", "timeZone": "UTC"},
        "createdDateTime": "2026-11-18T10:00:00Z",
        "lastModifiedDateTime": "2026-11-25T18:00:00Z",
    },
]

TASKS_LIST2 = [
    {
        "id": "task-9",
        "title": "Comprar pão",
        "status": "notStarted",
        "importance": "normal",
        "dueDateTime": None,
        "completedDateTime": None,
        "createdDateTime": "2026-11-27T08:00:00Z",
        "lastModifiedDateTime": "2026-11-27T08:00:00Z",
    }
]

CHECKLIST_TASK1 = [
    {
        "id": "cl-1",
        "displayName": "Revisar números",
        "isChecked": False,
        "createdDateTime": "2026-11-20T10:05:00Z",
        "checkedDateTime": None,
    },
    {
        "id": "cl-2",
        "displayName": "Enviar por e-mail",
        "isChecked": True,
        "createdDateTime": "2026-11-20T10:06:00Z",
        "checkedDateTime": "2026-11-22T11:00:00Z",
    },
]

# Campos enxutos exigidos no $select da listagem.
SELECT_FIELDS = {
    "id",
    "title",
    "status",
    "importance",
    "dueDateTime",
    "completedDateTime",
    "createdDateTime",
    "lastModifiedDateTime",
}

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"}


def _tasks_for(list_id: str) -> list[dict]:
    if list_id == "list-1":
        return TASKS_LIST1
    if list_id == "list-2":
        return TASKS_LIST2
    return []


class FakeGraph(BaseHTTPRequestHandler):
    """Graph fake: só leitura. Registra método+path. 429/401 uma vez opcionais."""

    def _record(self, method: str) -> None:
        self.server.requests.append((method, self.path))  # type: ignore[attr-defined]

    def _json(self, status: int, payload, headers=None) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(raw)

    def _once_flag(self, name: str) -> bool:
        """Devolve True (e consome) se `name` ainda não disparou."""
        flag = self.server.once  # type: ignore[attr-defined]
        if name in flag:
            return False
        flag.add(name)
        return True

    def do_GET(self) -> None:  # noqa: N802
        self._record("GET")
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # 429 uma vez
        if path.endswith("/tasks") and "list-429" in path:
            if self._once_flag("429"):
                self._json(429, {"error": {"code": "TooManyRequests", "message": "slow"}},
                           headers={"Retry-After": "1"})
                return
            self._json(200, {"value": TASKS_LIST1[:1]})
            return

        # 401 uma vez
        if path.endswith("/tasks") and "list-401" in path:
            if self._once_flag("401"):
                self._json(401, {"error": {"code": "InvalidAuthenticationToken", "message": "expired"}})
                return
            self._json(200, {"value": TASKS_LIST1[:1]})
            return

        # lista de listas
        if path == "/me/todo/lists":
            self._json(200, {"value": LISTS})
            return

        # paginação (@odata.nextLink) para list-paged
        if path.endswith("/tasks") and "list-paged" in path:
            base = self.server.base  # type: ignore[attr-defined]
            if query.get("$skiptoken", [""])[0] == "PAGE2":
                self._json(200, {"value": TASKS_LIST2})
                return
            next_link = (
                base + "/me/todo/lists/list-paged/tasks?$skiptoken=PAGE2"
            )
            self._json(200, {"value": TASKS_LIST1[:1], "@odata.nextLink": next_link})
            return

        # checklist
        if path.endswith("/checklistItems"):
            parts = path.strip("/").split("/")
            task_id = parts[-2]
            self._json(200, {"value": CHECKLIST_TASK1 if task_id == "task-1" else []})
            return

        # tarefas de uma lista
        if path.endswith("/tasks"):
            parts = path.strip("/").split("/")
            list_id = parts[-2]
            self._json(200, {"value": _tasks_for(list_id)})
            return

        # detalhe de uma tarefa
        if "/tasks/" in path:
            parts = path.strip("/").split("/")
            task_id = parts[-1]
            list_id = parts[-3]
            for task in _tasks_for(list_id):
                if task["id"] == task_id:
                    self._json(200, task)
                    return
            self._json(404, {"error": {"code": "itemNotFound", "message": "não achei"}})
            return

        self._json(404, {"error": {"code": "notFound", "message": path}})

    # Qualquer método de escrita é registrado e rejeitado.
    def _write_blocked(self) -> None:
        self._record(self.command)
        self._json(405, {"error": {"code": "methodNotAllowed", "message": "read-only"}})

    do_POST = _write_blocked  # noqa: N815
    do_PUT = _write_blocked  # noqa: N815
    do_PATCH = _write_blocked  # noqa: N815
    do_DELETE = _write_blocked  # noqa: N815

    def log_message(self, *_args) -> None:
        return


class FakeToken(BaseHTTPRequestHandler):
    """Fake de /consumers/oauth2/v2.0/token (refresh) para o 401-forçado."""

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = parse_qs(self.rfile.read(length).decode("utf-8"))
        self.server.token_posts.append(body)  # type: ignore[attr-defined]
        if body.get("grant_type", [""])[0] != "refresh_token":
            self._json(400, {"error": "invalid_request"})
            return
        self._json(
            200,
            {
                "token_type": "Bearer",
                "expires_in": 3600,
                "access_token": "access-refreshed",
                "refresh_token": "test-rt-rotated",
            },
        )

    def _json(self, status: int, payload) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *_args) -> None:
        return


def _save_test_token() -> None:
    core.save_token(
        core.TokenRecord(
            refresh_token="test-rt",
            access_token="access-old",
            token_type="Bearer",
            expires_at=time.time() + 3600,
            account="marlon@example.com",
            last_refresh=core.iso_now(),
            refresh_expires_at=core.iso_now(),
            scopes="Tasks.Read offline_access openid profile",
            client_id=FAKE_GUID,
        )
    )


class F4McpTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = ThreadingHTTPServer(("127.0.0.1", 0), FakeGraph)
        cls.graph.requests = []  # type: ignore[attr-defined]
        cls.graph.once = set()  # type: ignore[attr-defined]
        cls.graph_base = f"http://127.0.0.1:{cls.graph.server_port}"
        cls.graph.base = cls.graph_base  # type: ignore[attr-defined]
        cls.graph_thread = threading.Thread(target=cls.graph.serve_forever, daemon=True)
        cls.graph_thread.start()

        cls.token = ThreadingHTTPServer(("127.0.0.1", 0), FakeToken)
        cls.token.token_posts = []  # type: ignore[attr-defined]
        cls.token_base = f"http://127.0.0.1:{cls.token.server_port}"
        cls.token_thread = threading.Thread(target=cls.token.serve_forever, daemon=True)
        cls.token_thread.start()

        cls._real_graph_base = core.GRAPH_BASE
        cls._real_login_base = core.LOGIN_BASE
        core.GRAPH_BASE = cls.graph_base
        core.LOGIN_BASE = cls.token_base

    @classmethod
    def tearDownClass(cls) -> None:
        core.GRAPH_BASE = cls._real_graph_base
        core.LOGIN_BASE = cls._real_login_base
        cls.graph.shutdown()
        cls.graph.server_close()
        cls.token.shutdown()
        cls.token.server_close()
        shutil.rmtree(TMP_ROOT, ignore_errors=True)

    def setUp(self) -> None:
        core.delete_token()
        self.graph.requests.clear()  # type: ignore[attr-defined]
        self.graph.once.clear()  # type: ignore[attr-defined]
        self.token.token_posts.clear()  # type: ignore[attr-defined]

    async def _call(self, name: str, args: dict | None = None):
        return await mcp_server.server.call_tool(name, args or {})

    def _payload(self, result) -> object:
        self.assertFalse(result.is_error, msg=_text(result))
        text = _text(result)
        return json.loads(text)

    # --- 3 tools registradas, readOnlyHint ---------------------------------
    async def test_three_readonly_tools_registered(self) -> None:
        tools = await mcp_server.server.list_tools()
        names = {t.name for t in tools}
        self.assertEqual(
            names, {"todo_list_lists", "todo_list_tasks", "todo_get_task"}
        )
        for tool in tools:
            self.assertTrue(tool.annotations.read_only_hint, msg=tool.name)
            self.assertTrue(tool.description, msg=tool.name)

    # --- todo_list_lists ----------------------------------------------------
    async def test_todo_list_lists_fields(self) -> None:
        _save_test_token()
        result = await self._call("todo_list_lists")
        payload = self._payload(result)
        lists = payload["lists"]
        self.assertEqual(len(lists), 2)
        first = lists[0]
        self.assertEqual(first["id"], "list-1")
        self.assertEqual(first["display_name"], "Trabalho")
        self.assertEqual(first["well_known"], "defaultList")
        self.assertFalse(first["is_shared"])
        self.assertTrue(lists[1]["is_shared"])
        self.assertEqual(first["total"], 3)
        self.assertEqual(first["open"], 2)

    # --- todo_list_tasks ----------------------------------------------------
    async def test_todo_list_tasks_fields_and_select(self) -> None:
        _save_test_token()
        payload = self._payload(await self._call("todo_list_tasks", {"list_id": "list-1"}))
        self.assertIn("tasks", payload)
        self.assertIn("has_more", payload)
        # default include_completed=false -> esconde concluídas
        ids = [t["id"] for t in payload["tasks"]]
        self.assertEqual(ids, ["task-1", "task-2"])
        for task in payload["tasks"]:
            self.assertEqual(set(task.keys()), SELECT_FIELDS, msg=task)
        task1 = next(t for t in payload["tasks"] if t["id"] == "task-1")
        self.assertEqual(task1["title"], "Escrever relatório")
        self.assertEqual(task1["status"], "notStarted")
        self.assertEqual(task1["importance"], "high")
        self.assertEqual(task1["dueDateTime"]["timeZone"], "UTC")
        # $select enxuto no request
        task_reqs = [p for m, p in self.graph.requests if "/tasks" in p and m == "GET"]
        self.assertTrue(any(f"$select={core.TASK_SELECT}" in p for p in task_reqs))

    async def test_todo_list_tasks_include_completed_filter(self) -> None:
        _save_test_token()
        without = self._payload(
            await self._call(
                "todo_list_tasks",
                {"list_id": "list-1", "include_completed": False},
            )
        )
        with_done = self._payload(
            await self._call(
                "todo_list_tasks",
                {"list_id": "list-1", "include_completed": True},
            )
        )
        self.assertNotIn("task-3", [t["id"] for t in without["tasks"]])
        self.assertIn("task-3", [t["id"] for t in with_done["tasks"]])
        self.assertEqual(len(with_done["tasks"]), 3)

    async def test_todo_list_tasks_has_more_limit(self) -> None:
        _save_test_token()
        payload = self._payload(
            await self._call(
                "todo_list_tasks",
                {"list_id": "list-1", "include_completed": True, "limit": 1},
            )
        )
        self.assertEqual(len(payload["tasks"]), 1)
        self.assertTrue(payload["has_more"])

    async def test_todo_list_tasks_has_more_pagination(self) -> None:
        _save_test_token()
        # segue @odata.nextLink; com limite alto, tudo vem; sem nextLink no fim -> has_more False
        payload = self._payload(
            await self._call(
                "todo_list_tasks",
                {"list_id": "list-paged", "include_completed": True, "limit": 50},
            )
        )
        ids = [t["id"] for t in payload["tasks"]]
        self.assertEqual(ids, ["task-1", "task-9"])  # página 1 + página 2
        self.assertFalse(payload["has_more"])
        paged = [p for m, p in self.graph.requests if "list-paged" in p]
        self.assertEqual(len(paged), 2)  # seguiu o nextLink

    async def test_todo_list_tasks_max_pages_truncation(self) -> None:
        _save_test_token()
        payload = self._payload(
            await self._call(
                "todo_list_tasks",
                {"list_id": "list-paged", "include_completed": True, "max_pages": 1},
            )
        )
        self.assertTrue(payload["has_more"])  # parou no teto com nextLink pendente
        paged = [p for m, p in self.graph.requests if "list-paged" in p]
        self.assertEqual(len(paged), 1)

    # --- todo_get_task ------------------------------------------------------
    async def test_todo_get_task_with_checklist(self) -> None:
        _save_test_token()
        payload = self._payload(
            await self._call(
                "todo_get_task", {"list_id": "list-1", "task_id": "task-1"}
            )
        )
        self.assertEqual(payload["id"], "task-1")
        self.assertEqual(payload["title"], "Escrever relatório")
        self.assertEqual(payload["status"], "notStarted")
        checklist = payload["checklistItems"]
        self.assertEqual(len(checklist), 2)
        self.assertEqual(checklist[0]["id"], "cl-1")
        self.assertEqual(checklist[0]["displayName"], "Revisar números")
        self.assertFalse(checklist[0]["isChecked"])
        self.assertTrue(checklist[1]["isChecked"])
        self.assertIn("createdDateTime", checklist[0])
        self.assertIn("checkedDateTime", checklist[0])
        # chamada separada em /checklistItems, sem $expand
        checklist_reqs = [p for m, p in self.graph.requests if p.endswith("/checklistItems")]
        self.assertEqual(len(checklist_reqs), 1)
        self.assertNotIn("$expand", checklist_reqs[0])

    async def test_todo_get_task_without_checklist(self) -> None:
        _save_test_token()
        payload = self._payload(
            await self._call(
                "todo_get_task",
                {"list_id": "list-1", "task_id": "task-1", "include_checklist": False},
            )
        )
        self.assertNotIn("checklistItems", payload)
        self.assertFalse(any(p.endswith("/checklistItems") for m, p in self.graph.requests))

    # --- sem token ----------------------------------------------------------
    async def test_no_token_actionable_error(self) -> None:
        core.delete_token()
        for name, args in [
            ("todo_list_lists", {}),
            ("todo_list_tasks", {"list_id": "list-1"}),
            ("todo_get_task", {"list_id": "list-1", "task_id": "task-1"}),
        ]:
            result = await self._call(name, args)
            self.assertTrue(result.is_error, msg=name)
            text = _text(result)
            self.assertIn(mcp_server.LOGIN_MESSAGE, text, msg=name)
            self.assertIn("INICIAR.bat", text, msg=name)
            self.assertNotIn("Traceback", text, msg=name)

    # --- 401: refresh forçado uma vez ---------------------------------------
    async def test_401_forces_single_refresh_then_succeeds(self) -> None:
        _save_test_token()
        payload = self._payload(
            await self._call("todo_list_tasks", {"list_id": "list-401"})
        )
        self.assertEqual(len(payload["tasks"]), 1)
        # houve exatamente 1 renovação forçada no fake de token
        refresh_posts = [
            b for b in self.token.token_posts
            if b.get("grant_type", [""])[0] == "refresh_token"
        ]
        self.assertEqual(len(refresh_posts), 1)
        # e a segunda tentativa no Graph usou o token renovado
        graph_calls = [p for m, p in self.graph.requests if "list-401" in p]
        self.assertEqual(len(graph_calls), 2)
        # token rotacionado persistido pelo núcleo
        self.assertEqual(core.load_token().refresh_token, "test-rt-rotated")

    async def test_401_persisting_becomes_reauth_required(self) -> None:
        # núcleo: _with_refresh converte 401 persistente em ReauthRequired
        _save_test_token()
        # token fake que sempre 401
        original = core._graph_get

        def always_401(url, access_token, attempts=3):
            raise core.GraphAuthError("401")

        core._graph_get = always_401  # type: ignore[assignment]
        try:
            with self.assertRaises(core.ReauthRequired):
                core.list_tasks("access-old", "list-1")
        finally:
            core._graph_get = original  # type: ignore[assignment]

    # --- 429: espera e repete ----------------------------------------------
    async def test_429_waits_and_retries(self) -> None:
        _save_test_token()
        before = len(self.graph.requests)
        payload = self._payload(
            await self._call("todo_list_tasks", {"list_id": "list-429"})
        )
        self.assertEqual(len(payload["tasks"]), 1)
        calls = [p for m, p in self.graph.requests[before:] if "list-429" in p]
        self.assertEqual(len(calls), 2)  # 429 + repetição

    async def test_429_core_waits_and_retries(self) -> None:
        _save_test_token()
        slept = []
        original_sleep = core.time.sleep
        core.time.sleep = lambda s: slept.append(s)  # type: ignore[assignment]
        try:
            result = core.list_tasks("access-old", "list-429")
        finally:
            core.time.sleep = original_sleep  # type: ignore[assignment]
        self.assertEqual(len(result["tasks"]), 1)
        self.assertTrue(slept, "deveria esperar antes de repetir")  # espera
        self.assertGreaterEqual(slept[0], 1.0)

    # --- nenhuma chamada de escrita ----------------------------------------
    async def test_only_get_no_writes(self) -> None:
        _save_test_token()
        await self._call("todo_list_lists")
        await self._call("todo_list_tasks", {"list_id": "list-1", "include_completed": True})
        await self._call("todo_list_tasks", {"list_id": "list-paged"})
        await self._call("todo_get_task", {"list_id": "list-1", "task_id": "task-1"})
        await self._call("todo_list_tasks", {"list_id": "list-429"})
        methods = {m for m, _ in self.graph.requests}
        self.assertEqual(methods, {"GET"}, msg=str(self.graph.requests))
        for method, _path in self.graph.requests:
            self.assertNotIn(method, WRITE_METHODS)

def _text(result) -> str:
    parts = []
    for block in result.content:
        parts.append(getattr(block, "text", ""))
    return "".join(parts)


class StdioProbeTests(unittest.TestCase):
    """Probe real por stdio: 3 tools, uma linha JSON por resposta, nada no stdout."""

    def _python(self) -> str:
        return str(ROOT / ".venv" / "Scripts" / "python.exe")

    def _env(self, home: str) -> dict:
        env = dict(os.environ)
        env["PYTHONPATH"] = ""
        env["PYTHONUTF8"] = "1"
        env["TODO_HOME"] = home
        env["TODO_CONFIG"] = os.environ["TODO_CONFIG"]
        return env

    async def _sdk_probe(self, home: str):
        from mcp.client.session import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client

        params = StdioServerParameters(
            command=self._python(),
            args=[str(ROOT / "mcp_server.py")],
            env=self._env(home),
            cwd=str(ROOT),
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                call = await session.call_tool("todo_list_lists", {})
                return tools, call

    def test_sdk_stdio_three_tools_and_no_token(self) -> None:
        home = tempfile.mkdtemp(prefix="todof4-stdio-")
        try:
            tools, call = asyncio.run(self._sdk_probe(home))
        finally:
            shutil.rmtree(home, ignore_errors=True)
        names = sorted(t.name for t in tools.tools)
        self.assertEqual(names, ["todo_get_task", "todo_list_lists", "todo_list_tasks"])
        for tool in tools.tools:
            self.assertTrue(tool.annotations.read_only_hint, msg=tool.name)
        # sem token -> erro acionável, sem traceback
        self.assertTrue(call.is_error)
        text = call.content[0].text
        self.assertIn(mcp_server.LOGIN_MESSAGE, text)
        self.assertNotIn("Traceback", text)

    def test_raw_stdio_one_line_json_no_extra_stdout(self) -> None:
        import subprocess

        home = tempfile.mkdtemp(prefix="todof4-raw-")
        requests = (
            '{"jsonrpc":"2.0","id":1,"method":"initialize","params":'
            '{"protocolVersion":"2025-06-18","capabilities":{},'
            '"clientInfo":{"name":"probe","version":"0.1.0"}}}\n'
            '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
            '{"jsonrpc":"2.0","id":3,"method":"tools/list","params":{}}\n'
        )
        try:
            proc = subprocess.run(
                [self._python(), str(ROOT / "mcp_server.py")],
                input=requests,
                capture_output=True,
                text=True,
                env=self._env(home),
                cwd=str(ROOT),
                timeout=60,
            )
        finally:
            shutil.rmtree(home, ignore_errors=True)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr[-2000:])
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        self.assertTrue(lines, msg=proc.stderr[-2000:])
        for ln in lines:
            json.loads(ln)  # cada linha é JSON válido; nada extra no stdout
        # seleciona a resposta tools/list (id=3), não a capability 'tools' do initialize
        tool_resp = next(json.loads(ln) for ln in lines if json.loads(ln).get("id") == 3)
        tools = tool_resp["result"]["tools"]
        self.assertEqual(
            sorted(t["name"] for t in tools),
            ["todo_get_task", "todo_list_lists", "todo_list_tasks"],
        )
        for t in tools:
            self.assertTrue(t["annotations"]["readOnlyHint"], msg=t["name"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
