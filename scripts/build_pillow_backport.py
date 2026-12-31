"""Build and verify the narrow Pillow CVE backport from authoritative inputs.

Generated wheels remain under .local and are never used as a silent fallback.
Missing prerequisites or provenance mismatches fail the process.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

BASE_VERSION = "13.0.0"
PATCH_COMMIT = "f1d7ae17507a9131ee5f7599dd045a6ef4d40e08"
SOURCE_URL = "https://files.pythonhosted.org/packages/ce/a4/9cc30690a394a8305e8be4c9036aa16d0dfddadd09079860b582f562496d/pillow-13.0.0.tar.gz"
SOURCE_SHA256 = "cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510"
PATCH_SHA256 = "e5c96e39e8d17949ac16fc8a5be7d23e097718e43a64d23cb7efb9382cde9778"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(command: list[str], *, cwd: Path | None = None, environment: dict[str, str] | None = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True, env=environment)


def download_source(destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and sha256(destination) == SOURCE_SHA256:
        return
    with urlopen(SOURCE_URL, timeout=60) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)


def install_and_verify(wheel: Path, python: str) -> None:
    run([python, "-m", "pip", "install", "--force-reinstall", "--no-deps", str(wheel)])
    code = (
        "from pathlib import Path; import hashlib, importlib.metadata, PIL, PIL.Image; "
        "native=Path(PIL.Image.core.__file__); h=hashlib.sha256(native.read_bytes()).hexdigest(); "
        "assert importlib.metadata.version('Pillow') == '13.0.0'; "
        "print(f'Pillow={PIL.__file__} native={native} sha256={h}')"
    )
    run([python, "-c", code])


def ensure_build_requirements(python: str) -> None:
    run(
        [
            python,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "pybind11==3.1.0",
            "setuptools==84.2.1",
            "wheel==0.46.2",
        ]
    )


def build_environment(root: Path) -> dict[str, str] | None:
    environment = dict(os.environ)
    dependency_bundle = root / ".local" / "security" / "pb"
    if sys.platform == "win32" and dependency_bundle.is_dir():
        include = dependency_bundle / "inc"
        libraries = dependency_bundle / "lib"
        environment["INCLUDE"] = str(include) + os.pathsep + environment.get("INCLUDE", "")
        environment["LIB"] = str(libraries) + os.pathsep + environment.get("LIB", "")
        for variable in (
            "JPEG_ROOT",
            "JPEG2K_ROOT",
            "TIFF_ROOT",
            "ZLIB_ROOT",
            "FREETYPE_ROOT",
            "HARFBUZZ_ROOT",
            "WEBP_ROOT",
            "LCMS_ROOT",
        ):
            environment[variable] = str(dependency_bundle)
    return environment


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    local = root / ".local" / "security" / "pillow-backport"
    archive = local / "pillow-13.0.0.tar.gz"
    patch = root / "security" / "pillow-f1d7-backport.patch"
    output = (args.output or (local / "wheel")).resolve()
    output.mkdir(parents=True, exist_ok=True)

    if sha256(patch) != PATCH_SHA256:
        raise SystemExit("Pillow backport patch hash mismatch")
    download_source(archive)
    if sha256(archive) != SOURCE_SHA256:
        raise SystemExit("Pillow source archive hash mismatch")
    ensure_build_requirements(args.python)
    with tempfile.TemporaryDirectory(prefix="provenyxis-pillow-") as temporary:
        workspace = Path(temporary)
        with tarfile.open(archive, "r:gz") as source_archive:
            source_archive.extractall(workspace, filter="data")
        source = next(
            path
            for path in workspace.iterdir()
            if path.is_dir() and path.name.lower().startswith("pillow-")
        )
        run(["git", "apply", "--check", str(patch)], cwd=source)
        run(["git", "apply", str(patch)], cwd=source)
        run(
            [args.python, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation", str(source), "-w", str(output)],
            environment=build_environment(root),
        )
    wheels = sorted(
        (
            path
            for path in output.iterdir()
            if path.is_file()
            and path.suffix.lower() == ".whl"
            and path.name.lower().startswith("pillow-13.0.0-")
        ),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if not wheels:
        raise SystemExit("Pillow backport wheel was not produced")
    wheel = wheels[0]
    print(f"backport={PATCH_COMMIT} source_sha256={SOURCE_SHA256} patch_sha256={PATCH_SHA256}")
    print(f"wheel={wheel} wheel_sha256={sha256(wheel)}")
    if args.install:
        install_and_verify(wheel, args.python)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
