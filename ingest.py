import csv
import gzip
import hashlib
import io
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from urllib.parse import urlencode

from model import valid, stocks

SRC=json.loads(Path('config/sources.json').read_text())
RAW=Path('data/raw')
START='2017-01-01'
BOOT='2026-12-15T17:30:00Z'
ASSETS=('btc','eth','ltc')


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    tmp=path.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.replace(path)


def fetch(url):
    contact=os.getenv('GITHUB_REPOSITORY','dsap4004/economic-convergence-index')
    req=urllib.request.Request(url,headers={'User-Agent':'ECI research https://github.com/'+contact})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=25) as r:
                return r.read()
        except OSError as exc:
            if attempt==2 or getattr(exc,'code',0) in (400,401,403,404):
                raise
            time.sleep(2**attempt)


def fields(asset):
    return SRC['metrics'][:4 if asset=='ltc' else 6]


def parse(asset, rows, until, strict=False):
    result={}
    for row in rows:
        day=row['time'][:10]
        date.fromisoformat(day)
        if not START<=day<=until:
            continue
        if row.get('asset',asset)!=asset or day in result:
            raise ValueError('asset or duplicate')
        vals=[row.get(k) for k in fields(asset)]
        if not strict and all(v in ('',None) for v in vals):
            continue
        nums=[valid(float(v)) for v in vals]
        if not nums[0] or not nums[1].is_integer():
            raise ValueError('stock or count')
        result[day]=nums
    if not result:
        raise ValueError('empty response')
    return result


def continuous(rows, start, end):
    if min(rows)!=start or max(rows)!=end or len(rows)!=(date.fromisoformat(end)-date.fromisoformat(start)).days+1:
        raise ValueError('incomplete interval')


def filing(row):
    day=row['date']
    if date.fromisoformat(day).strftime('%m%d') not in ('0331','0630','0930','1231'):
        raise ValueError('not quarter end')
    cash,b,e,p,q=[valid(float(x))*factor if x!='' else None for x,factor in
                  zip([row[k] for k in ['cash_bn','btc_k','eth_k','btcDebt_k','ethDebt_k']],[1e9]+[1e3]*4)]
    if None in [b,e,p,q]:
        raise ValueError('missing book')
    return dict(date=day,inputs=[cash,b,e,p,q],**stocks(cash,{'BTC':b,'ETH':e},{'BTC':p,'ETH':q}))


def read_report(html, day):
    # Require the filing's investment and liability tables, never the collateral table.
    import html as markup
    text=' '.join(markup.unescape(re.sub('<[^>]*>', ' ', html)).replace('$',' ').split())
    if 'in thousands, except units' not in text.lower():
        raise ValueError('unit check')
    def book(label):
        section=text.lower().split(label+' (in thousands, except units):')[-1][:1300].strip()
        if len(section)==len(text) or label+' (in thousands, except units):' not in text.lower():
            raise ValueError('unknown filing layout')
        if not section.startswith(date.fromisoformat(day).strftime('%B %d, %Y').lower()) or 'units cost basis fair value' not in section:
            raise ValueError('table header')
        return [re.search(asset+r' [\d,]+ [\d,]+ ([\d,]+)',section)[1].replace(',','') for asset in ('bitcoin','ethereum')]
    cash=re.search(r'Excludes cash and cash equivalents(?: not measured and recorded at fair value)? of ([\d.]+) billion',text)
    return dict(zip(['date','cash_bn','btc_k','eth_k','btcDebt_k','ethDebt_k'],
                    [day,cash[1],*book('crypto assets held for investment'),*book('short-term borrowings')]))


def load():
    series,meta,books={},{},{}
    for asset in ASSETS:
        buf=gzip.decompress((RAW/(asset+'.csv.gz')).read_bytes())
        sha=(RAW/(asset+'.sha')).read_text().strip()
        if hashlib.sha1(b'blob '+str(len(buf)).encode()+b'\0'+buf).hexdigest()!=sha:
            raise ValueError('archive checksum')
        s=series[asset]=parse(asset,csv.DictReader(io.StringIO(buf.decode())),BOOT[:10])
        continuous(s,START,max(s))
        meta[asset]=[dict(url=SRC['bulk']+asset+'.csv',hash=digest(buf),blob=sha,at=BOOT,start=START,end=max(s))]
    buf=(RAW/'filings.csv').read_bytes()
    for r in csv.DictReader(io.StringIO(buf.decode())):
        if r['date'] in books:
            raise ValueError('duplicate quarter')
        books[r['date']]=dict(**filing(r),url=SRC['filings'][r['filing']],at='2026-12-15T17:31:00Z',hash=digest(buf))
    for path in sorted(RAW.glob('*.json.gz')):
        obj=json.loads(gzip.decompress(path.read_bytes()))
        a=obj['asset']
        payload=obj.pop('payload')
        if digest(payload.encode())!=obj['hash']:
            raise ValueError('vintage hash')
        if a=='sec':
            books[obj['end']]=dict(**filing(json.loads(payload)),**obj)
        else:
            rows=parse(a,json.loads(payload)['data'],obj['end'],True)
            continuous(rows,obj['start'],obj['end'])
            series[a].update(rows)
            meta[a].append(obj)
    return series,meta,books


def archive(a,url,start,end,payload,**extra):
    stamp=now()
    obj=dict(asset=a,url=url,start=start,end=end,at=stamp,hash=digest(payload),payload=payload.decode(),**extra)
    save(RAW/(stamp[:19].replace(':','')+'-'+a+'-'+end+'.json.gz'),gzip.compress(json.dumps(obj).encode(),mtime=0))


def update_network(a,s,end,get):
    start=str(max(date.fromisoformat(START),date.fromisoformat(max(s))-timedelta(days=6)))
    stop=min(end,date.fromisoformat(start)+timedelta(days=999))
    while start<=str(end):
        url=SRC['api']+'?'+urlencode(dict(assets=a,metrics=','.join(fields(a)),frequency='1d',
            start_time=start,end_time=str(stop),page_size=1000))
        body=get(url)
        rows=parse(a,json.loads(body)['data'],str(stop),True)
        # A provider may still be finalizing the latest day.
        if max(rows)<str(stop-timedelta(days=1)) or max(rows)<max(s):
            raise ValueError('truncated response')
        continuous(rows,start,max(rows))
        if any(s.get(k)!=v for k,v in rows.items()):
            archive(a,url,start,max(rows),body)
            s.update(rows)
        if stop==end:
            return
        start=str(date.fromisoformat(max(rows))+timedelta(days=1))
        stop=min(end,date.fromisoformat(start)+timedelta(days=999))


def update_reports(books,get):
    rec=json.loads(get(SRC['submissions']))['filings']['recent']
    for i,form in enumerate(rec['form']):
        day=rec['reportDate'][i]
        if form not in ('10-Q','10-K') or day<=max(books):
            continue
        url='https://www.sec.gov/Archives/edgar/data/1679788/'+rec['accessionNumber'][i].replace('-','')+'/'+rec['primaryDocument'][i]
        time.sleep(.3)
        buf=get(url)
        row=read_report(buf.decode(),day)
        filing(row)
        archive('sec',url,day,day,json.dumps(row).encode(),documentHash=digest(buf))


def refresh(get=fetch):
    series,meta,books=load()
    state={}
    for a in (*ASSETS,'sec'):
        try:
            if a=='sec':
                update_reports(books,get)
            else:
                update_network(a,series[a],datetime.now(timezone.utc).date()-timedelta(days=1),get)
            state[a]=None
        except Exception as exc:
            state[a]=str(exc)[:180]
            print('::warning::',a,state[a])
    save(Path('data/status.json'),json.dumps(dict(at=now(),errors=state),indent=2).encode())
