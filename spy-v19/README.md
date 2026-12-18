# SPY V19 · cloud paper test

**0 closed · 0 signals · pending net · pending wins · undefined profit factor**

Last recorded event **probe** at 2026-12-18T16:07:09.556872-05:00 Eastern. [Runs](https://github.com/ryanjaber1/trading/actions/workflows/spy-v19-paper.yml) · [Journal](events.jsonl)

0 of 0 due sessions complete as of this update. Missing or incomplete dates include none so far. Check the last timestamp against the latest session. An offline runner cannot update this page until another run starts.

## Fixed protocol

December 21, 2026 through June 30, 2027. Weekdays on the [NYSE calendar](https://www.nyse.com/markets/hours-calendars), excluding December 28 because the prior early close lacks a 3:55 p.m. candle. The workflow requests an 8:37 a.m. New York start. [GitHub schedules can be delayed or skipped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The first check is at 9:35. Missed observations stay missing. No backfill or mixing with Windows results.

The frozen V19 Python rules evaluate closed five-minute SPY candles. At most one signal per day. Each signal must be published before entry. Simulated entries use a fresh Yahoo last sale at least 60 seconds after the scheduled signal, typically about 80 seconds. The recorder rejects timestamps older than 25 seconds and observations over 45 seconds late. Minute stops take priority. The partial entry minute permits a stop using the entire range and requires the close to trade through a target. Later targets require a one-cent trade-through. Market, timed and stop fills include $0.01 adverse slippage per share. Commission is $0.0035 a share each way with a $0.35 minimum per order, plus $20.60 per million sold rounded up to cents.

Public records omit raw candle history. Each observation includes a digest of its inputs. The hash chain and run links help audit sequence. They cannot certify the feed or prove a broker fill. No orders, account connection, or real funds. Spreads, borrow, rejected orders and taxes can change results. [Simulation limitations](https://docs.alpaca.markets/docs/paper-trading). V19 was tuned on historical data. Evaluate after the entire window. Any missing session or fewer than 30 completed trades leaves the pilot inconclusive. A positive sample does not guarantee future gains.

Journal SHA-256 `98dc27f653d76af589140f69472bfed3e0b84649bf3422285ea073dd5dc13e02`

| Session ET | Last event | Direction | Shares | Entry | Exit | Costs | Net | Detail | Run |
|---|---|---|---:|---:|---:|---:|---:|---|---|
