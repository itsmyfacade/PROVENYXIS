"""Run standalone PROVENYXIS, standalone AEGIS, or connected investigations."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DISPOSABLE_AEGIS = ROOT / "_disposable-aegis"
AEGIS_DEFAULT = Path(
    r"D:\Desktop\Artificial Intelligence\Projects\RAG AI Evidence-Grounded Intelligence System\AEGIS"
)


def provenyxis_demo(base_url: str, question: str) -> dict:
    response = httpx.post(
        f"{base_url.rstrip('/')}/v1/retrieve",
        json={"query": question, "mode": "hybrid", "top_k": 4},
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()
    return {
        "mode": "provenyxis",
        "query": question,
        "result_count": len(payload.get("results", [])),
        "results": [
            {
                "chunk_id": item.get("chunk_id"),
                "filename": item.get("source", {}).get("filename"),
                "document_id": item.get("document_id"),
                "version_id": item.get("version_id"),
            }
            for item in payload.get("results", [])
        ],
    }


def aegis_demo(base_url: str | None, question: str, scenario_id: str, aegis_root: Path) -> dict:
    python = Path(os.getenv("AEGIS_PYTHON", "")) if os.getenv("AEGIS_PYTHON") else aegis_root / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        python = Path(sys.executable)
    code = (
        "import json; import src.agents as agents_module; import src.evidence as evidence_module; import src.providers as providers_module; from src.agents import run_investigation; "
        "r=run_investigation(__import__('os').environ['DEMO_QUESTION'], "
        "__import__('os').environ.get('DEMO_SCENARIO')); "
        "print(json.dumps({'status': r['report'].status, 'answer': r.get('answer', ''), 'citations': r.get('citations', []), "
        "'trace': [x.step for x in r['trace']], 'evidence': len(r['report'].evidence), "
        "'evidence_ids': [item.evidence_id for item in r['report'].evidence], "
        "'evidence_sources': [item.source_id for item in r['report'].evidence], "
        "'evidence_pairs': [{'evidence_id': item.evidence_id, 'source_id': item.source_id} for item in r['report'].evidence], "
        "'evidence_gaps': r['report'].evidence_gaps, "
        "'module_identity': {'agents': agents_module.__file__, 'evidence': evidence_module.__file__, 'providers': providers_module.__file__}}))"
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(DISPOSABLE_AEGIS)
    env["DEMO_QUESTION"] = question
    env["DEMO_SCENARIO"] = scenario_id or ""
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if base_url:
        env["AEGIS_PROVENYXIS_URL"] = base_url
    completed = subprocess.run(
        # The disposable checkout must be the subprocess working directory.  Using
        # the protected AEGIS checkout here puts its ``src`` package at sys.path[0]
        # and silently defeats the PYTHONPATH-based integration selection.
        [str(python), "-c", code], cwd=DISPOSABLE_AEGIS, env=env, text=True, capture_output=True, check=True
    )
    return {"mode": "aegis-connected" if base_url else "aegis-standalone", "result": json.loads(completed.stdout.splitlines()[-1])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("provenyxis", "aegis", "connected"), default="provenyxis", help="execution boundary: PROVENYXIS retrieval, standalone AEGIS, or connected AEGIS-PROVENYXIS")
    parser.add_argument("--url", default=os.getenv("PROVENYXIS_URL", "http://127.0.0.1:8100"))
    parser.add_argument("--question", default="What evidence explains the budget variance?")
    parser.add_argument("--scenario-id", default=None)
    parser.add_argument("--aegis-root", type=Path, default=AEGIS_DEFAULT)
    args = parser.parse_args()
    if args.mode == "provenyxis":
        result = provenyxis_demo(args.url, args.question)
    elif args.mode == "aegis":
        result = aegis_demo(None, args.question, args.scenario_id, args.aegis_root)
    else:
        result = aegis_demo(args.url, args.question, args.scenario_id, args.aegis_root)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
