"""Minimal external-client example for upload, job inspection and retrieval."""

from __future__ import annotations

import argparse
import time

import httpx

from provenyxis.client import ProvenyxisClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8100")
    args = parser.parse_args()
    payload = b"Project budget is 100000 and actual spend is 112000."
    response = httpx.post(
        f"{args.base_url.rstrip('/')}/v1/documents",
        content=payload,
        headers={"x-filename": "developer-example.txt"},
        timeout=10,
    )
    response.raise_for_status()
    job = response.json()
    for _ in range(20):
        status = httpx.get(f"{args.base_url.rstrip('/')}/v1/jobs/{job['job_id']}", timeout=5).json()
        if status["status"] in {"completed", "ready", "failed"}:
            break
        time.sleep(0.1)
    results = ProvenyxisClient(args.base_url).retrieve("budget actual spend", top_k=3)
    print({"job": status, "retrieved": len(results["results"])})


if __name__ == "__main__":
    main()
