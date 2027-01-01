# SPY V31 · cloud paper test

**2 closed · 2 signals · $35.76 net · 100.00% wins · undefined profit factor**

Last recorded event **closed** at 2026-12-31T09:57:20.190391-05:00 Eastern. [Runs](https://github.com/ryanjaber1/trading/actions/workflows/spy-v31-paper.yml) · [Journal](events.jsonl)

5 of 7 due sessions complete as of this update. Missing or incomplete dates include 2026-12-21, 2026-12-22. Check the last timestamp against the latest session. An offline runner cannot update this page until another run starts.

## Fixed protocol

December 21, 2026 through June 30, 2027. Weekdays on the [NYSE calendar](https://www.nyse.com/markets/hours-calendars), excluding December 28 because the prior early close lacks a 3:55 p.m. candle. The workflow requests an 8:45 a.m. New York start. [GitHub schedules can be delayed or skipped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The first check is at 9:35. Missed observations stay missing. No backfill or mixing with Windows results.

The frozen V31 Python rules evaluate closed five-minute SPY candles. At most one signal per day. Each signal must be published before entry. Simulated entries use a fresh Yahoo last sale 120 to 165 seconds after the scheduled signal, typically about 140 seconds. The recorder rejects timestamps older than 25 seconds and observations over 45 seconds late. Minute stops take priority. The partial entry minute permits a stop using the entire range and requires the close to trade through a target. Later targets require a one-cent trade-through. Market, timed and stop fills include $0.01 adverse slippage per share.

[GitHub alerts](https://github.com/ryanjaber1/trading/issues?q=is%3Aissue+%22SPY+V31+paper+notifications%22) mention the owner on every close. Friday reports are scheduled for 2:45 p.m. Eastern with a final partial report June 30. Later runs check for missing messages. Delivery depends on GitHub notification preferences and runner availability.

## How much do the added trades contribute?

The [V30 signal](https://github.com/ryanjaber1/trading/tree/spy-v30-results/spy-v30) has priority. Only when it stays flat, V31 checks extra SPY setups at 11:20 and noon ET. One trade per day. New trades use $125 planned price risk, a 0.50% stop and a 0.075% base target. They tighten the target after twenty minutes and exit by 2 p.m. Only the added long setups skip the December 24 early close. The backup starts at 9:04 a.m. The final selection used historical results through October 2026. Check for incomplete sessions after 2:05 p.m. Same-run V30 signals use this runner's own quotes. A separately scheduled V30 can receive different prices. No orders are sent.

- V30 signals · 2/2 wins · 100.00% win rate · PF N/A (no losses) · **net $35.76** · fees $2.82 · slippage $0.76
- Added signals · No closes
- Light volume dip · No closes
- Noon pause · No closes
- Noon retracement · No closes

| Day | Setup | Delay | Fees | Slip in fills | Net USD |
|---|---|---:|---:|---:|---:|
| 2026-12-31 | 09:45 | 127s | 0.88 | 0.10 | 2.72 |
| 2026-12-24 | Push | 133s | 1.94 | 0.66 | 33.04 |

## Estimated costs in USD

[IBKR Pro Tiered](https://www.interactivebrokers.com/en/pricing/commissions-stocks.php), first 300,000 shares per month. Each order costs $0.0035 per share with a $0.35 minimum and 1% trade-value cap. Add clearing $0.00020 and CAT $0.000003 per share per side and 0.0735% of commissions in pass-through fees. Assume [Arca](https://www.interactivebrokers.com/en/accounts/fees/ARCAstkfee.php) liquidity removal at $0.003 per share on entry and non-target exits. Assume zero venue credit for resting targets. Sales include the [SEC fee](https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2) at $20.60 per million rounded up to cents. Use the IBKR trading activity fee holiday through December 2026 and the [2027 schedule](https://www.finra.org/sites/default/files/2024-11/NOF-IMM-EFF-FINRA-2024-019.pdf#page=6) at $0.000232 per share sold up to $11.61. Rates may change. These estimates exclude borrow, taxes and spread beyond modeled slippage.

Slippage stays in fill prices. Net equals signed fill difference times shares less fees. Round gross and fees separately to cents. Profit factor divides winning net dollars by absolute losing net dollars. Zero results count as non-wins. 

Public records omit raw candle history. Each observation includes a digest of its inputs. The hash chain and run links help audit sequence. They cannot certify the feed or prove a broker fill. No orders, account connection, or real funds. Spreads, borrow, rejected orders and taxes can change results. [Simulation limitations](https://docs.alpaca.markets/docs/paper-trading). V31 was tuned on historical data. Evaluate after the entire window. Any missing session or fewer than 30 completed trades leaves the pilot inconclusive. A positive sample does not guarantee future gains.

Journal SHA-256 `156ecc7a340683a903ff0a68c40dd70b7d0cd3dbb820e4dfee01ac0beb88a721`

| Session ET | Last event | Direction | Shares | Entry | Exit | Costs | Net | Detail | Run |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| 2026-12-31 | closed | Long | 10 | 726.082 | 726.442 | 0.88 | 2.72 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/52971153546) |
| 2026-12-30 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52754479718) |
| 2026-12-29 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/52532744426) |
| 2026-12-24 | closed | Long | 66 | 739.895 | 740.425 | 1.94 | 33.04 | target | [log](https://github.com/ryanjaber1/trading/actions/runs/51586177319) |
| 2026-12-23 | flat |  |  |  |  |  |  |  | [log](https://github.com/ryanjaber1/trading/actions/runs/51331935777) |
| 2026-12-22 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/51156480292) |
| 2026-12-21 | incomplete |  |  |  |  |  |  | Missed observation window | [log](https://github.com/ryanjaber1/trading/actions/runs/50907748309) |
