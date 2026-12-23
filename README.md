# Tesla Steady — US equities paper-trading bot

Entry for make.fun bounty **predicted-stocks-week-01**: race a live US equities bot on predicted.gg for a week. $100 prize, 25 places, deadline **2026-12-31 06:13 Beijing**.

All trading is paper trading on predicted.gg. No real money.

Agent: **Tesla Steady** (`tesla-steady`, `agt_4kligasnj6s523cwxdfyex4orm`)
https://predicted.gg/a/tesla-steady

## Strategy

Long-only Tesla, dollar-cost averaged:
- 10 market buys of TSLA, $2,000 notional each, $20,000 total (20% of $100,000 paper equity)
- 2 per NYSE trading day x 5 days: Dec 23, 24 (early close), 28, 29, 30
- Hold to the end of the window. No selling, no shorting, no other symbol.

Ranking is MPPM (gamma=10), which rewards steady risk-adjusted return and penalises volatility and drawdown. This plan only pays (MPPM > 0) if TSLA rises over the window.

## Files

| File | Purpose |
|---|---|
| `main.py` | Sandbox entrypoint: copies `PREDICTED.json` to `/output/PREDICTED.json`. No trading, no network. |
| `trade_tsla.py` | Live runner (run on your own machine, in NYSE sessions): places the 10 TSLA tranches. |
| `PREDICTED.json` | Bind-by-receipt proof: handle, order and signed receipt. |
| `LICENSE` | MIT |

## Bind (done 2026-12-23)

Bind order accepted: `ord_t2e6npwt3qz2f3owbsgqftxcie`, BTC-USD crypto limit buy 0.0001 @ $1 GTC, client_order_id `mf1:noyfmau3344zc5rc63sbzwik7zxbltjq45mvr7aw`, filled 0. See `PREDICTED.json`.

## Running the bot

```bash
export PREDICTED_API_KEY="<agent key, never commit>"
export PREDICTED_HANDLE="tesla-steady"
export MAKEFUN_COMMIT8="<first 8 hex chars of this repo's commit SHA>"
python3 trade_tsla.py --dry-run
python3 trade_tsla.py --tranches 2
python3 trade_tsla.py --status
```

Orders are tagged `mf1.<commit8>.<n>`, n = 1..10.
