import os
from pathlib import Path
from statistics import median
import subprocess
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "spy-v19"))
import cloud
import notify

p = cloud.p
original = p.decision
bracket = p.bracket


def features(history, date):
    past = [history[k] for k in sorted(history) if k < date][-30:]
    if len(past) != 30 or past[-1][385][4] <= 100000:
        raise ValueError("Incomplete opening history")
    o,h,l,c,v = history[date][0]
    prev = past[-1][385][3]
    span = 100*(h-l)/o
    norm = median(100*(d[0][1]-d[0][2])/d[0][0] for d in past)
    def change(j):
        close = past[-1-j].get(385)
        return 100*(prev/close[3]-1) if close else float("nan")
    return tuple(round(float(x),8) for x in (100*(o/prev-1),100*(prev/past[-1][0][0]-1),
        v/median(d[0][4] for d in past),span/norm,(c-l)/(h-l),change(2),change(5),change(10),span))


def choose(bars, f, n, legacy, blocked, complete=True):
    gap,move,rv,width,rank,two,week,ten,span = f
    c = bars[n-5][3]
    def extra(side,name):
        loss = int(c*.5+.5+1e-9)/100
        return dict(slot=n,side=side,shares=int(min(125/loss,95000/c)),loss=loss,
                    gain=int(c*.1+.5+1e-9)/100,setup=name)
    order = None
    if not blocked:
        order = legacy
        if not order and complete:
            if n==45 and gap>=.5 and 1<=rv<1.2 and c>=bars[0][0]*1.002-1e-9:
                order = extra(1,"Drive")
            elif n==60 and .25<=gap<.5 and rank<.25 and week< -1:
                order = extra(1,"Repair")
            elif n==90 and gap<-.5 and ((0<=move<.5 and rv>=1.2) or (width>=1.25 and week>=1)):
                order = extra(-1,"Supply")
        if order:
            side = order["side"]
            if 0<=side*move<.5 and side*two<-.5:
                blocked = True
                order = None
    if not order and complete:
        if gap>=.5 and n in (45,75):
            h = max(bars[m][1] for m in range(0,n,5))
            l = min(bars[m][2] for m in range(0,n,5))
            if n==45 and move>=.5 and c>=l+.75*(h-l)-1e-9:
                order = extra(1,"Momentum")
            elif n==75 and span>=.3 and .5-1e-9<=100*(h-l)/bars[0][0]<1-1e-9:
                order = extra(-1,"Exhaustion")
        elif n==60 and -.5<=move<0 and width<.75 and c>=bars[45][0]*1.001-1e-9:
            order = extra(-1,"Quiet rally")
    return (dict(order,deadline=150,reference=c) if order else None),blocked


def live_decision(history,date,n):
    global veto
    f = features(history,date)
    if n==5:
        veto = f[6]<-1 and f[7]>=1
    if any(i not in history[date] for i in range(0,n,5)):
        raise ValueError("Decision bar missing")
    legacy = None if veto else original(history,date,n)
    order,veto = choose(history[date],f,n,legacy,veto)
    return order


def live_bracket(order,entry,candle,first):
    ref = order["reference"]
    gain = int(max(ref*.075,100*(order["gain"]+.01-order["side"]*(entry-ref)))+.5+1e-9)/100
    return bracket(dict(order,gain=gain),entry,candle,first)


BRANCH = "spy-v22-results"
LINK = "https://github.com/ryanjaber1/trading/tree/spy-v22-results/spy-v22"
SOURCE = "https://github.com/ryanjaber1/trading/blob/main/spy-v22/forward.py"


def finished(rows):
    done = {}
    for r in rows:
        if r["event"] in cloud.FINISHED:
            date = r["observed"][:10]
            if date in done:
                raise ValueError("Duplicate completion")
            done[date] = r
    return done


def publish(event):
    cloud.summarize()
    page = cloud.PAGE.read_text(encoding="utf-8")
    page = page.replace("V19","V22").replace("spy-v19","spy-v22").replace("14:17","14:27").replace("2:17","2:27").replace("8:37","8:39")
    left = cloud.BOOK
    try:
        cloud.BOOK = BASE.parent / "spy-v19" / "events.jsonl"
        old = finished(cloud.history()[0])
    finally:
        cloud.BOOK = left
    new = finished(cloud.history()[0])
    shared = sorted(old.keys() & new.keys())
    lines = ["## Comparison on completed sessions", "",
             f"Both finished {len(shared)} sessions. V19 alone finished {len(old)-len(shared)}. V22 alone finished {len(new)-len(shared)}. Each runner samples independently. Flat days count toward coverage. The afternoon refresh picks up later V19 closes.", ""]
    for label,book in (("V19",old),("V22",new)):
        trades = [book[d] for d in shared if book[d]["event"]=="closed"]
        lines.append(f"- {label} · "+(notify.stats(trades) if trades else "No closed trades on shared sessions"))
    lines += ["",f"[Frozen V22 rules]({SOURCE}) · [V19 dashboard](https://github.com/ryanjaber1/trading/tree/main/spy-v19)", "",
              "V22 exits by noon ET. Its extra 10:30 short risks up to $125 before trading costs and gaps. Targets use the signal close plus the base move and one cent in the trade direction, with a minimum distance of 0.075% from entry. Simulation only. The journal excludes backtests and reconstructed trades.", ""]
    page = page.replace("## Estimated costs", "\n".join(lines)+"\n## Estimated costs")
    cloud.PAGE.write_bytes(page.encode())
    if event=="refresh" and subprocess.run(["git","diff","--quiet","--","README.md"], cwd=cloud.HERE).returncode==0:
        return
    for args in (["add","events.jsonl","README.md"],
                 ["commit","-m",f"SPY V22 paper {event} {cloud.RUN}"],
                 ["push","origin","HEAD:"+BRANCH]):
        subprocess.run(["git",*args],cwd=cloud.HERE,check=True,timeout=15)


def alerts():
    rows = cloud.history()[0]
    pending = list(notify.messages(rows,p.now(),list(p.sessions()),p.START,p.END))
    if not pending:
        return
    title = "SPY V22 paper notifications"
    thread = next((i for i in notify.bot_items("?state=all") if i["title"]==title and "pull_request" not in i),None)
    if thread is None:
        thread = notify.api("",dict(title=title,body=f"Forward paper test only. [Dashboard]({LINK})"))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].strip().splitlines()[-1] for c in notify.bot_items(path+"?sort=created") if c.get("body","").strip()}
    for key,body in pending:
        tag = f"<!-- spy-v22:{key} -->"
        if tag not in sent:
            notify.api(path,dict(body=f"@ryanjaber1 {body.replace('V19','V22')}\n\n[Dashboard]({LINK})\n\n{tag}"))
            sent.add(tag)


def main(mode):
    for module,sha in [(cloud,"603df86a9d042458c58a4be84bc9a615fcd04348812899807a9e740f7660317d"),
                       (notify,"8ed3adf7d29b7b67576618f91a3c533761438cba817f91e7fc72549613ebeb7b")]:
        if p.digest(Path(module.__file__).read_bytes())!=sha:
            raise ValueError("Frozen dependency changed")
    cloud.HERE = Path(os.environ["RUNNER_TEMP"]) / "results" / "spy-v22"
    cloud.HERE.mkdir(exist_ok=True)
    cloud.BOOK = cloud.HERE / "events.jsonl"
    cloud.BOOK.touch(exist_ok=True)
    cloud.PAGE = cloud.HERE / "README.md"
    cloud.publish = publish
    p.decision = live_decision
    p.bracket = live_bracket
    if mode=="alerts":
        return alerts()
    if mode=="refresh":
        return publish("refresh")
    cloud.main(mode)


if __name__=="__main__":
    main(sys.argv[1])
