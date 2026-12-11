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
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=15)
            raise RuntimeError("packaged application did not perform a graceful shutdown")
    if process.returncode not in (0, -15, 143):
        raise RuntimeError(f"packaged application exited with {process.returncode}")


def _overview(base: str) -> dict:
    return _call(base, "/v1/overview")


def _retrieval_record(base: str, query: str, filename: str) -> dict:
    result = _call(
        base,
        "/v1/retrieve",
        method="POST",
        body=json.dumps({"query": query, "mode": "bm25", "top_k": 5}).encode(),
        headers={"Content-Type": "application/json"},
    )
    matching = next((row for row in result.get("results", []) if row.get("source", {}).get("filename") == filename), None)
    if not matching:
        raise AssertionError(f"retrieval did not return {filename}: {result}")
    source = matching.get("source", {})
    record = {
        "filename": filename,
        "document_id": matching.get("document_id"),
        "version_id": matching.get("version_id"),
        "chunk_id": matching.get("chunk_id"),
        "content_hash": source.get("content_hash") or matching.get("content_hash"),
    }
    if not all(record[key] for key in ("document_id", "version_id", "chunk_id")):
        raise AssertionError(f"citation lineage missing for {filename}: {matching}")
    return record


def _assert_insufficient_evidence(base: str) -> None:
    insufficient = _call(
        base,
        "/v1/retrieve",
        method="POST",
        body=json.dumps({"query": "zebra quantum cobalt", "mode": "bm25", "top_k": 5}).encode(),
        headers={"Content-Type": "application/json"},
    )
    if insufficient.get("results"):
        raise AssertionError(f"insufficient-evidence query returned results: {insufficient}")


def _assert_persisted(initial_records: list[dict], initial_overview: dict, persisted_records: list[dict], persisted_overview: dict) -> None:
    if initial_records != persisted_records:
        raise AssertionError(f"persisted citation lineage changed after restart: {initial_records} != {persisted_records}")
    if initial_overview.get("documents") != persisted_overview.get("documents"):
        raise AssertionError("persisted document count changed after restart")


def _run_phase(executable: Path, workspace: Path, port: int, *, ingest: bool) -> tuple[list[dict], dict]:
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
        if ingest:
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
        records = [
            _retrieval_record(base, "TXT citation evidence", "native-acceptance.txt"),
            _retrieval_record(base, "PDF citation evidence", "native-acceptance.pdf"),
        ]
        overview = _overview(base)
        if overview.get("documents") != 2:
            raise AssertionError(f"unexpected persisted document count: {overview}")
        _assert_insufficient_evidence(base)
        return records, overview
    finally:
        stop_file.write_text("stop\n", encoding="utf-8")
        _stop(process)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--sentinel", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18120)
    parser.add_argument("--verify-only", action="store_true", help="verify an existing workspace without ingesting fixtures")
    args = parser.parse_args()
    executable = args.executable
    if executable.suffix == ".app":
        executable = executable / "Contents" / "MacOS" / "PROVENYXIS"
    if not executable.is_file():
        raise SystemExit(f"packaged executable does not exist: {executable}")
    args.workspace.mkdir(parents=True, exist_ok=True)
    args.sentinel.parent.mkdir(parents=True, exist_ok=True)
    sentinel_bytes = args.sentinel.read_bytes() if args.sentinel.exists() else b"native-acceptance-sentinel\n"
    if not args.sentinel.exists():
        args.sentinel.write_bytes(sentinel_bytes)
    if args.verify_only:
        persisted_records, persisted_overview = _run_phase(executable, args.workspace, args.port, ingest=False)
        status = {"status": "passed", "mode": "verify-only", "persisted_records": persisted_records, "document_count": persisted_overview.get("documents")}
    else:
        initial_records, initial_overview = _run_phase(executable, args.workspace, args.port, ingest=True)
        persisted_records, persisted_overview = _run_phase(executable, args.workspace, args.port + 1, ingest=False)
        _assert_persisted(initial_records, initial_overview, persisted_records, persisted_overview)
        status = {"status": "passed", "mode": "initial-and-restart", "persisted_records": persisted_records, "document_count": persisted_overview.get("documents")}
    if args.sentinel.read_bytes() != sentinel_bytes:
        raise SystemExit("external sentinel changed")
    status.update({"workspace": str(args.workspace), "sentinel": str(args.sentinel)})
    print(json.dumps(status))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
