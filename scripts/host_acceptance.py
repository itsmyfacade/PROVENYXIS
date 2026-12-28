"""Bounded host acceptance with explicit subprocess argument boundaries.

SPDX-License-Identifier: AGPL-3.0-only
Copyright © 2026 Oneidy Constanza-Garcia
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

from provenyxis.dev_paths import local_path
from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).resolve().parents[1]
AEGIS_ROOT = Path(os.getenv("AEGIS_ROOT", r"D:\Desktop\Artificial Intelligence\Projects\RAG AI Evidence-Grounded Intelligence System\AEGIS"))


def snapshot_database(source: Path, target: Path) -> None:
    source_db = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    target_db = sqlite3.connect(target)
    try:
        source_db.backup(target_db)
        if target_db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("database integrity check failed")
        target_db.commit()
    finally:
        target_db.close()
        source_db.close()


def seed_legal_acceptance_fixture(database: Path) -> str:
    """Ensure the disposable host snapshot has two versions for browser Legal acceptance."""
    store = ProvenyxisStore(database)
    legal_documents = [document for document in store.list_documents() if document["department"] == "legal"]
    if not legal_documents:
        raise RuntimeError("host acceptance fixture requires an existing legal document")
    document_id = legal_documents[0]["document_id"]
    ingest_bytes(
        store,
        "legal_contract.md",
        b"# Vendor Agreement\nRenewal date: 2031-06-30. Notice period: 90 days. Audit clause added.\n",
        "legal",
        "northstar",
        "host-acceptance",
        "public",
        document_id,
    )
    if len(store.list_versions(document_id)) < 2:
        raise RuntimeError("host acceptance Legal fixture did not persist two versions")
    return document_id


def run_stage(name: str, args: list[str], env: dict[str, str], cwd: Path, output_dir: Path, timeout: int) -> dict:
    started = time.perf_counter()
    completed = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
    stdout = output_dir / f"{name}.stdout.log"
    stderr = output_dir / f"{name}.stderr.log"
    stdout.write_text(completed.stdout, encoding="utf-8")
    stderr.write_text(completed.stderr, encoding="utf-8")
    result = {"name": name, "exit_code": completed.returncode, "seconds": round(time.perf_counter() - started, 3), "stdout": str(stdout), "stderr": str(stderr)}
    with (output_dir / "acceptance-results.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(result) + "\n")
    if completed.returncode != 0:
        raise RuntimeError(f"{name} failed with exit code {completed.returncode}; see {stderr}")
    return result


def read_json_stage(result: dict) -> dict:
    return json.loads(Path(result["stdout"]).read_text(encoding="utf-8"))


def write_sanitized_acceptance_artifact(answerable: dict, insufficient: dict) -> Path:
    target = local_path("acceptance", "connected-integration.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    answer = answerable.get("result", answerable)
    rejected = insufficient.get("result", insufficient)
    payload = {
        "status": "passed",
        "answerable": {
            "status": answer.get("status"),
            "trace": answer.get("trace", []),
            "answer": answer.get("answer", ""),
            "citations": answer.get("citations", []),
            "evidence_pairs": answer.get("evidence_pairs", []),
            "module_identity": answer.get("module_identity", {}),
        },
        "counterfactual": {
            "status": rejected.get("status"),
            "trace": rejected.get("trace", []),
            "evidence_gaps": rejected.get("evidence_gaps", []),
        },
    }
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return target


def main() -> int:
    port = int(os.getenv("PROVENYXIS_ACCEPTANCE_PORT", "8100"))
    scenario_id = os.getenv("PROVENYXIS_ACCEPTANCE_SCENARIO", "SCN-001")
    acceptance_root = local_path("acceptance")
    acceptance_root.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="host-acceptance-", dir=acceptance_root))
    database = run_dir / "provenyxis.sqlite3"
    snapshot_database(ROOT / "data" / "runtime" / "provenyxis.sqlite3", database)
    seed_legal_acceptance_fixture(database)
    python = Path(sys.executable)
    aegis_python = AEGIS_ROOT / ".venv" / "Scripts" / "python.exe"
    if not aegis_python.exists():
        aegis_python = python
    env = os.environ.copy()
    env.update({"PROVENYXIS_DB_PATH": str(database), "PROVENYXIS_WORKSPACE_REGISTRY": str(run_dir / "workspaces.json"), "PROVENYXIS_URL": f"http://127.0.0.1:{port}", "HF_HOME": str(local_path("models", "hf-cache")), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "AEGIS_PYTHON": str(aegis_python), "AEGIS_DATABASE_PATH": str(AEGIS_ROOT / "data" / "aegis.db")})
    server = None
    stdout_handle = stderr_handle = None
    try:
        run_stage("regression", [str(python), "-m", "pytest", "-q", "--ignore=tests/test_route_home_diagnostics.py", "--ignore=tests/route-home-diagnostic-ui-browser-test.mjs", "-o", f"cache_dir={run_dir / 'pytest-cache'}"], env, ROOT, run_dir, 120)
        run_stage("release-tests", [str(python), "-m", "pytest", "-q", "tests/test_release_source.py", "-o", f"cache_dir={run_dir / 'release-pytest-cache'}"], env, ROOT, run_dir, 60)
        run_stage("models", [str(python), "scripts/model_acceptance.py"], env, ROOT, run_dir, 120)
        stdout_handle = (run_dir / "provenyxis.stdout.log").open("w", encoding="utf-8")
        stderr_handle = (run_dir / "provenyxis.stderr.log").open("w", encoding="utf-8")
        server = subprocess.Popen([str(python), "-m", "uvicorn", "src.provenyxis.api:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=stdout_handle, stderr=stderr_handle)
        ready = False
        for _ in range(40):
            if server.poll() is not None:
                raise RuntimeError(f"PROVENYXIS exited during startup with code {server.returncode}")
            try:
                ready = httpx.get(f"{env['PROVENYXIS_URL']}/health", timeout=2).json().get("status") == "ok"
            except (httpx.HTTPError, ValueError):
                time.sleep(0.5)
            if ready:
                break
        if not ready:
            raise RuntimeError("PROVENYXIS readiness timeout")
        browser_env = env.copy()
        browser_env.update({"PROVENYXIS_BROWSER_URL": env["PROVENYXIS_URL"], "PROVENYXIS_BROWSER_ARTIFACTS": str(local_path("acceptance", "browser-acceptance"))})
        run_stage("browser", [str(python), "scripts/browser_acceptance.py"], browser_env, ROOT, run_dir, 180)
        fixture_filename = "provenyxis-only-incident-unique.txt"
        fixture = b"PROVENYXIS-ONLY FACT: the Northstar ledger export failed because the cobalt reconciliation token expired at 14:37 UTC. This synthetic document is the only source for the connected acceptance fact."
        response = httpx.post(f"{env['PROVENYXIS_URL']}/v1/documents", content=fixture, headers={"x-filename": fixture_filename, "x-department": "finance", "x-project": "northstar", "x-document-type": "incident"}, timeout=10)
        response.raise_for_status()
        provenyxis_result = run_stage("provenyxis", [str(python), "scripts/run_investigation.py", "--mode", "provenyxis", "--question", "What evidence explains the budget variance?"], env, ROOT, run_dir, 30)
        if read_json_stage(provenyxis_result).get("result_count", 0) < 1:
            raise RuntimeError("standalone PROVENYXIS returned no evidence")
        answerable_question = os.getenv("PROVENYXIS_ACCEPTANCE_QUESTION", "Why did the Northstar ledger export fail?")
        answerable_args = [str(python), "scripts/run_investigation.py", "--mode", "connected", "--url", env["PROVENYXIS_URL"], "--question", answerable_question]
        if scenario_id:
            answerable_args.extend(["--scenario-id", scenario_id])
        answerable = run_stage("aegis-connected-answerable", answerable_args, env, ROOT, run_dir, 60)
        answerable_payload = read_json_stage(answerable)["result"]
        identity = answerable_payload.get("module_identity", {})
        expected_source = fixture_filename
        expected_pair = next((item for item in answerable_payload.get("evidence_pairs", []) if item.get("source_id") == expected_source), None)
        if (answerable_payload.get("status") != "completed" or len(answerable_payload.get("trace", [])) != 5
                or not answerable_payload.get("citations")
                or not any(item.startswith("PROVENYXIS-") for item in answerable_payload.get("evidence_ids", []))
                or expected_source not in answerable_payload.get("evidence_sources", [])
                or not expected_pair or expected_pair.get("evidence_id") not in answerable_payload.get("citations", [])
                or "cobalt reconciliation token expired at 14:37 UTC" not in answerable_payload.get("answer", "")
                or str(identity.get("agents", "")).replace("\\", "/").find("_disposable-aegis/src/agents.py") < 0):
            raise RuntimeError(f"connected answerable acceptance failed semantic assertions: {answerable_payload}")
        insufficient = run_stage("aegis-connected-insufficient", [str(python), "scripts/run_investigation.py", "--mode", "connected", "--url", env["PROVENYXIS_URL"], "--question", "What evidence supports an unknown unsupported event?"], env, ROOT, run_dir, 60)
        if read_json_stage(insufficient)["result"].get("status") != "insufficient_evidence":
            raise RuntimeError("connected insufficient-evidence case did not abstain")
        artifact = write_sanitized_acceptance_artifact(read_json_stage(answerable), read_json_stage(insufficient))
        print(json.dumps({"status": "passed", "run_dir": str(run_dir), "artifact": str(artifact), "answerable": answerable, "insufficient": insufficient}, indent=2))
        return 0
    finally:
        if server is not None and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
        for handle in (stdout_handle, stderr_handle):
            if handle is not None:
                handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
