# SPY V28 · cloud paper test

**2 closed · 2 signals · $87.87 net · 100.00% wins · undefined profit factor**

Last recorded event **closed** at 2026-12-31T09:57:20.019518-05:00 Eastern. [Runs](https://github.com/ryanjaber1/trading/actions/workflows/spy-v28-paper.yml) · [Journal](events.jsonl)

5 of 7 due sessions complete as of this update. Missing or incomplete dates include 2026-12-21, 2026-12-22. Check the last timestamp against the latest session. An offline runner cannot update this page until another run starts.

## Fixed protocol

December 21, 2026 through June 30, 2027. Weekdays on the [NYSE calendar](https://www.nyse.com/markets/hours-calendars), excluding December 28 because the prior early close lacks a 3:55 p.m. candle. The workflow requests an 8:33 a.m. New York start. [GitHub schedules can be delayed or skipped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The first check is at 9:35. Missed observations stay missing. No backfill or mixing with Windows results.

The frozen V28 Python rules evaluate closed five-minute SPY candles. At most one signal per day. Each signal must be published before entry. Simulated entries use a fresh Yahoo last sale at least 60 seconds after the scheduled signal, typically about 80 seconds. The recorder rejects timestamps older than 25 seconds and observations over 45 seconds late. Minute stops take priority. The partial entry minute permits a stop using the entire range and requires the close to trade through a target. Later targets require a one-cent trade-through. Market, timed and stop fills include $0.01 adverse slippage per share.

[GitHub alerts](https://github.com/ryanjaber1/trading/issues?q=is%3Aissue+%22SPY+V28+paper+notifications%22) mention the owner on every close. Friday reports are scheduled for 2:33 p.m. Eastern with a final partial report June 30. Later runs check for missing messages. Delivery depends on GitHub notification preferences and runner availability.

## Same-session comparison

All eight finished 5 sessions. Flat days count toward coverage. Each runner samples independently. The afternoon refresh picks up later closes.

- V19 · 5 sessions overall · 1/1 wins · 100.00% win rate · PF N/A (no losses) · **net $60.38** · fees $1.75 · slippage $0.57
- V22 · 5 sessions overall · 1/1 wins · 100.00% win rate · PF N/A (no losses) · **net $53.54** · fees $1.75 · slippage $0.57
- V23 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $69.41** · fees $3.07 · slippage $0.90
- V24 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $93.54** · fees $3.69 · slippage $1.23
- V25 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $85.02** · fees $3.69 · slippage $1.23
- V26 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $77.47** · fees $3.41 · slippage $1.08
- V27 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $74.83** · fees $3.41 · slippage $1.08
- V28 · 5 sessions overall · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $87.87** · fees $3.69 · slippage $1.23

V28 keeps V27 and adds one short called Heavy reversal at 11:00 ET. It requires a prior two-session gain of at least 0.50%, opening five-minute volume at least 120% of the 30-session median and a completed five-minute close more than 0.25% below the session open. V27 has priority on simultaneous signals. The new setup uses $125 planned risk, a 0.50% stop and a 0.075% initial target. One trade per session, flat by noon.

V28 keeps the V25 late size cut beyond half the base target and favorable-fill sizing for Calm and Rebound. It trims shares by 25% if the opening range exceeds 0.50% of open. The base target is limited to 1.25 times the opening percentage range. It retains V24’s minimum distance of 0.04% of signal price or a two-cent buffer plus $1 divided by shares, whichever is larger. Weak bounce lowers the target to the rounded cost buffer at 10:50 ET. Heavy reversal does so at 11:20 and Gap dip at 11:35, five minutes earlier than in V27. Gap fade, Drift buy, Grind and Stretch do so at 11:40 ET. Caps remain $95,000 notional and $250 planned risk before slippage, gaps and fees. Paper only.

[Rules](https://github.com/ryanjaber1/trading/blob/main/spy-v28/forward.py) · [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) · [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22) · [V23](https://github.com/ryanjaber1/trading/tree/spy-v23-results/spy-v23) · [V24](https://github.com/ryanjaber1/trading/tree/spy-v24-results/spy-v24) · [V25](https://github.com/ryanjaber1/trading/tree/spy-v25-results/spy-v25) · [V26](https://github.com/ryanjaber1/trading/tree/spy-v26-results/spy-v26) · [V27](https://github.com/ryanjaber1/trading/tree/spy-v27-results/spy-v27)

## Estimated costs in USD

[IBKR Pro Tiered](https://www.interactivebrokers.com/en/pricing/commissions-stocks.php), first 300,000 shares per month. Each order costs $0.0035 per share with a $0.35 minimum and 1% trade-value cap. Add clearing $0.00020 and CAT $0.000003 per share per side and 0.0735% of commissions in pass-through fees. Assume [Arca](https://www.interactivebrokers.com/en/accounts/fees/ARCAstkfee.php) liquidity removal at $0.003 per share on entry and non-target exits. Assume zero venue credit for resting targets. Sales include the [SEC fee](https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2) at $20.60 per million rounded up to cents. Use the IBKR trading activity fee holiday through December 2026 and the [2027 schedule](https://www.finra.org/sites/default/files/2024-11/NOF-IMM-EFF-FINRA-2024-019.pdf#page=6) at $0.000232 per share sold up to $11.61. Rates may change. These estimates exclude borrow, taxes and spread beyond modeled slippage.

Slippage stays in fill prices. Net equals signed fill difference times shares less fees. Round gross and fees separately to cents. Profit factor divides winning net dollars by absolute losing net dollars. Zero results count as non-wins. The Windows backup and historical replay use the earlier, narrower fee model.

Public records omit raw candle history. Each observation includes a digest of its inputs. The hash chain and run links help audit sequence. They cannot certify the feed or prove a broker fill. No orders, account connection, or real funds. Spreads, borrow, rejected orders and taxes can change results. [Simulation limitations](https://docs.alpaca.markets/docs/paper-trading). V28 was tuned on historical data. Evaluate after the entire window. Any missing session or fewer than 30 completed trades leaves the pilot inconclusive. A positive sample does not guarantee future gains.

Journal SHA-256 `49f8daeef5aa4f10b2ba62de6dd3842be1ad63fb11b65278436104afe579db56`

| Session ET | Last event | Direction | Shares | Entry | Exit | Costs | Net | Detail | Run |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| 2026-12-31 | closed | Long | 57 | 725.54 | 726.44 | 1.75 | 49.55 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/52971153546) |
| 2026-12-30 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52754479718) |
| 2026-12-29 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52532744426) |
| 2026-12-24 | closed | Long | 66 | 739.81 | 740.42 | 1.94 | 38.32 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/51586177319) |
| 2026-12-23 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/51331935777) |
| 2026-12-22 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/51155814790) |
| 2026-12-21 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/50907139447) |
