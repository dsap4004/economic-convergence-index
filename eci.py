import argparse
import csv
import io
import json
from datetime import date, timedelta
from pathlib import Path

import ingest
import transitions
import evidence
from model import REG, classify

SITE=Path('site')


def sample():
    e=json.loads((ingest.RAW/'lido.json').read_text())
    if (e['contract']!='0xae7ab96520de3a18e5e111b5eaab095312d7fe84' or
        e['topic']!='0x96a25c8ce0baabc1fdefd93e9ed25d8e092a3332f3aa9a41722b5697231d1d1a'):
        raise ValueError('unexpected event')
    event=dict(e,chain=1,group=e['tx'],direction='deploy',action='stake',
               eth=int(e['weiHex'],16)/1e18,linked=False,execution='ETH',settlement='ETH')
    return dict(url='https://etherscan.io/tx/'+e['tx'],**classify([event],'ETH','eth'))


def calculate(start=ingest.START):
    series,meta,books=ingest.load()
    statefile=Path('data/status.json')
    state=json.loads(statefile.read_text()) if statefile.exists() else dict(errors={},at=None)
    filing=[books[d] for d in sorted(books) if d>=start]
    daily={}
    for a,rows in series.items():
        for d,values in sorted(rows.items()):
            if d>=start:
                daily.setdefault(d,{}).update({a+'_'+k:v for k,v in zip(ingest.fields(a),values)})
    for day,row in daily.items():
        dt=date.fromisoformat(day)
        yesterday=daily.get(str(dt-timedelta(days=1)),{})
        if day>='2021-08-06' and 'eth_SplyCur' in yesterday and row.get('eth_IssTotNtv'):
            residual=row['eth_IssTotNtv']-(row['eth_SplyCur']-yesterday['eth_SplyCur'])
            if residual>=0:
                row['eth_residual']=residual
                row['eth_ratio']=100*residual/row['eth_IssTotNtv']
    def month(end):
        days=[daily.get(str(end-timedelta(days=i)),{}) for i in range(30)]
        start_stock=daily.get(str(end-timedelta(days=30)),{}).get('eth_SplyCur')
        if not start_stock or any('eth_IssTotNtv' not in r for r in days):
            return None
        issued=sum(r['eth_IssTotNtv'] for r in days)
        residual=issued-(days[0]['eth_SplyCur']-start_stock)
        if residual<0:
            return None
        return dict(demand=sum(r['eth_TxCnt'] for r in days),capture=residual,issued=issued,end=str(end))
    endpoint=date.fromisoformat(max(series['eth']))
    feedback=[month(endpoint-timedelta(days=i)) for i in (30,0)]
    btc=series['btc']
    last=date.fromisoformat(max(btc))
    window=[btc[str(last-timedelta(days=i))] for i in range(365)]
    channel=dict(end=str(last),inbound=sum(v[4] for v in window),outbound=sum(v[5] for v in window))
    recent={r['date']:float(r['eth_transactions_millions'])*1e6 for r in
            csv.DictReader((ingest.RAW/'recent.csv').read_text().splitlines())}
    for f in filing:
        daily.setdefault(f['date'],{}).update(bitcoin=f['BTC']['m'],capture=f['ETH']['c'],competitor=f['BTC']['c'])
        if f['legacy'] is not None:
            daily[f['date']]['legacy']=f['legacy']
    study=transitions.research()
    for day,fields in study.pop('rows').items():
        if day>=start:
            daily.setdefault(day,{}).update(fields)
    daily=dict(sorted(daily.items()))
    coverage={}
    scores={}
    for d,r in daily.items():
        counts=coverage.setdefault(d[:4],{})
        for key in r:
            counts[key]=counts.get(key,0)+1
        # No scoped proxy is an approved global measurement.
        scores[d]=transitions.scored(r)
    for y in coverage:
        coverage[y]['partial']=any(coverage[y].get(a+'_TxCnt',0)!=(date(int(y)+1,1,1)-date(int(y),1,1)).days for a in series)
    return dict(feedback=feedback,reg=REG,series=daily,coverage=coverage,meta=meta,books=filing,score=scores[max(daily)],study=study,
                scores=scores,state=state,channel=channel,rotation=sample(),
                crosscheck=dict(values=recent,url=ingest.SRC['recent'],at='2026-12-15T17:31:00Z'))


def publish(start=ingest.START):
    obj=calculate(start)
    if not obj['books'] or not obj['series']:
        raise ValueError('no observations')
    body=json.dumps(obj,separators=(',',':'),allow_nan=False).encode()
    out=io.StringIO()
    writer=csv.DictWriter(out,['date']+sorted(set().union(*obj['series'].values())))
    writer.writeheader()
    for d,r in obj['series'].items():
        writer.writerow(dict(date=d,**r))
    ingest.save(SITE/'history.csv',out.getvalue().encode())
    ingest.save(SITE/'snapshot.json',body)
    # Portable file opens directly, including where local fetch is prohibited.
    page=(SITE/'index.html').read_text().replace('<link rel="stylesheet" href="style.css">',
          '<style>'+(SITE/'style.css').read_text()+'</style>').replace('<script src="app.js"></script>',
          '<script>window.snapshot='+body.decode().replace('<',r'\u003c')+'</script><script>'+(SITE/'app.js').read_text()+'</script>')
    ingest.save(Path('ECI.html'),page.encode())
    print(len(obj['series']),'dates •',len(body),'bytes')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['ingest','refresh','backtest','publish'])
    cli.add_argument('--start',default=ingest.START,type=lambda s:str(date.fromisoformat(s)))
    args=cli.parse_args()
    if args.action in ('ingest','refresh'):
        ingest.refresh()
        evidence.refresh()
    if args.action!='ingest':
        publish(args.start)
