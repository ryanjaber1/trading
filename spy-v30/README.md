# SPY V30 · cloud paper test

**2 closed · 2 signals · $37.06 net · 100.00% wins · undefined profit factor**

Last recorded event **closed** at 2026-12-31T09:57:20.134820-05:00 Eastern. [Runs](https://github.com/ryanjaber1/trading/actions/workflows/spy-v30-paper.yml) · [Journal](events.jsonl)

4 of 6 due sessions complete as of this update. Missing or incomplete dates include 2026-12-21, 2026-12-22. Check the last timestamp against the latest session. An offline runner cannot update this page until another run starts.

## Fixed protocol

December 21, 2026 through June 30, 2027. Weekdays on the [NYSE calendar](https://www.nyse.com/markets/hours-calendars), excluding December 28 because the prior early close lacks a 3:55 p.m. candle. The workflow requests an 8:29 a.m. New York start. [GitHub schedules can be delayed or skipped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The first check is at 9:35. Missed observations stay missing. No backfill or mixing with Windows results.

The frozen V30 Python rules evaluate closed five-minute SPY candles. At most one signal per day. Each signal must be published before entry. Simulated entries use a fresh Yahoo last sale 120 to 165 seconds after the scheduled signal, typically about 140 seconds. The recorder rejects timestamps older than 25 seconds and observations over 45 seconds late. Minute stops take priority. The partial entry minute permits a stop using the entire range and requires the close to trade through a target. Later targets require a one-cent trade-through. Market, timed and stop fills include $0.01 adverse slippage per share.

[GitHub alerts](https://github.com/ryanjaber1/trading/issues?q=is%3Aissue+%22SPY+V30+paper+notifications%22) mention the owner on every close. Friday reports are scheduled for 2:29 p.m. Eastern with a final partial report June 30. Later runs check for missing messages. Delivery depends on GitHub notification preferences and runner availability.

## V30 forward experiment

V28 gets priority. After a morning without a signal, V30 can enter at 11:20 ET plus the delay. Weekly pullback shorts a ten-minute bounce during a thirty-minute drop of at least 0.10% when the previous five sessions gained at least 1%. This setup starts with $125 planned risk, a 0.50% stop and a 0.075% base target. The target tightens at 11:30. One trade per day. The backup start is 9:11 ET. This rule was selected after seeing 2024–2026 simulations. Only new forward observations count here.

The [V28 trial](https://github.com/ryanjaber1/trading/tree/spy-v28-results/spy-v28) uses a shorter delay. Quote timing and data gaps can also change performance. Paper only. No live orders.

- Weekly pullback · No closes
- V28 signals · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $37.06** · fees $2.82 · slippage $0.76

| Date ET | Setup | Entry delay | Estimated fees | Slippage included | Net USD |
|---|---|---:|---:|---:|---:|
| 2026-12-31 | 09:45 | 137s | 0.88 | 0.10 | 4.02 |
| 2026-12-24 | Push | 133s | 1.94 | 0.66 | 33.04 |

## Estimated costs in USD

[IBKR Pro Tiered](https://www.interactivebrokers.com/en/pricing/commissions-stocks.php), first 300,000 shares per month. Each order costs $0.0035 per share with a $0.35 minimum and 1% trade-value cap. Add clearing $0.00020 and CAT $0.000003 per share per side and 0.0735% of commissions in pass-through fees. Assume [Arca](https://www.interactivebrokers.com/en/accounts/fees/ARCAstkfee.php) liquidity removal at $0.003 per share on entry and non-target exits. Assume zero venue credit for resting targets. Sales include the [SEC fee](https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2) at $20.60 per million rounded up to cents. Use the IBKR trading activity fee holiday through December 2026 and the [2027 schedule](https://www.finra.org/sites/default/files/2024-11/NOF-IMM-EFF-FINRA-2024-019.pdf#page=6) at $0.000232 per share sold up to $11.61. Rates may change. These estimates exclude borrow, taxes and spread beyond modeled slippage.

Slippage stays in fill prices. Net equals signed fill difference times shares less fees. Round gross and fees separately to cents. Profit factor divides winning net dollars by absolute losing net dollars. Zero results count as non-wins. The Windows backup and historical replay use the earlier, narrower fee model.

Public records omit raw candle history. Each observation includes a digest of its inputs. The hash chain and run links help audit sequence. They cannot certify the feed or prove a broker fill. No orders, account connection, or real funds. Spreads, borrow, rejected orders and taxes can change results. [Simulation limitations](https://docs.alpaca.markets/docs/paper-trading). V30 was tuned on historical data. Evaluate after the entire window. Any missing session or fewer than 30 completed trades leaves the pilot inconclusive. A positive sample does not guarantee future gains.

Journal SHA-256 `729913fecf394bc41003f39210d8b8e3ffb299828d7edbf9fafbc3a5bb0d0635`

| Session ET | Last event | Direction | Shares | Entry | Exit | Costs | Net | Detail | Run |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| 2026-12-31 | closed | Long | 10 | 725.955 | 726.445 | 0.88 | 4.02 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/52971153546) |
| 2026-12-30 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52754479718) |
| 2026-12-29 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52532744426) |
| 2026-12-24 | closed | Long | 66 | 739.895 | 740.425 | 1.94 | 33.04 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/51586177319) |
| 2026-12-23 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/51331935777) |
| 2026-12-22 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/51155677129) |
| 2026-12-21 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/50907105405) |
