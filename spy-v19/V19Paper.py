import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import urllib.request

import SessionFlow as sf

ROOT = Path(__file__).resolve()
LOG = ROOT.with_suffix(".jsonl")
REPORT = ROOT.with_suffix(".md")
START = dt.date(2026, 12, 21)
END = dt.date(2027, 6, 30)
HOLIDAYS = set("2026-12-25 2027-01-01 2027-01-18 2027-02-15 2027-03-26 2027-05-31 2027-06-18".split())
SLOTS = (5, 15, 30, 45, 60, 75, 90, 105)
RULES = "391f7373f50ec166455695fcd4fbd4311ab86e947a01ace22eaee7669743828e"


def now():
    return dt.datetime.now(sf.NY)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def events():
    previous = ""
    if LOG.exists():
        with LOG.open("rb") as f:
            for line in f:
                item = json.loads(line)
                if item["previous"] != previous:
                    raise ValueError("Broken journal sequence")
                previous = digest(line)
                yield item, previous


def record(kind, **fields):
    global tail
    row = dict(event=kind, observed=now().isoformat(), previous=tail, **fields)
    line = encode(row) + b"\n"
    with LOG.open("ab") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())
    tail = digest(line)
    return row


def fetch(interval):
    url = sf.URL if interval == 5 else sf.URL.replace("5m&range=60d", "1m&range=1d")
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=10) as response:
        data = json.load(response)["chart"]["result"][0]
    received = now()
    meta = data["meta"]
    if (meta["symbol"], meta["currency"], meta["dataGranularity"]) != ("SPY", "USD", f"{interval}m"):
        raise ValueError("Unexpected feed")
    stamp = dt.datetime.fromtimestamp(meta["regularMarketTime"], sf.NY)
    price = float(meta["regularMarketPrice"])
    if not 0 < price < 100000:
        raise ValueError("Invalid last price")
    bars = {}
    q = data["indicators"]["quote"][0]
    for i, t in enumerate(data["timestamp"]):
        clock = dt.datetime.fromtimestamp(t, sf.NY)
        m = clock.hour * 60 + clock.minute - 570
        if clock.second or m % interval or not 0 <= m < 390 or t + interval*60 > stamp.timestamp():
            continue
        values = [q[k][i] for k in ("open", "high", "low", "close", "volume")]
        if all(x and math.isfinite(x) and x > 0 for x in values):
            o, h, l, c, v = values
            if l <= min(o, c) <= max(o, c) <= h:
                bars.setdefault(clock.date().isoformat(), {})[m] = [round(x, 4) for x in values]
    return dict(received=received.isoformat(), market=stamp.isoformat(), last=price), bars


def timely(quote, due):
    market, seen = (dt.datetime.fromisoformat(quote[k]) for k in ("market", "received"))
    if not (due <= market <= seen <= due + dt.timedelta(seconds=45) and (seen-market).total_seconds() <= 25):
        raise ValueError("Stale, early or late quote")


def decision(history, date, slot):
    bars = history[date]
    if any(i not in bars for i in range(0, slot, 5)):
        raise ValueError("Missing decision candle")
    sample = dict(history)
    sample[date] = {i: bars[i] for i in range(0, slot, 5)}
    row = sf.snapshot(sample, now(), adaptive=True, v19=True)["rows"][-1]
    if row["date"] != date:
        return None
    if row["status"] in ("Building volume history", "Prior close unavailable", "Opening bar unavailable"):
        raise ValueError(row["status"])
    if "qty" not in row:
        return None
    if "fill" in row or row["setup"] != f"{(570+slot)//60:02d}:{(570+slot)%60:02d}":
        raise ValueError("Earlier signal missed")
    side = 1 if row["status"] == "Paper long signal" else -1
    early = slot == 5 and (side < 0 or "floor" in row)
    return dict(slot=slot, side=side, shares=row["qty"], loss=row["loss"], gain=row["gain"],
                deadline=90 if early else 150, setup=row.get("pattern", row["setup"]))


def bracket(order, entry, candle, first):
    o, high, low, close, _ = candle
    side = order["side"]
    stop = entry - side * order["loss"]
    target = entry + side * order["gain"]
    if (low <= stop+1e-9 if side == 1 else high >= stop-1e-9):
        return "stop", entry + side * (min(-order["loss"], (o-entry)*side)-.01)
    best = close if first else high if side == 1 else low
    if (best-target)*side >= .01-1e-9:
        return "target", target
    return None


def settle(order, entry, exit_price):
    qty = order["shares"]
    sold = exit_price if order["side"] == 1 else entry
    commission = 2 * max(.35, .0035*qty) + math.ceil(sold*qty*.00206-1e-9)/100
    return dict(fees=round(commission, 5), net=round((exit_price-entry)*qty*order["side"]-commission, 6))


def receive(opening, minute, interval):
    due = opening + dt.timedelta(minutes=minute)
    time.sleep(max(0, due.timestamp()+20-time.time()))
    if now() > due + dt.timedelta(seconds=45):
        raise ValueError("Missed observation window")
    quote, bars = fetch(interval)
    timely(quote, due)
    return quote, bars


def monitor(opening):
    date = opening.date().isoformat()
    history = {}
    for slot in SLOTS:
        quote, bars = receive(opening, slot, 5)
        if not history:
            dates = sorted(d for d in bars if d < date)[-30:]
            if len(dates) != 30 or any(0 not in bars[d] for d in dates):
                raise ValueError("Incomplete warmup")
            history = {d: {i: b for i, b in bars[d].items() if i in (0, 385)} for d in dates}
            record("history", sessions=history)
            history[date] = {}
        fresh = {m: b for m, b in bars[date].items() if m < slot and m not in history[date]}
        history[date].update(fresh)
        order = decision(history, date, slot)
        if now() >= opening + dt.timedelta(minutes=slot+1):
            raise ValueError("Decision missed entry cutoff")
        logged = record("signal" if order else "pass", slot=slot, order=order, bars=fresh, **quote)
        if order:
            break
    else:
        record("flat")
        return
    start = slot + 1
    quote, _ = receive(opening, start, 1)
    if quote["market"] <= logged["observed"]:
        raise ValueError("Price preceded signal")
    entry = round(quote["last"] + order["side"]*.01, 4)
    record("entry", entry=entry, **quote)
    for m in range(start, order["deadline"]):
        quote, bars = receive(opening, m+1, 1)
        candle = bars[date][m]
        record("bar", minute=m, candle=candle, **quote)
        result = bracket(order, entry, candle, m == start)
        if result:
            reason, price = result
            break
    else:
        reason, price = "time", quote["last"] - order["side"]*.01
    record("closed", reason=reason, entry=entry, exit=round(price, 4), **settle(order, entry, price))



def sessions():
    for i in range((END-START).days+1):
        day = START + dt.timedelta(days=i)
        if day.weekday() < 5 and day.isoformat() not in HOLIDAYS and day.isoformat() != "2026-12-28":
            yield day.isoformat()


def report():
    stamp = now()
    by_date = {}
    last_check = "pending"
    for row, checksum in events():
        if row["event"] == "probe":
            last_check = f'{row["received"]} · market timestamp {row["market"]}'
        date = row["observed"][:10]
        if row["event"] not in ("probe", "registered", "ready"):
            by_date.setdefault(date, []).append(row)
    due = [d for d in sessions() if d < stamp.date().isoformat() or d == stamp.date().isoformat() and stamp.hour*60+stamp.minute >= 725]
    missing = [d for d in due if d not in by_date or by_date[d][-1]["event"] not in ("flat", "closed")]
    rows = [r for group in by_date.values() for r in group]
    trades = [r["net"] for r in rows if r["event"] == "closed"]
    wins = [x for x in trades if x > 0]
    losses = -sum(x for x in trades if x < 0)
    rate = f"{100*len(wins)/len(trades):.2f}%" if trades else "pending"
    pf = f"{sum(wins)/losses:.3f}" if losses else "undefined"
    net = f"${sum(trades):,.2f}" if trades else "pending"
    signals = sum(r["event"] == "signal" for r in rows)
    lines = [f"""# SPY V19 · prospective paper test

Updated {stamp.isoformat(timespec='seconds')} · Eastern time

**{len(trades)} closed paper trades · {signals} signals · {net} net · {rate} wins · {pf} profit factor**

{len(due)-len(missing)} of {len(due)} due sessions complete. Missing or incomplete dates include {', '.join(missing) or 'none so far'}.
Last feed probe recorded at {last_check}.

## What counts

Frozen on December 18, 2026. Observe December 21, 2026 through June 30, 2027 on [NYSE trading days](https://www.nyse.com/markets/hours-calendars). December 28 is ineligible because the December 24 early close leaves no prior 3:55 p.m. bar. No orders, broker connection or historical fills. This is a local simulation with public Yahoo SPY data. A profitable simulation cannot establish actual execution quality or future returns. [Paper trading limitations](https://docs.alpaca.markets/docs/paper-trading).

Historical timing check kept separate from this scorecard. Using only candles available at each decision, the recorder reproduced the 747 newer and 553 older signals from the full five-minute Python replay with identical side and sizing. The original one-minute archive produced 569 older trades. The five-minute feed missed 16 and differed on two results. Historical agreement cannot verify live fills.

The first observed five-minute candles stay fixed. Decisions use closed candles only. The journal saves each signal before looking for an entry. Entry uses a fresh last sale at least one minute after the scheduled signal, normally about 80 seconds after it. Quotes older than 25 seconds or received over 45 seconds past the observation minute invalidate the session. Stops take priority. During the partial entry minute a stop can count from the whole range, while a target requires the close to trade through. Later minutes require a one-cent trade-through. Timed exits use a fresh last sale. Last sales do not establish executable bids, offers or borrow availability.

Assume adverse $0.01/share on entries, stops and timed exits, $0.0035/share each way with a $0.35 order minimum and $20.60 per million sold, rounding the sell charge up to cents. Actual charges and spreads vary. No borrow charges modeled.

Assess only after the full window. Report missing sessions, unresolved positions and all losses. Any missing coverage or fewer than 30 completed trades leaves this pilot inconclusive. Positive net and profit factor above one describe only this sample. No automatic promotion to real money.

## Local operation

Keep Windows signed in, awake and online from 9:34 a.m. to 12:05 p.m. Eastern. The local task is named SessionFlow-V19-Paper. Disable it in Task Scheduler to stop future runs. Run `python outputs/V19Paper.py --report` from the workspace to check missed dates. No backfill. The journal links events with SHA-256 to expose accidental changes. It has no independent timestamp authority.

Rules SHA-256 `{RULES}`  
Recorder SHA-256 `{digest(ROOT.read_bytes())}`  
Latest journal SHA-256 `{tail}`

| Date | Last event | Side | Entry | Exit | Net | Detail |
|---|---|---|---:|---:|---:|---|"""]
    for date, group in sorted(by_date.items(), reverse=True):
        end = group[-1]
        order = next((r["order"] for r in group if r["event"] == "signal"), None)
        side = ("Long" if order["side"] == 1 else "Short") if order else ""
        entry = next((r["entry"] for r in group if r["event"] == "entry"), "")
        lines.append(f'| {date} | {end["event"]} | {side} | {entry} | {end.get("exit","")} | {end.get("net","")} | {end.get("reason","")} |')
    REPORT.write_text("\n".join(lines)+"\n", encoding="utf-8")


def main(mode):
    global tail
    tail = ""
    fingerprint = digest(ROOT.read_bytes())
    if digest(ROOT.with_name("SessionFlow.py").read_bytes()) != RULES:
        raise ValueError("V19 rules changed")
    previous = list(events())
    if previous:
        if previous[0][0].get("recorder") != fingerprint:
            raise ValueError("Recorder changed")
        tail = previous[-1][1]
    elif mode == "--init":
        record("registered", recorder=fingerprint, rules=RULES, first=str(START), last=str(END))
    else:
        raise ValueError("Missing registration")
    if mode == "--init":
        quote, bars = fetch(5)
        stamp = now()
        date = stamp.date().isoformat()
        timely(quote, stamp-dt.timedelta(seconds=25))
        dates = sorted(d for d in bars if d < date)[-30:]
        sample = {d: bars[d] for d in dates}
        sample[date] = bars[date]
        signal = None
        for slot in SLOTS:
            signal = decision(sample, date, slot)
            if signal:
                break
        record("probe", historical_signal=signal, **quote)
    elif mode == "--run":
        stamp = now()
        date = stamp.date().isoformat()
        if date in sessions() and not any(r["event"] == "start" and r["observed"][:10] == date for r, _ in previous):
            opening = stamp.replace(hour=9, minute=30, second=0, microsecond=0)
            record("start")
            try:
                monitor(opening)
            except Exception as error:
                record("incomplete", reason=str(error)[:180])
                raise
            finally:
                report()
            return
        if date > END.isoformat():
            return
        record("ready")
    elif mode != "--report":
        raise ValueError("Expected --run or --report")
    report()


if __name__ == "__main__":
    main(sys.argv[1])
