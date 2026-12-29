"""Review and optionally commit an explicit PROVENYXIS source-release inventory.

This utility is intentionally conservative: it never stages the whole tree,
never uses a shell, and defaults to review-only mode.  It is suitable for a
normal host checkout; managed checkouts that cannot run ``git status`` fail
with an actionable diagnostic instead of attempting metadata repair.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {
    ".git", ".venv", ".model-cache", ".local", ".pytest_cache", ".ruff_cache",
    "__pycache__", "_disposable-aegis", "data/runtime", "node_modules",
}
SECRET_PATTERNS = (
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
    re.compile(rb"-----BEGIN (?:RSA|OPENSSH|EC|DSA) PRIVATE KEY-----"),
)


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, text=True, capture_output=True, check=False
    )
    if check and result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"git {' '.join(args)} failed ({result.returncode}): {detail}")
    return result


def validate_repo(expected_branch: str) -> dict[str, str]:
    root = Path(git("rev-parse", "--show-toplevel").stdout.strip()).resolve()
    if root != ROOT.resolve():
        raise RuntimeError(f"unexpected repository root: {root}")
    if git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        raise RuntimeError("repository is not a work tree")
    if git("rev-parse", "--is-bare-repository").stdout.strip() != "false":
        raise RuntimeError("bare repositories are not supported")
    branch = git("branch", "--show-current").stdout.strip()
    if expected_branch and branch != expected_branch:
        raise RuntimeError(f"expected branch {expected_branch!r}, found {branch!r}")
    status = git("status", "--short").stdout
    return {"root": str(root), "branch": branch, "status": status}


def normalize_files(values: list[str]) -> list[Path]:
    files: list[Path] = []
    for value in values:
        path = (ROOT / value).resolve()
        if not path.is_file() or ROOT.resolve() not in path.parents:
            raise RuntimeError(f"review inventory file is not a repository file: {value}")
        relative = path.relative_to(ROOT.resolve())
        normalized = relative.as_posix()
        if any(normalized == part or normalized.startswith(f"{part}/") for part in EXCLUDED_PARTS):
            raise RuntimeError(f"excluded path in review inventory: {relative}")
        files.append(relative)
    return sorted(set(files))


def scan(files: list[Path]) -> list[dict[str, str]]:
    findings = []
    for relative in files:
        data = (ROOT / relative).read_bytes()
        for pattern in SECRET_PATTERNS:
            if pattern.search(data):
                findings.append({"file": str(relative), "reason": "secret-pattern-match"})
                break
    return findings


def main() -> int:
    global ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root; defaults to the PROVENYXIS checkout")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--file", action="append", dest="files", required=True, help="explicit reviewed repository-relative file; repeat per file")
    parser.add_argument("--inventory-path", type=Path, help="optional JSON inventory output path")
    parser.add_argument("--verify-inventory", type=Path, help="previous JSON review inventory whose file hashes must still match")
    parser.add_argument("--allow-dirty", action="store_true", help="allow pre-existing unrelated changes after reporting them")
    parser.add_argument("--commit", action="store_true", help="stage the explicit files and create the requested commit")
    parser.add_argument("--message", default="feat: deliver reviewed PROVENYXIS source", help="commit message when --commit is supplied")
    args = parser.parse_args()
    ROOT = args.root.resolve()
    try:
        repo = validate_repo(args.branch)
        if repo["status"] and not args.allow_dirty:
            raise RuntimeError("working tree is not clean; review or preserve existing changes before release")
        files = normalize_files(args.files)
        findings = scan(files)
        if args.verify_inventory:
            prior = json.loads(args.verify_inventory.read_text(encoding="utf-8"))
            prior_hashes = {item["path"]: item["sha256"] for item in prior.get("files", [])}
            current_hashes = {str(path): hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in files}
            if any(prior_hashes.get(path) != digest for path, digest in current_hashes.items()):
                raise RuntimeError("review inventory no longer matches current file contents")
        inventory = {
            "repository_root": repo["root"], "branch": repo["branch"],
            "files": [{"path": str(p), "sha256": hashlib.sha256((ROOT / p).read_bytes()).hexdigest()} for p in files],
            "secret_scan": {"status": "failed" if findings else "passed", "findings": findings},
            "mode": "commit" if args.commit else "review",
        }
        if findings:
            raise RuntimeError("secret scan failed; inspect the explicit findings before release")
        if args.inventory_path:
            args.inventory_path.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(inventory, indent=2))
        if not args.commit:
            print("release review passed; no files staged or committed")
            return 0
        staged_before = git("diff", "--cached", "--name-only").stdout.splitlines()
        unrelated_staged = sorted(set(staged_before) - {str(path) for path in files})
        if unrelated_staged:
            raise RuntimeError(f"unrelated staged changes present; refusing to alter them: {unrelated_staged}")
        git("add", "--", *[str(p) for p in files])
        git("diff", "--cached", "--check")
        staged = git("diff", "--cached", "--name-only").stdout.splitlines()
        if staged != [str(p) for p in files]:
            raise RuntimeError(f"staged inventory mismatch: {staged}")
        git("commit", "-m", args.message)
        print(json.dumps({"commit": git("rev-parse", "HEAD").stdout.strip(), "status": git("status", "--short").stdout}, indent=2))
        return 0
    except (OSError, RuntimeError) as exc:
        print(f"release review failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
