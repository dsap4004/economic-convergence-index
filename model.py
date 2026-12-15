"""ECI 1.2. Inputs are either measured, explicitly scoped proxies or absent."""
import json
import math
from pathlib import Path
from datetime import date, timedelta

REG = json.loads(Path('config/metrics.json').read_text())
WEIGHTS = {k:v for dim in REG['dimensions'].values() for k,v in dim.items()}
if sum(WEIGHTS.values()) != 100:
    raise ValueError('weights')


def valid(x):
    if not math.isfinite(x) or x < 0:
        raise ValueError('invalid magnitude')
    return x


def share(n, d):
    if None in (n, d):
        return None
    if valid(n) > valid(d) or not d:
        raise ValueError('invalid subset')
    return 100*n/d


def geometric(a, b):
    return None if None in (a,b) else math.sqrt(valid(a)*valid(b))


def score(raw, anchors=None, candidate=False):
    points = {}
    for key,w in WEIGHTS.items():
        entry = (REG['anchors'] if anchors is None else anchors).get(key)
        if entry and (candidate or entry['approved']) and raw.get(key) is not None:
            a,b = entry['limits']
            x = (raw[key]-a)/(b-a)
            if not math.isfinite(x):
                raise ValueError(key)
            points[key] = w*max(0,min(1,x))
    coverage = sum(WEIGHTS[k] for k in points)
    lo = sum(points.values())
    return dict(points=points, coverage=coverage, lower=lo, upper=lo+(100-coverage),
                total=lo if coverage==100 else None, candidate=candidate)


def stocks(cash, reserves, loans):
    """Inputs must be disjoint by role and denominated in the same currency."""
    if reserves.keys()!=loans.keys():
        raise ValueError('inconsistent universe')
    def total(book):
        return None if None in book.values() else sum(map(valid, book.values()))
    r,p = total(reserves),total(loans)
    out = {'legacy':share(r, None if None in (cash,r) else r+valid(cash))}
    for e in reserves:
        m,l = share(reserves[e],r),share(loans[e],p)
        out[e] = dict(m=m,p=l,c=geometric(m,l))
    return out


def cycle(rows, end, stock=None):
    window = [rows.get(str(end-timedelta(days=i))) for i in range(365)]
    if any(r is None or None in r for r in window):
        return None
    for a,b,c,d in window:
        if valid(a)>valid(b) or valid(c)>valid(d):
            raise ValueError('invalid flow')
    li,ti,lo,to = map(sum,zip(*window))
    a,b = share(li,ti) if ti else None,share(lo,to) if to else None
    return dict(inward=a,outward=b,cycle=geometric(a,b),days=sum(bool(r[1]+r[3]) for r in window),
                gross=(ti+to)/stock if stock else None)


def classify(events, base, unit='usd'):
    """One reconstructed position change per group, valued in one common unit."""
    seen,groups = {},{}
    totals = {d:dict(total=0,internal=0,execution=0,settlement=0,unknown=0)
              for d in ('deploy','release')}
    actions = {'deposit','withdraw','borrow','repay','swap','stake','unstake'}
    for e in events:
        key = e['chain'],e['tx'],e['log']
        if key in seen and seen[key]!=e:
            raise ValueError('conflicting log')
        seen[key]=e
        if e['action'] not in actions or e.get('excluded'):
            continue
        group=e['group']
        if group in groups:
            if any(groups[group].get(k)!=e.get(k) for k in (unit,'direction','native','settlement','execution','linked')):
                raise ValueError('ambiguous group')
            continue
        groups[group]=e
        t=totals[e['direction']]
        v=valid(e[unit])
        if not e.get('linked') or any(e.get(k) is None for k in ('native','settlement','execution')):
            t['unknown']+=v
            continue
        t['total']+=v
        for k in ('execution','settlement'):
            if e[k]==base:
                t[k]+=v
        if e['native']==e['settlement']==base:
            t['internal']+=v
    n,d,u = (sum(t[k] for t in totals.values()) for k in ('internal','total','unknown'))
    return dict(directions=totals,internal=share(n,d) if d else None,
                coverage=share(d,d+u) if d+u else None,
                bounds=[share(n,d+u),share(n+u,d+u)] if d+u else [0,100])
