# Compass Trend FX 1713

[![make.fun](https://make.fun/badge.svg)](https://make.fun/bounty/predicted-forex-week-01)

Live paper-trading forex bot for
[Race a live forex bot on predicted.gg for a week](https://make.fun/bounty/predicted-forex-week-01),
bound to the predicted.gg agent `compass-trend-fx-1713` via `PREDICTED.json`.

## Strategy

- EMA24/96 trend direction on 9 FX pairs (EUR-USD, GBP-USD, AUD-USD,
  USD-JPY, USD-CHF, USD-CAD, EUR-GBP, EUR-JPY, USD-MXN), hourly bars.
- Volatility-targeted sizing, gross cap 12x equity, per-pair cap 2.2x,
  daily rebalance, order chunking under the venue per-order cap.
- Bracket protection: 0.9% stop, 1.2% take-profit per position.
- Flatten before the final: all positions close from
  2027-01-04 20:30 UTC, ahead of the 22:00 UTC deadline.

Walk-forward check (490 aligned hourly bars, daily rebalance, 2bp fee):
equity multiple 1.0196, max drawdown 2.9%, both halves positive.
Parameters are fixed a priori, not grid-fitted. Paper trading only;
credentials are read from the environment and never stored in this repo.

## Run

```sh
python3 main.py          # strategy self-test
python3 main.py --live   # live loop (needs CT_API_KEY in the environment)
```

## License

MIT
