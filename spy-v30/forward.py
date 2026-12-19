import datetime as dt
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("paper28", HERE.parent / "spy-v28/forward.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
cloud, p, notify = base.cloud, base.p, base.notify
NEW = ("Weekly pullback",)
base.EXTRAS += NEW
BRANCH = "spy-v30-results"
LINK = "https://github.com/ryanjaber1/trading/tree/spy-v30-results/spy-v30"


def additional(bars, features):
    if any(m not in bars for m in range(0, 110, 5)):
        raise ValueError("Incomplete morning")
    c = bars[105][3]
    if not (features[6] >= 1 and c <= bars[80][0]*.999 + 1e-9 and c > bars[100][0]):
        return
    risk = int(c*.5+.5+1e-9)/100
    return dict(slot=110, side=-1, setup=NEW[0], reference=c, span=features[8], deadline=150,
                loss=risk, gain=int(c*.075+.5+1e-9)/100, shares=int(min(125/risk, 95000/c)))


def decision(history, date, slot):
    order = base.live_decision(history, date, slot)
    if order or slot != 110:
        return order
    return additional(history[date], base.prior.features(history, date))


def distance(order, entry, minute):
    if order["setup"] in NEW and minute >= 120:
        minute = 130
    return base.distance(order, entry, minute)


def monitor(opening):
    day = opening.date().isoformat()
    history = {}
    for slot in base.SLOTS:
        quote, bars = p.receive(opening, slot, 5)
        if not history:
            dates = sorted(d for d in bars if d < day)[-30:]
            if len(dates) != 30 or any(0 not in bars[d] for d in dates):
                raise ValueError("Missing warmup")
            history = {d: {i: b for i, b in bars[d].items() if i in (0, 385)} for d in dates}
            p.record("history", sessions=history)
            history[day] = {}
        fresh = {m: b for m, b in bars[day].items() if m < slot and m not in history[day]}
        history[day].update(fresh)
        order = decision(history, day, slot)
        if p.now() >= opening + dt.timedelta(minutes=slot+1):
            raise ValueError("Signal too late")
        logged = p.record("signal" if order else "pass", slot=slot, order=order, bars=fresh, **quote)
        if order:
            break
    else:
        p.record("flat")
        return
    start = slot+2
    quote, _ = p.receive(opening, start, 1)
    market = dt.datetime.fromisoformat(quote["market"])
    if market < opening + dt.timedelta(minutes=start) or quote["market"] <= logged["observed"]:
        raise ValueError("Premature entry")
    side = order["side"]
    entry = round(quote["last"] + side*.01, 4)
    p.record("entry", entry=entry, **quote)
    for minute in range(start, order["deadline"]):
        quote, bars = p.receive(opening, minute+1, 1)
        candle = bars[day][minute]
        p.record("bar", minute=minute, candle=candle, **quote)
        gain = distance(order, entry, minute)
        result = base.prior.bracket(dict(order, gain=gain), entry, candle, minute == start)
        if result:
            reason, price = result
            break
    else:
        reason, price = "time", quote["last"] - side*.01
    p.record("closed", reason=reason, entry=entry, exit=round(price, 4))


def audit(rows):
    seen = set()
    trades = []
    active = None
    for r in rows:
        day = r["observed"][:10]
        if r["event"] == "signal":
            if day in seen:
                raise ValueError("Duplicate signal")
            seen.add(day)
            active, fill = r, None
        if r["event"] == "entry":
            if not active or fill or r["run"] != active["run"] or active["observed"][:10] != day:
                raise ValueError("Unmatched entry")
            start = dt.datetime.fromisoformat(day+"T09:30").replace(tzinfo=p.sf.NY)
            delay = (dt.datetime.fromisoformat(r["market"])-start).total_seconds()-60*active["slot"]
            if not 120 <= delay <= 165 or r["market"] <= active["observed"]:
                raise ValueError("Entry outside the forward window")
            fill = r
        if r["event"] == "closed":
            if not active or not fill or r["run"] != fill["run"] or r["entry"] != fill["entry"] or day != fill["observed"][:10]:
                raise ValueError("Unmatched close")
            bill = notify.costs(fill["order"], r["entry"], r["exit"], r["reason"], day)
            if any(r[k] != v for k,v in bill.items()):
                raise ValueError("Cost mismatch")
            trades.append(dict(r, setup=fill["order"]["setup"], delay=delay))
            active = None
    return trades


def publish(event):
    rows, _ = cloud.history()
    trades = audit(rows)
    cloud.summarize()
    page = cloud.PAGE.read_text(encoding="utf-8").replace("V19","V30").replace("spy-v19","spy-v30")
    page = page.replace("8:37", "8:29").replace("2:17", "2:29")
    page = page.replace("at least 60 seconds after the scheduled signal, typically about 80 seconds",
                        "120 to 165 seconds after the scheduled signal, typically about 140 seconds")
    lines = ["## V30 forward experiment", "",
             "V28 gets priority. After a morning without a signal, V30 can enter at 11:20 ET plus the delay. "
             "Weekly pullback shorts a ten-minute bounce during a thirty-minute drop of at least 0.10% when the previous five sessions gained at least 1%. "
             "This setup starts with $125 planned risk, a 0.50% stop and a 0.075% base target. "
             "The target tightens at 11:30. One trade per day. The backup start is 9:11 ET. "
             "This rule was selected after seeing 2024–2026 simulations. Only new forward observations count here.",
             "", "The [V28 trial](https://github.com/ryanjaber1/trading/tree/spy-v28-results/spy-v28) uses a shorter delay. "
             "Quote timing and data gaps can also change performance. Paper only. No live orders.", ""]
    for name in NEW + ("V28 signals",):
        group = [t for t in trades if (t["setup"] == name if name in NEW else t["setup"] not in NEW)]
        lines.append(f"- {name} · "+(notify.stats(group) if group else "No closes"))
    lines += ["", "| Date ET | Setup | Entry delay | Estimated fees | Slippage included | Net USD |",
              "|---|---|---:|---:|---:|---:|"]
    for t in reversed(trades):
        lines.append(f'| {t["observed"][:10]} | {t["setup"]} | {t["delay"]:.0f}s | {t["fees"]:.2f} | {t["slippage"]:.2f} | {t["net"]:.2f} |')
    cloud.PAGE.write_bytes(page.replace("## Estimated costs", "\n".join(lines)+"\n\n## Estimated costs").encode())
    for args in (["add","README.md","events.jsonl"],["commit","-m",f"SPY V30 paper {event} {cloud.RUN}"],
                 ["push","origin","HEAD:refs/heads/"+BRANCH]):
        if args[0]=="commit" and subprocess.run(["git","diff","--cached","--quiet"],cwd=cloud.HERE).returncode==0:
            return
        subprocess.run(["git",*args],cwd=cloud.HERE,check=True,timeout=20)


def alerts(rows):
    notices = list(notify.messages(rows,p.now(),list(p.sessions()),p.START,p.END))
    if not notices:
        return
    title = "SPY V30 paper notifications"
    thread = next((i for i in notify.bot_items("?state=all") if i["title"]==title and "pull_request" not in i),None)
    if thread is None:
        thread = notify.api("",dict(title=title,body=f"Paper only. [Journal]({LINK})"))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].strip().splitlines()[-1] for c in notify.bot_items(path+"?sort=created") if c.get("body","").strip()}
    for key,body in notices:
        tag = f"<!-- spy-v30:{key} -->"
        if tag not in sent:
            notify.api(path,dict(body=f"@ryanjaber1 {body.replace('V19','V30')}\n\n[Journal]({LINK})\n\n{tag}"))
            sent.add(tag)


def main(mode):
    for module,sha in [(base,"9163a4214062ac7a3e1e66a2c6cb2c49dbe7167c079457f5c12418f7fa4b1286"),
                       (base.prior,"f4e699955398d66257c3fd9513c3055ac7b10fe55eaa328dbcbcba0465f53136"),
                       (cloud,"603df86a9d042458c58a4be84bc9a615fcd04348812899807a9e740f7660317d"),
                       (notify,"8ed3adf7d29b7b67576618f91a3c533761438cba817f91e7fc72549613ebeb7b")]:
        if p.digest(Path(module.__file__).read_bytes())!=sha:
            raise ValueError("Frozen dependency changed")
    cloud.HERE = Path(os.environ["RUNNER_TEMP"]) / "results" / "spy-v30"
    cloud.HERE.mkdir(exist_ok=True)
    cloud.BOOK = cloud.HERE / "events.jsonl"
    cloud.BOOK.touch(exist_ok=True)
    cloud.PAGE = cloud.HERE / "README.md"
    cloud.history, cloud.record, cloud.publish = base.history, base.record, publish
    p.monitor = monitor
    rows, _ = cloud.history()
    audit(rows)
    if mode=="alerts":
        return alerts(rows)
    if mode=="refresh":
        return publish(mode)
    if mode=="verify":
        return
    cloud.main(mode)


if __name__=="__main__":
    main(sys.argv[1])
