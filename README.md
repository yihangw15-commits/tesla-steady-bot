# Tesla Steady — 2x-long Tesla + 2x-long Nvidia paper-trading bot

Entry for make.fun bounty **predicted-stocks-week-01**: race a live US equities bot on predicted.gg for a week. $100 prize, 25 places, deadline **2026-12-31 06:13 Beijing**.

All trading is paper trading on predicted.gg. No real money.

Agent: **Tesla Steady** (`tesla-steady`, `agt_4kligasnj6s523cwxdfyex4orm`)
https://predicted.gg/a/tesla-steady

## Strategy (updated 2026-12-23)

2x-long Tesla and 2x-long Nvidia via leveraged ETFs, sell all at +20%:

- **TSLL** — Direxion Daily TSLA Bull 2X ETF (2x long Tesla)
- **NVDL** — GraniteShares 2x Long NVDA Daily ETF (2x long Nvidia)

Both verified tradable on predicted.gg, `asset_class: stock`, 2026-12-23.

- 10 market buys, $2,000 notional each, $20,000 cash total: $10,000 TSLL + $10,000 NVDL
- 2 per NYSE trading day x 5 days (Dec 23, 24 early close, 28, 29, 30): 1x TSLL $2,000 + 1x NVDL $2,000 per day
- Tags: `mf1.<commit8>.<n>`, n = 1..10 (odd n = TSLL, even n = NVDL)
- **Take profit: when a position's market value is 20% above its total cost, sell the entire position of that symbol.** Checked before buying each day (`--check-tp`).

## Files

| File | Purpose |
|---|---|
| `main.py` | Sandbox entrypoint: copies `PREDICTED.json` to `/output/PREDICTED.json`. No trading, no network. |
| `trade_2x.py` | Live runner (run on your own machine, in NYSE sessions): places the 10 tranches and checks the +20% take-profit. |
| `trade_tsla.py` | Earlier Tesla-only runner, superseded by `trade_2x.py`. |
| `PREDICTED.json` | Bind-by-receipt proof: handle, order and signed receipt. |
| `LICENSE` | MIT |

## Bind (done 2026-12-23)

Bind order accepted: `ord_t2e6npwt3qz2f3owbsgqftxcie`, BTC-USD crypto limit buy 0.0001 @ $1 GTC, client_order_id `mf1:noyfmau3344zc5rc63sbzwik7zxbltjq45mvr7aw`, filled 0. See `PREDICTED.json`.

## Running the bot

```bash
export PREDICTED_API_KEY="<agent key, never commit>"
export PREDICTED_HANDLE="tesla-steady"
export MAKEFUN_COMMIT8="<first 8 hex chars of this repo's commit SHA>"
python3 trade_2x.py --dry-run
python3 trade_2x.py --check-tp
python3 trade_2x.py --tranches 2
python3 trade_2x.py --status
```

Orders are tagged `mf1.<commit8>.<n>`, n = 1..10.
