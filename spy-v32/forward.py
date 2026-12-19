import datetime as dt
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("paper31",ROOT/"spy-v31/forward.py")
v31 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v31)
prior = v31.prior
base, cloud, p, notify = prior.base, prior.cloud, prior.p, prior.notify
size, distance, original_costs = v31.size, v31.distance, notify.costs
NEW = ("Midday trend dip",)
v31.NEW += NEW
BRANCH = "spy-v32-results"
LINK = "https://github.com/ryanjaber1/trading/tree/spy-v32-results/spy-v32"


def additional(bars, f, slot):
    if slot != 165:
        return
    morning = [bars[m] for m in range(0,slot,5)]
    o,c = morning[0][0],morning[-1][3]
    spread = max(b[1] for b in morning)-min(b[2] for b in morning)
    if c < o*1.0025-1e-9 or c > morning[-2][0]*.9995+1e-9:
        return
    if not (f[5]<=-.5 or f[1]<=-.5 or f[3]>=1.25 or spread>=.01*o):
        return
    risk = int(c*.5+.5+1e-9)/100
    return dict(slot=slot,setup=NEW[0],side=1,reference=c,loss=risk,
                gain=int(c*.075+.5+1e-9)/100,deadline=270,shares=int(min(125/risk,95000/c)))


def decision(history, day, slot):
    if slot<=150:
        return v31.decision(history,day,slot)
    if day!="2026-12-24":
        return additional(history[day],base.prior.features(history,day),slot)


def costs(*args):
    bill = original_costs(*args)
    bill["gross_before_costs"] = round(bill["gross_before_costs"]+bill["slippage"],2)
    bill["slippage"] = round(2*bill["slippage"],2)
    return bill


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
    entry = round(quote["last"] + side*.02, 4)
    p.record("entry", entry=entry, **quote)
    for minute in range(start, order["deadline"]):
        quote, bars = p.receive(opening, minute+1, 1)
        candle = bars[day][minute]
        p.record("bar", minute=minute, candle=candle, **quote)
        gain = distance(order, entry, minute)
        result = base.prior.bracket(dict(order, gain=gain), entry, candle, minute == start)
        if result:
            reason, price = result
            if reason == "stop":
                price -= side*.01
            break
    else:
        reason, price = "time", quote["last"] - side*.02
    p.record("closed", reason=reason, entry=entry, exit=round(price, 4))


def metrics(values):
    total = peak = draw = 0
    for v in values:
        total += v
        peak = max(peak,total)
        draw = max(draw,peak-total)
    loss = -sum(v for v in values if v<0)
    pf = sum(v for v in values if v>0)/loss if loss else None
    return len(values),sum(v>0 for v in values)/max(1,len(values)),total,pf,draw


def finished():
    now = p.now()
    return now.date()>p.END or now.date()==p.END and now.hour*60+now.minute>=875


def verdict(rows,trades):
    if not finished():
        return "Pending through June 30, 2027. No early promotion."
    days = set(p.sessions())
    complete = [r["observed"][:10] for r in rows if r["event"] in cloud.FINISHED]
    added = [t["net"] for t in trades if t["setup"] in NEW]
    n,w,net,pf,dd = metrics([t["net"] for t in trades])
    b,bw,bnet,bpf,bdd = metrics([t["net"] for t in trades if t["setup"] not in NEW])
    info = f"V31 / V32 closed-trade drawdown ${bdd:.2f} / ${dd:.2f}. Added {len(added)} trades, ${sum(added):.2f} net."
    if (set(complete)!=days or len(complete)!=len(days) or any(r["event"]=="incomplete" for r in rows)
        or sum(r["event"]=="entry" for r in rows)!=n or min(n,b)<30 or len(added)<10 or pf is None or bpf is None):
        return "Unproven. Coverage, sample or losses insufficient. Archive. "+info
    if (net>max(bnet,0) and w>bw and pf>bpf and pf>=1.3 and dd<=bdd and sum(added)>max(added)):
        return "Paper improvement only. Review execution independently before any funding. "+info
    return "No qualifying improvement. Archive V32. "+info


def publish(event):
    rows, _ = cloud.history()
    trades = prior.audit(rows)
    cloud.summarize()
    page = cloud.PAGE.read_text(encoding="utf-8").replace("V19","V32").replace("spy-v19","spy-v32")
    page = page.replace("8:37","8:42").replace("2:17","2:42")
    page = page.replace("at least 60 seconds after the scheduled signal, typically about 80 seconds",
                        "120 to 165 seconds after the scheduled signal, typically about 140 seconds")
    page = page.replace("The Windows backup and historical replay use the earlier, narrower fee model.","")
    page = page.replace("$0.01 adverse", "$0.02 adverse")
    lines = ["## June 30, 2027 decision", "", verdict(rows,trades), "",
             "V31 signals take priority. When still flat at 12:15 ET, V32 checks a long pullback. "
             "Both use the same feed, two-cent adverse fills and modeled fees here. Separate V31 runs can differ. "
             "One position per day. Backup at 9:08 ET. No broker orders.", ""]
    for label in ("V31 signals","Added signals")+NEW:
        sample = [t for t in trades if (t["setup"] not in NEW if label=="V31 signals" else
                  t["setup"] in NEW if label=="Added signals" else t["setup"]==label)]
        lines.append(f"- {label} · "+(notify.stats(sample) if sample else "No closes"))
    lines += ["","| Day | Setup | Delay | Fees | Slip in fills | Net USD |","|---|---|---:|---:|---:|---:|"]
    for t in reversed(trades):
        lines.append(f'| {t["observed"][:10]} | {t["setup"]} | {t["delay"]:.0f}s | {t["fees"]:.2f} | {t["slippage"]:.2f} | {t["net"]:.2f} |')
    cloud.PAGE.write_bytes(page.replace("## Estimated costs","\n".join(lines)+"\n\n## Estimated costs").encode())
    for args in (["add","README.md","events.jsonl"],["commit","-m",f"SPY V32 paper {event} {cloud.RUN}"],
                 ["push","origin","HEAD:refs/heads/"+BRANCH]):
        if args[0]=="commit" and subprocess.run(["git","diff","--cached","--quiet"],cwd=cloud.HERE).returncode==0:
            return
        subprocess.run(["git",*args],cwd=cloud.HERE,check=True,timeout=20)


def alerts(rows):
    notices = list(notify.messages(rows,p.now(),list(p.sessions()),p.START,p.END))
    trades = prior.audit(rows)
    matched = [t for t in trades if t["setup"] not in NEW]
    added = len(trades)-len(matched)
    summary = (f"Same-feed V31 · {notify.stats(matched)}\n\nV32 · {notify.stats(trades)}\n\n"
               f"V32-only closes · {added}. Both include two-cent slippage on market and stop fills.")
    if finished():
        notices.append(("final","**SPY V32 final paper review**\n\n"+verdict(rows,trades)+"\n\n"+summary))
    elif len(matched)>=30 and added>=10:
        notices.append(("comparison-ready","**V32 comparison sample reached.** "
                        "Keep the rules frozen through June 30, 2027.\n\n"+summary))
    deliver(notices,trades)


def baseline_alert():
    cloud.BOOK = Path(os.environ["RUNNER_TEMP"])/"v31-events.jsonl"
    base.size = v31.size
    rows,_ = base.history()
    trades = prior.audit(rows)
    values = [round(t["net"]-t["slippage"],2) for t in trades]
    n,w,net,pf,dd = metrics(values)
    if n<30 and not finished():
        return
    days = set(p.sessions())
    complete = [r["observed"][:10] for r in rows if r["event"] in cloud.FINISHED]
    due = {d for d in days if d<p.now().date().isoformat() or
           (d==p.now().date().isoformat() and p.now().time()>=dt.time(14,17))}
    gaps = sorted(due-set(complete))
    factor = "undefined" if pf is None else f"{pf:.3f}"
    summary = (f"[V31 journal]({v31.LINK}) · {notify.stats(trades)}\n\n"
               f"Extra one-cent haircut on market and stop fills · {w:.2%} wins, PF {factor}, "
               f"net ${net:.2f}, closed drawdown ${dd:.2f}. Same fills assumed.\n\n"
               f"Complete sessions · {len(complete)}/{len(days)} planned. Missing so far · {', '.join(gaps) or 'none'}.")
    if not finished():
        key = "v31-minimum"
        title = "V31 reached 30 closed paper trades. Keep the rules frozen through June 30, 2027."
    else:
        key = "v31-final"
        if (set(complete)!=days or len(complete)!=len(days) or any(r["event"]=="incomplete" for r in rows)
            or sum(r["event"]=="entry" for r in rows)!=n or n<30 or pf is None):
            result = "Unproven. Coverage, sample or losses insufficient. Stop."
        elif pf>=1.3 and net>max(values) and net>=dd:
            result = "Eligible for broker paper testing only. Live profitability remains unverified."
        else:
            result = "Failed the stress test. Stop."
        title = "V31 final paper review. "+result
    deliver([(key,f"**{title}**\n\n{summary}")],trades)


def deliver(notices,trades):
    if not notices:
        return
    title = "SPY V32 paper notifications"
    thread = next((i for i in notify.bot_items("?state=all") if i["title"]==title and "pull_request" not in i),None)
    if thread is None:
        thread = notify.api("",dict(title=title,body=f"SPY paper experiment. [Journal]({LINK})"))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].strip().splitlines()[-1] for c in notify.bot_items(path+"?sort=created") if c.get("body","").strip()}
    trades = {t["observed"][:10]:t for t in trades}
    for key,body in notices:
        tag = f"<!-- spy-v32:{key} -->"
        if tag in sent:
            continue
        if key.startswith("trade-"):
            t = trades[key[6:]]
            body += f'\n\n{t["setup"]} · {t["delay"]:.0f}s from scheduled signal to simulated entry.'
        notify.api(path,dict(body=f"@ryanjaber1 {body.replace('V19','V32')}\n\n[Journal]({LINK})\n\n{tag}"))
        sent.add(tag)


def main(mode):
    if mode=="baseline":
        return baseline_alert()
    cloud.HERE = Path(os.environ["RUNNER_TEMP"]) / "results" / "spy-v32"
    cloud.HERE.mkdir(exist_ok=True)
    cloud.BOOK = cloud.HERE / "events.jsonl"
    cloud.BOOK.touch(exist_ok=True)
    cloud.PAGE = cloud.HERE / "README.md"
    prior.base.SLOTS = tuple(sorted(set(prior.base.SLOTS)|{150,165}))
    prior.base.size = size
    prior.decision, prior.distance = decision, distance
    cloud.history, cloud.record, cloud.publish = prior.base.history, prior.base.record, publish
    p.monitor = monitor
    cloud.costs = notify.costs = costs
    rows, _ = cloud.history()
    prior.audit(rows)
    if mode=="alerts":
        return alerts(rows)
    if mode=="refresh":
        return publish(mode)
    if mode=="verify":
        return
    cloud.main(mode)


if __name__=="__main__":
    main(sys.argv[1])
