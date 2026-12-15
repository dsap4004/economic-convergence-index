"""Optional public data diagnostics. No writes to production history."""
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import xml.etree.ElementTree as ET

funds={'IBIT':'333011/ishares-spot-bitcoin-trust-etf','ETHA':'337614/ishares-ethereum-trust-etf','IAU':'239561/ishares-gold-trust-etf'}
def check(item):
    name,url=item
    try:
        payload=None
        if name.startswith('eth'):
            payload=json.dumps(dict(jsonrpc='2.0',id=1,method='eth_blockNumber',params=[])).encode()
        req=urllib.request.Request(url,data=payload,headers={'Content-Type':'application/json'} if payload else {})
        with urllib.request.urlopen(req,timeout=25) as r:
            buf=r.read(20000000)
        detail=buf[:180]
        if name in funds and b'Worksheet' in buf:
            root=ET.fromstring(buf.lstrip(b'\xef\xbb\xbf \r\n'))
            detail=[]
            for w in root.findall('{*}Worksheet'):
                rows=w.findall('.//{*}Row')
                detail.append((list(w.attrib.values())[0],len(rows),[[x.text for x in row.findall('.//{*}Data')][:9] for row in rows[:2]]))
        elif name=='flows':
            detail=re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',buf.decode(errors='ignore')))[-600:]
        elif name.startswith('fund'):
            a=json.loads(buf)
            detail=(a[0],a[-1],len(a))
        print(name,len(buf),str(detail)[:1600])
    except Exception as exc:
        print(name,exc)

if __name__=='__main__':
    urls={k:'https://www.ishares.com/us/products/'+v+'/1467271812596.ajax?fileType=xls&fileName='+k+'&dataType=fund' for k,v in funds.items()}
    urls.update({'fund'+a:'https://api-pub.bitfinex.com/v2/funding/stats/f'+a+'/hist?limit=100' for a in ['BTC','ETH']})
    urls.update(flows='https://farside.co.uk/bitcoin-etf-flow-all-data/',deposits='https://fred.stlouisfed.org/graph/fredgraph.csv?id=DPSACBW027SBOG&cosd=2024-01-01',eth1='https://ethereum-rpc.publicnode.com',eth2='https://eth.drpc.org',block='https://eth.blockscout.com/api/v2/blocks',prices='https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc,eth&metrics=PriceUSD&start_time=2026-12-09',defi='https://api.llama.fi/protocol/aave-v3')
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(check,urls.items()))
