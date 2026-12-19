import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("prior30",ROOT/"spy-v30/forward.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
cloud, p, notify = prior.cloud, prior.p, prior.notify
original_size = prior.base.size
original_decision = prior.decision
original_distance = prior.distance
NEW = ("Light volume dip","Noon pause","Noon retracement")
BRANCH = "spy-v31-results"
LINK = "https://github.com/ryanjaber1/trading/tree/spy-v31-results/spy-v31"


def additional(bars, features, slot):
    if slot not in (110,150):
        return
    if any(m not in bars for m in range(0,slot,5)):
        raise ValueError("Incomplete morning")
    c = bars[slot-5][3]
    fast = 100*(c/bars[slot-10][0]-1)
    slow = 100*(c/bars[slot-30][0]-1)
    trend = 100*(c/bars[0][0]-1)
    light = features[2]<.8
    if slot==110:
        if not (light and slow>=.10-1e-9 and fast<0):
            return
        name = NEW[0]
    elif features[5]<=-.5 and trend<=-.10+1e-9 and abs(fast)<.05-1e-9:
        name = NEW[1]
    elif features[5]>=.5 and trend>=.25-1e-9 and fast<=-.05+1e-9:
        name = NEW[2]
    else:
        return
    risk = int(c*.5+.5+1e-9)/100
    return dict(slot=slot, setup=name, side=1, reference=c,
                loss=risk, gain=int(c*.075+.5+1e-9)/100, deadline=270, shares=int(min(125/risk,95000/c)))


def decision(history, date, slot):
    order = original_decision(history,date,slot) if slot<=110 else None
    if order or slot not in (110,150) or date=="2026-12-24":
        return order
    return additional(history[date],prior.base.prior.features(history,date),slot)


def size(order, entry):
    if order["setup"] in NEW:
        return min(order["shares"],int(95000/entry))
    return original_size(order,entry)


def distance(order, entry, minute):
    if order["setup"] not in NEW:
        return original_distance(order,entry,minute)
    cents = 2+100/order["shares"]
    if minute<order["slot"]+20:
        moved = order["side"]*(entry-order["reference"])
        cents = max(cents,order["reference"]*.04,100*(order["gain"]+.01-moved))
    return int(cents+.5+1e-9)/100


def publish(event):
    rows, _ = cloud.history()
    trades = prior.audit(rows)
    cloud.summarize()
    page = cloud.PAGE.read_text(encoding="utf-8").replace("V19","V31").replace("spy-v19","spy-v31")
    page = page.replace("8:37","8:45").replace("2:17","2:45")
    page = page.replace("at least 60 seconds after the scheduled signal, typically about 80 seconds",
                        "120 to 165 seconds after the scheduled signal, typically about 140 seconds")
    page = page.replace("The Windows backup and historical replay use the earlier, narrower fee model.","")
    lines = ["## How much do the added trades contribute?", "",
             "The [V30 signal](https://github.com/ryanjaber1/trading/tree/spy-v30-results/spy-v30) has priority. "
             "Only when it stays flat, V31 checks extra SPY setups at 11:20 and noon ET. One trade per day. "
             "New trades use $125 planned price risk, a 0.50% stop and a 0.075% base target. "
             "They tighten the target after twenty minutes and exit by 2 p.m. Only the added long setups skip the December 24 early close. The backup starts at 9:04 a.m. "
             "The final selection used historical results through October 2026. Check for incomplete sessions after 2:05 p.m. Same-run V30 signals use this runner's own quotes. "
             "A separately scheduled V30 can receive different prices. No orders are sent.",""]
    for label in ("V30 signals","Added signals")+NEW:
        sample = [t for t in trades if (t["setup"] not in NEW if label=="V30 signals" else
                  t["setup"] in NEW if label=="Added signals" else t["setup"]==label)]
        lines.append(f"- {label} · "+(notify.stats(sample) if sample else "No closes"))
    lines += ["","| Day | Setup | Delay | Fees | Slip in fills | Net USD |","|---|---|---:|---:|---:|---:|"]
    for t in reversed(trades):
        lines.append(f'| {t["observed"][:10]} | {t["setup"]} | {t["delay"]:.0f}s | {t["fees"]:.2f} | {t["slippage"]:.2f} | {t["net"]:.2f} |')
    cloud.PAGE.write_bytes(page.replace("## Estimated costs","\n".join(lines)+"\n\n## Estimated costs").encode())
    for args in (["add","README.md","events.jsonl"],["commit","-m",f"SPY V31 paper {event} {cloud.RUN}"],
                 ["push","origin","HEAD:refs/heads/"+BRANCH]):
        if args[0]=="commit" and subprocess.run(["git","diff","--cached","--quiet"],cwd=cloud.HERE).returncode==0:
            return
        subprocess.run(["git",*args],cwd=cloud.HERE,check=True,timeout=20)


def alerts(rows):
    notices = list(notify.messages(rows,p.now(),list(p.sessions()),p.START,p.END))
    if not notices:
        return
    title = "SPY V31 paper notifications"
    thread = next((i for i in notify.bot_items("?state=all") if i["title"]==title and "pull_request" not in i),None)
    if thread is None:
        thread = notify.api("",dict(title=title,body=f"SPY paper experiment. [Journal]({LINK})"))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].strip().splitlines()[-1] for c in notify.bot_items(path+"?sort=created") if c.get("body","").strip()}
    trades = {t["observed"][:10]:t for t in prior.audit(rows)}
    for key,body in notices:
        tag = f"<!-- spy-v31:{key} -->"
        if tag in sent:
            continue
        if key.startswith("trade-"):
            t = trades[key[6:]]
            body += f'\n\n{t["setup"]} · {t["delay"]:.0f}s from scheduled signal to simulated entry.'
        notify.api(path,dict(body=f"@ryanjaber1 {body.replace('V19','V31')}\n\n[Journal]({LINK})\n\n{tag}"))
        sent.add(tag)


def main(mode):
    cloud.HERE = Path(os.environ["RUNNER_TEMP"]) / "results" / "spy-v31"
    cloud.HERE.mkdir(exist_ok=True)
    cloud.BOOK = cloud.HERE / "events.jsonl"
    cloud.BOOK.touch(exist_ok=True)
    cloud.PAGE = cloud.HERE / "README.md"
    prior.base.SLOTS = tuple(sorted(set(prior.base.SLOTS)|{150}))
    prior.base.size = size
    prior.decision, prior.distance = decision, distance
    cloud.history, cloud.record, cloud.publish = prior.base.history, prior.base.record, publish
    p.monitor = prior.monitor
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
