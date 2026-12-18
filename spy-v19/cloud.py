import json
import os
from pathlib import Path
import subprocess
import sys

import V19Paper as p

HERE = Path(__file__).resolve().parent
BOOK = HERE / "events.jsonl"
PAGE = HERE / "README.md"
RUN = os.getenv("GITHUB_RUN_ID", "local")
RECORDER = "58c104ad27360d69bc5a0cb0b95c18d350aa388ca59f7008ca219d4ca16b9d3a"
FINISHED = {"flat", "closed"}


def history():
    prev = ""
    rows = []
    for line in BOOK.read_bytes().splitlines(keepends=True):
        row = json.loads(line)
        if row["previous"] != prev:
            raise ValueError("Journal mismatch")
        prev = p.digest(line)
        rows.append(row)
    return rows, prev


def summarize():
    rows, checksum = history()
    today = p.now()
    groups = {}
    for row in rows:
        if row["event"] not in ("probe", "probe_failed"):
            groups.setdefault(row["observed"][:10], []).append(row)
    due = [date for date in p.sessions() if date < today.date().isoformat() or
           (date == today.date().isoformat() and today.hour*60+today.minute >= 725)]
    missing = [d for d in due if d not in groups or groups[d][-1]["event"] not in FINISHED]
    trades = [r["net"] for r in rows if r["event"] == "closed"]
    gain = sum(x for x in trades if x > 0)
    loss = -sum(x for x in trades if x < 0)
    pf = f"{gain/loss:.3f}" if loss else "undefined"
    net = f"${sum(trades):,.2f}" if trades else "pending"
    rate = f"{100*sum(x>0 for x in trades)/len(trades):.2f}%" if trades else "pending"
    signals = sum(r["event"] == "signal" for r in rows)
    latest = rows[-1]["event"] if rows else "waiting for first runner"
    last = rows[-1]["observed"] if rows else "pending"
    lines = [f"""# SPY V19 · cloud paper test

**{len(trades)} closed · {signals} signals · {net} net · {rate} wins · {pf} profit factor**

Last recorded event **{latest}** at {last} Eastern. [Runs](https://github.com/ryanjaber1/trading/actions/workflows/spy-v19-paper.yml) · [Journal](events.jsonl)

{len(due)-len(missing)} of {len(due)} due sessions complete as of this update. Missing or incomplete dates include {', '.join(missing) or 'none so far'}. Check the last timestamp against the latest session. An offline runner cannot update this page until another run starts.

## Fixed protocol

December 21, 2026 through June 30, 2027. Weekdays on the [NYSE calendar](https://www.nyse.com/markets/hours-calendars), excluding December 28 because the prior early close lacks a 3:55 p.m. candle. The workflow requests an 8:37 a.m. New York start. [GitHub schedules can be delayed or skipped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The first check is at 9:35. Missed observations stay missing. No backfill or mixing with Windows results.

The frozen V19 Python rules evaluate closed five-minute SPY candles. At most one signal per day. Each signal must be published before entry. Simulated entries use a fresh Yahoo last sale at least 60 seconds after the scheduled signal, typically about 80 seconds. The recorder rejects timestamps older than 25 seconds and observations over 45 seconds late. Minute stops take priority. The partial entry minute permits a stop using the entire range and requires the close to trade through a target. Later targets require a one-cent trade-through. Market, timed and stop fills include $0.01 adverse slippage per share. Commission is $0.0035 a share each way with a $0.35 minimum per order, plus $20.60 per million sold rounded up to cents.

Public records omit raw candle history. Each observation includes a digest of its inputs. The hash chain and run links help audit sequence. They cannot certify the feed or prove a broker fill. No orders, account connection, or real funds. Spreads, borrow, rejected orders and taxes can change results. [Simulation limitations](https://docs.alpaca.markets/docs/paper-trading). V19 was tuned on historical data. Evaluate after the entire window. Any missing session or fewer than 30 completed trades leaves the pilot inconclusive. A positive sample does not guarantee future gains.

Journal SHA-256 `{checksum or 'pending'}`

| Session ET | Last event | Direction | Shares | Entry | Exit | Costs | Net | Detail | Run |
|---|---|---|---:|---:|---:|---:|---:|---|---|"""]
    for day, group in sorted(groups.items(), reverse=True):
        end = group[-1]
        order = next((r["order"] for r in group if r["event"] == "signal"), {})
        side = {1:"Long", -1:"Short"}.get(order.get("side"), "")
        entry = next((r["entry"] for r in group if r["event"] == "entry"), "")
        link = "https://github.com/ryanjaber1/trading/actions/runs/" + end["run"]
        lines.append(f'| {day} | {end["event"]} | {side} | {order.get("shares","")} | {entry} | {end.get("exit","")} | {end.get("fees","")} | {end.get("net","")} | {end.get("reason","")} | [log]({link}) |')
    PAGE.write_bytes(("\n".join(lines)+"\n").encode())


def publish(event):
    summarize()
    for args in (["add", "events.jsonl", "README.md"],
                 ["commit", "-m", f"SPY paper test · {event} · {RUN}"],
                 ["push", "origin", "HEAD:main"]):
        subprocess.run(["git", *args], cwd=HERE, check=True, timeout=15)


def record(kind, **data):
    global previous
    row = dict(event=kind, observed=p.now().isoformat(), run=RUN, previous=previous,
               inputs=p.digest(p.encode(data)))
    for key in ("market","received","order","slot","entry","minute","reason","exit","fees","net","intervals"):
        if key in data:
            row[key] = data[key]
    line = p.encode(row)+b"\n"
    with BOOK.open("ab") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())
    previous = p.digest(line)
    if kind in ("start","signal","entry","closed","flat","incomplete","probe","probe_failed"):
        print(row["observed"], kind, previous, flush=True)
        publish(kind)
    return row


def main(mode):
    global previous
    rows, previous = history()
    if p.digest(p.ROOT.read_bytes()) != RECORDER or p.digest(Path(p.sf.__file__).read_bytes()) != p.RULES:
        raise ValueError("Frozen files changed")
    if mode == "report":
        return summarize()
    if mode == "probe":
        try:
            intervals = {}
            for interval in (5, 1):
                quote, bars = p.fetch(interval)
                if len(bars) < (31 if interval == 5 else 1):
                    raise ValueError("Feed has insufficient history")
                intervals[interval] = quote["market"]
        except Exception as exc:
            record("probe_failed", reason=str(exc)[:120])
            raise
        return record("probe", intervals=intervals)
    if mode != "schedule":
        raise ValueError(mode)
    stamp = p.now()
    date = stamp.date().isoformat()
    if date not in p.sessions():
        return
    if any(r["event"] == "start" and r["observed"][:10] == date for r in rows):
        return
    opening = stamp.replace(hour=9, minute=30, second=0, microsecond=0)
    p.record = record
    record("start")
    try:
        p.monitor(opening)
    except subprocess.SubprocessError:
        raise
    except Exception as exc:
        record("incomplete", reason=str(exc)[:120])
        raise


if __name__ == "__main__":
    main(sys.argv[1])
