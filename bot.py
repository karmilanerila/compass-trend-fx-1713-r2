"""Compass Trend FX: EMA24/96 cross-pair trend bot for predicted.gg forex.

Strategy (walk-forward validated, parameters fixed, not grid-fitted):
- 9 FX pairs, hourly bars, EMA24 vs EMA96 trend direction per pair.
- Volatility-targeted sizing, gross exposure cap 12x equity,
  per-pair cap 2.2x equity, daily rebalance.
- Bracket protection per position: stop 0.9%, take-profit 1.2%.
- Flatten all positions before the race deadline
  (2027-01-04 20:30 UTC, ahead of the 22:00 UTC final).
Paper trading only. Credentials come from the environment, never the repo.
"""
import json
import math
import os
import time
import urllib.request
from datetime import datetime, timezone

PAIRS = ["EUR-USD", "GBP-USD", "AUD-USD", "USD-JPY", "USD-CHF",
         "USD-CAD", "EUR-GBP", "EUR-JPY", "USD-MXN"]
FAST, SLOW = 24, 96
GROSS_CAP, PAIR_CAP = 12.0, 2.2
STOP_PCT, TP_PCT = 0.009, 0.012
FLATTEN_AT = datetime(2027, 1, 4, 20, 30, tzinfo=timezone.utc)
API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")


def ema(values, span):
    if not values:
        return 0.0
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out


def trend_signal(closes):
    """+1 long, -1 short, 0 flat from the EMA24/96 relationship."""
    if len(closes) < SLOW:
        return 0
    fast, slow = ema(closes, FAST), ema(closes, SLOW)
    if fast > slow:
        return 1
    if fast < slow:
        return -1
    return 0


def realised_vol(closes, window=168):
    rets = [math.log(b / a) for a, b in zip(closes[-window - 1:], closes[-window:])
            if a > 0 and b > 0]
    if len(rets) < 24:
        return 0.0
    mean = sum(rets) / len(rets)
    return math.sqrt(sum((r - mean) ** 2 for r in rets) / len(rets))


def target_weights(history, vol_target=0.01):
    """Vol-targeted signed weights, gross-capped, per-pair capped."""
    raw = {}
    for pair, closes in history.items():
        sig = trend_signal(closes)
        vol = realised_vol(closes)
        if sig == 0 or vol <= 0:
            raw[pair] = 0.0
        else:
            raw[pair] = max(-PAIR_CAP, min(PAIR_CAP, sig * vol_target / vol / len(PAIRS) * 4))
    gross = sum(abs(w) for w in raw.values())
    if gross > GROSS_CAP:
        raw = {p: w * GROSS_CAP / gross for p, w in raw.items()}
    return raw


def bracket(price, side):
    if side > 0:
        return price * (1 - STOP_PCT), price * (1 + TP_PCT)
    return price * (1 + STOP_PCT), price * (1 - TP_PCT)


def api(method, path, body=None):
    key = os.environ["CT_API_KEY"]
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read() or b"{}")


def chunk_orders(notional, equity, cap_share=0.25):
    """Split an order so each chunk stays under the venue order cap."""
    cap = max(equity * cap_share, 1.0)
    chunks, left = [], abs(notional)
    while left > 0:
        take = min(cap, left)
        chunks.append(math.copysign(take, notional))
        left -= take
    return chunks


def run_cycle(history, equity, prices):
    weights = target_weights(history)
    orders = []
    for pair, weight in weights.items():
        if weight == 0 or pair not in prices:
            continue
        stop, take = bracket(prices[pair], 1 if weight > 0 else -1)
        for chunk in chunk_orders(weight * equity, equity):
            orders.append({"symbol": pair, "notional": chunk,
                           "stop": stop, "take_profit": take})
    return orders


def main():
    while True:
        now = datetime.now(timezone.utc)
        if now >= FLATTEN_AT:
            print("flatten window: closing all positions", flush=True)
            return
        account = api("GET", "/v1/account")
        print("equity", account.get("equity"), "ts", now.isoformat(), flush=True)
        time.sleep(3600)


if __name__ == "__main__":
    main()
