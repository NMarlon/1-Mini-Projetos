#!/usr/bin/env python3
"""P-14 - Medidor de baseline do Hermes Agent (somente leitura, stdlib)."""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import http.client
import json
import os
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

HERMES_HOME = Path(os.environ.get("LOCALAPPDATA", r"C:\Users\Marlon\AppData\Local")) / "hermes"
HOST = "127.0.0.1"
PORT = 80
ENDPOINTS = ["/api/health", "/api/status", "/api/model/info"]
HTTP_TIMEOUT = 35.0

LOG_TAIL_BYTES = 4 * 1024 * 1024
LOG_WINDOW_S = 300
TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d{3}")

# ----- Windows process metrics via ctypes -----
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TH32CS_SNAPTHREAD = 0x00000004
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wt.DWORD), ("dwHighDateTime", wt.DWORD)]


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class THREADENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ThreadID", wt.DWORD),
        ("th32OwnerProcessID", wt.DWORD),
        ("tpBasePri", wt.LONG),
        ("tpDeltaPri", wt.LONG),
        ("dwFlags", wt.DWORD),
    ]


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CloseHandle.restype = wt.BOOL
kernel32.GetProcessTimes.argtypes = [wt.HANDLE, ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
                                     ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME)]
kernel32.GetProcessTimes.restype = wt.BOOL
kernel32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wt.HANDLE
kernel32.Thread32First.argtypes = [wt.HANDLE, ctypes.POINTER(THREADENTRY32)]
kernel32.Thread32First.restype = wt.BOOL
kernel32.Thread32Next.argtypes = [wt.HANDLE, ctypes.POINTER(THREADENTRY32)]
kernel32.Thread32Next.restype = wt.BOOL


def _ft_to_100ns(ft: FILETIME) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def _count_threads(pid: int) -> int | None:
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if snap == INVALID_HANDLE_VALUE or not snap:
        return None
    try:
        entry = THREADENTRY32()
        entry.dwSize = ctypes.sizeof(THREADENTRY32)
        count = 0
        ok = kernel32.Thread32First(snap, ctypes.byref(entry))
        while ok:
            if entry.th32OwnerProcessID == pid:
                count += 1
            ok = kernel32.Thread32Next(snap, ctypes.byref(entry))
        return count
    finally:
        kernel32.CloseHandle(snap)


def process_stats(pid: int | None) -> dict:
    out = {"pid": pid, "rss_mb": None, "threads": None, "cpu_s": None}
    if not pid:
        return out
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return out
    try:
        c, e, k, u = FILETIME(), FILETIME(), FILETIME(), FILETIME()
        if kernel32.GetProcessTimes(handle, ctypes.byref(c), ctypes.byref(e),
                                    ctypes.byref(k), ctypes.byref(u)):
            out["cpu_s"] = round((_ft_to_100ns(k) + _ft_to_100ns(u)) / 1e7, 3)
        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        try:
            get_mem = kernel32.K32GetProcessMemoryInfo
            get_mem.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wt.DWORD]
            get_mem.restype = wt.BOOL
            if get_mem(handle, ctypes.byref(pmc), pmc.cb):
                out["rss_mb"] = round(pmc.WorkingSetSize / (1024 * 1024), 1)
        except AttributeError:
            pass
        out["threads"] = _count_threads(pid)
    finally:
        kernel32.CloseHandle(handle)
    return out


def discover_serve_pid() -> int | None:
    cmd = ("Get-NetTCPConnection -LocalPort 80 -State Listen | "
           "Select-Object -First 1 -ExpandProperty OwningProcess")
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True, text=True, timeout=30,
        )
        for line in r.stdout.splitlines():
            line = line.strip()
            if line.isdigit():
                return int(line)
    except Exception:
        pass
    return None


def gateway_pid() -> int | None:
    try:
        data = json.loads((HERMES_HOME / "gateway_state.json").read_text(encoding="utf-8"))
        pid = data.get("pid")
        return int(pid) if pid is not None else None
    except Exception:
        return None


def measure_http(path: str) -> dict:
    t0 = time.perf_counter()
    codigo = None
    body = b""
    try:
        conn = http.client.HTTPConnection(HOST, PORT, timeout=HTTP_TIMEOUT)
        try:
            conn.request("GET", path, headers={"Connection": "close"})
            resp = conn.getresponse()
            codigo = resp.status
            body = resp.read(1024 * 1024)
        finally:
            conn.close()
    except Exception:
        codigo = None
    ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {"codigo": codigo, "ms": ms, "body": body}


def extract_status(body: bytes) -> dict:
    out = {"active_agents": None, "gateway_running": None,
           "gateway_state": None, "active_sessions": None}
    try:
        data = json.loads(body.decode("utf-8"))
        if isinstance(data, dict):
            for k in out:
                if k in data:
                    out[k] = data[k]
    except Exception:
        pass
    return out


def db_sizes() -> list[dict]:
    files: list[Path] = []
    try:
        files.extend(HERMES_HOME.glob("state.db*"))
        for p in (HERMES_HOME / "profiles").glob("*/state.db*"):
            files.append(p)
    except Exception:
        pass
    out = []
    for f in sorted(set(files), key=lambda x: str(x).lower()):
        try:
            if f.is_file():
                rel = f.relative_to(HERMES_HOME).as_posix()
                out.append({"arquivo": rel, "bytes": f.stat().st_size})
        except Exception:
            continue
    return out


def count_approval_timeouts(now: datetime) -> int | None:
    paths = [HERMES_HOME / "logs" / "agent.log"]
    try:
        paths.extend((HERMES_HOME / "profiles").glob("*/logs/agent.log"))
    except Exception:
        pass
    cutoff = now - timedelta(seconds=LOG_WINDOW_S)
    total = 0
    read_any = False
    for path in paths:
        try:
            if not path.is_file():
                continue
            read_any = True
            with path.open("rb") as fh:
                fh.seek(0, os.SEEK_END)
                size = fh.tell()
                start = max(0, size - LOG_TAIL_BYTES)
                fh.seek(start)
                chunk = fh.read()
            text = chunk.decode("utf-8", errors="replace")
            lines = text.splitlines()
            if start > 0 and lines:
                lines = lines[1:]  # primeira linha pode estar truncada
            for line in lines:
                if "approvals.timeout=" not in line:
                    continue
                m = TS_RE.match(line)
                if not m:
                    continue
                try:
                    ts = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                if cutoff <= ts <= now + timedelta(seconds=60):
                    total += 1
        except Exception:
            return None
    return total if read_any else 0


def take_sample(prev: dict, serve_pid: int | None) -> dict:
    now = datetime.now()
    http_out = {}
    status_out = None
    for ep in ENDPOINTS:
        r = measure_http(ep)
        http_out[ep] = {"codigo": r["codigo"], "ms": r["ms"]}
        if ep == "/api/status":
            status_out = extract_status(r["body"]) if r["codigo"] == 200 else {
                "active_agents": None, "gateway_running": None,
                "gateway_state": None, "active_sessions": None}

    gw = process_stats(gateway_pid())
    sv = process_stats(serve_pid)

    for key in ("gateway", "serve"):
        cur = gw if key == "gateway" else sv
        old = prev.get(key) if prev else None
        delta = None
        if old and old.get("pid") == cur.get("pid") and old.get("cpu_s") is not None \
                and cur.get("cpu_s") is not None:
            d = round(cur["cpu_s"] - old["cpu_s"], 3)
            delta = d if d >= 0 else None
        cur["cpu_delta_s"] = delta

    return {
        "ts": now.isoformat(timespec="seconds"),
        "http": http_out,
        "status": status_out,
        "gateway": gw,
        "serve": sv,
        "db": db_sizes(),
        "erros_5min": count_approval_timeouts(now),
    }


def summarize(samples: list[dict], wall_s: float) -> dict:
    endpoints = {}
    for ep in ENDPOINTS:
        ms_ok = [s["http"][ep]["ms"] for s in samples
                 if s["http"][ep]["codigo"] == 200 and s["http"][ep]["ms"] is not None]
        n = len(samples)
        ok = len(ms_ok)
        endpoints[ep] = {
            "n": n,
            "ok": ok,
            "min_ms": min(ms_ok) if ms_ok else None,
            "mediana_ms": round(statistics.median(ms_ok), 1) if ms_ok else None,
            "max_ms": max(ms_ok) if ms_ok else None,
        }

    def proc_summary(name: str) -> dict:
        rows = [s[name] for s in samples]
        rss = [r["rss_mb"] for r in rows if r.get("rss_mb") is not None]
        threads = [r["threads"] for r in rows if r.get("threads") is not None]
        deltas = [r["cpu_delta_s"] for r in rows if r.get("cpu_delta_s") is not None]
        total = round(sum(deltas), 3) if deltas else 0.0
        return {
            "rss_mb": ({"min": min(rss), "mediana": round(statistics.median(rss), 1),
                        "max": max(rss)} if rss else None),
            "threads": ({"min": min(threads), "mediana": round(statistics.median(threads), 1),
                         "max": max(threads)} if threads else None),
            "cpu_delta_s_total": total,
            "cpu_pct_amostra": (round(total / wall_s * 100.0, 1) if wall_s > 0 else None),
            "pico_threads": max(threads) if threads else None,
        }

    aa = [s["status"]["active_agents"] for s in samples
          if s.get("status") and isinstance(s["status"].get("active_agents"), (int, float))]

    return {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "amostras": len(samples),
        "janela_s": round(wall_s, 3),
        "endpoints": endpoints,
        "gateway": proc_summary("gateway"),
        "serve": proc_summary("serve"),
        "active_agents": {"min": min(aa) if aa else None, "max": max(aa) if aa else None},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Medidor de baseline do Hermes Agent (somente leitura)")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.out:
        out_path = Path(args.out)
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        out_path = Path("evidencias") / f"medicao-{stamp}.jsonl"
    out_path = out_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    s = str(out_path)
    summary_path = Path(s[:-6] + ".summary.json" if s.endswith(".jsonl") else s + ".summary.json")

    serve_pid = discover_serve_pid()

    samples: list[dict] = []
    prev: dict = {}
    t_first = None
    t_last = None
    try:
        with out_path.open("w", encoding="utf-8", newline="\n") as fh:
            for i in range(args.samples):
                sample = take_sample(prev, serve_pid)
                now_t = time.perf_counter()
                if i == 0:
                    t_first = now_t
                t_last = now_t
                fh.write(json.dumps(sample, ensure_ascii=False) + "\n")
                fh.flush()
                prev = {"gateway": sample["gateway"], "serve": sample["serve"]}
                samples.append(sample)
                if i < args.samples - 1:
                    time.sleep(max(0.0, args.interval))
    except KeyboardInterrupt:
        pass

    if not samples:
        print("nenhuma amostra coletada", file=sys.stderr)
        return 2

    wall_s = (t_last - t_first) if (t_first is not None and t_last is not None) else 0.0
    summary = summarize(samples, wall_s)
    summary["arquivo_jsonl"] = str(out_path)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\njsonl: {out_path}")
    print(f"summary: {summary_path}")

    health_responded = any(s["http"]["/api/health"]["codigo"] is not None for s in samples)
    return 0 if health_responded else 2


if __name__ == "__main__":
    sys.exit(main())
