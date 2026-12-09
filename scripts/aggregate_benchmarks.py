from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def main():
    runtime = ROOT / "data" / "runtime"
    files = sorted(runtime.glob("enterprise-benchmark-*.json"))
    combined = None
    for path in files:
        if path.name == "enterprise-benchmark.json":
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        combined = combined or {
            key: payload[key] for key in ("dataset", "profile", "documents", "cases")
        }
        combined.setdefault("strategies", {}).update(payload["strategies"])
    if not combined:
        raise SystemExit("no per-strategy enterprise benchmark artifacts found")
    (runtime / "enterprise-benchmark.json").write_text(
        json.dumps(combined, indent=2), encoding="utf-8"
    )
    print(json.dumps(combined, indent=2))


if __name__ == "__main__":
    main()
