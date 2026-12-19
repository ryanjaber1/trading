import os
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent / "spy-v22"))
import forward as prior
from forward import p, cloud, notify, finished

raw_history = cloud.history
raw_record = cloud.record


def push(bars,f):
    if not (.25<=f[0]<.5 and f[4]>=.75):
        return
    hi = max(bars[i][1] for i in range(0,45,5))
    lo = min(bars[i][2] for i in range(0,45,5))
    c = bars[40][3]
    if c<lo+.75*(hi-lo)-1e-9:
        return
    risk = int(c*.5+.5+1e-9)/100
    return dict(slot=45,side=1,setup="Push",shares=int(min(125/risk,95000/c)),
                gain=int(c*.075+.5+1e-9)/100,loss=risk,deadline=150,reference=c)


EXTRAS = ("Gap fade","Drift buy","Grind","Stretch","Weak bounce","Gap dip","Heavy reversal")
SLOTS = tuple(sorted(set(p.SLOTS) | {85,100,110}))


def additional(bars,f,n):
    c = bars[n-5][3]
    if n==60 and f[6]<-1 and f[8]<.15 and bars[0][0]<=bars[0][3]<bars[0][0]*1.001-1e-9:
        name = "Calm"
    elif n==105 and f[3]>=1.25 and f[5]>=.5 and f[7]<-1:
        name = "Rebound"
    elif n==60 and f[6]<-1 and f[2]>=1.2 and c>bars[0][0] and c>=bars[50][3]*1.0005-1e-9:
        name = "Weak bounce"
    elif n==90 and f[5]>=.5 and f[2]>=1.2 and c<bars[0][0]*.9975-1e-9:
        name = "Heavy reversal"
    elif n==105 and f[0]>=.5 and f[2]<1 and c<bars[95][3]*.9995-1e-9:
        name = "Gap dip"
    elif n==15 and .25<=f[0]<.5 and f[6]>=1 and bars[0][3]<bars[0][0]*.999-1e-9:
        name = "Gap fade"
    elif n==85 and f[0]<-f[8] and f[3]<.75:
        candles = [bars[i] for i in range(0,n,5)]
        vw = sum((h+l+cl)*v for _,h,l,cl,v in candles)/(3*sum(b[4] for b in candles))
        if c>=vw*.999-1e-9:
            return
        name = "Drift buy"
    elif n==100 and 0<=f[1]<.5 and f[3]>=1.25 and bars[85][0]<=c<bars[85][0]*1.001-1e-9:
        name = "Grind"
    elif n==110 and f[7]>=1 and f[2]>=1.2 and c>=bars[100][3]*1.0005-1e-9:
        name = "Stretch"
    else:
        return
    risk = int(c*.5+.5+1e-9)/100
    return dict(slot=n,side=-1 if name in ("Gap fade","Stretch","Weak bounce","Heavy reversal") else 1,setup=name,shares=int(min(125/risk,95000/c)),
                gain=int(c*(.075 if name=="Heavy reversal" else .1)+.5+1e-9)/100,loss=risk,deadline=150,reference=c)


def live_decision(history,date,n):
    if any(i not in history[date] for i in range(0,n,5)):
        raise ValueError("Decision bar missing")
    order = None if n in (85,100,110) else prior.live_decision(history,date,n)
    if not order and n==45:
        order = push(history[date],prior.features(history,date))
    if not order and n in (15,60,85,90,100,105,110):
        order = additional(history[date],prior.features(history,date),n)
    if order:
        return dict(order,span=prior.features(history,date)[8])


def size(order,entry):
    moved = (entry-order["reference"])*order["side"]
    divisor = 4 if moved>=order["gain"]-1e-9 else 2 if moved>order["gain"]*.5+1e-9 else 1
    shares = max(1,order["shares"]//divisor)
    allow_double = moved<0 if order["setup"] in ("Calm","Rebound") else moved<order["gain"]*.25-1e-9
    if order["setup"] not in EXTRAS and shares*order["loss"]>=100 and allow_double:
        shares = min(2*shares,int(250/order["loss"]))
    elif moved>order["gain"]*.25+1e-9 and shares>=25:
        shares = 3*shares//4
    if moved>order["gain"]*.5+1e-9:
        shares = max(1,shares//2)
    if order["span"]>.5:
        shares = max(1,3*shares//4)
    return min(shares,int(95000/entry))


def distance(order,entry,minute):
    ref = order["reference"]
    moved = order["side"]*(entry-ref)
    buffer = 2+100/order["shares"]
    if order["setup"] in EXTRAS and minute>=(order["slot"]+20 if order["setup"] in ("Weak bounce","Heavy reversal","Gap dip") else 130):
        return int(buffer+.5+1e-9)/100
    gain = min(order["gain"],ref*order["span"]*1.25/100)
    return int(max(buffer,ref*.04,100*(gain+.01-moved))+.5+1e-9)/100


def live_bracket(order,entry,candle,first):
    return prior.bracket(dict(order,gain=distance(order,entry,bar_minute)),entry,candle,first)


def history():
    rows,checksum = raw_history()
    signals = {}
    for r in rows:
        if r["event"]=="signal":
            signals[r["run"]] = r
        elif r["event"]=="entry":
            signal = signals[r["run"]]
            order = signal["order"]
            if r["order"]!=dict(order,shares=size(order,r["entry"])):
                raise ValueError("Position size mismatch")
            signal["order"] = r["order"]
    return rows,checksum


def record(kind,**data):
    global pending,bar_minute
    if kind=="bar":
        bar_minute = data["minute"]
    if kind=="signal":
        pending = data["order"]
    elif kind=="entry":
        pending["shares"] = size(pending,data["entry"])
        data["order"] = dict(pending)
    return raw_record(kind,**data)


BRANCH = "spy-v28-results"
LINK = "https://github.com/ryanjaber1/trading/tree/spy-v28-results/spy-v28"


def book(path):
    left = cloud.BOOK
    try:
        cloud.BOOK = path
        return finished(raw_history()[0])
    finally:
        cloud.BOOK = left


def publish(event):
    cloud.summarize()
    page = cloud.PAGE.read_text(encoding="utf-8")
    page = page.replace("V19","V28").replace("spy-v19","spy-v28").replace("2:17","2:33").replace("8:37","8:33")
    other = Path(os.environ["RUNNER_TEMP"]) / "v22.jsonl"
    third = other.with_name("v23.jsonl")
    fourth = other.with_name("v24.jsonl")
    fifth = other.with_name("v25.jsonl")
    sixth = other.with_name("v26.jsonl")
    seventh = other.with_name("v27.jsonl")
    books = {"V19":book(BASE.parent/"spy-v19"/"events.jsonl"),
             "V22":book(other) if other.exists() else {},
             "V23":book(third) if third.exists() else {},
             "V24":book(fourth) if fourth.exists() else {},
             "V25":book(fifth) if fifth.exists() else {},
             "V26":book(sixth) if sixth.exists() else {},
             "V27":book(seventh) if seventh.exists() else {}, "V28":finished(history()[0])}
    shared = sorted(set.intersection(*(set(b) for b in books.values())))
    lines = ["## Same-session comparison","",
             f"All eight finished {len(shared)} sessions. Flat days count toward coverage. Each runner samples independently. The afternoon refresh picks up later closes.", ""]
    for label,b in books.items():
        trades = [b[d] for d in shared if b[d]["event"]=="closed"]
        lines.append(f"- {label} · {len(b)} sessions overall · "+(notify.stats(trades) if trades else "No trades on shared days"))
    lines += ["","V28 keeps V27 and adds one short called Heavy reversal at 11:00 ET. It requires a prior two-session gain of at least 0.50%, opening five-minute volume at least 120% of the 30-session median and a completed five-minute close more than 0.25% below the session open. V27 has priority on simultaneous signals. The new setup uses $125 planned risk, a 0.50% stop and a 0.075% initial target. One trade per session, flat by noon.", "", "V28 keeps the V25 late size cut beyond half the base target and favorable-fill sizing for Calm and Rebound. It trims shares by 25% if the opening range exceeds 0.50% of open. The base target is limited to 1.25 times the opening percentage range. It retains V24’s minimum distance of 0.04% of signal price or a two-cent buffer plus $1 divided by shares, whichever is larger. Weak bounce lowers the target to the rounded cost buffer at 10:50 ET. Heavy reversal does so at 11:20 and Gap dip at 11:35, five minutes earlier than in V27. Gap fade, Drift buy, Grind and Stretch do so at 11:40 ET. Caps remain $95,000 notional and $250 planned risk before slippage, gaps and fees. Paper only.", "",
              "[Rules](https://github.com/ryanjaber1/trading/blob/main/spy-v28/forward.py) · [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) · [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22) · [V23](https://github.com/ryanjaber1/trading/tree/spy-v23-results/spy-v23) · [V24](https://github.com/ryanjaber1/trading/tree/spy-v24-results/spy-v24) · [V25](https://github.com/ryanjaber1/trading/tree/spy-v25-results/spy-v25) · [V26](https://github.com/ryanjaber1/trading/tree/spy-v26-results/spy-v26) · [V27](https://github.com/ryanjaber1/trading/tree/spy-v27-results/spy-v27)", ""]
    page = page.replace("## Estimated costs", "\n".join(lines)+"\n## Estimated costs")
    cloud.PAGE.write_bytes(page.encode())
    if event=="refresh" and subprocess.run(["git","diff","--quiet","--","README.md"], cwd=cloud.HERE).returncode==0:
        return
    for args in (["add","events.jsonl","README.md"],
                 ["commit","-m",f"SPY V28 paper {event} {cloud.RUN}"],
                 ["push","origin","HEAD:refs/heads/"+BRANCH]):
        subprocess.run(["git",*args],cwd=cloud.HERE,check=True,timeout=15)


def alerts():
    rows = cloud.history()[0]
    pending = list(notify.messages(rows,p.now(),list(p.sessions()),p.START,p.END))
    if not pending:
        return
    title = "SPY V28 paper notifications"
    thread = next((i for i in notify.bot_items("?state=all") if i["title"]==title and "pull_request" not in i),None)
    if thread is None:
        thread = notify.api("",dict(title=title,body=f"Forward paper test only. [Dashboard]({LINK})"))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].strip().splitlines()[-1] for c in notify.bot_items(path+"?sort=created") if c.get("body","").strip()}
    for key,body in pending:
        tag = f"<!-- spy-v28:{key} -->"
        if tag not in sent:
            notify.api(path,dict(body=f"@ryanjaber1 {body.replace('V19','V28')}\n\n[Dashboard]({LINK})\n\n{tag}"))
            sent.add(tag)


def main(mode):
    for module,sha in [(prior,"f4e699955398d66257c3fd9513c3055ac7b10fe55eaa328dbcbcba0465f53136"),(cloud,"603df86a9d042458c58a4be84bc9a615fcd04348812899807a9e740f7660317d"),
                       (notify,"8ed3adf7d29b7b67576618f91a3c533761438cba817f91e7fc72549613ebeb7b")]:
        if p.digest(Path(module.__file__).read_bytes())!=sha:
            raise ValueError("Frozen dependency changed")
    cloud.HERE = Path(os.environ["RUNNER_TEMP"]) / "results" / "spy-v28"
    cloud.HERE.mkdir(exist_ok=True)
    cloud.BOOK = cloud.HERE / "events.jsonl"
    cloud.BOOK.touch(exist_ok=True)
    cloud.PAGE = cloud.HERE / "README.md"
    cloud.publish = publish
    cloud.history = history
    cloud.record = record
    p.SLOTS = SLOTS
    p.decision = live_decision
    p.bracket = live_bracket
    if mode=="alerts":
        return alerts()
    if mode=="refresh":
        return publish("refresh")
    cloud.main(mode)


if __name__=="__main__":
    main(sys.argv[1])
