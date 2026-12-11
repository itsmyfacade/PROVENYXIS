from __future__ import annotations

import os
import socket
import subprocess
import sys
from pathlib import Path


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_desktop_launcher_smoke_uses_app_object_and_shuts_down(tmp_path: Path):
    root = Path(__file__).parents[1]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "src")
    env["PROVENYXIS_SMOKE_ONLY"] = "1"
    env["PROVENYXIS_SMOKE_PORT"] = str(_free_port())
    env["PROVENYXIS_WORKSPACE"] = str(tmp_path / "workspace")
    completed = subprocess.run(
        [sys.executable, str(root / "desktop" / "launcher.py")],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout


def test_desktop_launcher_smoke_stop_file_requests_graceful_shutdown(tmp_path: Path):
    root = Path(__file__).parents[1]
    stop_file = tmp_path / "stop"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "src")
    env["PROVENYXIS_SMOKE_ONLY"] = "1"
    env["PROVENYXIS_SMOKE_PORT"] = str(_free_port())
    env["PROVENYXIS_SMOKE_HOLD_SECONDS"] = "30"
    env["PROVENYXIS_SMOKE_STOP_FILE"] = str(stop_file)
    env["PROVENYXIS_WORKSPACE"] = str(tmp_path / "workspace")
    process = subprocess.Popen([sys.executable, str(root / "desktop" / "launcher.py")], cwd=root, env=env)
    try:
        stop_file.write_text("stop\n", encoding="utf-8")
        assert process.wait(timeout=30) == 0
    finally:
        if process.poll() is None:
            process.kill()
