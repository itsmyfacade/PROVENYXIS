"""Consistent local model-cache resolution for API, tests and scripts."""

from __future__ import annotations

import os
from pathlib import Path

from provenyxis.dev_paths import model_cache_root as canonical_model_cache_root


def model_cache_root() -> Path:
    configured = os.getenv("PROVENYXIS_MODEL_CACHE")
    if configured:
        return canonical_model_cache_root()
    hf_home = os.getenv("HF_HOME")
    if hf_home:
        candidate = Path(hf_home).expanduser().resolve()
        if (Path(__file__).resolve().parents[2] / ".local") not in candidate.parents:
            raise RuntimeError("HF_HOME must be inside the canonical .local directory")
        return candidate
    project_cache = canonical_model_cache_root()
    if project_cache.exists():
        return project_cache
    local_app_data = os.getenv("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "PROVENYXIS" / "model-cache"
    return project_cache


def model_cache_folder() -> str:
    """Return the cache folder accepted by sentence-transformers loaders."""
    # Hugging Face stores repository snapshots below the hub cache directory.
    # Passing the parent HF_HOME makes the loader search <HF_HOME>/models--...
    # instead of the actual <HF_HOME>/hub/models--... location.
    return str(model_cache_root() / "hub")


def local_model_path(model_id: str) -> Path | None:
    """Resolve an already-cached snapshot without contacting Hugging Face."""
    direct_root = canonical_model_cache_root().parent
    direct_candidates = sorted(direct_root.glob(f"{model_id.replace('/', '-')}-*"))
    direct_candidates.insert(0, direct_root / model_id.replace("/", "-"))
    for direct in direct_candidates:
        if direct.is_dir() and (direct / "config.json").exists():
            return direct
    model_root = model_cache_root() / "hub" / f"models--{model_id.replace('/', '--')}"
    snapshots = model_root / "snapshots"
    ref = model_root / "refs" / "main"
    candidates = []
    if ref.exists():
        candidates.append(snapshots / ref.read_text(encoding="utf-8").strip())
    candidates.extend(sorted(snapshots.iterdir()) if snapshots.exists() else [])
    return next((path for path in candidates if path.is_dir() and (path / "config.json").exists()), None)


def model_environment() -> dict[str, str]:
    """Return diagnostics without requiring a model import or network access."""
    root = model_cache_root()
    hub = root / "hub"
    return {
        "cache_root": str(root),
        "hub_cache": str(hub),
        "offline": os.getenv("HF_HUB_OFFLINE", "0"),
        "cache_exists": str(root.exists()),
    }
