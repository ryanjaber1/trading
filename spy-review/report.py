import datetime as dt
import json
import os
import sys
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spy-v19"))
import V19Paper as p
import notify

VERSIONS = (19, 22, 23, 24, 25, 26, 27, 28)
LINK = "https://github.com/ryanjaber1/trading/tree/"


def read(path):
    days = defaultdict(list)
    previous = ""
    with path.open("rb") as book:
        for line in book:
            row = json.loads(line)
            if row["previous"] != previous or not line.endswith(b"\n"):
                raise ValueError("broken journal chain")
            previous = p.digest(line)
            if row["event"] not in ("probe", "probe_failed"):
                days[row["observed"][:10]].append(row)
    if not previous:
        raise ValueError("empty journal")
    return days


def assess(v, day, rows):
    events = [r["event"] for r in rows]
    if not events:
        raise ValueError("missing")
    if len({r["run"] for r in rows}) != 1 or events.count("start") != 1:
        raise ValueError("ambiguous run")
    times = [dt.datetime.fromisoformat(r["observed"]) for r in rows]
    if times != sorted(times) or events[:2] != ["start", "history"]:
        raise ValueError("incomplete or unordered")
    slots = sorted(set(p.SLOTS) | ({85, 100, 110} if v >= 26 else set()))
    if events[-1] == "flat":
        if events[2:-1] != ["pass"] * len(slots) or [r["slot"] for r in rows[2:-1]] != slots:
            raise ValueError("incomplete flat session")
        return None
    if events[-1] != "closed" or events.count("signal") != 1:
        raise ValueError("incomplete")
    i = events.index("signal")
    if (events[2:i] != ["pass"] * (i-2) or [r["slot"] for r in rows[2:i+1]] != slots[:i-1]
            or events[i+1:i+3] != ["entry", "bar"] or set(events[i+2:-1]) != {"bar"}):
        raise ValueError("invalid sequence")
    signal, fill, close = rows[i], rows[i+1], rows[-1]
    order = fill.get("order", signal["order"])
    if (order["side"] not in (-1, 1) or order["shares"] <= 0 or fill["entry"] != close["entry"]
            or order != dict(signal["order"], shares=order["shares"])):
        raise ValueError("order mismatch")
    market = dt.datetime.fromisoformat(fill["market"])
    scheduled = dt.datetime.fromisoformat(day+"T09:30").replace(tzinfo=p.sf.NY) + dt.timedelta(minutes=signal["slot"])
    if not scheduled <= times[i] < market <= times[i+1]:
        raise ValueError("invalid entry timestamp")
    bill = notify.costs(order, fill["entry"], close["exit"], close["reason"], day)
    if any(close[k] != bill[k] for k in ("gross_before_costs", "fees", "slippage", "net")):
        raise ValueError("cost mismatch")
    return dict(bill, delay=(market-scheduled).total_seconds())


def stats(trades):
    if not trades:
        return "— | — | — | — | — | — | — | —"
    fees, slip, net = ([D(str(t[k])) for t in trades] for k in ("fees", "slippage", "net"))
    wins = [x for x in net if x > 0]
    loss = -sum(x for x in net if x < 0)
    pf = f"{sum(wins)/loss:.3f}" if loss else "—"
    peak = total = dd = D(0)
    for value in net:
        total += value
        peak = max(peak, total)
        dd = max(dd, peak-total)
    delay = sum(t["delay"] for t in trades)/len(trades)
    return (f"{len(wins)/len(net):.1%} | {pf} | {total:,.2f} | {dd:,.2f} | {sum(fees):,.2f} | "
            f"{sum(slip):,.2f} | {total-sum(slip):,.2f} | {delay:.0f}s")


def report(root, stamp):
    today = stamp.date().isoformat()
    calendar = list(p.sessions())
    due = [d for d in calendar if d < today or (d == today and stamp.time() >= dt.time(12, 10))]
    remaining = len(calendar)-len(due)
    books = {v: {} for v in VERSIONS}
    gaps = defaultdict(list)
    errors = (KeyError, ValueError, TypeError, ArithmeticError, OSError, OverflowError)
    for v, book in books.items():
        try:
            days = read(root / f"v{v}.jsonl")
        except errors:
            gaps["journal unavailable or invalid"].append(v)
            continue
        for day in due:
            try:
                book[day] = assess(v, day, days[day])
            except errors as error:
                why = str(error) if type(error) is ValueError and len(str(error)) < 30 else "invalid record"
                gaps[f"{day} · {why}"].append(v)
    common = [day for day in due if all(day in book for book in books.values())]
    monday = stamp.date()-dt.timedelta(days=stamp.weekday())
    week = [d for d in due if monday.isoformat() <= d]
    lines = ["# SPY forward paper review", "",
             f"Updated {stamp:%Y-%m-%d %H:%M} ET · {p.START} through {p.END} · {len(due)} sessions due · {remaining} remaining.",
             "", "**Simulations only.** No broker executions. Probes and backtests never count. "
             "Each version trades independently on the same ETF. Do not add profits across versions.",
             "", "## Session checks", ""]
    lines.extend([f"- {key} · "+", ".join(f"V{v}" for v in vs) for key, vs in gaps.items()]
                 or ["No sessions due yet." if not due else "All due sessions accounted for."])
    for title, dates in [("All completed sessions", due), ("Shared sessions only", common), ("This week", week)]:
        lines += ["", f"## {title} · {len(dates)} scheduled dates", "",
                  "| Journal | Valid days | Trades | Win rate | PF | Net $ | Max DD $ | Fees $ | Slip $ | Net at 2× slip $ | Avg delay |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for v, book in books.items():
            valid = [book[d] for d in dates if d in book]
            trades = [t for t in valid if t]
            ref = "main" if v == 19 else f"spy-v{v}-results"
            count = f"{len(trades)}/100" if dates is due else str(len(trades))
            lines.append(f"| [V{v}]({LINK}{ref}/spy-v{v}) | {len(valid)} | {count} | {stats(trades)} |")
    lines += ["", "## How to read the results", "",
              "100 closes per version is a review point, never a live-trading approval. At most one trade per remaining session. "
              "A completed flat day counts toward coverage only. Shared dates require all eight to finish. Missing days can bias results.",
              "", "Win rate and profit factor use net results. PF is total gains divided by total losses in absolute dollars. "
              "A dash means no trades or no losses for PF. Drawdown uses closed trades from a zero starting profit.",
              "", "The report checks the journal chain and recomputes charges using the [paper fee model]("+LINK+"main/spy-v19/notify.py). "
              "Slippage is already in the fills. Double slippage subtracts it once more with unchanged fills and exits. "
              "Delay is scheduled decision to entry market timestamp. Last sales cannot confirm executable prices or short availability."]
    failed = any(key.startswith("journal") or (due and key.startswith(due[-1])) for key in gaps)
    return "\n".join(lines)+"\n", failed


if __name__ == "__main__":
    root = Path(os.environ["RUNNER_TEMP"])
    page, gaps = report(root, p.now())
    (root/"review"/"README.md").write_text(page, encoding="utf-8")
    if gaps:
        (root/"review-gaps").touch()
