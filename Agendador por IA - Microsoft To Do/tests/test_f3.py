"""Testes de aceite da F3 (P-08) — sem conta real, sem Graph.

Rodar:
    .venv\\Scripts\\python.exe -m unittest discover -s tests -v

Todo o estado vai para uma pasta temporária (TODO_HOME/TODO_CONFIG), exceto
o teste de texto claro que também verifica o blob gerado.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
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

TMP_ROOT = Path(tempfile.mkdtemp(prefix="todof3-"))
os.environ["TODO_HOME"] = str(TMP_ROOT / "home")
os.environ["TODO_CONFIG"] = str(TMP_ROOT / "config.json")
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

FAKE_GUID = "11111111-2222-3333-4444-555555555555"
(TMP_ROOT / "config.json").write_text(
    json.dumps(
        {
            "client_id": FAKE_GUID,
            "port": 8791,
            "scopes": "Tasks.ReadWrite User.Read offline_access openid profile",
            "authority": "consumers",
        }
    ),
    encoding="utf-8",
)

import todo_core as core  # noqa: E402


class FakeTokenHandler(BaseHTTPRequestHandler):
    """Fake de /consumers/oauth2/v2.0/token com rotação de refresh token."""

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = parse_qs(self.rfile.read(length).decode("utf-8"))
        grant = body.get("grant_type", [""])[0]
        refresh = body.get("refresh_token", [""])[0]

        if not self.path.endswith("/consumers/oauth2/v2.0/token") or grant != "refresh_token":
            self._json(400, {"error": "invalid_request", "error_description": "grant inesperado"})
            return
        if refresh == "old-rt":
            self._json(
                200,
                {
                    "token_type": "Bearer",
                    "scope": "Tasks.ReadWrite User.Read offline_access openid profile",
                    "expires_in": 3600,
                    "access_token": "access-new",
                    "refresh_token": "refresh-new",
                },
            )
            return
        if refresh == "refresh-new":
            self._json(
                200,
                {
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "access_token": "access-newer",
                    "refresh_token": "refresh-newer",
                },
            )
            return
        self._json(
            400,
            {
                "error": "invalid_grant",
                "error_description": "AADSTS70008: refresh token expirado ou revogado.",
            },
        )

    def _json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *_args) -> None:
        return


class F3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeTokenHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.fake_login_base = f"http://127.0.0.1:{cls.server.server_port}"
        cls._real_login_base = core.LOGIN_BASE
        core.LOGIN_BASE = cls.fake_login_base

    @classmethod
    def tearDownClass(cls) -> None:
        core.LOGIN_BASE = cls._real_login_base
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(TMP_ROOT, ignore_errors=True)

    def setUp(self) -> None:
        core.delete_token()
        if core.status_path().exists():
            core.status_path().unlink()

    def _record(self, refresh: str = "old-rt", *, expired: bool = True) -> core.TokenRecord:
        return core.TokenRecord(
            refresh_token=refresh,
            access_token="access-old",
            expires_at=time.time() - 10 if expired else time.time() + 3600,
            account="marlon@example.com",
            last_refresh=core.iso_now(),
            refresh_expires_at=core.iso_now(
                core.datetime.now(core.timezone.utc) + core.timedelta(days=90)
            ),
            scopes="Tasks.ReadWrite User.Read offline_access openid profile",
            client_id=FAKE_GUID,
        )

    # 1) DPAPI round-trip + ciphertext
    def test_dpapi_roundtrip_and_no_plaintext(self) -> None:
        record = self._record("super-secret-refresh")
        core.save_token(record)
        loaded = core.load_token()
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.refresh_token, "super-secret-refresh")
        self.assertEqual(loaded.account, "marlon@example.com")
        blob = core.token_path().read_bytes()
        self.assertNotIn(b"refresh_token", blob)
        self.assertNotIn(b"super-secret-refresh", blob)
        self.assertNotIn(b"access-old", blob)
        self.assertGreater(len(blob), 32)
        state = core.token_status()
        self.assertTrue(state["logged_in"])
        self.assertTrue(state["auto_renew"])

    # 2) PKCE + authorize URL
    def test_pkce_and_authorize_url(self) -> None:
        verifier, challenge = core.create_pkce()
        self.assertGreaterEqual(len(verifier), 43)
        self.assertLessEqual(len(verifier), 128)
        expected = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest())
            .rstrip(b"=")
            .decode("ascii")
        )
        self.assertEqual(challenge, expected)
        state = core.create_state()
        self.assertNotEqual(state, core.create_state())
        config = core.load_config()
        uri = config.redirect_uri(8791)
        old_base = core.LOGIN_BASE
        core.LOGIN_BASE = "https://login.microsoftonline.com"
        try:
            url = core.authorize_url(config, state, challenge, uri)
        finally:
            core.LOGIN_BASE = old_base
        parsed = urlparse(url)
        self.assertEqual(parsed.scheme, "https")
        self.assertIn("/consumers/oauth2/v2.0/authorize", parsed.path)
        query = parse_qs(parsed.query)
        self.assertEqual(query["client_id"], [FAKE_GUID])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertEqual(query["code_challenge"], [challenge])
        self.assertEqual(query["state"], [state])
        self.assertEqual(query["redirect_uri"], ["http://localhost:8791/callback"])
        self.assertIn("offline_access", query["scope"][0])
        self.assertIn("Tasks.ReadWrite", query["scope"][0])
        self.assertIn("User.Read", query["scope"][0])
        self.assertNotIn("client_secret", query)

    # 3) refresh com access token expirado renova e substitui o refresh token
    def test_refresh_replaces_refresh_token(self) -> None:
        core.save_token(self._record("old-rt", expired=True))
        before = core.token_path().read_bytes()
        access = core.get_access_token(core.load_config())
        self.assertEqual(access, "access-new")
        loaded = core.load_token()
        self.assertEqual(loaded.refresh_token, "refresh-new")
        self.assertEqual(loaded.access_token, "access-new")
        self.assertEqual(loaded.account, "marlon@example.com")
        self.assertEqual(loaded.client_id, FAKE_GUID)
        self.assertGreater(loaded.expires_at, time.time())
        after = core.token_path().read_bytes()
        self.assertNotEqual(before, after)
        self.assertNotIn(b"old-rt", after)
        self.assertNotIn(b"refresh-new", after)  # cifrado no disco

    # 4) força renovação mesmo com access token válido
    def test_force_refresh_rotates_again(self) -> None:
        core.save_token(self._record("refresh-new", expired=False))
        access = core.get_access_token(core.load_config(), force_refresh=True)
        self.assertEqual(access, "access-newer")
        self.assertEqual(core.load_token().refresh_token, "refresh-newer")

    # 5) invalid_grant limpa o token e levanta erro acionável
    def test_invalid_grant_clears_token(self) -> None:
        core.save_token(self._record("revoked-rt", expired=True))
        with self.assertRaises(core.ReauthRequired) as ctx:
            core.get_access_token(core.load_config())
        self.assertIn("de novo", str(ctx.exception).lower())
        self.assertFalse(core.token_path().exists())
        self.assertFalse(core.token_status()["logged_in"])

    # 6) access token ainda válido não chama a rede
    def test_valid_access_token_does_not_hit_network(self) -> None:
        core.save_token(self._record("sem-rede", expired=False))
        old_base = core.LOGIN_BASE
        core.LOGIN_BASE = "http://127.0.0.1:1"  # nada escuta
        try:
            self.assertEqual(core.get_access_token(core.load_config()), "access-old")
        finally:
            core.LOGIN_BASE = old_base

    # 7) keepalive --check: exit 2 sem token, exit 0 com token
    def test_keepalive_check_exit_codes(self) -> None:
        python = str(Path(sys.executable))
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        env["TODO_HOME"] = os.environ["TODO_HOME"]
        env["TODO_CONFIG"] = os.environ["TODO_CONFIG"]

        no_token = subprocess.run(
            [python, str(ROOT / "keepalive.py"), "--check"],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        self.assertEqual(no_token.returncode, 2, no_token.stdout + no_token.stderr)
        self.assertIn("Sem token", no_token.stderr)

        core.save_token(self._record("check-rt", expired=False))
        with_token = subprocess.run(
            [python, str(ROOT / "keepalive.py"), "--check"],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        self.assertEqual(with_token.returncode, 0, with_token.stdout + with_token.stderr)
        self.assertIn("Logado", with_token.stdout)
        payload = json.loads(core.status_path().read_text(encoding="utf-8"))
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["account"], "marlon@example.com")
        raw_status = core.status_path().read_text(encoding="utf-8")
        self.assertNotIn("check-rt", raw_status)
        self.assertNotIn("refresh_token", raw_status)

    # 8) token file é criado dentro de %TODO_HOME% e ACL é aplicada
    def test_token_location_and_acl(self) -> None:
        core.save_token(self._record("acl-rt"))
        self.assertTrue(str(core.token_path()).startswith(os.environ["TODO_HOME"]))
        acl = subprocess.run(
            ["icacls", str(core.data_dir())],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(acl.returncode, 0)
        self.assertIn(os.environ["USERNAME"], acl.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
