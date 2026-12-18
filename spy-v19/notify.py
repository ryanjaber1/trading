import datetime as dt
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
import json
import os
import urllib.request


def cents(x):
    return x.quantize(D(".01"), rounding=ROUND_HALF_UP)


def costs(order, entry, exit_price, reason, date):
    q = D(order["shares"])
    buy_in, out = D(str(entry)), D(str(exit_price))
    side = order["side"]
    sold = out if side == 1 else buy_in
    commission = sum(min(max(D(".35"), q*D(".0035")), q*price*D(".01")) for price in (buy_in, out))
    legs = 1 if reason == "target" else 2
    taf = min(q*D(".000232"), D("11.61")) if date >= "2027-01-01" else D(0)
    parts = dict(commission=commission, sec=(sold*q*D(".0000206")).quantize(D(".01"), rounding=ROUND_CEILING),
                 taf=taf, clearing=q*D(".0004"), cat=q*D(".000006"), routing=q*legs*D(".003"),
                 passthrough=commission*D(".000735"))
    fees = cents(sum(parts.values()))
    slip = q*legs*D(".01")
    gross = cents((out-buy_in)*side*q)
    return dict(costs={k:float(v) for k,v in parts.items()}, fees=float(fees), slippage=float(slip),
                gross_before_costs=float(gross+slip), net=float(gross-fees))


def stats(trades):
    n = len(trades)
    values = [D(str(r["net"])) for r in trades]
    won = [x for x in values if x > 0]
    loss = -sum(x for x in values if x < 0)
    rate = f"{len(won)/n:.2%}" if n else "N/A"
    pf = f"{sum(won)/loss:.3f}" if loss else "N/A (no losses)"
    fees, slip = (sum(D(str(r[k])) for r in trades) for k in ("fees","slippage"))
    return f"{len(won)}/{n} wins · {rate} win rate · PF {pf} · **net ${sum(values):,.2f}** · fees ${fees:,.2f} · slippage ${slip:,.2f}"


def messages(rows, stamp, sessions, start, end):
    days = {}
    closed = {}
    for row in rows:
        if row["event"] in ("probe", "probe_failed"):
            continue
        date = row["observed"][:10]
        days.setdefault(date, []).append(row)
        if row["event"] == "closed":
            if date in closed:
                raise ValueError("Duplicate close")
            closed[date] = row
    for date, trade in closed.items():
        order = next(r["order"] for r in days[date] if r["event"] == "signal")
        entry = next(r for r in days[date] if r["event"] == "entry")
        side = "Long" if order["side"] == 1 else "Short"
        yield "trade-"+date, (f"**SPY V19 paper close · {date} · net ${trade['net']:,.2f}**\n\n"
            f"{side} {order['shares']} shares · ${trade['entry']:.4f} at {entry['market'][11:19]} ET to ${trade['exit']:.4f} "
            f"({trade['reason']}, observed {trade['observed'][11:19]} ET). "
            f"Before costs ${trade['gross_before_costs']:,.2f}, estimated fees ${trade['fees']:.2f}, "
            f"slippage ${trade['slippage']:.2f} already included.\n\n[Run](https://github.com/ryanjaber1/trading/actions/runs/{trade['run']})")
    today = stamp.date()
    def due(d):
        return d < today or (d == today and stamp.time() >= dt.time(14,17))
    gaps = []
    for date in sessions:
        group = days.get(date, [])
        last = group[-1]["event"] if group else "missing"
        if last not in ("closed","flat") and (last == "incomplete" or due(dt.date.fromisoformat(date))):
            gaps.append(date)
            yield "gap-"+date, f"**SPY V19 coverage warning · {date}**\n\nSession {last}. No verified close. Excluded from P&L."
    monday = start
    while monday <= end:
        friday = min(monday+dt.timedelta(days=4), end)
        if not due(friday):
            break
        lo, hi = monday.isoformat(), friday.isoformat()
        week = [v for k,v in closed.items() if lo <= k <= hi]
        all_trades = [v for k,v in closed.items() if k <= hi]
        excluded = [d for d in gaps if lo <= d <= hi]
        yield "week-"+lo, (f"**SPY V19 paper report · {lo} to {hi} ET**\n\n"
            f"This week · {stats(week)}\n\nSince launch · {stats(all_trades)}\n\n"
            f"Missing or incomplete this week · {', '.join(excluded) or 'none'}. "
            f"Total affected sessions · {sum(d <= hi for d in gaps)}. "
            "Only closed simulations count. Fees are estimates. Slippage is already in fill prices.")
        monday += dt.timedelta(days=7)


def api(path, payload=None):
    request = urllib.request.Request("https://api.github.com/repos/ryanjaber1/trading/issues"+path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Accept":"application/vnd.github+json",
                 "Content-Type":"application/json","User-Agent":"SPY-V19-paper-notifier"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def bot_items(path):
    page = 1
    while True:
        items = api(f"{path}&per_page=100&page={page}")
        for item in items:
            if item["user"]["login"] == "github-actions[bot]":
                yield item
        if len(items) < 100:
            return
        page += 1


def deliver(notices):
    title = "SPY V19 paper notifications"
    link = "[Dashboard and cost assumptions](https://github.com/ryanjaber1/trading/tree/main/spy-v19)"
    thread = next((i for i in bot_items("?state=all") if i["title"] == title and "pull_request" not in i), None)
    if thread is None:
        thread = api("", dict(title=title, body="@ryanjaber1 **Cloud notification test** · Paper only. "
            "I’ll post after each simulated close, flag missing sessions and report Fridays at 2:17 p.m. Eastern or when the runner starts. "
            "The last partial week ends June 30, 2027. No orders are sent.\n\n"+link))
    path = f"/{thread['number']}/comments"
    sent = {c["body"].splitlines()[-1] for c in bot_items(path+"?sort=created") if c.get("body") and c["body"].strip()}
    for key, body in notices:
        tag = f"<!-- spy-v19:{key} -->"
        if tag not in sent:
            api(path, dict(body=f"@ryanjaber1 {body}\n\n{link}\n\n{tag}"))
            sent.add(tag)


if __name__ == "__main__":
    import cloud
    records, _ = cloud.history()
    p = cloud.p
    pending = list(messages(records, p.now(), list(p.sessions()), p.START, p.END))
    event = os.getenv("GITHUB_EVENT_NAME")
    if event in ("push", "workflow_dispatch"):
        key = "test-" + (cloud.RUN if event == "workflow_dispatch" else "setup")
        pending.append((key, f"**TEST · SPY V19 email and mobile alert** · {p.now():%Y-%m-%d %H:%M:%S} ET\n\n"
                        "This checks the same GitHub mention used for paper trade closes and weekly reports. "
                        "No trade occurred. Paper results are unchanged."))
    deliver(pending)
