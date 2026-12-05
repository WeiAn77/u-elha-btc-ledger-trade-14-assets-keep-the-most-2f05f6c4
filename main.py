#!/usr/bin/env python3
"""BTC Ledger bot: EMA-crossover trend following on BTC-quoted prices.

Reads one 15-minute candle per line from stdin as JSON
{"asset","t","open","high","low","close","volume"} with prices in pBTC
per whole unit, and answers each line with exactly one decision JSON
before the next line arrives: {"action":"hold"} or
{"action":"buy","pct":50} / {"action":"sell","pct":100}.

Strategy (see STRATEGY.md): per asset, a fast EMA (span 4) over closes
against a slow EMA (span 96). Fast above slow means the asset is
trending up against BTC, so we go long with 50% of total holdings;
fast below slow means we exit the whole position. No trade is taken
until the slow EMA has seen 96 closes. No randomness, no network, no
clock: the same candles always give the same decisions.
"""

import json
import math
import sys

FAST_SPAN = 4
SLOW_SPAN = 96
BUY_PCT = 50
MAX_LONGS = 3


def ema_update(previous, price, span):
    """One EMA step. The first price seeds the average."""
    if previous is None:
        return price
    alpha = 2.0 / (span + 1)
    return previous + alpha * (price - previous)


class AssetState:
    def __init__(self):
        self.fast = None
        self.slow = None
        self.seen = 0
        self.long = False


def decide(state, candle):
    """One decision for one candle line. Pure function of past closes."""
    close = float(candle["close"])
    if not math.isfinite(close) or close <= 0:
        # A corrupt line must not poison the averages: hold, learn nothing.
        return {"action": "hold"}
    state.fast = ema_update(state.fast, close, FAST_SPAN)
    state.slow = ema_update(state.slow, close, SLOW_SPAN)
    state.seen += 1
    if state.seen < SLOW_SPAN:
        return {"action": "hold"}
    trending_up = state.fast > state.slow
    if trending_up and not state.long:
        return {"action": "buy", "pct": BUY_PCT}
    if not trending_up and state.long:
        return {"action": "sell", "pct": 100}
    return {"action": "hold"}


def main():
    states = {}
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            print(json.dumps({"action": "hold"}), flush=True)
            continue
        try:
            candle = json.loads(line)
            asset = candle["asset"]
            state = states.setdefault(asset, AssetState())
            decision = decide(state, candle)
            if decision["action"] == "buy":
                longs = sum(1 for s in states.values() if s.long)
                if longs >= MAX_LONGS:
                    decision = {"action": "hold"}
                else:
                    state.long = True
            elif decision["action"] == "sell":
                state.long = False
        except (KeyError, TypeError, ValueError):
            decision = {"action": "hold"}
        print(json.dumps(decision, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
