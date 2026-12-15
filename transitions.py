"""Comparable observable channels. Calibrated progress remains a separate layer."""
import json
from datetime import date,timedelta
from collections import Counter
from math import prod

import evidence
from model import REG,geometric,share,classify,score,valid

MIGRATION=REG["dimensions"]["Economic cycle migration"]


def contribution(points):
    known=sum(w for k,w in MIGRATION.items() if k in points)
    earned=sum(points.get(k,0) for k in MIGRATION)
    return dict(lower=earned,upper=earned+(30-known),coverage=known,total=earned if known==30 else None)


def scored(row):
    # Each approved anchor must bind to an exact raw series, including its scope.
    raw={k:row.get(entry["series"]) for k,entry in REG["anchors"].items() if entry.get("approved")}
    result=score(raw)
    result["migration"]=contribution(result["points"])
    return result


def flow_windows(fund):
    """Net primary issuance per reporting day. Never infer gross flows within a day."""
    dates=sorted(fund)
    flows={}
    for previous,day in zip(dates,dates[1:]):
        nav,n=fund[day]
        pnav,p=fund[previous]
        gap=(date.fromisoformat(day)-date.fromisoformat(previous)).days
        # Exclude discontinuities consistent with share splits or missing files.
        if gap>5 or not .55<nav/pnav<1.75 or not .55<n/p<1.75:
            flows[day]=None
        else:
            flows[day]=(n-p)*nav
    result={}
    for day in dates:
        start=str(date.fromisoformat(day)-timedelta(days=365))
        if start<dates[0]:
            continue
        period=[amount for d,amount in flows.items() if start<d<=day]
        if None in period or not period:
            continue
        inward=sum(v for v in period if v>0)
        outward=-sum(v for v in period if v<0)
        result[day]=dict(inbound=inward,outbound=outward,days=len(period),
            positive=sum(v>0 for v in period),negative=sum(v<0 for v in period),
            scale=100*(inward+outward)/prod(fund[day]),attributed=None)
    return flows,result


def positions(samples,prices):
    result={}
    for day,sample in samples.items():
        if day not in prices:
            continue
        events=[]
        txcounts=Counter(e["tx"] for e in sample["events"])
        for e in sample["events"]:
            asset=e["asset"]
            units=valid(int(e["amount"]))/(10**(18 if asset=="ETH" else 6))
            # Multi-leg cases cannot reliably identify a beneficial position.
            if txcounts[e["tx"]]!=1:
                continue
            events.append(dict(e,chain=1,group=e["tx"],usd=units*prices[day][asset],
                execution="ETH",settlement="ETH",native=asset,linked=e["direct"],
                direction="deploy" if e["action"]=="deposit" else "release"))
        r=classify(events,"ETH")
        result[day]=dict(**r,first=sample["first"],last=sample["last"],events=events,
                         excluded=len(sample["events"])-len(events))
    return result


def measure(s):
    rows={}
    def put(day,**values):
        rows.setdefault(day,{}).update({k:v for k,v in values.items() if v is not None})
    for day,amount in s.get("deposits",{}).items():
        put(day,bankUSD=amount*1e9)
    for ticker in evidence.CFG["funds"]:
        for day,(nav,n) in s.get(ticker,{}).items():
            put(day,**{ticker:nav*n,ticker+"NAV":nav,ticker+"Shares":n})
    for asset in ["BTC","ETH"]:
        for day,(ts,provided,used) in s.get(asset,{}).items():
            if day in s.get("prices",{}):
                put(day,**{asset+"Credit":used*s["prices"][day][asset],
                           asset+"Used":used,asset+"Provided":provided})
    flows,annual=flow_windows(s.get("IBIT",{}))
    for day,v in flows.items():
        put(day,netIssue=v)
    for day,v in annual.items():
        put(day,subscriptions=v["inbound"],redemptions=v["outbound"],turnover=v["scale"])
    rotation=positions(s.get("compound",{}),s.get("prices",{}))
    for day,r in rotation.items():
        put(day,nativeRotation=r["internal"],classified=r["coverage"])
    for day,r in rows.items():
        if not {"IBIT","ETHA"}<=r.keys():
            continue
        reserves=r["IBIT"]+r["ETHA"]
        put(day,btcReserve=share(r["IBIT"],reserves),ethReserve=share(r["ETHA"],reserves))
        if "bankUSD" in r:
            put(day,depositMix=share(reserves,r["bankUSD"]+reserves))
        if "IAU" in r:
            put(day,goldMix=share(reserves,r["IAU"]+reserves))
        if {"BTCCredit","ETHCredit"}<=r.keys():
            credit=r["BTCCredit"]+r["ETHCredit"]
            if credit:
                for a in ("BTC","ETH"):
                    p=share(r[a+"Credit"],credit)
                    put(day,**{a+"Share":p,a+"Joint":geometric(r[a.lower()+"Reserve"],p)})
    return rows,annual,rotation


def research():
    s,meta=evidence.load()
    rows,annual,rotation=measure(s)
    health=evidence.DB/"health.json"
    state=json.loads(health.read_text()) if health.exists() else dict(at=None,errors={})
    return dict(rows=rows,annual=annual,positions=rotation,meta=meta,state=state,
                latest={name:max(x) for name,x in s.items() if x},sources=evidence.CFG)

