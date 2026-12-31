from __future__ import annotations

import tomllib
from pathlib import Path

PILLOW_CORRECTIVE_COMMIT = "f1d7ae17507a9131ee5f7599dd045a6ef4d40e08"


def test_documents_extra_pins_authoritative_pillow_correction() -> None:
    project_file = Path(__file__).parents[1] / "pyproject.toml"
    project = tomllib.loads(project_file.read_text(encoding="utf-8"))
    documents = project["project"]["optional-dependencies"]["documents"]

    assert not any(dependency.lower().startswith("pillow") for dependency in documents)
    bootstrap = project_file.parent / "scripts" / "build_pillow_backport.py"
    source = bootstrap.read_text(encoding="utf-8")
    assert f'PATCH_COMMIT = "{PILLOW_CORRECTIVE_COMMIT}"' in source
    assert 'SOURCE_SHA256 = "cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510"' in source
    assert 'PATCH_SHA256 = "e5c96e39e8d17949ac16fc8a5be7d23e097718e43a64d23cb7efb9382cde9778"' in source
