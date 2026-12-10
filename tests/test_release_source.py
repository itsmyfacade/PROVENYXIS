from __future__ import annotations

import json
import subprocess
import sys
import tomllib
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "release_source.py"


def run_release(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        text=True,
        capture_output=True,
        check=False,
    )


def init_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "PROVENYXIS Test"], cwd=root, check=True)
    (root / "README.md").write_text("initial\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=root, check=True, capture_output=True)


def test_release_review_commit_and_inventory_hash_guard(tmp_path):
    init_repo(tmp_path)
    readme = tmp_path / "README.md"
    readme.write_text("reviewed\n", encoding="utf-8")
    inventory = tmp_path / "review.json"
    review = run_release(tmp_path, "--file", "README.md", "--inventory-path", str(inventory), "--allow-dirty")
    assert review.returncode == 0, review.stderr
    assert json.loads(inventory.read_text(encoding="utf-8"))["secret_scan"]["status"] == "passed"
    readme.write_text("changed after review\n", encoding="utf-8")
    changed = run_release(tmp_path, "--file", "README.md", "--verify-inventory", str(inventory), "--allow-dirty", "--commit")
    assert changed.returncode == 2
    readme.write_text("reviewed\n", encoding="utf-8")
    committed = run_release(tmp_path, "--file", "README.md", "--verify-inventory", str(inventory), "--allow-dirty", "--commit")
    assert committed.returncode == 0, committed.stderr
    assert "commit" in committed.stdout


def test_release_review_rejects_secret_and_excluded_path(tmp_path):
    init_repo(tmp_path)
    secret = tmp_path / "secret.env"
    secret.write_text("TOKEN=ghp_" + "abcdefghijklmnopqrstuvwxyz123456\n", encoding="utf-8")
    result = run_release(tmp_path, "--file", "secret.env", "--allow-dirty")
    assert result.returncode == 2
    cache = tmp_path / ".model-cache"
    cache.mkdir()
    (cache / "weights.bin").write_bytes(b"x")
    excluded = run_release(tmp_path, "--file", ".model-cache/weights.bin", "--allow-dirty")
    assert excluded.returncode == 2


def test_github_workflow_is_not_mistaken_for_git_metadata(tmp_path):
    init_repo(tmp_path)
    workflow = tmp_path / ".github" / "workflows" / "ci.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: ci\n", encoding="utf-8")
    result = run_release(tmp_path, "--file", ".github/workflows/ci.yml", "--allow-dirty")
    assert result.returncode == 0, result.stderr


def test_release_review_preserves_unrelated_staged_changes(tmp_path):
    init_repo(tmp_path)
    unrelated = tmp_path / "unrelated.txt"
    unrelated.write_text("keep staged\n", encoding="utf-8")
    subprocess.run(["git", "add", "unrelated.txt"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("reviewed\n", encoding="utf-8")
    result = run_release(tmp_path, "--file", "README.md", "--allow-dirty", "--commit")
    assert result.returncode == 2
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=tmp_path, text=True, capture_output=True, check=True).stdout.splitlines()
    assert staged == ["unrelated.txt"]


def test_pymupdf_is_development_only():
    root = Path(__file__).parents[1]
    with (root / "pyproject.toml").open("rb") as handle:
        optional = tomllib.load(handle)["project"]["optional-dependencies"]
    assert not any(item.lower().startswith("pymupdf") for item in optional["documents"])
    assert any(item.lower().startswith("pymupdf") for item in optional["dev"])


def test_publication_attribution_gate_is_explicit():
    root = Path(__file__).parents[1]
    gate = (root / "docs" / "compliance" / "AGPL_PUBLICATION_GATE.md").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    about = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "AGPL-3.0-only" in gate
    assert "TECHNICALLY PREPARED" in gate
    assert "AUTHORS.md" in readme
    assert "Project-authored material is licensed under AGPL-3.0-only" in about
    assert (root / "LICENSE").read_text(encoding="utf-8").startswith("                    GNU AFFERO GENERAL PUBLIC LICENSE")
    app = (root / "frontend" / "app.js").read_text(encoding="utf-8")
    assert "about-source" in app
    assert "github.com/itsmyfacade/PROVENYXIS/tree/${commit}" in app
