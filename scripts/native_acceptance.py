"""Run functional acceptance against a packaged PROVENYXIS executable."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    from scripts.create_pdf_fixture import create_pdf
except ModuleNotFoundError:  # direct execution from the scripts directory
    from create_pdf_fixture import create_pdf


def _call(base: str, path: str, *, method: str = "GET", body: bytes | None = None, headers: dict[str, str] | None = None) -> dict:
    request = Request(f"{base}{path}", data=body, headers=headers or {}, method=method)
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def _wait_ready(base: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"packaged application exited before readiness: {process.returncode}")
        try:
            if _call(base, "/health").get("status") == "ok":
                _call(base, "/readiness")
                return
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
            pass
        time.sleep(0.5)
    raise RuntimeError("packaged application did not become ready")


def _stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        try:
            process.wait(timeout=25)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=15)
    if process.returncode not in (0, -15, 143):
        raise RuntimeError(f"packaged application exited with {process.returncode}")


def _run_once(executable: Path, workspace: Path, port: int, fixture_root: Path) -> None:
    stop_file = workspace.parent / f"provenyxis-stop-{port}"
    stop_file.unlink(missing_ok=True)
    environment = os.environ.copy()
    environment.update(
        {
            "PROVENYXIS_SMOKE_ONLY": "1",
            "PROVENYXIS_SMOKE_PORT": str(port),
            "PROVENYXIS_SMOKE_HOLD_SECONDS": "20",
            "PROVENYXIS_SMOKE_STOP_FILE": str(stop_file),
            "PROVENYXIS_WORKSPACE": str(workspace),
        }
    )
    process = subprocess.Popen([str(executable)], env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    try:
        _wait_ready(base, process)
        for filename, payload in (
            ("native-acceptance.txt", b"PROVENYXIS native acceptance TXT citation evidence."),
            ("native-acceptance.pdf", create_pdf("PROVENYXIS native acceptance PDF citation evidence.")),
        ):
            result = _call(
                base,
                "/v1/documents",
                method="POST",
                body=payload,
                headers={
                    "x-filename": filename,
                    "x-project": "native-acceptance",
                    "x-department": "engineering",
                    "x-document-type": "report",
                },
            )
            if result.get("chunks", 0) < 1:
                raise AssertionError(f"no indexed chunks for {filename}: {result}")
        result = _call(
            base,
            "/v1/retrieve",
            method="POST",
            body=json.dumps({"query": "PDF citation evidence", "mode": "bm25", "top_k": 5}).encode(),
            headers={"Content-Type": "application/json"},
        )
        rows = result.get("results", [])
        matching = next((row for row in rows if row.get("source", {}).get("filename") == "native-acceptance.pdf"), None)
        if not matching or not matching.get("document_id") or not matching.get("version_id") or not matching.get("chunk_id"):
            raise AssertionError(f"citation lineage missing: {result}")
        insufficient = _call(
            base,
            "/v1/retrieve",
            method="POST",
            body=json.dumps({"query": "zebra quantum cobalt", "mode": "bm25", "top_k": 5}).encode(),
            headers={"Content-Type": "application/json"},
        )
        if insufficient.get("results"):
            raise AssertionError(f"insufficient-evidence query returned results: {insufficient}")
    finally:
        stop_file.write_text("stop\n", encoding="utf-8")
        _stop(process)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--sentinel", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18120)
    args = parser.parse_args()
    executable = args.executable
    if executable.suffix == ".app":
        executable = executable / "Contents" / "MacOS" / "PROVENYXIS"
    if not executable.is_file():
        raise SystemExit(f"packaged executable does not exist: {executable}")
    args.workspace.mkdir(parents=True, exist_ok=True)
    args.sentinel.parent.mkdir(parents=True, exist_ok=True)
    args.sentinel.write_text("native-acceptance-sentinel\n", encoding="utf-8")
    fixture_root = args.workspace.parent / "provenyxis-native-fixtures"
    fixture_root.mkdir(parents=True, exist_ok=True)
    _run_once(executable, args.workspace, args.port, fixture_root)
    _run_once(executable, args.workspace, args.port + 1, fixture_root)
    if args.sentinel.read_text(encoding="utf-8") != "native-acceptance-sentinel\n":
        raise SystemExit("external sentinel changed")
    print(json.dumps({"status": "passed", "workspace": str(args.workspace), "sentinel": str(args.sentinel)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
