#!/usr/bin/env python3
"""
Live runner: 2x-long Tesla + 2x-long Nvidia, sell all at +20%.
Paper trading only on predicted.gg. Python 3.13, stdlib only.

Instruments (both asset_class="stock", tradable, verified 2026-12-23):
  TSLL = Direxion Daily TSLA Bull 2X ETF  (2x long Tesla)
  NVDL = GraniteShares 2x Long NVDA Daily ETF (2x long Nvidia)

Plan:
  - 10 fills total, $2,000 notional each, $20,000 cash total:
    $10,000 TSLL + $10,000 NVDL
  - 2 fills per NYSE day x 5 days (Dec 23, 24 early close, 28, 29, 30):
    1x TSLL $2,000 + 1x NVDL $2,000 per day
  - Tags: mf1.<commit8>.<n>, n = 1..10 (odd n = TSLL, even n = NVDL)
  - Take profit: if a position's market value is >= 20% above its
    total cost (filled notional), sell the ENTIRE position of that
    symbol (market, day). Check with --check-tp before buying each day.
  - No shorting, no other symbol. Hold otherwise to end of window.

Usage:
  export PREDICTED_API_KEY="<key, never commit>"
  export PREDICTED_HANDLE="tesla-steady"
  export MAKEFUN_COMMIT8="<first 8 hex of repo commit>"
  python3 trade_2x.py --dry-run
  python3 trade_2x.py --check-tp
  python3 trade_2x.py --tranches 2
  python3 trade_2x.py --status
"""
import argparse, json, os, sys, urllib.error, urllib.request
from pathlib import Path

API_BASE = os.environ.get("PREDICTED_API_BASE", "https://api.predicted.gg").rstrip("/")
TRANCHE_NOTIONAL = "2000"
TOTAL_TRANCHES = 10
STATE_FILE = Path(os.environ.get("STATE_FILE", "trade_state.json"))
# n -> symbol, 1-indexed: odd TSLL, even NVDL
def symbol_for(n): return "TSLL" if n % 2 == 1 else "NVDL"

def _key():
    k = os.environ.get("PREDICTED_API_KEY", "").strip()
    if not k: sys.exit("ERROR: set PREDICTED_API_KEY first (env var, never commit it).")
    return k
def _handle():
    h = os.environ.get("PREDICTED_HANDLE", "").strip()
    if not h: sys.exit("ERROR: set PREDICTED_HANDLE first.")
    return h
def _commit8():
    c = os.environ.get("MAKEFUN_COMMIT8", "").strip().lower()
    if len(c) != 8 or any(ch not in "0123456789abcdef" for ch in c):
        sys.exit("ERROR: set MAKEFUN_COMMIT8 to first 8 hex chars of the submitted commit SHA.")
    return c

def api(method, path, body=None):
    req = urllib.request.Request(f"{API_BASE}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} {method} {path}: {e.read().decode(errors='replace')}", file=sys.stderr)
        raise SystemExit(1)

def load_state():
    return json.loads(STATE_FILE.read_text()) if STATE_FILE.is_file() else {"next_n": 1, "placed": [], "sold": []}
def save_state(s): STATE_FILE.write_text(json.dumps(s, indent=2))

def positions():
    data = api("GET", "/v1/positions")
    items = data.get("positions", data if isinstance(data, list) else [])
    return {p.get("symbol"): p for p in items if isinstance(p, dict)}

def check_tp(dry_run=True):
    """Sell a whole position when its market value is >=20% above cost."""
    pos = positions()
    state = load_state()
    sold_any = False
    for sym in ("TSLL", "NVDL"):
        p = pos.get(sym)
        if not p: continue
        # cost = sum of filled notional for this symbol from state
        cost = sum(2000 for x in state["placed"] if x["symbol"] == sym)
        if cost <= 0: continue
        mv = float(p.get("market_value", p.get("net_market_value", 0)) or 0)
        if mv <= 0: continue
        gain = (mv - cost) / cost
        print(f"{sym}: cost ${cost}, market ${mv:.2f}, gain {gain*100:.1f}%")
        if gain >= 0.20:
            print(f"  -> +20% hit: sell ALL {sym}")
            if dry_run:
                print("  (dry-run: NOT sold)")
                continue
            qty = p.get("qty") or p.get("quantity")
            order = {"client_order_id": f"mf1.{_commit8()}.sell-{sym.lower()}",
                     "symbol": sym, "asset_class": "stock", "side": "sell",
                     "type": "market", "time_in_force": "day", "qty": str(qty)}
            resp = api("POST", "/v1/orders", order)
            print("  sold:", json.dumps(resp)[:800])
            state["sold"].append({"symbol": sym, "gain_pct": round(gain*100, 2), "order": resp.get("order", {}).get("id")})
            save_state(state); sold_any = True
    return sold_any

def status():
    print("account:", json.dumps(api("GET", "/v1/account"), indent=2)[:1500])
    print("positions:", json.dumps(api("GET", "/v1/positions"), indent=2)[:2000])
    print("window:", json.dumps(api("GET", f"/v1/agents/{_handle()}/window"), indent=2)[:2000])
    print("state:", load_state())

def place_tranches(count, dry_run):
    state = load_state()
    commit8 = _commit8()
    for _ in range(count):
        n = state["next_n"]
        if n > TOTAL_TRANCHES:
            print("All 10 tranches already placed.")
            return
        sym = symbol_for(n)
        order = {"client_order_id": f"mf1.{commit8}.{n}", "symbol": sym,
                 "asset_class": "stock", "side": "buy", "type": "market",
                 "time_in_force": "day", "notional": TRANCHE_NOTIONAL}
        print(f"Tranche {n}/{TOTAL_TRANCHES}: {sym} ${TRANCHE_NOTIONAL} {order['client_order_id']}")
        if dry_run:
            print("  (dry-run: NOT placed)"); continue
        resp = api("POST", "/v1/orders", order)
        print("  accepted:", json.dumps(resp)[:800])
        state["placed"].append({"n": n, "symbol": sym, "client_order_id": order["client_order_id"],
                                "order_id": resp.get("order", {}).get("id")})
        state["next_n"] = n + 1
        save_state(state)
    print(f"Done. Next tranche: {load_state()['next_n']}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--tranches", type=int, default=2)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--status", action="store_true")
    p.add_argument("--check-tp", action="store_true")
    a = p.parse_args()
    if a.status: status()
    elif a.check_tp: check_tp(dry_run=a.dry_run)
    else:
        # Always check take-profit first, then buy today's tranches
        check_tp(dry_run=a.dry_run)
        place_tranches(a.tranches, a.dry_run)
