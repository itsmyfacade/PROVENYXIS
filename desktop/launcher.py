"""Native desktop shell for the local ATLAS workbench."""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
from pathlib import Path

import webview
from uvicorn import Config, Server

from atlas.ingest import ingest_bytes
from atlas.store import AtlasStore


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _resource_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parents[1]))


def _workspace() -> Path:
    path = Path(os.getenv("ATLAS_WORKSPACE", Path.home() / ".atlas" / "workspace"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _seed(store: AtlasStore) -> None:
    if store.list_documents():
        return
    fixtures = (
        ("desktop_budget.txt", b"Project Northstar budget is 120000 USD. Actual spend is 105000 USD. Forecast is 118000 USD.", "finance"),
        ("desktop_agreement.md", b"# Vendor Agreement\nRenewal date: 2030-06-30. Notice period: 60 days before renewal.\n", "legal"),
    )
    for filename, payload, department in fixtures:
        ingest_bytes(store, filename, payload, department, "northstar", "synthetic-demo", "public")


def main() -> None:
    root = _resource_root()
    workspace = _workspace()
    os.environ.setdefault("ATLAS_DB_PATH", str(workspace / "atlas.sqlite3"))
    os.environ.setdefault("ATLAS_FRONTEND_DIR", str(root / "frontend"))
    store = AtlasStore(os.environ["ATLAS_DB_PATH"])
    _seed(store)
    port = _free_port()
    config = Config("atlas.api:app", host="127.0.0.1", port=port, app_dir=str(root / "src"), log_level="warning")
    server = Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 15
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    if not server.started:
        raise RuntimeError("ATLAS local backend did not become ready")
    try:
        webview.create_window("ATLAS", f"http://127.0.0.1:{port}/ui", width=1440, height=960, min_size=(1024, 700))
        webview.start()
    finally:
        server.should_exit = True
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
