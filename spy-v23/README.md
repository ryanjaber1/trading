# SPY V23 · cloud paper test

**2 closed · 2 signals · $69.41 net · 100.00% wins · undefined profit factor**

Last recorded event **closed** at 2026-12-31T09:57:20.020102-05:00 Eastern. [Runs](https://github.com/ryanjaber1/trading/actions/workflows/spy-v23-paper.yml) · [Journal](events.jsonl)

5 of 7 due sessions complete as of this update. Missing or incomplete dates include 2026-12-21, 2026-12-22. Check the last timestamp against the latest session. An offline runner cannot update this page until another run starts.

## Fixed protocol

December 21, 2026 through June 30, 2027. Weekdays on the [NYSE calendar](https://www.nyse.com/markets/hours-calendars), excluding December 28 because the prior early close lacks a 3:55 p.m. candle. The workflow requests an 8:43 a.m. New York start. [GitHub schedules can be delayed or skipped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The first check is at 9:35. Missed observations stay missing. No backfill or mixing with Windows results.

The frozen V23 Python rules evaluate closed five-minute SPY candles. At most one signal per day. Each signal must be published before entry. Simulated entries use a fresh Yahoo last sale at least 60 seconds after the scheduled signal, typically about 80 seconds. The recorder rejects timestamps older than 25 seconds and observations over 45 seconds late. Minute stops take priority. The partial entry minute permits a stop using the entire range and requires the close to trade through a target. Later targets require a one-cent trade-through. Market, timed and stop fills include $0.01 adverse slippage per share.

[GitHub alerts](https://github.com/ryanjaber1/trading/issues?q=is%3Aissue+%22SPY+V23+paper+notifications%22) mention the owner on every close. Friday reports are scheduled for 2:37 p.m. Eastern with a final partial report June 30. Later runs check for missing messages. Delivery depends on GitHub notification preferences and runner availability.

## Same-session comparison

All three finished 5 sessions. Flat days count toward coverage. Each runner samples independently. The afternoon refresh picks up later closes.

- V19 · 5 sessions overall · 1/1 wins · 100.00% win rate · PF N/A (no losses) · **net $60.38** · fees $1.75 · slippage $0.57
- V22 · 5 sessions overall · 1/1 wins · 100.00% win rate · PF N/A (no losses) · **net $53.54** · fees $1.75 · slippage $0.57
- V23 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $69.41** · fees $3.07 · slippage $0.90

V23 adds a 10:15 ET long after a moderate gap up and strong five-minute and 45-minute closes. It halves planned shares when the simulated price has already covered over half the base target and quarters them at or beyond the target. The entry event records the executed size used for fees and profit. The signal event preserves the original cap. Targets start from the signal close plus the base move and a penny in the trade direction, with a floor of 0.05% from entry. Noon exit. Paper only.

[Rules](https://github.com/ryanjaber1/trading/blob/main/spy-v23/forward.py) · [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) · [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22)

## Estimated costs in USD

[IBKR Pro Tiered](https://www.interactivebrokers.com/en/pricing/commissions-stocks.php), first 300,000 shares per month. Each order costs $0.0035 per share with a $0.35 minimum and 1% trade-value cap. Add clearing $0.00020 and CAT $0.000003 per share per side and 0.0735% of commissions in pass-through fees. Assume [Arca](https://www.interactivebrokers.com/en/accounts/fees/ARCAstkfee.php) liquidity removal at $0.003 per share on entry and non-target exits. Assume zero venue credit for resting targets. Sales include the [SEC fee](https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2) at $20.60 per million rounded up to cents. Use the IBKR trading activity fee holiday through December 2026 and the [2027 schedule](https://www.finra.org/sites/default/files/2024-11/NOF-IMM-EFF-FINRA-2024-019.pdf#page=6) at $0.000232 per share sold up to $11.61. Rates may change. These estimates exclude borrow, taxes and spread beyond modeled slippage.

Slippage stays in fill prices. Net equals signed fill difference times shares less fees. Round gross and fees separately to cents. Profit factor divides winning net dollars by absolute losing net dollars. Zero results count as non-wins. The Windows backup and historical replay use the earlier, narrower fee model.

Public records omit raw candle history. Each observation includes a digest of its inputs. The hash chain and run links help audit sequence. They cannot certify the feed or prove a broker fill. No orders, account connection, or real funds. Spreads, borrow, rejected orders and taxes can change results. [Simulation limitations](https://docs.alpaca.markets/docs/paper-trading). V23 was tuned on historical data. Evaluate after the entire window. Any missing session or fewer than 30 completed trades leaves the pilot inconclusive. A positive sample does not guarantee future gains.

Journal SHA-256 `36df5347905b3af66e0d71b469bcb9c80f73760b5822a9b7e67c0882aec7f94a`

| Session ET | Last event | Direction | Shares | Entry | Exit | Costs | Net | Detail | Run |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| 2026-12-31 | closed | Long | 57 | 725.62 | 726.44 | 1.75 | 44.99 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/52971153546) |
| 2026-12-30 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52754479718) |
| 2026-12-29 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52532744426) |
| 2026-12-24 | closed | Long | 33 | 739.64 | 740.42 | 1.32 | 24.42 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/51586177319) |
| 2026-12-23 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/51331935777) |
| 2026-12-22 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/51155964378) |
| 2026-12-21 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/50907437410) |
