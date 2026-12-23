# SPY forward paper review

Updated 2026-12-22 20:28 ET · 2026-12-21 through 2027-06-30 · 2 sessions due · 128 remaining.

**Simulations only.** No broker executions. Probes and backtests never count. Each version trades independently on the same ETF. Do not add profits across versions.

## Session checks

- 2026-12-21 · incomplete or unordered · V19, V22, V23, V24, V25, V26, V27, V28
- 2026-12-22 · incomplete or unordered · V19, V22, V23, V24, V25, V26, V27, V28

## All completed sessions · 2 scheduled dates

| Journal | Valid days | Trades | Win rate | PF | Net $ | Max DD $ | Fees $ | Slip $ | Net at 2× slip $ | Avg delay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V23](https://github.com/ryanjaber1/trading/tree/spy-v23-results/spy-v23) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V24](https://github.com/ryanjaber1/trading/tree/spy-v24-results/spy-v24) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V25](https://github.com/ryanjaber1/trading/tree/spy-v25-results/spy-v25) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V26](https://github.com/ryanjaber1/trading/tree/spy-v26-results/spy-v26) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V27](https://github.com/ryanjaber1/trading/tree/spy-v27-results/spy-v27) | 0 | 0/100 | — | — | — | — | — | — | — | — |
| [V28](https://github.com/ryanjaber1/trading/tree/spy-v28-results/spy-v28) | 0 | 0/100 | — | — | — | — | — | — | — | — |

## Shared sessions only · 0 scheduled dates

| Journal | Valid days | Trades | Win rate | PF | Net $ | Max DD $ | Fees $ | Slip $ | Net at 2× slip $ | Avg delay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V23](https://github.com/ryanjaber1/trading/tree/spy-v23-results/spy-v23) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V24](https://github.com/ryanjaber1/trading/tree/spy-v24-results/spy-v24) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V25](https://github.com/ryanjaber1/trading/tree/spy-v25-results/spy-v25) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V26](https://github.com/ryanjaber1/trading/tree/spy-v26-results/spy-v26) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V27](https://github.com/ryanjaber1/trading/tree/spy-v27-results/spy-v27) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V28](https://github.com/ryanjaber1/trading/tree/spy-v28-results/spy-v28) | 0 | 0 | — | — | — | — | — | — | — | — |

## This week · 2 scheduled dates

| Journal | Valid days | Trades | Win rate | PF | Net $ | Max DD $ | Fees $ | Slip $ | Net at 2× slip $ | Avg delay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V23](https://github.com/ryanjaber1/trading/tree/spy-v23-results/spy-v23) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V24](https://github.com/ryanjaber1/trading/tree/spy-v24-results/spy-v24) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V25](https://github.com/ryanjaber1/trading/tree/spy-v25-results/spy-v25) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V26](https://github.com/ryanjaber1/trading/tree/spy-v26-results/spy-v26) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V27](https://github.com/ryanjaber1/trading/tree/spy-v27-results/spy-v27) | 0 | 0 | — | — | — | — | — | — | — | — |
| [V28](https://github.com/ryanjaber1/trading/tree/spy-v28-results/spy-v28) | 0 | 0 | — | — | — | — | — | — | — | — |

## How to read the results

100 closes per version is a review point, never a live-trading approval. At most one trade per remaining session. A completed flat day counts toward coverage only. Shared dates require all eight to finish. Missing days can bias results.

Win rate and profit factor use net results. PF is total gains divided by total losses in absolute dollars. A dash means no trades or no losses for PF. Drawdown uses closed trades from a zero starting profit.

The report checks the journal chain and recomputes charges using the [paper fee model](https://github.com/ryanjaber1/trading/tree/main/spy-v19/notify.py). Slippage is already in the fills. Double slippage subtracts it once more with unchanged fills and exits. Delay is scheduled decision to entry market timestamp. Last sales cannot confirm executable prices or short availability.
