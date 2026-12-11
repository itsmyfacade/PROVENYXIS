from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_distribution_inventory_hashes_files_and_classifies_native_content(tmp_path: Path):
    artifact = tmp_path / "PROVENYXIS"
    artifact.mkdir()
    (artifact / "PROVENYXIS.exe").write_bytes(b"native")
    (artifact / "README.txt").write_text("notice", encoding="utf-8")
    output = tmp_path / "inventory.json"
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/generate_distribution_inventory.py",
            "--artifact",
            str(artifact),
            "--output",
            str(output),
            "--version",
            "0.1.0-preview.0",
            "--platform",
            "windows",
            "--architecture",
            "x64",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert '"native_files": 1' in completed.stdout
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["native_file_count"] == 1
    assert {item["path"] for item in payload["files"]} == {"PROVENYXIS.exe", "README.txt"}
    assert len(payload["internal_inventory_sha256"]) == 64
    assert payload["artifact"]["internal_inventory_sha256"] == payload["internal_inventory_sha256"]


def test_distribution_inventory_records_symlinks_without_following_them(tmp_path: Path):
    artifact = tmp_path / "PROVENYXIS.app"
    artifact.mkdir()
    target = artifact / "real-library.dylib"
    target.write_bytes(b"native")
    link = artifact / "Current"
    try:
        link.symlink_to(target.name)
    except (OSError, NotImplementedError):
        import pytest

        pytest.skip("symlink creation is unavailable on this host")

    output = tmp_path / "inventory.json"
    subprocess.run(
        [
            sys.executable,
            "scripts/generate_distribution_inventory.py",
            "--artifact",
            str(artifact),
            "--output",
            str(output),
            "--version",
            "0.1.0-preview.0",
            "--platform",
            "macos",
            "--architecture",
            "arm64",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert [item["path"] for item in payload["files"]] == ["real-library.dylib"]
    assert payload["symlinks"] == [{"kind": "symlink", "path": "Current", "target": "real-library.dylib"}]
    assert payload["symlink_count"] == 1
