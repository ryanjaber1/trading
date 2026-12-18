import csv
import datetime as dt
import json
from statistics import median
import tempfile
import urllib.request
import webbrowser
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
URL = "https://query1.finance.yahoo.com/v8/finance/chart/SPY?interval=5m&range=60d"


def fetch():
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        chart = json.load(response)["chart"]
    if chart.get("error") or not chart.get("result"):
        raise ValueError("SPY data unavailable")
    data = chart["result"][0]
    meta = data["meta"]
    if meta["symbol"] != "SPY" or meta["dataGranularity"] != "5m" or meta["currency"] != "USD":
        raise ValueError("Unexpected symbol, interval or currency")
    quotes = data["indicators"]["quote"][0]
    now = dt.datetime.now(NY)
    sessions = {}
    for i, stamp in enumerate(data["timestamp"]):
        time = dt.datetime.fromtimestamp(stamp, NY)
        minute = time.hour * 60 + time.minute - 570
        if minute < 0 or minute > 385 or minute % 5 or time.second or time > now:
            continue
        bars = sessions.setdefault(time.date().isoformat(), {})
        if time + dt.timedelta(minutes=5) > now:
            continue
        values = [quotes[key][i] for key in ("open", "high", "low", "close", "volume")]
        if all(v is not None and v > 0 for v in values):
            bars[minute] = [round(v, 4) for v in values]
    if len(sessions) < 31:
        raise ValueError("Need at least 31 sessions")
    return snapshot(sessions, now)


def snapshot(sessions, now, original=False, adaptive=False, v5=False, v6=False, v7=False, v8=False, v9=False, v10=False, v11=False, v12=False, v13=False, v14=False, v15=False, v16=False, v17=False, v18=False, v19=False):
    v18 = v18 or v19
    v17 = v17 or v18
    v16 = v16 or v17
    v15 = v15 or v16
    v14 = v14 or v15
    v13 = v13 or v14
    v12 = v12 or v13
    v11 = v11 or v12
    v10 = v10 or v11
    v9 = v9 or v10
    v8 = v8 or v9
    v7 = v7 or v8
    v6 = v6 or v7
    v5 = v5 or v6
    threshold, stop_pct, target_pct, end = (1, .8, .5, 150) if original else (1.2, .6, .25, 90)
    opening = []
    ranges = []
    prior = None
    session_open = None
    closes = []
    rows = []
    for date, bars in sorted(sessions.items()):
        prev, prior = prior, bars.get(385)
        closes.append(prev[3] if prev else None)
        prior_open, session_open = session_open, bars[0][0] if 0 in bars else None
        candle = bars.get(0)
        if not candle:
            rows.append(dict(date=date, status="Opening bar unavailable"))
            opening.clear()
            ranges.clear()
            continue
        o, h, l, c, vol = candle
        mean = sum(opening[-20:]) / 20 if len(opening) >= 20 else None
        if adaptive:
            mean = median(opening[-30:]) if len(opening) >= 30 else None
        opening.append(vol)
        ranges.append(100*(h-l)/o)
        if not mean:
            rows.append(dict(date=date, status="Building volume history"))
            continue
        if not prev or prev[4] <= 100000:
            rows.append(dict(date=date, status="Prior close unavailable"))
            continue
        gap = 100 * (o / prev[3] - 1)
        ratio = vol / mean
        row = dict(date=date, gap=gap, ratio=ratio, close=c, midpoint=(h+l)/2,
                   status="No setup", previous=prev[3], opening=o, volume=vol, mean=mean)
        if v16:
            normal=median(ranges[-31:-1])
            wide=ranges[-1]>=normal-1e-9
            down2=closes[-3] and prev[3]<.995*closes[-3]-1e-9
            week=100*(prev[3]/closes[-6]-1) if closes[-6] else float("nan")
            if v17 and gap<=-.25+1e-9:
                quiet=prior_open and abs(100*(prev[3]/prior_open-1))<.25-1e-9
                if (quiet and ranges[-1]>=.30-1e-9) or (ratio<1 and c<l+.25*(h-l)-1e-9):
                    row.update(status="Opening risk filter")
                    rows.append(row)
                    continue
            if v17 and prior_open and prev[3]>prior_open:
                if gap<=-.25+1e-9 and c>o+1e-9:
                    row["follow"]="Continuation"
                elif -.25+1e-9<gap<=-.10+1e-9 and c>=(h+l)/2-1e-9:
                    row["follow"]="Range"
            if abs(gap)<.10-1e-9 and c>=(l+h)/2-1e-9 and not wide:
                row.update(status="Flat gap filter")
                continue
            row["blockLong"]=bool(gap>=.25-1e-9 and down2)
            row["lightRisk"]=bool(ratio<threshold and c>o+1e-9 and down2)
            row["longRisk"]=abs(gap)>=.5-1e-9 and week>1e-9
            if v18:
                if .10-1e-9<=gap<.25-1e-9 and prior_open and prev[3]<=prior_open and c<l+.25*(h-l)-1e-9:
                    row["reserve"]="Undercut"
                elif gap<=-.50+1e-9 and ratio>=threshold and c>=l+.25*(h-l)-1e-9:
                    row["reserve"]="Capitulation"
                elif abs(gap)<.10-1e-9 and week<=1e-9 and c>o+1e-9:
                    row["reserve"]="Roll"
            if v19:
                strong=prior_open and abs(100*(prev[3]/prior_open-1))>=.50-1e-9
                bottom=c<l+.25*(h-l)-1e-9
                row["spring"]=gap<=-.25+1e-9 and bottom and ratio<threshold
                row["retrace"]=gap<=-.10+1e-9 and strong and abs(week)<1-1e-9
                row["rebound"]=.10-1e-9<=gap<.25-1e-9 and strong and bottom and not wide and ratio<1
            if gap<=-.25+1e-9 and c>=l+.75*(h-l)-1e-9 and abs(week)<1-1e-9:
                row["later"]="Support"
            elif -.25+1e-9<gap<=-.10+1e-9 and c<o-1e-9 and wide:
                row["later"]="Slide"
            elif .10-1e-9<=gap<.25-1e-9 and closes[-11] and prev[3]<.99*closes[-11]-1e-9:
                row["later"]="Turn"
            elif gap>=.25-1e-9 and c<l+.25*(h-l)-1e-9 and week<-1-1e-9:
                row["later"]="Rally"
            elif abs(gap)<.10-1e-9 and wide and prior_open and abs(100*(prev[3]/prior_open-1))>=.5-1e-9:
                row["later"]="Flush"
        rows.append(row)
        if v15:
            span=h-l
            high_volume=ratio>=threshold
            move=100*(prev[3]/prior_open-1) if prior_open else None
            typical=median(ranges[-31:-1])
            delta=c-l
            direction=1
            if .1-1e-9<=gap<.25-1e-9 and ranges[-1]>=1.25*typical-1e-9:
                tag,start,direction='Reject',15,-1
            elif gap>=.25-1e-9 and high_volume and .50*span-1e-9<=delta<.75*span-1e-9 and ranges[-1]>=typical-1e-9:
                tag,start,direction='Stall',30,-1
            elif abs(gap)<.1-1e-9 and not high_volume and move is not None and move<.5-1e-9 and ranges[-1]>=typical-1e-9 and .25*span-1e-9<=delta<.75*span-1e-9:
                tag,start='Rotation',15
            elif -.5+1e-9<gap<=-.25+1e-9 and not high_volume and move is not None and abs(move)>=.25-1e-9 and delta>=.5*span-1e-9 and ranges[-1]<typical-1e-9 and (move<.5-1e-9 or delta<.75*span-1e-9):
                tag,start='Base',30
            else:tag=None
            if move is not None and move<0 and gap<=-.5+1e-9 and delta<.25*span-1e-9:
                row.update(status="Weak gap down")
                continue
            if tag:
                entry="09:45" if start==15 else "10:00"
                row.update(setup=entry, side="Short" if direction<0 else "Long", pattern=tag, status="Waiting for "+entry+" ET")
                if all(i in bars for i in range(0,start,5)):
                    signal=bars[start-5][3]
                    row.update(status="No confirmation")
                    if tag=="Reject":
                        blocks=[bars[i] for i in range(0,15,5)]
                        vw=sum((hi+lo+cl)*v for _,hi,lo,cl,v in blocks)/(3*sum(x[4] for x in blocks))
                        if signal>=min(o,vw)-1e-9:continue
                    if tag in ("Rotation","Stall") and signal>=c-1e-9:continue
                    row.update(long_fill(row,bars,signal,.50,.15 if tag=="Reject" else .10,start,150,direction))
                continue
        if v14 and prior_open and ranges[-1] < median(ranges[-31:-1])-1e-9:
            move = 100*(prev[3]/prior_open-1)
            if -.25+1e-9 < gap <= -.10+1e-9 and abs(move) < .50-1e-9 and closes[-3] and abs(100*(prev[3]/closes[-3]-1)) >= 1-1e-9:
                row.update(setup="09:35", side="Long", compression=True)
                row.update(long_fill(row, bars, c, .45 if v16 else .50, .15, 5, 150))
                continue
            if abs(gap) < .10-1e-9 and (move < .50-1e-9 or ratio >= threshold) and closes[-6] and abs(100*(prev[3]/closes[-6]-1)) >= 1-1e-9:
                row.update(setup="09:45", side="Long", balance=True, status="Waiting for 09:45 ET")
                if 5 in bars and 10 in bars:
                    row.update(status="Outside opening range")
                    if l+1e-9 < bars[10][3] < h-1e-9:
                        row.update(long_fill(row, bars, bars[10][3], .55 if v15 else .50, .10, 15, 150))
                continue
        if v12 and prior_open and o >= prev[3]*1.0025-1e-9 and ratio < threshold and c >= (h+l)/2-1e-9 and 100*(prev[3]/prior_open-1) <= -.50+1e-9:
            row.update(setup="09:45", side="Long", reversal=True, status="Waiting for 09:45 ET")
            if all(i in bars for i in (0,5,10)):
                first = [bars[i] for i in (0,5,10)]
                vwap = sum((hi+lo+last)*v for _,hi,lo,last,v in first)/(3*sum(b[4] for b in first))
                signal = bars[10][3]
                row.update(vwap=vwap, status="No reversal")
                if signal > max(o,vwap)+1e-9:
                    row.update(long_fill(row, bars, signal, .45 if v14 else .50, .15, 15, 150))
            continue
        if v11 and o >= prev[3]*1.005-1e-9 and ratio >= threshold and c < (h+l)/2-1e-9:
            row.update(setup="10:00", side="Long", reclaim=True, status="Waiting for 10:00 ET")
            if all(i in bars for i in range(0,30,5)):
                first = [bars[i] for i in range(0,30,5)]
                vwap = sum((hi+lo+last)*v for _,hi,lo,last,v in first)/(3*sum(b[4] for b in first))
                signal = bars[25][3]
                row.update(vwap=vwap, halfHourClose=signal, status="No reclaim")
                if signal > max(o,vwap)+1e-9:
                    row.update(long_fill(row, bars, signal, .45 if v14 and not v16 else .50, .10 if v13 else .15, 30, 150))
            continue
        if v8 and o >= prev[3]*1.0025-1e-9:
            normal = median(ranges[-31:-1])
            row.update(setup="09:35", side="Long", gapUp=True, width=ranges[-1], normal=normal, status="Gap up check failed")
            if ratio >= threshold and c >= (h+l)/2-1e-9 and .75*normal-1e-9 <= ranges[-1] < normal-1e-9:
                row.update(long_fill(row, bars, c, .60, .15, 5, 150))
            continue
        previous_move = 100*(prev[3]/prior_open-1) if v9 and prior_open else None
        if v13 and ratio < threshold and previous_move is not None and previous_move >= .50-1e-9 and abs(gap) < .10-1e-9:
            row.update(setup="10:00", side="Long", retest=True, status="Waiting for 10:00 ET")
            if all(i in bars for i in range(0,30,5)):
                row.update(status="No retest")
                if bars[25][3] < l-1e-9:
                    row.update(long_fill(row, bars, bars[25][3], .45 if v14 and not v16 else .50, .10, 30, 150))
            continue
        if v13 and ratio < threshold and o <= prev[3]*.995+1e-9:
            row.update(setup="09:45")
            row.update(recovery(row, bars, True, previous_move is not None and abs(previous_move) < .25-1e-9))
            continue
        fade = (previous_move is not None and previous_move >= .50-1e-9 and ratio < threshold
                and prev[3]*.995+1e-9 < o <= prev[3]*.9975+1e-9 and h > l and c >= l+.75*(h-l)-1e-9)
        if v10 and ratio < threshold and prev[3]*.9975+1e-9 < o <= prev[3]*.999+1e-9 and previous_move is not None and abs(previous_move) >= .50-1e-9:
            lower = c < (h+l)/2-1e-9
            normal = median(ranges[-31:-1])
            start = 15 if lower else 30
            row.update(setup="09:45" if lower else "10:00", side="Long", priorMove=previous_move,
                       pullback=lower, drift=not lower, width=ranges[-1], normal=normal)
            if not lower and ranges[-1] < normal-1e-9:
                row.update(status="Range too small")
                continue
            row.update(status="Waiting for " + row["setup"] + " ET")
            if all(i in bars for i in range(0,start,5)):
                signal = bars[start-5][3]
                row.update(decisionClose=signal, status="No pullback")
                if not lower or signal < o-1e-9:
                    row.update(long_fill(row, bars, signal, .60 if lower else .45 if v14 else .50, .15 if lower else .20 if v16 else .10, start, 150))
            continue
        if ratio < threshold and not fade:
            if v7 and prev[3]*.995+1e-9 < o <= prev[3]*.9975+1e-9:
                floor = max(.15, median(ranges[-31:-1]))
                row.update(setup="09:35", side="Long", width=ranges[-1], floor=floor, status="Bounce check failed")
                if c < (h+l)/2-1e-9 and ranges[-1] >= floor-1e-9:
                    row.update(long_fill(row, bars, c, .55 if v16 else .60, .15, 5, 90))
                elif v8 and c < (h+l)/2-1e-9:
                    row.update(setup="10:00", dip=True, status="Waiting for 10:00 ET")
                    if all(i in bars for i in range(0,30,5)):
                        row.update(halfHourClose=bars[25][3], status="No further dip")
                        if bars[25][3] < c-1e-9:
                            row.update(long_fill(row, bars, bars[25][3], .50, .15, 30, 150))
            continue
        late = c >= (h+l)/2 - 1e-9
        start = 5
        deadline = end
        goal = target_pct
        if late:
            if not v5 or o > prev[3]*.9975+1e-9:
                continue
            row.update(status="Waiting for 10:00 ET", setup="10:00")
            if fade:
                row.update(fade=True, priorMove=previous_move, upper=l+.75*(h-l))
            elif previous_move is not None and abs(previous_move) < .25-1e-9:
                row.update(watchHold=True, priorMove=previous_move)
            if any(i not in bars for i in range(0,30,5)):
                continue
            first = [bars[i] for i in range(0,30,5)]
            vwap = sum((hi+lo+last)*v for _,hi,lo,last,v in first)/(3*sum(b[4] for b in first))
            c = bars[25][3]
            row.update(vwap=vwap, halfHourClose=c, status="No breakdown")
            if row.get("watchHold") and c > o+1e-9:
                row.update(hold=True, side="Long")
                row.update(long_fill(row, bars, c, .50, .15, 30, 150))
                continue
            if v13 and row.get("watchHold"):
                row.update(status="Quiet prior session")
                continue
            if not fade and c >= min(o,vwap)-1e-9:
                continue
            start, deadline, goal = 30, 150, .15
        elif o > prev[3]*.995+1e-9:
            if not v6 or o > prev[3]*.9975+1e-9:
                continue
            row.update(setup="09:35", span=100*(h-l)/o, quarter=l+(h-l)*.25)
            if h-l > o*.0025+1e-9 or c > row["quarter"]+1e-9:
                row.update(status="Narrow range check failed")
                continue
            goal = .15
        elif v5:
            row.update(setup="09:35")
            if c <= o*.9975+1e-9:
                goal = .50
        if v14 and not late and previous_move is not None and abs(previous_move) < .25-1e-9:
            row.update(status="Quiet prior session")
            continue
        distance = max(.50, min(.80, abs(gap)*.75)) if adaptive else stop_pct
        if v6 and late:
            distance = .40 if v14 and fade else .70 if v7 and not fade else .50
        loss = int(c*distance+.5+1e-9)/100
        gain = int(c*goal+.5+1e-9)/100
        qty = int(min((50 if row.get("lightRisk") else 125 if v14 and not late and previous_move is not None and previous_move < 0 else 250)/loss, 95000/c))
        row.update(status="Paper signal", qty=qty, loss=loss, gain=gain)
        if start not in bars:
            continue
        fill = bars[start][0] - .01
        row.update(fill=fill, stop=fill+loss, target=fill-gain)
        for minute in range(start, deadline+1, 5):
            if minute not in bars:
                row.update(status="Unresolved signal")
                break
            op, hi, lo, _, _ = bars[minute]
            if minute == deadline:
                px, reason = op+.01, "Noon" if deadline == 150 else "11 a.m."
            elif hi >= fill+loss-1e-9:
                px, reason = max(op, fill+loss)+.01, "Stop"
            elif lo <= fill-gain-.01+1e-9:
                px, reason = fill-gain, "Target"
            else:
                continue
            row.update(status="Closed simulation", trade=[date, round(qty*(fill-px-.007),6),
                       reason, qty, round(fill,4), round(px,4), minute])
            if v5:
                row["trade"].extend(["Short",row["setup"]])
            break
    if v16:
        for row in rows:
            name=row.get("later")
            if not name or "qty" in row or row.get("blocked"):continue
            bars=sessions[row["date"]]
            start=60 if name=="Flush" else 45
            row.update(pattern=name,setup="10:30" if start==60 else "10:15",side="Short" if name=="Slide" else "Long",status="Waiting for confirmation")
            if not all(i in bars for i in range(0,start,5)):continue
            blocks=[bars[i] for i in range(0,start,5)]
            vw=sum((hi+lo+cl)*v for _,hi,lo,cl,v in blocks)/(3*sum(x[4] for x in blocks))
            sig=blocks[-1][3]
            op,_,lo,close,_=blocks[0]
            row.update(status="No confirmation")
            if name=="Slide" and sig>=min(op,vw)-1e-9:continue
            if name=="Turn" and sig<=close+1e-9:continue
            if name=="Rally" and sig<=max(op,vw)+1e-9:continue
            if name=="Flush" and sig>=lo-1e-9:continue
            row.update(long_fill(row,bars,sig,.50,.15 if name in ("Rally","Flush") else .10,start,150,-1 if name=="Slide" else 1))
    if v17:
        for row in rows:
            name=row.get("follow")
            if not name or "qty" in row or row.get("blocked"):continue
            bars=sessions[row["date"]]
            row.update(pattern=name,setup="10:30",side="Long",status="Waiting for 10:30 ET")
            if not all(i in bars for i in range(0,60,5)):continue
            sig=bars[55][3]
            _,hi,lo,first,_=bars[0]
            row.update(status="No confirmation")
            if name=="Continuation" and sig<=first+1e-9:continue
            if name=="Range" and not lo+1e-9<sig<hi-1e-9:continue
            row.update(long_fill(row,bars,sig,.50,.10,60,150))
    if v18:
        for row in rows:
            name=row.get("reserve")
            if not name or "qty" in row or row.get("blocked"):continue
            bars=sessions[row["date"]]
            direction=-1 if name=="Roll" else 1
            row.update(pattern=name,setup="10:30",side="Short" if direction<0 else "Long",status="Waiting for 10:30 ET")
            if not all(i in bars for i in range(0,60,5)):continue
            sig=bars[55][3]
            op,_,lo,first,_=bars[0]
            row.update(status="No confirmation")
            if name=="Undercut" and sig>=lo-1e-9:continue
            if name=="Capitulation":
                blocks=[bars[i] for i in range(0,60,5)]
                vw=sum((hi+lo+cl)*v for _,hi,lo,cl,v in blocks)/(3*sum(x[4] for x in blocks))
                if sig>=min(op,vw)-1e-9:continue
            if name=="Roll" and sig>=first-1e-9:continue
            row.update(long_fill(row,bars,sig,.50,.10,60,150,direction))
    if v19:
        for row in rows:
            for name,start,clock,direction in (("Spring",75,"10:45",1),("Retrace",90,"11:00",1),("Rebound",105,"11:15",-1)):
                if "qty" in row or row.get("blocked"):break
                if not row.get(name.lower()):continue
                bars=sessions[row["date"]]
                row.update(pattern=name,setup=clock,side="Long" if direction==1 else "Short",status="Waiting for "+clock+" ET")
                if not all(i in bars for i in range(0,start,5)):break
                sig=bars[start-5][3]
                row.update(status="No confirmation")
                if direction==1 and sig>=bars[0][3]-1e-9:continue
                if name=="Retrace":
                    blocks=[bars[i] for i in range(0,start,5)]
                    vw=sum((hi+lo+cl)*v for _,hi,lo,cl,v in blocks)/(3*sum(x[4] for x in blocks))
                    if sig>=vw-1e-9:continue
                if name=="Rebound" and sig<=bars[0][3]+1e-9:continue
                row.update(long_fill(row,bars,sig,.50,.10,start,150,direction))
    result = dict(asof=now.strftime("%Y-%m-%d %H:%M ET"), rows=rows)
    if not original and not adaptive:
        result["baseline"] = [r["trade"] for r in snapshot(sessions, now, True)["rows"] if "trade" in r]
        result["adaptive"] = snapshot(sessions, now, adaptive=True)["rows"][30:]
        result["v5shorts"] = [r for r in snapshot(sessions, now, adaptive=True, v5=True)["rows"][30:] if "setup" in r]
        result["v6shorts"] = [r for r in snapshot(sessions, now, adaptive=True, v6=True)["rows"][30:] if "setup" in r]
        result["v7entries"] = [r for r in snapshot(sessions, now, adaptive=True, v7=True)["rows"][30:] if "setup" in r]
        result["v8entries"] = [r for r in snapshot(sessions, now, adaptive=True, v8=True)["rows"][30:] if "setup" in r]
        result["v9entries"] = [r for r in snapshot(sessions, now, adaptive=True, v9=True)["rows"][30:] if "setup" in r]
        result["v10entries"] = [r for r in snapshot(sessions, now, adaptive=True, v10=True)["rows"][30:] if "setup" in r]
        result["v11entries"] = [r for r in snapshot(sessions, now, adaptive=True, v11=True)["rows"][30:] if "setup" in r]
        result["v12entries"] = [r for r in snapshot(sessions, now, adaptive=True, v12=True)["rows"][30:] if "setup" in r]
        result["v13entries"] = [r for r in snapshot(sessions, now, adaptive=True, v13=True)["rows"][30:] if "setup" in r]
        result["v14entries"] = [r for r in snapshot(sessions, now, adaptive=True, v14=True)["rows"][30:] if "setup" in r]
        result["v15entries"] = [r for r in snapshot(sessions, now, adaptive=True, v15=True)["rows"][30:] if "setup" in r]
        result["v16entries"] = [r for r in snapshot(sessions, now, adaptive=True, v16=True)["rows"][30:] if "setup" in r]
        result["v17entries"] = [r for r in snapshot(sessions, now, adaptive=True, v17=True)["rows"][30:] if "setup" in r]
        result["v18entries"] = [r for r in snapshot(sessions, now, adaptive=True, v18=True)["rows"][30:] if "setup" in r]
        result["v19entries"] = [r for r in snapshot(sessions, now, adaptive=True, v19=True)["rows"][30:] if "setup" in r]
        result["v6longs"] = [recovery(r, sessions[r["date"]], True) for r in result["adaptive"]
                             if r.get("gap", 0) <= -.5+1e-10 and r["ratio"] < 1.2]
        result["recoveries"] = [recovery(r, sessions[r["date"]]) for r in result["adaptive"]
                                if r.get("gap", 0) <= -.5+1e-10 and r["ratio"] < 1.2]
    return result


def recovery(row, bars, v6=False, quiet=False):
    result = dict(date=row["date"], status="Waiting for 9:45 ET", side="Long")
    if 5 not in bars or 10 not in bars:
        return result
    first = [bars[i] for i in (0, 5, 10)]
    vwap = sum((h+l+c)*v for _,h,l,c,v in first)/(3*sum(b[4] for b in first))
    signal = bars[10][3]
    result.update(vwap=vwap, recoveryClose=signal, status="No recovery")
    if signal <= max(vwap, row["opening"])+1e-9:
        return result
    distance = .50 if v6 else min(.80, max(.50, -row["gap"]*.75))
    result.update(long_fill(row, bars, signal, .40 if quiet else distance, .15 if quiet else .25, 15, 150))
    return result


def long_fill(row, bars, signal, distance, target, start, end, direction=1):
    side="Long" if direction==1 else "Short"
    result = {}
    loss = int(signal*distance+.5+1e-9)/100
    gain = int(signal*target+.5+1e-9)/100
    if direction==1 and row.get("blockLong"):
        return dict(status="Two-session filter",blocked=True)
    reduced=row.get("lightRisk") or (direction==1 and row.get("longRisk"))
    qty = int(min((50 if reduced else 250)/loss, 95000/signal))
    result.update(status="Paper "+side.lower()+" signal", qty=qty, loss=loss, gain=gain)
    if start not in bars:
        return result
    fill = bars[start][0]+.01*direction
    result.update(fill=fill, stop=fill-loss*direction, target=fill+gain*direction)
    for minute in range(start, end+1, 5):
        if minute not in bars:
            result.update(status="Unresolved "+side.lower())
            break
        op, high, low, _, _ = bars[minute]
        if minute == end:
            price, reason = op-.01*direction, "Noon" if end==150 else "11 a.m."
        elif (low <= fill-loss+1e-9 if direction==1 else high >= fill+loss-1e-9):
            price, reason = fill+direction*(min((op-fill)*direction,-loss)-.01), "Stop"
        elif (high >= fill+gain+.01-1e-9 if direction==1 else low <= fill-gain-.01+1e-9):
            price, reason = fill+gain*direction, "Target"
        else:
            continue
        result.update(status="Closed "+side.lower(), trade=[row["date"], round(qty*((price-fill)*direction-.007),6),
                      reason, qty, round(fill,4), round(price,4), minute, side])
        if start == 5:
            result["trade"].append("09:35")
        elif start == 15 and direction < 0:
            result["trade"].append("09:45")
        elif start in (45,60,75,90,105):
            result["trade"].append(row["setup"])
        elif start == 30:
            result["trade"].append("10:00")
        break
    return result


def forward(feed, path, v5=False, v6=False, v7=False, v8=False, v9=False, v10=False, v11=False, v12=False, v13=False, v14=False, v15=False, v16=False, v17=False, v18=False, v19=False):
    v18 = v18 or v19
    v17 = v17 or v18
    v16 = v16 or v17
    v15 = v15 or v16
    v14 = v14 or v15
    v13 = v13 or v14
    v12 = v12 or v13
    v11 = v11 or v12
    v10 = v10 or v11
    v9 = v9 or v10
    v8 = v8 or v9
    v7 = v7 or v8
    v6 = v6 or v7
    v5 = v5 or v6
    first = "2026-12-21" if v19 else "2026-12-18" if v6 else "2026-12-17"
    trades = {"v3": [], "long": []}
    seen = set()
    if path.exists():
        with path.open(encoding="utf-8", newline="") as handle:
            for r in csv.DictReader(handle):
                day = dt.date.fromisoformat(r["date"]).isoformat()
                if day in seen or day < first:
                    continue
                seen.add(day)
                side = r["side"]
                if side not in ("Short", "Long") or r["exit"] not in ("Stop", "Target", "Noon", "11 a.m."):
                    raise ValueError("Unexpected forward record")
                trade = [day, float(r["net"]), r["exit"], int(r["shares"]), float(r["entry"]), float(r["price"]), int(r["minute"]), side]
                if v5:
                    if r["entry_ET"] not in ("09:35","09:45","10:00","10:15","10:30","10:45","11:00","11:15"):
                        raise ValueError("Unexpected entry time")
                    trade.append(r["entry_ET"])
                trades["v3" if side=="Short" else "long"].append(trade)
    signals = feed["v19entries"] if v19 else feed["v18entries"] if v18 else feed["v17entries"] if v17 else feed["v16entries"] if v16 else feed["v15entries"] if v15 else feed["v14entries"] if v14 else feed["v13entries"] if v13 else feed["v12entries" if v12 else "v11entries" if v11 else "v10entries" if v10 else "v9entries" if v9 else "v8entries" if v8 else "v7entries" if v7 else "v6shorts"] + feed["v6longs"] if v6 else feed["v5shorts" if v5 else "adaptive"] + feed["recoveries"]
    rows = sorted((r["trade"] for r in signals
                   if "trade" in r and r["date"] >= first and r["date"] not in seen))
    if rows:
        with path.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            if handle.tell()==0:
                writer.writerow(["date","net","exit","shares","entry","price","minute","side"] + (["entry_ET"] if v5 else []) + ["observed_ET"])
            for row in rows:
                if row[0] in seen:
                    continue
                seen.add(row[0])
                trade = row.copy() if len(row)>=8 else row+["Short"]
                if v5 and len(trade)==8:
                    trade.append("09:45" if trade[7]=="Long" else "09:35")
                writer.writerow(trade+[feed["asof"]])
                trades["long" if trade[7]=="Long" else "v3"].append(trade)
    for items in trades.values():
        items.sort()
    return trades


def open_report():
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    start = template.index('<script id="snapshot" type="application/json">') + len('<script id="snapshot" type="application/json">')
    end = template.index("</script>", start)
    feed = fetch()
    feed["forward"] = forward(feed, Path(__file__).with_name("SessionFlow-V4-forward.csv"))
    feed["forward5"] = forward(feed, Path(__file__).with_name("SessionFlow-V5-forward.csv"), True)
    feed["forward6"] = forward(feed, Path(__file__).with_name("SessionFlow-V6-forward.csv"), v6=True)
    feed["forward7"] = forward(feed, Path(__file__).with_name("SessionFlow-V7-forward.csv"), v7=True)
    feed["forward8"] = forward(feed, Path(__file__).with_name("SessionFlow-V8-forward.csv"), v8=True)
    feed["forward9"] = forward(feed, Path(__file__).with_name("SessionFlow-V9-forward.csv"), v9=True)
    feed["forward10"] = forward(feed, Path(__file__).with_name("SessionFlow-V10-forward.csv"), v10=True)
    feed["forward11"] = forward(feed, Path(__file__).with_name("SessionFlow-V11-forward.csv"), v11=True)
    feed["forward12"] = forward(feed, Path(__file__).with_name("SessionFlow-V12-forward.csv"), v12=True)
    feed["forward13"] = forward(feed, Path(__file__).with_name("SessionFlow-V13-forward.csv"), v13=True)
    feed["forward14"] = forward(feed, Path(__file__).with_name("SessionFlow-V14-forward.csv"), v14=True)
    feed["forward15"] = forward(feed, Path(__file__).with_name("SessionFlow-V15-forward.csv"), v15=True)
    feed["forward16"] = forward(feed, Path(__file__).with_name("SessionFlow-V16-forward.csv"), v16=True)
    feed["forward17"] = forward(feed, Path(__file__).with_name("SessionFlow-V17-forward.csv"), v17=True)
    feed["forward18"] = forward(feed, Path(__file__).with_name("SessionFlow-V18-forward.csv"), v18=True)
    feed["forward19"] = forward(feed, Path(__file__).with_name("SessionFlow-V19-forward.csv"), v19=True)
    report = template[:start] + json.dumps(feed, allow_nan=False) + template[end:]
    with tempfile.NamedTemporaryFile(mode="w", prefix="SessionFlow-", suffix=".html", encoding="utf-8", delete=False) as file:
        file.write(report)
    webbrowser.open(Path(file.name).as_uri())


if __name__ == "__main__":
    try:
        open_report()
    except Exception as error:
        print("Refresh failed. The saved report is unchanged.", error)
        input("Press Enter to close.")
