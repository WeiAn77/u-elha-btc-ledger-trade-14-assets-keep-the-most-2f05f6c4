# Strategy: EMA-crossover trend following on BTC-quoted prices

## Idea

Each asset (ETH, SOL, RAY) is quoted in BTC, so a rising price means the
asset is beating BTC and a falling price means it is losing to BTC. The
bot rides the trend against BTC and sits in BTC the rest of the time.
BTC itself is never bought or sold: it is the measuring stick and the
safe asset at once.

## Signal

Per asset, over the stream of closes:

- fast EMA, span 4 (about 1 hour) — the asset's recent direction;
- slow EMA, span 96 (24 hours) — the asset's daily trend.

Fast above slow means the asset is trending up against BTC: go long.
Fast below slow means the trend has turned: exit the whole position.
No signal is taken until the slow EMA has seen 96 closes, so the first
day is spent flat in BTC.

The EMAs are seeded with the first close seen. High and low are
information only and are ignored; volume is always 0 and ignored.

## Sizing and risk

- A buy spends 50% of total holdings (`pct: 50`), so at most two
  full-size positions can be open at once and at least half the book
  stays in BTC. A third concurrent buy is normally rejected by the
  ledger for insufficient BTC; the bot simply stays flat in that asset
  until its trend turns.
- A sell exits 100% of the position.
- No stop-loss beyond the trend flip: the flip is the exit. The 0.3%
  fee per trade is why the bot trades rarely (10 fills on the dev
  window) instead of chasing every wiggle.

## Determinism

No randomness, no clock, no network, no external state. The decisions
are a pure function of the closes seen so far, so two runs on the same
candles give the same decisions. A malformed or non-positive close is
answered with a hold and does not touch the averages.

## Backtest (dev window, 2026-12-01 → 2026-12-04, 288 steps)

Measured with the kit's own `grade-local` (process driver) on the
practice dataset:

- Score: **1.030836 BTC** (final BTC x (1 - worst drawdown))
- Final BTC: **1.064822 BTC** from 1 BTC paper money
- Worst drawdown: **3.19%**
- Trades: **10 filled** (ETH 3, SOL 2, RAY 5), 13 decisions issued

Parameter choice: a small grid over fast span {4, 8, 12}, slow span
{24, 32, 48, 64, 96} and buy pct {30, 40, 50} showed a plateau around
fast 4–6 / slow 64–96 / pct 50 (scores 1.008–1.031), so the picked
parameters sit in a flat region rather than on a sharp peak. A
momentum filter and a trailing stop were tried and made the dev score
worse (whipsaw: many more trades, deeper drawdowns), so neither is
used. The final window is a different three days, so no parameter was
tuned to a single candle.
