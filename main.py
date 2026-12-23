#!/usr/bin/env python3
"""
Sandbox entrypoint for the make.fun bounty
"Race a live US equities bot on predicted.gg for a week".

WHAT THIS FILE DOES (and only this):
    Copy /bot/PREDICTED.json  ->  /output/PREDICTED.json
    (when run locally: copy ./PREDICTED.json -> ./output/PREDICTED.json)

WHY SO SIMPLE:
    The make.fun grader sandbox runs with env_secrets=false and NO network,
    1 CPU, 1024 MB, 60 s, and must produce byte-identical output on two runs.
    So this entrypoint does NO trading, NO network calls, NO clock reads,
    NO randomness. All live trading lives in trade_tsla.py, which the user
    runs on their own machine, outside the sandbox.

Python 3.13, standard library only.
"""
import json
import shutil
import sys
from pathlib import Path

SRC_CANDIDATES = [Path("/bot/PREDICTED.json"), Path(__file__).resolve().parent / "PREDICTED.json"]
DST_CANDIDATES = [Path("/output/PREDICTED.json"), Path(__file__).resolve().parent / "output" / "PREDICTED.json"]


def main() -> int:
    src = next((p for p in SRC_CANDIDATES if p.is_file()), None)
    if src is None:
        print("ERROR: PREDICTED.json not found in /bot or repo root", file=sys.stderr)
        return 1
    # Validate: must be <= 16384 bytes, valid UTF-8 JSON (bounty rule).
    raw = src.read_bytes()
    if len(raw) > 16384:
        print(f"ERROR: PREDICTED.json is {len(raw)} bytes, limit is 16384", file=sys.stderr)
        return 1
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or "handle" not in data or "order" not in data or "receipt" not in data:
        print("ERROR: PREDICTED.json must contain handle, order and receipt", file=sys.stderr)
        return 1
    dst = DST_CANDIDATES[0] if Path("/output").is_dir() else DST_CANDIDATES[1]
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    print(f"OK: copied {src} -> {dst} ({len(raw)} bytes, handle={data.get('handle')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
