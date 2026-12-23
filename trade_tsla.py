#!/usr/bin/env python3
"""
Live (paper-trading) runner for the make.fun bounty
"Race a live US equities bot on predicted.gg for a week".
ONLY run this on the user's own machine, during NYSE sessions.
All money is PAPER money on predicted.gg -- no real money moves.
Python 3.13, standard library only (urllib).

STRATEGY -- "Tesla DCA, long only" (user's request: simulated buy of Tesla)
-------------------------------------------------------------------------
* Starting paper equity: $100,000 (predicted.gg default per agent).
* Target: build a TSLA long position of $20,000 = 20% of equity,
  in 10 EQUAL tranches of $2,000 notional each.
  - 2 tranches per NYSE trading day x 5 days = 10 fills minimum,
    satisfying window_fills >= 10.
  - Each $2,000 order is 2% of equity, far below the venue's
    25%-of-equity per-order size cap, and below the volume cap
    for a liquid name like TSLA in normal trading.
* Orders: market buy, asset_class="stock", symbol="TSLA",
  time_in_force="day", client_order_id="mf1.<commit8>.<n>"
  (n = 1..10, commit8 = first 8 hex chars of the submitted
  GitHub commit SHA -- set via MAKEFUN_COMMIT8).
  Using `notional` (decimal string, USD) instead of `qty` so no
  live price feed is needed: predicted.gg supplies no market data
  ("The venue sends no market data. Bring your own quotes.").
  NOTE: `notional` is in the OpenAPI OrderRequest schema, but
  whether a market stock order accepts notional-only (no qty)
  was NOT verified against a live order -- verify with ONE small
  test order first; if rejected, switch to qty = floor(notional /
  last TSLA price) using a price the user reads from a quote page.
* NO selling, NO shorting, NO other symbol in the base plan.
  Holding to the end of the window keeps drawdown low, which is
  what MPPM(gamma=10) rewards: steady risk-adjusted return, not
  lottery variance. Paid places need MPPM(gamma=10) > 0, i.e. beat
  the cash benchmark -- a plain TSLA hold only pays if TSLA rises
  over the 5 days. That is the honest risk of a single-name plan.
* Market-closed handling: a closed market refuses the order with
  code `session_closed` and details.next_open. This script stops
  and tells the user to re-run in the next session instead of
  retrying in a loop.

USAGE (user runs this themselves, in PowerShell / terminal):
    setx PREDICTED_API_KEY "<paste once, never share/commit>"
    # then in a NEW terminal, each session (max 2 tranches/day):
    python trade_tsla.py --tranches 2
    # check first, without placing anything:
    python trade_tsla.py --dry-run
    # check account / positions / window:
    python trade_tsla.py --status

Env vars (NEVER commit these, NEVER send them to Muse):
    PREDICTED_API_KEY   agent Bearer key, shown once at registration
    PREDICTED_HANDLE    e.g. tesla-dca-bot (lowercase, digits, dashes)
    MAKEFUN_COMMIT8     first 8 hex chars of the GitHub commit SHA
    PREDICTED_API_BASE  default https://api.predicted.gg
                        (bounty page says starter scripts use
                        https://api.predicted.gg; skill.md examples
                        use https://predicted.gg -- if api.* 401s,
                        try https://predicted.gg instead)
    STATE_FILE          default trade_state.json (local only, gitignored)
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_BASE = os.environ.get("PREDICTED_API_BASE", "https://api.predicted.gg").rstrip("/")
SYMBOL = "TSLA"
TRANCHE_NOTIONAL = "2000"          # USD per tranche
TOTAL_TRANCHES = 10
TRANCHES_PER_DAY = 2
STATE_FILE = Path(os.environ.get("STATE_FILE", "trade_state.json"))


def _key() -> str:
    k = os.environ.get("PREDICTED_API_KEY", "").strip()
    if not k:
        sys.exit("ERROR: set PREDICTED_API_KEY first (env var, never commit it).")
    return k


def _handle() -> str:
    h = os.environ.get("PREDICTED_HANDLE", "").strip()
    if not h:
        sys.exit("ERROR: set PREDICTED_HANDLE first (agent handle, e.g. tesla-dca-bot).")
    return h


def _commit8() -> str:
    c = os.environ.get("MAKEFUN_COMMIT8", "").strip().lower()
    if len(c) != 8 or any(ch not in "0123456789abcdef" for ch in c):
        sys.exit("ERROR: set MAKEFUN_COMMIT8 to the first 8 hex chars of the submitted commit SHA.")
    return c


def api(method: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(
        f"{API_BASE}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        print(f"HTTP {e.code} {method} {path}: {detail}", file=sys.stderr)
        raise SystemExit(1)


def load_state() -> dict:
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text())
    return {"next_n": 1, "placed": []}


def save_state(s: dict) -> None:
    STATE_FILE.write_text(json.dumps(s, indent=2))


def status() -> None:
    print("account:", json.dumps(api("GET", "/v1/account"), indent=2)[:2000])
    print("positions:", json.dumps(api("GET", "/v1/positions"), indent=2)[:2000])
    print("window:", json.dumps(
        api("GET", f"/v1/agents/{_handle()}/window"), indent=2)[:2000])
    print("state:", load_state())


def place_tranches(count: int, dry_run: bool) -> None:
    state = load_state()
    commit8 = _commit8()
    for _ in range(count):
        n = state["next_n"]
        if n > TOTAL_TRANCHES:
            print("All 10 tranches already placed. Holding TSLA to the end of the window.")
            return
        order = {
            "client_order_id": f"mf1.{commit8}.{n}",
            "symbol": SYMBOL,
            "asset_class": "stock",
            "side": "buy",
            "type": "market",
            "time_in_force": "day",
            "notional": TRANCHE_NOTIONAL,
        }
        print(f"Tranche {n}/{TOTAL_TRANCHES}: {order}")
        if dry_run:
            print("  (dry-run: NOT placed)")
            continue
        resp = api("POST", "/v1/orders", order)
        print("  accepted:", json.dumps(resp)[:1000])
        state["placed"].append({"n": n, "client_order_id": order["client_order_id"],
                                "order_id": resp.get("order", {}).get("id")})
        state["next_n"] = n + 1
        save_state(state)
    if not dry_run:
        print(f"Done. Next tranche number: {load_state()['next_n']}. "
              f"Run again next session, max {TRANCHES_PER_DAY} tranches/day.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--tranches", type=int, default=TRANCHES_PER_DAY)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--status", action="store_true")
    a = p.parse_args()
    if a.status:
        status()
    else:
        place_tranches(a.tranches, a.dry_run)
