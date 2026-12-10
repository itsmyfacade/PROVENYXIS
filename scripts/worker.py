from __future__ import annotations

import argparse
import time

from provenyxis.store import ProvenyxisStore
from provenyxis.worker import run_ingest_once


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/runtime/provenyxis.sqlite3")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    store = ProvenyxisStore(args.db)
    while True:
        result = run_ingest_once(store)
        if result is not None:
            print(result, flush=True)
        if args.once:
            return
        time.sleep(args.interval if result is None else 0)


if __name__ == "__main__":
    main()
