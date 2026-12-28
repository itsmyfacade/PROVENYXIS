"""Native desktop shell for the local PROVENYXIS workbench."""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import TclError, ttk
except ImportError:  # pragma: no cover - platform packaging fallback
    tk = None
    TclError = RuntimeError
    ttk = None


class _StartupSplash:
    """Best-effort native startup feedback before the webview is ready."""

    def __init__(self) -> None:
        self._root = None
        self._progress = None
        self.closed = False
        if tk is None or ttk is None:
            return
        try:
            root = tk.Tk()
            root.title("PROVENYXIS")
            root.configure(background="#10251b")
            root.resizable(False, False)
            root.protocol("WM_DELETE_WINDOW", self._cancel)
            width, height = 460, 220
            root.update_idletasks()
            x = max((root.winfo_screenwidth() - width) // 2, 0)
            y = max((root.winfo_screenheight() - height) // 2, 0)
            root.geometry(f"{width}x{height}+{x}+{y}")
            frame = tk.Frame(root, background="#10251b", padx=34, pady=30)
            frame.pack(fill="both", expand=True)
            tk.Label(
                frame,
                text="PROVENYXIS",
                background="#10251b",
                foreground="#f4f1e8",
                font=("Segoe UI", 22, "bold"),
            ).pack(anchor="w")
            tk.Label(
                frame,
                text="Evidence, in context.",
                background="#10251b",
                foreground="#a8cbb1",
                font=("Segoe UI", 10),
            ).pack(anchor="w", pady=(4, 18))
            self._status = tk.Label(
                frame,
                text="Preparing your workbench",
                background="#10251b",
                foreground="#d5e4d8",
                font=("Segoe UI", 9),
            )
            self._status.pack(anchor="w", pady=(0, 10))
            self._progress = ttk.Progressbar(frame, mode="indeterminate", length=392)
            self._progress.pack(anchor="w")
            self._progress.start(12)
            root.update_idletasks()
            self._root = root
        except (OSError, TclError):
            self.close()

    def _cancel(self) -> None:
        self.closed = True
        self.close()

    def update(self, message: str) -> None:
        if self._root is None:
            return
        self._status.configure(text=message)
        self._root.update_idletasks()
        self._root.update()

    def close(self) -> None:
        if self._progress is not None:
            try:
                self._progress.stop()
            except TclError:
                pass
        if self._root is not None:
            try:
                self._root.destroy()
            except TclError:
                pass
        self._root = None
        self._progress = None


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _resource_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parents[1]))


def _workspace() -> Path:
    path = Path(os.getenv("PROVENYXIS_WORKSPACE", Path.home() / ".provenyxis" / "workspace"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _canonical_local_root(root: Path) -> Path | None:
    configured = os.getenv("PROVENYXIS_LOCAL_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    candidates = [root, Path(sys.executable).resolve(), Path(__file__).resolve()]
    for candidate in candidates:
        for parent in (candidate, *candidate.parents):
            if parent.name == ".local" and (parent / "models").is_dir():
                return parent
    return None


def _configure_local_models(root: Path) -> None:
    local_root = _canonical_local_root(root)
    if not local_root:
        return
    os.environ.setdefault("PROVENYX_LOCAL_ROOT", str(local_root))
    os.environ.setdefault("PROVENYX_MODEL_CACHE", str(local_root / "models" / "hf-cache"))
    os.environ.setdefault("HF_HOME", str(local_root / "models" / "hf-cache"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def _seed_sample_workspace(store) -> None:
    from provenyxis.ingest import ingest_bytes

    if store.list_documents():
        return
    fixtures = (
        ("sample_budget.txt", b"Project Northstar budget is 120000 USD. Actual spend is 105000 USD. Forecast is 118000 USD.", "finance"),
        ("sample_agreement.md", b"# Vendor Agreement\nRenewal date: 2030-06-30. Notice period: 60 days before renewal.\n", "legal"),
    )
    for filename, payload, department in fixtures:
        ingest_bytes(store, filename, payload, department, "northstar", "synthetic-demo", "public")


def main() -> None:
    diagnostic_root = Path(os.getenv("TEMP", ".")) / "provenyxis-diagnostics"
    diagnostic_root.mkdir(parents=True, exist_ok=True)
    (diagnostic_root / "startup-marker.log").write_text(
        f"main-entered smoke={os.getenv('PROVENYXIS_SMOKE_ONLY', '')!r} port={os.getenv('PROVENYXIS_SMOKE_PORT', '')!r}\n",
        encoding="utf-8",
    )
    root = _resource_root()
    _configure_local_models(root)
    workspace: Path | None = None
    server = None
    thread = None
    thread_errors: list[BaseException] = []
    splash = None if os.getenv("PROVENYXIS_SMOKE_ONLY", "0") == "1" else _StartupSplash()
    try:
        if splash is not None:
            splash.update("Preparing workspace storage")
        workspace = _workspace()
        os.environ.setdefault("PROVENYXIS_DB_PATH", str(workspace / "provenyxis.sqlite3"))
        os.environ.setdefault("PROVENYXIS_WORKSPACE_REGISTRY", str(workspace / "workspaces.json"))
        os.environ.setdefault("PROVENYXIS_FRONTEND_DIR", str(root / "frontend"))
        from uvicorn import Config, Server

        from provenyxis.store import ProvenyxisStore

        if splash is not None:
            splash.update("Opening local evidence store")
        store = ProvenyxisStore(os.environ["PROVENYXIS_DB_PATH"])
        if os.getenv("PROVENYXIS_SAMPLE_WORKSPACE", "0") == "1":
            if splash is not None:
                splash.update("Preparing example sources")
            _seed_sample_workspace(store)
        port = int(os.getenv("PROVENYXIS_SMOKE_PORT", "0")) or _free_port()
        # Import after environment setup so the packaged process uses its
        # workspace database and bundled frontend. Passing the app object avoids
        # the invalid app_dir keyword that caused the Windows preview crash.
        from provenyxis.api import app

        # Frozen applications do not ship uvicorn's external logging
        # configuration module. Disable that lookup and keep the embedded
        # server quiet unless startup diagnostics are explicitly requested.
        config = Config(app, host="127.0.0.1", port=port, log_config=None, log_level="warning")
        server = Server(config)

        if splash is not None:
            splash.update("Starting the local workbench service")

        def run_server() -> None:
            try:
                server.run()
            except Exception as exc:  # noqa: BLE001 - preserve packaged startup diagnostics
                thread_errors.append(exc)

        thread = threading.Thread(target=run_server, daemon=True)
        thread.start()
        deadline = time.time() + 15
        while not server.started and time.time() < deadline:
            if splash is not None:
                splash.update("Waiting for the local workbench service")
                if splash.closed:
                    raise RuntimeError("startup cancelled by user")
            if thread_errors:
                raise RuntimeError(f"PROVENYXIS local backend failed: {thread_errors[0]}") from thread_errors[0]
            if not thread.is_alive():
                raise RuntimeError("PROVENYXIS local backend stopped before becoming ready")
            time.sleep(0.05)
        if not server.started:
            if thread_errors:
                raise RuntimeError(f"PROVENYXIS local backend failed: {thread_errors[0]}") from thread_errors[0]
            raise RuntimeError("PROVENYXIS local backend did not become ready")
        if os.getenv("PROVENYXIS_SMOKE_ONLY", "0") == "1":
            from urllib.request import urlopen

            with urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as response:
                if response.status != 200:
                    raise RuntimeError(f"health check returned HTTP {response.status}")
            hold_seconds = float(os.getenv("PROVENYXIS_SMOKE_HOLD_SECONDS", "0"))
            if hold_seconds > 0:
                stop_file = os.getenv("PROVENYXIS_SMOKE_STOP_FILE")
                deadline = time.monotonic() + hold_seconds
                while time.monotonic() < deadline:
                    if stop_file and Path(stop_file).exists():
                        break
                    time.sleep(0.1)
            return
        if splash is not None:
            splash.update("Opening the evidence workbench")
            splash.close()
            splash = None
        import webview

        webview.create_window("PROVENYXIS", f"http://127.0.0.1:{port}/ui", width=1440, height=960, min_size=(1024, 700))
        webview.start()
    except BaseException as exc:
        diagnostics_dir = workspace or diagnostic_root
        diagnostics_dir.mkdir(parents=True, exist_ok=True)
        (diagnostics_dir / "startup-error.log").write_text(
            f"{type(exc).__name__}: {exc}\n", encoding="utf-8"
        )
        raise
    finally:
        if splash is not None:
            splash.close()
        if server is not None:
            server.should_exit = True
        if thread is not None:
            thread.join(timeout=5)


if __name__ == "__main__":
    main()
