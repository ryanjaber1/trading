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


def live_decision(history,date,n):
    order = prior.live_decision(history,date,n)
    if not order and n==45:
        order = push(history[date],prior.features(history,date))
    return order


def size(order,entry):
    moved = (entry-order["reference"])*order["side"]
    divisor = 4 if moved>=order["gain"]-1e-9 else 2 if moved>order["gain"]*.5+1e-9 else 1
    return max(1,order["shares"]//divisor)


def distance(order,entry):
    ref = order["reference"]
    return int(max(ref*.05,100*(order["gain"]+.01-order["side"]*(entry-ref)))+.5+1e-9)/100


def live_bracket(order,entry,candle,first):
    return prior.bracket(dict(order,gain=distance(order,entry)),entry,candle,first)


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
    global pending
    if kind=="signal":
        pending = data["order"]
    elif kind=="entry":
        pending["shares"] = size(pending,data["entry"])
        data["order"] = dict(pending)
    return raw_record(kind,**data)


BRANCH = "spy-v23-results"
LINK = "https://github.com/ryanjaber1/trading/tree/spy-v23-results/spy-v23"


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
    page = page.replace("V19","V23").replace("spy-v19","spy-v23").replace("2:17","2:37").replace("8:37","8:43")
    other = Path(os.environ["RUNNER_TEMP"]) / "v22.jsonl"
    books = {"V19":book(BASE.parent/"spy-v19"/"events.jsonl"),
             "V22":book(other) if other.exists() else {}, "V23":finished(history()[0])}
    shared = sorted(set.intersection(*(set(b) for b in books.values())))
    lines = ["## Same-session comparison","",
             f"All three finished {len(shared)} sessions. Flat days count toward coverage. Each runner samples independently. The afternoon refresh picks up later closes.", ""]
    for label,b in books.items():
        trades = [b[d] for d in shared if b[d]["event"]=="closed"]
        lines.append(f"- {label} · {len(b)} sessions overall · "+(notify.stats(trades) if trades else "No trades on shared days"))
    lines += ["","V23 adds a 10:15 ET long after a moderate gap up and strong five-minute and 45-minute closes. It halves planned shares when the simulated price has already covered over half the base target and quarters them at or beyond the target. The entry event records the executed size used for fees and profit. The signal event preserves the original cap. Targets start from the signal close plus the base move and a penny in the trade direction, with a floor of 0.05% from entry. Noon exit. Paper only.", "",
              "[Rules](https://github.com/ryanjaber1/trading/blob/main/spy-v23/forward.py) · [V19](https://github.com/ryanjaber1/trading/tree/main/spy-v19) · [V22](https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22)", ""]
    page = page.replace("## Estimated costs", "\n".join(lines)+"\n## Estimated costs")
    cloud.PAGE.write_bytes(page.encode())
    if event=="refresh" and subprocess.run(["git","diff","--quiet","--","README.md"], cwd=cloud.HERE).returncode==0:
        return
    for args in (["add","events.jsonl","README.md"],
                 ["commit","-m",f"SPY V23 paper {event} {cloud.RUN}"],
                 ["push","origin","HEAD:refs/heads/"+BRANCH]):
        subprocess.run(["git",*args],cwd=cloud.HERE,check=True,timeout=15)


def alerts():
    rows = cloud.history()[0]
    pending = list(notify.messages(rows,p.now(),list(p.sessions()),p.START,p.END))
    if not pending:
        return
    title = "SPY V23 paper notifications"
    thread = next((i for i in notify.bot_items("?state=all") if i["title"]==title and "pull_request" not in i),None)
    if thread is None:
        thread = notify.api("",dict(title=title,body=f"Forward paper test only. [Dashboard]({LINK})"))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].strip().splitlines()[-1] for c in notify.bot_items(path+"?sort=created") if c.get("body","").strip()}
    for key,body in pending:
        tag = f"<!-- spy-v23:{key} -->"
        if tag not in sent:
            notify.api(path,dict(body=f"@ryanjaber1 {body.replace('V19','V23')}\n\n[Dashboard]({LINK})\n\n{tag}"))
            sent.add(tag)


def main(mode):
    for module,sha in [(prior,"f4e699955398d66257c3fd9513c3055ac7b10fe55eaa328dbcbcba0465f53136"),(cloud,"603df86a9d042458c58a4be84bc9a615fcd04348812899807a9e740f7660317d"),
                       (notify,"8ed3adf7d29b7b67576618f91a3c533761438cba817f91e7fc72549613ebeb7b")]:
        if p.digest(Path(module.__file__).read_bytes())!=sha:
            raise ValueError("Frozen dependency changed")
    cloud.HERE = Path(os.environ["RUNNER_TEMP"]) / "results" / "spy-v23"
    cloud.HERE.mkdir(exist_ok=True)
    cloud.BOOK = cloud.HERE / "events.jsonl"
    cloud.BOOK.touch(exist_ok=True)
    cloud.PAGE = cloud.HERE / "README.md"
    cloud.publish = publish
    cloud.history = history
    cloud.record = record
    p.decision = live_decision
    p.bracket = live_bracket
    if mode=="alerts":
        return alerts()
    if mode=="refresh":
        return publish("refresh")
    cloud.main(mode)


if __name__=="__main__":
    main(sys.argv[1])
