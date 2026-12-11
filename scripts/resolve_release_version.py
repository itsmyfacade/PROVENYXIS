"""Resolve one validated preview version for diagnostic or tagged workflows."""

from __future__ import annotations

import argparse
import re

VERSION_RE = re.compile(r"^0\.1\.0-preview\.\d+$")


def resolve(ref_type: str, ref_name: str, diagnostic_version: str | None) -> str:
    if ref_type == "tag":
        if not ref_name.startswith("v"):
            raise ValueError("release tags must start with v")
        version = ref_name[1:]
    else:
        version = diagnostic_version or ""
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"unsupported PROVENYXIS preview version: {version!r}")
    return version


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-type", required=True)
    parser.add_argument("--ref-name", required=True)
    parser.add_argument("--diagnostic-version")
    args = parser.parse_args()
    print(resolve(args.ref_type, args.ref_name, args.diagnostic_version))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
